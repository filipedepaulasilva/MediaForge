"""Tela inicial limpa e focada do Modo Simples."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from mediaforge.services.app_context import AppContext


class _HeroActionCard(QPushButton):
    """Cartao principal clicavel e acessivel por teclado para as duas acoes centrais."""

    def __init__(
        self,
        glyph: str,
        title: str,
        description: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("HeroCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(168)
        self.setMinimumWidth(260)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(10)

        self.icon_label = QLabel(glyph)
        self.icon_label.setStyleSheet("font-size: 32px; font-weight: 700; background: transparent;")
        self.icon_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self.title_label = QLabel(title)
        self.title_label.setStyleSheet("font-size: 19px; font-weight: 700; background: transparent;")
        self.title_label.setWordWrap(True)
        self.title_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self.desc_label = QLabel(description)
        self.desc_label.setObjectName("PageSubtitle")
        self.desc_label.setStyleSheet("background: transparent;")
        self.desc_label.setWordWrap(True)
        self.desc_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        layout.addWidget(self.icon_label)
        layout.addWidget(self.title_label)
        layout.addWidget(self.desc_label)
        layout.addStretch(1)

    def set_texts(self, title: str, description: str) -> None:
        self.title_label.setText(title)
        self.desc_label.setText(description)
        self.setAccessibleName(f"{title}. {description}")


class SimpleHomePage(QWidget):
    """Tela inicial minimalista do Modo Simples: duas acoes principais e acessos discretos."""

    def __init__(
        self,
        ctx: AppContext,
        *,
        on_navigate: Callable[[str], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._ctx = ctx
        self._on_navigate = on_navigate

        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 16, 24, 16)
        outer.setSpacing(0)

        outer.addStretch(2)

        center = QFrame()
        center.setMaximumWidth(780)
        cl = QVBoxLayout(center)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(24)

        self.prompt_label = QLabel(ctx.i18n.t("simple.home.prompt"))
        self.prompt_label.setObjectName("HeroPrompt")
        self.prompt_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cl.addWidget(self.prompt_label)

        cards_row = QHBoxLayout()
        cards_row.setSpacing(20)

        self.convert_card = _HeroActionCard(
            "⇄",
            ctx.i18n.t("simple.home.convert_title"),
            ctx.i18n.t("simple.home.convert_desc"),
        )
        self.download_card = _HeroActionCard(
            "↓",
            ctx.i18n.t("simple.home.download_title"),
            ctx.i18n.t("simple.home.download_desc"),
        )
        cards_row.addWidget(self.convert_card, stretch=1)
        cards_row.addWidget(self.download_card, stretch=1)
        cl.addLayout(cards_row)

        secondary_row = QHBoxLayout()
        secondary_row.setSpacing(12)
        secondary_row.addStretch(1)

        self.more_tools_btn = QPushButton(f"☰  {ctx.i18n.t('simple.home.more_tools')}")
        self.more_tools_btn.setObjectName("SubtleLinkButton")
        self.more_tools_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        self.history_btn = QPushButton(f"◷  {ctx.i18n.t('simple.home.history')}")
        self.history_btn.setObjectName("SubtleLinkButton")
        self.history_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        secondary_row.addWidget(self.more_tools_btn)
        secondary_row.addWidget(self.history_btn)
        secondary_row.addStretch(1)
        cl.addLayout(secondary_row)

        outer.addWidget(center, alignment=Qt.AlignmentFlag.AlignHCenter)
        outer.addStretch(3)

        self.convert_card.clicked.connect(lambda: self._on_navigate("converter"))
        self.download_card.clicked.connect(lambda: self._on_navigate("downloader"))
        self.more_tools_btn.clicked.connect(lambda: self._on_navigate("tools"))
        self.history_btn.clicked.connect(lambda: self._on_navigate("history"))

    def retranslate(self) -> None:
        i18n = self._ctx.i18n
        self.prompt_label.setText(i18n.t("simple.home.prompt"))
        self.convert_card.set_texts(
            i18n.t("simple.home.convert_title"),
            i18n.t("simple.home.convert_desc"),
        )
        self.download_card.set_texts(
            i18n.t("simple.home.download_title"),
            i18n.t("simple.home.download_desc"),
        )
        self.more_tools_btn.setText(f"☰  {i18n.t('simple.home.more_tools')}")
        self.history_btn.setText(f"◷  {i18n.t('simple.home.history')}")
