"""Central de Diagnostico Avancado (Seccao 26): versoes, dependencias, encoders, GPU, logs e exportacao sanitizada."""

from __future__ import annotations

import os
import platform
import re
import sys
from pathlib import Path

import psutil
from PySide6 import __version__ as pyside_version
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from mediaforge import __app_name__, __license__, __version__
from mediaforge.core.constants import APP_REPOSITORY_URL
from mediaforge.models.hardware import HardwareCapabilities
from mediaforge.security.log_redactor import redact_sensitive_text
from mediaforge.services.app_context import AppContext
from mediaforge.services.update_service import UpdateCheckResult
from mediaforge.ui.widgets.page_header import PageHeader
from mediaforge.workers.qt_bridge import run_in_background


def sanitize_diagnostic_text(raw: str) -> str:
    """Remove credenciais e mascara caminhos pessoais do usuario antes de exportar diagnostico."""
    redacted = redact_sensitive_text(raw)
    home_str = str(Path.home())
    if home_str:
        redacted = redacted.replace(home_str, "<USER_HOME>")
        redacted = redacted.replace(home_str.replace("\\", "/"), "<USER_HOME>")
    user = os.environ.get("USERNAME", "")
    if user and len(user) >= 3:
        redacted = re.sub(rf"(?i)C:\\Users\\{re.escape(user)}", r"C:\\Users\\<USER>", redacted)
    return redacted


class AdvancedDiagnosticsPage(QWidget):
    """Central tecnica de diagnostico exclusiva do Modo Avancado."""

    def __init__(self, ctx: AppContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._ctx = ctx

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 8)
        layout.setSpacing(10)

        self.header = PageHeader(
            ctx.i18n.t("diagnostics.title"),
            ctx.i18n.t("diagnostics.subtitle"),
        )
        layout.addWidget(self.header)

        actions_card = QFrame()
        actions_card.setObjectName("Card")
        al = QHBoxLayout(actions_card)
        al.setContentsMargins(14, 10, 14, 10)
        al.setSpacing(8)

        self.refresh_btn = QPushButton("Atualizar diagnóstico")
        self.refresh_btn.setObjectName("PrimaryButton")
        self.probe_gpu_btn = QPushButton("Testar codificação GPU/CPU")
        self.check_upd_btn = QPushButton("Verificar atualizações")
        self.export_btn = QPushButton("Exportar diagnóstico sanitizado...")

        al.addWidget(self.refresh_btn)
        al.addWidget(self.probe_gpu_btn)
        al.addWidget(self.check_upd_btn)
        al.addStretch(1)
        al.addWidget(self.export_btn)
        layout.addWidget(actions_card)

        self.summary_label = QLabel("")
        self.summary_label.setObjectName("MutedText")
        self.summary_label.setWordWrap(True)
        layout.addWidget(self.summary_label)

        self.report_view = QPlainTextEdit()
        self.report_view.setReadOnly(True)
        layout.addWidget(self.report_view, stretch=1)

        self.refresh_btn.clicked.connect(self.refresh_report)
        self.probe_gpu_btn.clicked.connect(self._run_hw_probe_async)
        self.check_upd_btn.clicked.connect(self._check_updates_async)
        self.export_btn.clicked.connect(self.export_sanitized_report)

        self.refresh_report()

    def build_report_text(self, *, run_gpu_probe: bool = False) -> str:
        """Gera relatorio tecnico completo (pronto para exibicao ou exportacao sanitizada)."""
        proc = psutil.Process(os.getpid())
        rss_mb = proc.memory_info().rss / (1024 * 1024)
        mode = "Portátil" if self._ctx.paths.is_portable else "Instalado (por usuário)"

        lines: list[str] = [
            f"=== {__app_name__} v{__version__} — Diagnóstico Técnico ===",
            f"Sistema Operacional: {platform.platform()}",
            f"Python: {platform.python_version()} ({platform.architecture()[0]})",
            f"PySide6: {pyside_version}",
            f"CPUs lógicas: {os.cpu_count()} | Memória RSS atual: {rss_mb:.1f} MB",
            f"Modo de operação: {mode} | Interface ativa: {self._ctx.settings.ui_mode}",
            f"Licença código próprio: {__license__} | Repositório: {APP_REPOSITORY_URL}",
            f"Tarefas ativas na fila: {self._ctx.task_manager.active_count()}",
            "",
            "--- Dependências Detectadas ---",
        ]

        for spec in self._ctx.dep_manager.list_specs():
            info = self._ctx.dep_manager.get_cached_or_detect(spec.key)
            ver = info.version or "—"
            src = info.source or "—"
            lines.append(
                f"  [{info.status.value:11s}] {spec.display_name:28s} | v={ver} | origem={src}"
            )

        caps: HardwareCapabilities = self._ctx.hw_detector.get_capabilities(force_refresh=run_gpu_probe)
        lines.extend(
            [
                "",
                "--- Aceleração por Hardware & Encoders Validados ---",
                f"  Backends funcionais: {', '.join(b.value.upper() for b in caps.available_backends)}",
                f"  Recomendado: {caps.recommended_backend.value.upper()}",
                f"  Total de encoders no build FFmpeg: {len(caps.ffmpeg_encoders)}",
                f"  Codecs lógicos suportados: {', '.join(c.upper() for c in self._ctx.hw_detector.list_supported_video_codecs()) or 'Nenhum'}",
            ]
        )
        if caps.failed_cpu_encoders:
            lines.append(
                f"  Encoders CPU bloqueados após falha em teste real: {', '.join(sorted(caps.failed_cpu_encoders))}"
            )
        for pr in caps.probes:
            st = "OK" if pr.available else ("FALHA" if pr.tested else "N/A")
            lines.append(
                f"  [{st:5s}] {pr.backend.value.upper():5s} {pr.codec.upper():6s} ({pr.ffmpeg_encoder}): {pr.details}"
            )

        # Ultimas linhas do log rotativo (ja sanitizadas)
        lines.extend(["", "--- Últimos Registros de Log ---"])
        log_files = sorted(self._ctx.paths.logs_dir.glob("*.log"), key=lambda p: p.stat().st_mtime, reverse=True)
        if log_files:
            try:
                tail = log_files[0].read_text(encoding="utf-8", errors="replace").splitlines()[-30:]
                lines.extend(tail or ["(Log vazio)"])
            except OSError as exc:
                lines.append(f"(Não foi possível ler o log: {exc})")
        else:
            lines.append("(Nenhum arquivo de log gravado ainda)")

        lines.extend(
            [
                "",
                "--- Licenciamento ---",
                f"  Executável empacotado: {getattr(sys, 'frozen', False)}",
                "  Conformidade LGPLv3 (PySide6) e LGPLv2.1 (py7zr) garantida via modo --onedir.",
                "  FFmpeg: build LGPL-shared (sem libx264/libx265 GPL). Deno: MIT.",
            ]
        )
        return sanitize_diagnostic_text("\n".join(lines))

    def refresh_report(self) -> None:
        text = self.build_report_text(run_gpu_probe=False)
        self.report_view.setPlainText(text)
        counts = self._ctx.registry.status_summary()
        parts = [f"{n} {st.value.lower()}" for st, n in counts.items() if n > 0]
        summary_str = " • ".join(parts) if parts else "Matriz carregada"
        self.summary_label.setText(
            f"Diagnóstico atualizado • {summary_str} • "
            "Exportação remove automaticamente credenciais e caminhos pessoais."
        )

    def _run_hw_probe_async(self) -> None:
        self.probe_gpu_btn.setEnabled(False)
        self.summary_label.setText("Executando teste real de codificação GPU/CPU no FFmpeg...")

        def _on_ok(text: str) -> None:
            self.report_view.setPlainText(text)
            self.summary_label.setText("Teste real de codificação concluído.")

        run_in_background(
            lambda: self.build_report_text(run_gpu_probe=True),
            on_success=_on_ok,
            on_error=lambda e: self.summary_label.setText(f"Erro no teste GPU: {e}"),
            on_finished=lambda: self.probe_gpu_btn.setEnabled(True),
        )

    def _check_updates_async(self) -> None:
        self.check_upd_btn.setEnabled(False)
        self.summary_label.setText("Consultando GitHub Releases...")

        def _on_ok(res: UpdateCheckResult) -> None:
            self.summary_label.setText(res.status_message)

        run_in_background(
            self._ctx.update_service.check_for_updates,
            on_success=_on_ok,
            on_error=lambda e: self.summary_label.setText(f"Erro ao verificar atualizações: {e}"),
            on_finished=lambda: self.check_upd_btn.setEnabled(True),
        )

    def export_sanitized_report(self) -> Path | None:
        target, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar diagnóstico sanitizado",
            str(self._ctx.default_output_dir / "mediaforge_diagnostico.txt"),
            "Texto (*.txt)",
        )
        if not target:
            return None
        clean = sanitize_diagnostic_text(self.build_report_text(run_gpu_probe=False))
        out = Path(target)
        out.write_text(clean + "\n", encoding="utf-8")
        QMessageBox.information(
            self,
            "Diagnóstico exportado",
            f"Relatório sanitizado salvo em:\n{out}\n\nNenhuma credencial ou pasta pessoal foi incluída.",
        )
        return out
