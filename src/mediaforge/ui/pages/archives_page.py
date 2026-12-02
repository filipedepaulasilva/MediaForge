"""Pagina 8: Arquivos Compactados — ZIP, 7Z, TAR/GZ/BZ2/XZ (e extracao RAR) com defesa Zip Slip."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from mediaforge.core.constants import TaskType
from mediaforge.core.errors import MediaForgeError
from mediaforge.models.task import TaskItem, TaskResult
from mediaforge.services.app_context import AppContext
from mediaforge.services.task_manager import TaskContext
from mediaforge.ui.widgets.file_drop_zone import FileDropListWidget
from mediaforge.ui.widgets.output_dir_picker import OutputDirPicker
from mediaforge.ui.widgets.page_header import PageHeader
from mediaforge.utilities.formatters import format_bytes


class ArchivesPage(QWidget):
    """Compactacao, inspecao, verificacao de integridade e extracao segura de arquivos compactados."""

    def __init__(self, ctx: AppContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._ctx = ctx

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 8)
        layout.setSpacing(10)

        self.header = PageHeader(
            ctx.i18n.t("archives.title"),
            ctx.i18n.t("archives.subtitle"),
            safety_notice="Proteção ativa contra Zip Slip, Path Traversal, symlinks maliciosos e archive bombs.",
        )
        layout.addWidget(self.header)

        self.drop_list = FileDropListWidget(
            hint_text="Arraste arquivos para compactar ou um arquivo compactado (.zip, .7z, .tar, .gz, .bz2, .xz, .rar) para inspecionar/extrair",
        )
        layout.addWidget(self.drop_list)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_compress_tab(), "Compactar")
        self.tabs.addTab(self._build_extract_tab(), "Visualizar / Validar / Extrair")
        layout.addWidget(self.tabs)

        self.output_picker = OutputDirPicker(ctx.default_output_dir)
        layout.addWidget(self.output_picker)

    def _build_compress_tab(self) -> QWidget:
        tab = QWidget()
        v = QVBoxLayout(tab)
        form = QFormLayout()
        self.pack_name_edit = QLineEdit("arquivo_mediaforge")
        self.pack_fmt_combo = QComboBox()
        # Nunca anuncia criacao de RAR!
        for fmt in ("zip", "7z", "tar", "gz", "bz2", "xz"):
            self.pack_fmt_combo.addItem(fmt.upper(), fmt)
        self.pack_level_spin = QSpinBox()
        self.pack_level_spin.setRange(0, 9)
        self.pack_level_spin.setValue(6)
        self.pack_pwd_edit = QLineEdit()
        self.pack_pwd_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.pack_pwd_edit.setPlaceholderText("Opcional: senha AES para ZIP ou 7Z")

        form.addRow("Nome do arquivo:", self.pack_name_edit)
        form.addRow("Formato:", self.pack_fmt_combo)
        form.addRow("Nível de compressão (0-9):", self.pack_level_spin)
        form.addRow("Senha (opcional):", self.pack_pwd_edit)
        v.addLayout(form)

        row = QHBoxLayout()
        pack_btn = QPushButton("Criar arquivo compactado")
        pack_btn.setObjectName("PrimaryButton")
        row.addWidget(pack_btn)
        row.addStretch(1)
        v.addLayout(row)
        pack_btn.clicked.connect(self._run_pack)
        return tab

    def _build_extract_tab(self) -> QWidget:
        tab = QWidget()
        v = QVBoxLayout(tab)
        form = QFormLayout()
        self.ext_pwd_edit = QLineEdit()
        self.ext_pwd_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.ext_pwd_edit.setPlaceholderText("Informe a senha se o arquivo compactado for protegido")
        form.addRow("Senha para leitura/extração:", self.ext_pwd_edit)
        v.addLayout(form)

        row = QHBoxLayout()
        inspect_btn = QPushButton("Visualizar conteúdo")
        verify_btn = QPushButton("Verificar integridade")
        extract_btn = QPushButton("Extrair selecionados / todos")
        extract_btn.setObjectName("PrimaryButton")
        for b in (inspect_btn, verify_btn, extract_btn):
            row.addWidget(b)
        row.addStretch(1)
        v.addLayout(row)

        self.contents_label = QLabel("Use 'Visualizar conteúdo' para listar os arquivos internos antes de extrair.")
        self.contents_label.setObjectName("MutedText")
        v.addWidget(self.contents_label)

        self.contents_list = QListWidget()
        self.contents_list.setMaximumHeight(130)
        v.addWidget(self.contents_list)

        inspect_btn.clicked.connect(self._inspect_first_archive)
        verify_btn.clicked.connect(self._verify_first_archive)
        extract_btn.clicked.connect(self._run_extract)
        return tab

    def _first_archive(self) -> Path | None:
        files = self.drop_list.files()
        if not files:
            QMessageBox.warning(self, "Arquivos compactados", "Adicione um arquivo compactado na lista.")
            return None
        return files[0]

    def _run_pack(self) -> None:
        files = self.drop_list.files()
        if not files:
            QMessageBox.warning(self, "Compactar", "Adicione ao menos um arquivo na lista.")
            return
        fmt = str(self.pack_fmt_combo.currentData() or "zip")
        opts = {
            "archive_name": self.pack_name_edit.text().strip() or files[0].stem,
            "compression_level": self.pack_level_spin.value(),
            "password": self.pack_pwd_edit.text(),
        }
        out_dir = self.output_picker.current_dir()
        task = TaskItem(
            title=f"Compactar {len(files)} item(ns) → {fmt.upper()}",
            task_type=TaskType.ARCHIVE_TOOL,
            source_paths=files,
            output_dir=out_dir,
            target_format=fmt,
        )

        def _runner(_item: TaskItem, ctx: TaskContext) -> TaskResult:
            return self._ctx.conversion_service.archive_engine.create_archive(
                files, out_dir, fmt, opts, ctx
            )

        self._ctx.task_manager.submit(task, _runner)

    def _inspect_first_archive(self) -> None:
        arc = self._first_archive()
        if arc is None:
            return
        pwd = self.ext_pwd_edit.text() or None
        try:
            entries = self._ctx.conversion_service.archive_engine.list_contents(arc, password=pwd)
        except (MediaForgeError, Exception) as exc:
            msg = exc.user_message if isinstance(exc, MediaForgeError) else str(exc)
            QMessageBox.warning(self, "Inspeção", msg)
            return

        self.contents_list.clear()
        for entry in entries:
            kind = "[DIR]" if entry.is_dir else format_bytes(entry.size_bytes)
            enc = " 🔒" if entry.is_encrypted else ""
            item = QListWidgetItem(f"{entry.name}  ({kind}){enc}")
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked)
            item.setData(Qt.ItemDataRole.UserRole, entry.name)
            self.contents_list.addItem(item)
        self.contents_label.setText(f"{len(entries)} entrada(s) encontrada(s) em {arc.name}.")

    def _verify_first_archive(self) -> None:
        arc = self._first_archive()
        if arc is None:
            return
        pwd = self.ext_pwd_edit.text() or None
        ok, msg = self._ctx.conversion_service.archive_engine.verify_integrity(arc, password=pwd)
        if ok:
            QMessageBox.information(self, "Integridade OK", msg)
        else:
            QMessageBox.warning(self, "Integridade falhou", msg)

    def _run_extract(self) -> None:
        arc = self._first_archive()
        if arc is None:
            return
        selected: list[str] = []
        if self.contents_list.count() > 0:
            for i in range(self.contents_list.count()):
                item = self.contents_list.item(i)
                if item is not None and item.checkState() == Qt.CheckState.Checked:
                    selected.append(str(item.data(Qt.ItemDataRole.UserRole)))
        out_dir = self.output_picker.current_dir() / f"{arc.stem}_extraido"
        opts = {
            "password": self.ext_pwd_edit.text(),
            "selected_members": selected,
        }
        task = TaskItem(
            title=f"Extrair: {arc.name}",
            task_type=TaskType.ARCHIVE_TOOL,
            source_paths=[arc],
            output_dir=out_dir,
        )

        def _runner(_item: TaskItem, ctx: TaskContext) -> TaskResult:
            return self._ctx.conversion_service.archive_engine.extract_archive(
                arc, out_dir, opts, ctx
            )

        self._ctx.task_manager.submit(task, _runner)
