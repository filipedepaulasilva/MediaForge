"""Barramento de eventos leve e thread-safe desacoplado da interface Qt."""

from __future__ import annotations

import logging
import threading
from collections import defaultdict
from collections.abc import Callable
from typing import Any

logger = logging.getLogger(__name__)

EventCallback = Callable[[str, Any], None]


class EventBus:
    """Publicador/assinante de eventos de dominio em memoria."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._subscribers: dict[str, list[EventCallback]] = defaultdict(list)

    def subscribe(self, event_name: str, callback: EventCallback) -> None:
        """Registra um callback para um evento especifico ou '*' para todos."""
        with self._lock:
            callbacks = self._subscribers[event_name]
            if callback not in callbacks:
                callbacks.append(callback)

    def unsubscribe(self, event_name: str, callback: EventCallback) -> None:
        """Remove um callback previamente registrado."""
        with self._lock:
            callbacks = self._subscribers.get(event_name)
            if callbacks and callback in callbacks:
                callbacks.remove(callback)

    def publish(self, event_name: str, payload: Any = None) -> None:
        """Publica um evento para todos os inscritos sem deixar excecoes propagarem."""
        with self._lock:
            targets = list(self._subscribers.get(event_name, ()))
            if event_name != "*":
                targets.extend(self._subscribers.get("*", ()))

        for callback in targets:
            try:
                callback(event_name, payload)
            except Exception:  # pragma: no cover - protecao contra falhas de assinantes
                logger.exception("Erro ao entregar evento '%s' para assinante.", event_name)
