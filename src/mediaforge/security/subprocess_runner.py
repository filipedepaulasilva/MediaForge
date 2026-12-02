"""Executor seguro de subprocessos sem shell=True, com cancelamento e prevencao de orfaos."""

from __future__ import annotations

import contextlib
import logging
import os
import subprocess
import threading
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

import psutil

from mediaforge.core.constants import DEFAULT_SUBPROCESS_TIMEOUT_SECONDS
from mediaforge.core.errors import SecurityError, TaskCancelledError
from mediaforge.security.log_redactor import redact_sensitive_text

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SubprocessResult:
    """Resultado estruturado da execucao de um processo externo."""

    command: tuple[str, ...]
    returncode: int
    stdout: str
    stderr: str
    duration_seconds: float


class ActiveProcessRegistry:
    """Registro thread-safe de processos filhos em execucao para encerramento limpo."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._processes: dict[int, subprocess.Popen[str]] = {}

    def register(self, proc: subprocess.Popen[str]) -> None:
        with self._lock:
            self._processes[proc.pid] = proc

    def unregister(self, pid: int) -> None:
        with self._lock:
            self._processes.pop(pid, None)

    def active_pids(self) -> list[int]:
        with self._lock:
            return list(self._processes.keys())

    def terminate_all(self, *, timeout: float = 3.0) -> int:
        """Encerra com seguranca todos os processos filhos registrados e suas subarvores."""
        with self._lock:
            procs = list(self._processes.values())
        count = 0
        for proc in procs:
            terminate_process_tree(proc.pid, timeout=timeout)
            self.unregister(proc.pid)
            count += 1
        return count


GLOBAL_PROCESS_REGISTRY = ActiveProcessRegistry()


def terminate_process_tree(pid: int, *, timeout: float = 3.0) -> None:
    """Encerra um processo e todos os seus filhos evitando processos orfaos."""
    try:
        parent = psutil.Process(pid)
    except psutil.NoSuchProcess:
        return

    children = parent.children(recursive=True)
    targets = [*children, parent]
    for proc in targets:
        with contextlib.suppress(psutil.Error):
            proc.terminate()

    _, alive = psutil.wait_procs(targets, timeout=timeout)
    for proc in alive:
        with contextlib.suppress(psutil.Error):
            proc.kill()


def _windows_creation_flags() -> int:
    """Flags Windows para ocultar janela de console e isolar grupo de processos."""
    if os.name != "nt":
        return 0
    return getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(
        subprocess, "CREATE_NEW_PROCESS_GROUP", 0
    )


def _validate_command_list(command: Sequence[str]) -> list[str]:
    """Garante que o comando e uma lista estruturada e sem bytes nulos."""
    if isinstance(command, (str, bytes)):
        raise SecurityError("Comandos devem ser passados como lista estruturada, nunca string.")
    cmd = [str(part) for part in command]
    if not cmd or not cmd[0].strip():
        raise SecurityError("Comando vazio nao permitido.")
    for item in cmd:
        if "\x00" in item:
            raise SecurityError("Byte nulo detectado em argumento de subprocesso.")
    return cmd


def run_subprocess(
    command: Sequence[str],
    *,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    timeout: float = DEFAULT_SUBPROCESS_TIMEOUT_SECONDS,
    cancel_event: threading.Event | None = None,
    on_stdout_line: Callable[[str], None] | None = None,
    on_stderr_line: Callable[[str], None] | None = None,
    registry: ActiveProcessRegistry | None = None,
) -> SubprocessResult:
    """Executa um processo externo de forma segura (`shell=False`) com suporte a streaming e cancelamento."""
    cmd = _validate_command_list(command)
    active_registry = registry or GLOBAL_PROCESS_REGISTRY
    start_time = time.monotonic()

    logger.debug("Executando subprocesso: %s", redact_sensitive_text(" ".join(cmd)))

    if cancel_event is not None and cancel_event.is_set():
        raise TaskCancelledError()

    proc = subprocess.Popen(
        cmd,
        cwd=str(cwd) if cwd else None,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        shell=False,
        creationflags=_windows_creation_flags(),
    )
    active_registry.register(proc)

    stdout_lines: list[str] = []
    stderr_lines: list[str] = []

    def _drain(
        stream: object,
        sink: list[str],
        callback: Callable[[str], None] | None,
    ) -> None:
        if stream is None:
            return
        for raw_line in stream:  # type: ignore[attr-defined]
            line = raw_line.rstrip("\r\n")
            sink.append(line)
            if callback is not None:
                try:
                    callback(line)
                except Exception:
                    logger.exception("Erro no callback de saida do subprocesso.")

    t_out = threading.Thread(
        target=_drain,
        args=(proc.stdout, stdout_lines, on_stdout_line),
        daemon=True,
    )
    t_err = threading.Thread(
        target=_drain,
        args=(proc.stderr, stderr_lines, on_stderr_line),
        daemon=True,
    )
    t_out.start()
    t_err.start()

    cancelled = False
    timed_out = False
    try:
        while proc.poll() is None:
            if cancel_event is not None and cancel_event.is_set():
                cancelled = True
                terminate_process_tree(proc.pid)
                break
            if (time.monotonic() - start_time) > timeout:
                timed_out = True
                terminate_process_tree(proc.pid)
                break
            time.sleep(0.05)
    finally:
        t_out.join(timeout=2.0)
        t_err.join(timeout=2.0)
        active_registry.unregister(proc.pid)
        if proc.stdout:
            proc.stdout.close()
        if proc.stderr:
            proc.stderr.close()

    duration = time.monotonic() - start_time
    if cancelled:
        raise TaskCancelledError("Operação cancelada e processo externo encerrado com segurança.")
    if timed_out:
        raise TimeoutError(f"Tempo limite excedido ({timeout:.0f}s) ao executar {Path(cmd[0]).name}.")

    return SubprocessResult(
        command=tuple(cmd),
        returncode=proc.returncode if proc.returncode is not None else -1,
        stdout="\n".join(stdout_lines),
        stderr="\n".join(stderr_lines),
        duration_seconds=duration,
    )
