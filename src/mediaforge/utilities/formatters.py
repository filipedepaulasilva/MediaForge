"""Formatadores legiveis de tamanho, duracao, velocidade e abertura segura de pastas."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path


def format_bytes(num_bytes: int | float | None) -> str:
    """Formata tamanho em bytes de forma legivel (retorna '—' se desconhecido)."""
    if num_bytes is None or num_bytes < 0:
        return "—"
    value = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024.0 or unit == "TB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024.0
    return f"{value:.1f} TB"


def format_speed(bytes_per_sec: float | None) -> str:
    if bytes_per_sec is None or bytes_per_sec <= 0:
        return "—"
    return f"{format_bytes(bytes_per_sec)}/s"


def format_duration(seconds: float | None) -> str:
    """Formata duracao em segundos como MM:SS ou HH:MM:SS."""
    if seconds is None or seconds < 0:
        return "—"
    total = int(round(seconds))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def open_path_in_explorer(path: Path) -> bool:
    """Abre a pasta (ou seleciona o arquivo) no Windows Explorer sem usar shell=True."""
    resolved = path.expanduser().resolve()
    if not resolved.exists():
        parent = resolved.parent
        if parent.is_dir():
            resolved = parent
        else:
            return False

    if os.name == "nt":
        explorer = Path(os.environ.get("WINDIR", r"C:\Windows")) / "explorer.exe"
        if not explorer.is_file():
            return False
        try:
            if resolved.is_file():
                subprocess.Popen([str(explorer), f"/select,{resolved}"], shell=False)
            else:
                subprocess.Popen([str(explorer), str(resolved)], shell=False)
            return True
        except OSError:
            return False
    return False
