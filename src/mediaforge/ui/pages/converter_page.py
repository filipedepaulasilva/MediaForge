"""Pagina 2: Conversor Universal — alimentado pela fonte unica FormatRegistry + Presets."""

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
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from mediaforge.core.constants import (
    STANDARD_AUDIO_BITRATES,
    STANDARD_SAMPLE_RATES,
    STANDARD_VIDEO_RESOLUTIONS,
    HardwareBackend,
)
from mediaforge.core.format_registry import normalize_ext
from mediaforge.core.presets import ConversionPreset
from mediaforge.services.app_context import AppContext
from mediaforge.ui.dialogs.preset_dialog import PresetManagerDialog
from mediaforge.ui.mode_manager import InterfaceModeManager
from mediaforge.ui.widgets.file_drop_zone import FileDropListWidget
from mediaforge.ui.widgets.output_dir_picker import OutputDirPicker
from mediaforge.ui.widgets.page_header import PageHeader


class ConverterPage(QWidget):
    """Conversor universal avancado com lote, presets, compatibilidade real e parametros tecnicos."""

    def __init__(
        self,
        ctx: AppContext,
        mode_manager: InterfaceModeManager | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._ctx = ctx
        self._mode_manager = mode_manager
        self._presets_by_id: dict[str, ConversionPreset] = {}

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(4, 4, 8, 8)
        layout.setSpacing(10)
        scroll.setWidget(body)
        outer.addWidget(scroll)

        self.header = PageHeader(
            ctx.i18n.t("converter.title"),
            ctx.i18n.t("converter.subtitle"),
            safety_notice=ctx.i18n.t("common.preserve_originals_notice"),
        )
        layout.addWidget(self.header)

        # Zona de arquivos com arrastar e soltar + selecao de pastas
        self.drop_list = FileDropListWidget(
            hint_text=ctx.i18n.t("converter.no_files"),
        )
        self.drop_list.setMaximumHeight(168)
        layout.addWidget(self.drop_list)

        # Cartao de configuracao de conversao
        cfg_card = QFrame()
        cfg_card.setObjectName("Card")
        cfg_layout = QVBoxLayout(cfg_card)
        cfg_layout.setContentsMargins(14, 12, 14, 14)
        cfg_layout.setSpacing(10)

        top_row = QHBoxLayout()
        top_row.addWidget(QLabel("Formato de destino:"))
        self.target_combo = QComboBox()
        self.target_combo.setMinimumWidth(140)
        top_row.addWidget(self.target_combo)

        top_row.addSpacing(12)
        top_row.addWidget(QLabel("Preset:"))
        self.preset_combo = QComboBox()
        self.preset_combo.setMinimumWidth(220)
        top_row.addWidget(self.preset_combo, stretch=1)

        self.manage_presets_btn = QPushButton("Presets...")
        top_row.addWidget(self.manage_presets_btn)
        cfg_layout.addLayout(top_row)

        # Aviso de fidelidade/perdas direto do FormatRegistry
        self.rule_warning_label = QLabel("")
        self.rule_warning_label.setObjectName("WarningBanner")
        self.rule_warning_label.setWordWrap(True)
        self.rule_warning_label.setVisible(False)
        cfg_layout.addWidget(self.rule_warning_label)

        # Opcoes detalhadas (video/audio/imagem/planilha)
        opts_row = QHBoxLayout()
        form_left = QFormLayout()
        self.resolution_combo = QComboBox()
        for label, height in STANDARD_VIDEO_RESOLUTIONS:
            self.resolution_combo.addItem(label, height)
        self.codec_combo = QComboBox()
        self.codec_combo.addItem("Automático (compatível)", "")
        for codec in ("h264", "av1", "vp9", "vp8", "mpeg4", "mpeg2"):
            self.codec_combo.addItem(codec.upper(), codec)
        self.crf_spin = QSpinBox()
        self.crf_spin.setRange(14, 40)
        self.crf_spin.setValue(23)
        self.fps_combo = QComboBox()
        self.fps_combo.addItem("Original", "")
        for fps_val in ("24", "25", "30", "60"):
            self.fps_combo.addItem(f"{fps_val} fps", fps_val)
        self.remux_check = QCheckBox("Remux sem recodificação (quando compatível)")

        form_left.addRow("Resolução máx. (vídeo):", self.resolution_combo)
        form_left.addRow("Codec de vídeo:", self.codec_combo)
        form_left.addRow("Qualidade vídeo (CRF):", self.crf_spin)
        form_left.addRow("FPS:", self.fps_combo)
        form_left.addRow("", self.remux_check)
        opts_row.addLayout(form_left, stretch=1)

        form_right = QFormLayout()
        self.audio_bitrate_combo = QComboBox()
        for kbps in STANDARD_AUDIO_BITRATES:
            self.audio_bitrate_combo.addItem(f"{kbps} kbps", kbps)
        self.audio_bitrate_combo.setCurrentText("192 kbps")

        self.sample_rate_combo = QComboBox()
        self.sample_rate_combo.addItem("Original", None)
        for sr in STANDARD_SAMPLE_RATES:
            self.sample_rate_combo.addItem(f"{sr} Hz", sr)

        self.channels_combo = QComboBox()
        self.channels_combo.addItem("Original", None)
        self.channels_combo.addItem("Mono (1)", 1)
        self.channels_combo.addItem("Estéreo (2)", 2)

        self.img_quality_spin = QSpinBox()
        self.img_quality_spin.setRange(10, 100)
        self.img_quality_spin.setValue(88)

        self.hw_combo = QComboBox()
        self.hw_combo.addItem("Automático", HardwareBackend.AUTO.value)
        self.hw_combo.addItem("CPU", HardwareBackend.CPU.value)
        self.hw_combo.addItem("NVIDIA NVENC", HardwareBackend.NVENC.value)
        self.hw_combo.addItem("Intel Quick Sync", HardwareBackend.QSV.value)
        self.hw_combo.addItem("AMD AMF", HardwareBackend.AMF.value)

        self.suffix_edit = QLineEdit()
        self.suffix_edit.setPlaceholderText("Opcional (ex.: _web)")

        self.metadata_check = QCheckBox("Preservar metadados")
        self.metadata_check.setChecked(ctx.settings.preserve_metadata_default)
        self.csv_protect_check = QCheckBox("Proteção contra injeção de fórmulas em CSV")
        self.csv_protect_check.setChecked(ctx.settings.csv_formula_protection)

        form_right.addRow("Bitrate / Taxa áudio:", self.audio_bitrate_combo)
        form_right.addRow("Sample rate:", self.sample_rate_combo)
        form_right.addRow("Canais de áudio:", self.channels_combo)
        form_right.addRow("Qualidade imagem (%):", self.img_quality_spin)
        form_right.addRow("Aceleração:", self.hw_combo)
        form_right.addRow("Sufixo do nome:", self.suffix_edit)
        form_right.addRow("", self.metadata_check)
        form_right.addRow("", self.csv_protect_check)
        opts_row.addLayout(form_right, stretch=1)
        cfg_layout.addLayout(opts_row)

        self.output_picker = OutputDirPicker(ctx.default_output_dir)
        cfg_layout.addWidget(self.output_picker)

        action_row = QHBoxLayout()
        action_row.addStretch(1)
        self.convert_btn = QPushButton(ctx.i18n.t("converter.start_batch"))
        self.convert_btn.setObjectName("PrimaryButton")
        self.convert_btn.setMinimumWidth(180)
        action_row.addWidget(self.convert_btn)
        cfg_layout.addLayout(action_row)

        layout.addWidget(cfg_card)

        self.drop_list.files_changed.connect(self._on_files_changed)
        self.target_combo.currentIndexChanged.connect(self._update_rule_warning)
        self.preset_combo.currentIndexChanged.connect(self._on_preset_selected)
        self.manage_presets_btn.clicked.connect(self._open_preset_manager)
        self.convert_btn.clicked.connect(self._start_conversion)

        self.reload_presets()
        self._on_files_changed([])
        if self._mode_manager is not None:
            self._mode_manager.shared_files_changed.connect(self._sync_from_shared_files)

    def refresh_supported_codecs(self) -> None:
        """Atualiza o seletor de codecs exibindo somente encoders realmente validados no FFmpeg."""
        supported = self._ctx.hw_detector.list_supported_video_codecs()
        if not supported:
            return
        prev = str(self.codec_combo.currentData() or "")
        self.codec_combo.blockSignals(True)
        self.codec_combo.clear()
        self.codec_combo.addItem("Automático (compatível)", "")
        for codec in supported:
            self.codec_combo.addItem(codec.upper(), codec)
        idx = self.codec_combo.findData(prev)
        if idx >= 0:
            self.codec_combo.setCurrentIndex(idx)
        self.codec_combo.blockSignals(False)

    def _sync_from_shared_files(self, paths: list[Path]) -> None:
        if paths == self.drop_list.files():
            return
        self.drop_list.blockSignals(True)
        self.drop_list.clear()
        self.drop_list.add_paths(paths)
        self.drop_list.blockSignals(False)
        self._on_files_changed(self.drop_list.files())

    def reload_presets(self) -> None:
        self._presets_by_id.clear()
        self.preset_combo.blockSignals(True)
        self.preset_combo.clear()
        self.preset_combo.addItem("Personalizado (opções manuais)", "")
        for preset in self._ctx.preset_repo.list_all():
            self._presets_by_id[preset.preset_id] = preset
            self.preset_combo.addItem(
                f"[{preset.category.upper()}] {preset.name} → {preset.target_format.upper()}",
                preset.preset_id,
            )
        self.preset_combo.blockSignals(False)

    def apply_preset_by_id(self, preset_id: str) -> None:
        idx = self.preset_combo.findData(preset_id)
        if idx >= 0:
            self.preset_combo.setCurrentIndex(idx)

    def _on_preset_selected(self) -> None:
        pid = str(self.preset_combo.currentData() or "")
        preset = self._presets_by_id.get(pid)
        if preset is None:
            return
        # Ajusta formato destino e parametros visuais conforme o preset
        fmt_idx = self.target_combo.findData(preset.target_format)
        if fmt_idx >= 0:
            self.target_combo.setCurrentIndex(fmt_idx)
        opts = preset.options
        if "crf" in opts:
            self.crf_spin.setValue(int(opts["crf"]))
        if "audio_bitrate_kbps" in opts:
            b_idx = self.audio_bitrate_combo.findData(int(opts["audio_bitrate_kbps"]))
            if b_idx >= 0:
                self.audio_bitrate_combo.setCurrentIndex(b_idx)
        if "quality" in opts:
            self.img_quality_spin.setValue(int(opts["quality"]))
        if "max_height" in opts:
            r_idx = self.resolution_combo.findData(int(opts["max_height"]))
            if r_idx >= 0:
                self.resolution_combo.setCurrentIndex(r_idx)

    def _open_preset_manager(self) -> None:
        dlg = PresetManagerDialog(self._ctx, self)
        dlg.exec()
        self.reload_presets()

    def _on_files_changed(self, files: list[Path]) -> None:
        self.target_combo.blockSignals(True)
        prev_target = str(self.target_combo.currentData() or "")
        self.target_combo.clear()

        if not files:
            self.target_combo.addItem("Adicione arquivos...", "")
            self.convert_btn.setEnabled(False)
            self.rule_warning_label.setVisible(False)
            self.target_combo.blockSignals(False)
            return

        exts = [normalize_ext(p.suffix) for p in files]
        common_targets = self._ctx.registry.get_common_targets(exts)
        if not common_targets:
            self.target_combo.addItem("Sem formato comum compatível", "")
            self.convert_btn.setEnabled(False)
            self.rule_warning_label.setText(
                "Os arquivos selecionados pertencem a famílias incompatíveis entre si. "
                "Converta grupos compatíveis separadamente."
            )
            self.rule_warning_label.setVisible(True)
            self.target_combo.blockSignals(False)
            return

        for target in common_targets:
            self.target_combo.addItem(target.upper(), target)

        restore_idx = self.target_combo.findData(prev_target)
        if restore_idx >= 0:
            self.target_combo.setCurrentIndex(restore_idx)

        self.convert_btn.setEnabled(True)
        self.target_combo.blockSignals(False)
        self._update_rule_warning()
        if self._mode_manager is not None:
            self._mode_manager.update_shared_files(files)

    def _update_rule_warning(self) -> None:
        files = self.drop_list.files()
        target = str(self.target_combo.currentData() or "")
        if not files or not target:
            self.rule_warning_label.setVisible(False)
            return

        src_ext = normalize_ext(files[0].suffix)
        rule = self._ctx.registry.get_rule(src_ext, target)
        if rule is None:
            self.rule_warning_label.setVisible(False)
            return

        parts: list[str] = []
        if rule.required_dependencies:
            missing = [
                dep
                for dep in rule.required_dependencies
                if not self._ctx.dep_manager.get_cached_or_detect(dep).is_available
            ]
            if missing:
                parts.append(
                    f"Dependência obrigatória ausente: {', '.join(missing)} (configure em Configurações > Dependências)."
                )
        if rule.warning:
            parts.append(rule.warning)

        if parts:
            self.rule_warning_label.setText(" • ".join(parts))
            self.rule_warning_label.setVisible(True)
        else:
            self.rule_warning_label.setVisible(False)

    def _build_options(self) -> dict[str, Any]:
        opts: dict[str, Any] = {}
        pid = str(self.preset_combo.currentData() or "")
        if pid in self._presets_by_id:
            opts.update(self._presets_by_id[pid].options)

        max_h = self.resolution_combo.currentData()
        if max_h is not None:
            opts["max_height"] = int(max_h)
        codec = str(self.codec_combo.currentData() or "")
        if codec:
            opts["video_codec"] = codec
        opts["crf"] = self.crf_spin.value()
        fps = str(self.fps_combo.currentData() or "")
        if fps:
            opts["fps"] = fps
        opts["remux"] = self.remux_check.isChecked()
        opts["audio_bitrate_kbps"] = int(self.audio_bitrate_combo.currentData() or 192)
        sr = self.sample_rate_combo.currentData()
        if sr is not None:
            opts["sample_rate"] = int(sr)
        ch = self.channels_combo.currentData()
        if ch is not None:
            opts["channels"] = int(ch)
        opts["quality"] = self.img_quality_spin.value()
        opts["hardware_backend"] = str(self.hw_combo.currentData() or HardwareBackend.AUTO.value)
        opts["allow_cpu_fallback"] = self._ctx.settings.allow_cpu_fallback
        opts["preserve_metadata"] = self.metadata_check.isChecked()
        opts["csv_formula_protection"] = self.csv_protect_check.isChecked()
        suffix_tag = self.suffix_edit.text().strip()
        if suffix_tag:
            opts["suffix_tag"] = suffix_tag
        return opts

    def _start_conversion(self) -> None:
        files = self.drop_list.files()
        target = str(self.target_combo.currentData() or "")
        if not files or not target:
            QMessageBox.warning(self, "Conversão", "Selecione ao menos um arquivo e um formato de destino válido.")
            return

        out_dir = self.output_picker.current_dir()
        opts = self._build_options()
        self._ctx.conversion_service.enqueue_batch(files, out_dir, target, options=opts)
