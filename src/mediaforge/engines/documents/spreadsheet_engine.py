"""Motor de planilhas (XLSX, CSV, TSV, ODS, JSON, PDF; XLS via LibreOffice) com protecao contra CSV Injection."""

from __future__ import annotations

import csv
import io
import json
import zipfile
from pathlib import Path
from typing import Any

import openpyxl
from defusedxml import ElementTree as DefusedET
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle

from mediaforge.core.errors import ConversionError, ValidationError
from mediaforge.core.format_registry import normalize_ext
from mediaforge.engines.base import ConversionEngine
from mediaforge.engines.documents.document_engine import (
    DocumentEngine,
    _get_pdf_font_name,
    read_text_with_encoding,
)
from mediaforge.models.task import TaskResult
from mediaforge.security.csv_guard import sanitize_csv_row
from mediaforge.security.file_safety import promote_temp_to_final, staged_output_file
from mediaforge.security.validators import validate_input_file
from mediaforge.services.dependency_manager import DependencyManager
from mediaforge.services.task_manager import TaskContext


def _read_ods_sheets(ods_path: Path) -> dict[str, list[list[Any]]]:
    """Le abas e celulas de uma planilha ODS via defusedxml (sem executar macros)."""
    with zipfile.ZipFile(ods_path, "r") as zf:
        if "content.xml" not in zf.namelist():
            raise ConversionError("Planilha ODS inválida: content.xml ausente.")
        root = DefusedET.fromstring(zf.read("content.xml"))

    sheets: dict[str, list[list[Any]]] = {}
    ns_table = "urn:oasis:names:tc:opendocument:xmlns:table:1.0"
    for table in root.iter(f"{{{ns_table}}}table"):
        name = table.attrib.get(f"{{{ns_table}}}name", f"Sheet{len(sheets) + 1}")
        rows: list[list[Any]] = []
        for row_el in table.findall(f"{{{ns_table}}}table-row"):
            row_vals: list[Any] = []
            for cell in row_el.findall(f"{{{ns_table}}}table-cell"):
                repeat = int(cell.attrib.get(f"{{{ns_table}}}number-columns-repeated", "1"))
                text = " ".join(t.strip() for t in cell.itertext() if t and t.strip())
                # Evita expandir colunas vazias infinitas do ODS
                if repeat > 100 and not text:
                    continue
                row_vals.extend([text] * min(repeat, 256))
            while row_vals and row_vals[-1] == "":
                row_vals.pop()
            if row_vals:
                rows.append(row_vals)
        sheets[name] = rows
    return sheets


class SpreadsheetEngine(ConversionEngine):
    """Conversor seguro de planilhas tabulares sem execucao de macros."""

    engine_name = "spreadsheet"

    def __init__(self, dep_manager: DependencyManager) -> None:
        self._dep_manager = dep_manager

    def list_sheets(self, source_path: Path) -> list[str]:
        """Lista os nomes das abas de XLSX ou ODS."""
        src = validate_input_file(source_path)
        ext = normalize_ext(src.suffix)
        if ext == "xlsx":
            wb = openpyxl.load_workbook(str(src), read_only=True, data_only=True)
            try:
                return list(wb.sheetnames)
            finally:
                wb.close()
        if ext == "ods":
            return list(_read_ods_sheets(src).keys())
        return [src.stem]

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
        warnings: list[str] = ["Macros nunca são executadas durante a conversão."]

        if src_ext == "xls":
            doc_engine = DocumentEngine(self._dep_manager)
            return doc_engine._convert_via_libreoffice(src, output_dir, dst_ext, ctx, warnings)

        ctx.report_progress(percent=15.0, message=f"Lendo planilha {src.name}...")
        sheets = self._read_sheets(src, src_ext, options)
        if not sheets:
            raise ValidationError("A planilha não contém dados tabulares legíveis.")

        selected_sheet = str(options.get("sheet_name") or "").strip()
        if selected_sheet:
            if selected_sheet not in sheets:
                raise ValidationError(f"Aba '{selected_sheet}' não encontrada na planilha.")
            active_sheet_name = selected_sheet
        else:
            active_sheet_name = next(iter(sheets.keys()))

        rows = sheets[active_sheet_name]
        if len(sheets) > 1 and dst_ext in {"csv", "tsv", "json", "pdf"}:
            warnings.append(
                f"A planilha possui {len(sheets)} abas; exportada a aba '{active_sheet_name}'. "
                "Demais abas, gráficos, fórmulas e estilos não são mantidos neste formato."
            )
        elif dst_ext in {"csv", "tsv", "json"}:
            warnings.append("Fórmulas (se houver), gráficos e estilos visuais não são preservados em formatos tabulares simples.")

        csv_protection = bool(options.get("csv_formula_protection", True))
        encoding = str(options.get("encoding") or "utf-8")
        delimiter = str(options.get("delimiter") or ("\t" if dst_ext == "tsv" else ","))

        ctx.report_progress(percent=60.0, message=f"Exportando para {dst_ext.upper()}...")

        if dst_ext in {"csv", "tsv"}:
            with staged_output_file(output_dir, src.stem, dst_ext, protected_sources=[src]) as (tmp_f, desired):
                ctx.register_temp_path(tmp_f)
                buf = io.StringIO()
                writer = csv.writer(buf, delimiter=delimiter, lineterminator="\n")
                for row in rows:
                    writer.writerow(sanitize_csv_row(row, enabled=csv_protection))
                tmp_f.write_text(buf.getvalue(), encoding=encoding, errors="replace")
                final_path = promote_temp_to_final(tmp_f, desired, protected_sources=[src])
            return TaskResult(
                output_paths=[final_path],
                summary=f"Exportado {len(rows)} linha(s) para {final_path.name}",
                warnings=warnings,
                metadata={"row_count": len(rows), "sheet_name": active_sheet_name},
            )

        if dst_ext == "json":
            if len(rows) >= 2:
                headers = [str(h or f"col_{i + 1}") for i, h in enumerate(rows[0])]
                records = [
                    {headers[i]: (row[i] if i < len(row) else "") for i in range(len(headers))}
                    for row in rows[1:]
                ]
            elif len(rows) == 1:
                records = [{f"col_{i + 1}": val for i, val in enumerate(rows[0])}]
            else:
                records = []
            with staged_output_file(output_dir, src.stem, "json", protected_sources=[src]) as (tmp_f, desired):
                ctx.register_temp_path(tmp_f)
                tmp_f.write_text(json.dumps(records, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
                final_path = promote_temp_to_final(tmp_f, desired, protected_sources=[src])
            return TaskResult(
                output_paths=[final_path],
                summary=f"JSON tabular salvo em {final_path.name} ({len(records)} registro(s))",
                warnings=warnings,
                metadata={"record_count": len(records)},
            )

        if dst_ext == "xlsx":
            wb = openpyxl.Workbook()
            first = True
            for sheet_name, sheet_rows in sheets.items():
                ws = wb.active if first else wb.create_sheet()
                first = False
                if ws is not None:
                    ws.title = sheet_name[:31] or "Sheet1"
                    for r in sheet_rows:
                        ws.append(["" if v is None else v for v in r])
            with staged_output_file(output_dir, src.stem, "xlsx", protected_sources=[src]) as (tmp_f, desired):
                ctx.register_temp_path(tmp_f)
                wb.save(str(tmp_f))
                # Validacao independente
                check_wb = openpyxl.load_workbook(str(tmp_f), read_only=True)
                check_wb.close()
                final_path = promote_temp_to_final(tmp_f, desired, protected_sources=[src])
            return TaskResult(
                output_paths=[final_path],
                summary=f"Planilha XLSX salva em {final_path.name}",
                warnings=warnings,
                metadata={"sheet_count": len(sheets)},
            )

        if dst_ext == "pdf":
            with staged_output_file(output_dir, src.stem, "pdf", protected_sources=[src]) as (tmp_f, desired):
                ctx.register_temp_path(tmp_f)
                self._render_table_pdf(rows, tmp_f, title=f"{src.stem} - {active_sheet_name}")
                pages = len(PdfReader(str(tmp_f)).pages)
                final_path = promote_temp_to_final(tmp_f, desired, protected_sources=[src])
            return TaskResult(
                output_paths=[final_path],
                summary=f"Planilha exportada para PDF ({pages} página(s)): {final_path.name}",
                warnings=warnings,
                metadata={"page_count": pages},
            )

        raise ValidationError(f"Conversão de planilha '{src_ext}' -> '{dst_ext}' não suportada.")

    def _read_sheets(
        self,
        src: Path,
        src_ext: str,
        options: dict[str, Any],
    ) -> dict[str, list[list[Any]]]:
        if src_ext == "xlsx":
            wb = openpyxl.load_workbook(str(src), read_only=True, data_only=True)
            try:
                out: dict[str, list[list[Any]]] = {}
                for name in wb.sheetnames:
                    ws = wb[name]
                    out[name] = [list(row) for row in ws.iter_rows(values_only=True)]
                return out
            finally:
                wb.close()
        if src_ext == "ods":
            return _read_ods_sheets(src)
        if src_ext in {"csv", "tsv"}:
            delim = str(options.get("input_delimiter") or ("\t" if src_ext == "tsv" else ","))
            text = read_text_with_encoding(src, encoding=options.get("input_encoding"))
            reader = csv.reader(io.StringIO(text), delimiter=delim)
            return {src.stem: list(reader)}
        if src_ext == "json":
            raw = json.loads(read_text_with_encoding(src))
            if isinstance(raw, list) and raw and isinstance(raw[0], dict):
                keys = list(dict.fromkeys(k for item in raw if isinstance(item, dict) for k in item))
                rows: list[list[Any]] = [keys]
                for item in raw:
                    if isinstance(item, dict):
                        rows.append([item.get(k, "") for k in keys])
                return {src.stem: rows}
            if isinstance(raw, list):
                return {src.stem: [list(r) if isinstance(r, list) else [r] for r in raw]}
            raise ValidationError("JSON não contém lista tabular convertível.")
        raise ValidationError(f"Formato de planilha de entrada não suportado: '{src_ext}'.")

    @staticmethod
    def _render_table_pdf(rows: list[list[Any]], output_pdf: Path, *, title: str) -> None:
        font_name = _get_pdf_font_name()
        doc = SimpleDocTemplate(
            str(output_pdf),
            pagesize=landscape(A4),
            leftMargin=1.2 * cm,
            rightMargin=1.2 * cm,
            topMargin=1.2 * cm,
            bottomMargin=1.2 * cm,
            title=title,
        )
        max_cols = max((len(r) for r in rows), default=1)
        max_cols = min(max_cols, 16)
        normalized = [
            [str(r[i] if i < len(r) and r[i] is not None else "")[:80] for i in range(max_cols)]
            for r in rows[:2000]
        ] or [["(Planilha vazia)"]]

        table = Table(normalized, repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("FONTNAME", (0, 0), (-1, -1), font_name),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        doc.build([table])
