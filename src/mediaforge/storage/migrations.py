"""Migracoes versionadas do banco de dados SQLite do MediaForge."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable

MigrationFunc = Callable[[sqlite3.Connection], None]


def _migration_001_initial_schema(conn: sqlite3.Connection) -> None:
    """Cria schema inicial de configuracoes, presets, fila, historico e cache de dependencias."""
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS app_metadata (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS presets (
            preset_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            target_format TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            options_json TEXT NOT NULL,
            disclaimer TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS task_queue (
            task_id TEXT PRIMARY KEY,
            task_type TEXT NOT NULL,
            title TEXT NOT NULL,
            source_paths_json TEXT NOT NULL,
            source_url TEXT NOT NULL DEFAULT '',
            output_dir TEXT NOT NULL DEFAULT '',
            target_format TEXT NOT NULL DEFAULT '',
            options_json TEXT NOT NULL DEFAULT '{}',
            priority TEXT NOT NULL DEFAULT 'normal',
            state TEXT NOT NULL,
            progress_percent REAL,
            progress_message TEXT NOT NULL DEFAULT '',
            error_message TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            started_at TEXT,
            finished_at TEXT
        );

        CREATE TABLE IF NOT EXISTS history (
            entry_id TEXT PRIMARY KEY,
            task_id TEXT NOT NULL,
            task_type TEXT NOT NULL,
            title TEXT NOT NULL,
            source_display TEXT NOT NULL,
            output_paths_json TEXT NOT NULL,
            target_format TEXT NOT NULL DEFAULT '',
            state TEXT NOT NULL,
            summary TEXT NOT NULL DEFAULT '',
            error_message TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            finished_at TEXT,
            duration_seconds REAL
        );

        CREATE INDEX IF NOT EXISTS idx_history_created_at ON history(created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_history_task_type ON history(task_type);
        CREATE INDEX IF NOT EXISTS idx_task_queue_state ON task_queue(state);

        CREATE TABLE IF NOT EXISTS dependency_cache (
            dep_key TEXT PRIMARY KEY,
            status TEXT NOT NULL,
            executable_path TEXT NOT NULL DEFAULT '',
            version TEXT NOT NULL DEFAULT '',
            source TEXT NOT NULL DEFAULT '',
            error_message TEXT NOT NULL DEFAULT '',
            checked_at TEXT NOT NULL
        );
        """
    )


MIGRATIONS: tuple[tuple[int, str, MigrationFunc], ...] = (
    (1, "initial_schema", _migration_001_initial_schema),
)


def apply_migrations(conn: sqlite3.Connection) -> int:
    """Aplica migracoes pendentes de forma transacional e retorna versao atual do schema."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            applied_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
        """
    )
    row = conn.execute("SELECT COALESCE(MAX(version), 0) FROM schema_migrations").fetchone()
    current_version = int(row[0]) if row else 0

    for version, name, migrate_fn in MIGRATIONS:
        if version > current_version:
            migrate_fn(conn)
            conn.execute(
                "INSERT INTO schema_migrations (version, name) VALUES (?, ?)",
                (version, name),
            )
            current_version = version

    conn.commit()
    return current_version
