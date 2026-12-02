"""Pagina 4: Compressor Inteligente de videos, audios, imagens e PDFs."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from mediaforge.core.constants import TaskType
from mediaforge.core.format_registry import FormatCategory, normalize_ext
from mediaforge.models.task import TaskItem, TaskResult
from mediaforge.services.app_context import AppContext
from mediaforge.services.task_manager import TaskContext
from mediaforge.ui.widgets.file_drop_zone import FileDropListWidget
from mediaforge.ui.widgets.output_dir_picker import OutputDirPicker
from mediaforge.ui.widgets.page_header import PageHeader


class CompressorPage(QWidget):
    """Comprime videos, audios, imagens e PDFs preservando integralmente os originais."""

    def __init__(self, ctx: AppContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._ctx = ctx

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 8)
        layout.setSpacing(10)

        self.header = PageHeader(
            ctx.i18n.t("compressor.title"),
            ctx.i18n.t("compressor.subtitle"),
            safety_notice=ctx.i18n.t("common.preserve_originals_notice"),
        )
        layout.addWidget(self.header)

        self.drop_list = FileDropListWidget(
            hint_text="Arraste vídeos, áudios, imagens ou PDFs para comprimir em lote",
        )
        layout.addWidget(self.drop_list)

        card = QFrame()
        card.setObjectName("Card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(14, 12, 14, 14)

        form = QFormLayout()
        self.profile_combo = QComboBox()
        self.profile_combo.addItem("Equilibrado (recomendado)", "balanced")
        self.profile_combo.addItem("Alta compressão (arquivo bem menor)", "high")
        self.profile_combo.addItem("Leve (preserva mais detalhes)", "light")

        self.strip_meta_check = QCheckBox("Remover metadados/EXIF para economizar espaço")
        self.strip_meta_check.setChecked(True)
        form.addRow("Perfil de compressão:", self.profile_combo)
        form.addRow("", self.strip_meta_check)
        cl.addLayout(form)

        note = QLabel(
            "Nota: para PDFs, a compressão pode alterar formulários ou invalidar assinaturas digitais; "
            "para vídeos e áudios, a taxa final depende do conteúdo original."
        )
        note.setObjectName("MutedText")
        note.setWordWrap(True)
        cl.addWidget(note)

        self.output_picker = OutputDirPicker(ctx.default_output_dir)
        cl.addWidget(self.output_picker)

        row = QHBoxLayout()
        row.addStretch(1)
        self.run_btn = QPushButton("Comprimir arquivos")
        self.run_btn.setObjectName("PrimaryButton")
        self.run_btn.setMinimumWidth(180)
        row.addWidget(self.run_btn)
        cl.addLayout(row)
        layout.addWidget(card)

        self.run_btn.clicked.connect(self._compress_all)

    def _compress_all(self) -> None:
        files = self.drop_list.files()
        if not files:
            QMessageBox.warning(self, "Compressor", "Adicione ao menos um vídeo, áudio, imagem ou PDF.")
            return

        profile = str(self.profile_combo.currentData() or "balanced")
        strip_meta = self.strip_meta_check.isChecked()
        out_dir = self.output_picker.current_dir()

        queued = 0
        for path in files:
            ext = normalize_ext(path.suffix)
            fmt_info = self._ctx.registry.get_format(ext)
            if fmt_info is None:
                continue

            if ext == "pdf":
                self._enqueue_pdf_compress(path, out_dir, profile)
                queued += 1
            elif fmt_info.category == FormatCategory.VIDEO:
                crf = {"light": 21, "balanced": 26, "high": 30}[profile]
                max_h = {"light": None, "balanced": 1080, "high": 720}[profile]
                opts: dict[str, Any] = {
                    "crf": crf,
                    "audio_bitrate_kbps": 128 if profile != "light" else 160,
                    "preserve_metadata": not strip_meta,
                    "suffix_tag": "_comprimido",
                }
                if max_h:
                    opts["max_height"] = max_h
                self._ctx.conversion_service.enqueue_conversion(
                    path, out_dir, "mp4", options=opts, task_type=TaskType.COMPRESSION
                )
                queued += 1
            elif fmt_info.category == FormatCategory.AUDIO:
                kbps = {"light": 192, "balanced": 128, "high": 64}[profile]
                target = "opus" if profile == "high" else "mp3"
                self._ctx.conversion_service.enqueue_conversion(
                    path,
                    out_dir,
                    target,
                    options={
                        "audio_bitrate_kbps": kbps,
                        "preserve_metadata": not strip_meta,
                        "suffix_tag": "_comprimido",
                    },
                    task_type=TaskType.COMPRESSION,
                )
                queued += 1
            elif fmt_info.category == FormatCategory.IMAGE:
                qual = {"light": 88, "balanced": 78, "high": 65}[profile]
                max_w = {"light": None, "balanced": 2048, "high": 1440}[profile]
                img_opts: dict[str, Any] = {
                    "quality": qual,
                    "strip_exif": strip_meta,
                    "suffix_tag": "_comprimido",
                }
                if max_w:
                    img_opts["max_width"] = max_w
                target_img = "webp" if profile == "high" else (ext if ext in {"jpg", "jpeg", "webp", "png"} else "webp")
                self._ctx.conversion_service.enqueue_conversion(
                    path, out_dir, target_img, options=img_opts, task_type=TaskType.COMPRESSION
                )
                queued += 1

        if queued == 0:
            QMessageBox.information(
                self,
                "Compressor",
                "Nenhum arquivo compatível com compressão direta (vídeo, áudio, imagem ou PDF) na lista.",
            )

    def _enqueue_pdf_compress(self, path: Path, out_dir: Path, profile: str) -> None:
        level = {"light": 6, "balanced": 8, "high": 9}[profile]
        task = TaskItem(
            title=f"Comprimir PDF: {path.name}",
            task_type=TaskType.COMPRESSION,
            source_paths=[path],
            output_dir=out_dir,
            target_format="pdf",
        )

        def _runner(_item: TaskItem, ctx: TaskContext) -> TaskResult:
            return self._ctx.conversion_service.pdf_engine.compress_pdf(
                path, out_dir, {"compression_level": level}, ctx
            )

        self._ctx.task_manager.submit(task, _runner)
