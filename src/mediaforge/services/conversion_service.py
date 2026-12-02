"""Orquestrador central de conversoes roteando pela matriz oficial FormatRegistry."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from mediaforge.core.constants import TaskPriority, TaskType
from mediaforge.core.errors import DependencyMissingError, ValidationError
from mediaforge.core.format_registry import DEFAULT_FORMAT_REGISTRY, FormatRegistry, normalize_ext
from mediaforge.engines.archives.archive_engine import ArchiveEngine
from mediaforge.engines.base import ConversionEngine
from mediaforge.engines.documents.document_engine import DocumentEngine
from mediaforge.engines.documents.ocr_engine import OcrEngine
from mediaforge.engines.documents.pdf_engine import PdfEngine
from mediaforge.engines.documents.presentation_engine import PresentationEngine
from mediaforge.engines.documents.spreadsheet_engine import SpreadsheetEngine
from mediaforge.engines.ebooks.ebook_engine import EbookEngine
from mediaforge.engines.images.image_engine import ImageEngine
from mediaforge.engines.media.audio_engine import AudioEngine
from mediaforge.engines.media.video_engine import VideoEngine
from mediaforge.engines.subtitles.subtitle_engine import SubtitleEngine
from mediaforge.models.task import TaskItem, TaskResult
from mediaforge.services.dependency_manager import DependencyManager
from mediaforge.services.hardware_detector import HardwareDetector
from mediaforge.services.task_manager import TaskContext, TaskManager


class ConversionService:
    """Roteia conversoes individuais e em lote com validacao da matriz oficial."""

    def __init__(
        self,
        *,
        task_manager: TaskManager,
        dep_manager: DependencyManager,
        hw_detector: HardwareDetector,
        registry: FormatRegistry = DEFAULT_FORMAT_REGISTRY,
    ) -> None:
        self._task_manager = task_manager
        self._dep_manager = dep_manager
        self._hw_detector = hw_detector
        self._registry = registry

        self.video_engine = VideoEngine(dep_manager, hw_detector)
        self.audio_engine = AudioEngine(dep_manager, hw_detector)
        self.image_engine = ImageEngine()
        self.document_engine = DocumentEngine(dep_manager)
        self.spreadsheet_engine = SpreadsheetEngine(dep_manager)
        self.presentation_engine = PresentationEngine(dep_manager)
        self.pdf_engine = PdfEngine()
        self.ocr_engine = OcrEngine(dep_manager)
        self.ebook_engine = EbookEngine(dep_manager)
        self.subtitle_engine = SubtitleEngine(dep_manager)
        self.archive_engine = ArchiveEngine(dep_manager)

        self._engines: dict[str, ConversionEngine] = {
            "video": self.video_engine,
            "audio": self.audio_engine,
            "image": self.image_engine,
            "document": self.document_engine,
            "spreadsheet": self.spreadsheet_engine,
            "presentation": self.presentation_engine,
            "pdf": self.pdf_engine,
            "ebook": self.ebook_engine,
            "subtitle": self.subtitle_engine,
            "archive": self.archive_engine,
        }

    @property
    def registry(self) -> FormatRegistry:
        return self._registry

    def convert_sync(
        self,
        source_path: Path,
        output_dir: Path,
        target_format: str,
        options: dict[str, Any],
        ctx: TaskContext,
    ) -> TaskResult:
        """Executa conversao de um arquivo consultando a regra oficial do FormatRegistry."""
        src_ext = normalize_ext(source_path.suffix)
        dst_ext = normalize_ext(target_format)
        rule = self._registry.get_rule(src_ext, dst_ext)
        if rule is None:
            raise ValidationError(
                f"Conversão de '.{src_ext.upper()}' para '.{dst_ext.upper()}' não é suportada na matriz oficial do MediaForge."
            )

        for dep in rule.required_dependencies:
            info = self._dep_manager.get_cached_or_detect(dep)
            if not info.is_available:
                info = self._dep_manager.detect_one(dep)
            if not info.is_available:
                raise DependencyMissingError(info.spec.display_name)

        engine = self._engines.get(rule.engine)
        if engine is None:
            raise ValidationError(f"Motor '{rule.engine}' não registrado.")

        result = engine.convert(source_path, output_dir, dst_ext, options, ctx)
        if rule.warning and rule.warning not in result.warnings:
            result.warnings.append(rule.warning)
        return result

    def enqueue_conversion(
        self,
        source_path: Path,
        output_dir: Path,
        target_format: str,
        *,
        options: dict[str, Any] | None = None,
        priority: TaskPriority = TaskPriority.NORMAL,
        task_type: TaskType = TaskType.CONVERSION,
    ) -> TaskItem:
        """Enfileira conversao assincrona no TaskManager central."""
        opts = dict(options or {})
        dst = normalize_ext(target_format)
        task = TaskItem(
            title=f"{source_path.name} → {dst.upper()}",
            task_type=task_type,
            source_paths=[source_path],
            output_dir=output_dir,
            target_format=dst,
            options=opts,
            priority=priority,
        )

        def _runner(item: TaskItem, ctx: TaskContext) -> TaskResult:
            assert item.output_dir is not None
            return self.convert_sync(
                item.source_paths[0],
                item.output_dir,
                item.target_format,
                item.options,
                ctx,
            )

        return self._task_manager.submit(task, _runner)

    def enqueue_batch(
        self,
        source_paths: list[Path],
        output_dir: Path,
        target_format: str,
        *,
        options: dict[str, Any] | None = None,
        priority: TaskPriority = TaskPriority.NORMAL,
        task_type: TaskType = TaskType.CONVERSION,
    ) -> list[TaskItem]:
        """Enfileira multiplos arquivos para conversao em lote respeitando concorrencia."""
        return [
            self.enqueue_conversion(
                path,
                output_dir,
                target_format,
                options=options,
                priority=priority,
                task_type=task_type,
            )
            for path in source_paths
        ]
