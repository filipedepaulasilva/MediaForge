"""Interface padrao para motores de conversao do MediaForge."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from mediaforge.models.task import TaskResult
from mediaforge.services.task_manager import TaskContext


class ConversionEngine(ABC):
    """Contrato base para todos os motores substituiveis do MediaForge."""

    engine_name: str = "base"

    @abstractmethod
    def convert(
        self,
        source_path: Path,
        output_dir: Path,
        target_format: str,
        options: dict[str, Any],
        ctx: TaskContext,
    ) -> TaskResult:
        """Executa conversao preservando integralmente o arquivo original."""
