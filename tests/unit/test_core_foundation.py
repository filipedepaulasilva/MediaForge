"""Testes unitarios da fundacao (M1): caminhos, i18n, formato, presets, storage e TaskManager."""

from __future__ import annotations

import logging
import threading
import time
from pathlib import Path

import pytest

from mediaforge.core.constants import TaskPriority, TaskState, TaskType
from mediaforge.core.errors import ConversionError, ValidationError
from mediaforge.core.events import EventBus
from mediaforge.core.format_registry import (
    DEFAULT_FORMAT_REGISTRY,
    ConversionFidelity,
    FormatCategory,
    SupportStatus,
)
from mediaforge.core.i18n import I18nManager
from mediaforge.core.logging_setup import configure_logging
from mediaforge.core.paths import AppPaths, detect_portable_mode
from mediaforge.core.presets import ConversionPreset, get_builtin_presets
from mediaforge.models.settings import AppSettings
from mediaforge.models.task import TaskItem, TaskResult
from mediaforge.services.task_manager import TaskContext, TaskManager
from mediaforge.storage.database import DatabaseManager
from mediaforge.storage.repositories import (
    HistoryRepository,
    PresetRepository,
    SettingsRepository,
    TaskQueueRepository,
)


@pytest.mark.unit
def test_portable_mode_detection(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MEDIAFORGE_PORTABLE", raising=False)
    assert not detect_portable_mode(tmp_path)
    (tmp_path / "portable.marker").write_text("", encoding="utf-8")
    assert detect_portable_mode(tmp_path)

    paths = AppPaths.resolve(app_root=tmp_path)
    assert paths.is_portable is True
    assert paths.data_dir == (tmp_path / "data").resolve()
    assert paths.db_path.parent == paths.data_dir


@pytest.mark.unit
def test_i18n_switches_languages_and_interpolates() -> None:
    i18n = I18nManager("pt_BR")
    assert i18n.t("nav.home") == "Início"
    assert "3" in i18n.t("dialog.active_tasks_body", count=3)

    events: list[str] = []
    i18n.subscribe(events.append)
    i18n.set_language("en_US")
    assert i18n.t("nav.home") == "Home"
    assert events == ["en_US"]


@pytest.mark.unit
def test_format_registry_single_source_of_truth() -> None:
    reg = DEFAULT_FORMAT_REGISTRY
    # Conversoes validas
    assert reg.can_convert("mp4", "mkv")
    assert reg.can_convert("mp4", "mp3")
    assert reg.can_convert("png", "webp")
    assert reg.can_convert("svg", "png")
    assert reg.can_convert("pdf", "docx")
    assert reg.can_convert("srt", "vtt")
    assert reg.can_convert("zip", "7z")

    # Conversoes explicitamente proibidas (nao prometer impossivel)
    assert not reg.can_convert("png", "svg")
    assert not reg.can_convert("zip", "rar")
    assert not reg.can_convert("mp3", "pdf")

    # PDF -> DOCX deve estar claramente marcado como reconstrucao aproximada
    pdf_to_docx = reg.get_rule("pdf", "docx")
    assert pdf_to_docx is not None
    assert pdf_to_docx.fidelity == ConversionFidelity.APPROXIMATE_RECONSTRUCTION
    assert "APROXIMADA" in pdf_to_docx.warning.upper()

    # RAR -> ZIP requer 7zip
    rar_to_zip = reg.get_rule("rar", "zip")
    assert rar_to_zip is not None
    assert rar_to_zip.status == SupportStatus.OPTIONAL_DEPENDENCY
    assert "7zip" in rar_to_zip.required_dependencies

    # Lote comum entre PNG e JPG inclui WEBP e PDF
    common = reg.get_common_targets(["png", "jpg"])
    assert "webp" in common
    assert "pdf" in common

    # Matriz Markdown gerada com todas as categorias
    md = reg.generate_markdown_matrix()
    for cat in FormatCategory:
        assert cat.value.title() in md


@pytest.mark.unit
def test_settings_persistence_export_import(
    settings_repo: SettingsRepository,
    tmp_path: Path,
) -> None:
    initial = settings_repo.load()
    assert initial.language == "pt_BR"

    updated = AppSettings(
        theme="dark",
        language="en_US",
        max_concurrent_tasks=99,  # deve ser limitado ao maximo seguro
        download_speed_limit_kbps=500,
    )
    saved = settings_repo.save(updated)
    assert saved.max_concurrent_tasks == 8
    assert settings_repo.load().theme == "dark"

    export_file = tmp_path / "settings_backup.json"
    settings_repo.export_to_file(export_file)
    assert export_file.is_file()

    settings_repo.reset()
    assert settings_repo.load().theme == "system"

    restored = settings_repo.import_from_file(export_file)
    assert restored.theme == "dark"
    assert restored.language == "en_US"


@pytest.mark.unit
def test_presets_builtin_and_custom_crud(preset_repo: PresetRepository) -> None:
    assert len(get_builtin_presets("video")) >= 9
    assert len(get_builtin_presets("audio")) >= 7
    assert len(get_builtin_presets("image")) >= 6

    custom = preset_repo.save_custom(
        ConversionPreset(
            preset_id="my_custom_video",
            name="Meu Preset 720p",
            category="video",
            target_format="mp4",
            description="Preset personalizado",
            options={"max_height": 720, "crf": 24},
            builtin=False,
        )
    )
    assert any(p.preset_id == custom.preset_id for p in preset_repo.list_all("video"))

    with pytest.raises(ValidationError):
        preset_repo.delete_custom("video_mp4_compatible")

    assert preset_repo.delete_custom(custom.preset_id) is True


@pytest.mark.unit
def test_task_manager_execution_priority_cancel_retry_and_history(
    task_manager: TaskManager,
    history_repo: HistoryRepository,
    tmp_path: Path,
) -> None:
    out_file = tmp_path / "out.txt"

    def ok_runner(task: TaskItem, ctx: TaskContext) -> TaskResult:
        ctx.report_progress(percent=50.0, message="Metade")
        out_file.write_text("ok", encoding="utf-8")
        return TaskResult(output_paths=[out_file], summary="Conversão concluída")

    task = TaskItem(
        title="Teste OK",
        task_type=TaskType.CONVERSION,
        source_paths=[tmp_path / "in.txt"],
        output_dir=tmp_path,
        target_format="txt",
        priority=TaskPriority.HIGH,
    )
    task_manager.submit(task, ok_runner)
    assert task_manager.wait_all(timeout=5.0)
    assert task.state == TaskState.COMPLETED
    assert task.progress.percent == 100.0

    entries = history_repo.list_entries()
    assert len(entries) == 1
    assert entries[0].state == TaskState.COMPLETED.value

    # Teste de cancelamento cooperativo
    started = threading.Event()

    def slow_runner(t: TaskItem, ctx: TaskContext) -> TaskResult:
        started.set()
        for _ in range(100):
            ctx.check_cancelled()
            time.sleep(0.02)
        return TaskResult()

    c_task = TaskItem(title="Teste Cancelar", task_type=TaskType.CONVERSION)
    task_manager.submit(c_task, slow_runner)
    assert started.wait(timeout=2.0)
    assert task_manager.cancel(c_task.task_id) is True
    assert task_manager.wait_all(timeout=5.0)
    assert c_task.state == TaskState.CANCELLED

    # Teste de erro e retry
    attempts = {"n": 0}

    def flaky_runner(t: TaskItem, ctx: TaskContext) -> TaskResult:
        attempts["n"] += 1
        if attempts["n"] == 1:
            raise ConversionError("Falha transitória")
        return TaskResult(summary="Sucesso no retry")

    f_task = TaskItem(title="Teste Retry", task_type=TaskType.CONVERSION)
    task_manager.submit(f_task, flaky_runner)
    assert task_manager.wait_all(timeout=5.0)
    assert f_task.state == TaskState.ERROR

    task_manager.retry(f_task.task_id)
    assert task_manager.wait_all(timeout=5.0)
    assert f_task.state == TaskState.COMPLETED
    assert f_task.retry_count == 1


@pytest.mark.unit
def test_interrupted_task_recovery_on_startup(
    db_manager: DatabaseManager,
    event_bus: EventBus,
) -> None:
    queue_repo = TaskQueueRepository(db_manager)
    dangling = TaskItem(title="Em andamento antes do crash", task_type=TaskType.DOWNLOAD)
    dangling.state = TaskState.RUNNING
    queue_repo.upsert_task(dangling)

    recovered_manager = TaskManager(event_bus=event_bus, queue_repo=queue_repo)
    try:
        task = recovered_manager.get_task(dangling.task_id)
        assert task is not None
        assert task.state == TaskState.INTERRUPTED
    finally:
        recovered_manager.shutdown()


@pytest.mark.unit
def test_logging_redacts_secrets(tmp_path: Path) -> None:
    log_path = configure_logging(tmp_path / "logs")
    logger = logging.getLogger("mediaforge.test_redact")
    logger.info("URL https://alice:supersecret@example.com/file?token=abc123 password=minhasenha")
    for h in logging.getLogger("mediaforge").handlers:
        h.flush()
    content = log_path.read_text(encoding="utf-8")
    assert "supersecret" not in content
    assert "abc123" not in content
    assert "minhasenha" not in content
    assert "[REDACTED]" in content
