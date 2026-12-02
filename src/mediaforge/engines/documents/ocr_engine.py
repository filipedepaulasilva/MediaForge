"""Motor de OCR para PDFs digitalizados e imagens usando Tesseract CLI + pypdfium2."""

from __future__ import annotations

import logging
import tempfile
import urllib.parse
from pathlib import Path
from typing import Any

import pypdfium2 as pdfium
import requests
from pypdf import PdfReader, PdfWriter

from mediaforge.core.errors import ConversionError, SecurityError, ValidationError
from mediaforge.core.format_registry import normalize_ext
from mediaforge.models.task import TaskResult
from mediaforge.security.file_safety import promote_temp_to_final, staged_output_file
from mediaforge.security.subprocess_runner import run_subprocess
from mediaforge.security.validators import validate_input_file, validate_safe_argument
from mediaforge.services.dependency_manager import DependencyManager
from mediaforge.services.task_manager import TaskContext

logger = logging.getLogger(__name__)

TESSDATA_FAST_BASE_URL = "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main"
COMMON_OCR_LANGUAGES: dict[str, str] = {
    "por": "Português",
    "eng": "Inglês",
    "spa": "Espanhol",
    "fra": "Francês",
    "deu": "Alemão",
    "ita": "Italiano",
}


class OcrEngine:
    """Executa OCR em imagens e PDFs digitalizados via Tesseract CLI (suporte pt/en + idiomas extras)."""

    def __init__(self, dep_manager: DependencyManager) -> None:
        self._dep_manager = dep_manager

    def list_installed_languages(self) -> list[str]:
        """Consulta idiomas instalados no Tesseract e na pasta local tessdata."""
        info = self._dep_manager.get_cached_or_detect("tesseract")
        langs: set[str] = set()
        local_dir = self._dep_manager.get_tessdata_dir()
        for td in local_dir.glob("*.traineddata"):
            langs.add(td.stem)

        if info.is_available and info.executable_path is not None:
            try:
                res = run_subprocess([str(info.executable_path), "--list-langs"], timeout=10.0)
                for line in res.stdout.splitlines()[1:]:
                    clean = line.strip()
                    if clean and not clean.startswith("List of"):
                        langs.add(clean)
            except Exception as exc:
                logger.debug("Nao foi possivel listar idiomas do Tesseract: %s", exc)
        return sorted(langs)

    def install_language_pack(self, lang_code: str) -> Path:
        """Baixa pacote oficial `.traineddata` (tessdata_fast) para pasta local gravavel mediante confirmacao."""
        code = validate_safe_argument(lang_code.strip().lower(), field_name="idioma OCR")
        if not code.isalpha() or len(code) not in (3, 4):
            raise ValidationError(f"Código de idioma OCR inválido: '{lang_code}'. Use ex.: 'por', 'eng', 'spa'.")

        url = f"{TESSDATA_FAST_BASE_URL}/{code}.traineddata"
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme != "https" or parsed.hostname != "raw.githubusercontent.com":
            raise SecurityError("URL de pacote de idioma OCR inválida.")

        dest = self._dep_manager.get_tessdata_dir() / f"{code}.traineddata"
        with (
            requests.get(
                url,
                headers={"User-Agent": "MediaForge-OCR/1.0"},
                timeout=60,
                stream=True,
            ) as resp,
            dest.open("wb") as out,
        ):
            resp.raise_for_status()
            for chunk in resp.iter_content(chunk_size=128 * 1024):
                if chunk:
                    out.write(chunk)
        return dest

    def run_ocr(
        self,
        source_path: Path,
        output_dir: Path,
        *,
        languages: str = "por+eng",
        output_format: str = "txt",  # "txt" ou "pdf"
        dpi: int = 250,
        options: dict[str, Any] | None = None,
        ctx: TaskContext,
    ) -> TaskResult:
        """Executa OCR em PDF digitalizado ou imagem, gerando TXT ou PDF pesquisavel."""
        ctx.check_cancelled()
        opts = options or {}
        src = validate_input_file(source_path)
        tesseract_bin = self._dep_manager.require_executable("tesseract")
        lang_spec = validate_safe_argument(languages.strip() or "por+eng", field_name="languages")
        dst_ext = normalize_ext(output_format or "txt")
        if dst_ext not in {"txt", "pdf"}:
            raise ValidationError("Formato de saída de OCR inválido. Use 'txt' ou 'pdf'.")

        local_tessdata = self._dep_manager.get_tessdata_dir()
        tessdata_args: list[str] = []
        if any(local_tessdata.glob("*.traineddata")):
            tessdata_args = ["--tessdata-dir", str(local_tessdata)]

        src_ext = normalize_ext(src.suffix)
        with tempfile.TemporaryDirectory(prefix="mf_ocr_") as tmp_dir_str:
            tmp_dir = Path(tmp_dir_str)
            page_images: list[Path] = []
            if src_ext == "pdf":
                pdf = pdfium.PdfDocument(str(src), password=opts.get("password"))
                try:
                    scale = max(150, min(400, int(dpi))) / 72.0
                    for idx in range(len(pdf)):
                        ctx.check_cancelled()
                        bmp = pdf[idx].render(scale=scale)
                        img_path = tmp_dir / f"page_{idx + 1:04d}.png"
                        bmp.to_pil().save(img_path, format="PNG")
                        page_images.append(img_path)
                finally:
                    pdf.close()
            else:
                page_images.append(src)

            if not page_images:
                raise ConversionError("Nenhuma página encontrada para executar OCR.")

            if dst_ext == "txt":
                extracted_pages: list[str] = []
                for idx, img_p in enumerate(page_images, start=1):
                    ctx.check_cancelled()
                    out_base = tmp_dir / f"ocr_{idx:04d}"
                    cmd = [
                        str(tesseract_bin),
                        str(img_p),
                        str(out_base),
                        "-l",
                        lang_spec,
                        *tessdata_args,
                    ]
                    res = run_subprocess(cmd, cancel_event=ctx.cancel_event, timeout=180.0)
                    if res.returncode != 0:
                        raise ConversionError(
                            f"Tesseract OCR falhou na página {idx}. Verifique se os idiomas '{lang_spec}' estão instalados.",
                            details=res.stderr.strip()[-300:],
                        )
                    txt_file = Path(f"{out_base}.txt")
                    text = txt_file.read_text(encoding="utf-8", errors="replace").strip() if txt_file.is_file() else ""
                    extracted_pages.append(f"--- Página {idx} ---\n{text}")
                    ctx.report_progress(
                        percent=(idx / len(page_images)) * 92.0,
                        message=f"OCR concluído na página {idx}/{len(page_images)}",
                    )

                with staged_output_file(
                    output_dir,
                    src.stem,
                    "txt",
                    protected_sources=[src],
                    suffix_tag="_ocr",
                ) as (temp_path, desired_final):
                    ctx.register_temp_path(temp_path)
                    temp_path.write_text("\n\n".join(extracted_pages), encoding="utf-8")
                    final_path = promote_temp_to_final(temp_path, desired_final, protected_sources=[src])
            else:
                writer = PdfWriter()
                for idx, img_p in enumerate(page_images, start=1):
                    ctx.check_cancelled()
                    out_base = tmp_dir / f"ocr_pdf_{idx:04d}"
                    cmd = [
                        str(tesseract_bin),
                        str(img_p),
                        str(out_base),
                        "-l",
                        lang_spec,
                        *tessdata_args,
                        "pdf",
                    ]
                    res = run_subprocess(cmd, cancel_event=ctx.cancel_event, timeout=180.0)
                    if res.returncode != 0:
                        raise ConversionError(
                            f"Tesseract OCR falhou ao gerar PDF pesquisável na página {idx}.",
                            details=res.stderr.strip()[-300:],
                        )
                    part_pdf = Path(f"{out_base}.pdf")
                    part_reader = PdfReader(str(part_pdf))
                    for p in part_reader.pages:
                        writer.add_page(p)
                    ctx.report_progress(
                        percent=(idx / len(page_images)) * 92.0,
                        message=f"PDF pesquisável página {idx}/{len(page_images)}",
                    )

                with staged_output_file(
                    output_dir,
                    src.stem,
                    "pdf",
                    protected_sources=[src],
                    suffix_tag="_ocr",
                ) as (temp_path, desired_final):
                    ctx.register_temp_path(temp_path)
                    with temp_path.open("wb") as fh:
                        writer.write(fh)
                    final_path = promote_temp_to_final(temp_path, desired_final, protected_sources=[src])

        return TaskResult(
            output_paths=[final_path],
            summary=f"OCR ({lang_spec}) salvo em {final_path.name}",
            metadata={"pages_processed": len(page_images), "languages": lang_spec},
        )
