"""Painel compartilhado e recolhivel da fila central de tarefas (adaptado para Modo Simples e Modo Avancado)."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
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
from mediaforge.utilities.formatters import (
    format_duration,
    format_speed,
    open_file_safely,
    open_path_in_explorer,
)


class TaskQueuePanel(QFrame):
    """Fila unica compartilhada entre Modo Simples e Modo Avancado (sem duplicar tarefas)."""

    def __init__(
        self,
        ctx: AppContext,
        *,
        on_do_another: Callable[[], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self._ctx = ctx
        self._on_do_another = on_do_another
        self._simple_mode = False
        self._row_by_task_id: dict[str, int] = {}
        self._tasks_by_id: dict[str, TaskItem] = {}
        self._last_banner_task: TaskItem | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 10)
        layout.setSpacing(6)

        # --- BANNER LIMPO DE RESULTADO/ERRO (usado principalmente no Modo Simples) ---
        self.result_banner = QFrame()
        self.result_banner.setObjectName("ResultSuccessCard")
        self.result_banner.setVisible(False)
        rbl = QHBoxLayout(self.result_banner)
        rbl.setContentsMargins(14, 10, 14, 10)
        rbl.setSpacing(10)

        rb_text = QVBoxLayout()
        rb_text.setSpacing(2)
        self.result_title_label = QLabel("")
        self.result_title_label.setStyleSheet("font-weight: 700; font-size: 14px;")
        self.result_sub_label = QLabel("")
        self.result_sub_label.setObjectName("MutedText")
        self.result_sub_label.setWordWrap(True)
        rb_text.addWidget(self.result_title_label)
        rb_text.addWidget(self.result_sub_label)
        rbl.addLayout(rb_text, stretch=1)

        self.open_file_btn = QPushButton("Abrir arquivo")
        self.open_file_btn.setObjectName("PrimaryButton")
        self.open_folder_btn = QPushButton("Abrir pasta")
        self.another_btn = QPushButton("Fazer outra operação")
        self.tech_details_btn = QPushButton("Ver detalhes técnicos")
        self.dismiss_banner_btn = QPushButton("✕")
        self.dismiss_banner_btn.setObjectName("IconButton")
        self.dismiss_banner_btn.setFixedWidth(30)

        for b in (
            self.open_file_btn,
            self.open_folder_btn,
            self.another_btn,
            self.tech_details_btn,
            self.dismiss_banner_btn,
        ):
            rbl.addWidget(b)
        layout.addWidget(self.result_banner)

        # --- CABECALHO DA FILA ---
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

        # --- TABELA COMPARTILHADA ---
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["Tarefa", "Estado", "Progresso", "Detalhes", "Ações"]
        )
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(38)
        self.table.setMaximumHeight(165)

        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(1, 96)
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(2, 130)
        hh.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(4, 164)
        layout.addWidget(self.table)

        self.empty_label = QLabel(self._ctx.i18n.t("common.empty_queue"))
        self.empty_label.setObjectName("MutedText")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.empty_label)

        self.cancel_all_btn.clicked.connect(self._ctx.task_manager.cancel_all)
        self.clear_done_btn.clicked.connect(self._clear_done_and_banner)
        self.toggle_btn.clicked.connect(self._toggle_collapsed)
        self.open_file_btn.clicked.connect(self._open_banner_file)
        self.open_folder_btn.clicked.connect(self._open_banner_folder)
        self.another_btn.clicked.connect(self._handle_do_another)
        self.tech_details_btn.clicked.connect(self._show_banner_tech_details)
        self.dismiss_banner_btn.clicked.connect(lambda: self.result_banner.setVisible(False))

        for existing in self._ctx.task_manager.list_tasks():
            self.upsert_task(existing)
        self._refresh_summary()

    def set_simple_mode(self, is_simple: bool) -> None:
        """Adapta a densidade visual da fila compartilhada sem perder nenhuma tarefa."""
        self._simple_mode = is_simple
        self.table.setColumnHidden(3, is_simple)
        self.table.setMaximumHeight(92 if is_simple else 165)
        self.title_label.setText("Atividades" if is_simple else "Fila de tarefas")
        self.cancel_all_btn.setText("Cancelar" if is_simple else "Cancelar ativas")
        self._refresh_summary()

    def _clear_done_and_banner(self) -> None:
        self.result_banner.setVisible(False)
        self._ctx.task_manager.clear_finished()

    def _toggle_collapsed(self) -> None:
        visible = not self.table.isVisible()
        self.table.setVisible(visible and self.table.rowCount() > 0)
        self.empty_label.setVisible(visible and self.table.rowCount() == 0 and not self._simple_mode)
        self.toggle_btn.setText("Ocultar" if visible else "Expandir")

    def upsert_task(self, task: TaskItem) -> None:
        self._tasks_by_id[task.task_id] = task
        row = self._row_by_task_id.get(task.task_id)
        if row is None:
            row = 0
            self.table.insertRow(row)
            self._row_by_task_id = {
                tid: r + 1 for tid, r in self._row_by_task_id.items()
            }
            self._row_by_task_id[task.task_id] = row

        self.table.setItem(row, 0, QTableWidgetItem(task.title))
        state_text = self._ctx.i18n.t(f"state.{task.state.value}")
        self.table.setItem(row, 1, QTableWidgetItem(state_text))

        bar = self.table.cellWidget(row, 2)
        if not isinstance(bar, QProgressBar):
            bar = QProgressBar()
            self.table.setCellWidget(row, 2, bar)
        if task.progress.percent is None and task.state == TaskState.RUNNING:
            bar.setRange(0, 0)  # Indeterminado honesto (nao inventa %)
        else:
            bar.setRange(0, 100)
            bar.setValue(int(round(task.progress.percent or 0.0)))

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
                open_file_btn = QPushButton("Abrir")
                open_file_btn.setToolTip("Abrir arquivo gerado")
                open_file_btn.setMinimumWidth(62)
                open_file_btn.clicked.connect(lambda _=False, p=first_out: open_file_safely(p))
                open_dir_btn = QPushButton("Pasta")
                open_dir_btn.setToolTip("Abrir pasta de destino")
                open_dir_btn.setMinimumWidth(62)
                open_dir_btn.clicked.connect(lambda _=False, p=first_out: open_path_in_explorer(p))
                act_layout.addWidget(open_file_btn)
                act_layout.addWidget(open_dir_btn)
            if task.state in {TaskState.ERROR, TaskState.CANCELLED, TaskState.INTERRUPTED}:
                retry_btn = QPushButton("Repetir")
                retry_btn.clicked.connect(lambda _=False, tid=task.task_id: self._ctx.task_manager.retry(tid))
                act_layout.addWidget(retry_btn)
            if task.state == TaskState.ERROR:
                det_btn = QPushButton("Detalhes")
                det_btn.clicked.connect(lambda _=False, t=task: self._show_task_error_details(t))
                act_layout.addWidget(det_btn)

        self.table.setCellWidget(row, 4, actions_widget)

        if task.state in {TaskState.COMPLETED, TaskState.ERROR}:
            self._update_result_banner(task)

        self._refresh_summary()

    def _update_result_banner(self, task: TaskItem) -> None:
        self._last_banner_task = task
        if task.state == TaskState.COMPLETED:
            self.result_banner.setObjectName("ResultSuccessCard")
            self.result_title_label.setText(self._ctx.i18n.t("simple.status.done"))
            out_name = (
                task.result.output_paths[0].name
                if task.result and task.result.output_paths
                else task.title
            )
            self.result_sub_label.setText(f"{out_name} — salvo preservando o arquivo original.")
            has_out = bool(task.result and task.result.output_paths)
            self.open_file_btn.setVisible(has_out)
            self.open_folder_btn.setVisible(has_out)
            self.another_btn.setVisible(True)
            self.tech_details_btn.setVisible(False)
        else:
            self.result_banner.setObjectName("ResultErrorCard")
            self.result_title_label.setText(self._ctx.i18n.t("simple.status.failed"))
            friendly = task.error_message or "Verifique o arquivo ou tente novamente."
            self.result_sub_label.setText(friendly)
            self.open_file_btn.setVisible(False)
            self.open_folder_btn.setVisible(False)
            self.another_btn.setVisible(True)
            self.tech_details_btn.setVisible(True)

        self.result_banner.style().unpolish(self.result_banner)
        self.result_banner.style().polish(self.result_banner)
        self.result_banner.setVisible(True)

    def _open_banner_file(self) -> None:
        if self._last_banner_task and self._last_banner_task.result and self._last_banner_task.result.output_paths:
            open_file_safely(self._last_banner_task.result.output_paths[0])

    def _open_banner_folder(self) -> None:
        if self._last_banner_task and self._last_banner_task.result and self._last_banner_task.result.output_paths:
            open_path_in_explorer(self._last_banner_task.result.output_paths[0])

    def _handle_do_another(self) -> None:
        self.result_banner.setVisible(False)
        if self._on_do_another is not None:
            self._on_do_another()

    def _show_banner_tech_details(self) -> None:
        if self._last_banner_task is not None:
            self._show_task_error_details(self._last_banner_task)

    def _show_task_error_details(self, task: TaskItem) -> None:
        detail = task.error_details or task.error_message or "Sem detalhes técnicos adicionais."
        QMessageBox.information(
            self,
            "Detalhes técnicos",
            f"Operação: {task.title}\n\nResumo: {task.error_message}\n\nDetalhes:\n{detail[:1000]}",
        )

    def remove_task(self, task_id: str) -> None:
        self._tasks_by_id.pop(task_id, None)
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

        # No Modo Simples, esconde a caixa da fila quando completamente vazia (zero poluicao visual!)
        if self._simple_mode and count == 0 and not self.result_banner.isVisible():
            self.setVisible(False)
            return
        self.setVisible(True)

        self.table.setVisible(not collapsed and count > 0)
        self.empty_label.setVisible(not collapsed and count == 0 and not self._simple_mode)
        self.cancel_all_btn.setEnabled(active > 0)

        overall = self._ctx.task_manager.overall_progress()
        if overall is None:
            self.overall_bar.setRange(0, 100)
            self.overall_bar.setValue(0)
            self.overall_bar.setFormat("Pronto" if self._simple_mode else "Ocioso")
        else:
            self.overall_bar.setRange(0, 100)
            self.overall_bar.setValue(int(round(overall)))
            self.overall_bar.setFormat(f"{overall:.0f}% ({active} ativa(s))")
