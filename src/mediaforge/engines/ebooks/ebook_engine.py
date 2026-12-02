"""Motor de e-books (EPUB/TXT/HTML/MD nativo sem AGPL + Calibre CLI opcional; sem remocao de DRM)."""

from __future__ import annotations

import html as html_lib
import posixpath
import uuid
import zipfile
from pathlib import Path
from typing import Any

import markdown as md_lib
from bs4 import BeautifulSoup
from defusedxml import ElementTree as DefusedET
from pypdf import PdfReader

from mediaforge.core.errors import ConversionError, SecurityError, ValidationError
from mediaforge.core.format_registry import normalize_ext
from mediaforge.engines.base import ConversionEngine
from mediaforge.engines.documents.document_engine import (
    read_text_with_encoding,
    render_paragraphs_to_pdf,
)
from mediaforge.models.task import TaskResult
from mediaforge.security.file_safety import promote_temp_to_final, staged_output_file
from mediaforge.security.subprocess_runner import run_subprocess
from mediaforge.security.validators import validate_input_file
from mediaforge.services.dependency_manager import DependencyManager
from mediaforge.services.task_manager import TaskContext


def _check_epub_drm(zf: zipfile.ZipFile) -> None:
    """Recusa e-books com criptografia DRM (o MediaForge nao remove DRM)."""
    names = {n.lower() for n in zf.namelist()}
    if "meta-inf/rights.xml" in names:
        raise SecurityError(
            "Este EPUB contém arquivo de proteção DRM (rights.xml). O MediaForge não remove DRM."
        )
    if "meta-inf/encryption.xml" in names:
        xml_text = zf.read("META-INF/encryption.xml").decode("utf-8", errors="ignore").lower()
        # Font obfuscation padrao nao e DRM; algoritmos de criptografia de conteudo sao bloqueados
        if "xmlenc#aes" in xml_text or "adept" in xml_text or "drm" in xml_text:
            raise SecurityError(
                "Este EPUB possui proteção DRM detectada em encryption.xml. O MediaForge não remove DRM."
            )


def _read_epub_chapters(epub_path: Path) -> tuple[str, list[tuple[str, str]]]:
    """Le titulo e capitulos XHTML de um EPUB sem DRM usando defusedxml."""
    with zipfile.ZipFile(epub_path, "r") as zf:
        _check_epub_drm(zf)
        if "META-INF/container.xml" not in zf.namelist():
            raise ConversionError("Arquivo EPUB inválido: META-INF/container.xml ausente.")

        container = DefusedET.fromstring(zf.read("META-INF/container.xml"))
        opf_path = ""
        for elem in container.iter():
            if elem.tag.endswith("rootfile") and "full-path" in elem.attrib:
                opf_path = elem.attrib["full-path"]
                break
        if not opf_path or opf_path not in zf.namelist():
            raise ConversionError("Arquivo OPF principal não encontrado no EPUB.")

        opf_root = DefusedET.fromstring(zf.read(opf_path))
        opf_dir = posixpath.dirname(opf_path)

        title = epub_path.stem
        manifest: dict[str, str] = {}
        spine_ids: list[str] = []

        for elem in opf_root.iter():
            tag = elem.tag.split("}")[-1]
            if tag == "title" and elem.text and elem.text.strip():
                title = elem.text.strip()
            elif tag == "item" and "id" in elem.attrib and "href" in elem.attrib:
                manifest[elem.attrib["id"]] = elem.attrib["href"]
            elif tag == "itemref" and "idref" in elem.attrib:
                spine_ids.append(elem.attrib["idref"])

        chapters: list[tuple[str, str]] = []
        for idref in spine_ids:
            href = manifest.get(idref)
            if not href:
                continue
            member = posixpath.normpath(posixpath.join(opf_dir, href)) if opf_dir else href
            if member not in zf.namelist():
                continue
            raw_html = zf.read(member).decode("utf-8", errors="replace")
            soup = BeautifulSoup(raw_html, "html.parser")
            for tag in soup(["script", "style"]):
                tag.decompose()
            chap_title = soup.title.string.strip() if soup.title and soup.title.string else f"Capítulo {len(chapters) + 1}"
            body_html = str(soup.body or soup)
            chapters.append((chap_title, body_html))

    return title, chapters


def _build_epub_from_html(title: str, body_html: str, output_epub: Path) -> None:
    """Constroi um arquivo EPUB 3 valido em Python puro (sem dependencias AGPL)."""
    book_id = f"urn:uuid:{uuid.uuid4()}"
    esc_title = html_lib.escape(title or "MediaForge E-book")

    container_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">\n'
        '  <rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>\n'
        "</container>\n"
    )
    chapter_xhtml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE html>\n'
        '<html xmlns="http://www.w3.org/1999/xhtml" lang="pt-BR">\n'
        f"<head><title>{esc_title}</title></head>\n"
        f"<body>\n{body_html}\n</body>\n</html>\n"
    )
    nav_xhtml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE html>\n'
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">\n'
        f"<head><title>{esc_title}</title></head>\n"
        '<body><nav epub:type="toc"><h1>Sumário</h1>'
        f'<ol><li><a href="chapter1.xhtml">{esc_title}</a></li></ol></nav></body></html>\n'
    )
    content_opf = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="BookId">\n'
        '  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
        f'    <dc:identifier id="BookId">{book_id}</dc:identifier>\n'
        f"    <dc:title>{esc_title}</dc:title>\n"
        "    <dc:language>pt-BR</dc:language>\n"
        "  </metadata>\n"
        "  <manifest>\n"
        '    <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>\n'
        '    <item id="chap1" href="chapter1.xhtml" media-type="application/xhtml+xml"/>\n'
        "  </manifest>\n"
        '  <spine><itemref idref="chap1"/></spine>\n'
        "</package>\n"
    )

    with zipfile.ZipFile(output_epub, "w") as zf:
        # Especificacao EPUB exige `mimetype` primeiro e sem compressao
        zf.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        zf.writestr("META-INF/container.xml", container_xml, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/content.opf", content_opf, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/nav.xhtml", nav_xhtml, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/chapter1.xhtml", chapter_xhtml, compress_type=zipfile.ZIP_DEFLATED)


class EbookEngine(ConversionEngine):
    """Motor de e-books com EPUB nativo offline + Calibre CLI opcional (sem remocao de DRM)."""

    engine_name = "ebook"

    def __init__(self, dep_manager: DependencyManager) -> None:
        self._dep_manager = dep_manager

    def convert(
        self,
        source_path: Path,
        output_dir: Path,
        target_format: str,
        options: dict[str, Any],
        ctx: TaskContext,
    ) -> TaskResult:
        ctx.check_cancelled()
        src = validate_input_file(source_path, strict_signature=False)
        src_ext = normalize_ext(src.suffix)
        dst_ext = normalize_ext(target_format)
        warnings: list[str] = []

        # Formatos exclusivos do Calibre (MOBI, AZW3, FB2)
        if src_ext in {"mobi", "azw3", "fb2"} or dst_ext in {"mobi", "azw3", "fb2"}:
            return self._convert_via_calibre(src, output_dir, dst_ext, ctx, warnings)

        # Conversoes nativas EPUB <-> TXT / HTML / MD / PDF
        if src_ext == "epub":
            title, chapters = _read_epub_chapters(src)
            if not chapters:
                raise ConversionError("Nenhum capítulo legível encontrado no EPUB.")

            if dst_ext == "html":
                sections = "\n<hr/>\n".join(ch_html for _, ch_html in chapters)
                full_html = (
                    '<!DOCTYPE html>\n<html lang="pt-BR">\n<head><meta charset="utf-8">'
                    f"<title>{html_lib.escape(title)}</title></head>\n<body>\n{sections}\n</body>\n</html>\n"
                )
                with staged_output_file(output_dir, src.stem, "html", protected_sources=[src]) as (tmp_f, desired):
                    ctx.register_temp_path(tmp_f)
                    tmp_f.write_text(full_html, encoding="utf-8")
                    final_path = promote_temp_to_final(tmp_f, desired, protected_sources=[src])
                return TaskResult(output_paths=[final_path], summary=f"EPUB convertido para {final_path.name}", warnings=warnings)

            paragraphs: list[tuple[str, str]] = [("h1", title)]
            for chap_title, ch_html in chapters:
                soup = BeautifulSoup(ch_html, "html.parser")
                text = soup.get_text("\n", strip=True)
                if chap_title and chap_title != title:
                    paragraphs.append(("h2", chap_title))
                for line in text.splitlines():
                    if line.strip():
                        paragraphs.append(("p", line.strip()))

            if dst_ext == "txt":
                with staged_output_file(output_dir, src.stem, "txt", protected_sources=[src]) as (tmp_f, desired):
                    ctx.register_temp_path(tmp_f)
                    tmp_f.write_text("\n\n".join(t for _, t in paragraphs), encoding="utf-8")
                    final_path = promote_temp_to_final(tmp_f, desired, protected_sources=[src])
                return TaskResult(output_paths=[final_path], summary=f"Texto extraído para {final_path.name}", warnings=warnings)

            if dst_ext == "pdf":
                if self._dep_manager.get_cached_or_detect("calibre").is_available and not options.get("force_native"):
                    return self._convert_via_calibre(src, output_dir, "pdf", ctx, warnings)
                warnings.append("Gerado PDF textual nativo (sem Calibre); imagens e CSS avançado podem simplificar.")
                with staged_output_file(output_dir, src.stem, "pdf", protected_sources=[src]) as (tmp_f, desired):
                    ctx.register_temp_path(tmp_f)
                    render_paragraphs_to_pdf(paragraphs, tmp_f, title=title)
                    _ = len(PdfReader(str(tmp_f)).pages)
                    final_path = promote_temp_to_final(tmp_f, desired, protected_sources=[src])
                return TaskResult(output_paths=[final_path], summary=f"EPUB convertido para {final_path.name}", warnings=warnings)

        if dst_ext == "epub" and src_ext in {"txt", "html", "md"}:
            raw = read_text_with_encoding(src)
            if src_ext == "txt":
                body = "\n".join(
                    f"<p>{html_lib.escape(line)}</p>" for line in raw.splitlines() if line.strip()
                )
            elif src_ext == "md":
                body = md_lib.markdown(raw, extensions=["tables", "fenced_code"])
            else:
                soup = BeautifulSoup(raw, "html.parser")
                for tag in soup(["script", "style"]):
                    tag.decompose()
                body = str(soup.body or soup)

            with staged_output_file(output_dir, src.stem, "epub", protected_sources=[src]) as (tmp_f, desired):
                ctx.register_temp_path(tmp_f)
                _build_epub_from_html(str(options.get("title") or src.stem), body, tmp_f)
                # Validacao independente lendo o EPUB gerado
                _read_epub_chapters(tmp_f)
                final_path = promote_temp_to_final(tmp_f, desired, protected_sources=[src])
            return TaskResult(
                output_paths=[final_path],
                summary=f"E-book EPUB gerado em {final_path.name}",
                warnings=warnings,
            )

        raise ValidationError(f"Conversão de e-book '{src_ext}' -> '{dst_ext}' não suportada.")

    def _convert_via_calibre(
        self,
        src: Path,
        output_dir: Path,
        dst_ext: str,
        ctx: TaskContext,
        warnings: list[str],
    ) -> TaskResult:
        calibre_bin = self._dep_manager.require_executable("calibre")
        with staged_output_file(output_dir, src.stem, dst_ext, protected_sources=[src]) as (tmp_f, desired):
            ctx.register_temp_path(tmp_f)
            cmd = [str(calibre_bin), str(src), str(tmp_f)]
            res = run_subprocess(cmd, cancel_event=ctx.cancel_event, timeout=300.0)
            if res.returncode != 0:
                if "drm" in (res.stderr + res.stdout).lower():
                    raise SecurityError("E-book protegido por DRM. O MediaForge não remove DRM.")
                raise ConversionError(
                    f"Calibre falhou ao converter '{src.name}' para {dst_ext.upper()}.",
                    details=res.stderr.strip()[-300:],
                )
            final_path = promote_temp_to_final(tmp_f, desired, protected_sources=[src])
        return TaskResult(
            output_paths=[final_path],
            summary=f"E-book convertido via Calibre: {final_path.name}",
            warnings=warnings,
        )
