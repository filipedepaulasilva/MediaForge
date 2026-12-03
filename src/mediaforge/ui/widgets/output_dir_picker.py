"""Seletor reutilizavel de diretorio de saida com atalho para abrir no Explorer."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QWidget

from mediaforge.utilities.formatters import open_path_in_explorer


class OutputDirPicker(QWidget):
    """Campo de pasta de saida com selecao grafica e abertura direta no Explorer."""

    directory_changed = Signal(Path)

    def __init__(
        self,
        initial_dir: Path,
        *,
        label_text: str = "Pasta de destino:",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self.label = QLabel(label_text)
        self.path_edit = QLineEdit(str(initial_dir))
        self.path_edit.setToolTip("Os arquivos convertidos serão gravados aqui sem alterar os originais.")
        self.browse_btn = QPushButton("Escolher pasta...")
        self.open_btn = QPushButton("Abrir pasta")

        layout.addWidget(self.label)
        layout.addWidget(self.path_edit, stretch=1)
        layout.addWidget(self.browse_btn)
        layout.addWidget(self.open_btn)

        self.browse_btn.clicked.connect(self._choose_dir)
        self.open_btn.clicked.connect(self._open_dir)
        self.path_edit.textChanged.connect(self._on_text_changed)

    def current_dir(self) -> Path:
        raw = self.path_edit.text().strip()
        return Path(raw) if raw else Path.home()

    def set_dir(self, directory: Path) -> None:
        self.path_edit.setText(str(directory))

    def _choose_dir(self) -> None:
        selected = QFileDialog.getExistingDirectory(
            self,
            "Selecionar pasta de saída",
            str(self.current_dir()),
        )
        if selected:
            self.path_edit.setText(selected)

    def _open_dir(self) -> None:
        target = self.current_dir()
        target.mkdir(parents=True, exist_ok=True)
        open_path_in_explorer(target)

    def _on_text_changed(self, text: str) -> None:
        if text.strip():
            self.directory_changed.emit(Path(text.strip()))
