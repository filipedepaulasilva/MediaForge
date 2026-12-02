"""Container central de injecao de dependencias da aplicacao MediaForge."""

from __future__ import annotations

import logging
from pathlib import Path

from mediaforge.core.events import EventBus
from mediaforge.core.format_registry import DEFAULT_FORMAT_REGISTRY, FormatRegistry
from mediaforge.core.i18n import I18nManager
from mediaforge.core.logging_setup import configure_logging
from mediaforge.core.paths import AppPaths
from mediaforge.downloader.ytdlp_engine import YtDlpDownloaderEngine
from mediaforge.models.settings import AppSettings
from mediaforge.security.file_safety import cleanup_stale_temp_files
from mediaforge.services.conversion_service import ConversionService
from mediaforge.services.dependency_manager import DependencyManager
from mediaforge.services.hardware_detector import HardwareDetector
from mediaforge.services.task_manager import TaskManager
from mediaforge.services.update_service import UpdateService
from mediaforge.storage.database import DatabaseManager
from mediaforge.storage.repositories import (
    DependencyCacheRepository,
    HistoryRepository,
    PresetRepository,
    SettingsRepository,
    TaskQueueRepository,
)

logger = logging.getLogger(__name__)


class AppContext:
    """Agrega servicos, repositorios e motores com ciclo de vida limpo."""

    def __init__(
        self,
        *,
        base_override: Path | None = None,
        portable: bool | None = None,
        allow_localhost_downloads: bool = False,
    ) -> None:
        self.paths = AppPaths.resolve(base_override=base_override, portable=portable)
        self.log_file = configure_logging(self.paths.logs_dir)
        cleanup_stale_temp_files(self.paths.temp_dir)

        self.db = DatabaseManager(self.paths.db_path)
        self.settings_repo = SettingsRepository(self.db)
        self.preset_repo = PresetRepository(self.db)
        self.history_repo = HistoryRepository(self.db)
        self.queue_repo = TaskQueueRepository(self.db)
        self.dep_cache_repo = DependencyCacheRepository(self.db)

        self.settings: AppSettings = self.settings_repo.load()
        if not self.settings.default_output_dir:
            self.settings.default_output_dir = str(self.paths.default_output_dir)
            self.settings = self.settings_repo.save(self.settings)

        self.i18n = I18nManager(self.settings.language)
        self.event_bus = EventBus()
        self.registry: FormatRegistry = DEFAULT_FORMAT_REGISTRY

        self.dep_manager = DependencyManager(
            self.paths,
            custom_paths=self.settings.custom_tool_paths,
            cache_repo=self.dep_cache_repo,
        )
        self.hw_detector = HardwareDetector(self.dep_manager)
        self.task_manager = TaskManager(
            event_bus=self.event_bus,
            history_repo=self.history_repo,
            queue_repo=self.queue_repo,
            max_concurrent_tasks=self.settings.max_concurrent_tasks,
        )
        self.conversion_service = ConversionService(
            task_manager=self.task_manager,
            dep_manager=self.dep_manager,
            hw_detector=self.hw_detector,
            registry=self.registry,
        )
        self.downloader_engine = YtDlpDownloaderEngine(
            self.dep_manager,
            js_runtime_preference=self.settings.downloader_js_runtime,
            allow_localhost=allow_localhost_downloads,
        )
        self.update_service = UpdateService(repo_slug=self.settings.update_repo_slug)

    @property
    def default_output_dir(self) -> Path:
        raw = self.settings.default_output_dir.strip()
        return Path(raw) if raw else self.paths.default_output_dir

    def update_settings(self, new_settings: AppSettings) -> AppSettings:
        """Persiste e aplica configuracoes em tempo real aos servicos."""
        saved = self.settings_repo.save(new_settings)
        self.settings = saved
        self.i18n.set_language(saved.language)
        self.task_manager.set_max_concurrent_tasks(saved.max_concurrent_tasks)
        self.dep_manager.set_custom_paths(saved.custom_tool_paths)
        self.downloader_engine.set_js_runtime_preference(saved.downloader_js_runtime)
        self.update_service.set_repo_slug(saved.update_repo_slug)
        self.event_bus.publish("settings.changed", saved)
        return saved

    def shutdown(self) -> None:
        """Encerra workers, processos filhos e limpa temporarios com seguranca."""
        logger.info("Encerrando MediaForge AppContext...")
        self.task_manager.shutdown(cancel_active=True, timeout=5.0)
        cleanup_stale_temp_files(self.paths.temp_dir)
