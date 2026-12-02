"""Pagina 7: Ferramentas Multimidia — corte, remux, audio efeitos/juncao e legendas."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTabWidget,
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


class MediaToolsPage(QWidget):
    """Ferramentas especializadas de video, audio e legendas (FFmpeg + pysubs2)."""

    def __init__(self, ctx: AppContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._ctx = ctx

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 8)
        layout.setSpacing(10)

        self.header = PageHeader(
            ctx.i18n.t("media.title"),
            ctx.i18n.t("media.subtitle"),
            safety_notice=ctx.i18n.t("common.preserve_originals_notice"),
        )
        layout.addWidget(self.header)

        self.drop_list = FileDropListWidget(
            hint_text="Arraste vídeos, áudios ou legendas (.srt/.vtt/.ass/.ssa)",
        )
        layout.addWidget(self.drop_list)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_video_tab(), "Vídeo (Corte / Remux / Extrair Áudio)")
        self.tabs.addTab(self._build_audio_tab(), "Áudio (Normalizar / Fade / Juntar)")
        self.tabs.addTab(self._build_subtitle_tab(), "Legendas (Converter / Sync / Incorporar)")
        layout.addWidget(self.tabs)

        self.output_picker = OutputDirPicker(ctx.default_output_dir)
        layout.addWidget(self.output_picker)

    def _build_video_tab(self) -> QWidget:
        tab = QWidget()
        v = QVBoxLayout(tab)
        form = QFormLayout()
        self.vid_start_edit = QLineEdit()
        self.vid_start_edit.setPlaceholderText("Ex.: 00:00:05 ou 5.0 (opcional)")
        self.vid_end_edit = QLineEdit()
        self.vid_end_edit.setPlaceholderText("Ex.: 00:01:30 ou 90.0 (opcional)")
        self.vid_rotate_combo = QComboBox()
        for deg in (0, 90, 180, 270):
            self.vid_rotate_combo.addItem(f"{deg}°", deg)
        self.vid_target_combo = QComboBox()
        for fmt in ("mp4", "mkv", "mov", "webm"):
            self.vid_target_combo.addItem(fmt.upper(), fmt)
        self.vid_remux_check = QCheckBox("Remux sem recodificação (-c copy)")
        self.extract_audio_fmt = QComboBox()
        for fmt in ("mp3", "wav", "flac", "aac", "opus"):
            self.extract_audio_fmt.addItem(fmt.upper(), fmt)

        form.addRow("Início do corte:", self.vid_start_edit)
        form.addRow("Fim do corte:", self.vid_end_edit)
        form.addRow("Rotação:", self.vid_rotate_combo)
        form.addRow("Contêiner saída:", self.vid_target_combo)
        form.addRow("", self.vid_remux_check)
        form.addRow("Formato extração áudio:", self.extract_audio_fmt)
        v.addLayout(form)

        row = QHBoxLayout()
        proc_btn = QPushButton("Aplicar edição / Remux")
        proc_btn.setObjectName("PrimaryButton")
        ext_btn = QPushButton("Extrair áudio do vídeo")
        row.addWidget(proc_btn)
        row.addWidget(ext_btn)
        row.addStretch(1)
        v.addLayout(row)

        proc_btn.clicked.connect(self._run_video_edit)
        ext_btn.clicked.connect(self._run_extract_audio)
        return tab

    def _build_audio_tab(self) -> QWidget:
        tab = QWidget()
        v = QVBoxLayout(tab)
        form = QFormLayout()
        self.aud_fmt_combo = QComboBox()
        for fmt in ("mp3", "wav", "flac", "opus", "m4a", "ogg"):
            self.aud_fmt_combo.addItem(fmt.upper(), fmt)
        self.aud_norm_check = QCheckBox("Normalizar volume (EBU R128)")
        self.aud_gain_spin = QDoubleSpinBox()
        self.aud_gain_spin.setRange(-24.0, 24.0)
        self.aud_gain_spin.setSuffix(" dB")
        self.aud_fade_in = QDoubleSpinBox()
        self.aud_fade_in.setRange(0.0, 30.0)
        self.aud_fade_in.setSuffix(" s")
        self.aud_fade_out = QDoubleSpinBox()
        self.aud_fade_out.setRange(0.0, 30.0)
        self.aud_fade_out.setSuffix(" s")
        self.aud_channels = QComboBox()
        self.aud_channels.addItem("Manter original", None)
        self.aud_channels.addItem("Mono (1 canal)", 1)
        self.aud_channels.addItem("Estéreo (2 canais)", 2)

        form.addRow("Formato destino:", self.aud_fmt_combo)
        form.addRow("", self.aud_norm_check)
        form.addRow("Ajuste de ganho:", self.aud_gain_spin)
        form.addRow("Fade in:", self.aud_fade_in)
        form.addRow("Fade out:", self.aud_fade_out)
        form.addRow("Canais:", self.aud_channels)
        v.addLayout(form)

        row = QHBoxLayout()
        apply_btn = QPushButton("Processar áudio(s)")
        apply_btn.setObjectName("PrimaryButton")
        join_btn = QPushButton("Juntar áudios da lista")
        row.addWidget(apply_btn)
        row.addWidget(join_btn)
        row.addStretch(1)
        v.addLayout(row)

        apply_btn.clicked.connect(self._run_audio_effects)
        join_btn.clicked.connect(self._run_audio_join)
        return tab

    def _build_subtitle_tab(self) -> QWidget:
        tab = QWidget()
        v = QVBoxLayout(tab)
        form = QFormLayout()
        self.sub_fmt_combo = QComboBox()
        for fmt in ("srt", "vtt", "ass", "ssa"):
            self.sub_fmt_combo.addItem(fmt.upper(), fmt)
        self.sub_shift_spin = QSpinBox()
        self.sub_shift_spin.setRange(-3_600_000, 3_600_000)
        self.sub_shift_spin.setSingleStep(500)
        self.sub_shift_spin.setSuffix(" ms")
        self.sub_encoding_combo = QComboBox()
        self.sub_encoding_combo.addItems(["utf-8", "utf-8-sig", "cp1252", "latin-1"])

        sub_file_row = QHBoxLayout()
        self.sub_embed_edit = QLineEdit()
        self.sub_embed_edit.setPlaceholderText("Arquivo de legenda (.srt/.ass) para incorporar ao vídeo")
        pick_sub_btn = QPushButton("Escolher...")
        pick_sub_btn.clicked.connect(self._pick_sub_file)
        sub_file_row.addWidget(self.sub_embed_edit, stretch=1)
        sub_file_row.addWidget(pick_sub_btn)

        self.sub_burn_check = QCheckBox("Legenda permanente no vídeo (burn-in / hardsub)")

        form.addRow("Formato legenda:", self.sub_fmt_combo)
        form.addRow("Deslocamento sincronização:", self.sub_shift_spin)
        form.addRow("Codificação de saída:", self.sub_encoding_combo)
        form.addRow("Legenda para vídeo:", sub_file_row)
        form.addRow("", self.sub_burn_check)
        v.addLayout(form)

        row = QHBoxLayout()
        conv_sub_btn = QPushButton("Converter / Sincronizar legenda")
        conv_sub_btn.setObjectName("PrimaryButton")
        ext_sub_btn = QPushButton("Extrair legenda do vídeo")
        embed_sub_btn = QPushButton("Incorporar legenda ao vídeo")
        for b in (conv_sub_btn, ext_sub_btn, embed_sub_btn):
            row.addWidget(b)
        row.addStretch(1)
        v.addLayout(row)

        conv_sub_btn.clicked.connect(self._run_subtitle_convert)
        ext_sub_btn.clicked.connect(self._run_subtitle_extract)
        embed_sub_btn.clicked.connect(self._run_subtitle_embed)
        return tab

    def _pick_sub_file(self) -> None:
        sel, _ = QFileDialog.getOpenFileName(
            self, "Selecionar legenda", "", "Legendas (*.srt *.vtt *.ass *.ssa)"
        )
        if sel:
            self.sub_embed_edit.setText(sel)

    def _run_video_edit(self) -> None:
        files = self.drop_list.files()
        if not files:
            QMessageBox.warning(self, "Vídeo", "Adicione um vídeo na lista.")
            return
        opts = {
            "start_time": self.vid_start_edit.text().strip() or None,
            "end_time": self.vid_end_edit.text().strip() or None,
            "rotation": int(self.vid_rotate_combo.currentData() or 0) or None,
            "remux": self.vid_remux_check.isChecked(),
            "suffix_tag": "_edit",
        }
        target = str(self.vid_target_combo.currentData() or "mp4")
        self._ctx.conversion_service.enqueue_batch(
            files, self.output_picker.current_dir(), target, options=opts, task_type=TaskType.MEDIA_TOOL
        )

    def _run_extract_audio(self) -> None:
        files = self.drop_list.files()
        if not files:
            QMessageBox.warning(self, "Extrair áudio", "Adicione um vídeo na lista.")
            return
        fmt = str(self.extract_audio_fmt.currentData() or "mp3")
        self._ctx.conversion_service.enqueue_batch(
            files,
            self.output_picker.current_dir(),
            fmt,
            options={"audio_bitrate_kbps": 192},
            task_type=TaskType.MEDIA_TOOL,
        )

    def _run_audio_effects(self) -> None:
        files = self.drop_list.files()
        if not files:
            QMessageBox.warning(self, "Áudio", "Adicione ao menos um arquivo de áudio.")
            return
        opts = {
            "normalize": self.aud_norm_check.isChecked(),
            "gain_db": self.aud_gain_spin.value(),
            "fade_in_seconds": self.aud_fade_in.value(),
            "fade_out_seconds": self.aud_fade_out.value(),
            "channels": self.aud_channels.currentData(),
            "suffix_tag": "_fx",
        }
        fmt = str(self.aud_fmt_combo.currentData() or "mp3")
        self._ctx.conversion_service.enqueue_batch(
            files, self.output_picker.current_dir(), fmt, options=opts, task_type=TaskType.MEDIA_TOOL
        )

    def _run_audio_join(self) -> None:
        files = self.drop_list.files()
        if len(files) < 2:
            QMessageBox.warning(self, "Juntar áudios", "Adicione ao menos 2 arquivos de áudio.")
            return
        fmt = str(self.aud_fmt_combo.currentData() or "mp3")
        out_dir = self.output_picker.current_dir()
        task = TaskItem(
            title=f"Juntar {len(files)} áudios → {fmt.upper()}",
            task_type=TaskType.MEDIA_TOOL,
            source_paths=files,
            output_dir=out_dir,
            target_format=fmt,
        )

        def _runner(_item: TaskItem, ctx: TaskContext) -> TaskResult:
            return self._ctx.conversion_service.audio_engine.join_audio_files(
                files, out_dir, fmt, {"audio_bitrate_kbps": 192}, ctx
            )

        self._ctx.task_manager.submit(task, _runner)

    def _run_subtitle_convert(self) -> None:
        subs = [p for p in self.drop_list.files() if p.suffix.lower() in {".srt", ".vtt", ".ass", ".ssa"}]
        if not subs:
            QMessageBox.warning(self, "Legendas", "Adicione um arquivo de legenda (.srt/.vtt/.ass/.ssa).")
            return
        fmt = str(self.sub_fmt_combo.currentData() or "srt")
        opts = {
            "shift_ms": self.sub_shift_spin.value(),
            "output_encoding": self.sub_encoding_combo.currentText(),
        }
        self._ctx.conversion_service.enqueue_batch(
            subs, self.output_picker.current_dir(), fmt, options=opts, task_type=TaskType.SUBTITLE_TOOL
        )

    def _run_subtitle_extract(self) -> None:
        files = self.drop_list.files()
        if not files:
            QMessageBox.warning(self, "Extrair legenda", "Adicione um vídeo na lista.")
            return
        fmt = str(self.sub_fmt_combo.currentData() or "srt")
        out_dir = self.output_picker.current_dir()
        task = TaskItem(
            title=f"Extrair legenda: {files[0].name}",
            task_type=TaskType.SUBTITLE_TOOL,
            source_paths=[files[0]],
            output_dir=out_dir,
            target_format=fmt,
        )

        def _runner(_item: TaskItem, ctx: TaskContext) -> TaskResult:
            return self._ctx.conversion_service.subtitle_engine.extract_from_video(
                files[0], out_dir, target_format=fmt, ctx=ctx
            )

        self._ctx.task_manager.submit(task, _runner)

    def _run_subtitle_embed(self) -> None:
        files = self.drop_list.files()
        sub_raw = self.sub_embed_edit.text().strip()
        if not files or not sub_raw:
            QMessageBox.warning(self, "Incorporar legenda", "Selecione um vídeo na lista e o arquivo de legenda.")
            return
        sub_path = Path(sub_raw)
        opts = {
            "burn_subtitle_path": str(sub_path) if self.sub_burn_check.isChecked() else None,
            "soft_subtitle_path": None if self.sub_burn_check.isChecked() else str(sub_path),
            "suffix_tag": "_legendado",
        }
        target = "mkv" if not self.sub_burn_check.isChecked() else "mp4"
        self._ctx.conversion_service.enqueue_conversion(
            files[0], self.output_picker.current_dir(), target, options=opts, task_type=TaskType.SUBTITLE_TOOL
        )
