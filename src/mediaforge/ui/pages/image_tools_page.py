"""Pagina 6: Ferramentas de Imagem (resize, recorte, rotacao, EXIF, ICO, GIF->quadros, Imagens->PDF, SVG)."""

from __future__ import annotations

from typing import Any

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from mediaforge.core.constants import TaskType
from mediaforge.models.task import TaskItem, TaskResult
from mediaforge.services.app_context import AppContext
from mediaforge.services.task_manager import TaskContext
from mediaforge.ui.widgets.file_drop_zone import FileDropListWidget
from mediaforge.ui.widgets.output_dir_picker import OutputDirPicker
from mediaforge.ui.widgets.page_header import PageHeader


class ImageToolsPage(QWidget):
    """Ferramentas especializadas para processamento local de imagens."""

    def __init__(self, ctx: AppContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._ctx = ctx

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 8)
        layout.setSpacing(10)

        self.header = PageHeader(
            ctx.i18n.t("images.title"),
            ctx.i18n.t("images.subtitle"),
            safety_notice=ctx.i18n.t("common.preserve_originals_notice"),
        )
        layout.addWidget(self.header)

        self.drop_list = FileDropListWidget(
            file_filter="Imagens (*.png *.jpg *.jpeg *.webp *.avif *.heic *.heif *.bmp *.tiff *.gif *.ico *.svg *.psd *.tga *.ppm)",
            hint_text="Arraste imagens (ou SVGs/GIFs) para redimensionar, rotacionar, gerar ICO ou PDF",
        )
        layout.addWidget(self.drop_list)

        card = QFrame()
        card.setObjectName("Card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(14, 12, 14, 14)

        row_forms = QHBoxLayout()
        left = QFormLayout()
        self.format_combo = QComboBox()
        for ext in ("png", "jpg", "webp", "avif", "heic", "bmp", "tiff", "ico", "gif"):
            self.format_combo.addItem(ext.upper(), ext)
        self.width_spin = QSpinBox()
        self.width_spin.setRange(0, 16000)
        self.width_spin.setSpecialValueText("Original")
        self.height_spin = QSpinBox()
        self.height_spin.setRange(0, 16000)
        self.height_spin.setSpecialValueText("Original")
        self.rotation_combo = QComboBox()
        for deg in (0, 90, 180, 270):
            self.rotation_combo.addItem(f"{deg}°", deg)

        left.addRow("Formato de saída:", self.format_combo)
        left.addRow("Largura (px):", self.width_spin)
        left.addRow("Altura (px):", self.height_spin)
        left.addRow("Rotação:", self.rotation_combo)
        row_forms.addLayout(left, stretch=1)

        right = QFormLayout()
        self.quality_spin = QSpinBox()
        self.quality_spin.setRange(10, 100)
        self.quality_spin.setValue(88)
        self.dpi_spin = QSpinBox()
        self.dpi_spin.setRange(0, 1200)
        self.dpi_spin.setSpecialValueText("Original")
        self.grayscale_check = QCheckBox("Converter para escala de cinza")
        self.strip_exif_check = QCheckBox("Remover metadados EXIF")
        self.fix_exif_check = QCheckBox("Corrigir orientação EXIF automaticamente")
        self.fix_exif_check.setChecked(True)
        self.keep_aspect_check = QCheckBox("Manter proporção ao redimensionar")
        self.keep_aspect_check.setChecked(True)

        right.addRow("Qualidade (%):", self.quality_spin)
        right.addRow("Resolução (DPI):", self.dpi_spin)
        right.addRow("", self.grayscale_check)
        right.addRow("", self.strip_exif_check)
        right.addRow("", self.fix_exif_check)
        right.addRow("", self.keep_aspect_check)
        row_forms.addLayout(right, stretch=1)
        cl.addLayout(row_forms)

        self.output_picker = OutputDirPicker(ctx.default_output_dir)
        cl.addWidget(self.output_picker)

        actions = QHBoxLayout()
        self.process_btn = QPushButton("Processar imagens")
        self.process_btn.setObjectName("PrimaryButton")
        self.ico_btn = QPushButton("Gerar ícone Windows (.ico)")
        self.to_pdf_btn = QPushButton("Combinar em PDF")
        self.gif_frames_btn = QPushButton("Extrair quadros de GIF")
        for b in (self.process_btn, self.ico_btn, self.to_pdf_btn, self.gif_frames_btn):
            actions.addWidget(b)
        actions.addStretch(1)
        cl.addLayout(actions)
        layout.addWidget(card)

        self.process_btn.clicked.connect(self._process_batch)
        self.ico_btn.clicked.connect(self._generate_ico)
        self.to_pdf_btn.clicked.connect(self._combine_to_pdf)
        self.gif_frames_btn.clicked.connect(self._extract_gif)

    def _collect_options(self) -> dict[str, Any]:
        opts: dict[str, Any] = {
            "quality": self.quality_spin.value(),
            "rotation": int(self.rotation_combo.currentData() or 0),
            "grayscale": self.grayscale_check.isChecked(),
            "strip_exif": self.strip_exif_check.isChecked(),
            "fix_exif_orientation": self.fix_exif_check.isChecked(),
            "keep_aspect": self.keep_aspect_check.isChecked(),
        }
        if self.width_spin.value() > 0:
            opts["width"] = self.width_spin.value()
        if self.height_spin.value() > 0:
            opts["height"] = self.height_spin.value()
        if self.dpi_spin.value() > 0:
            opts["dpi"] = self.dpi_spin.value()
        return opts

    def _process_batch(self) -> None:
        files = self.drop_list.files()
        if not files:
            QMessageBox.warning(self, "Ferramentas de imagem", "Adicione ao menos uma imagem.")
            return
        fmt = str(self.format_combo.currentData() or "png")
        out_dir = self.output_picker.current_dir()
        opts = self._collect_options()
        self._ctx.conversion_service.enqueue_batch(
            files, out_dir, fmt, options=opts, task_type=TaskType.IMAGE_TOOL
        )

    def _generate_ico(self) -> None:
        files = self.drop_list.files()
        if not files:
            QMessageBox.warning(self, "Ícone Windows", "Adicione uma imagem para gerar o ícone .ico.")
            return
        out_dir = self.output_picker.current_dir()
        self._ctx.conversion_service.enqueue_batch(
            files,
            out_dir,
            "ico",
            options={"ico_sizes": [16, 24, 32, 48, 64, 128, 256]},
            task_type=TaskType.IMAGE_TOOL,
        )

    def _combine_to_pdf(self) -> None:
        files = self.drop_list.files()
        if not files:
            QMessageBox.warning(self, "Imagens → PDF", "Adicione uma ou mais imagens.")
            return
        out_dir = self.output_picker.current_dir()
        dpi = self.dpi_spin.value() or 150
        task = TaskItem(
            title=f"Imagens → PDF ({len(files)} imagem(ns))",
            task_type=TaskType.IMAGE_TOOL,
            source_paths=files,
            output_dir=out_dir,
            target_format="pdf",
        )

        def _runner(_item: TaskItem, ctx: TaskContext) -> TaskResult:
            return self._ctx.conversion_service.image_engine.images_to_pdf(
                files, out_dir, {"dpi": dpi}, ctx
            )

        self._ctx.task_manager.submit(task, _runner)

    def _extract_gif(self) -> None:
        gifs = [p for p in self.drop_list.files() if p.suffix.lower() == ".gif"]
        if not gifs:
            QMessageBox.warning(self, "Extrair GIF", "Adicione um arquivo .gif animado na lista.")
            return
        out_dir = self.output_picker.current_dir()
        fmt = str(self.format_combo.currentData() or "png")
        if fmt not in {"png", "jpg", "webp", "bmp"}:
            fmt = "png"
        task = TaskItem(
            title=f"Extrair quadros GIF: {gifs[0].name}",
            task_type=TaskType.IMAGE_TOOL,
            source_paths=[gifs[0]],
            output_dir=out_dir,
            target_format=fmt,
        )

        def _runner(_item: TaskItem, ctx: TaskContext) -> TaskResult:
            return self._ctx.conversion_service.image_engine.extract_gif_frames(
                gifs[0], out_dir, fmt, ctx
            )

        self._ctx.task_manager.submit(task, _runner)
