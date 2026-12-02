"""Testes de integracao reais (M5): documentos, planilhas, apresentacoes, PDF, arquivos, e-books e legendas."""

from __future__ import annotations

import tarfile
import threading
import zipfile
from pathlib import Path

import docx
import openpyxl
import pysubs2
import pytest
from PIL import Image
from pptx import Presentation
from pypdf import PdfReader

from mediaforge.core.constants import TaskState, TaskType
from mediaforge.core.errors import SecurityError, ValidationError
from mediaforge.core.events import EventBus
from mediaforge.engines.archives.archive_engine import ArchiveEngine
from mediaforge.engines.documents.document_engine import DocumentEngine
from mediaforge.engines.documents.pdf_engine import PdfEngine
from mediaforge.engines.documents.presentation_engine import PresentationEngine
from mediaforge.engines.documents.spreadsheet_engine import SpreadsheetEngine
from mediaforge.engines.ebooks.ebook_engine import EbookEngine
from mediaforge.engines.subtitles.subtitle_engine import SubtitleEngine
from mediaforge.models.task import TaskItem
from mediaforge.services.conversion_service import ConversionService
from mediaforge.services.dependency_manager import DependencyManager
from mediaforge.services.hardware_detector import HardwareDetector
from mediaforge.services.task_manager import TaskContext, TaskManager


def _ctx(title: str = "M5") -> TaskContext:
    return TaskContext(TaskItem(title=title, task_type=TaskType.CONVERSION), threading.Event(), lambda _: None)


@pytest.mark.integration
def test_document_conversions_docx_pdf_md_html_txt_odt_rtf(
    dep_manager: DependencyManager,
    tmp_path: Path,
) -> None:
    engine = DocumentEngine(dep_manager)

    # Cria DOCX real com titulo, paragrafo com acentos e tabela
    src_docx = tmp_path / "relatório técnico.docx"
    d = docx.Document()
    d.add_heading("Relatório Técnico MediaForge", level=1)
    d.add_paragraph("Ação, coração, programação e testes locais.")
    tbl = d.add_table(rows=2, cols=2)
    tbl.cell(0, 0).text = "Item"
    tbl.cell(0, 1).text = "Status"
    tbl.cell(1, 0).text = "Conversor"
    tbl.cell(1, 1).text = "OK"
    d.save(str(src_docx))
    orig_docx_bytes = src_docx.read_bytes()

    # DOCX -> PDF, TXT, HTML, MD
    pdf_res = engine.convert(src_docx, tmp_path, "pdf", {}, _ctx())
    pdf_path = pdf_res.output_paths[0]
    assert len(PdfReader(str(pdf_path)).pages) >= 1

    txt_res = engine.convert(src_docx, tmp_path, "txt", {}, _ctx())
    assert "MediaForge" in txt_res.output_paths[0].read_text(encoding="utf-8")

    html_res = engine.convert(src_docx, tmp_path, "html", {}, _ctx())
    assert "<h1>Relatório Técnico MediaForge</h1>" in html_res.output_paths[0].read_text(encoding="utf-8")

    md_res = engine.convert(src_docx, tmp_path, "md", {}, _ctx())
    assert "# Relatório Técnico MediaForge" in md_res.output_paths[0].read_text(encoding="utf-8")

    # PDF -> DOCX (deve conter aviso explicito de reconstrucao aproximada!) e PDF -> TXT
    rebuilt_docx_res = engine.convert(pdf_path, tmp_path, "docx", {}, _ctx())
    assert any("APROXIMADA" in w.upper() for w in rebuilt_docx_res.warnings)
    rebuilt_doc = docx.Document(str(rebuilt_docx_res.output_paths[0]))
    assert any("MediaForge" in p.text for p in rebuilt_doc.paragraphs)

    pdf_txt_res = engine.convert(pdf_path, tmp_path, "txt", {}, _ctx())
    assert "MediaForge" in pdf_txt_res.output_paths[0].read_text(encoding="utf-8")

    # Markdown -> HTML e PDF
    src_md = tmp_path / "guia.md"
    src_md.write_text("# Guia Rápido\n\nTexto em **negrito** e lista:\n\n- Item 1\n- Item 2\n", encoding="utf-8")
    md_html = engine.convert(src_md, tmp_path, "html", {}, _ctx())
    assert "<strong>negrito</strong>" in md_html.output_paths[0].read_text(encoding="utf-8")
    md_pdf = engine.convert(src_md, tmp_path, "pdf", {}, _ctx())
    assert len(PdfReader(str(md_pdf.output_paths[0])).pages) >= 1

    # HTML -> PDF e TXT (scripts removidos)
    src_html = tmp_path / "pagina.html"
    src_html.write_text("<html><body><h1>Olá</h1><script>alert(1)</script><p>Conteúdo seguro.</p></body></html>", encoding="utf-8")
    html_txt = engine.convert(src_html, tmp_path, "txt", {}, _ctx())
    txt_body = html_txt.output_paths[0].read_text(encoding="utf-8")
    assert "Conteúdo seguro" in txt_body
    assert "alert(1)" not in txt_body

    # ODT minimo valido -> DOCX e TXT
    src_odt = tmp_path / "nota.odt"
    with zipfile.ZipFile(src_odt, "w") as zf:
        zf.writestr(
            "content.xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
            'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">'
            "<office:body><office:text><text:p>Texto vindo do ODT.</text:p></office:text></office:body>"
            "</office:document-content>",
        )
    odt_docx = engine.convert(src_odt, tmp_path, "docx", {}, _ctx())
    assert any("ODT" in p.text for p in docx.Document(str(odt_docx.output_paths[0])).paragraphs)

    # RTF -> TXT
    src_rtf = tmp_path / "aviso.rtf"
    src_rtf.write_text(r"{\rtf1\ansi Linha um\par Linha dois}", encoding="utf-8")
    rtf_txt = engine.convert(src_rtf, tmp_path, "txt", {}, _ctx())
    assert "Linha um" in rtf_txt.output_paths[0].read_text(encoding="utf-8")

    # Original preservado
    assert src_docx.read_bytes() == orig_docx_bytes


@pytest.mark.integration
def test_spreadsheet_conversions_and_csv_formula_protection(
    dep_manager: DependencyManager,
    tmp_path: Path,
) -> None:
    engine = SpreadsheetEngine(dep_manager)
    src_xlsx = tmp_path / "dados.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "Vendas"
    ws.append(["Cliente", "Valor", "Nota"])
    ws.append(["Ana", 150.5, "placeholder"])
    # Simula celula de texto maliciosa contendo payload de formula injection
    cell = ws["C2"]
    cell.value = "=CMD|' /C calc'!A0"
    cell.data_type = "s"
    ws.append(["Bruno", -25.0, "@SUM(A1:A2)"])
    ws2 = wb.create_sheet("Resumo")
    ws2.append(["Total", 125.5])
    wb.save(str(src_xlsx))

    assert engine.list_sheets(src_xlsx) == ["Vendas", "Resumo"]

    # XLSX -> CSV (protecao contra formula injection ativa!)
    csv_res = engine.convert(src_xlsx, tmp_path, "csv", {"sheet_name": "Vendas"}, _ctx())
    csv_text = csv_res.output_paths[0].read_text(encoding="utf-8")
    assert "'=CMD|" in csv_text
    assert "'@SUM(A1:A2)" in csv_text
    assert ",-25," in csv_text
    assert any("abas" in w.lower() for w in csv_res.warnings)

    # XLSX -> JSON, TSV, PDF
    json_res = engine.convert(src_xlsx, tmp_path, "json", {"sheet_name": "Resumo"}, _ctx())
    assert "125.5" in json_res.output_paths[0].read_text(encoding="utf-8")

    pdf_res = engine.convert(src_xlsx, tmp_path, "pdf", {}, _ctx())
    assert len(PdfReader(str(pdf_res.output_paths[0])).pages) >= 1

    # CSV -> XLSX
    xlsx_back = engine.convert(csv_res.output_paths[0], tmp_path / "back", "xlsx", {}, _ctx())
    assert xlsx_back.output_paths[0].is_file()


@pytest.mark.integration
def test_presentation_pptx_to_txt_pdf_and_slide_images(
    dep_manager: DependencyManager,
    tmp_path: Path,
) -> None:
    engine = PresentationEngine(dep_manager)
    src_pptx = tmp_path / "aula.pptx"
    prs = Presentation()
    s1 = prs.slides.add_slide(prs.slide_layouts[1])
    s1.shapes.title.text = "Slide 1 — Introdução"
    s1.placeholders[1].text = "Conteúdo inicial da apresentação"
    s2 = prs.slides.add_slide(prs.slide_layouts[1])
    s2.shapes.title.text = "Slide 2 — Conclusão"
    s2.placeholders[1].text = "Resumo final"
    prs.save(str(src_pptx))

    txt_res = engine.convert(src_pptx, tmp_path, "txt", {}, _ctx())
    txt_content = txt_res.output_paths[0].read_text(encoding="utf-8")
    assert "Introdução" in txt_content
    assert "Conclusão" in txt_content

    pdf_res = engine.convert(src_pptx, tmp_path, "pdf", {"slide_spec": "1"}, _ctx())
    assert len(PdfReader(str(pdf_res.output_paths[0])).pages) == 1

    img_res = engine.convert(src_pptx, tmp_path / "slides_png", "png", {}, _ctx())
    assert len(img_res.output_paths) == 2
    with Image.open(img_res.output_paths[0]) as im:
        assert im.width > 100


@pytest.mark.integration
def test_pdf_tools_full_suite(
    dep_manager: DependencyManager,
    tmp_path: Path,
) -> None:
    doc_engine = DocumentEngine(dep_manager)
    pdf_engine = PdfEngine()

    # Gera 2 PDFs base com texto real
    t1 = tmp_path / "doc1.txt"
    t1.write_text("Primeiro documento PDF de teste.\nLinha dois.", encoding="utf-8")
    t2 = tmp_path / "doc2.txt"
    t2.write_text("Segundo documento PDF de teste.", encoding="utf-8")

    pdf1 = doc_engine.convert(t1, tmp_path, "pdf", {}, _ctx()).output_paths[0]
    pdf2 = doc_engine.convert(t2, tmp_path, "pdf", {}, _ctx()).output_paths[0]

    # 1. Merge
    merged = pdf_engine.merge_pdfs([pdf1, pdf2], tmp_path, {"output_name": "unido"}, _ctx()).output_paths[0]
    assert len(PdfReader(str(merged)).pages) == 2

    # 2. Properties
    props = pdf_engine.inspect_properties(merged)
    assert props.page_count == 2
    assert props.is_encrypted is False

    # 3. Rotate, Watermark, Page Numbers, Compress
    rot = pdf_engine.rotate_pages(merged, tmp_path, 90, "1", {}, _ctx()).output_paths[0]
    assert int(PdfReader(str(rot)).pages[0].rotation or 0) == 90

    wm = pdf_engine.add_watermark(merged, tmp_path, "CONFIDENCIAL", {}, _ctx()).output_paths[0]
    assert len(PdfReader(str(wm)).pages) == 2

    num = pdf_engine.add_page_numbers(merged, tmp_path, {}, _ctx()).output_paths[0]
    assert "1 / 2" in (PdfReader(str(num)).pages[0].extract_text() or "")

    comp = pdf_engine.compress_pdf(merged, tmp_path, {}, _ctx())
    assert any("assinaturas digitais" in w.lower() for w in comp.warnings)

    # 4. Split, Extract, Reorder, Remove
    split_res = pdf_engine.split_pdf(merged, tmp_path / "split", {"pages_per_file": 1}, _ctx())
    assert len(split_res.output_paths) == 2

    ext_res = pdf_engine.extract_pages(merged, tmp_path, "2", {}, _ctx())
    assert len(PdfReader(str(ext_res.output_paths[0])).pages) == 1

    reord = pdf_engine.reorder_pages(merged, tmp_path, [2, 1], {}, _ctx()).output_paths[0]
    assert "Segundo" in (PdfReader(str(reord)).pages[0].extract_text() or "")

    rem = pdf_engine.remove_pages(merged, tmp_path, "1", {}, _ctx()).output_paths[0]
    assert len(PdfReader(str(rem)).pages) == 1

    # 5. PDF -> Images (pypdfium2) e Extract text
    imgs = pdf_engine.pdf_to_images(merged, tmp_path / "imgs", target_format="png", dpi=100, ctx=_ctx())
    assert len(imgs.output_paths) == 2

    txt_res = pdf_engine.extract_text(merged, tmp_path, ctx=_ctx())
    assert "Primeiro documento" in txt_res.output_paths[0].read_text(encoding="utf-8")

    # 6. Protecao AES-256 e abertura mediante senha correta / erro com senha errada
    prot = pdf_engine.protect_pdf(merged, tmp_path, user_password="SenhaForte123!", ctx=_ctx()).output_paths[0]
    assert pdf_engine.inspect_properties(prot).is_encrypted is True

    with pytest.raises(ValidationError):
        pdf_engine.extract_text(prot, tmp_path, password="Errada", ctx=_ctx())

    unlocked_txt = pdf_engine.extract_text(prot, tmp_path, password="SenhaForte123!", ctx=_ctx())
    assert "Primeiro documento" in unlocked_txt.output_paths[0].read_text(encoding="utf-8")


@pytest.mark.integration
@pytest.mark.security
def test_archive_engine_formats_passwords_and_zip_slip_blocking(
    dep_manager: DependencyManager,
    tmp_path: Path,
) -> None:
    engine = ArchiveEngine(dep_manager)
    src_dir = tmp_path / "files"
    src_dir.mkdir()
    f1 = src_dir / "nota.txt"
    f1.write_text("Conteúdo importante com acentuação!", encoding="utf-8")
    f2 = src_dir / "dados.json"
    f2.write_text('{"ok": true}', encoding="utf-8")

    # Recusa criacao de RAR
    with pytest.raises(ValidationError):
        engine.create_archive([f1], tmp_path, "rar", {}, _ctx())

    # ZIP com senha AES + listagem + integridade + extracao
    zip_res = engine.create_archive(
        [f1, f2],
        tmp_path / "out",
        "zip",
        {"archive_name": "pacote", "password": "Segredo!123", "compression_level": 6},
        _ctx(),
    )
    zip_path = zip_res.output_paths[0]
    entries = engine.list_contents(zip_path)
    assert len(entries) == 2
    assert all(e.is_encrypted for e in entries)

    ok, _ = engine.verify_integrity(zip_path, password="Segredo!123")
    assert ok is True

    ext_zip = engine.extract_archive(zip_path, tmp_path / "ext_zip", {"password": "Segredo!123"}, _ctx())
    assert len(ext_zip.output_paths) == 2

    # 7Z + TAR.GZ + reempacotamento (convert)
    z7_res = engine.create_archive([f1, f2], tmp_path / "out", "7z", {"archive_name": "sete"}, _ctx())
    ok7, _ = engine.verify_integrity(z7_res.output_paths[0])
    assert ok7 is True

    tgz_res = engine.create_archive([f1, f2], tmp_path / "out", "gz", {"archive_name": "tarball"}, _ctx())
    assert tgz_res.output_paths[0].name.endswith(".tar.gz")
    repack = engine.convert(tgz_res.output_paths[0], tmp_path / "repack", "zip", {}, _ctx())
    assert repack.output_paths[0].suffix == ".zip"

    # ATAQUE REAL: ZIP malicioso com Zip Slip (`../escapou.txt`) deve ser bloqueado!
    evil_zip = tmp_path / "evil_zipslip.zip"
    with zipfile.ZipFile(evil_zip, "w") as zf:
        zf.writestr("../escapou.txt", "MALICIOUS")

    target_extract = tmp_path / "safe_zone"
    target_extract.mkdir()
    with pytest.raises(SecurityError):
        engine.extract_archive(evil_zip, target_extract, {}, _ctx())
    assert not (tmp_path / "escapou.txt").exists()

    # ATAQUE REAL: TAR malicioso com symlink deve ser bloqueado!
    evil_tar = tmp_path / "evil_symlink.tar"
    with tarfile.open(evil_tar, "w") as tf:
        info = tarfile.TarInfo("link_malicioso")
        info.type = tarfile.SYMTYPE
        info.linkname = "C:\\Windows\\win.ini"
        tf.addfile(info)
    with pytest.raises(SecurityError):
        engine.extract_archive(evil_tar, target_extract, {}, _ctx())


@pytest.mark.integration
def test_ebooks_and_subtitles_and_conversion_service_batch(
    dep_manager: DependencyManager,
    tmp_path: Path,
) -> None:
    ebook_engine = EbookEngine(dep_manager)
    sub_engine = SubtitleEngine(dep_manager)

    # MD -> EPUB -> TXT / HTML / PDF
    src_md = tmp_path / "livro.md"
    src_md.write_text("# Capítulo 1\n\nEra uma vez no MediaForge.", encoding="utf-8")
    epub_res = ebook_engine.convert(src_md, tmp_path, "epub", {}, _ctx())
    epub_path = epub_res.output_paths[0]
    assert epub_path.is_file()

    epub_txt = ebook_engine.convert(epub_path, tmp_path, "txt", {}, _ctx())
    assert "Era uma vez" in epub_txt.output_paths[0].read_text(encoding="utf-8")

    epub_pdf = ebook_engine.convert(epub_path, tmp_path, "pdf", {}, _ctx())
    assert len(PdfReader(str(epub_pdf.output_paths[0])).pages) >= 1

    # EPUB com DRM (rights.xml) deve ser recusado
    drm_epub = tmp_path / "protegido.epub"
    with zipfile.ZipFile(drm_epub, "w") as zf:
        zf.writestr("META-INF/rights.xml", "<rights/>")
        zf.writestr("META-INF/container.xml", "<container/>")
    with pytest.raises(SecurityError):
        ebook_engine.convert(drm_epub, tmp_path, "txt", {}, _ctx())

    # Legendas: SRT -> VTT / ASS com shift de +2000ms e mudanca de encoding
    src_srt = tmp_path / "legenda.srt"
    src_srt.write_text(
        "1\n00:00:01,000 --> 00:00:03,000\nOlá mundo com acentuação!\n\n",
        encoding="utf-8",
    )
    vtt_res = sub_engine.convert(src_srt, tmp_path, "vtt", {"shift_ms": 2000}, _ctx())
    vtt_subs = pysubs2.load(str(vtt_res.output_paths[0]))
    assert vtt_subs[0].start == 3000

    ass_res = sub_engine.convert(src_srt, tmp_path, "ass", {"output_encoding": "utf-8"}, _ctx())
    assert ass_res.output_paths[0].is_file()

    # ConversionService orquestrando lote no TaskManager
    bus = EventBus()
    tm = TaskManager(event_bus=bus, max_concurrent_tasks=2)
    try:
        hw = HardwareDetector(dep_manager)
        svc = ConversionService(task_manager=tm, dep_manager=dep_manager, hw_detector=hw)
        tasks = svc.enqueue_batch([src_md, src_srt], tmp_path / "batch", "txt")
        assert len(tasks) == 2
        assert tm.wait_all(timeout=15.0)
        assert tasks[0].state == TaskState.COMPLETED
        # SRT -> TXT nao existe na matriz oficial, deve falhar de forma controlada!
        assert tasks[1].state == TaskState.ERROR
    finally:
        tm.shutdown()
