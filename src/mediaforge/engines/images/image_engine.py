"""Motor completo de imagens offline: Pillow + pillow-heif + QtSvg (SVG -> raster)."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps
from pypdf import PdfReader

from mediaforge.core.constants import DEFAULT_MAX_IMAGE_PIXELS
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

logger = logging.getLogger(__name__)

# Limite contra decompression bombs em imagens
Image.MAX_IMAGE_PIXELS = DEFAULT_MAX_IMAGE_PIXELS

_HEIF_REGISTERED = False


def _ensure_heif_registered() -> bool:
    global _HEIF_REGISTERED
    if _HEIF_REGISTERED:
        return True
    try:
        import pillow_heif  # noqa: PLC0415

        pillow_heif.register_heif_opener()
        if hasattr(pillow_heif, "register_avif_opener"):
            pillow_heif.register_avif_opener()
        _HEIF_REGISTERED = True
        return True
    except Exception as exc:  # pragma: no cover - fallback defensivo
        logger.warning("pillow-heif indisponivel: %s", exc)
        return False


_PIL_FORMAT_MAP: dict[str, str] = {
    "jpg": "JPEG",
    "jpeg": "JPEG",
    "png": "PNG",
    "webp": "WEBP",
    "avif": "AVIF",
    "heic": "HEIF",
    "heif": "HEIF",
    "bmp": "BMP",
    "tiff": "TIFF",
    "gif": "GIF",
    "ico": "ICO",
    "tga": "TGA",
    "ppm": "PPM",
    "pdf": "PDF",
}

_NO_ALPHA_FORMATS = frozenset({"jpg", "jpeg", "bmp", "ppm", "pdf"})


def _flatten_alpha(img: Image.Image, bg_rgb: tuple[int, int, int] = (255, 255, 255)) -> Image.Image:
    """Achata transparencia em fundo solido para formatos sem canal alfa (ex: JPEG/BMP/PDF)."""
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        background = Image.new("RGB", rgba.size, bg_rgb)
        background.paste(rgba, mask=rgba.split()[3])
        return background
    if img.mode != "RGB":
        return img.convert("RGB")
    return img


def _rasterize_svg_to_pil(svg_path: Path, width: int | None = None, height: int | None = None) -> Image.Image:
    """Rasteriza arquivo SVG para imagem PIL usando PySide6.QtSvg (sem GTK/Cairo)."""
    from PySide6.QtCore import QByteArray, QRectF  # noqa: PLC0415
    from PySide6.QtGui import QGuiApplication, QImage, QPainter, Qt  # noqa: PLC0415
    from PySide6.QtSvg import QSvgRenderer  # noqa: PLC0415

    # Garante instancia QGuiApplication em contextos headless/CLI
    app = QGuiApplication.instance()
    created_app = False
    if app is None:
        app = QGuiApplication([])
        created_app = True

    try:
        raw_bytes = svg_path.read_bytes()
        renderer = QSvgRenderer(QByteArray(raw_bytes))
        if not renderer.isValid():
            raise ValidationError(f"Arquivo SVG inválido ou malformado: {svg_path.name}")

        default_size = renderer.defaultSize()
        base_w = max(1, default_size.width())
        base_h = max(1, default_size.height())

        if width and height:
            out_w, out_h = int(width), int(height)
        elif width:
            out_w = int(width)
            out_h = max(1, round(base_h * (out_w / base_w)))
        elif height:
            out_h = int(height)
            out_w = max(1, round(base_w * (out_h / base_h)))
        else:
            out_w = max(base_w, 512) if max(base_w, base_h) < 64 else base_w
            out_h = max(1, round(base_h * (out_w / base_w)))

        if out_w * out_h > DEFAULT_MAX_IMAGE_PIXELS:
            raise ValidationError("Dimensões solicitadas para rasterização SVG excedem o limite seguro.")

        qimg = QImage(out_w, out_h, QImage.Format.Format_RGBA8888)
        qimg.fill(Qt.GlobalColor.transparent)
        painter = QPainter(qimg)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            renderer.render(painter, QRectF(0, 0, out_w, out_h))
        finally:
            painter.end()

        buf = qimg.constBits()
        return Image.frombuffer("RGBA", (out_w, out_h), bytes(buf), "raw", "RGBA", 0, 1).copy()
    finally:
        if created_app and app is not None:
            app.quit()


class ImageEngine(ConversionEngine):
    """Motor universal de imagens (conversao, compressao, edicao, ICO, GIF->quadros, Imagens->PDF)."""

    engine_name = "image"

    def convert(
        self,
        source_path: Path,
        output_dir: Path,
        target_format: str,
        options: dict[str, Any],
        ctx: TaskContext,
    ) -> TaskResult:
        """Converte/processa uma imagem preservando o original e validando a saida."""
        ctx.check_cancelled()
        _ensure_heif_registered()

        src = validate_input_file(source_path)
        src_ext = normalize_ext(src.suffix)
        dst_ext = normalize_ext(target_format)

        if dst_ext not in _PIL_FORMAT_MAP:
            raise ValidationError(f"Formato de destino de imagem não suportado: '{dst_ext}'.")

        warnings: list[str] = []
        if src_ext == "psd":
            warnings.append("Leitura básica da imagem composta do PSD; camadas não são preservadas.")

        ctx.report_progress(percent=10.0, message=f"Carregando {src.name}...", stage="loading")

        if src_ext == "svg":
            img = _rasterize_svg_to_pil(
                src,
                width=options.get("width") or options.get("svg_width"),
                height=options.get("height") or options.get("svg_height"),
            )
            exif_bytes = None
        else:
            try:
                with Image.open(src) as opened:
                    opened.load()
                    exif_bytes = opened.info.get("exif")
                    img = opened.copy()
            except Exception as exc:
                raise ConversionError(
                    f"Não foi possível abrir a imagem '{src.name}'. O arquivo pode estar corrompido.",
                    details=str(exc),
                    cause=exc,
                ) from exc

        ctx.check_cancelled()
        ctx.report_progress(percent=35.0, message="Aplicando transformações...", stage="processing")

        # 1. Correcao de orientacao EXIF
        if bool(options.get("fix_exif_orientation", True)):
            img = ImageOps.exif_transpose(img)

        # 2. Recorte (left, top, right, bottom)
        crop_box = options.get("crop_box")
        if crop_box and len(crop_box) == 4:
            left, top, right, bottom = (int(v) for v in crop_box)
            if right <= left or bottom <= top:
                raise ValidationError("Coordenadas de recorte inválidas.")
            img = img.crop((left, top, min(right, img.width), min(bottom, img.height)))

        # 3. Rotacao
        rotation = options.get("rotation")
        if rotation and float(rotation) % 360 != 0:
            img = img.rotate(-float(rotation), expand=True, resample=Image.Resampling.BICUBIC)

        # 4. Redimensionamento
        target_w = options.get("width")
        target_h = options.get("height")
        max_w = options.get("max_width")
        max_h = options.get("max_height")
        keep_aspect = bool(options.get("keep_aspect", True))

        if src_ext != "svg" and (target_w or target_h):
            w = int(target_w) if target_w else None
            h = int(target_h) if target_h else None
            if w and h and not keep_aspect:
                img = img.resize((w, h), Image.Resampling.LANCZOS)
            elif w and h:
                img.thumbnail((w, h), Image.Resampling.LANCZOS)
            elif w:
                ratio = w / max(1, img.width)
                img = img.resize((w, max(1, round(img.height * ratio))), Image.Resampling.LANCZOS)
            elif h:
                ratio = h / max(1, img.height)
                img = img.resize((max(1, round(img.width * ratio)), h), Image.Resampling.LANCZOS)
        elif max_w or max_h:
            mw = int(max_w) if max_w else img.width
            mh = int(max_h) if max_h else img.height
            if img.width > mw or img.height > mh:
                img.thumbnail((mw, mh), Image.Resampling.LANCZOS)

        had_alpha = img.mode in ("RGBA", "LA") or (
            img.mode == "P" and "transparency" in img.info
        )

        # 5. Escala de cinza
        if bool(options.get("grayscale", False)):
            if img.mode in ("RGBA", "LA") and dst_ext not in _NO_ALPHA_FORMATS:
                alpha = img.getchannel("A")
                gray = ImageOps.grayscale(img)
                img = Image.merge("LA", (gray, alpha))
            else:
                if had_alpha and dst_ext in _NO_ALPHA_FORMATS:
                    img = _flatten_alpha(img)
                img = ImageOps.grayscale(img)

        # 6. Compatibilidade de canal alfa
        if dst_ext in _NO_ALPHA_FORMATS:
            if had_alpha:
                warnings.append(
                    f"Formato {dst_ext.upper()} não suporta transparência; áreas transparentes receberam fundo branco."
                )
            if img.mode != "L":
                img = _flatten_alpha(img)
        elif dst_ext == "ppm" and img.mode != "RGB":
            img = _flatten_alpha(img)

        strip_exif = bool(options.get("strip_exif", False))
        quality = max(1, min(100, int(options.get("quality", 88))))
        dpi = options.get("dpi")
        suffix_tag = str(options.get("suffix_tag", ""))

        ctx.report_progress(percent=70.0, message=f"Gravando {dst_ext.upper()}...", stage="saving")
        with staged_output_file(
            output_dir,
            src.stem,
            dst_ext,
            protected_sources=[src],
            suffix_tag=suffix_tag,
        ) as (temp_path, desired_final):
            ctx.register_temp_path(temp_path)
            save_kwargs: dict[str, Any] = {}
            pil_fmt = _PIL_FORMAT_MAP[dst_ext]

            if dst_ext in {"jpg", "jpeg"}:
                save_kwargs["quality"] = quality
                save_kwargs["optimize"] = True
                if not strip_exif and exif_bytes:
                    save_kwargs["exif"] = exif_bytes
            elif dst_ext == "webp":
                save_kwargs["quality"] = quality
                save_kwargs["method"] = 4
                if bool(options.get("lossless", False)):
                    save_kwargs["lossless"] = True
                if not strip_exif and exif_bytes:
                    save_kwargs["exif"] = exif_bytes
            elif dst_ext in {"avif", "heic", "heif"}:
                save_kwargs["quality"] = quality
                if not strip_exif and exif_bytes:
                    save_kwargs["exif"] = exif_bytes
            elif dst_ext == "png":
                save_kwargs["optimize"] = bool(options.get("optimize", True))
                save_kwargs["compress_level"] = int(options.get("compress_level", 6))
            elif dst_ext == "ico":
                raw_sizes = options.get("ico_sizes") or [16, 24, 32, 48, 64, 128, 256]
                save_kwargs["sizes"] = [(int(s), int(s)) for s in raw_sizes]
            elif dst_ext == "pdf":
                save_kwargs["resolution"] = float(dpi or 150.0)

            if dpi and dst_ext in {"jpg", "jpeg", "png", "tiff", "bmp"}:
                dpi_val = float(dpi)
                save_kwargs["dpi"] = (dpi_val, dpi_val)

            try:
                img.save(temp_path, format=pil_fmt, **save_kwargs)
            except Exception as exc:
                raise ConversionError(
                    f"Falha ao salvar '{src.name}' no formato {dst_ext.upper()}.",
                    details=str(exc),
                    cause=exc,
                ) from exc

            ctx.report_progress(percent=92.0, message="Validando saída...", stage="verifying")
            self._validate_output(temp_path, dst_ext)
            final_path = promote_temp_to_final(
                temp_path,
                desired_final,
                protected_sources=[src],
            )

        return TaskResult(
            output_paths=[final_path],
            summary=f"Imagem salva em {final_path.name} ({img.width}x{img.height})",
            warnings=warnings,
            metadata={
                "width": img.width,
                "height": img.height,
                "mode": img.mode,
                "format": dst_ext,
                "size_bytes": final_path.stat().st_size,
            },
        )

    def images_to_pdf(
        self,
        image_paths: list[Path],
        output_dir: Path,
        options: dict[str, Any],
        ctx: TaskContext,
    ) -> TaskResult:
        """Combina uma ou mais imagens em um unico arquivo PDF preservando os originais."""
        if not image_paths:
            raise ValidationError("Selecione ao menos uma imagem para gerar PDF.")
        _ensure_heif_registered()

        validated = [validate_input_file(p) for p in image_paths]
        pages: list[Image.Image] = []
        total = len(validated)
        for idx, path in enumerate(validated, start=1):
            ctx.check_cancelled()
            ctx.report_progress(
                percent=(idx / total) * 70.0,
                message=f"Preparando imagem {idx}/{total}...",
                current_item=idx,
                total_items=total,
            )
            ext = normalize_ext(path.suffix)
            if ext == "svg":
                img = _rasterize_svg_to_pil(path)
            else:
                with Image.open(path) as opened:
                    opened.load()
                    img = ImageOps.exif_transpose(opened.copy())
            pages.append(_flatten_alpha(img))

        base_name = str(options.get("output_name") or f"{validated[0].stem}_images")
        with staged_output_file(
            output_dir,
            base_name,
            "pdf",
            protected_sources=validated,
        ) as (temp_path, desired_final):
            ctx.register_temp_path(temp_path)
            first, rest = pages[0], pages[1:]
            first.save(
                temp_path,
                format="PDF",
                save_all=True,
                append_images=rest,
                resolution=float(options.get("dpi", 150.0)),
            )
            self._validate_output(temp_path, "pdf")
            final_path = promote_temp_to_final(
                temp_path,
                desired_final,
                protected_sources=validated,
            )

        return TaskResult(
            output_paths=[final_path],
            summary=f"PDF gerado com {len(pages)} página(s): {final_path.name}",
            metadata={"page_count": len(pages)},
        )

    def extract_gif_frames(
        self,
        gif_path: Path,
        output_dir: Path,
        target_format: str,
        ctx: TaskContext,
    ) -> TaskResult:
        """Extrai todos os quadros de um GIF animado para arquivos individuais."""
        src = validate_input_file(gif_path)
        dst_ext = normalize_ext(target_format or "png")
        if dst_ext not in {"png", "jpg", "jpeg", "webp", "bmp"}:
            raise ValidationError("Formato de quadro inválido. Use PNG, JPG, WEBP ou BMP.")

        safe_dir = ensure_writable_directory(output_dir)
        outputs: list[Path] = []
        with Image.open(src) as gif:
            n_frames = getattr(gif, "n_frames", 1)
            for frame_idx in range(n_frames):
                ctx.check_cancelled()
                gif.seek(frame_idx)
                frame = gif.convert("RGBA")
                if dst_ext in _NO_ALPHA_FORMATS:
                    frame = _flatten_alpha(frame)
                target = build_output_path(
                    safe_dir,
                    f"{src.stem}_frame_{frame_idx + 1:04d}",
                    dst_ext,
                    protected_sources=[src],
                )
                frame.save(target, format=_PIL_FORMAT_MAP[dst_ext])
                outputs.append(target)
                ctx.report_progress(
                    percent=((frame_idx + 1) / n_frames) * 100.0,
                    message=f"Extraído quadro {frame_idx + 1}/{n_frames}",
                    current_item=frame_idx + 1,
                    total_items=n_frames,
                )

        return TaskResult(
            output_paths=outputs,
            summary=f"{len(outputs)} quadro(s) extraído(s) de {src.name}",
            metadata={"frame_count": len(outputs)},
        )

    @staticmethod
    def _validate_output(path: Path, target_ext: str) -> None:
        if target_ext == "pdf":
            reader = PdfReader(str(path))
            if len(reader.pages) < 1:
                raise ConversionError("O PDF gerado não contém páginas válidas.")
            return
        with Image.open(path) as check:
            check.verify()
