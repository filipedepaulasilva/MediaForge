"""Pagina 9: Historico persistido de conversoes, ferramentas e downloads."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from mediaforge.services.app_context import AppContext
from mediaforge.ui.widgets.page_header import PageHeader
from mediaforge.utilities.formatters import format_duration, open_path_in_explorer


class HistoryPage(QWidget):
    """Consulta, filtragem, abertura de pasta e limpeza confirmada do historico SQLite."""

    def __init__(self, ctx: AppContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._ctx = ctx

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 8)
        layout.setSpacing(10)

        self.header = PageHeader(
            ctx.i18n.t("history.title"),
            ctx.i18n.t("history.subtitle"),
        )
        layout.addWidget(self.header)

        # Barra de filtros
        filters = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Filtrar por título, arquivo ou formato...")
        self.type_combo = QComboBox()
        self.type_combo.addItem("Todos os tipos", None)
        for label, key in (
            ("Conversões", "conversion"),
            ("Downloads", "download"),
            ("Compressão", "compression"),
            ("PDF", "pdf_tool"),
            ("Imagens", "image_tool"),
            ("Multimídia", "media_tool"),
            ("Compactados", "archive_tool"),
            ("OCR", "ocr_tool"),
        ):
            self.type_combo.addItem(label, key)

        self.state_combo = QComboBox()
        self.state_combo.addItem("Todos os estados", None)
        self.state_combo.addItem("Concluído", "completed")
        self.state_combo.addItem("Erro", "error")
        self.state_combo.addItem("Cancelado", "cancelled")

        self.refresh_btn = QPushButton("Atualizar")
        self.clear_btn = QPushButton("Limpar histórico")
        self.clear_btn.setObjectName("DangerButton")

        filters.addWidget(self.search_edit, stretch=1)
        filters.addWidget(self.type_combo)
        filters.addWidget(self.state_combo)
        filters.addWidget(self.refresh_btn)
        filters.addWidget(self.clear_btn)
        layout.addLayout(filters)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["Operação", "Tipo", "Estado", "Duração", "Resumo / Erro", "Ação"]
        )
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.table, stretch=1)

        self.search_edit.textChanged.connect(self.reload)
        self.type_combo.currentIndexChanged.connect(self.reload)
        self.state_combo.currentIndexChanged.connect(self.reload)
        self.refresh_btn.clicked.connect(self.reload)
        self.clear_btn.clicked.connect(self._confirm_clear)

        self.reload()

    def reload(self) -> None:
        entries = self._ctx.history_repo.list_entries(
            limit=300,
            task_type=self.type_combo.currentData(),
            state=self.state_combo.currentData(),
            search=self.search_edit.text(),
        )
        self.table.setRowCount(0)
        for entry in entries:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(entry.title))
            self.table.setItem(row, 1, QTableWidgetItem(entry.task_type))
            state_lbl = self._ctx.i18n.t(f"state.{entry.state}")
            self.table.setItem(row, 2, QTableWidgetItem(state_lbl))
            self.table.setItem(row, 3, QTableWidgetItem(format_duration(entry.duration_seconds)))
            self.table.setItem(row, 4, QTableWidgetItem(entry.summary or entry.error_message))

            actions = QWidget()
            al = QHBoxLayout(actions)
            al.setContentsMargins(2, 2, 2, 2)
            if entry.output_paths:
                first = Path(entry.output_paths[0])
                open_btn = QPushButton("Abrir pasta")
                open_btn.clicked.connect(lambda _=False, p=first: open_path_in_explorer(p))
                al.addWidget(open_btn)
            del_btn = QPushButton("Remover")
            del_btn.clicked.connect(lambda _=False, eid=entry.entry_id: self._delete_entry(eid))
            al.addWidget(del_btn)
            self.table.setCellWidget(row, 5, actions)

    def _delete_entry(self, entry_id: str) -> None:
        self._ctx.history_repo.delete_entry(entry_id)
        self.reload()

    def _confirm_clear(self) -> None:
        reply = QMessageBox.question(
            self,
            "Limpar histórico",
            self._ctx.i18n.t("history.clear_confirm"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._ctx.history_repo.clear_all()
            self.reload()
