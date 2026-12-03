"""Constantes globais e limites de seguranca do MediaForge."""

from __future__ import annotations

from enum import StrEnum

APP_NAME = "MediaForge"
APP_SLOGAN = "Convert. Download. Simplify."
APP_IDENTIFIER = "MediaForge"
APP_ORG = "MediaForge"
APP_REPOSITORY_SLUG = "filipedepaulasilva/MediaForge"
APP_REPOSITORY_URL = f"https://github.com/{APP_REPOSITORY_SLUG}"
PORTABLE_MARKER_FILENAME = "portable.marker"
TEMP_FILE_SUFFIX = ".mediaforge.tmp"
PARTIAL_FILE_SUFFIX = ".mediaforge.part"

# Limites padrao de protecao contra arquivos maliciosos e archive bombs
DEFAULT_MAX_ARCHIVE_ENTRIES = 10_000
DEFAULT_MAX_ARCHIVE_UNCOMPRESSED_BYTES = 4 * 1024 * 1024 * 1024  # 4 GiB
DEFAULT_MAX_ARCHIVE_SINGLE_FILE_BYTES = 2 * 1024 * 1024 * 1024  # 2 GiB
DEFAULT_MAX_ARCHIVE_COMPRESSION_RATIO = 100.0
DEFAULT_MAX_IMAGE_PIXELS = 178_956_970  # Limite seguro alinhado ao Pillow
DEFAULT_SUBPROCESS_TIMEOUT_SECONDS = 3600
DEFAULT_PROBE_TIMEOUT_SECONDS = 30
DEFAULT_MAX_CONCURRENT_TASKS = 2
MIN_CONCURRENT_TASKS = 1
MAX_CONCURRENT_TASKS = 8

# Resolucoes padrao suportadas para video e downloader
STANDARD_VIDEO_RESOLUTIONS: tuple[tuple[str, int | None], ...] = (
    ("original", None),
    ("144p", 144),
    ("240p", 240),
    ("360p", 360),
    ("480p", 480),
    ("720p", 720),
    ("1080p", 1080),
    ("1440p", 1440),
    ("2160p", 2160),
    ("4320p", 4320),
)

# Taxas de bits de audio comuns (kbps)
STANDARD_AUDIO_BITRATES: tuple[int, ...] = (64, 96, 128, 160, 192, 256, 320)

# Taxas de amostragem comuns (Hz)
STANDARD_SAMPLE_RATES: tuple[int, ...] = (22050, 32000, 44100, 48000, 96000)


class TaskState(StrEnum):
    """Estados oficiais do ciclo de vida de uma tarefa."""

    PENDING = "pending"
    PREPARING = "preparing"
    RUNNING = "running"
    PAUSED = "paused"
    CANCELLING = "cancelling"
    FINALIZING = "finalizing"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    ERROR = "error"
    INTERRUPTED = "interrupted"

    @property
    def is_active(self) -> bool:
        """Retorna True se a tarefa ainda esta em andamento ou na fila."""
        return self in {
            TaskState.PENDING,
            TaskState.PREPARING,
            TaskState.RUNNING,
            TaskState.PAUSED,
            TaskState.CANCELLING,
            TaskState.FINALIZING,
        }

    @property
    def is_terminal(self) -> bool:
        """Retorna True se a tarefa atingiu estado final."""
        return self in {
            TaskState.COMPLETED,
            TaskState.CANCELLED,
            TaskState.ERROR,
            TaskState.INTERRUPTED,
        }


class TaskType(StrEnum):
    """Tipos de operacoes gerenciadas pela fila central."""

    CONVERSION = "conversion"
    COMPRESSION = "compression"
    DOWNLOAD = "download"
    PDF_TOOL = "pdf_tool"
    IMAGE_TOOL = "image_tool"
    MEDIA_TOOL = "media_tool"
    ARCHIVE_TOOL = "archive_tool"
    SUBTITLE_TOOL = "subtitle_tool"
    OCR_TOOL = "ocr_tool"
    DEPENDENCY_INSTALL = "dependency_install"


class TaskPriority(StrEnum):
    """Prioridades de agendamento na fila."""

    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"

    @property
    def weight(self) -> int:
        """Peso numerico menor significa maior prioridade na fila."""
        return {
            TaskPriority.HIGH: 0,
            TaskPriority.NORMAL: 1,
            TaskPriority.LOW: 2,
        }[self]


class HardwareBackend(StrEnum):
    """Backends de aceleracao por hardware para FFmpeg."""

    AUTO = "auto"
    CPU = "cpu"
    NVENC = "nvenc"
    QSV = "qsv"
    AMF = "amf"


class ThemeMode(StrEnum):
    """Modos visuais suportados pela interface."""

    SYSTEM = "system"
    LIGHT = "light"
    DARK = "dark"


class InterfaceMode(StrEnum):
    """Modos de experiencia da interface dupla do MediaForge."""

    SIMPLE = "simple"
    ADVANCED = "advanced"


class SimpleQualityPreset(StrEnum):
    """Niveis simplificados de qualidade no Modo Simples."""

    HIGH = "high"
    BALANCED = "balanced"
    SMALLER = "smaller"
