"""Configuracoes Simples: somente preferencias essenciais para usuarios comuns."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from mediaforge import __app_name__, __license__, __slogan__, __version__
from mediaforge.core.constants import APP_REPOSITORY_URL, SimpleQualityPreset, ThemeMode
from mediaforge.services.app_context import AppContext
from mediaforge.services.update_service import UpdateCheckResult
from mediaforge.ui.widgets.output_dir_picker import OutputDirPicker
from mediaforge.workers.qt_bridge import run_in_background


class SimpleSettingsPage(QWidget):
    """Tela enxuta de configuracoes do Modo Simples sem listas tecnicas de dependencias."""

    def __init__(
        self,
        ctx: AppContext,
        *,
        on_back: Callable[[], None],
        on_theme_changed: Callable[[str], None],
        on_language_changed: Callable[[str], None],
        on_open_history: Callable[[], None],
        on_switch_to_advanced: Callable[[], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._ctx = ctx
        self._on_back = on_back
        self._on_theme_changed = on_theme_changed
        self._on_language_changed = on_language_changed
        self._on_open_history = on_open_history
        self._on_switch_to_advanced = on_switch_to_advanced

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 12, 20, 10)
        outer.setSpacing(12)

        top = QHBoxLayout()
        self.back_btn = QPushButton(ctx.i18n.t("simple.back"))
        self.back_btn.setObjectName("SubtleLinkButton")
        self.back_btn.clicked.connect(self._on_back)
        self.title_label = QLabel(ctx.i18n.t("simple.settings.title"))
        self.title_label.setObjectName("PageTitle")
        top.addWidget(self.back_btn)
        top.addSpacing(10)
        top.addWidget(self.title_label)
        top.addStretch(1)
        outer.addLayout(top)

        card = QFrame()
        card.setObjectName("Card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(18, 16, 18, 16)
        cl.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(10)

        self.theme_combo = QComboBox()
        self.theme_combo.addItem("Automático (sistema)", ThemeMode.SYSTEM.value)
        self.theme_combo.addItem("Claro", ThemeMode.LIGHT.value)
        self.theme_combo.addItem("Escuro", ThemeMode.DARK.value)

        self.lang_combo = QComboBox()
        self.lang_combo.addItem("Português (Brasil)", "pt_BR")
        self.lang_combo.addItem("English", "en_US")

        self.output_picker = OutputDirPicker(ctx.default_output_dir, label_text="")

        self.quality_combo = QComboBox()
        self.quality_combo.addItem(ctx.i18n.t("simple.quality.high"), SimpleQualityPreset.HIGH.value)
        self.quality_combo.addItem(ctx.i18n.t("simple.quality.balanced"), SimpleQualityPreset.BALANCED.value)
        self.quality_combo.addItem(ctx.i18n.t("simple.quality.smaller"), SimpleQualityPreset.SMALLER.value)

        form.addRow("Tema:", self.theme_combo)
        form.addRow("Idioma:", self.lang_combo)
        form.addRow("Pasta de destino:", self.output_picker)
        form.addRow("Qualidade padrão:", self.quality_combo)
        cl.addLayout(form)

        actions_row = QHBoxLayout()
        self.save_btn = QPushButton("Salvar preferências")
        self.save_btn.setObjectName("PrimaryButton")
        self.history_btn = QPushButton("Ver histórico")
        self.update_btn = QPushButton("Verificar atualizações")
        self.advanced_btn = QPushButton(ctx.i18n.t("simple.settings.switch_advanced"))
        actions_row.addWidget(self.save_btn)
        actions_row.addWidget(self.history_btn)
        actions_row.addWidget(self.update_btn)
        actions_row.addStretch(1)
        actions_row.addWidget(self.advanced_btn)
        cl.addLayout(actions_row)

        self.update_status_label = QLabel("")
        self.update_status_label.setObjectName("MutedText")
        self.update_status_label.setWordWrap(True)
        cl.addWidget(self.update_status_label)
        outer.addWidget(card)

        # Bloco compacto: Sobre o MediaForge
        about_card = QFrame()
        about_card.setObjectName("Card")
        al = QVBoxLayout(about_card)
        al.setContentsMargins(18, 14, 18, 14)
        al.setSpacing(4)
        about_title = QLabel(f"Sobre o {__app_name__} v{__version__}")
        about_title.setObjectName("SectionTitle")
        about_body = QLabel(
            f"{__slogan__} — Software gratuito e open source ({__license__}).\n"
            "Tudo é processado localmente no seu computador, sem anúncios, sem contas e sem envio de arquivos.\n"
            f"Projeto oficial: {APP_REPOSITORY_URL}"
        )
        about_body.setObjectName("MutedText")
        about_body.setWordWrap(True)
        al.addWidget(about_title)
        al.addWidget(about_body)
        outer.addWidget(about_card)
        outer.addStretch(1)

        self.save_btn.clicked.connect(self._save)
        self.history_btn.clicked.connect(self._on_open_history)
        self.update_btn.clicked.connect(self._check_updates)
        self.advanced_btn.clicked.connect(self._on_switch_to_advanced)
        self.sync_from_settings()

    def sync_from_settings(self) -> None:
        s = self._ctx.settings
        ti = self.theme_combo.findData(s.theme)
        if ti >= 0:
            self.theme_combo.setCurrentIndex(ti)
        li = self.lang_combo.findData(s.language)
        if li >= 0:
            self.lang_combo.setCurrentIndex(li)
        qi = self.quality_combo.findData(s.simple_quality)
        if qi >= 0:
            self.quality_combo.setCurrentIndex(qi)
        self.output_picker.set_dir(self._ctx.default_output_dir)

    def _save(self) -> None:
        s = self._ctx.settings.validated()
        s.theme = str(self.theme_combo.currentData() or ThemeMode.SYSTEM.value)
        s.language = str(self.lang_combo.currentData() or "pt_BR")
        s.default_output_dir = str(self.output_picker.current_dir())
        s.simple_quality = str(self.quality_combo.currentData() or SimpleQualityPreset.BALANCED.value)
        self._ctx.update_settings(s)
        self._on_theme_changed(s.theme)
        self._on_language_changed(s.language)
        QMessageBox.information(self, "Configurações", "Suas preferências foram salvas.")

    def _check_updates(self) -> None:
        self.update_btn.setEnabled(False)
        self.update_status_label.setText("Verificando atualizações...")

        def _on_ok(res: UpdateCheckResult) -> None:
            self.update_status_label.setText(res.status_message)

        def _on_err(exc: Exception) -> None:
            self.update_status_label.setText(f"Não foi possível verificar agora: {exc}")

        run_in_background(
            self._ctx.update_service.check_for_updates,
            on_success=_on_ok,
            on_error=_on_err,
            on_finished=lambda: self.update_btn.setEnabled(True),
        )

    def retranslate(self) -> None:
        i18n = self._ctx.i18n
        self.back_btn.setText(i18n.t("simple.back"))
        self.title_label.setText(i18n.t("simple.settings.title"))
        self.advanced_btn.setText(i18n.t("simple.settings.switch_advanced"))
