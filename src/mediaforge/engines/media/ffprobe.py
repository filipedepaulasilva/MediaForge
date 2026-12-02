"""Inspecao real e validacao independente de arquivos multimidia via FFprobe."""

from __future__ import annotations

import json
from pathlib import Path

from mediaforge.core.constants import DEFAULT_PROBE_TIMEOUT_SECONDS
from mediaforge.core.errors import ConversionError
from mediaforge.models.media import MediaProbeInfo, StreamInfo
from mediaforge.security.subprocess_runner import run_subprocess


def _parse_fps(raw_rate: str | None) -> float | None:
    if not raw_rate or raw_rate in {"0/0", "N/A"}:
        return None
    if "/" in raw_rate:
        num_s, den_s = raw_rate.split("/", 1)
        try:
            num = float(num_s)
            den = float(den_s)
            return round(num / den, 3) if den > 0 else None
        except ValueError:
            return None
    try:
        return round(float(raw_rate), 3)
    except ValueError:
        return None


def _safe_int(val: object) -> int | None:
    if val is None or val == "N/A":
        return None
    try:
        return int(str(val))
    except (ValueError, TypeError):
        return None


def _safe_float(val: object) -> float | None:
    if val is None or val == "N/A":
        return None
    try:
        return float(str(val))
    except (ValueError, TypeError):
        return None


def probe_media(media_path: Path, ffprobe_path: Path) -> MediaProbeInfo:
    """Executa FFprobe em modo JSON e retorna metadados reais do arquivo."""
    cmd = [
        str(ffprobe_path),
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(media_path),
    ]
    res = run_subprocess(cmd, timeout=DEFAULT_PROBE_TIMEOUT_SECONDS)
    if res.returncode != 0:
        err = res.stderr.strip() or f"FFprobe retornou código {res.returncode}."
        raise ConversionError(
            f"Não foi possível inspecionar '{media_path.name}' com FFprobe.",
            details=err,
        )

    try:
        data = json.loads(res.stdout or "{}")
    except json.JSONDecodeError as exc:
        raise ConversionError(
            f"Resposta inválida do FFprobe para '{media_path.name}'.",
            details=str(exc),
            cause=exc,
        ) from exc

    fmt = data.get("format") or {}
    raw_streams = data.get("streams") or []
    streams: list[StreamInfo] = []
    for raw in raw_streams:
        tags = raw.get("tags") or {}
        streams.append(
            StreamInfo(
                index=int(raw.get("index", len(streams))),
                codec_type=str(raw.get("codec_type", "unknown")),
                codec_name=str(raw.get("codec_name", "unknown")),
                language=str(tags.get("language", "")),
                title=str(tags.get("title", "")),
                width=_safe_int(raw.get("width")),
                height=_safe_int(raw.get("height")),
                fps=_parse_fps(raw.get("avg_frame_rate") or raw.get("r_frame_rate")),
                sample_rate=_safe_int(raw.get("sample_rate")),
                channels=_safe_int(raw.get("channels")),
                bit_rate=_safe_int(raw.get("bit_rate")),
            )
        )

    size_bytes = _safe_int(fmt.get("size"))
    if size_bytes is None and media_path.is_file():
        size_bytes = media_path.stat().st_size

    return MediaProbeInfo(
        path=media_path,
        format_name=str(fmt.get("format_name", "")),
        duration_seconds=_safe_float(fmt.get("duration")),
        size_bytes=size_bytes or 0,
        bit_rate=_safe_int(fmt.get("bit_rate")),
        streams=tuple(streams),
    )


def verify_media_output(
    output_path: Path,
    ffprobe_path: Path,
    *,
    expect_video: bool = False,
    expect_audio: bool = False,
) -> MediaProbeInfo:
    """Valida integridade real do arquivo de saida via FFprobe antes de finalizar."""
    info = probe_media(output_path, ffprobe_path)
    if not info.streams:
        raise ConversionError(
            f"O arquivo gerado '{output_path.name}' não contém faixas válidas de mídia."
        )
    if expect_video and not info.video_streams:
        raise ConversionError(
            f"O arquivo de vídeo gerado '{output_path.name}' não contém faixa de vídeo válida."
        )
    if expect_audio and not info.audio_streams:
        raise ConversionError(
            f"O arquivo de áudio gerado '{output_path.name}' não contém faixa de áudio válida."
        )
    return info
