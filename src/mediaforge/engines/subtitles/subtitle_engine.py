"""Motor de legendas (SRT, VTT, ASS, SSA): conversao, sincronizacao, encoding, extracao e incorporacao."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pysubs2
from charset_normalizer import from_bytes

from mediaforge.core.errors import ConversionError, ValidationError
from mediaforge.core.format_registry import normalize_ext
from mediaforge.engines.base import ConversionEngine
from mediaforge.engines.media.ffprobe import probe_media
from mediaforge.models.task import TaskResult
from mediaforge.security.file_safety import promote_temp_to_final, staged_output_file
from mediaforge.security.subprocess_runner import run_subprocess
from mediaforge.security.validators import validate_input_file
from mediaforge.services.dependency_manager import DependencyManager
from mediaforge.services.task_manager import TaskContext

SUPPORTED_SUBTITLE_EXTS = frozenset({"srt", "vtt", "ass", "ssa"})


def _detect_encoding(path: Path) -> str:
    raw = path.read_bytes()
    best = from_bytes(raw).best()
    return str(best.encoding) if best and best.encoding else "utf-8"


class SubtitleEngine(ConversionEngine):
    """Converte, sincroniza, recodifica e extrai legendas."""

    engine_name = "subtitle"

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
        dst_ext = normalize_ext(target_format)
        if dst_ext not in SUPPORTED_SUBTITLE_EXTS:
            raise ValidationError(f"Formato de legenda não suportado: '{dst_ext}'. Use SRT, VTT, ASS ou SSA.")

        in_encoding = str(options.get("input_encoding") or _detect_encoding(src))
        out_encoding = str(options.get("output_encoding") or "utf-8")
        shift_ms = int(options.get("shift_ms") or 0)

        try:
            subs = pysubs2.load(str(src), encoding=in_encoding)
        except Exception as exc:
            raise ConversionError(
                f"Não foi possível ler a legenda '{src.name}'. Verifique se o arquivo é válido.",
                details=str(exc),
                cause=exc,
            ) from exc

        if shift_ms != 0:
            subs.shift(ms=shift_ms)
            # Evita tempos negativos apos deslocamento para tras
            for event in subs:
                if event.start < 0:
                    event.start = 0
                if event.end < event.start:
                    event.end = event.start + 500

        suffix_tag = str(options.get("suffix_tag") or ("_sync" if shift_ms else ""))
        warnings: list[str] = []
        src_ext = normalize_ext(src.suffix)
        if src_ext in {"ass", "ssa"} and dst_ext in {"srt", "vtt"}:
            warnings.append("Estilos avançados de posicionamento/cores ASS/SSA foram simplificados.")

        with staged_output_file(
            output_dir,
            src.stem,
            dst_ext,
            protected_sources=[src],
            suffix_tag=suffix_tag,
        ) as (temp_path, desired_final):
            ctx.register_temp_path(temp_path)
            subs.save(str(temp_path), encoding=out_encoding, format_=dst_ext)
            # Validacao independente relendo o arquivo salvo
            check = pysubs2.load(str(temp_path), encoding=out_encoding)
            if len(check) != len(subs):
                raise ConversionError("Validação de legenda falhou: quantidade de eventos divergente.")
            final_path = promote_temp_to_final(temp_path, desired_final, protected_sources=[src])

        return TaskResult(
            output_paths=[final_path],
            summary=f"Legenda salva em {final_path.name} ({len(subs)} entrada(s))",
            warnings=warnings,
            metadata={"line_count": len(subs), "shift_ms": shift_ms, "encoding": out_encoding},
        )

    def extract_from_video(
        self,
        video_path: Path,
        output_dir: Path,
        *,
        stream_index: int = 0,
        target_format: str = "srt",
        ctx: TaskContext,
    ) -> TaskResult:
        """Extrai uma faixa de legenda textual de um video compativel via FFmpeg."""
        ctx.check_cancelled()
        src = validate_input_file(video_path, strict_signature=False)
        dst_ext = normalize_ext(target_format or "srt")
        if dst_ext not in SUPPORTED_SUBTITLE_EXTS:
            raise ValidationError("Formato de extração de legenda inválido. Use SRT, VTT, ASS ou SSA.")

        ffmpeg = self._dep_manager.require_executable("ffmpeg")
        ffprobe = self._dep_manager.require_executable("ffprobe")
        probe = probe_media(src, ffprobe)
        if not probe.subtitle_streams:
            raise ValidationError(f"O vídeo '{src.name}' não possui faixas de legenda embutidas.")
        if stream_index < 0 or stream_index >= len(probe.subtitle_streams):
            raise ValidationError("Índice de faixa de legenda fora dos limites do vídeo.")

        codec_map = {"srt": "srt", "vtt": "webvtt", "ass": "ass", "ssa": "ass"}
        with staged_output_file(
            output_dir,
            f"{src.stem}_legenda_{stream_index + 1}",
            dst_ext,
            protected_sources=[src],
        ) as (temp_path, desired_final):
            ctx.register_temp_path(temp_path)
            cmd = [
                str(ffmpeg),
                "-hide_banner",
                "-y",
                "-nostdin",
                "-i",
                str(src),
                "-map",
                f"0:s:{int(stream_index)}",
                "-c:s",
                codec_map[dst_ext],
                str(temp_path),
            ]
            res = run_subprocess(cmd, cancel_event=ctx.cancel_event, timeout=120.0)
            if res.returncode != 0:
                raise ConversionError(
                    "Falha ao extrair legenda do vídeo (legendas baseadas em imagem/PGS não podem ser convertidas diretamente para texto).",
                    details=res.stderr.strip()[-300:],
                )
            final_path = promote_temp_to_final(temp_path, desired_final, protected_sources=[src])

        return TaskResult(
            output_paths=[final_path],
            summary=f"Legenda extraída para {final_path.name}",
            metadata={"stream_index": stream_index},
        )
