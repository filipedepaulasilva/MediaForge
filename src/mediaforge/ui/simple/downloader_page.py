"""Downloader Simples (3 passos): 1. Colar link -> 2. Escolher Video ou Audio -> 3. Baixar agora."""

from __future__ import annotations

from collections.abc import Callable

import requests
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from mediaforge.core.constants import TaskType
from mediaforge.core.errors import MediaForgeError
from mediaforge.downloader.url_policy import validate_download_url
from mediaforge.models.download import AnalyzedMedia, DownloadRequest
from mediaforge.models.task import TaskItem, TaskResult
from mediaforge.services.app_context import AppContext
from mediaforge.services.task_manager import TaskContext
from mediaforge.ui.mode_manager import InterfaceModeManager
from mediaforge.ui.widgets.output_dir_picker import OutputDirPicker
from mediaforge.utilities.formatters import format_duration
from mediaforge.workers.qt_bridge import run_in_background


class SimpleDownloaderPage(QWidget):
    """Interface limpa de download sem jargao tecnico (sem IDs de stream ou codecs)."""

    def __init__(
        self,
        ctx: AppContext,
        mode_manager: InterfaceModeManager,
        *,
        on_back: Callable[[], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._ctx = ctx
        self._mode_manager = mode_manager
        self._on_back = on_back
        self._analyzed: AnalyzedMedia | None = None
        self._last_analyzed_url: str = ""
        self._analyzing = False

        # Debounce para analisar automaticamente URL valida colada (nunca baixa automaticamente)
        self._auto_analyze_timer = QTimer(self)
        self._auto_analyze_timer.setSingleShot(True)
        self._auto_analyze_timer.setInterval(450)
        self._auto_analyze_timer.timeout.connect(self._auto_analyze_if_valid)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 12, 20, 10)
        outer.setSpacing(12)

        top = QHBoxLayout()
        self.back_btn = QPushButton(ctx.i18n.t("simple.back"))
        self.back_btn.setObjectName("SubtleLinkButton")
        self.back_btn.clicked.connect(self._on_back)
        self.title_label = QLabel(ctx.i18n.t("simple.downloader.title"))
        self.title_label.setObjectName("PageTitle")
        top.addWidget(self.back_btn)
        top.addSpacing(10)
        top.addWidget(self.title_label)
        top.addStretch(1)
        outer.addLayout(top)

        # Cartao principal centralizado e limpo
        main_card = QFrame()
        main_card.setObjectName("Card")
        ml = QVBoxLayout(main_card)
        ml.setContentsMargins(18, 16, 18, 16)
        ml.setSpacing(14)

        # Passo 1: Link
        url_row = QHBoxLayout()
        url_row.setSpacing(8)
        self.url_edit = QLineEdit()
        self.url_edit.setMinimumHeight(40)
        self.url_edit.setPlaceholderText(ctx.i18n.t("simple.downloader.placeholder"))
        self.check_btn = QPushButton("Verificar")
        self.check_btn.setMinimumHeight(40)
        url_row.addWidget(self.url_edit, stretch=1)
        url_row.addWidget(self.check_btn)
        ml.addLayout(url_row)

        self.status_label = QLabel("Cole um link autorizado (como YouTube) para carregar as opções.")
        self.status_label.setObjectName("MutedText")
        self.status_label.setWordWrap(True)
        ml.addWidget(self.status_label)

        # Previa da midia (miniatura + titulo + duracao)
        self.preview_card = QFrame()
        self.preview_card.setObjectName("SimpleFileRow")
        self.preview_card.setVisible(False)
        pvl = QHBoxLayout(self.preview_card)
        pvl.setContentsMargins(12, 10, 12, 10)
        pvl.setSpacing(14)

        self.thumb_label = QLabel("▶")
        self.thumb_label.setFixedSize(128, 72)
        self.thumb_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumb_label.setStyleSheet(
            "background-color: rgba(120,140,170,0.16); border-radius: 8px; font-size: 24px;"
        )
        pvl.addWidget(self.thumb_label)

        pv_info = QVBoxLayout()
        pv_info.setSpacing(4)
        self.media_title_label = QLabel("")
        self.media_title_label.setStyleSheet("font-size: 15px; font-weight: 700;")
        self.media_title_label.setWordWrap(True)
        self.media_meta_label = QLabel("")
        self.media_meta_label.setObjectName("MutedText")
        pv_info.addWidget(self.media_title_label)
        pv_info.addWidget(self.media_meta_label)
        pv_info.addStretch(1)
        pvl.addLayout(pv_info, stretch=1)
        ml.addWidget(self.preview_card)

        # Playlist simples (somente se link for playlist)
        self.playlist_box = QFrame()
        self.playlist_box.setVisible(False)
        pll = QVBoxLayout(self.playlist_box)
        pll.setContentsMargins(0, 0, 0, 0)
        pll.setSpacing(6)
        pl_head = QHBoxLayout()
        self.playlist_label = QLabel("Escolha os vídeos da playlist:")
        self.playlist_label.setStyleSheet("font-weight: 600;")
        sel_all_btn = QPushButton("Todos")
        sel_none_btn = QPushButton("Nenhum")
        pl_head.addWidget(self.playlist_label)
        pl_head.addStretch(1)
        pl_head.addWidget(sel_all_btn)
        pl_head.addWidget(sel_none_btn)
        pll.addLayout(pl_head)
        self.playlist_list = QListWidget()
        self.playlist_list.setMaximumHeight(130)
        pll.addWidget(self.playlist_list)
        ml.addWidget(self.playlist_box)

        sel_all_btn.clicked.connect(lambda: self._set_playlist_checked(True))
        sel_none_btn.clicked.connect(lambda: self._set_playlist_checked(False))

        # Passo 2: Video MP4 ou Audio MP3
        mode_row = QHBoxLayout()
        mode_row.setSpacing(12)
        self.video_chip = QPushButton(f"🎬  {ctx.i18n.t('simple.downloader.video_mp4')}")
        self.video_chip.setObjectName("ToggleChip")
        self.video_chip.setCheckable(True)
        self.video_chip.setChecked(True)
        self.video_chip.setCursor(Qt.CursorShape.PointingHandCursor)

        self.audio_chip = QPushButton(f"🎵  {ctx.i18n.t('simple.downloader.audio_mp3')}")
        self.audio_chip.setObjectName("ToggleChip")
        self.audio_chip.setCheckable(True)
        self.audio_chip.setCursor(Qt.CursorShape.PointingHandCursor)

        mode_row.addWidget(self.video_chip, stretch=1)
        mode_row.addWidget(self.audio_chip, stretch=1)
        ml.addLayout(mode_row)

        # Qualidade simples + formato compativel
        choice_row = QHBoxLayout()
        choice_row.setSpacing(12)
        self.quality_label = QLabel(ctx.i18n.t("simple.downloader.quality"))
        self.quality_combo = QComboBox()
        self.quality_combo.setMinimumWidth(180)
        self.quality_combo.addItem(ctx.i18n.t("simple.downloader.best"), None)

        self.format_label = QLabel(ctx.i18n.t("simple.downloader.other_format"))
        self.format_combo = QComboBox()
        self.format_combo.setMinimumWidth(110)

        choice_row.addWidget(self.quality_label)
        choice_row.addWidget(self.quality_combo)
        choice_row.addSpacing(12)
        choice_row.addWidget(self.format_label)
        choice_row.addWidget(self.format_combo)
        choice_row.addStretch(1)
        ml.addLayout(choice_row)

        # Passo 3: Pasta de destino + Baixar agora
        dest_row = QHBoxLayout()
        self.output_picker = OutputDirPicker(ctx.default_output_dir, label_text=ctx.i18n.t("common.output_dir") + ":")
        self.download_btn = QPushButton(ctx.i18n.t("simple.downloader.download_now"))
        self.download_btn.setObjectName("PrimaryButton")
        self.download_btn.setMinimumHeight(42)
        self.download_btn.setMinimumWidth(180)
        dest_row.addWidget(self.output_picker, stretch=1)
        dest_row.addSpacing(12)
        dest_row.addWidget(self.download_btn)
        ml.addLayout(dest_row)

        # Aviso curto e claro de uso autorizado
        legal_short = QLabel(
            "Baixe apenas conteúdos próprios, de domínio público ou com autorização. "
            "O MediaForge não remove proteções DRM."
        )
        legal_short.setObjectName("MutedText")
        legal_short.setWordWrap(True)
        ml.addWidget(legal_short)

        outer.addWidget(main_card)
        outer.addStretch(1)

        self.video_chip.clicked.connect(lambda: self._select_kind("video"))
        self.audio_chip.clicked.connect(lambda: self._select_kind("audio"))
        self.url_edit.textChanged.connect(self._on_url_text_changed)
        self.url_edit.returnPressed.connect(self.analyze_url)
        self.check_btn.clicked.connect(self.analyze_url)
        self.download_btn.clicked.connect(self.start_download)
        self._mode_manager.shared_url_changed.connect(self._on_shared_url_sync)

        self._select_kind("video")

    def _select_kind(self, kind: str) -> None:
        is_video = kind == "video"
        self.video_chip.setChecked(is_video)
        self.audio_chip.setChecked(not is_video)
        self.quality_label.setVisible(is_video)
        self.quality_combo.setVisible(is_video)
        self.format_combo.clear()
        if is_video:
            for ext in ("mp4", "mkv", "webm"):
                self.format_combo.addItem(ext.upper(), ext)
        else:
            for ext in ("mp3", "m4a", "wav", "flac"):
                self.format_combo.addItem(ext.upper(), ext)

    def _on_url_text_changed(self, text: str) -> None:
        clean = text.strip()
        self._mode_manager.update_shared_download_state(clean)
        if not clean:
            self._auto_analyze_timer.stop()
            self.preview_card.setVisible(False)
            self.playlist_box.setVisible(False)
            self._analyzed = None
            return
        if clean != self._last_analyzed_url:
            self._auto_analyze_timer.start()

    def _on_shared_url_sync(self, url: str) -> None:
        if self.url_edit.text().strip() != url:
            self.url_edit.blockSignals(True)
            self.url_edit.setText(url)
            self.url_edit.blockSignals(False)
        shared_media = self._mode_manager.shared_analyzed_media
        if shared_media is not None and shared_media.url == url:
            self._analyzed = shared_media
            self._last_analyzed_url = url
            self._render_media(shared_media)

    def _auto_analyze_if_valid(self) -> None:
        url = self.url_edit.text().strip()
        if not url or url == self._last_analyzed_url or self._analyzing:
            return
        try:
            validate_download_url(url, allow_localhost=False)
        except MediaForgeError:
            return
        self.analyze_url(silent_errors=True)

    def analyze_url(self, *, silent_errors: bool = False) -> None:
        url = self.url_edit.text().strip()
        if not url:
            if not silent_errors:
                QMessageBox.warning(self, "Baixar vídeos e áudios", "Cole um link para continuar.")
            return
        self._analyzing = True
        self._last_analyzed_url = url
        self.check_btn.setEnabled(False)
        self.status_label.setText(self._ctx.i18n.t("simple.downloader.analyzing"))

        def _on_ok(media: AnalyzedMedia) -> None:
            self._analyzed = media
            self._mode_manager.update_shared_download_state(url, media)
            self._render_media(media)

        def _on_err(exc: Exception) -> None:
            msg = exc.user_message if isinstance(exc, MediaForgeError) else "Não foi possível ler este link."
            self.status_label.setText(msg)
            self.preview_card.setVisible(False)
            self.playlist_box.setVisible(False)
            if not silent_errors:
                QMessageBox.warning(self, "Link indisponível", msg)

        def _on_done() -> None:
            self._analyzing = False
            self.check_btn.setEnabled(True)

        run_in_background(
            lambda: self._ctx.downloader_engine.analyze_url(url),
            on_success=_on_ok,
            on_error=_on_err,
            on_finished=_on_done,
        )

    def _render_media(self, media: AnalyzedMedia) -> None:
        self.preview_card.setVisible(True)
        self.media_title_label.setText(media.title)
        if media.is_playlist:
            count = len(media.playlist_entries)
            self.media_meta_label.setText(f"Playlist com {count} vídeo(s)")
            self.status_label.setText("Playlist pronta. Selecione os vídeos desejados e clique em Baixar agora.")
            self.playlist_box.setVisible(True)
            self.playlist_list.clear()
            for entry in media.playlist_entries:
                dur = format_duration(entry.duration_seconds)
                item = QListWidgetItem(f"{entry.index}. {entry.title} ({dur})")
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Checked)
                item.setData(Qt.ItemDataRole.UserRole, entry.index)
                self.playlist_list.addItem(item)
        else:
            dur = format_duration(media.duration_seconds)
            self.media_meta_label.setText(f"Duração: {dur}")
            self.status_label.setText("Pronto para baixar.")
            self.playlist_box.setVisible(False)

        # Popula somente resolucoes realmente disponiveis (sem IDs/codecs)
        self.quality_combo.clear()
        self.quality_combo.addItem(self._ctx.i18n.t("simple.downloader.best"), None)
        for h in media.available_heights:
            label = f"{h}p (Full HD)" if h == 1080 else f"{h}p (HD)" if h == 720 else f"{h}p (4K)" if h == 2160 else f"{h}p"
            self.quality_combo.addItem(label, h)

        if media.thumbnail_url and media.thumbnail_url.startswith("https://"):
            self._load_thumbnail_async(media.thumbnail_url)
        else:
            self.thumb_label.setPixmap(QPixmap())
            self.thumb_label.setText("▶")

    def _load_thumbnail_async(self, thumb_url: str) -> None:
        def _fetch() -> bytes:
            resp = requests.get(thumb_url, timeout=6.0)
            resp.raise_for_status()
            return resp.content[:3 * 1024 * 1024]

        def _apply(data: bytes) -> None:
            pix = QPixmap()
            if pix.loadFromData(data):
                scaled = pix.scaled(
                    self.thumb_label.size(),
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation,
                )
                self.thumb_label.setPixmap(scaled)
                self.thumb_label.setText("")

        run_in_background(_fetch, on_success=_apply, on_error=lambda _e: None)

    def _set_playlist_checked(self, checked: bool) -> None:
        st = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        for i in range(self.playlist_list.count()):
            item = self.playlist_list.item(i)
            if item is not None:
                item.setCheckState(st)

    def start_download(self) -> None:
        url = self.url_edit.text().strip()
        if not url:
            QMessageBox.warning(self, "Baixar vídeos e áudios", "Cole um link autorizado primeiro.")
            return

        selected_indices: list[int] | None = None
        if self._analyzed and self._analyzed.is_playlist:
            selected_indices = []
            for i in range(self.playlist_list.count()):
                item = self.playlist_list.item(i)
                if item is not None and item.checkState() == Qt.CheckState.Checked:
                    selected_indices.append(int(item.data(Qt.ItemDataRole.UserRole)))
            if not selected_indices:
                QMessageBox.warning(self, "Playlist", "Selecione ao menos um vídeo para baixar.")
                return

        is_video = self.video_chip.isChecked()
        fmt = str(self.format_combo.currentData() or ("mp4" if is_video else "mp3"))
        req = DownloadRequest(
            url=url,
            output_dir=self.output_picker.current_dir(),
            mode="video" if is_video else "audio",
            max_height=self.quality_combo.currentData() if is_video else None,
            video_container=fmt if is_video else "mp4",
            audio_format=fmt if not is_video else "mp3",
            audio_bitrate_kbps=192,
            embed_metadata=True,
            prefer_compatible_mp4=True,
            speed_limit_kbps=self._ctx.settings.download_speed_limit_kbps,
            selected_playlist_indices=selected_indices,
            playlist_subfolder=True,
            playlist_numbering=True,
            title_hint=self._analyzed.title if self._analyzed else "",
        )

        title = (
            self._analyzed.title[:60]
            if self._analyzed and self._analyzed.title
            else ("Download de vídeo" if is_video else "Download de áudio")
        )
        task = TaskItem(
            title=title,
            task_type=TaskType.DOWNLOAD,
            source_url=url,
            output_dir=req.output_dir,
            target_format=fmt,
        )

        def _runner(_item: TaskItem, ctx: TaskContext) -> TaskResult:
            return self._ctx.downloader_engine.download(req, ctx)

        self._ctx.task_manager.submit(task, _runner)

    def retranslate(self) -> None:
        i18n = self._ctx.i18n
        self.back_btn.setText(i18n.t("simple.back"))
        self.title_label.setText(i18n.t("simple.downloader.title"))
        self.url_edit.setPlaceholderText(i18n.t("simple.downloader.placeholder"))
        self.video_chip.setText(f"🎬  {i18n.t('simple.downloader.video_mp4')}")
        self.audio_chip.setText(f"🎵  {i18n.t('simple.downloader.audio_mp3')}")
        self.quality_label.setText(i18n.t("simple.downloader.quality"))
        self.format_label.setText(i18n.t("simple.downloader.other_format"))
        self.download_btn.setText(i18n.t("simple.downloader.download_now"))
