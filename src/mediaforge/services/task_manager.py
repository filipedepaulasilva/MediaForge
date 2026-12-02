"""Gerenciador central de tarefas com fila priorizada, concorrencia, cancelamento e recuperacao."""

from __future__ import annotations

import heapq
import itertools
import logging
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from mediaforge.core.constants import (
    DEFAULT_MAX_CONCURRENT_TASKS,
    MAX_CONCURRENT_TASKS,
    MIN_CONCURRENT_TASKS,
    TaskState,
)
from mediaforge.core.errors import MediaForgeError, TaskCancelledError
from mediaforge.core.events import EventBus
from mediaforge.models.task import TaskItem, TaskProgress, TaskResult, utc_now_iso
from mediaforge.security.file_safety import safe_remove_temp_file
from mediaforge.security.subprocess_runner import GLOBAL_PROCESS_REGISTRY
from mediaforge.storage.repositories import HistoryRepository, TaskQueueRepository

logger = logging.getLogger(__name__)


class TaskContext:
    """Contexto passado aos motores para reportar progresso, checar cancelamento e registrar temporarios."""

    def __init__(
        self,
        task: TaskItem,
        cancel_event: threading.Event,
        on_update: Callable[[TaskItem], None],
    ) -> None:
        self.task = task
        self.cancel_event = cancel_event
        self._on_update = on_update
        self._temp_paths: list[Path] = []
        self._lock = threading.Lock()

    @property
    def is_cancelled(self) -> bool:
        return self.cancel_event.is_set()

    def check_cancelled(self) -> None:
        """Lanca TaskCancelledError imediatamente se cancelamento foi solicitado."""
        if self.cancel_event.is_set():
            raise TaskCancelledError()

    def register_temp_path(self, path: Path) -> Path:
        """Registra caminho temporario pertencente ao MediaForge para limpeza garantida."""
        with self._lock:
            if path not in self._temp_paths:
                self._temp_paths.append(path)
        return path

    def cleanup_temp_paths(self) -> None:
        """Limpa apenas temporarios registrados por esta tarefa."""
        with self._lock:
            paths = list(self._temp_paths)
            self._temp_paths.clear()
        for path in paths:
            safe_remove_temp_file(path)

    def set_state(self, state: TaskState, message: str = "") -> None:
        self.task.state = state
        if message:
            self.task.progress.message = message
        self._on_update(self.task)

    def report_progress(
        self,
        *,
        percent: float | None = None,
        message: str | None = None,
        stage: str | None = None,
        speed_bytes_per_sec: float | None = None,
        downloaded_bytes: int | None = None,
        total_bytes: int | None = None,
        eta_seconds: float | None = None,
        current_item: int | None = None,
        total_items: int | None = None,
    ) -> None:
        """Atualiza progresso real sem inventar metricas nao informadas."""
        prog = self.task.progress
        if percent is not None:
            prog.percent = max(0.0, min(100.0, float(percent)))
        if message is not None:
            prog.message = message
        if stage is not None:
            prog.stage = stage
        if speed_bytes_per_sec is not None:
            prog.speed_bytes_per_sec = speed_bytes_per_sec
        if downloaded_bytes is not None:
            prog.downloaded_bytes = downloaded_bytes
        if total_bytes is not None:
            prog.total_bytes = total_bytes
        if eta_seconds is not None:
            prog.eta_seconds = eta_seconds
        if current_item is not None:
            prog.current_item = current_item
        if total_items is not None:
            prog.total_items = total_items
        self._on_update(self.task)


TaskRunnerFn = Callable[[TaskItem, TaskContext], TaskResult]


@dataclass(order=True)
class _ScheduledEntry:
    priority_weight: int
    sequence: int
    task_id: str = field(compare=False)


class TaskManager:
    """Gerenciador central de operacoes assincronas compartilhado por todos os modulos."""

    def __init__(
        self,
        *,
        event_bus: EventBus,
        history_repo: HistoryRepository | None = None,
        queue_repo: TaskQueueRepository | None = None,
        max_concurrent_tasks: int = DEFAULT_MAX_CONCURRENT_TASKS,
    ) -> None:
        self._event_bus = event_bus
        self._history_repo = history_repo
        self._queue_repo = queue_repo
        self._max_concurrent = max(
            MIN_CONCURRENT_TASKS,
            min(MAX_CONCURRENT_TASKS, max_concurrent_tasks),
        )

        self._lock = threading.RLock()
        self._tasks: dict[str, TaskItem] = {}
        self._runners: dict[str, TaskRunnerFn] = {}
        self._cancel_events: dict[str, threading.Event] = {}
        self._running_threads: dict[str, threading.Thread] = {}
        self._pending_heap: list[_ScheduledEntry] = []
        self._seq_counter = itertools.count()
        self._shutting_down = False

        # Recupera eventuais tarefas interrompidas de sessao anterior
        if self._queue_repo is not None:
            for interrupted in self._queue_repo.mark_active_as_interrupted():
                self._tasks[interrupted.task_id] = interrupted

    @property
    def max_concurrent_tasks(self) -> int:
        with self._lock:
            return self._max_concurrent

    def set_max_concurrent_tasks(self, limit: int) -> None:
        """Ajusta dinamicamente a concorrencia maxima e tenta despachar fila pendente."""
        with self._lock:
            self._max_concurrent = max(
                MIN_CONCURRENT_TASKS,
                min(MAX_CONCURRENT_TASKS, int(limit)),
            )
        self._dispatch_next()

    def submit(self, task: TaskItem, runner: TaskRunnerFn) -> TaskItem:
        """Enfileira uma nova tarefa e inicia execucao se houver vaga de concorrencia."""
        with self._lock:
            if self._shutting_down:
                raise MediaForgeError("O gerenciador de tarefas está sendo encerrado.")
            task.state = TaskState.PENDING
            task.progress = TaskProgress(percent=0.0, message="Na fila")
            self._tasks[task.task_id] = task
            self._runners[task.task_id] = runner
            self._cancel_events[task.task_id] = threading.Event()
            heapq.heappush(
                self._pending_heap,
                _ScheduledEntry(
                    priority_weight=task.priority.weight,
                    sequence=next(self._seq_counter),
                    task_id=task.task_id,
                ),
            )
            if self._queue_repo is not None:
                self._queue_repo.upsert_task(task)

        self._emit("task.added", task)
        self._dispatch_next()
        return task

    def retry(self, task_id: str) -> TaskItem | None:
        """Reenfileira uma tarefa que falhou, foi cancelada ou interrompida."""
        with self._lock:
            task = self._tasks.get(task_id)
            runner = self._runners.get(task_id)
            if task is None or runner is None:
                return None
            if task.state.is_active:
                return task
            task.state = TaskState.PENDING
            task.error_message = ""
            task.error_details = ""
            task.result = None
            task.started_at = None
            task.finished_at = None
            task.retry_count += 1
            task.progress = TaskProgress(percent=0.0, message="Aguardando nova tentativa")
            self._cancel_events[task.task_id] = threading.Event()
            heapq.heappush(
                self._pending_heap,
                _ScheduledEntry(
                    priority_weight=task.priority.weight,
                    sequence=next(self._seq_counter),
                    task_id=task.task_id,
                ),
            )
            if self._queue_repo is not None:
                self._queue_repo.upsert_task(task)

        self._emit("task.updated", task)
        self._dispatch_next()
        return task

    def cancel(self, task_id: str) -> bool:
        """Solicita cancelamento seguro de uma tarefa pendente ou em execucao."""
        with self._lock:
            task = self._tasks.get(task_id)
            if task is None or task.state.is_terminal:
                return False

            cancel_event = self._cancel_events.get(task_id)
            if cancel_event is not None:
                cancel_event.set()

            if task.state == TaskState.PENDING:
                task.state = TaskState.CANCELLED
                task.finished_at = utc_now_iso()
                task.progress.message = "Cancelado antes de iniciar"
                if self._queue_repo is not None:
                    self._queue_repo.upsert_task(task)
                if self._history_repo is not None:
                    self._history_repo.add_from_task(task, duration_seconds=0.0)
                notify_done = True
            else:
                task.state = TaskState.CANCELLING
                task.progress.message = "Cancelando com segurança..."
                if self._queue_repo is not None:
                    self._queue_repo.upsert_task(task)
                notify_done = False

        self._emit("task.updated", task)
        if notify_done:
            self._emit("task.finished", task)
        return True

    def cancel_all(self) -> int:
        """Cancela todas as tarefas ativas ou pendentes."""
        with self._lock:
            ids = [t.task_id for t in self._tasks.values() if t.state.is_active]
        cancelled = 0
        for tid in ids:
            if self.cancel(tid):
                cancelled += 1
        return cancelled

    def remove_task(self, task_id: str) -> bool:
        """Remove uma tarefa finalizada da lista em memoria."""
        with self._lock:
            task = self._tasks.get(task_id)
            if task is None or task.state.is_active:
                return False
            self._tasks.pop(task_id, None)
            self._runners.pop(task_id, None)
            self._cancel_events.pop(task_id, None)
        self._emit("task.removed", task_id)
        return True

    def clear_finished(self) -> int:
        """Limpa todas as tarefas concluidas/canceladas/erro da lista da fila."""
        with self._lock:
            to_remove = [tid for tid, t in self._tasks.items() if t.state.is_terminal]
            for tid in to_remove:
                self._tasks.pop(tid, None)
                self._runners.pop(tid, None)
                self._cancel_events.pop(tid, None)
            if self._queue_repo is not None:
                self._queue_repo.clear_finished()
        for tid in to_remove:
            self._emit("task.removed", tid)
        return len(to_remove)

    def get_task(self, task_id: str) -> TaskItem | None:
        with self._lock:
            return self._tasks.get(task_id)

    def list_tasks(self) -> list[TaskItem]:
        with self._lock:
            return list(self._tasks.values())

    def active_count(self) -> int:
        with self._lock:
            return sum(1 for t in self._tasks.values() if t.state.is_active)

    def overall_progress(self) -> float | None:
        """Calcula progresso medio geral das tarefas na fila ativa (None se fila vazia)."""
        with self._lock:
            relevant = [
                t
                for t in self._tasks.values()
                if t.state.is_active or t.state == TaskState.COMPLETED
            ]
            if not relevant:
                return None
            values: list[float] = []
            for task in relevant:
                if task.state == TaskState.COMPLETED:
                    values.append(100.0)
                elif task.progress.percent is not None:
                    values.append(task.progress.percent)
                else:
                    values.append(0.0)
            return sum(values) / len(values) if values else None

    def wait_all(self, timeout: float | None = None) -> bool:
        """Aguarda conclusao de todas as tarefas ativas (util para testes e shutdown)."""
        deadline = None if timeout is None else time.monotonic() + timeout
        while True:
            with self._lock:
                threads = list(self._running_threads.values())
                has_pending = any(t.state == TaskState.PENDING for t in self._tasks.values())
            if not threads and not has_pending:
                return True
            if deadline is not None and time.monotonic() >= deadline:
                return False
            for thread in threads:
                remaining = 0.05 if deadline is None else max(0.01, min(0.1, deadline - time.monotonic()))
                thread.join(timeout=remaining)
            time.sleep(0.02)

    def shutdown(self, *, cancel_active: bool = True, timeout: float = 5.0) -> None:
        """Encerra com seguranca fila, workers e quaisquer subprocessos ativos."""
        with self._lock:
            self._shutting_down = True
        if cancel_active:
            self.cancel_all()
        GLOBAL_PROCESS_REGISTRY.terminate_all(timeout=2.0)
        self.wait_all(timeout=timeout)

    def _dispatch_next(self) -> None:
        with self._lock:
            if self._shutting_down:
                return
            while len(self._running_threads) < self._max_concurrent and self._pending_heap:
                entry = heapq.heappop(self._pending_heap)
                task = self._tasks.get(entry.task_id)
                runner = self._runners.get(entry.task_id)
                cancel_event = self._cancel_events.get(entry.task_id)
                if task is None or runner is None or cancel_event is None:
                    continue
                if task.state != TaskState.PENDING:
                    continue

                task.state = TaskState.PREPARING
                task.started_at = utc_now_iso()
                task.progress.message = "Preparando..."
                if self._queue_repo is not None:
                    self._queue_repo.upsert_task(task)

                worker = threading.Thread(
                    target=self._run_worker,
                    args=(task, runner, cancel_event),
                    name=f"mf-task-{task.task_id}",
                    daemon=True,
                )
                self._running_threads[task.task_id] = worker
                worker.start()

    def _run_worker(
        self,
        task: TaskItem,
        runner: TaskRunnerFn,
        cancel_event: threading.Event,
    ) -> None:
        started_mono = time.monotonic()
        ctx = TaskContext(task, cancel_event, self._handle_task_progress)
        self._emit("task.updated", task)
        try:
            ctx.check_cancelled()
            task.state = TaskState.RUNNING
            self._handle_task_progress(task)

            result = runner(task, ctx)

            ctx.check_cancelled()
            task.state = TaskState.FINALIZING
            self._handle_task_progress(task)

            task.result = result
            task.state = TaskState.COMPLETED
            task.progress.percent = 100.0
            task.progress.message = result.summary or "Concluído"
            task.finished_at = utc_now_iso()
        except TaskCancelledError as exc:
            ctx.cleanup_temp_paths()
            task.state = TaskState.CANCELLED
            task.error_message = exc.user_message
            task.progress.message = "Cancelado"
            task.finished_at = utc_now_iso()
        except MediaForgeError as exc:
            ctx.cleanup_temp_paths()
            task.state = TaskState.ERROR
            task.error_message = exc.user_message
            task.error_details = exc.details
            task.progress.message = exc.user_message
            task.finished_at = utc_now_iso()
            logger.warning("Tarefa %s falhou: %s (%s)", task.task_id, exc.user_message, exc.details)
        except Exception as exc:
            ctx.cleanup_temp_paths()
            task.state = TaskState.ERROR
            task.error_message = f"Erro inesperado ao executar operação: {exc}"
            task.error_details = repr(exc)
            task.progress.message = task.error_message
            task.finished_at = utc_now_iso()
            logger.exception("Erro nao tratado na tarefa %s", task.task_id)
        finally:
            duration = time.monotonic() - started_mono
            with self._lock:
                self._running_threads.pop(task.task_id, None)
                if self._queue_repo is not None:
                    self._queue_repo.upsert_task(task)
                if self._history_repo is not None:
                    self._history_repo.add_from_task(task, duration_seconds=duration)
            self._emit("task.updated", task)
            self._emit("task.finished", task)
            self._dispatch_next()

    def _handle_task_progress(self, task: TaskItem) -> None:
        self._emit("task.updated", task)

    def _emit(self, event_name: str, payload: object) -> None:
        self._event_bus.publish(event_name, payload)
