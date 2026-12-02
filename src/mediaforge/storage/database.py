"""Gerenciador de conexao SQLite thread-safe com WAL mode e migracoes automaticas."""

from __future__ import annotations

import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from mediaforge.core.errors import StorageError
from mediaforge.storage.migrations import apply_migrations


class DatabaseManager:
    """Encapsula acesso seguro ao banco SQLite local do MediaForge."""

    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path.resolve()
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._schema_version = 0
        self.initialize()

    @property
    def db_path(self) -> Path:
        return self._db_path

    @property
    def schema_version(self) -> int:
        return self._schema_version

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(
            str(self._db_path),
            timeout=15.0,
            isolation_level=None,
            check_same_thread=False,
        )
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        conn.execute("PRAGMA busy_timeout=5000;")
        return conn

    def initialize(self) -> None:
        """Inicializa banco e executa migracoes pendentes."""
        with self._lock:
            try:
                conn = self._connect()
                try:
                    conn.execute("BEGIN")
                    self._schema_version = apply_migrations(conn)
                except Exception:
                    conn.rollback()
                    raise
                finally:
                    conn.close()
            except sqlite3.Error as exc:
                raise StorageError(
                    "Falha ao inicializar banco de dados local do MediaForge.",
                    details=str(exc),
                    cause=exc,
                ) from exc

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Fornece conexao transacional com commit/rollback garantidos."""
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN")
                yield conn
                conn.commit()
            except sqlite3.Error as exc:
                conn.rollback()
                raise StorageError(
                    "Erro ao gravar dados no banco local.",
                    details=str(exc),
                    cause=exc,
                ) from exc
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    @contextmanager
    def read_only(self) -> Iterator[sqlite3.Connection]:
        """Fornece conexao para consultas de leitura."""
        with self._lock:
            conn = self._connect()
            try:
                yield conn
            except sqlite3.Error as exc:
                raise StorageError(
                    "Erro ao consultar banco de dados local.",
                    details=str(exc),
                    cause=exc,
                ) from exc
            finally:
                conn.close()
