"""Painel persistente de gerenciamento da fila central de tarefas."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from mediaforge.core.constants import TaskState
from mediaforge.models.task import TaskItem
from mediaforge.services.app_context import AppContext
from mediaforge.utilities.formatters import format_duration, format_speed, open_path_in_explorer


class TaskQueuePanel(QFrame):
    """Exibe progresso individual/geral, cancelamento seguro, repeticao e abertura de pasta."""

    def __init__(self, ctx: AppContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self._ctx = ctx
        self._row_by_task_id: dict[str, int] = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 10)
        layout.setSpacing(6)

        header = QHBoxLayout()
        self.title_label = QLabel("Fila de tarefas")
        self.title_label.setObjectName("SectionTitle")
        header.addWidget(self.title_label)

        self.overall_bar = QProgressBar()
        self.overall_bar.setMaximumWidth(220)
        self.overall_bar.setValue(0)
        self.overall_bar.setFormat("Ocioso")
        header.addWidget(self.overall_bar)

        header.addStretch(1)

        self.cancel_all_btn = QPushButton("Cancelar ativas")
        self.clear_done_btn = QPushButton("Limpar concluídas")
        self.toggle_btn = QPushButton("Ocultar")
        header.addWidget(self.cancel_all_btn)
        header.addWidget(self.clear_done_btn)
        header.addWidget(self.toggle_btn)
        layout.addLayout(header)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["Tarefa", "Estado", "Progresso", "Detalhes", "Ações"]
        )
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setMaximumHeight(170)

        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(2, 130)
        hh.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.table)

        self.empty_label = QLabel(self._ctx.i18n.t("common.empty_queue"))
        self.empty_label.setObjectName("MutedText")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.empty_label)

        self.cancel_all_btn.clicked.connect(self._ctx.task_manager.cancel_all)
        self.clear_done_btn.clicked.connect(self._ctx.task_manager.clear_finished)
        self.toggle_btn.clicked.connect(self._toggle_collapsed)

        # Popula tarefas preexistentes (incluindo eventuais INTERRUPTED recuperadas)
        for existing in self._ctx.task_manager.list_tasks():
            self.upsert_task(existing)
        self._refresh_summary()

    def _toggle_collapsed(self) -> None:
        visible = not self.table.isVisible()
        self.table.setVisible(visible and self.table.rowCount() > 0)
        self.empty_label.setVisible(visible and self.table.rowCount() == 0)
        self.toggle_btn.setText("Ocultar" if visible else "Expandir")

    def upsert_task(self, task: TaskItem) -> None:
        row = self._row_by_task_id.get(task.task_id)
        if row is None:
            row = 0
            self.table.insertRow(row)
            # Atualiza mapa de indices
            self._row_by_task_id = {
                tid: r + 1 for tid, r in self._row_by_task_id.items()
            }
            self._row_by_task_id[task.task_id] = row

        self.table.setItem(row, 0, QTableWidgetItem(task.title))
        state_text = self._ctx.i18n.t(f"state.{task.state.value}")
        self.table.setItem(row, 1, QTableWidgetItem(state_text))

        # Barra de progresso individual
        bar = self.table.cellWidget(row, 2)
        if not isinstance(bar, QProgressBar):
            bar = QProgressBar()
            self.table.setCellWidget(row, 2, bar)
        if task.progress.percent is None and task.state == TaskState.RUNNING:
            bar.setRange(0, 0)  # Indeterminado honesto (nao inventa %)
        else:
            bar.setRange(0, 100)
            bar.setValue(int(round(task.progress.percent or 0.0)))

        # Detalhes (mensagem + velocidade/ETA se presentes + erro)
        detail_parts: list[str] = []
        if task.state == TaskState.ERROR and task.error_message:
            detail_parts.append(task.error_message)
        elif task.progress.message:
            detail_parts.append(task.progress.message)
        if task.progress.speed_bytes_per_sec:
            detail_parts.append(format_speed(task.progress.speed_bytes_per_sec))
        if task.progress.eta_seconds is not None:
            detail_parts.append(f"ETA {format_duration(task.progress.eta_seconds)}")
        if task.result and task.result.warnings:
            detail_parts.append(f"⚠ {task.result.warnings[0][:90]}")
        detail_item = QTableWidgetItem(" • ".join(detail_parts))
        detail_item.setToolTip("\n".join(detail_parts))
        self.table.setItem(row, 3, detail_item)

        # Botoes de acao por tarefa
        actions_widget = QWidget()
        act_layout = QHBoxLayout(actions_widget)
        act_layout.setContentsMargins(2, 2, 2, 2)
        act_layout.setSpacing(4)

        if task.state.is_active:
            cancel_btn = QPushButton("Cancelar")
            cancel_btn.clicked.connect(lambda _=False, tid=task.task_id: self._ctx.task_manager.cancel(tid))
            act_layout.addWidget(cancel_btn)
        else:
            if task.result and task.result.output_paths:
                first_out = task.result.output_paths[0]
                open_btn = QPushButton("Abrir")
                open_btn.clicked.connect(lambda _=False, p=first_out: open_path_in_explorer(p))
                act_layout.addWidget(open_btn)
            if task.state in {TaskState.ERROR, TaskState.CANCELLED, TaskState.INTERRUPTED}:
                retry_btn = QPushButton("Repetir")
                retry_btn.clicked.connect(lambda _=False, tid=task.task_id: self._ctx.task_manager.retry(tid))
                act_layout.addWidget(retry_btn)

        self.table.setCellWidget(row, 4, actions_widget)
        self._refresh_summary()

    def remove_task(self, task_id: str) -> None:
        row = self._row_by_task_id.pop(task_id, None)
        if row is None:
            return
        self.table.removeRow(row)
        self._row_by_task_id = {
            tid: (r - 1 if r > row else r) for tid, r in self._row_by_task_id.items()
        }
        self._refresh_summary()

    def _refresh_summary(self) -> None:
        count = self.table.rowCount()
        active = self._ctx.task_manager.active_count()
        collapsed = self.toggle_btn.text() == "Expandir"
        self.table.setVisible(not collapsed and count > 0)
        self.empty_label.setVisible(not collapsed and count == 0)
        self.cancel_all_btn.setEnabled(active > 0)

        overall = self._ctx.task_manager.overall_progress()
        if overall is None:
            self.overall_bar.setRange(0, 100)
            self.overall_bar.setValue(0)
            self.overall_bar.setFormat("Ocioso")
        else:
            self.overall_bar.setRange(0, 100)
            self.overall_bar.setValue(int(round(overall)))
            self.overall_bar.setFormat(f"{overall:.0f}% ({active} ativa(s))")
