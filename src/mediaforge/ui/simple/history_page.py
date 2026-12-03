"""Historico simplificado do Modo Simples compartilhando o mesmo SQLite do Modo Avancado."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from mediaforge.services.app_context import AppContext
from mediaforge.utilities.formatters import open_file_safely, open_path_in_explorer


class SimpleHistoryPage(QWidget):
    """Lista enxuta de arquivos gerados recentemente com Abrir arquivo e Abrir pasta."""

    def __init__(
        self,
        ctx: AppContext,
        *,
        on_back: Callable[[], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._ctx = ctx
        self._on_back = on_back

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 12, 20, 10)
        outer.setSpacing(10)

        top = QHBoxLayout()
        self.back_btn = QPushButton(ctx.i18n.t("simple.back"))
        self.back_btn.setObjectName("SubtleLinkButton")
        self.back_btn.clicked.connect(self._on_back)
        self.title_label = QLabel(ctx.i18n.t("simple.home.history"))
        self.title_label.setObjectName("PageTitle")
        self.clear_btn = QPushButton("Limpar histórico")
        self.clear_btn.clicked.connect(self._clear_history)
        top.addWidget(self.back_btn)
        top.addSpacing(10)
        top.addWidget(self.title_label)
        top.addStretch(1)
        top.addWidget(self.clear_btn)
        outer.addLayout(top)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Operação", "Status", "Data", "Ações"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        outer.addWidget(self.table, stretch=1)

        self.empty_label = QLabel("Nenhuma operação concluída ainda.")
        self.empty_label.setObjectName("MutedText")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        outer.addWidget(self.empty_label)

        self.reload()

    def reload(self) -> None:
        entries = self._ctx.history_repo.list_entries(limit=100)
        self.table.setRowCount(0)
        self.table.setVisible(bool(entries))
        self.empty_label.setVisible(not entries)

        for entry in entries:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(entry.title))
            state_txt = self._ctx.i18n.t(f"state.{entry.state}")
            self.table.setItem(row, 1, QTableWidgetItem(state_txt))
            self.table.setItem(row, 2, QTableWidgetItem(entry.created_at[:19].replace("T", " ")))

            act = QWidget()
            al = QHBoxLayout(act)
            al.setContentsMargins(4, 2, 4, 2)
            al.setSpacing(6)
            if entry.output_paths:
                first = Path(entry.output_paths[0])
                open_file_btn = QPushButton("Abrir arquivo")
                open_file_btn.clicked.connect(lambda _=False, p=first: open_file_safely(p))
                open_dir_btn = QPushButton("Abrir pasta")
                open_dir_btn.clicked.connect(lambda _=False, p=first: open_path_in_explorer(p))
                al.addWidget(open_file_btn)
                al.addWidget(open_dir_btn)
            self.table.setCellWidget(row, 3, act)

    def _clear_history(self) -> None:
        ans = QMessageBox.question(
            self,
            "Limpar histórico",
            self._ctx.i18n.t("history.clear_confirm"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if ans == QMessageBox.StandardButton.Yes:
            self._ctx.history_repo.clear_all()
            self.reload()

    def retranslate(self) -> None:
        self.back_btn.setText(self._ctx.i18n.t("simple.back"))
        self.title_label.setText(self._ctx.i18n.t("simple.home.history"))
