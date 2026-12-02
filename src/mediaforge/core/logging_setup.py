"""Configuracao centralizada de logs rotativos com redacao de dados sensiveis."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from mediaforge.security.log_redactor import LogRedactorFilter

LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def configure_logging(
    logs_dir: Path,
    *,
    level: int = logging.INFO,
    enable_console: bool = False,
) -> Path:
    """Inicializa logging rotativo seguro no diretorio de logs da aplicacao."""
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_file = logs_dir / "mediaforge.log"

    root_logger = logging.getLogger("mediaforge")
    root_logger.setLevel(level)

    # Evita duplicar handlers em reinicializacoes ou testes
    for handler in list(root_logger.handlers):
        root_logger.removeHandler(handler)
        handler.close()

    redactor = LogRedactorFilter()
    formatter = logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT)

    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)
    file_handler.addFilter(redactor)
    root_logger.addHandler(file_handler)

    if enable_console:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(level)
        console_handler.setFormatter(formatter)
        console_handler.addFilter(redactor)
        root_logger.addHandler(console_handler)

    root_logger.propagate = False
    return log_file
