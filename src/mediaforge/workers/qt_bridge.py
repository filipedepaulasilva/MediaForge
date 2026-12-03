"""Ponte thread-safe entre EventBus/TaskManager e sinais PySide6 na thread da UI."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal

from mediaforge.core.events import EventBus


class TaskEventBridge(QObject):
    """Converte eventos do EventBus (vindos de worker threads) em sinais Qt thread-safe."""

    task_added = Signal(object)
    task_updated = Signal(object)
    task_finished = Signal(object)
    task_removed = Signal(str)

    def __init__(self, event_bus: EventBus, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._event_bus = event_bus
        self._event_bus.subscribe("task.added", self._on_event)
        self._event_bus.subscribe("task.updated", self._on_event)
        self._event_bus.subscribe("task.finished", self._on_event)
        self._event_bus.subscribe("task.removed", self._on_event)

    def _on_event(self, event_name: str, payload: Any) -> None:
        if event_name == "task.added":
            self.task_added.emit(payload)
        elif event_name == "task.updated":
            self.task_updated.emit(payload)
        elif event_name == "task.finished":
            self.task_finished.emit(payload)
        elif event_name == "task.removed":
            self.task_removed.emit(str(payload))

    def detach(self) -> None:
        self._event_bus.unsubscribe("task.added", self._on_event)
        self._event_bus.unsubscribe("task.updated", self._on_event)
        self._event_bus.unsubscribe("task.finished", self._on_event)
        self._event_bus.unsubscribe("task.removed", self._on_event)


class _AsyncSignals(QObject):
    succeeded = Signal(object)
    failed = Signal(object)
    finished = Signal()


class AsyncCallRunnable(QRunnable):
    """Executa uma funcao arbitraria no QThreadPool sem travar a interface grafica."""

    def __init__(self, fn: Callable[[], Any]) -> None:
        super().__init__()
        self._fn = fn
        self.signals = _AsyncSignals()
        self.setAutoDelete(True)

    def run(self) -> None:
        try:
            result = self._fn()
        except Exception as exc:
            try:
                self.signals.failed.emit(exc)
            except RuntimeError:
                _ACTIVE_RUNNABLES.discard(self)
                return
        else:
            try:
                self.signals.succeeded.emit(result)
            except RuntimeError:
                _ACTIVE_RUNNABLES.discard(self)
                return
        finally:
            try:
                self.signals.finished.emit()
            except RuntimeError:
                _ACTIVE_RUNNABLES.discard(self)


# Mantem referencia viva aos runnables e seus QObjects de sinais ate concluirem (evita GC prematuro no PySide6)
_ACTIVE_RUNNABLES: set[AsyncCallRunnable] = set()


def run_in_background(
    fn: Callable[[], Any],
    *,
    on_success: Callable[[Any], None] | None = None,
    on_error: Callable[[Exception], None] | None = None,
    on_finished: Callable[[], None] | None = None,
) -> AsyncCallRunnable:
    """Agenda execucao assincrona no QThreadPool global com callbacks na thread principal."""
    runnable = AsyncCallRunnable(fn)
    _ACTIVE_RUNNABLES.add(runnable)

    def _cleanup() -> None:
        _ACTIVE_RUNNABLES.discard(runnable)
        if on_finished is not None:
            on_finished()

    if on_success is not None:
        runnable.signals.succeeded.connect(on_success)
    if on_error is not None:
        runnable.signals.failed.connect(on_error)
    runnable.signals.finished.connect(_cleanup)
    QThreadPool.globalInstance().start(runnable)
    return runnable
