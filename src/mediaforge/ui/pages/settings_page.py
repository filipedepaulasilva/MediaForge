"""Pagina 10: Configuracoes, Dependencias, Aceleracao por Hardware (GPU real) e Atualizacoes."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from mediaforge.core.constants import HardwareBackend, ThemeMode
from mediaforge.core.errors import MediaForgeError
from mediaforge.models.dependency import DependencyInfo, DependencyTier
from mediaforge.models.hardware import HardwareCapabilities
from mediaforge.models.settings import AppSettings
from mediaforge.services.app_context import AppContext
from mediaforge.services.update_service import UpdateCheckResult
from mediaforge.ui.widgets.output_dir_picker import OutputDirPicker
from mediaforge.ui.widgets.page_header import PageHeader
from mediaforge.workers.qt_bridge import run_in_background


class SettingsPage(QWidget):
    """Central de preferencias, gerenciador de dependencias, hardware GPU e verificacao de atualizacoes."""

    def __init__(
        self,
        ctx: AppContext,
        on_theme_changed: Callable[[str], None],
        on_language_changed: Callable[[str], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._ctx = ctx
        self._on_theme_changed = on_theme_changed
        self._on_language_changed = on_language_changed

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 8)
        layout.setSpacing(10)

        self.header = PageHeader(
            ctx.i18n.t("settings.title"),
            ctx.i18n.t("settings.subtitle"),
        )
        layout.addWidget(self.header)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_general_tab(), "Geral e Desempenho")
        self.tabs.addTab(self._build_dependencies_tab(), "Dependências")
        self.tabs.addTab(self._build_hardware_tab(), "Aceleração por Hardware (GPU)")
        self.tabs.addTab(self._build_updates_tab(), "Atualizações")
        layout.addWidget(self.tabs, stretch=1)

    def _build_general_tab(self) -> QWidget:
        tab = QWidget()
        v = QVBoxLayout(tab)
        s = self._ctx.settings

        form = QFormLayout()
        self.theme_combo = QComboBox()
        self.theme_combo.addItem("Automático (sistema Windows)", ThemeMode.SYSTEM.value)
        self.theme_combo.addItem("Claro", ThemeMode.LIGHT.value)
        self.theme_combo.addItem("Escuro", ThemeMode.DARK.value)
        self._select_combo_data(self.theme_combo, s.theme)

        self.lang_combo = QComboBox()
        self.lang_combo.addItem("Português (Brasil)", "pt_BR")
        self.lang_combo.addItem("English", "en_US")
        self._select_combo_data(self.lang_combo, s.language)

        self.default_out_picker = OutputDirPicker(self._ctx.default_output_dir, label_text="")

        self.concurrency_spin = QSpinBox()
        self.concurrency_spin.setRange(1, 8)
        self.concurrency_spin.setValue(s.max_concurrent_tasks)

        self.js_runtime_combo = QComboBox()
        self.js_runtime_combo.addItem("Automático (Deno preferencial)", "auto")
        self.js_runtime_combo.addItem("Deno", "deno")
        self.js_runtime_combo.addItem("Node.js (>= 20)", "node")
        self._select_combo_data(self.js_runtime_combo, s.downloader_js_runtime)

        self.metadata_default_check = QCheckBox("Preservar metadados por padrão")
        self.metadata_default_check.setChecked(s.preserve_metadata_default)
        self.csv_guard_check = QCheckBox("Proteção contra injeção de fórmulas em CSV")
        self.csv_guard_check.setChecked(s.csv_formula_protection)
        self.notif_check = QCheckBox("Habilitar notificações locais de conclusão")
        self.notif_check.setChecked(s.enable_local_notifications)

        form.addRow("Tema visual:", self.theme_combo)
        form.addRow("Idioma da interface:", self.lang_combo)
        form.addRow("Pasta padrão de saída:", self.default_out_picker)
        form.addRow("Tarefas simultâneas (concorrência):", self.concurrency_spin)
        form.addRow("Runtime JavaScript (Downloader):", self.js_runtime_combo)
        form.addRow("", self.metadata_default_check)
        form.addRow("", self.csv_guard_check)
        form.addRow("", self.notif_check)
        v.addLayout(form)

        row = QHBoxLayout()
        save_btn = QPushButton("Salvar configurações")
        save_btn.setObjectName("PrimaryButton")
        export_btn = QPushButton("Exportar JSON...")
        import_btn = QPushButton("Importar JSON...")
        reset_btn = QPushButton("Restaurar padrões")
        reset_btn.setObjectName("DangerButton")
        for b in (save_btn, export_btn, import_btn, reset_btn):
            row.addWidget(b)
        row.addStretch(1)
        v.addLayout(row)
        v.addStretch(1)

        save_btn.clicked.connect(self._save_general)
        export_btn.clicked.connect(self._export_settings)
        import_btn.clicked.connect(self._import_settings)
        reset_btn.clicked.connect(self._reset_settings)
        return tab

    def _build_dependencies_tab(self) -> QWidget:
        tab = QWidget()
        v = QVBoxLayout(tab)
        top = QHBoxLayout()
        self.dep_summary_label = QLabel(
            f"Diretório local de ferramentas (compatível com modo portátil): {self._ctx.paths.tools_dir}"
        )
        self.dep_summary_label.setObjectName("MutedText")
        self.dep_summary_label.setWordWrap(True)
        self.dep_refresh_btn = QPushButton("Reverificar todas")
        top.addWidget(self.dep_summary_label, stretch=1)
        top.addWidget(self.dep_refresh_btn)
        v.addLayout(top)

        self.dep_table = QTableWidget(0, 6)
        self.dep_table.setHorizontalHeaderLabels(
            ["Ferramenta", "Nível", "Status", "Versão", "Módulos afetados", "Configurar"]
        )
        self.dep_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.dep_table.verticalHeader().setVisible(False)
        hh = self.dep_table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        v.addWidget(self.dep_table, stretch=1)

        self.dep_refresh_btn.clicked.connect(self.refresh_dependencies_async)
        return tab

    def _build_hardware_tab(self) -> QWidget:
        tab = QWidget()
        v = QVBoxLayout(tab)
        form = QFormLayout()
        self.hw_pref_combo = QComboBox()
        self.hw_pref_combo.addItem("Automático", HardwareBackend.AUTO.value)
        self.hw_pref_combo.addItem("Somente CPU", HardwareBackend.CPU.value)
        self.hw_pref_combo.addItem("GPU NVIDIA (NVENC)", HardwareBackend.NVENC.value)
        self.hw_pref_combo.addItem("GPU Intel (Quick Sync)", HardwareBackend.QSV.value)
        self.hw_pref_combo.addItem("GPU AMD (AMF)", HardwareBackend.AMF.value)
        self._select_combo_data(self.hw_pref_combo, self._ctx.settings.hardware_backend)

        self.cpu_fallback_check = QCheckBox(
            "Permitir fallback automático para CPU com aviso quando a GPU não suportar o codec"
        )
        self.cpu_fallback_check.setChecked(self._ctx.settings.allow_cpu_fallback)
        form.addRow("Backend preferido:", self.hw_pref_combo)
        form.addRow("", self.cpu_fallback_check)
        v.addLayout(form)

        row = QHBoxLayout()
        self.probe_gpu_btn = QPushButton("Executar teste real de codificação GPU")
        self.probe_gpu_btn.setObjectName("PrimaryButton")
        save_hw_btn = QPushButton("Salvar preferência")
        row.addWidget(self.probe_gpu_btn)
        row.addWidget(save_hw_btn)
        row.addStretch(1)
        v.addLayout(row)

        self.hw_output = QPlainTextEdit()
        self.hw_output.setReadOnly(True)
        self.hw_output.setPlaceholderText(
            "Clique em 'Executar teste real de codificação GPU' para validar NVENC, Quick Sync e AMF no seu hardware."
        )
        v.addWidget(self.hw_output, stretch=1)

        self.probe_gpu_btn.clicked.connect(self._run_hw_probe_async)
        save_hw_btn.clicked.connect(self._save_general)
        return tab

    def _build_updates_tab(self) -> QWidget:
        tab = QWidget()
        v = QVBoxLayout(tab)
        form = QFormLayout()
        self.repo_slug_edit = QLineEdit(self._ctx.settings.update_repo_slug)
        self.repo_slug_edit.setPlaceholderText("Ex.: seu-usuario/MediaForge (GitHub Releases)")
        self.auto_update_check = QCheckBox("Verificar atualizações automaticamente ao abrir (sem enviar dados pessoais)")
        self.auto_update_check.setChecked(self._ctx.settings.check_updates_on_startup)
        form.addRow("Repositório GitHub:", self.repo_slug_edit)
        form.addRow("", self.auto_update_check)
        v.addLayout(form)

        row = QHBoxLayout()
        self.check_upd_btn = QPushButton("Verificar atualizações agora")
        self.check_upd_btn.setObjectName("PrimaryButton")
        save_upd_btn = QPushButton("Salvar configuração")
        row.addWidget(self.check_upd_btn)
        row.addWidget(save_upd_btn)
        row.addStretch(1)
        v.addLayout(row)

        self.update_log = QPlainTextEdit()
        self.update_log.setReadOnly(True)
        v.addWidget(self.update_log, stretch=1)

        self.check_upd_btn.clicked.connect(self._check_updates_async)
        save_upd_btn.clicked.connect(self._save_general)
        return tab

    def refresh_dependencies_async(self) -> None:
        self.dep_refresh_btn.setEnabled(False)
        run_in_background(
            self._ctx.dep_manager.detect_all,
            on_success=self._populate_dep_table,
            on_finished=lambda: self.dep_refresh_btn.setEnabled(True),
        )

    def _populate_dep_table(self, results: dict[str, DependencyInfo]) -> None:
        self.dep_table.setRowCount(0)
        for key, info in results.items():
            row = self.dep_table.rowCount()
            self.dep_table.insertRow(row)
            self.dep_table.setItem(row, 0, QTableWidgetItem(info.spec.display_name))
            tier = "Essencial" if info.spec.tier == DependencyTier.ESSENTIAL else "Opcional"
            self.dep_table.setItem(row, 1, QTableWidgetItem(tier))
            status_str = "✓ Disponível" if info.is_available else f"✕ {info.status.value}"
            self.dep_table.setItem(row, 2, QTableWidgetItem(status_str))
            self.dep_table.setItem(row, 3, QTableWidgetItem(info.version or "—"))
            self.dep_table.setItem(row, 4, QTableWidgetItem(", ".join(info.spec.affected_modules)))

            btn = QPushButton("Definir caminho...")
            btn.setEnabled(key != "yt-dlp")
            btn.clicked.connect(lambda _=False, k=key, n=info.spec.display_name: self._pick_tool_path(k, n))
            self.dep_table.setCellWidget(row, 5, btn)

    def _pick_tool_path(self, dep_key: str, display_name: str) -> None:
        selected, _ = QFileDialog.getOpenFileName(
            self,
            f"Selecionar executável de {display_name}",
            "",
            "Executáveis (*.exe);;Todos os arquivos (*.*)",
        )
        if not selected:
            return
        info = self._ctx.dep_manager.set_custom_path(dep_key, selected)
        custom = dict(self._ctx.settings.custom_tool_paths)
        custom[dep_key] = selected
        updated = AppSettings.from_dict({**self._ctx.settings.to_dict(), "custom_tool_paths": custom})
        self._ctx.update_settings(updated)
        self.refresh_dependencies_async()
        if not info.is_available:
            QMessageBox.warning(self, display_name, f"Executável inválido: {info.error_message}")

    def _run_hw_probe_async(self) -> None:
        self.probe_gpu_btn.setEnabled(False)
        self.hw_output.setPlainText("Executando teste real de codificação no FFmpeg...")

        def _done(caps: HardwareCapabilities) -> None:
            lines = [
                f"Backend recomendado: {caps.recommended_backend.value.upper()}",
                f"Backends funcionais validados: {', '.join(b.value.upper() for b in caps.available_backends)}",
                f"Encoders presentes no build do FFmpeg: {len(caps.ffmpeg_encoders)}",
                "",
                "Detalhes dos testes reais de GPU:",
            ]
            for probe in caps.probes:
                mark = "OK" if probe.available else "Indisponível"
                lines.append(
                    f"  - [{probe.backend.value.upper()}] {probe.ffmpeg_encoder}: {mark} — {probe.details}"
                )
            self.hw_output.setPlainText("\n".join(lines))

        run_in_background(
            lambda: self._ctx.hw_detector.get_capabilities(force_refresh=True),
            on_success=_done,
            on_finished=lambda: self.probe_gpu_btn.setEnabled(True),
        )

    def _check_updates_async(self) -> None:
        self._ctx.update_service.set_repo_slug(self.repo_slug_edit.text().strip())
        self.check_upd_btn.setEnabled(False)
        self.update_log.setPlainText("Verificando releases oficiais...")

        def _done(res: UpdateCheckResult) -> None:
            lines = [
                f"Versão instalada: {res.installed_version}",
                f"Última versão: {res.latest_version}",
                f"Status: {res.status_message}",
            ]
            if res.release_url:
                lines.append(f"Página da release: {res.release_url}")
            if res.changelog:
                lines.extend(["", "Changelog:", res.changelog])
            self.update_log.setPlainText("\n".join(lines))

        def _err(exc: Exception) -> None:
            msg = exc.user_message if isinstance(exc, MediaForgeError) else str(exc)
            self.update_log.setPlainText(f"Erro: {msg}")

        run_in_background(
            self._ctx.update_service.check_for_updates,
            on_success=_done,
            on_error=_err,
            on_finished=lambda: self.check_upd_btn.setEnabled(True),
        )

    def _save_general(self) -> None:
        new_settings = AppSettings(
            theme=str(self.theme_combo.currentData() or ThemeMode.SYSTEM.value),
            language=str(self.lang_combo.currentData() or "pt_BR"),
            default_output_dir=str(self.default_out_picker.current_dir()),
            max_concurrent_tasks=self.concurrency_spin.value(),
            hardware_backend=str(self.hw_pref_combo.currentData() or HardwareBackend.AUTO.value),
            allow_cpu_fallback=self.cpu_fallback_check.isChecked(),
            check_updates_on_startup=self.auto_update_check.isChecked(),
            update_repo_slug=self.repo_slug_edit.text().strip(),
            enable_local_notifications=self.notif_check.isChecked(),
            preserve_metadata_default=self.metadata_default_check.isChecked(),
            csv_formula_protection=self.csv_guard_check.isChecked(),
            download_speed_limit_kbps=self._ctx.settings.download_speed_limit_kbps,
            downloader_js_runtime=str(self.js_runtime_combo.currentData() or "auto"),
            custom_tool_paths=dict(self._ctx.settings.custom_tool_paths),
        )
        saved = self._ctx.update_settings(new_settings)
        self._on_theme_changed(saved.theme)
        self._on_language_changed(saved.language)
        QMessageBox.information(self, "Configurações", "Preferências salvas e aplicadas com sucesso.")

    def _export_settings(self) -> None:
        target, _ = QFileDialog.getSaveFileName(
            self, "Exportar configurações", "mediaforge_settings.json", "JSON (*.json)"
        )
        if target:
            self._ctx.settings_repo.export_to_file(Path(target))
            QMessageBox.information(self, "Exportar", f"Configurações exportadas para {target}.")

    def _import_settings(self) -> None:
        src, _ = QFileDialog.getOpenFileName(
            self, "Importar configurações", "", "JSON (*.json)"
        )
        if not src:
            return
        try:
            loaded = self._ctx.settings_repo.import_from_file(Path(src))
            self._ctx.update_settings(loaded)
            self._on_theme_changed(loaded.theme)
            self._on_language_changed(loaded.language)
            QMessageBox.information(self, "Importar", "Configurações importadas e aplicadas.")
        except MediaForgeError as exc:
            QMessageBox.warning(self, "Erro ao importar", exc.user_message)

    def _reset_settings(self) -> None:
        reply = QMessageBox.question(
            self,
            "Restaurar padrões",
            "Deseja restaurar todas as preferências para os valores padrão?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            restored = self._ctx.settings_repo.reset(
                default_output_dir=str(self._ctx.paths.default_output_dir)
            )
            self._ctx.update_settings(restored)
            self._on_theme_changed(restored.theme)
            self._on_language_changed(restored.language)

    @staticmethod
    def _select_combo_data(combo: QComboBox, value: str) -> None:
        idx = combo.findData(value)
        if idx >= 0:
            combo.setCurrentIndex(idx)
