"""Modelos de analise, formatos, playlists e opcoes do MediaForge Downloader."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class MediaFormatOption:
    """Formato real disponibilizado pela fonte de download."""

    format_id: str
    ext: str
    resolution: str  # ex: "1080p", "audio only"
    height: int | None
    width: int | None
    fps: float | None
    vcodec: str
    acodec: str
    filesize_bytes: int | None
    filesize_approx_bytes: int | None
    tbr_kbps: float | None
    abr_kbps: float | None
    note: str = ""

    @property
    def has_video(self) -> bool:
        return bool(self.vcodec and self.vcodec != "none")

    @property
    def has_audio(self) -> bool:
        return bool(self.acodec and self.acodec != "none")

    @property
    def estimated_size_bytes(self) -> int | None:
        return self.filesize_bytes or self.filesize_approx_bytes


@dataclass(frozen=True)
class SubtitleTrackOption:
    """Legenda disponivel na fonte de midia."""

    language: str
    name: str
    is_auto_generated: bool = False


@dataclass(frozen=True)
class PlaylistEntryInfo:
    """Item individual de uma playlist analisada."""

    index: int
    entry_id: str
    title: str
    url: str
    duration_seconds: float | None = None
    uploader: str = ""


@dataclass(frozen=True)
class AnalyzedMedia:
    """Metadados e formatos reais de uma URL analisada."""

    url: str
    title: str
    extractor: str
    is_playlist: bool = False
    media_id: str = ""
    uploader: str = ""
    duration_seconds: float | None = None
    thumbnail_url: str = ""
    formats: tuple[MediaFormatOption, ...] = field(default_factory=tuple)
    available_heights: tuple[int, ...] = field(default_factory=tuple)
    subtitles: tuple[SubtitleTrackOption, ...] = field(default_factory=tuple)
    playlist_entries: tuple[PlaylistEntryInfo, ...] = field(default_factory=tuple)
    warnings: tuple[str, ...] = field(default_factory=tuple)


@dataclass
class DownloadRequest:
    """Parametros de um download na fila."""

    url: str
    output_dir: Path
    mode: str = "video"  # "video" ou "audio"
    max_height: int | None = None  # None = melhor disponivel
    format_id: str = ""  # Opcional: selecao explicita de format_id
    video_container: str = "mp4"  # mp4, mkv, webm
    audio_format: str = "mp3"  # mp3, wav, flac, aac, m4a, opus, ogg
    audio_bitrate_kbps: int = 192
    download_subtitles: bool = False
    subtitle_languages: list[str] = field(default_factory=lambda: ["pt", "en"])
    download_thumbnail: bool = False
    embed_metadata: bool = True
    speed_limit_kbps: int = 0
    selected_playlist_indices: list[int] | None = None
    playlist_subfolder: bool = True
    playlist_numbering: bool = True
    prefer_compatible_mp4: bool = True
    post_convert_format: str = ""
    title_hint: str = ""
