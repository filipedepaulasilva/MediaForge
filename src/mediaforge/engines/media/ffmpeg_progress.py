"""Parser de progresso real do FFmpeg a partir de `-progress pipe:1` e stderr."""

from __future__ import annotations

import re
from dataclasses import dataclass

_STDERR_TIME_RE = re.compile(r"time=(\d{2}):(\d{2}):(\d{2}(?:\.\d+)?)")
_SPEED_RE = re.compile(r"speed=\s*([\d.]+)x")


@dataclass
class FfmpegProgressSnapshot:
    """Snapshot estruturado extraido da saida do FFmpeg."""

    out_time_seconds: float | None = None
    percent: float | None = None
    speed_text: str = ""
    ended: bool = False


class FfmpegProgressParser:
    """Interpreta linhas de `-progress pipe:1` e stderr do FFmpeg sem inventar valores."""

    def __init__(self, total_duration_seconds: float | None = None) -> None:
        self._total = (
            total_duration_seconds
            if total_duration_seconds is not None and total_duration_seconds > 0
            else None
        )
        self._current_time: float | None = None
        self._speed: str = ""

    def parse_progress_line(self, line: str) -> FfmpegProgressSnapshot | None:
        """Processa uma linha `chave=valor` emitida por `-progress pipe:1`."""
        text = line.strip()
        if "=" not in text:
            return None
        key, value = text.split("=", 1)
        key = key.strip()
        value = value.strip()

        if key in {"out_time_us", "out_time_ms"} and value not in {"N/A", ""}:
            try:
                # Tanto out_time_us quanto out_time_ms no FFmpeg sao reportados em microssegundos
                micros = int(value)
                if micros >= 0:
                    self._current_time = micros / 1_000_000.0
            except ValueError:
                return None
            return None

        if key == "speed" and value not in {"N/A", ""}:
            self._speed = value
            return None

        if key == "progress":
            ended = value == "end"
            pct = self._compute_percent(ended=ended)
            return FfmpegProgressSnapshot(
                out_time_seconds=self._current_time,
                percent=pct,
                speed_text=self._speed,
                ended=ended,
            )
        return None

    def parse_stderr_line(self, line: str) -> FfmpegProgressSnapshot | None:
        """Fallback que extrai `time=HH:MM:SS.xx` e `speed=` do stderr do FFmpeg."""
        time_match = _STDERR_TIME_RE.search(line)
        if not time_match:
            return None
        hours = int(time_match.group(1))
        minutes = int(time_match.group(2))
        seconds = float(time_match.group(3))
        self._current_time = hours * 3600 + minutes * 60 + seconds

        speed_match = _SPEED_RE.search(line)
        if speed_match:
            self._speed = f"{speed_match.group(1)}x"

        return FfmpegProgressSnapshot(
            out_time_seconds=self._current_time,
            percent=self._compute_percent(ended=False),
            speed_text=self._speed,
            ended=False,
        )

    def _compute_percent(self, *, ended: bool) -> float | None:
        if ended:
            return 99.0
        if self._total is None or self._current_time is None:
            return None
        return max(0.0, min(99.0, (self._current_time / self._total) * 100.0))
