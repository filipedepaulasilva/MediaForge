"""Modelos de metadados reais extraidos de midias e documentos."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class StreamInfo:
    """Informacoes de uma faixa (video, audio ou legenda) extraidas pelo FFprobe."""

    index: int
    codec_type: str  # "video", "audio", "subtitle"
    codec_name: str
    language: str = ""
    title: str = ""
    width: int | None = None
    height: int | None = None
    fps: float | None = None
    sample_rate: int | None = None
    channels: int | None = None
    bit_rate: int | None = None


@dataclass(frozen=True)
class MediaProbeInfo:
    """Metadados estruturados de arquivo multimidia via FFprobe."""

    path: Path
    format_name: str
    duration_seconds: float | None
    size_bytes: int
    bit_rate: int | None
    streams: tuple[StreamInfo, ...] = field(default_factory=tuple)

    @property
    def video_streams(self) -> list[StreamInfo]:
        return [s for s in self.streams if s.codec_type == "video"]

    @property
    def audio_streams(self) -> list[StreamInfo]:
        return [s for s in self.streams if s.codec_type == "audio"]

    @property
    def subtitle_streams(self) -> list[StreamInfo]:
        return [s for s in self.streams if s.codec_type == "subtitle"]

    @property
    def primary_video(self) -> StreamInfo | None:
        vids = self.video_streams
        return vids[0] if vids else None

    @property
    def primary_audio(self) -> StreamInfo | None:
        auds = self.audio_streams
        return auds[0] if auds else None
