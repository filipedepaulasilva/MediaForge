"""Repositorios SQLite para configuracoes, presets, historico, fila e cache de dependencias."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from mediaforge.core.constants import TaskPriority, TaskState, TaskType
from mediaforge.core.errors import ValidationError
from mediaforge.core.presets import BUILTIN_PRESETS, ConversionPreset
from mediaforge.models.settings import AppSettings
from mediaforge.models.task import HistoryEntry, TaskItem, utc_now_iso
from mediaforge.storage.database import DatabaseManager


class SettingsRepository:
    """Persistencia de preferencias da aplicacao com exportacao/importacao segura."""

    _SETTINGS_KEY = "app_settings"

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def load(self) -> AppSettings:
        """Carrega preferencias atuais ou retorna padroes validados."""
        with self._db.read_only() as conn:
            row = conn.execute(
                "SELECT value_json FROM settings WHERE key = ?",
                (self._SETTINGS_KEY,),
            ).fetchone()
        if not row:
            return AppSettings().validated()
        try:
            data = json.loads(row["value_json"])
            return AppSettings.from_dict(data if isinstance(data, dict) else {})
        except (json.JSONDecodeError, TypeError):
            return AppSettings().validated()

    def save(self, settings: AppSettings) -> AppSettings:
        """Valida e salva as preferencias locais."""
        clean = settings.validated()
        now = utc_now_iso()
        payload = json.dumps(clean.to_dict(), ensure_ascii=False)
        with self._db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO settings (key, value_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    value_json = excluded.value_json,
                    updated_at = excluded.updated_at
                """,
                (self._SETTINGS_KEY, payload, now),
            )
        return clean

    def reset(self, *, default_output_dir: str = "") -> AppSettings:
        """Restaura configuracoes de fabrica preservando o diretorio padrao se informado."""
        defaults = AppSettings(default_output_dir=default_output_dir).validated()
        return self.save(defaults)

    def export_to_file(self, destination: Path) -> Path:
        """Exporta configuracoes atuais para JSON legivel sem segredos."""
        settings = self.load()
        data = {"mediaforge_settings_version": 1, "settings": settings.to_dict()}
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(data, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return destination

    def import_from_file(self, source: Path) -> AppSettings:
        """Importa configuracoes de arquivo JSON validado."""
        try:
            raw = json.loads(source.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValidationError(
                f"Arquivo de configurações inválido: {source.name}",
                details=str(exc),
                cause=exc,
            ) from exc

        payload = raw.get("settings") if isinstance(raw, dict) and "settings" in raw else raw
        if not isinstance(payload, dict):
            raise ValidationError("Estrutura JSON de configurações não reconhecida.")
        return self.save(AppSettings.from_dict(payload))


class PresetRepository:
    """Gerencia presets embutidos + presets personalizados do usuario."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db
        self._builtin_ids = {p.preset_id for p in BUILTIN_PRESETS}

    def list_all(self, category: str | None = None) -> list[ConversionPreset]:
        """Lista todos os presets (embutidos + personalizados)."""
        builtins = [
            p for p in BUILTIN_PRESETS if category is None or p.category == category
        ]
        custom = self.list_custom(category=category)
        return [*builtins, *custom]

    def list_custom(self, category: str | None = None) -> list[ConversionPreset]:
        """Lista apenas presets criados pelo usuario."""
        query = "SELECT * FROM presets"
        params: tuple[Any, ...] = ()
        if category is not None:
            query += " WHERE category = ?"
            params = (category,)
        query += " ORDER BY name COLLATE NOCASE ASC"

        with self._db.read_only() as conn:
            rows = conn.execute(query, params).fetchall()

        result: list[ConversionPreset] = []
        for row in rows:
            result.append(
                ConversionPreset(
                    preset_id=row["preset_id"],
                    name=row["name"],
                    category=row["category"],
                    target_format=row["target_format"],
                    description=row["description"],
                    options=json.loads(row["options_json"]),
                    builtin=False,
                    disclaimer=row["disclaimer"],
                )
            )
        return result

    def save_custom(self, preset: ConversionPreset) -> ConversionPreset:
        """Cria ou atualiza um preset personalizado."""
        if preset.preset_id in self._builtin_ids:
            raise ValidationError("Presets embutidos não podem ser sobrescritos diretamente.")
        if not preset.name.strip():
            raise ValidationError("O nome do preset não pode ser vazio.")

        preset_id = preset.preset_id.strip() or f"custom_{uuid.uuid4().hex[:10]}"
        now = utc_now_iso()
        saved = ConversionPreset(
            preset_id=preset_id,
            name=preset.name.strip(),
            category=preset.category.strip().lower(),
            target_format=preset.target_format.strip().lstrip(".").lower(),
            description=preset.description.strip(),
            options=dict(preset.options),
            builtin=False,
            disclaimer=preset.disclaimer,
        )
        with self._db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO presets (
                    preset_id, name, category, target_format, description,
                    options_json, disclaimer, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(preset_id) DO UPDATE SET
                    name = excluded.name,
                    category = excluded.category,
                    target_format = excluded.target_format,
                    description = excluded.description,
                    options_json = excluded.options_json,
                    disclaimer = excluded.disclaimer,
                    updated_at = excluded.updated_at
                """,
                (
                    saved.preset_id,
                    saved.name,
                    saved.category,
                    saved.target_format,
                    saved.description,
                    json.dumps(saved.options, ensure_ascii=False),
                    saved.disclaimer,
                    now,
                    now,
                ),
            )
        return saved

    def delete_custom(self, preset_id: str) -> bool:
        """Exclui um preset personalizado pelo ID."""
        if preset_id in self._builtin_ids:
            raise ValidationError("Presets embutidos não podem ser excluídos.")
        with self._db.transaction() as conn:
            cur = conn.execute("DELETE FROM presets WHERE preset_id = ?", (preset_id,))
            return cur.rowcount > 0


class HistoryRepository:
    """Persistencia do historico de conversoes, ferramentas e downloads."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def add_from_task(
        self,
        task: TaskItem,
        *,
        duration_seconds: float | None = None,
    ) -> HistoryEntry:
        """Registra o resultado de uma tarefa no historico local."""
        entry_id = uuid.uuid4().hex[:12]
        source_display = (
            task.source_url
            if task.source_url
            else ", ".join(p.name for p in task.source_paths)
        )
        outputs = [str(p) for p in task.result.output_paths] if task.result else []
        summary = task.result.summary if task.result else ""

        entry = HistoryEntry(
            entry_id=entry_id,
            task_id=task.task_id,
            task_type=task.task_type.value,
            title=task.title,
            source_display=source_display,
            output_paths=outputs,
            target_format=task.target_format,
            state=task.state.value,
            summary=summary,
            error_message=task.error_message,
            created_at=task.created_at,
            finished_at=task.finished_at,
            duration_seconds=duration_seconds,
        )
        with self._db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO history (
                    entry_id, task_id, task_type, title, source_display,
                    output_paths_json, target_format, state, summary,
                    error_message, created_at, finished_at, duration_seconds
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    entry.entry_id,
                    entry.task_id,
                    entry.task_type,
                    entry.title,
                    entry.source_display,
                    json.dumps(entry.output_paths, ensure_ascii=False),
                    entry.target_format,
                    entry.state,
                    entry.summary,
                    entry.error_message,
                    entry.created_at,
                    entry.finished_at,
                    entry.duration_seconds,
                ),
            )
        return entry

    def list_entries(
        self,
        *,
        limit: int = 200,
        task_type: str | None = None,
        state: str | None = None,
        search: str = "",
    ) -> list[HistoryEntry]:
        """Consulta historico mais recente com filtros opcionais."""
        like = f"%{search.strip()}%" if search.strip() else ""
        with self._db.read_only() as conn:
            rows = conn.execute(
                """
                SELECT * FROM history
                WHERE (? IS NULL OR task_type = ?)
                  AND (? IS NULL OR state = ?)
                  AND (? = '' OR title LIKE ? OR source_display LIKE ? OR target_format LIKE ?)
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (
                    task_type,
                    task_type,
                    state,
                    state,
                    like,
                    like,
                    like,
                    like,
                    limit,
                ),
            ).fetchall()

        return [
            HistoryEntry(
                entry_id=row["entry_id"],
                task_id=row["task_id"],
                task_type=row["task_type"],
                title=row["title"],
                source_display=row["source_display"],
                output_paths=json.loads(row["output_paths_json"]),
                target_format=row["target_format"],
                state=row["state"],
                summary=row["summary"],
                error_message=row["error_message"],
                created_at=row["created_at"],
                finished_at=row["finished_at"],
                duration_seconds=row["duration_seconds"],
            )
            for row in rows
        ]

    def delete_entry(self, entry_id: str) -> bool:
        """Remove um registro especifico do historico (nao exclui arquivos do disco)."""
        with self._db.transaction() as conn:
            cur = conn.execute("DELETE FROM history WHERE entry_id = ?", (entry_id,))
            return cur.rowcount > 0

    def clear_all(self) -> int:
        """Limpa todo o historico local (nao exclui arquivos do disco)."""
        with self._db.transaction() as conn:
            cur = conn.execute("DELETE FROM history")
            return cur.rowcount


class TaskQueueRepository:
    """Persiste estado da fila para recuperacao de tarefas interrompidas."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def upsert_task(self, task: TaskItem) -> None:
        """Insere ou atualiza snapshot da tarefa no SQLite."""
        with self._db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO task_queue (
                    task_id, task_type, title, source_paths_json, source_url,
                    output_dir, target_format, options_json, priority, state,
                    progress_percent, progress_message, error_message,
                    created_at, started_at, finished_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(task_id) DO UPDATE SET
                    state = excluded.state,
                    progress_percent = excluded.progress_percent,
                    progress_message = excluded.progress_message,
                    error_message = excluded.error_message,
                    started_at = excluded.started_at,
                    finished_at = excluded.finished_at
                """,
                (
                    task.task_id,
                    task.task_type.value,
                    task.title,
                    json.dumps([str(p) for p in task.source_paths], ensure_ascii=False),
                    task.source_url,
                    str(task.output_dir) if task.output_dir else "",
                    task.target_format,
                    json.dumps(task.options, ensure_ascii=False, default=str),
                    task.priority.value,
                    task.state.value,
                    task.progress.percent,
                    task.progress.message,
                    task.error_message,
                    task.created_at,
                    task.started_at,
                    task.finished_at,
                ),
            )

    def mark_active_as_interrupted(self) -> list[TaskItem]:
        """Na inicializacao, marca tarefas que ficaram ativas em execucao anterior como INTERRUPTED."""
        active_states = (
            TaskState.PENDING.value,
            TaskState.PREPARING.value,
            TaskState.RUNNING.value,
            TaskState.PAUSED.value,
            TaskState.CANCELLING.value,
            TaskState.FINALIZING.value,
        )
        now = utc_now_iso()
        with self._db.transaction() as conn:
            rows = conn.execute(
                "SELECT * FROM task_queue WHERE state IN (?, ?, ?, ?, ?, ?)",
                active_states,
            ).fetchall()
            if rows:
                conn.execute(
                    """
                    UPDATE task_queue
                    SET state = ?, finished_at = ?, error_message = ?
                    WHERE state IN (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        TaskState.INTERRUPTED.value,
                        now,
                        "Tarefa interrompida pelo encerramento anterior do aplicativo.",
                        *active_states,
                    ),
                )

        recovered: list[TaskItem] = []
        for row in rows:
            recovered.append(
                TaskItem(
                    task_id=row["task_id"],
                    task_type=TaskType(row["task_type"]),
                    title=row["title"],
                    source_paths=[Path(p) for p in json.loads(row["source_paths_json"])],
                    source_url=row["source_url"],
                    output_dir=Path(row["output_dir"]) if row["output_dir"] else None,
                    target_format=row["target_format"],
                    options=json.loads(row["options_json"]),
                    priority=TaskPriority(row["priority"]),
                    state=TaskState.INTERRUPTED,
                    error_message="Tarefa interrompida pelo encerramento anterior do aplicativo.",
                    created_at=row["created_at"],
                    started_at=row["started_at"],
                    finished_at=now,
                )
            )
        return recovered

    def clear_finished(self) -> int:
        """Remove tarefas ja finalizadas da tabela de fila."""
        terminal = (
            TaskState.COMPLETED.value,
            TaskState.CANCELLED.value,
            TaskState.ERROR.value,
            TaskState.INTERRUPTED.value,
        )
        with self._db.transaction() as conn:
            cur = conn.execute(
                "DELETE FROM task_queue WHERE state IN (?, ?, ?, ?)",
                terminal,
            )
            return cur.rowcount


class DependencyCacheRepository:
    """Armazena cache da ultima deteccao de dependencias."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def save_status(
        self,
        dep_key: str,
        status: str,
        executable_path: str,
        version: str,
        source: str,
        error_message: str = "",
    ) -> None:
        now = utc_now_iso()
        with self._db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO dependency_cache (
                    dep_key, status, executable_path, version, source, error_message, checked_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(dep_key) DO UPDATE SET
                    status = excluded.status,
                    executable_path = excluded.executable_path,
                    version = excluded.version,
                    source = excluded.source,
                    error_message = excluded.error_message,
                    checked_at = excluded.checked_at
                """,
                (dep_key, status, executable_path, version, source, error_message, now),
            )

    def load_all(self) -> dict[str, dict[str, str]]:
        with self._db.read_only() as conn:
            rows = conn.execute("SELECT * FROM dependency_cache").fetchall()
        return {
            row["dep_key"]: {
                "status": row["status"],
                "executable_path": row["executable_path"],
                "version": row["version"],
                "source": row["source"],
                "error_message": row["error_message"],
                "checked_at": row["checked_at"],
            }
            for row in rows
        }
