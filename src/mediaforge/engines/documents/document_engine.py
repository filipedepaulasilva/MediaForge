"""Motor de conversao de documentos (DOCX, PDF, TXT, MD, HTML, ODT, RTF, DOC) offline + LibreOffice/Pandoc."""

from __future__ import annotations

import html as html_lib
import logging
import re
import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import Any

import docx
import markdown as md_lib
from bs4 import BeautifulSoup
from charset_normalizer import from_bytes
from defusedxml import ElementTree as DefusedET
from pypdf import PdfReader
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from mediaforge.core.errors import ConversionError, DependencyMissingError, ValidationError
from mediaforge.core.format_registry import normalize_ext
from mediaforge.engines.base import ConversionEngine
from mediaforge.models.task import TaskResult
from mediaforge.security.file_safety import promote_temp_to_final, staged_output_file
from mediaforge.security.subprocess_runner import run_subprocess
from mediaforge.security.validators import validate_input_file
from mediaforge.services.dependency_manager import DependencyManager
from mediaforge.services.task_manager import TaskContext

_UNICODE_FONT_REGISTERED: str | None = None
logger = logging.getLogger(__name__)


def _get_pdf_font_name() -> str:
    """Registra fonte TrueType Unicode do Windows (Arial/SegoeUI/Calibri) para suportar acentos PT-BR em PDF."""
    global _UNICODE_FONT_REGISTERED
    if _UNICODE_FONT_REGISTERED is not None:
        return _UNICODE_FONT_REGISTERED

    candidates = (
        ("MFUnicode", Path(r"C:\Windows\Fonts\arial.ttf")),
        ("MFUnicode", Path(r"C:\Windows\Fonts\segoeui.ttf")),
        ("MFUnicode", Path(r"C:\Windows\Fonts\calibri.ttf")),
        ("MFUnicode", Path(r"C:\Windows\Fonts\tahoma.ttf")),
    )
    for font_name, font_path in candidates:
        if font_path.is_file():
            try:
                pdfmetrics.registerFont(TTFont(font_name, str(font_path)))
                _UNICODE_FONT_REGISTERED = font_name
                return font_name
            except Exception as exc:
                logger.debug("Fonte PDF alternativa ignorada (%s): %s", font_path.name, exc)
                continue
    _UNICODE_FONT_REGISTERED = "Helvetica"
    return "Helvetica"


def read_text_with_encoding(path: Path, encoding: str | None = None) -> str:
    """Le arquivo de texto detectando codificacao automaticamente quando nao especificada."""
    raw = path.read_bytes()
    if encoding:
        return raw.decode(encoding, errors="replace")
    best = from_bytes(raw).best()
    if best is not None:
        return str(best)
    return raw.decode("utf-8", errors="replace")


def render_paragraphs_to_pdf(
    paragraphs: list[tuple[str, str]],
    output_pdf: Path,
    *,
    title: str = "",
) -> None:
    """Gera PDF limpo e legivel a partir de lista de `(tipo, texto)` usando ReportLab."""
    font_name = _get_pdf_font_name()
    styles = getSampleStyleSheet()
    body_style = ParagraphStyle(
        "MFBody",
        parent=styles["Normal"],
        fontName=font_name,
        fontSize=10.5,
        leading=15,
        spaceAfter=6,
    )
    h1_style = ParagraphStyle(
        "MFH1",
        parent=styles["Heading1"],
        fontName=font_name,
        fontSize=16,
        leading=21,
        spaceBefore=8,
        spaceAfter=8,
    )
    h2_style = ParagraphStyle(
        "MFH2",
        parent=styles["Heading2"],
        fontName=font_name,
        fontSize=13,
        leading=18,
        spaceBefore=6,
        spaceAfter=6,
    )

    doc = SimpleDocTemplate(
        str(output_pdf),
        pagesize=A4,
        leftMargin=2.0 * cm,
        rightMargin=2.0 * cm,
        topMargin=2.0 * cm,
        bottomMargin=2.0 * cm,
        title=title or "MediaForge Document",
    )
    story: list[Any] = []
    for kind, raw_text in paragraphs:
        text = raw_text.strip()
        if not text:
            story.append(Spacer(1, 6))
            continue
        escaped = html_lib.escape(text).replace("\n", "<br/>")
        style = h1_style if kind == "h1" else h2_style if kind == "h2" else body_style
        story.append(Paragraph(escaped, style))

    if not story:
        story.append(Paragraph("(Documento sem conteúdo textual)", body_style))

    doc.build(story)


def _extract_rtf_plain_text(raw_rtf: str) -> str:
    """Extrai texto legivel de documentos RTF simples sem executar codigo."""
    text = re.sub(r"\\par[d]?", "\n", raw_rtf)
    text = re.sub(r"\\tab", "\t", text)
    text = re.sub(r"\\'([0-9a-fA-F]{2})", lambda m: bytes.fromhex(m.group(1)).decode("cp1252", errors="replace"), text)
    text = re.sub(r"\\[a-zA-Z]+-?\d* ?", "", text)
    text = text.replace("{", "").replace("}", "")
    lines = [line.strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


def _extract_odt_paragraphs(odt_path: Path) -> list[tuple[str, str]]:
    """Extrai paragrafos de um ODT (OpenDocument) usando defusedxml (protecao XXE)."""
    with zipfile.ZipFile(odt_path, "r") as zf:
        if "content.xml" not in zf.namelist():
            raise ConversionError("Arquivo ODT inválido: content.xml ausente.")
        xml_bytes = zf.read("content.xml")

    root = DefusedET.fromstring(xml_bytes)
    paragraphs: list[tuple[str, str]] = []
    for elem in root.iter():
        tag = elem.tag.split("}")[-1]
        if tag in {"p", "h"}:
            content = "".join(elem.itertext()).strip()
            if content:
                paragraphs.append(("h1" if tag == "h" else "p", content))
    return paragraphs


def _extract_docx_paragraphs(docx_path: Path) -> list[tuple[str, str]]:
    document = docx.Document(str(docx_path))
    result: list[tuple[str, str]] = []
    for para in document.paragraphs:
        txt = para.text.strip()
        if not txt:
            continue
        style_name = (para.style.name if para.style else "").lower()
        if "heading 1" in style_name or "título 1" in style_name:
            result.append(("h1", txt))
        elif "heading" in style_name or "título" in style_name:
            result.append(("h2", txt))
        else:
            result.append(("p", txt))
    for table in document.tables:
        for row in table.rows:
            row_txt = " | ".join(cell.text.strip() for cell in row.cells)
            if row_txt.strip(" |"):
                result.append(("p", row_txt))
    return result


def _extract_html_paragraphs(html_text: str) -> list[tuple[str, str]]:
    soup = BeautifulSoup(html_text, "html.parser")
    # Remove scripts e estilos para nunca vazar codigo no documento convertido
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    paragraphs: list[tuple[str, str]] = []
    for elem in soup.find_all(["h1", "h2", "h3", "p", "li", "pre"]):
        txt = elem.get_text(" ", strip=True)
        if not txt:
            continue
        if elem.name == "h1":
            paragraphs.append(("h1", txt))
        elif elem.name in {"h2", "h3"}:
            paragraphs.append(("h2", txt))
        else:
            paragraphs.append(("p", txt))
    if not paragraphs:
        fallback = soup.get_text("\n", strip=True)
        for line in fallback.splitlines():
            if line.strip():
                paragraphs.append(("p", line.strip()))
    return paragraphs


def _write_paragraphs_to_docx(paragraphs: list[tuple[str, str]], output_docx: Path) -> None:
    document = docx.Document()
    for kind, text in paragraphs:
        if kind == "h1":
            document.add_heading(text, level=1)
        elif kind == "h2":
            document.add_heading(text, level=2)
        else:
            document.add_paragraph(text)
    document.save(str(output_docx))


def _write_paragraphs_to_html(paragraphs: list[tuple[str, str]], title: str) -> str:
    body_parts: list[str] = []
    for kind, text in paragraphs:
        esc = html_lib.escape(text)
        if kind == "h1":
            body_parts.append(f"<h1>{esc}</h1>")
        elif kind == "h2":
            body_parts.append(f"<h2>{esc}</h2>")
        else:
            body_parts.append(f"<p>{esc}</p>")
    return (
        '<!DOCTYPE html>\n<html lang="pt-BR">\n<head>\n'
        f'<meta charset="utf-8">\n<title>{html_lib.escape(title)}</title>\n'
        "<style>body{font-family:Segoe UI,Arial,sans-serif;max-width:860px;margin:2rem auto;line-height:1.6;padding:0 1rem;}</style>\n"
        "</head>\n<body>\n"
        + "\n".join(body_parts)
        + "\n</body>\n</html>\n"
    )


class DocumentEngine(ConversionEngine):
    """Motor de conversao de documentos com fallback nativo offline e suporte a LibreOffice/Pandoc."""

    engine_name = "document"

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
        src = validate_input_file(source_path)
        src_ext = normalize_ext(src.suffix)
        dst_ext = normalize_ext(target_format)
        warnings: list[str] = []

        # 1. Formatos legados (.doc) exigem LibreOffice obrigatoriamente
        if src_ext == "doc":
            return self._convert_via_libreoffice(src, output_dir, dst_ext, ctx, warnings)

        # 2. Se LibreOffice estiver disponivel para conversoes Office -> PDF/DOCX, prioriza maior fidelidade
        if (
            src_ext in {"docx", "odt", "rtf", "html"}
            and dst_ext in {"pdf", "docx"}
            and src_ext != dst_ext
            and self._dep_manager.get_cached_or_detect("libreoffice").is_available
            and not bool(options.get("force_native", False))
        ):
            return self._convert_via_libreoffice(src, output_dir, dst_ext, ctx, warnings)

        # 3. Conversoes nativas offline reais
        ctx.report_progress(percent=15.0, message=f"Lendo {src.name}...", stage="reading")

        if src_ext == "md" and dst_ext == "html":
            raw_md = read_text_with_encoding(src)
            html_body = md_lib.markdown(raw_md, extensions=["tables", "fenced_code", "toc"])
            full_html = (
                '<!DOCTYPE html>\n<html lang="pt-BR">\n<head>\n<meta charset="utf-8">\n'
                f"<title>{html_lib.escape(src.stem)}</title>\n</head>\n<body>\n{html_body}\n</body>\n</html>\n"
            )
            return self._save_text_output(src, output_dir, "html", full_html, warnings, ctx)

        paragraphs = self._extract_paragraphs(src, src_ext, options, warnings)
        ctx.check_cancelled()
        ctx.report_progress(percent=60.0, message=f"Gerando {dst_ext.upper()}...", stage="writing")

        if dst_ext == "txt":
            text_out = "\n\n".join(text for _, text in paragraphs)
            return self._save_text_output(src, output_dir, "txt", text_out, warnings, ctx)

        if dst_ext == "md":
            md_lines: list[str] = []
            for kind, text in paragraphs:
                if kind == "h1":
                    md_lines.append(f"# {text}")
                elif kind == "h2":
                    md_lines.append(f"## {text}")
                else:
                    md_lines.append(text)
            return self._save_text_output(src, output_dir, "md", "\n\n".join(md_lines), warnings, ctx)

        if dst_ext == "html":
            html_out = _write_paragraphs_to_html(paragraphs, src.stem)
            return self._save_text_output(src, output_dir, "html", html_out, warnings, ctx)

        if dst_ext == "docx":
            if src_ext == "pdf":
                warnings.append(
                    "RECONSTRUÇÃO APROXIMADA: PDF para Word (DOCX) reconstrói o texto extraído; "
                    "layouts complexos, colunas e elementos gráficos podem diferir do original."
                )
            with staged_output_file(output_dir, src.stem, "docx", protected_sources=[src]) as (tmp_f, desired):
                ctx.register_temp_path(tmp_f)
                _write_paragraphs_to_docx(paragraphs, tmp_f)
                # Validacao independente abrindo o DOCX gerado
                _ = docx.Document(str(tmp_f))
                final_path = promote_temp_to_final(tmp_f, desired, protected_sources=[src])
            return TaskResult(
                output_paths=[final_path],
                summary=f"Documento salvo em {final_path.name}",
                warnings=warnings,
                metadata={"paragraph_count": len(paragraphs)},
            )

        if dst_ext == "pdf":
            if src_ext in {"docx", "odt", "rtf", "html"}:
                warnings.append(
                    "Conversão realizada no modo offline nativo (sem LibreOffice): texto e estrutura "
                    "principal foram preservados, mas layout visual complexo pode variar."
                )
            with staged_output_file(output_dir, src.stem, "pdf", protected_sources=[src]) as (tmp_f, desired):
                ctx.register_temp_path(tmp_f)
                render_paragraphs_to_pdf(paragraphs, tmp_f, title=src.stem)
                reader = PdfReader(str(tmp_f))
                if len(reader.pages) < 1:
                    raise ConversionError("PDF gerado não contém páginas.")
                final_path = promote_temp_to_final(tmp_f, desired, protected_sources=[src])
            return TaskResult(
                output_paths=[final_path],
                summary=f"PDF gerado em {final_path.name}",
                warnings=warnings,
                metadata={"page_count": len(PdfReader(str(final_path)).pages)},
            )

        raise ValidationError(f"Conversão de documento '{src_ext}' -> '{dst_ext}' não suportada.")

    def _extract_paragraphs(
        self,
        src: Path,
        src_ext: str,
        options: dict[str, Any],
        warnings: list[str],
    ) -> list[tuple[str, str]]:
        if src_ext == "docx":
            return _extract_docx_paragraphs(src)
        if src_ext == "odt":
            return _extract_odt_paragraphs(src)
        if src_ext == "txt":
            text = read_text_with_encoding(src)
            return [("p", line) for line in text.splitlines()]
        if src_ext == "md":
            raw_md = read_text_with_encoding(src)
            html_body = md_lib.markdown(raw_md, extensions=["tables", "fenced_code"])
            return _extract_html_paragraphs(html_body)
        if src_ext == "html":
            return _extract_html_paragraphs(read_text_with_encoding(src))
        if src_ext == "rtf":
            plain = _extract_rtf_plain_text(read_text_with_encoding(src))
            return [("p", line) for line in plain.splitlines()]
        if src_ext == "pdf":
            reader = PdfReader(str(src))
            if reader.is_encrypted:
                pwd = options.get("password")
                if not pwd or not reader.decrypt(str(pwd)):
                    raise ValidationError("PDF protegido por senha; informe a senha correta.")
            out: list[tuple[str, str]] = []
            for idx, page in enumerate(reader.pages, start=1):
                page_txt = (page.extract_text() or "").strip()
                if page_txt:
                    for line in page_txt.splitlines():
                        if line.strip():
                            out.append(("p", line.strip()))
                else:
                    warnings.append(f"Página {idx} não possui texto pesquisável (pode exigir OCR).")
            return out
        raise ValidationError(f"Formato de documento de entrada não suportado: '{src_ext}'.")

    def _save_text_output(
        self,
        src: Path,
        output_dir: Path,
        dst_ext: str,
        content: str,
        warnings: list[str],
        ctx: TaskContext,
    ) -> TaskResult:
        with staged_output_file(output_dir, src.stem, dst_ext, protected_sources=[src]) as (tmp_f, desired):
            ctx.register_temp_path(tmp_f)
            tmp_f.write_text(content or "\n", encoding="utf-8")
            final_path = promote_temp_to_final(tmp_f, desired, protected_sources=[src])
        return TaskResult(
            output_paths=[final_path],
            summary=f"Documento convertido para {final_path.name}",
            warnings=warnings,
        )

    def _convert_via_libreoffice(
        self,
        src: Path,
        output_dir: Path,
        dst_ext: str,
        ctx: TaskContext,
        warnings: list[str],
    ) -> TaskResult:
        soffice = self._dep_manager.require_executable("libreoffice")
        ctx.report_progress(percent=20.0, message="Convertendo via LibreOffice Headless...", stage="converting")
        with tempfile.TemporaryDirectory(prefix="mf_lo_") as tmp_dir_str:
            tmp_dir = Path(tmp_dir_str)
            profile_dir = tmp_dir / "lo_profile"
            profile_dir.mkdir()
            profile_uri = profile_dir.as_uri()
            cmd = [
                str(soffice),
                "--headless",
                "--norestore",
                "--nodefault",
                "--nolockcheck",
                "--nofirststartwizard",
                f"-env:UserInstallation={profile_uri}",
                "--convert-to",
                dst_ext,
                "--outdir",
                str(tmp_dir),
                str(src),
            ]
            res = run_subprocess(cmd, cancel_event=ctx.cancel_event, timeout=180.0)
            if res.returncode != 0:
                raise ConversionError(
                    f"LibreOffice falhou ao converter '{src.name}' para {dst_ext.upper()}.",
                    details=res.stderr.strip()[-300:],
                )
            produced = tmp_dir / f"{src.stem}.{dst_ext}"
            if not produced.is_file():
                matches = list(tmp_dir.glob(f"*.{dst_ext}"))
                if not matches:
                    raise ConversionError("LibreOffice concluiu sem produzir o arquivo esperado.")
                produced = matches[0]

            with staged_output_file(output_dir, src.stem, dst_ext, protected_sources=[src]) as (tmp_f, desired):
                ctx.register_temp_path(tmp_f)
                shutil.copy2(produced, tmp_f)
                final_path = promote_temp_to_final(tmp_f, desired, protected_sources=[src])

        return TaskResult(
            output_paths=[final_path],
            summary=f"Convertido via LibreOffice: {final_path.name}",
            warnings=warnings,
        )


def ensure_libreoffice_or_explain(dep_manager: DependencyManager, fmt: str) -> Path:
    """Helper para informar claramente quando formato legado exige LibreOffice."""
    try:
        return dep_manager.require_executable("libreoffice")
    except DependencyMissingError as exc:
        raise DependencyMissingError(
            "LibreOffice Headless",
            f"O formato legado '.{fmt}' requer LibreOffice instalado (Configurações > Dependências).",
            details=exc.details,
        ) from exc
