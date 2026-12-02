"""Modelos do gerenciador de dependencias externas."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path


class DependencyTier(StrEnum):
    """Classificacao de criticidade da dependencia."""

    ESSENTIAL = "essential"
    OPTIONAL = "optional"


class DependencyStatus(StrEnum):
    """Estado de verificacao da ferramenta no sistema."""

    AVAILABLE = "available"
    MISSING = "missing"
    INVALID = "invalid"
    INCOMPATIBLE = "incompatible"


@dataclass(frozen=True)
class DependencySpec:
    """Especificacao de uma ferramenta gerenciada pelo DependencyManager."""

    key: str
    display_name: str
    tier: DependencyTier
    executables: tuple[str, ...]
    affected_modules: tuple[str, ...]
    official_url: str
    license_name: str
    supports_auto_download: bool = False
    version_args: tuple[str, ...] = ("--version",)
    notes: str = ""


@dataclass
class DependencyInfo:
    """Resultado da deteccao real de uma dependencia."""

    spec: DependencySpec
    status: DependencyStatus
    executable_path: Path | None = None
    version: str = ""
    source: str = ""  # "custom", "local_tools", "system_path", "python_pkg"
    error_message: str = ""

    @property
    def is_available(self) -> bool:
        """Indica se a ferramenta esta pronta para uso."""
        return self.status == DependencyStatus.AVAILABLE
