"""Componente reutilizavel de cabecalho de pagina."""

from __future__ import annotations

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class PageHeader(QWidget):
    """Cabecalho padronizado com titulo, subtitulo e banner de seguranca opcional."""

    def __init__(
        self,
        title: str,
        subtitle: str = "",
        *,
        safety_notice: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 8)
        layout.setSpacing(4)

        self.title_label = QLabel(title)
        self.title_label.setObjectName("PageTitle")
        layout.addWidget(self.title_label)

        self.subtitle_label = QLabel(subtitle)
        self.subtitle_label.setObjectName("PageSubtitle")
        self.subtitle_label.setWordWrap(True)
        if subtitle:
            layout.addWidget(self.subtitle_label)

        self.safety_label: QLabel | None = None
        if safety_notice:
            self.safety_label = QLabel(safety_notice)
            self.safety_label.setObjectName("SafetyBanner")
            self.safety_label.setWordWrap(True)
            layout.addWidget(self.safety_label)

    def set_texts(self, title: str, subtitle: str = "", safety_notice: str = "") -> None:
        self.title_label.setText(title)
        self.subtitle_label.setText(subtitle)
        if self.safety_label is not None and safety_notice:
            self.safety_label.setText(safety_notice)
