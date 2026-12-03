"""Zona de arrastar e soltar + lista multi-arquivo com menu de contexto e selecao de pastas."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QAction, QDragEnterEvent, QDragLeaveEvent, QDropEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from mediaforge.utilities.formatters import format_bytes, open_path_in_explorer


class FileDropListWidget(QFrame):
    """Widget completo de selecao/arraste de arquivos e pastas com menu de contexto."""

    files_changed = Signal(list)  # list[Path]

    def __init__(
        self,
        *,
        file_filter: str = "Todos os arquivos (*.*)",
        allowed_extensions: set[str] | None = None,
        allow_multiple: bool = True,
        allow_folders: bool = True,
        hint_text: str = "Arraste e solte arquivos aqui ou use os botões acima",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("DropZone")
        self.setAcceptDrops(True)
        self._file_filter = file_filter
        self._allowed_exts = {e.lower().lstrip(".") for e in allowed_extensions} if allowed_extensions else None
        self._allow_multiple = allow_multiple
        self._paths: list[Path] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        # Barra de botoes
        toolbar = QHBoxLayout()
        self.add_files_btn = QPushButton("Adicionar arquivos")
        self.add_files_btn.setObjectName("PrimaryButton")
        toolbar.addWidget(self.add_files_btn)

        self.add_folder_btn: QPushButton | None = None
        if allow_folders and allow_multiple:
            self.add_folder_btn = QPushButton("Adicionar pasta")
            toolbar.addWidget(self.add_folder_btn)
            self.add_folder_btn.clicked.connect(self.pick_folder)

        self.remove_selected_btn = QPushButton("Remover selecionado(s)")
        self.clear_btn = QPushButton("Limpar lista")
        toolbar.addWidget(self.remove_selected_btn)
        toolbar.addWidget(self.clear_btn)
        toolbar.addStretch(1)

        self.count_label = QLabel("0 arquivo(s)")
        self.count_label.setObjectName("MutedText")
        toolbar.addWidget(self.count_label)
        layout.addLayout(toolbar)

        self.hint_label = QLabel(hint_text)
        self.hint_label.setObjectName("MutedText")
        self.hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.hint_label)

        self.list_widget = QListWidget()
        self.list_widget.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection
            if allow_multiple
            else QAbstractItemView.SelectionMode.SingleSelection
        )
        self.list_widget.setAlternatingRowColors(True)
        self.list_widget.setMinimumHeight(110)
        self.list_widget.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.list_widget.customContextMenuRequested.connect(self._show_context_menu)
        layout.addWidget(self.list_widget)

        self.add_files_btn.clicked.connect(self.pick_files)
        self.remove_selected_btn.clicked.connect(self.remove_selected)
        self.clear_btn.clicked.connect(self.clear)
        self._refresh_empty_state()

    def set_file_filter(self, file_filter: str) -> None:
        """Atualiza o filtro de arquivos do seletor."""
        self._file_filter = file_filter

    def files(self) -> list[Path]:
        return list(self._paths)

    def add_paths(self, paths: list[Path]) -> int:
        """Adiciona arquivos (ou expande pastas) sem duplicatas."""
        expanded: list[Path] = []
        for raw in paths:
            p = raw.expanduser().resolve()
            if p.is_dir():
                for child in sorted(p.rglob("*")):
                    if child.is_file():
                        expanded.append(child)
            elif p.is_file():
                expanded.append(p)

        added = 0
        existing_set = set(self._paths)
        if not self._allow_multiple and expanded:
            self._paths.clear()
            self.list_widget.clear()
            existing_set.clear()
            expanded = [expanded[0]]

        for file_path in expanded:
            ext = file_path.suffix.lower().lstrip(".")
            if self._allowed_exts is not None and ext not in self._allowed_exts:
                continue
            if file_path in existing_set:
                continue
            self._paths.append(file_path)
            existing_set.add(file_path)
            size_str = format_bytes(file_path.stat().st_size)
            item = QListWidgetItem(f"{file_path.name}   •   {ext.upper() or 'ARQUIVO'}   •   {size_str}")
            item.setToolTip(str(file_path))
            item.setData(Qt.ItemDataRole.UserRole, str(file_path))
            self.list_widget.addItem(item)
            added += 1

        if added > 0:
            self._refresh_empty_state()
            self.files_changed.emit(self.files())
        return added

    def pick_files(self) -> None:
        if self._allow_multiple:
            selected, _ = QFileDialog.getOpenFileNames(
                self,
                "Selecionar arquivos",
                "",
                self._file_filter,
            )
            if selected:
                self.add_paths([Path(s) for s in selected])
        else:
            selected_one, _ = QFileDialog.getOpenFileName(
                self,
                "Selecionar arquivo",
                "",
                self._file_filter,
            )
            if selected_one:
                self.add_paths([Path(selected_one)])

    def pick_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Selecionar pasta com arquivos")
        if folder:
            self.add_paths([Path(folder)])

    def remove_selected(self) -> None:
        rows = sorted({idx.row() for idx in self.list_widget.selectedIndexes()}, reverse=True)
        if not rows:
            return
        for row in rows:
            self.list_widget.takeItem(row)
            if 0 <= row < len(self._paths):
                self._paths.pop(row)
        self._refresh_empty_state()
        self.files_changed.emit(self.files())

    def clear(self) -> None:
        if not self._paths:
            return
        self._paths.clear()
        self.list_widget.clear()
        self._refresh_empty_state()
        self.files_changed.emit([])

    def _refresh_empty_state(self) -> None:
        count = len(self._paths)
        self.count_label.setText(f"{count} arquivo(s)")
        self.hint_label.setVisible(count == 0)
        self.remove_selected_btn.setEnabled(count > 0)
        self.clear_btn.setEnabled(count > 0)

    def _show_context_menu(self, pos: QPoint) -> None:
        item = self.list_widget.itemAt(pos)
        if item is None:
            return
        file_path = Path(str(item.data(Qt.ItemDataRole.UserRole)))
        menu = QMenu(self)
        open_act = QAction("Abrir pasta do arquivo", self)
        open_act.triggered.connect(lambda: open_path_in_explorer(file_path))
        remove_act = QAction("Remover da lista", self)
        remove_act.triggered.connect(self.remove_selected)
        menu.addAction(open_act)
        menu.addAction(remove_act)
        menu.exec(self.list_widget.mapToGlobal(pos))

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            self.setProperty("dragActive", True)
            self.style().unpolish(self)
            self.style().polish(self)
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        self.setProperty("dragActive", False)
        self.style().unpolish(self)
        self.style().polish(self)
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        self.setProperty("dragActive", False)
        self.style().unpolish(self)
        self.style().polish(self)
        urls = event.mimeData().urls()
        local_paths = [Path(u.toLocalFile()) for u in urls if u.isLocalFile()]
        if local_paths:
            self.add_paths(local_paths)
            event.acceptProposedAction()
        else:
            event.ignore()
