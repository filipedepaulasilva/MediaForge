"""Motor de apresentacoes (PPTX, ODP, PPT -> PDF, TXT, PNG/slides) com aviso de animacoes/transicoes."""

from __future__ import annotations

import html as html_lib
import tempfile
import zipfile
from pathlib import Path
from typing import Any

import pypdfium2 as pdfium
from defusedxml import ElementTree as DefusedET
from pptx import Presentation
from pypdf import PdfReader
from reportlab.lib.pagesizes import landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

from mediaforge.core.errors import ConversionError, ValidationError
from mediaforge.core.format_registry import normalize_ext
from mediaforge.engines.base import ConversionEngine
from mediaforge.engines.documents.document_engine import DocumentEngine, _get_pdf_font_name
from mediaforge.engines.documents.pdf_engine import parse_page_spec
from mediaforge.models.task import TaskResult
from mediaforge.security.file_safety import (
    build_output_path,
    ensure_writable_directory,
    promote_temp_to_final,
    staged_output_file,
)
from mediaforge.security.validators import validate_input_file
from mediaforge.services.dependency_manager import DependencyManager
from mediaforge.services.task_manager import TaskContext

_SLIDE_PAGE_SIZE = landscape((16 * cm, 28.4 * cm))  # Proporcao 16:9


def _extract_pptx_slides(pptx_path: Path) -> list[list[str]]:
    prs = Presentation(str(pptx_path))
    slides_text: list[list[str]] = []
    for slide in prs.slides:
        lines: list[str] = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                for p in shape.text_frame.paragraphs:
                    txt = p.text.strip()
                    if txt:
                        lines.append(txt)
            elif shape.has_table:
                for row in shape.table.rows:
                    row_txt = " | ".join(cell.text.strip() for cell in row.cells)
                    if row_txt.strip(" |"):
                        lines.append(row_txt)
        slides_text.append(lines)
    return slides_text


def _extract_odp_slides(odp_path: Path) -> list[list[str]]:
    with zipfile.ZipFile(odp_path, "r") as zf:
        if "content.xml" not in zf.namelist():
            raise ConversionError("Arquivo ODP inválido: content.xml ausente.")
        root = DefusedET.fromstring(zf.read("content.xml"))
    ns_draw = "urn:oasis:names:tc:opendocument:xmlns:drawing:1.0"
    slides: list[list[str]] = []
    for page in root.iter(f"{{{ns_draw}}}page"):
        lines = [t.strip() for t in page.itertext() if t and t.strip()]
        slides.append(lines)
    return slides


def _render_slides_to_pdf(slides: list[list[str]], output_pdf: Path, title: str) -> None:
    font_name = _get_pdf_font_name()
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "MFSlideTitle",
        parent=styles["Heading1"],
        fontName=font_name,
        fontSize=20,
        leading=26,
        spaceAfter=14,
    )
    body_style = ParagraphStyle(
        "MFSlideBody",
        parent=styles["Normal"],
        fontName=font_name,
        fontSize=13,
        leading=18,
        spaceAfter=8,
    )

    doc = SimpleDocTemplate(
        str(output_pdf),
        pagesize=_SLIDE_PAGE_SIZE,
        leftMargin=2.2 * cm,
        rightMargin=2.2 * cm,
        topMargin=2.0 * cm,
        bottomMargin=2.0 * cm,
        title=title,
    )
    story: list[Any] = []
    for idx, lines in enumerate(slides, start=1):
        if idx > 1:
            story.append(PageBreak())
        if lines:
            story.append(Paragraph(html_lib.escape(lines[0]), title_style))
            for line in lines[1:]:
                story.append(Paragraph(html_lib.escape(line), body_style))
        else:
            story.append(Paragraph(f"Slide {idx}", title_style))
            story.append(Spacer(1, 12))
    if not story:
        story.append(Paragraph("(Apresentação sem slides)", title_style))
    doc.build(story)


class PresentationEngine(ConversionEngine):
    """Motor de apresentacoes com selecao de slides, extracao de texto, PDF e imagens."""

    engine_name = "presentation"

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
        warnings: list[str] = [
            "Animações, transições, áudio embutido e fontes especiais podem ser perdidos na conversão."
        ]

        # Conversoes entre formatos de apresentacao ou formato legado PPT exigem LibreOffice
        if src_ext == "ppt" or dst_ext in {"pptx", "odp"}:
            doc_engine = DocumentEngine(self._dep_manager)
            return doc_engine._convert_via_libreoffice(src, output_dir, dst_ext, ctx, warnings)

        slides = _extract_pptx_slides(src) if src_ext == "pptx" else _extract_odp_slides(src)
        if not slides:
            raise ValidationError("A apresentação não contém slides.")

        slide_spec = str(options.get("slide_spec") or "")
        selected_indices = parse_page_spec(slide_spec, len(slides))
        selected_slides = [slides[i] for i in selected_indices]

        if dst_ext == "txt":
            chunks = [
                f"=== Slide {orig_idx + 1} ===\n" + "\n".join(slides[orig_idx])
                for orig_idx in selected_indices
            ]
            with staged_output_file(output_dir, src.stem, "txt", protected_sources=[src]) as (tmp_f, desired):
                ctx.register_temp_path(tmp_f)
                tmp_f.write_text("\n\n".join(chunks), encoding="utf-8")
                final_path = promote_temp_to_final(tmp_f, desired, protected_sources=[src])
            return TaskResult(
                output_paths=[final_path],
                summary=f"Texto de {len(selected_indices)} slide(s) salvo em {final_path.name}",
                warnings=warnings,
                metadata={"slide_count": len(selected_indices)},
            )

        if dst_ext == "pdf":
            if self._dep_manager.get_cached_or_detect("libreoffice").is_available and not slide_spec:
                doc_engine = DocumentEngine(self._dep_manager)
                return doc_engine._convert_via_libreoffice(src, output_dir, "pdf", ctx, warnings)

            warnings.append(
                "Exportação nativa offline (sem LibreOffice): gera resumo estruturado dos slides em PDF."
            )
            with staged_output_file(output_dir, src.stem, "pdf", protected_sources=[src]) as (tmp_f, desired):
                ctx.register_temp_path(tmp_f)
                _render_slides_to_pdf(selected_slides, tmp_f, title=src.stem)
                pages = len(PdfReader(str(tmp_f)).pages)
                final_path = promote_temp_to_final(tmp_f, desired, protected_sources=[src])
            return TaskResult(
                output_paths=[final_path],
                summary=f"Apresentação exportada para PDF ({pages} slide(s)): {final_path.name}",
                warnings=warnings,
                metadata={"slide_count": pages},
            )

        if dst_ext in {"png", "jpg", "jpeg"}:
            safe_dir = ensure_writable_directory(output_dir)
            with tempfile.TemporaryDirectory(prefix="mf_slides_") as tmp_dir_str:
                tmp_pdf = Path(tmp_dir_str) / "slides.pdf"
                if self._dep_manager.get_cached_or_detect("libreoffice").is_available:
                    doc_engine = DocumentEngine(self._dep_manager)
                    lo_res = doc_engine._convert_via_libreoffice(src, Path(tmp_dir_str), "pdf", ctx, warnings)
                    tmp_pdf = lo_res.output_paths[0]
                    render_indices = selected_indices
                else:
                    warnings.append(
                        "Exportação de slides sem LibreOffice: renderizado a partir da reconstrução estrutural em PDF."
                    )
                    _render_slides_to_pdf(selected_slides, tmp_pdf, title=src.stem)
                    render_indices = list(range(len(selected_slides)))

                pdf = pdfium.PdfDocument(str(tmp_pdf))
                outputs: list[Path] = []
                try:
                    for pos, p_idx in enumerate(render_indices, start=1):
                        ctx.check_cancelled()
                        bmp = pdf[p_idx].render(scale=2.0)
                        pil_img = bmp.to_pil()
                        if dst_ext in {"jpg", "jpeg"} and pil_img.mode != "RGB":
                            pil_img = pil_img.convert("RGB")
                        target = build_output_path(
                            safe_dir,
                            f"{src.stem}_slide_{selected_indices[pos - 1] + 1:02d}",
                            dst_ext,
                            protected_sources=[src],
                        )
                        pil_img.save(target, format="PNG" if dst_ext == "png" else "JPEG", quality=90)
                        outputs.append(target)
                        ctx.report_progress(
                            percent=(pos / len(render_indices)) * 100.0,
                            message=f"Exportado slide {pos}/{len(render_indices)}",
                        )
                finally:
                    pdf.close()

            return TaskResult(
                output_paths=outputs,
                summary=f"{len(outputs)} slide(s) exportado(s) como {dst_ext.upper()}.",
                warnings=warnings,
                metadata={"slide_count": len(outputs)},
            )

        raise ValidationError(f"Conversão de apresentação '{src_ext}' -> '{dst_ext}' não suportada.")
