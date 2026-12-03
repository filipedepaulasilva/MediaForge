"""Seletor segmentado discreto [ Modo Simples | Modo Avancado ] para a barra superior."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QPushButton, QWidget

from mediaforge.core.constants import InterfaceMode
from mediaforge.core.i18n import I18nManager


class ModeSwitcher(QFrame):
    """Controle segmentado acessivel por teclado para alternar interface sem reiniciar."""

    mode_requested = Signal(str)

    def __init__(self, i18n: I18nManager, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._i18n = i18n
        self.setObjectName("ModeSwitcher")
        self.setToolTip(i18n.t("mode.tooltip"))

        layout = QHBoxLayout(self)
        layout.setContentsMargins(3, 3, 3, 3)
        layout.setSpacing(2)

        self.simple_btn = QPushButton(i18n.t("mode.simple"))
        self.simple_btn.setObjectName("ModeSegmentButton")
        self.simple_btn.setCheckable(True)
        self.simple_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        self.advanced_btn = QPushButton(i18n.t("mode.advanced"))
        self.advanced_btn.setObjectName("ModeSegmentButton")
        self.advanced_btn.setCheckable(True)
        self.advanced_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        layout.addWidget(self.simple_btn)
        layout.addWidget(self.advanced_btn)

        self.simple_btn.clicked.connect(lambda: self._emit_mode(InterfaceMode.SIMPLE))
        self.advanced_btn.clicked.connect(lambda: self._emit_mode(InterfaceMode.ADVANCED))
        self.set_active_mode(InterfaceMode.SIMPLE)

    def _emit_mode(self, mode: InterfaceMode) -> None:
        self.set_active_mode(mode)
        self.mode_requested.emit(mode.value)

    def set_active_mode(self, mode: InterfaceMode | str) -> None:
        val = mode.value if isinstance(mode, InterfaceMode) else str(mode)
        is_simple = val != InterfaceMode.ADVANCED.value
        self.simple_btn.setChecked(is_simple)
        self.advanced_btn.setChecked(not is_simple)
        self.simple_btn.setProperty("active", is_simple)
        self.advanced_btn.setProperty("active", not is_simple)
        for btn in (self.simple_btn, self.advanced_btn):
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def retranslate(self) -> None:
        self.simple_btn.setText(self._i18n.t("mode.simple"))
        self.advanced_btn.setText(self._i18n.t("mode.advanced"))
        self.setToolTip(self._i18n.t("mode.tooltip"))
