"""Normalizacao honesta de eventos de progresso do yt-dlp sem inventar valores."""

from __future__ import annotations

from typing import Any

from mediaforge.models.task import TaskProgress


def parse_ytdlp_progress(data: dict[str, Any]) -> TaskProgress:
    """Converte dicionario do progress_hook do yt-dlp para TaskProgress honesto."""
    status = str(data.get("status") or "")
    downloaded = data.get("downloaded_bytes")
    total = data.get("total_bytes") or data.get("total_bytes_estimate")
    speed = data.get("speed")
    eta = data.get("eta")

    downloaded_int = int(downloaded) if isinstance(downloaded, (int, float)) and downloaded >= 0 else None
    total_int = int(total) if isinstance(total, (int, float)) and total > 0 else None
    speed_float = float(speed) if isinstance(speed, (int, float)) and speed >= 0 else None
    eta_float = float(eta) if isinstance(eta, (int, float)) and eta >= 0 else None

    percent: float | None = None
    if status == "finished":
        percent = 95.0
        message = "Download concluído; preparando pós-processamento..."
        stage = "postprocessing"
    elif status == "downloading":
        if downloaded_int is not None and total_int is not None and total_int > 0:
            percent = max(0.0, min(95.0, (downloaded_int / total_int) * 95.0))
        elif data.get("fragment_index") and data.get("fragment_count"):
            try:
                fi = float(data["fragment_index"])
                fc = float(data["fragment_count"])
                if fc > 0:
                    percent = max(0.0, min(95.0, (fi / fc) * 95.0))
            except (TypeError, ValueError):
                percent = None
        message = "Baixando mídia..."
        stage = "downloading"
    elif status == "error":
        message = "Erro durante o download."
        stage = "error"
    else:
        message = status or "Processando..."
        stage = status or "downloading"

    return TaskProgress(
        percent=percent,
        message=message,
        stage=stage,
        speed_bytes_per_sec=speed_float,
        downloaded_bytes=downloaded_int,
        total_bytes=total_int,
        eta_seconds=eta_float,
    )


def parse_postprocessor_hook(data: dict[str, Any]) -> tuple[str, float | None]:
    """Interpreta hook de pos-processamento do yt-dlp (FFmpeg merge/extract/metadata)."""
    status = str(data.get("status") or "")
    pp_name = str(data.get("postprocessor") or "Pós-processamento")
    if status == "started":
        return f"Pós-processamento: {pp_name}...", 96.0
    if status == "processing":
        return f"Executando {pp_name}...", 97.0
    if status == "finished":
        return f"Finalizado: {pp_name}", 99.0
    return f"Pós-processamento ({pp_name})", None
