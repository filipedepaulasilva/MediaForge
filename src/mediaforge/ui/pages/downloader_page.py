"""Pagina 3: MediaForge Downloader — yt-dlp + yt-dlp-ejs + Deno/Node com playlists e formatos reais."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from mediaforge.core.constants import TaskType
from mediaforge.core.errors import MediaForgeError
from mediaforge.models.download import AnalyzedMedia, DownloadRequest
from mediaforge.models.task import TaskItem, TaskResult
from mediaforge.services.app_context import AppContext
from mediaforge.services.task_manager import TaskContext
from mediaforge.ui.mode_manager import InterfaceModeManager
from mediaforge.ui.widgets.output_dir_picker import OutputDirPicker
from mediaforge.ui.widgets.page_header import PageHeader
from mediaforge.utilities.formatters import format_bytes, format_duration
from mediaforge.workers.qt_bridge import run_in_background


class DownloaderPage(QWidget):
    """Interface avancada completa do MediaForge Downloader sem bloquear a UI."""

    def __init__(
        self,
        ctx: AppContext,
        mode_manager: InterfaceModeManager | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._ctx = ctx
        self._mode_manager = mode_manager
        self._analyzed: AnalyzedMedia | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 8)
        layout.setSpacing(10)

        self.header = PageHeader(
            ctx.i18n.t("downloader.title"),
            ctx.i18n.t("downloader.subtitle"),
        )
        layout.addWidget(self.header)

        # Aviso obrigatorio de uso responsavel e direitos autorais
        legal = QLabel(ctx.i18n.t("downloader.legal_notice"))
        legal.setObjectName("WarningBanner")
        legal.setWordWrap(True)
        layout.addWidget(legal)

        # Barra de URL + Analisar
        url_card = QFrame()
        url_card.setObjectName("Card")
        ul = QVBoxLayout(url_card)
        ul.setContentsMargins(14, 12, 14, 12)
        url_row = QHBoxLayout()
        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText(ctx.i18n.t("downloader.url_placeholder"))
        self.analyze_btn = QPushButton(ctx.i18n.t("downloader.analyze"))
        self.analyze_btn.setObjectName("PrimaryButton")
        url_row.addWidget(self.url_edit, stretch=1)
        url_row.addWidget(self.analyze_btn)
        ul.addLayout(url_row)

        self.meta_label = QLabel("Cole uma URL do YouTube ou mídia direta autorizada e clique em Analisar URL.")
        self.meta_label.setObjectName("MutedText")
        self.meta_label.setWordWrap(True)
        ul.addWidget(self.meta_label)
        layout.addWidget(url_card)

        # Painel de playlist (visivel somente quando URL e playlist)
        self.playlist_card = QFrame()
        self.playlist_card.setObjectName("Card")
        self.playlist_card.setVisible(False)
        pl_layout = QVBoxLayout(self.playlist_card)
        pl_layout.setContentsMargins(14, 10, 14, 10)
        pl_top = QHBoxLayout()
        self.playlist_title_label = QLabel("Itens da playlist")
        self.playlist_title_label.setObjectName("SectionTitle")
        pl_top.addWidget(self.playlist_title_label)
        pl_top.addStretch(1)
        sel_all_btn = QPushButton("Selecionar todos")
        sel_none_btn = QPushButton("Desmarcar todos")
        pl_top.addWidget(sel_all_btn)
        pl_top.addWidget(sel_none_btn)
        pl_layout.addLayout(pl_top)

        self.playlist_list = QListWidget()
        self.playlist_list.setMaximumHeight(140)
        pl_layout.addWidget(self.playlist_list)

        pl_opts = QHBoxLayout()
        self.playlist_numbering_check = QCheckBox("Numerar arquivos automaticamente")
        self.playlist_numbering_check.setChecked(True)
        self.playlist_subfolder_check = QCheckBox("Organizar em subpasta da playlist")
        self.playlist_subfolder_check.setChecked(True)
        pl_opts.addWidget(self.playlist_numbering_check)
        pl_opts.addWidget(self.playlist_subfolder_check)
        pl_opts.addStretch(1)
        pl_layout.addLayout(pl_opts)
        layout.addWidget(self.playlist_card)

        sel_all_btn.clicked.connect(lambda: self._set_all_playlist_checked(True))
        sel_none_btn.clicked.connect(lambda: self._set_all_playlist_checked(False))

        # Opcoes de qualidade e formato
        opts_card = QFrame()
        opts_card.setObjectName("Card")
        ol = QVBoxLayout(opts_card)
        ol.setContentsMargins(14, 12, 14, 14)

        form_row = QHBoxLayout()
        left_form = QFormLayout()
        self.mode_combo = QComboBox()
        self.mode_combo.addItem("Vídeo + Áudio", "video")
        self.mode_combo.addItem("Somente Áudio", "audio")

        self.quality_combo = QComboBox()
        self.quality_combo.addItem("Melhor qualidade disponível", None)

        self.stream_combo = QComboBox()
        self.stream_combo.addItem("Automático (melhor stream compatível)", "")

        self.video_container_combo = QComboBox()
        for ext in ("mp4", "mkv", "webm"):
            self.video_container_combo.addItem(ext.upper(), ext)

        self.audio_format_combo = QComboBox()
        for ext in ("mp3", "m4a", "opus", "ogg", "aac", "flac", "wav"):
            self.audio_format_combo.addItem(ext.upper(), ext)

        left_form.addRow("Modo:", self.mode_combo)
        left_form.addRow("Qualidade disponível:", self.quality_combo)
        left_form.addRow("Stream específico:", self.stream_combo)
        left_form.addRow("Formato de vídeo:", self.video_container_combo)
        left_form.addRow("Formato de áudio:", self.audio_format_combo)
        form_row.addLayout(left_form, stretch=1)

        right_form = QFormLayout()
        self.audio_bitrate_combo = QComboBox()
        for kbps in (128, 160, 192, 256, 320):
            self.audio_bitrate_combo.addItem(f"{kbps} kbps", kbps)
        self.audio_bitrate_combo.setCurrentText("192 kbps")

        self.speed_limit_spin = QSpinBox()
        self.speed_limit_spin.setRange(0, 100000)
        self.speed_limit_spin.setValue(ctx.settings.download_speed_limit_kbps)
        self.speed_limit_spin.setSpecialValueText("Sem limite")
        self.speed_limit_spin.setSuffix(" KB/s")

        self.subtitles_check = QCheckBox("Baixar legendas (PT/EN quando disponíveis)")
        self.thumb_check = QCheckBox("Salvar miniatura")
        self.embed_meta_check = QCheckBox("Incorporar metadados")
        self.embed_meta_check.setChecked(True)

        right_form.addRow("Bitrate áudio:", self.audio_bitrate_combo)
        right_form.addRow("Limite de velocidade:", self.speed_limit_spin)
        right_form.addRow("", self.subtitles_check)
        right_form.addRow("", self.thumb_check)
        right_form.addRow("", self.embed_meta_check)
        form_row.addLayout(right_form, stretch=1)
        ol.addLayout(form_row)

        self.output_picker = OutputDirPicker(ctx.default_output_dir)
        ol.addWidget(self.output_picker)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        self.download_btn = QPushButton(ctx.i18n.t("downloader.download"))
        self.download_btn.setObjectName("PrimaryButton")
        self.download_btn.setMinimumWidth(210)
        btn_row.addWidget(self.download_btn)
        ol.addLayout(btn_row)
        layout.addWidget(opts_card)

        self.analyze_btn.clicked.connect(self._analyze_url)
        self.url_edit.returnPressed.connect(self._analyze_url)
        self.url_edit.textChanged.connect(self._on_url_changed)
        self.mode_combo.currentIndexChanged.connect(self._sync_mode_fields)
        self.download_btn.clicked.connect(self._enqueue_download)
        self._sync_mode_fields()
        if self._mode_manager is not None:
            self._mode_manager.shared_url_changed.connect(self._sync_from_shared_url)

    def _on_url_changed(self, text: str) -> None:
        if self._mode_manager is not None:
            self._mode_manager.update_shared_download_state(text)

    def _sync_from_shared_url(self, url: str) -> None:
        if self.url_edit.text().strip() != url:
            self.url_edit.blockSignals(True)
            self.url_edit.setText(url)
            self.url_edit.blockSignals(False)
        if self._mode_manager is not None:
            media = self._mode_manager.shared_analyzed_media
            if media is not None and media.url == url:
                self._analyzed = media
                self._render_analyzed(media)

    def _sync_mode_fields(self) -> None:
        is_video = self.mode_combo.currentData() == "video"
        self.quality_combo.setEnabled(is_video)
        self.video_container_combo.setEnabled(is_video)
        self.audio_format_combo.setEnabled(not is_video)
        self.audio_bitrate_combo.setEnabled(not is_video)

    def _set_all_playlist_checked(self, checked: bool) -> None:
        state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        for i in range(self.playlist_list.count()):
            item = self.playlist_list.item(i)
            if item is not None:
                item.setCheckState(state)

    def _analyze_url(self) -> None:
        url = self.url_edit.text().strip()
        if not url:
            QMessageBox.warning(self, "Downloader", "Informe uma URL para analisar.")
            return

        self.analyze_btn.setEnabled(False)
        self.meta_label.setText("Analisando URL em segundo plano...")

        def _on_ok(media: AnalyzedMedia) -> None:
            self._analyzed = media
            if self._mode_manager is not None:
                self._mode_manager.update_shared_download_state(url, media)
            self._render_analyzed(media)

        def _on_err(exc: Exception) -> None:
            msg = exc.user_message if isinstance(exc, MediaForgeError) else str(exc)
            self.meta_label.setText(f"Erro na análise: {msg}")
            QMessageBox.warning(self, "Não foi possível analisar a URL", msg)

        run_in_background(
            lambda: self._ctx.downloader_engine.analyze_url(url),
            on_success=_on_ok,
            on_error=_on_err,
            on_finished=lambda: self.analyze_btn.setEnabled(True),
        )

    def _render_analyzed(self, media: AnalyzedMedia) -> None:
        if media.is_playlist:
            self.meta_label.setText(
                f"Playlist: {media.title}  •  {len(media.playlist_entries)} vídeo(s)  •  Fonte: {media.extractor}"
            )
            self.playlist_card.setVisible(True)
            self.playlist_title_label.setText(f"Playlist ({len(media.playlist_entries)} itens)")
            self.playlist_list.clear()
            for entry in media.playlist_entries:
                dur = format_duration(entry.duration_seconds)
                item = QListWidgetItem(f"{entry.index:03d}. {entry.title} ({dur})")
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Checked)
                item.setData(Qt.ItemDataRole.UserRole, entry.index)
                self.playlist_list.addItem(item)
        else:
            self.playlist_card.setVisible(False)
            dur = format_duration(media.duration_seconds)
            res_list = ", ".join(f"{h}p" for h in media.available_heights) or "original"
            sub_count = len(media.subtitles)
            self.meta_label.setText(
                f"Título: {media.title}  •  Canal: {media.uploader or '—'}  •  "
                f"Duração: {dur}  •  Resoluções reais: {res_list}  •  Legendas: {sub_count}"
            )

        # Popula APENAS as qualidades realmente disponiveis (nunca oferece resolucao inexistente)
        self.quality_combo.clear()
        self.quality_combo.addItem("Melhor qualidade disponível", None)
        for h in media.available_heights:
            matching = [f for f in media.formats if f.height == h and f.has_video]
            est_size = next((f.estimated_size_bytes for f in matching if f.estimated_size_bytes), None)
            size_hint = f" (~{format_bytes(est_size)})" if est_size else ""
            self.quality_combo.addItem(f"{h}p{size_hint}", h)

        # Popula streams tecnicos reais (codec + fps + tamanho) para selecao avancada opcional
        self.stream_combo.clear()
        self.stream_combo.addItem("Automático (melhor stream compatível)", "")
        for fmt in media.formats[:40]:
            fps_s = f" {fmt.fps:.0f}fps" if fmt.fps else ""
            sz_s = f" • {format_bytes(fmt.estimated_size_bytes)}" if fmt.estimated_size_bytes else ""
            label = f"[{fmt.format_id}] {fmt.ext.upper()} {fmt.resolution}{fps_s} (v:{fmt.vcodec} / a:{fmt.acodec}){sz_s}"
            self.stream_combo.addItem(label, fmt.format_id)

    def _enqueue_download(self) -> None:
        url = self.url_edit.text().strip()
        if not url:
            QMessageBox.warning(self, "Downloader", "Informe a URL de mídia autorizada.")
            return

        selected_indices: list[int] | None = None
        if self._analyzed and self._analyzed.is_playlist:
            selected_indices = []
            for i in range(self.playlist_list.count()):
                item = self.playlist_list.item(i)
                if item is not None and item.checkState() == Qt.CheckState.Checked:
                    selected_indices.append(int(item.data(Qt.ItemDataRole.UserRole)))
            if not selected_indices:
                QMessageBox.warning(self, "Playlist", "Selecione ao menos um item da playlist.")
                return

        mode = str(self.mode_combo.currentData() or "video")
        req = DownloadRequest(
            url=url,
            output_dir=self.output_picker.current_dir(),
            mode=mode,
            max_height=self.quality_combo.currentData(),
            format_id=str(self.stream_combo.currentData() or ""),
            video_container=str(self.video_container_combo.currentData() or "mp4"),
            audio_format=str(self.audio_format_combo.currentData() or "mp3"),
            audio_bitrate_kbps=int(self.audio_bitrate_combo.currentData() or 192),
            download_subtitles=self.subtitles_check.isChecked(),
            download_thumbnail=self.thumb_check.isChecked(),
            embed_metadata=self.embed_meta_check.isChecked(),
            speed_limit_kbps=self.speed_limit_spin.value(),
            selected_playlist_indices=selected_indices,
            playlist_subfolder=self.playlist_subfolder_check.isChecked(),
            playlist_numbering=self.playlist_numbering_check.isChecked(),
            title_hint=self._analyzed.title if self._analyzed else "",
        )

        title = (
            f"Download: {self._analyzed.title[:60]}"
            if self._analyzed and self._analyzed.title
            else f"Download ({mode.upper()})"
        )
        task = TaskItem(
            title=title,
            task_type=TaskType.DOWNLOAD,
            source_url=url,
            output_dir=req.output_dir,
            target_format=req.video_container if mode == "video" else req.audio_format,
        )

        def _runner(_item: TaskItem, ctx: TaskContext) -> TaskResult:
            return self._ctx.downloader_engine.download(req, ctx)

        self._ctx.task_manager.submit(task, _runner)
