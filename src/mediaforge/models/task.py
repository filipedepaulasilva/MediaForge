"""Modelos de tarefas, progresso, resultado e historico."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from mediaforge.core.constants import TaskPriority, TaskState, TaskType


def utc_now_iso() -> str:
    """Retorna timestamp ISO-8601 UTC."""
    return datetime.now(UTC).isoformat()


@dataclass
class TaskProgress:
    """Snapshot honesto de progresso de uma tarefa (None quando indisponivel)."""

    percent: float | None = None
    message: str = ""
    stage: str = ""
    speed_bytes_per_sec: float | None = None
    downloaded_bytes: int | None = None
    total_bytes: int | None = None
    eta_seconds: float | None = None
    current_item: int | None = None
    total_items: int | None = None


@dataclass
class TaskResult:
    """Resultado verificado de uma operacao concluida."""

    output_paths: list[Path] = field(default_factory=list)
    summary: str = ""
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class TaskItem:
    """Representa uma unidade de trabalho gerenciada pelo TaskManager."""

    title: str
    task_type: TaskType
    source_paths: list[Path] = field(default_factory=list)
    source_url: str = ""
    output_dir: Path | None = None
    target_format: str = ""
    options: dict[str, Any] = field(default_factory=dict)
    priority: TaskPriority = TaskPriority.NORMAL
    task_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    state: TaskState = TaskState.PENDING
    progress: TaskProgress = field(default_factory=TaskProgress)
    result: TaskResult | None = None
    error_message: str = ""
    error_details: str = ""
    created_at: str = field(default_factory=utc_now_iso)
    started_at: str | None = None
    finished_at: str | None = None
    retry_count: int = 0
    supports_pause: bool = False


@dataclass
class HistoryEntry:
    """Registro persistido de conversao, ferramenta ou download."""

    entry_id: str
    task_id: str
    task_type: str
    title: str
    source_display: str
    output_paths: list[str]
    target_format: str
    state: str
    summary: str
    error_message: str
    created_at: str
    finished_at: str | None
    duration_seconds: float | None = None
