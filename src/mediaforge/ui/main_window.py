"""Janela principal do MediaForge com navegacao de 11 modulos, fila persistente e fechamento seguro."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QCloseEvent, QIcon, QKeySequence, QShortcut
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from mediaforge import __app_name__, __slogan__, __version__
from mediaforge.core.constants import ThemeMode
from mediaforge.models.task import TaskItem
from mediaforge.services.app_context import AppContext
from mediaforge.ui.pages.about_page import AboutPage
from mediaforge.ui.pages.archives_page import ArchivesPage
from mediaforge.ui.pages.compressor_page import CompressorPage
from mediaforge.ui.pages.converter_page import ConverterPage
from mediaforge.ui.pages.downloader_page import DownloaderPage
from mediaforge.ui.pages.history_page import HistoryPage
from mediaforge.ui.pages.home_page import HomePage
from mediaforge.ui.pages.image_tools_page import ImageToolsPage
from mediaforge.ui.pages.media_tools_page import MediaToolsPage
from mediaforge.ui.pages.pdf_page import PdfToolsPage
from mediaforge.ui.pages.settings_page import SettingsPage
from mediaforge.ui.themes.theme_manager import apply_theme
from mediaforge.ui.widgets.task_queue_panel import TaskQueuePanel
from mediaforge.workers.qt_bridge import TaskEventBridge

NAV_ITEMS: tuple[tuple[str, str, str], ...] = (
    ("home", "nav.home", "⌂"),
    ("converter", "nav.converter", "⇄"),
    ("downloads", "nav.downloads", "↓"),
    ("compressor", "nav.compressor", "⇶"),
    ("pdf", "nav.pdf", "▤"),
    ("images", "nav.images", "◫"),
    ("media", "nav.media", "▶"),
    ("archives", "nav.archives", "⬓"),
    ("history", "nav.history", "◷"),
    ("settings", "nav.settings", "⚙"),
    ("about", "nav.about", "ⓘ"),
)


class MainWindow(QMainWindow):
    """Janela desktop principal do MediaForge."""

    def __init__(self, ctx: AppContext, *, defer_startup_probes: bool = False) -> None:
        super().__init__()
        self._ctx = ctx
        self._nav_buttons: dict[str, QPushButton] = {}
        self._page_indices: dict[str, int] = {}

        self.setWindowTitle(f"{__app_name__} — {__slogan__}")
        self.setMinimumSize(1040, 680)
        self.resize(1240, 780)

        ico_path = Path(__file__).resolve().parents[1] / "resources" / "icons" / "mediaforge.ico"
        if ico_path.is_file():
            self.setWindowIcon(QIcon(str(ico_path)))

        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # --- SIDEBAR ---
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(226)
        sb_layout = QVBoxLayout(sidebar)
        sb_layout.setContentsMargins(12, 14, 12, 12)
        sb_layout.setSpacing(4)

        brand_row = QHBoxLayout()
        svg_path = Path(__file__).resolve().parents[1] / "resources" / "icons" / "mediaforge.svg"
        if svg_path.is_file():
            logo = QSvgWidget(str(svg_path))
            logo.setFixedSize(36, 36)
            brand_row.addWidget(logo)
        brand_col = QVBoxLayout()
        brand_col.setSpacing(0)
        b_title = QLabel(__app_name__)
        b_title.setObjectName("BrandTitle")
        b_slogan = QLabel(__slogan__)
        b_slogan.setObjectName("BrandSlogan")
        brand_col.addWidget(b_title)
        brand_col.addWidget(b_slogan)
        brand_row.addLayout(brand_col)
        brand_row.addStretch(1)
        sb_layout.addLayout(brand_row)
        sb_layout.addSpacing(10)

        for route, i18n_key, glyph in NAV_ITEMS:
            btn = QPushButton(f"  {glyph}   {ctx.i18n.t(i18n_key)}")
            btn.setObjectName("NavButton")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setProperty("active", False)
            btn.clicked.connect(lambda _=False, r=route: self.navigate_to(r))
            self._nav_buttons[route] = btn
            sb_layout.addWidget(btn)

        sb_layout.addStretch(1)

        # Botao rapido de alternancia Claro/Escuro na base do menu lateral
        self.theme_toggle_btn = QPushButton("Alternar tema")
        self.theme_toggle_btn.setToolTip("Alternar rapidamente entre tema claro e escuro")
        self.theme_toggle_btn.clicked.connect(self._quick_toggle_theme)
        sb_layout.addWidget(self.theme_toggle_btn)

        ver_label = QLabel(f"v{__version__}")
        ver_label.setObjectName("MutedText")
        ver_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sb_layout.addWidget(ver_label)

        root_layout.addWidget(sidebar)

        # --- AREA PRINCIPAL (PAGINAS + FILA INFERIOR) ---
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(16, 12, 16, 12)
        right_layout.setSpacing(10)

        self.stack = QStackedWidget()
        self.home_page = HomePage(
            ctx,
            on_navigate=self.navigate_to,
            on_quick_preset=self._open_converter_with_preset,
        )
        self.converter_page = ConverterPage(ctx)
        self.downloader_page = DownloaderPage(ctx)
        self.compressor_page = CompressorPage(ctx)
        self.pdf_page = PdfToolsPage(ctx)
        self.image_tools_page = ImageToolsPage(ctx)
        self.media_tools_page = MediaToolsPage(ctx)
        self.archives_page = ArchivesPage(ctx)
        self.history_page = HistoryPage(ctx)
        self.settings_page = SettingsPage(
            ctx,
            on_theme_changed=self.apply_theme_mode,
            on_language_changed=self.retranslate_ui,
        )
        self.about_page = AboutPage(ctx)

        pages: list[tuple[str, QWidget]] = [
            ("home", self.home_page),
            ("converter", self.converter_page),
            ("downloads", self.downloader_page),
            ("compressor", self.compressor_page),
            ("pdf", self.pdf_page),
            ("images", self.image_tools_page),
            ("media", self.media_tools_page),
            ("archives", self.archives_page),
            ("history", self.history_page),
            ("settings", self.settings_page),
            ("about", self.about_page),
        ]
        for route, page in pages:
            self._page_indices[route] = self.stack.addWidget(page)

        right_layout.addWidget(self.stack, stretch=1)

        self.queue_panel = TaskQueuePanel(ctx)
        right_layout.addWidget(self.queue_panel)

        root_layout.addWidget(right_panel, stretch=1)

        # Ponte thread-safe do TaskManager para UI
        self._bridge = TaskEventBridge(ctx.event_bus, self)
        self._bridge.task_added.connect(self._on_task_changed)
        self._bridge.task_updated.connect(self._on_task_changed)
        self._bridge.task_finished.connect(self._on_task_finished)
        self._bridge.task_removed.connect(self.queue_panel.remove_task)

        self._setup_shortcuts()
        self.navigate_to("home")

        if not defer_startup_probes:
            self.home_page.refresh_dependencies_async()
            self.settings_page.refresh_dependencies_async()

    def _setup_shortcuts(self) -> None:
        routes_for_nums = [r for r, _, _ in NAV_ITEMS[:9]]
        for idx, route in enumerate(routes_for_nums, start=1):
            sc = QShortcut(QKeySequence(f"Ctrl+{idx}"), self)
            sc.activated.connect(lambda r=route: self.navigate_to(r))

        sc_settings = QShortcut(QKeySequence("Ctrl+,"), self)
        sc_settings.activated.connect(lambda: self.navigate_to("settings"))
        sc_about = QShortcut(QKeySequence("F1"), self)
        sc_about.activated.connect(lambda: self.navigate_to("about"))

    def navigate_to(self, route: str) -> None:
        idx = self._page_indices.get(route)
        if idx is None:
            return
        self.stack.setCurrentIndex(idx)
        for key, btn in self._nav_buttons.items():
            btn.setProperty("active", key == route)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        if route == "history":
            self.history_page.reload()
        elif route == "home":
            self.home_page.refresh_recent_tasks()
        elif route == "pdf":
            self.pdf_page.refresh_ocr_availability()

    def _open_converter_with_preset(self, preset_id: str) -> None:
        self.converter_page.apply_preset_by_id(preset_id)
        self.navigate_to("converter")

    def apply_theme_mode(self, theme_mode: str) -> None:
        app = QApplication.instance()
        if isinstance(app, QApplication):
            apply_theme(app, theme_mode)

    def _quick_toggle_theme(self) -> None:
        current = self._ctx.settings.theme
        next_mode = ThemeMode.LIGHT.value if current == ThemeMode.DARK.value else ThemeMode.DARK.value
        updated = self._ctx.settings
        updated.theme = next_mode
        self._ctx.update_settings(updated)
        self.apply_theme_mode(next_mode)

    def retranslate_ui(self, _language: str = "") -> None:
        for route, i18n_key, glyph in NAV_ITEMS:
            btn = self._nav_buttons[route]
            btn.setText(f"  {glyph}   {self._ctx.i18n.t(i18n_key)}")
        self.converter_page.header.set_texts(
            self._ctx.i18n.t("converter.title"),
            self._ctx.i18n.t("converter.subtitle"),
            self._ctx.i18n.t("common.preserve_originals_notice"),
        )
        self.downloader_page.header.set_texts(
            self._ctx.i18n.t("downloader.title"),
            self._ctx.i18n.t("downloader.subtitle"),
        )
        self.compressor_page.header.set_texts(
            self._ctx.i18n.t("compressor.title"),
            self._ctx.i18n.t("compressor.subtitle"),
        )
        self.pdf_page.header.set_texts(
            self._ctx.i18n.t("pdf.title"),
            self._ctx.i18n.t("pdf.subtitle"),
        )
        self.image_tools_page.header.set_texts(
            self._ctx.i18n.t("images.title"),
            self._ctx.i18n.t("images.subtitle"),
        )
        self.media_tools_page.header.set_texts(
            self._ctx.i18n.t("media.title"),
            self._ctx.i18n.t("media.subtitle"),
        )
        self.archives_page.header.set_texts(
            self._ctx.i18n.t("archives.title"),
            self._ctx.i18n.t("archives.subtitle"),
        )
        self.history_page.header.set_texts(
            self._ctx.i18n.t("history.title"),
            self._ctx.i18n.t("history.subtitle"),
        )
        self.settings_page.header.set_texts(
            self._ctx.i18n.t("settings.title"),
            self._ctx.i18n.t("settings.subtitle"),
        )
        self.about_page.header.set_texts(
            self._ctx.i18n.t("about.title"),
            self._ctx.i18n.t("about.subtitle"),
        )

    def _on_task_changed(self, task: TaskItem) -> None:
        self.queue_panel.upsert_task(task)
        self.home_page.refresh_recent_tasks()

    def _on_task_finished(self, task: TaskItem) -> None:
        self.queue_panel.upsert_task(task)
        self.home_page.refresh_recent_tasks()
        self.history_page.reload()

    def closeEvent(self, event: QCloseEvent) -> None:
        """Garante fechamento seguro quando ha tarefas em andamento."""
        active = self._ctx.task_manager.active_count()
        if active > 0:
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Icon.Warning)
            box.setWindowTitle(self._ctx.i18n.t("dialog.active_tasks_title"))
            box.setText(self._ctx.i18n.t("dialog.active_tasks_body", count=active))
            cancel_exit_btn = box.addButton(
                self._ctx.i18n.t("dialog.active_tasks_cancel_and_exit"),
                QMessageBox.ButtonRole.DestructiveRole,
            )
            box.addButton(
                self._ctx.i18n.t("dialog.active_tasks_keep_running"),
                QMessageBox.ButtonRole.RejectRole,
            )
            box.exec()
            if box.clickedButton() != cancel_exit_btn:
                event.ignore()
                return

        self._bridge.detach()
        self._ctx.shutdown()
        event.accept()
