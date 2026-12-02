"""Fixtures compartilhadas entre suites de testes do MediaForge."""

from __future__ import annotations

from pathlib import Path

import pytest

from mediaforge.core.events import EventBus
from mediaforge.core.paths import AppPaths
from mediaforge.services.dependency_manager import DependencyManager
from mediaforge.services.task_manager import TaskManager
from mediaforge.storage.database import DatabaseManager
from mediaforge.storage.repositories import (
    DependencyCacheRepository,
    HistoryRepository,
    PresetRepository,
    SettingsRepository,
    TaskQueueRepository,
)


@pytest.fixture
def app_paths(tmp_path: Path) -> AppPaths:
    """Diretorios isolados e gravaveis em pasta temporaria por teste."""
    return AppPaths.resolve(base_override=tmp_path / "mf_data", portable=True)


@pytest.fixture
def db_manager(app_paths: AppPaths) -> DatabaseManager:
    """Banco SQLite isolado com migracoes aplicadas."""
    return DatabaseManager(app_paths.db_path)


@pytest.fixture
def event_bus() -> EventBus:
    return EventBus()


@pytest.fixture
def settings_repo(db_manager: DatabaseManager) -> SettingsRepository:
    return SettingsRepository(db_manager)


@pytest.fixture
def preset_repo(db_manager: DatabaseManager) -> PresetRepository:
    return PresetRepository(db_manager)


@pytest.fixture
def history_repo(db_manager: DatabaseManager) -> HistoryRepository:
    return HistoryRepository(db_manager)


@pytest.fixture
def queue_repo(db_manager: DatabaseManager) -> TaskQueueRepository:
    return TaskQueueRepository(db_manager)


@pytest.fixture
def dep_manager(app_paths: AppPaths, db_manager: DatabaseManager) -> DependencyManager:
    return DependencyManager(
        app_paths,
        cache_repo=DependencyCacheRepository(db_manager),
    )


@pytest.fixture
def task_manager(
    event_bus: EventBus,
    history_repo: HistoryRepository,
    queue_repo: TaskQueueRepository,
) -> TaskManager:
    manager = TaskManager(
        event_bus=event_bus,
        history_repo=history_repo,
        queue_repo=queue_repo,
        max_concurrent_tasks=2,
    )
    yield manager
    manager.shutdown(cancel_active=True, timeout=3.0)
