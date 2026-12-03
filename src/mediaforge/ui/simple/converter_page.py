"""Conversor Simples (3 passos): 1. Escolher arquivos -> 2. Escolher formato -> 3. Converter."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QDragEnterEvent, QDragLeaveEvent, QDropEvent
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from mediaforge.core.constants import SimpleQualityPreset
from mediaforge.core.format_registry import normalize_ext
from mediaforge.services.app_context import AppContext
from mediaforge.ui.mode_manager import InterfaceModeManager, resolve_simple_conversion_options
from mediaforge.ui.widgets.output_dir_picker import OutputDirPicker
from mediaforge.utilities.formatters import format_bytes


class _SimpleDropArea(QFrame):
    """Area limpa de arrastar e soltar ou clicar para selecionar arquivos."""

    def __init__(
        self,
        hint: str,
        *,
        on_files_dropped: Callable[[list[Path]], object],
        on_browse_clicked: Callable[[], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._on_files_dropped = on_files_dropped
        self._on_browse_clicked = on_browse_clicked
        self.setObjectName("DropZone")
        self.setAcceptDrops(True)
        self.setMinimumHeight(112)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(6)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.hint_label = QLabel(hint)
        self.hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hint_label.setStyleSheet("font-size: 15px; font-weight: 600;")

        self.sub_label = QLabel("Vídeos, áudios, imagens, documentos, planilhas, apresentações, legendas ou compactados")
        self.sub_label.setObjectName("MutedText")
        self.sub_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sub_label.setWordWrap(True)

        self.choose_btn = QPushButton("Escolher arquivos")
        self.choose_btn.setMaximumWidth(180)
        self.choose_btn.clicked.connect(self._on_browse_clicked)

        lay.addWidget(self.hint_label)
        lay.addWidget(self.sub_label)
        lay.addWidget(self.choose_btn, alignment=Qt.AlignmentFlag.AlignCenter)

    def mousePressEvent(self, event: object) -> None:
        self._on_browse_clicked()

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.setProperty("dragActive", True)
            self.style().unpolish(self)
            self.style().polish(self)

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        self.setProperty("dragActive", False)
        self.style().unpolish(self)
        self.style().polish(self)

    def dropEvent(self, event: QDropEvent) -> None:
        self.setProperty("dragActive", False)
        self.style().unpolish(self)
        self.style().polish(self)
        paths = [Path(u.toLocalFile()) for u in event.mimeData().urls() if u.isLocalFile()]
        if paths:
            self._on_files_dropped(paths)


class SimpleConverterPage(QWidget):
    """Fluxo em 3 passos com deteccao automatica de categoria e padroes inteligentes."""

    def __init__(
        self,
        ctx: AppContext,
        mode_manager: InterfaceModeManager,
        *,
        on_back: Callable[[], None],
        on_open_components: Callable[[], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._ctx = ctx
        self._mode_manager = mode_manager
        self._on_back = on_back
        self._on_open_components = on_open_components
        self._files: list[Path] = []
        self._target_combos: dict[Path, QComboBox] = {}

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 12, 20, 10)
        outer.setSpacing(12)

        # Cabecalho compacto
        top_bar = QHBoxLayout()
        self.back_btn = QPushButton(ctx.i18n.t("simple.back"))
        self.back_btn.setObjectName("SubtleLinkButton")
        self.back_btn.clicked.connect(self._on_back)
        self.title_label = QLabel(ctx.i18n.t("simple.converter.title"))
        self.title_label.setObjectName("PageTitle")
        top_bar.addWidget(self.back_btn)
        top_bar.addSpacing(10)
        top_bar.addWidget(self.title_label)
        top_bar.addStretch(1)
        self.clear_btn = QPushButton("Limpar")
        self.clear_btn.setVisible(False)
        self.clear_btn.clicked.connect(self.clear_files)
        top_bar.addWidget(self.clear_btn)
        outer.addLayout(top_bar)

        # Zona de arrastar e soltar
        self.drop_area = _SimpleDropArea(
            ctx.i18n.t("simple.converter.drop"),
            on_files_dropped=self.add_files,
            on_browse_clicked=self._browse_files,
        )
        self.drop_area.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        outer.addWidget(self.drop_area)

        # Barra de formato comum (visivel apenas para multiplos arquivos compativeis)
        self.batch_bar = QFrame()
        self.batch_bar.setObjectName("Card")
        self.batch_bar.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.batch_bar.setVisible(False)
        bbl = QHBoxLayout(self.batch_bar)
        bbl.setContentsMargins(14, 8, 14, 8)
        self.apply_all_label = QLabel(ctx.i18n.t("simple.converter.apply_all"))
        self.common_target_combo = QComboBox()
        self.common_target_combo.setMinimumWidth(140)
        self.apply_all_btn = QPushButton("Aplicar")
        self.apply_all_btn.clicked.connect(self._apply_common_format)
        bbl.addWidget(self.apply_all_label)
        bbl.addWidget(self.common_target_combo)
        bbl.addWidget(self.apply_all_btn)
        bbl.addStretch(1)
        outer.addWidget(self.batch_bar)

        # Lista limpa de arquivos selecionados
        self.list_scroll = QScrollArea()
        self.list_scroll.setWidgetResizable(True)
        self.list_scroll.setVisible(False)
        self._rows_container = QWidget()
        self._rows_layout = QVBoxLayout(self._rows_container)
        self._rows_layout.setContentsMargins(0, 0, 0, 0)
        self._rows_layout.setSpacing(8)
        self._rows_layout.addStretch(1)
        self.list_scroll.setWidget(self._rows_container)
        outer.addWidget(self.list_scroll, stretch=1)

        # Aviso contextual (perda relevante ou componente opcional)
        self.notice_frame = QFrame()
        self.notice_frame.setVisible(False)
        nfl = QHBoxLayout(self.notice_frame)
        nfl.setContentsMargins(0, 0, 0, 0)
        nfl.setSpacing(8)
        self.notice_label = QLabel("")
        self.notice_label.setObjectName("WarningBanner")
        self.notice_label.setWordWrap(True)
        self.config_comp_btn = QPushButton(ctx.i18n.t("simple.tools.configure_component"))
        self.config_comp_btn.setVisible(False)
        if self._on_open_components is not None:
            self.config_comp_btn.clicked.connect(self._on_open_components)
        nfl.addWidget(self.notice_label, stretch=1)
        nfl.addWidget(self.config_comp_btn)
        outer.addWidget(self.notice_frame)

        # Controles inferiores essenciais: Qualidade (so quando aplicavel) + Pasta de destino + Converter agora
        bottom_card = QFrame()
        bottom_card.setObjectName("Card")
        bottom_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        bottom_card.setMinimumHeight(104)
        bcl = QVBoxLayout(bottom_card)
        bcl.setContentsMargins(14, 12, 14, 12)
        bcl.setSpacing(10)

        self.quality_row_widget = QWidget()
        qrl = QHBoxLayout(self.quality_row_widget)
        qrl.setContentsMargins(0, 0, 0, 0)
        self.quality_label = QLabel(ctx.i18n.t("simple.converter.quality"))
        self.quality_combo = QComboBox()
        self.quality_combo.addItem(ctx.i18n.t("simple.quality.high"), SimpleQualityPreset.HIGH.value)
        self.quality_combo.addItem(ctx.i18n.t("simple.quality.balanced"), SimpleQualityPreset.BALANCED.value)
        self.quality_combo.addItem(ctx.i18n.t("simple.quality.smaller"), SimpleQualityPreset.SMALLER.value)
        q_idx = self.quality_combo.findData(ctx.settings.simple_quality)
        self.quality_combo.setCurrentIndex(q_idx if q_idx >= 0 else 1)
        qrl.addWidget(self.quality_label)
        qrl.addWidget(self.quality_combo)
        qrl.addStretch(1)
        self.quality_row_widget.setVisible(False)
        bcl.addWidget(self.quality_row_widget)

        dest_action_row = QHBoxLayout()
        self.output_picker = OutputDirPicker(ctx.default_output_dir, label_text=ctx.i18n.t("common.output_dir") + ":")
        dest_action_row.addWidget(self.output_picker, stretch=1)
        dest_action_row.addSpacing(12)
        self.convert_btn = QPushButton(ctx.i18n.t("simple.converter.convert_now"))
        self.convert_btn.setObjectName("PrimaryButton")
        self.convert_btn.setMinimumHeight(42)
        self.convert_btn.setMinimumWidth(190)
        self.convert_btn.setEnabled(False)
        self.convert_btn.clicked.connect(self.start_conversion)
        dest_action_row.addWidget(self.convert_btn)
        bcl.addLayout(dest_action_row)

        outer.addWidget(bottom_card)

        self._mode_manager.shared_files_changed.connect(self._on_shared_files_sync)

    def _browse_files(self) -> None:
        selected, _ = QFileDialog.getOpenFileNames(self, "Escolher arquivos para converter")
        if selected:
            self.add_files([Path(s) for s in selected])

    def add_files(self, paths: list[Path]) -> int:
        added = 0
        for raw in paths:
            p = Path(raw)
            if p.is_dir():
                for child in sorted(p.rglob("*")):
                    if child.is_file() and child not in self._files:
                        self._files.append(child)
                        added += 1
            elif p.is_file() and p not in self._files:
                self._files.append(p)
                added += 1
        if added > 0:
            self._rebuild_rows()
            self._mode_manager.update_shared_files(self._files)
        return added

    def set_files(self, paths: list[Path]) -> None:
        self._files = [Path(p) for p in paths if Path(p).is_file()]
        self._rebuild_rows()

    def clear_files(self) -> None:
        self._files.clear()
        self._rebuild_rows()
        self._mode_manager.update_shared_files([])

    def files(self) -> list[Path]:
        return list(self._files)

    def _on_shared_files_sync(self, paths: list[Path]) -> None:
        if paths != self._files:
            self.set_files(paths)

    def _remove_file(self, path: Path) -> None:
        if path in self._files:
            self._files.remove(path)
            self._rebuild_rows()
            self._mode_manager.update_shared_files(self._files)

    def _rebuild_rows(self) -> None:
        # Salva selecoes previas por arquivo
        prev_targets = {
            p: str(cb.currentData() or "")
            for p, cb in self._target_combos.items()
        }
        self._target_combos.clear()

        while self._rows_layout.count() > 1:
            item = self._rows_layout.takeAt(0)
            if item is not None and item.widget() is not None:
                w = item.widget()
                assert w is not None
                w.deleteLater()

        has_files = bool(self._files)
        self.list_scroll.setVisible(has_files)
        self.clear_btn.setVisible(has_files)
        self.drop_area.sub_label.setVisible(not has_files)
        self.drop_area.setMinimumHeight(88 if has_files else 156)
        self.drop_area.setMaximumHeight(96 if has_files else 185)

        avail_deps = self._ctx.dep_manager.available_keys()
        any_valid_target = False

        for fpath in self._files:
            row_frame = QFrame()
            row_frame.setObjectName("SimpleFileRow")
            rl = QHBoxLayout(row_frame)
            rl.setContentsMargins(14, 10, 12, 10)
            rl.setSpacing(10)

            ext = normalize_ext(fpath.suffix)
            size_txt = format_bytes(fpath.stat().st_size) if fpath.is_file() else ""
            info_col = QVBoxLayout()
            info_col.setSpacing(2)
            name_lbl = QLabel(fpath.name)
            name_lbl.setStyleSheet("font-weight: 600; font-size: 13px;")
            meta_lbl = QLabel(f"{ext.upper() or 'ARQUIVO'}  •  {size_txt}")
            meta_lbl.setObjectName("MutedText")
            info_col.addWidget(name_lbl)
            info_col.addWidget(meta_lbl)
            rl.addLayout(info_col, stretch=1)

            arrow = QLabel("→")
            arrow.setStyleSheet("font-size: 16px; font-weight: 700;")
            rl.addWidget(arrow)

            combo = QComboBox()
            combo.setMinimumWidth(120)
            rules = self._ctx.registry.get_targets_for(ext, available_dependencies=avail_deps)
            # Evita sugerir o mesmo formato como primeira opcao se houver alternativas
            preferred_order = self._preferred_targets_for(ext)
            sorted_rules = sorted(
                rules,
                key=lambda r: (
                    0 if r.target in preferred_order else (2 if r.target == ext else 1),
                    preferred_order.index(r.target) if r.target in preferred_order else 999,
                    r.target,
                ),
            )
            for rule in sorted_rules:
                combo.addItem(rule.target.upper(), rule.target)

            if combo.count() > 0:
                any_valid_target = True
                prev = prev_targets.get(fpath, "")
                if prev:
                    idx = combo.findData(prev)
                    if idx >= 0:
                        combo.setCurrentIndex(idx)
            else:
                combo.addItem("Indisponível", "")
                combo.setEnabled(False)

            combo.currentIndexChanged.connect(self._refresh_contextual_controls)
            self._target_combos[fpath] = combo
            rl.addWidget(combo)

            rem_btn = QPushButton("✕")
            rem_btn.setObjectName("IconButton")
            rem_btn.setToolTip("Remover arquivo")
            rem_btn.setFixedWidth(34)
            rem_btn.clicked.connect(lambda _=False, p=fpath: self._remove_file(p))
            rl.addWidget(rem_btn)

            self._rows_layout.insertWidget(self._rows_layout.count() - 1, row_frame)

        # Barra de formato comum para varios arquivos
        if len(self._files) >= 2:
            exts = [normalize_ext(p.suffix) for p in self._files]
            common = self._ctx.registry.get_common_targets(exts, available_dependencies=avail_deps)
            self.common_target_combo.clear()
            for fmt in common:
                self.common_target_combo.addItem(fmt.upper(), fmt)
            self.batch_bar.setVisible(bool(common))
        else:
            self.batch_bar.setVisible(False)

        self.convert_btn.setEnabled(has_files and any_valid_target)
        self._refresh_contextual_controls()

    @staticmethod
    def _preferred_targets_for(src_ext: str) -> list[str]:
        prefs = {
            "mov": ["mp4", "mkv", "webm", "mp3"],
            "avi": ["mp4", "mkv", "webm", "mp3"],
            "mkv": ["mp4", "mov", "webm", "mp3"],
            "webm": ["mp4", "mkv", "mp3"],
            "mp4": ["mp3", "mkv", "webm", "mov"],
            "wav": ["mp3", "m4a", "flac", "ogg"],
            "flac": ["mp3", "wav", "m4a"],
            "mp3": ["wav", "m4a", "ogg", "flac"],
            "png": ["jpg", "webp", "pdf", "ico"],
            "jpg": ["png", "webp", "pdf"],
            "jpeg": ["png", "webp", "pdf"],
            "webp": ["png", "jpg", "pdf"],
            "docx": ["pdf", "txt", "html"],
            "pdf": ["docx", "txt", "png", "jpg"],
            "xlsx": ["csv", "pdf", "json"],
            "csv": ["xlsx", "pdf", "json"],
            "pptx": ["pdf", "png", "txt"],
            "srt": ["vtt", "ass"],
        }
        return prefs.get(src_ext, [])

    def _apply_common_format(self) -> None:
        fmt = str(self.common_target_combo.currentData() or "")
        if not fmt:
            return
        for combo in self._target_combos.values():
            idx = combo.findData(fmt)
            if idx >= 0:
                combo.setCurrentIndex(idx)
        self._refresh_contextual_controls()

    def _refresh_contextual_controls(self) -> None:
        if not self._files:
            self.quality_row_widget.setVisible(False)
            self.notice_frame.setVisible(False)
            return

        selected_targets = [str(cb.currentData() or "") for cb in self._target_combos.values()]
        show_quality = any(
            self._ctx.registry.is_quality_adjustable(t) for t in selected_targets if t
        )
        self.quality_row_widget.setVisible(show_quality)

        notices: list[str] = []
        needs_optional_component = False
        for fpath, cb in self._target_combos.items():
            src_ext = normalize_ext(fpath.suffix)
            dst_ext = str(cb.currentData() or "")
            if not dst_ext:
                all_rules = self._ctx.registry.get_targets_for(src_ext)
                if all_rules:
                    needs_optional_component = True
                    notices.append(self._ctx.i18n.t("simple.tools.missing_component"))
                else:
                    notices.append(f"O formato '.{src_ext.upper()}' não é suportado para conversão.")
                continue
            rule = self._ctx.registry.get_rule(src_ext, dst_ext)
            if (
                rule
                and rule.warning
                and (
                    "transpar" in rule.warning.lower()
                    or "aproximada" in rule.warning.lower()
                    or "animações" in rule.warning.lower()
                    or "fórmulas" in rule.warning.lower()
                )
                and rule.warning not in notices
            ):
                notices.append(rule.warning)

        if notices:
            self.notice_label.setText(" • ".join(notices[:2]))
            self.config_comp_btn.setVisible(needs_optional_component)
            self.notice_frame.setVisible(True)
        else:
            self.notice_frame.setVisible(False)

    def start_conversion(self) -> None:
        if not self._files:
            QMessageBox.warning(self, "Converter arquivos", "Escolha ao menos um arquivo para converter.")
            return

        out_dir = self.output_picker.current_dir()
        quality = str(self.quality_combo.currentData() or SimpleQualityPreset.BALANCED.value)
        enqueued = 0
        for fpath in self._files:
            combo = self._target_combos.get(fpath)
            dst = str(combo.currentData() or "") if combo is not None else ""
            if not dst:
                continue
            opts = resolve_simple_conversion_options(dst, quality, self._ctx.settings)
            self._ctx.conversion_service.enqueue_conversion(fpath, out_dir, dst, options=opts)
            enqueued += 1

        if enqueued == 0:
            QMessageBox.warning(
                self,
                "Converter arquivos",
                "Nenhum dos arquivos selecionados possui formato de destino disponível no momento.",
            )

    def retranslate(self) -> None:
        i18n = self._ctx.i18n
        self.back_btn.setText(i18n.t("simple.back"))
        self.title_label.setText(i18n.t("simple.converter.title"))
        self.drop_area.hint_label.setText(i18n.t("simple.converter.drop"))
        self.apply_all_label.setText(i18n.t("simple.converter.apply_all"))
        self.quality_label.setText(i18n.t("simple.converter.quality"))
        self.convert_btn.setText(i18n.t("simple.converter.convert_now"))
        self.config_comp_btn.setText(i18n.t("simple.tools.configure_component"))
