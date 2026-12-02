"""Resolucao de diretorios da aplicacao (modo instalado vs modo portatil)."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

from mediaforge.core.constants import APP_IDENTIFIER, PORTABLE_MARKER_FILENAME


def _is_writable_dir(directory: Path) -> bool:
    """Verifica se e possivel criar/escrever arquivos no diretorio informado."""
    try:
        directory.mkdir(parents=True, exist_ok=True)
        probe = directory / ".mediaforge_write_test"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return True
    except OSError:
        return False


def get_application_root() -> Path:
    """Retorna o diretorio base do executavel empacotado ou do codigo-fonte."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[3]


def detect_portable_mode(app_root: Path | None = None) -> bool:
    """Detecta se o MediaForge deve operar em modo portatil."""
    if os.environ.get("MEDIAFORGE_PORTABLE", "").strip().lower() in {"1", "true", "yes"}:
        return True
    root = app_root or get_application_root()
    return (root / PORTABLE_MARKER_FILENAME).is_file()


@dataclass(frozen=True)
class AppPaths:
    """Conjunto de diretorios locais utilizados pelo MediaForge."""

    root_dir: Path
    data_dir: Path
    config_dir: Path
    logs_dir: Path
    cache_dir: Path
    tools_dir: Path
    temp_dir: Path
    db_path: Path
    default_output_dir: Path
    is_portable: bool

    def ensure_directories(self) -> None:
        """Cria todos os diretorios locais necessarios sem exigir privilegios admin."""
        for directory in (
            self.data_dir,
            self.config_dir,
            self.logs_dir,
            self.cache_dir,
            self.tools_dir,
            self.temp_dir,
            self.default_output_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)

    @classmethod
    def resolve(
        cls,
        *,
        base_override: Path | None = None,
        portable: bool | None = None,
        app_root: Path | None = None,
    ) -> AppPaths:
        """Resolve os diretorios para modo instalado, portatil ou override de testes."""
        resolved_app_root = (app_root or get_application_root()).resolve()

        if base_override is not None:
            data_dir = base_override.resolve()
            is_portable = True if portable is None else portable
            default_output = data_dir / "Output"
        else:
            env_data_dir = os.environ.get("MEDIAFORGE_DATA_DIR", "").strip()
            is_portable = detect_portable_mode(resolved_app_root) if portable is None else portable

            if env_data_dir:
                data_dir = Path(env_data_dir).expanduser().resolve()
                default_output = data_dir / "Output"
            elif is_portable:
                portable_data = resolved_app_root / "data"
                if _is_writable_dir(portable_data):
                    data_dir = portable_data
                    default_output = resolved_app_root / "Output"
                else:
                    # Fallback seguro caso a pasta portatil seja somente leitura
                    local_app_data = Path(
                        os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")
                    )
                    data_dir = local_app_data / APP_IDENTIFIER
                    default_output = Path.home() / "Documents" / APP_IDENTIFIER
                    is_portable = False
            else:
                local_app_data = Path(
                    os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")
                )
                data_dir = local_app_data / APP_IDENTIFIER
                default_output = Path.home() / "Documents" / APP_IDENTIFIER

        paths = cls(
            root_dir=resolved_app_root,
            data_dir=data_dir,
            config_dir=data_dir / "config",
            logs_dir=data_dir / "logs",
            cache_dir=data_dir / "cache",
            tools_dir=data_dir / "tools",
            temp_dir=data_dir / "temp",
            db_path=data_dir / "mediaforge.db",
            default_output_dir=default_output,
            is_portable=is_portable,
        )
        paths.ensure_directories()
        return paths
