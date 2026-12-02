"""Modulo dedicado de Ferramentas PDF (Secao 9): merge, split, reorder, rotate, compress, watermark, numeracao, senha e renderizacao."""

from __future__ import annotations

import io
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pypdfium2 as pdfium
from pypdf import PdfReader, PdfWriter
from reportlab.lib.colors import Color
from reportlab.pdfgen import canvas

from mediaforge.core.errors import ConversionError, ValidationError
from mediaforge.core.format_registry import normalize_ext
from mediaforge.engines.base import ConversionEngine
from mediaforge.models.task import TaskResult
from mediaforge.security.file_safety import (
    build_output_path,
    ensure_writable_directory,
    promote_temp_to_final,
    staged_output_file,
)
from mediaforge.security.validators import validate_input_file
from mediaforge.services.task_manager import TaskContext


@dataclass(frozen=True)
class PdfProperties:
    """Propriedades inspecionadas de um arquivo PDF."""

    path: Path
    page_count: int
    is_encrypted: bool
    size_bytes: int
    title: str
    author: str
    subject: str
    creator: str
    producer: str


def parse_page_spec(spec: str, total_pages: int) -> list[int]:
    """Converte especificacao humana de paginas (ex: '1-3,5,7') em indices 0-based unicos e ordenados."""
    if total_pages <= 0:
        raise ValidationError("O PDF não possui páginas.")
    text = (spec or "").strip()
    if not text or text.lower() in {"all", "todas", "*"}:
        return list(range(total_pages))

    indices: list[int] = []
    seen: set[int] = set()
    for token in text.split(","):
        part = token.strip()
        if not part:
            continue
        if "-" in part:
            bounds = part.split("-", 1)
            try:
                start = int(bounds[0].strip())
                end = int(bounds[1].strip())
            except ValueError as exc:
                raise ValidationError(f"Intervalo de páginas inválido: '{part}'.") from exc
            if start < 1 or end > total_pages or start > end:
                raise ValidationError(
                    f"Intervalo '{part}' fora dos limites do documento (1 a {total_pages})."
                )
            for p in range(start - 1, end):
                if p not in seen:
                    seen.add(p)
                    indices.append(p)
        else:
            try:
                page_num = int(part)
            except ValueError as exc:
                raise ValidationError(f"Número de página inválido: '{part}'.") from exc
            if page_num < 1 or page_num > total_pages:
                raise ValidationError(
                    f"Página {page_num} fora dos limites do documento (1 a {total_pages})."
                )
            idx = page_num - 1
            if idx not in seen:
                seen.add(idx)
                indices.append(idx)

    if not indices:
        raise ValidationError("Nenhuma página válida foi selecionada.")
    return indices


def _open_pdf_reader(pdf_path: Path, password: str | None = None) -> PdfReader:
    """Abre um PDF com suporte a senha fornecida pelo usuario (sem quebra de senhas)."""
    validated = validate_input_file(pdf_path)
    try:
        reader = PdfReader(str(validated))
    except Exception as exc:
        raise ConversionError(
            f"Não foi possível abrir o PDF '{validated.name}'. O arquivo pode estar corrompido.",
            details=str(exc),
            cause=exc,
        ) from exc

    if reader.is_encrypted:
        if not password:
            raise ValidationError(
                f"O PDF '{validated.name}' está protegido por senha. Informe a senha correta para abri-lo."
            )
        status = reader.decrypt(password)
        if not status:
            raise ValidationError(
                f"Senha incorreta para o PDF '{validated.name}'. O MediaForge não realiza quebra de senhas."
            )
    return reader


def _validate_pdf_output(path: Path, *, password: str | None = None) -> int:
    reader = PdfReader(str(path))
    if reader.is_encrypted:
        if password:
            if not reader.decrypt(password):
                raise ConversionError("Falha ao validar PDF protegido gerado.")
        else:
            return 1
    count = len(reader.pages)
    if count < 1:
        raise ConversionError("O PDF gerado não contém páginas.")
    return count


class PdfEngine(ConversionEngine):
    """Motor completo de ferramentas PDF offline."""

    engine_name = "pdf"

    def convert(
        self,
        source_path: Path,
        output_dir: Path,
        target_format: str,
        options: dict[str, Any],
        ctx: TaskContext,
    ) -> TaskResult:
        """Implementa conversoes onde PDF e origem (pdf -> png/jpg/txt)."""
        dst = normalize_ext(target_format)
        if dst in {"png", "jpg", "jpeg"}:
            return self.pdf_to_images(
                source_path,
                output_dir,
                target_format=dst,
                dpi=int(options.get("dpi", 150)),
                page_spec=str(options.get("page_spec", "")),
                password=options.get("password"),
                ctx=ctx,
            )
        if dst == "txt":
            return self.extract_text(
                source_path,
                output_dir,
                password=options.get("password"),
                ctx=ctx,
            )
        raise ValidationError(f"Conversão PDF -> {dst.upper()} não pertence ao motor PDF.")

    def inspect_properties(self, source_path: Path, *, password: str | None = None) -> PdfProperties:
        """Consulta metadados e propriedades do PDF."""
        src = validate_input_file(source_path)
        reader = PdfReader(str(src))
        is_enc = bool(reader.is_encrypted)
        if is_enc and password:
            if not reader.decrypt(password):
                raise ValidationError("Senha incorreta para consultar o PDF.")
        elif is_enc:
            return PdfProperties(
                path=src,
                page_count=0,
                is_encrypted=True,
                size_bytes=src.stat().st_size,
                title="",
                author="",
                subject="",
                creator="",
                producer="",
            )

        meta = reader.metadata
        return PdfProperties(
            path=src,
            page_count=len(reader.pages),
            is_encrypted=is_enc,
            size_bytes=src.stat().st_size,
            title=str(getattr(meta, "title", "") or "") if meta else "",
            author=str(getattr(meta, "author", "") or "") if meta else "",
            subject=str(getattr(meta, "subject", "") or "") if meta else "",
            creator=str(getattr(meta, "creator", "") or "") if meta else "",
            producer=str(getattr(meta, "producer", "") or "") if meta else "",
        )

    def merge_pdfs(
        self,
        source_paths: list[Path],
        output_dir: Path,
        options: dict[str, Any],
        ctx: TaskContext,
    ) -> TaskResult:
        """Junta multiplos PDFs em um unico documento preservando os originais."""
        if len(source_paths) < 2:
            raise ValidationError("Selecione ao menos 2 arquivos PDF para juntar.")

        passwords: dict[str, str] = options.get("passwords") or {}
        writer = PdfWriter()
        total_pages = 0
        validated_sources: list[Path] = []

        for idx, path in enumerate(source_paths, start=1):
            ctx.check_cancelled()
            src = validate_input_file(path)
            validated_sources.append(src)
            reader = _open_pdf_reader(src, password=passwords.get(str(src)) or options.get("password"))
            for page in reader.pages:
                writer.add_page(page)
                total_pages += 1
            ctx.report_progress(
                percent=(idx / len(source_paths)) * 85.0,
                message=f"Adicionado {src.name} ({idx}/{len(source_paths)})",
            )

        base_name = str(options.get("output_name") or f"{validated_sources[0].stem}_merged")
        with staged_output_file(
            output_dir,
            base_name,
            "pdf",
            protected_sources=validated_sources,
        ) as (temp_path, desired_final):
            ctx.register_temp_path(temp_path)
            with temp_path.open("wb") as fh:
                writer.write(fh)
            pages = _validate_pdf_output(temp_path)
            final_path = promote_temp_to_final(
                temp_path,
                desired_final,
                protected_sources=validated_sources,
            )

        return TaskResult(
            output_paths=[final_path],
            summary=f"{len(validated_sources)} PDFs unidos ({pages} páginas) em {final_path.name}",
            metadata={"page_count": pages},
        )

    def split_pdf(
        self,
        source_path: Path,
        output_dir: Path,
        options: dict[str, Any],
        ctx: TaskContext,
    ) -> TaskResult:
        """Divide um PDF em paginas individuais ou por blocos/intervalos."""
        src = validate_input_file(source_path)
        reader = _open_pdf_reader(src, password=options.get("password"))
        total = len(reader.pages)
        safe_dir = ensure_writable_directory(output_dir)

        ranges_spec = str(options.get("ranges") or "").strip()
        groups: list[list[int]] = []
        if ranges_spec:
            for chunk in ranges_spec.split(";"):
                chunk = chunk.strip()
                if chunk:
                    groups.append(parse_page_spec(chunk, total))
        else:
            pages_per_file = max(1, int(options.get("pages_per_file", 1)))
            for start in range(0, total, pages_per_file):
                groups.append(list(range(start, min(start + pages_per_file, total))))

        outputs: list[Path] = []
        for idx, page_indices in enumerate(groups, start=1):
            ctx.check_cancelled()
            writer = PdfWriter()
            for p_idx in page_indices:
                writer.add_page(reader.pages[p_idx])
            with staged_output_file(
                safe_dir,
                f"{src.stem}_parte_{idx:03d}",
                "pdf",
                protected_sources=[src],
            ) as (temp_path, desired_final):
                ctx.register_temp_path(temp_path)
                with temp_path.open("wb") as fh:
                    writer.write(fh)
                _validate_pdf_output(temp_path)
                final_path = promote_temp_to_final(temp_path, desired_final, protected_sources=[src])
                outputs.append(final_path)
            ctx.report_progress(
                percent=(idx / len(groups)) * 100.0,
                message=f"Gerada parte {idx}/{len(groups)}",
            )

        return TaskResult(
            output_paths=outputs,
            summary=f"PDF dividido em {len(outputs)} arquivo(s).",
            metadata={"parts_count": len(outputs)},
        )

    def extract_pages(
        self,
        source_path: Path,
        output_dir: Path,
        page_spec: str,
        options: dict[str, Any],
        ctx: TaskContext,
    ) -> TaskResult:
        """Extrai apenas as paginas selecionadas para um novo PDF."""
        src = validate_input_file(source_path)
        reader = _open_pdf_reader(src, password=options.get("password"))
        indices = parse_page_spec(page_spec, len(reader.pages))

        writer = PdfWriter()
        for idx in indices:
            ctx.check_cancelled()
            writer.add_page(reader.pages[idx])

        with staged_output_file(
            output_dir,
            src.stem,
            "pdf",
            protected_sources=[src],
            suffix_tag="_extraido",
        ) as (temp_path, desired_final):
            ctx.register_temp_path(temp_path)
            with temp_path.open("wb") as fh:
                writer.write(fh)
            pages = _validate_pdf_output(temp_path)
            final_path = promote_temp_to_final(temp_path, desired_final, protected_sources=[src])

        return TaskResult(
            output_paths=[final_path],
            summary=f"{pages} página(s) extraída(s) para {final_path.name}",
            metadata={"page_count": pages},
        )

    def reorder_pages(
        self,
        source_path: Path,
        output_dir: Path,
        new_order_1based: list[int],
        options: dict[str, Any],
        ctx: TaskContext,
    ) -> TaskResult:
        """Reordena paginas do PDF conforme lista 1-based fornecida."""
        src = validate_input_file(source_path)
        reader = _open_pdf_reader(src, password=options.get("password"))
        total = len(reader.pages)
        if not new_order_1based:
            raise ValidationError("Informe a nova ordem das páginas.")

        writer = PdfWriter()
        for page_num in new_order_1based:
            ctx.check_cancelled()
            if page_num < 1 or page_num > total:
                raise ValidationError(f"Página {page_num} fora dos limites (1 a {total}).")
            writer.add_page(reader.pages[page_num - 1])

        with staged_output_file(
            output_dir,
            src.stem,
            "pdf",
            protected_sources=[src],
            suffix_tag="_reordenado",
        ) as (temp_path, desired_final):
            ctx.register_temp_path(temp_path)
            with temp_path.open("wb") as fh:
                writer.write(fh)
            pages = _validate_pdf_output(temp_path)
            final_path = promote_temp_to_final(temp_path, desired_final, protected_sources=[src])

        return TaskResult(
            output_paths=[final_path],
            summary=f"Páginas reordenadas em {final_path.name}",
            metadata={"page_count": pages},
        )

    def remove_pages(
        self,
        source_path: Path,
        output_dir: Path,
        pages_to_remove_spec: str,
        options: dict[str, Any],
        ctx: TaskContext,
    ) -> TaskResult:
        """Remove as paginas especificadas gerando um novo PDF."""
        src = validate_input_file(source_path)
        reader = _open_pdf_reader(src, password=options.get("password"))
        total = len(reader.pages)
        remove_set = set(parse_page_spec(pages_to_remove_spec, total))
        kept = [i for i in range(total) if i not in remove_set]
        if not kept:
            raise ValidationError("Não é possível remover todas as páginas do PDF.")

        writer = PdfWriter()
        for idx in kept:
            ctx.check_cancelled()
            writer.add_page(reader.pages[idx])

        with staged_output_file(
            output_dir,
            src.stem,
            "pdf",
            protected_sources=[src],
            suffix_tag="_sem_paginas",
        ) as (temp_path, desired_final):
            ctx.register_temp_path(temp_path)
            with temp_path.open("wb") as fh:
                writer.write(fh)
            pages = _validate_pdf_output(temp_path)
            final_path = promote_temp_to_final(temp_path, desired_final, protected_sources=[src])

        return TaskResult(
            output_paths=[final_path],
            summary=f"Removida(s) {len(remove_set)} página(s); salvo em {final_path.name}",
            metadata={"page_count": pages, "removed_count": len(remove_set)},
        )

    def rotate_pages(
        self,
        source_path: Path,
        output_dir: Path,
        angle: int,
        page_spec: str,
        options: dict[str, Any],
        ctx: TaskContext,
    ) -> TaskResult:
        """Rotaciona paginas selecionadas em multiplos de 90 graus."""
        if angle % 90 != 0:
            raise ValidationError("O ângulo de rotação de PDF deve ser múltiplo de 90° (90, 180 ou 270).")
        src = validate_input_file(source_path)
        reader = _open_pdf_reader(src, password=options.get("password"))
        targets = set(parse_page_spec(page_spec, len(reader.pages)))

        writer = PdfWriter()
        for idx, page in enumerate(reader.pages):
            ctx.check_cancelled()
            if idx in targets:
                page.rotate(angle)
            writer.add_page(page)

        with staged_output_file(
            output_dir,
            src.stem,
            "pdf",
            protected_sources=[src],
            suffix_tag=f"_rot{angle}",
        ) as (temp_path, desired_final):
            ctx.register_temp_path(temp_path)
            with temp_path.open("wb") as fh:
                writer.write(fh)
            pages = _validate_pdf_output(temp_path)
            final_path = promote_temp_to_final(temp_path, desired_final, protected_sources=[src])

        return TaskResult(
            output_paths=[final_path],
            summary=f"Rotacionada(s) {len(targets)} página(s) em {angle}°: {final_path.name}",
            metadata={"page_count": pages},
        )

    def pdf_to_images(
        self,
        source_path: Path,
        output_dir: Path,
        *,
        target_format: str = "png",
        dpi: int = 150,
        page_spec: str = "",
        password: str | None = None,
        ctx: TaskContext,
    ) -> TaskResult:
        """Renderiza paginas de um PDF para imagens PNG ou JPG usando pypdfium2."""
        src = validate_input_file(source_path)
        dst_ext = normalize_ext(target_format or "png")
        if dst_ext not in {"png", "jpg", "jpeg"}:
            raise ValidationError("Formato de imagem de página inválido. Use PNG ou JPG.")

        safe_dir = ensure_writable_directory(output_dir)
        scale = max(72, min(400, int(dpi))) / 72.0

        try:
            pdf = pdfium.PdfDocument(str(src), password=password)
        except Exception as exc:
            raise ConversionError(
                f"Não foi possível renderizar o PDF '{src.name}'. Verifique se está protegido por senha.",
                details=str(exc),
                cause=exc,
            ) from exc

        outputs: list[Path] = []
        try:
            total = len(pdf)
            indices = parse_page_spec(page_spec, total)
            for pos, page_idx in enumerate(indices, start=1):
                ctx.check_cancelled()
                page = pdf[page_idx]
                bitmap = page.render(scale=scale)
                pil_img = bitmap.to_pil()
                if dst_ext in {"jpg", "jpeg"} and pil_img.mode != "RGB":
                    pil_img = pil_img.convert("RGB")
                target = build_output_path(
                    safe_dir,
                    f"{src.stem}_p{page_idx + 1:03d}",
                    dst_ext,
                    protected_sources=[src],
                )
                pil_fmt = "PNG" if dst_ext == "png" else "JPEG"
                pil_img.save(target, format=pil_fmt, quality=90)
                outputs.append(target)
                ctx.report_progress(
                    percent=(pos / len(indices)) * 100.0,
                    message=f"Renderizada página {page_idx + 1}/{total}",
                )
        finally:
            pdf.close()

        return TaskResult(
            output_paths=outputs,
            summary=f"{len(outputs)} página(s) convertida(s) em {dst_ext.upper()}.",
            metadata={"image_count": len(outputs)},
        )

    def extract_text(
        self,
        source_path: Path,
        output_dir: Path,
        *,
        password: str | None = None,
        ctx: TaskContext,
    ) -> TaskResult:
        """Extrai o texto pesquisavel de todas as paginas do PDF."""
        src = validate_input_file(source_path)
        reader = _open_pdf_reader(src, password=password)
        chunks: list[str] = []
        total = len(reader.pages)
        for idx, page in enumerate(reader.pages, start=1):
            ctx.check_cancelled()
            text = (page.extract_text() or "").strip()
            chunks.append(f"--- Página {idx} ---\n{text}")
            ctx.report_progress(percent=(idx / max(1, total)) * 90.0, message=f"Extraindo página {idx}/{total}")

        full_text = "\n\n".join(chunks).strip()
        warnings: list[str] = []
        if not any(len(c.splitlines()) > 1 for c in chunks):
            warnings.append(
                "Pouco ou nenhum texto pesquisável foi encontrado; o PDF pode ser digitalizado e exigir OCR."
            )

        with staged_output_file(
            output_dir,
            src.stem,
            "txt",
            protected_sources=[src],
        ) as (temp_path, desired_final):
            ctx.register_temp_path(temp_path)
            temp_path.write_text(full_text or "(Sem texto pesquisável)", encoding="utf-8")
            final_path = promote_temp_to_final(temp_path, desired_final, protected_sources=[src])

        return TaskResult(
            output_paths=[final_path],
            summary=f"Texto extraído para {final_path.name}",
            warnings=warnings,
            metadata={"page_count": total, "char_count": len(full_text)},
        )

    def compress_pdf(
        self,
        source_path: Path,
        output_dir: Path,
        options: dict[str, Any],
        ctx: TaskContext,
    ) -> TaskResult:
        """Comprime streams e objetos duplicados de um PDF com aviso sobre assinaturas digitais."""
        src = validate_input_file(source_path)
        reader = _open_pdf_reader(src, password=options.get("password"))
        orig_size = src.stat().st_size

        writer = PdfWriter()
        total = len(reader.pages)
        for idx, page in enumerate(reader.pages, start=1):
            ctx.check_cancelled()
            writer.add_page(page)
            ctx.report_progress(percent=(idx / max(1, total)) * 60.0, message=f"Comprimindo página {idx}/{total}")

        for page in writer.pages:
            page.compress_content_streams(level=int(options.get("compression_level", 9)))

        if hasattr(writer, "compress_identical_objects"):
            writer.compress_identical_objects(remove_duplicates=True, remove_unreferenced=True)

        warnings = [
            "Aviso: a compressão/reconstrução de PDF pode invalidar assinaturas digitais existentes ou alterar formulários interativos."
        ]

        with staged_output_file(
            output_dir,
            src.stem,
            "pdf",
            protected_sources=[src],
            suffix_tag="_comprimido",
        ) as (temp_path, desired_final):
            ctx.register_temp_path(temp_path)
            with temp_path.open("wb") as fh:
                writer.write(fh)
            pages = _validate_pdf_output(temp_path)
            final_path = promote_temp_to_final(temp_path, desired_final, protected_sources=[src])

        new_size = final_path.stat().st_size
        return TaskResult(
            output_paths=[final_path],
            summary=f"PDF salvo em {final_path.name} ({orig_size // 1024} KB → {new_size // 1024} KB)",
            warnings=warnings,
            metadata={"original_bytes": orig_size, "compressed_bytes": new_size, "page_count": pages},
        )

    def add_watermark(
        self,
        source_path: Path,
        output_dir: Path,
        watermark_text: str,
        options: dict[str, Any],
        ctx: TaskContext,
    ) -> TaskResult:
        """Aplica marca-d'agua textual semitransparente sobre as paginas do PDF."""
        text = watermark_text.strip()
        if not text:
            raise ValidationError("Informe o texto da marca-d'água.")

        src = validate_input_file(source_path)
        reader = _open_pdf_reader(src, password=options.get("password"))
        opacity = max(0.05, min(0.8, float(options.get("opacity", 0.22))))
        font_size = max(12, min(120, int(options.get("font_size", 42))))

        writer = PdfWriter()
        total = len(reader.pages)
        for idx, page in enumerate(reader.pages, start=1):
            ctx.check_cancelled()
            w = float(page.mediabox.width)
            h = float(page.mediabox.height)
            overlay_buf = io.BytesIO()
            c = canvas.Canvas(overlay_buf, pagesize=(w, h))
            c.saveState()
            c.setFillColor(Color(0.35, 0.35, 0.35, alpha=opacity))
            c.setFont("Helvetica-Bold", font_size)
            c.translate(w / 2.0, h / 2.0)
            c.rotate(45)
            c.drawCentredString(0, 0, text)
            c.restoreState()
            c.save()
            overlay_buf.seek(0)
            overlay_page = PdfReader(overlay_buf).pages[0]
            added_page = writer.add_page(page)
            added_page.merge_page(overlay_page)
            ctx.report_progress(percent=(idx / max(1, total)) * 90.0, message=f"Aplicando marca-d'água {idx}/{total}")

        with staged_output_file(
            output_dir,
            src.stem,
            "pdf",
            protected_sources=[src],
            suffix_tag="_marca_dagua",
        ) as (temp_path, desired_final):
            ctx.register_temp_path(temp_path)
            with temp_path.open("wb") as fh:
                writer.write(fh)
            pages = _validate_pdf_output(temp_path)
            final_path = promote_temp_to_final(temp_path, desired_final, protected_sources=[src])

        return TaskResult(
            output_paths=[final_path],
            summary=f"Marca-d'água aplicada em {pages} página(s): {final_path.name}",
            warnings=["A edição do PDF pode invalidar assinaturas digitais existentes."],
            metadata={"page_count": pages},
        )

    def add_page_numbers(
        self,
        source_path: Path,
        output_dir: Path,
        options: dict[str, Any],
        ctx: TaskContext,
    ) -> TaskResult:
        """Adiciona numeracao de paginas no rodape do PDF."""
        src = validate_input_file(source_path)
        reader = _open_pdf_reader(src, password=options.get("password"))
        fmt_template = str(options.get("template") or "{n} / {total}")
        start_number = int(options.get("start_number", 1))

        writer = PdfWriter()
        total = len(reader.pages)
        for idx, page in enumerate(reader.pages, start=1):
            ctx.check_cancelled()
            w = float(page.mediabox.width)
            h = float(page.mediabox.height)
            overlay_buf = io.BytesIO()
            c = canvas.Canvas(overlay_buf, pagesize=(w, h))
            c.setFont("Helvetica", 10)
            c.setFillColor(Color(0.2, 0.2, 0.2, alpha=0.85))
            label = fmt_template.format(n=start_number + idx - 1, total=total)
            c.drawCentredString(w / 2.0, 20.0, label)
            c.save()
            overlay_buf.seek(0)
            added_page = writer.add_page(page)
            added_page.merge_page(PdfReader(overlay_buf).pages[0])
            ctx.report_progress(percent=(idx / max(1, total)) * 90.0, message=f"Numerando página {idx}/{total}")

        with staged_output_file(
            output_dir,
            src.stem,
            "pdf",
            protected_sources=[src],
            suffix_tag="_numerado",
        ) as (temp_path, desired_final):
            ctx.register_temp_path(temp_path)
            with temp_path.open("wb") as fh:
                writer.write(fh)
            pages = _validate_pdf_output(temp_path)
            final_path = promote_temp_to_final(temp_path, desired_final, protected_sources=[src])

        return TaskResult(
            output_paths=[final_path],
            summary=f"Numeração adicionada em {pages} página(s): {final_path.name}",
            metadata={"page_count": pages},
        )

    def protect_pdf(
        self,
        source_path: Path,
        output_dir: Path,
        *,
        user_password: str,
        owner_password: str | None = None,
        current_password: str | None = None,
        ctx: TaskContext,
    ) -> TaskResult:
        """Protege um PDF com criptografia AES-256 usando a senha definida pelo usuario."""
        if not user_password:
            raise ValidationError("Informe uma senha para proteger o PDF.")
        src = validate_input_file(source_path)
        reader = _open_pdf_reader(src, password=current_password)

        writer = PdfWriter()
        for page in reader.pages:
            ctx.check_cancelled()
            writer.add_page(page)
        writer.encrypt(
            user_password=user_password,
            owner_password=owner_password or user_password,
            algorithm="AES-256",
        )

        with staged_output_file(
            output_dir,
            src.stem,
            "pdf",
            protected_sources=[src],
            suffix_tag="_protegido",
        ) as (temp_path, desired_final):
            ctx.register_temp_path(temp_path)
            with temp_path.open("wb") as fh:
                writer.write(fh)
            pages = _validate_pdf_output(temp_path, password=user_password)
            final_path = promote_temp_to_final(temp_path, desired_final, protected_sources=[src])

        return TaskResult(
            output_paths=[final_path],
            summary=f"PDF protegido com AES-256: {final_path.name}",
            metadata={"page_count": pages, "encrypted": True},
        )
