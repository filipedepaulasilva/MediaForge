"""Janela principal do MediaForge com arquitetura de Interface Dupla (Modo Simples + Modo Avancado)."""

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
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from mediaforge import __app_name__, __slogan__, __version__
from mediaforge.core.constants import InterfaceMode, ThemeMode
from mediaforge.models.task import TaskItem
from mediaforge.services.app_context import AppContext
from mediaforge.ui.advanced.diagnostics_page import AdvancedDiagnosticsPage
from mediaforge.ui.mode_manager import InterfaceModeManager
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
from mediaforge.ui.simple.converter_page import SimpleConverterPage
from mediaforge.ui.simple.downloader_page import SimpleDownloaderPage
from mediaforge.ui.simple.history_page import SimpleHistoryPage
from mediaforge.ui.simple.home_page import SimpleHomePage
from mediaforge.ui.simple.settings_page import SimpleSettingsPage
from mediaforge.ui.simple.tools_page import SimpleToolsPage
from mediaforge.ui.themes.theme_manager import apply_theme
from mediaforge.ui.widgets.mode_switcher import ModeSwitcher
from mediaforge.ui.widgets.task_queue_panel import TaskQueuePanel
from mediaforge.workers.qt_bridge import TaskEventBridge

NAV_ITEMS: tuple[tuple[str, str, str], ...] = (
    ("home", "nav.home", "⌂"),
    ("converter", "nav.converter", "⇄"),
    ("downloads", "nav.downloads", "↓"),
    ("compressor", "nav.compressor", "⇶"),
    ("pdf", "nav.pdf", "▤"),
    ("images", "nav.images", "◆"),
    ("media", "nav.media", "▶"),
    ("archives", "nav.archives", "⬓"),
    ("history", "nav.history", "◷"),
    ("diagnostics", "nav.diagnostics", "◈"),
    ("settings", "nav.settings", "⚙"),
    ("about", "nav.about", "ⓘ"),
)

_NAV_GROUPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("PRINCIPAL", ("home", "converter", "downloads")),
    ("FERRAMENTAS", ("compressor", "pdf", "images", "media", "archives")),
    ("SISTEMA", ("history", "diagnostics", "settings", "about")),
)

# Mapa de rotas equivalentes ao alternar entre Modo Simples e Modo Avancado
_SIMPLE_TO_ADVANCED_ROUTE: dict[str, str] = {
    "home": "home",
    "converter": "converter",
    "downloader": "downloads",
    "tools": "pdf",
    "history": "history",
    "settings": "settings",
}
_ADVANCED_TO_SIMPLE_ROUTE: dict[str, str] = {
    "home": "home",
    "converter": "converter",
    "downloads": "downloader",
    "compressor": "tools",
    "pdf": "tools",
    "images": "tools",
    "media": "tools",
    "archives": "tools",
    "history": "history",
    "diagnostics": "settings",
    "settings": "settings",
    "about": "settings",
}


class MainWindow(QMainWindow):
    """Janela principal unica compartilhando motores, banco, fila e estado entre os dois modos."""

    def __init__(self, ctx: AppContext, *, defer_startup_probes: bool = False) -> None:
        super().__init__()
        self._ctx = ctx
        self._nav_buttons: dict[str, QPushButton] = {}
        self._page_indices: dict[str, int] = {}
        self._simple_indices: dict[str, int] = {}
        self._current_adv_route = "home"
        self._current_simple_route = "home"

        self.mode_manager = InterfaceModeManager(ctx, self)

        self.setWindowTitle(f"{__app_name__} — {__slogan__}")
        self.setMinimumSize(1024, 660)
        self.resize(1240, 760)

        ico_path = Path(__file__).resolve().parents[1] / "resources" / "icons" / "mediaforge.ico"
        if ico_path.is_file():
            self.setWindowIcon(QIcon(str(ico_path)))

        central = QWidget()
        self.setCentralWidget(central)
        outer_layout = QVBoxLayout(central)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        # --- BARRA SUPERIOR LIMPA COM SELETOR [ Modo Simples | Modo Avancado ] ---
        top_bar = QFrame()
        top_bar.setObjectName("TopBar")
        top_bar.setFixedHeight(56)
        tb_layout = QHBoxLayout(top_bar)
        tb_layout.setContentsMargins(16, 6, 16, 6)
        tb_layout.setSpacing(10)

        brand_btn_widget = QWidget()
        brand_row = QHBoxLayout(brand_btn_widget)
        brand_row.setContentsMargins(0, 0, 0, 0)
        brand_row.setSpacing(8)
        svg_path = Path(__file__).resolve().parents[1] / "resources" / "icons" / "mediaforge.svg"
        if svg_path.is_file():
            logo = QSvgWidget(str(svg_path))
            logo.setFixedSize(30, 30)
            brand_row.addWidget(logo)
        b_title = QLabel(__app_name__)
        b_title.setObjectName("BrandTitle")
        brand_row.addWidget(b_title)
        tb_layout.addWidget(brand_btn_widget)

        tb_layout.addStretch(1)

        self.mode_switcher = ModeSwitcher(ctx.i18n, self)
        self.mode_switcher.mode_requested.connect(self.set_interface_mode)
        tb_layout.addWidget(self.mode_switcher)

        self.theme_toggle_btn = QPushButton("◐")
        self.theme_toggle_btn.setObjectName("IconButton")
        self.theme_toggle_btn.setToolTip("Alternar tema claro / escuro")
        self.theme_toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.theme_toggle_btn.clicked.connect(self._quick_toggle_theme)
        tb_layout.addWidget(self.theme_toggle_btn)

        self.quick_settings_btn = QPushButton("⚙")
        self.quick_settings_btn.setObjectName("IconButton")
        self.quick_settings_btn.setToolTip("Configurações (Ctrl+,)")
        self.quick_settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.quick_settings_btn.clicked.connect(self._open_current_mode_settings)
        tb_layout.addWidget(self.quick_settings_btn)

        outer_layout.addWidget(top_bar)

        # --- AREA CENTRAL (STACK DE MODO + FILA COMPARTILHADA) ---
        work_area = QWidget()
        work_layout = QVBoxLayout(work_area)
        work_layout.setContentsMargins(0, 0, 0, 0)
        work_layout.setSpacing(0)

        self.mode_stack = QStackedWidget()

        # ========== MODO SIMPLES (INDICE 0) ==========
        self.simple_stack = QStackedWidget()
        self.simple_home_page = SimpleHomePage(
            ctx,
            on_navigate=self.navigate_simple,
        )
        self.simple_converter_page = SimpleConverterPage(
            ctx,
            self.mode_manager,
            on_back=lambda: self.navigate_simple("home"),
            on_open_components=self.open_dependencies_settings,
        )
        self.simple_downloader_page = SimpleDownloaderPage(
            ctx,
            self.mode_manager,
            on_back=lambda: self.navigate_simple("home"),
        )
        self.simple_tools_page = SimpleToolsPage(
            ctx,
            on_back=lambda: self.navigate_simple("home"),
            on_configure_component=self.open_dependencies_settings,
        )
        self.simple_history_page = SimpleHistoryPage(
            ctx,
            on_back=lambda: self.navigate_simple("home"),
        )
        self.simple_settings_page = SimpleSettingsPage(
            ctx,
            on_back=lambda: self.navigate_simple("home"),
            on_theme_changed=self.apply_theme_mode,
            on_language_changed=self.retranslate_ui,
            on_open_history=lambda: self.navigate_simple("history"),
            on_switch_to_advanced=lambda: self.set_interface_mode(InterfaceMode.ADVANCED),
        )

        for route, page in (
            ("home", self.simple_home_page),
            ("converter", self.simple_converter_page),
            ("downloader", self.simple_downloader_page),
            ("tools", self.simple_tools_page),
            ("history", self.simple_history_page),
            ("settings", self.simple_settings_page),
        ):
            self._simple_indices[route] = self.simple_stack.addWidget(page)

        self.mode_stack.addWidget(self.simple_stack)

        # ========== MODO AVANCADO (INDICE 1) ==========
        advanced_container = QWidget()
        adv_layout = QHBoxLayout(advanced_container)
        adv_layout.setContentsMargins(0, 0, 0, 0)
        adv_layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(218)
        sb_outer = QVBoxLayout(sidebar)
        sb_outer.setContentsMargins(8, 10, 8, 10)
        sb_outer.setSpacing(6)

        nav_scroll = QScrollArea()
        nav_scroll.setWidgetResizable(True)
        nav_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        nav_inner = QWidget()
        sb_layout = QVBoxLayout(nav_inner)
        sb_layout.setContentsMargins(2, 0, 2, 0)
        sb_layout.setSpacing(2)

        items_map = {r: (k, g) for r, k, g in NAV_ITEMS}
        for group_title, routes in _NAV_GROUPS:
            grp_lbl = QLabel(group_title)
            grp_lbl.setObjectName("MutedText")
            grp_lbl.setStyleSheet("font-size: 10px; font-weight: 700; padding: 8px 10px 2px 10px;")
            sb_layout.addWidget(grp_lbl)
            for route in routes:
                i18n_key, glyph = items_map[route]
                btn = QPushButton(f"  {glyph}   {ctx.i18n.t(i18n_key)}")
                btn.setObjectName("NavButton")
                btn.setCursor(Qt.CursorShape.PointingHandCursor)
                btn.setProperty("active", False)
                btn.clicked.connect(lambda _=False, r=route: self.navigate_to(r))
                self._nav_buttons[route] = btn
                sb_layout.addWidget(btn)

        sb_layout.addStretch(1)
        nav_scroll.setWidget(nav_inner)
        sb_outer.addWidget(nav_scroll, stretch=1)

        ver_label = QLabel(f"v{__version__}")
        ver_label.setObjectName("MutedText")
        ver_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sb_outer.addWidget(ver_label)
        adv_layout.addWidget(sidebar)

        adv_right = QWidget()
        adv_right_lay = QVBoxLayout(adv_right)
        adv_right_lay.setContentsMargins(14, 10, 14, 8)
        adv_right_lay.setSpacing(8)

        self.stack = QStackedWidget()
        self.home_page = HomePage(
            ctx,
            on_navigate=self.navigate_to,
            on_quick_preset=self._open_converter_with_preset,
        )
        self.converter_page = ConverterPage(ctx, mode_manager=self.mode_manager)
        self.downloader_page = DownloaderPage(ctx, mode_manager=self.mode_manager)
        self.compressor_page = CompressorPage(ctx)
        self.pdf_page = PdfToolsPage(ctx)
        self.image_tools_page = ImageToolsPage(ctx)
        self.media_tools_page = MediaToolsPage(ctx)
        self.archives_page = ArchivesPage(ctx)
        self.history_page = HistoryPage(ctx)
        self.diagnostics_page = AdvancedDiagnosticsPage(ctx)
        self.settings_page = SettingsPage(
            ctx,
            on_theme_changed=self.apply_theme_mode,
            on_language_changed=self.retranslate_ui,
        )
        self.about_page = AboutPage(ctx)

        adv_pages: tuple[tuple[str, QWidget], ...] = (
            ("home", self.home_page),
            ("converter", self.converter_page),
            ("downloads", self.downloader_page),
            ("compressor", self.compressor_page),
            ("pdf", self.pdf_page),
            ("images", self.image_tools_page),
            ("media", self.media_tools_page),
            ("archives", self.archives_page),
            ("history", self.history_page),
            ("diagnostics", self.diagnostics_page),
            ("settings", self.settings_page),
            ("about", self.about_page),
        )
        for adv_route, adv_page in adv_pages:
            self._page_indices[adv_route] = self.stack.addWidget(adv_page)

        adv_right_lay.addWidget(self.stack, stretch=1)
        adv_layout.addWidget(adv_right, stretch=1)
        self.mode_stack.addWidget(advanced_container)

        work_layout.addWidget(self.mode_stack, stretch=1)

        # --- FILA UNICA COMPARTILHADA ENTRE OS DOIS MODOS ---
        queue_wrap = QWidget()
        qw_lay = QVBoxLayout(queue_wrap)
        qw_lay.setContentsMargins(14, 4, 14, 10)
        qw_lay.setSpacing(0)
        self.queue_panel = TaskQueuePanel(ctx, on_do_another=self._handle_do_another)
        qw_lay.addWidget(self.queue_panel)
        work_layout.addWidget(queue_wrap)

        outer_layout.addWidget(work_area, stretch=1)

        # Ponte thread-safe unica do TaskManager para UI (zero duplicacao de sinais)
        self._bridge = TaskEventBridge(ctx.event_bus, self)
        self._bridge.task_added.connect(self._on_task_changed)
        self._bridge.task_updated.connect(self._on_task_changed)
        self._bridge.task_finished.connect(self._on_task_finished)
        self._bridge.task_removed.connect(self.queue_panel.remove_task)

        self.mode_manager.mode_changed.connect(self._apply_interface_mode_ui)

        self._setup_shortcuts()
        self.navigate_to("home")
        self.navigate_simple("home")
        self._apply_interface_mode_ui(self.mode_manager.current_mode.value)

        if not defer_startup_probes:
            self.home_page.refresh_dependencies_async()
            self.settings_page.refresh_dependencies_async()
            self.converter_page.refresh_supported_codecs()

    def _setup_shortcuts(self) -> None:
        routes_for_nums = [r for r, _, _ in NAV_ITEMS[:9]]
        for idx, route in enumerate(routes_for_nums, start=1):
            sc = QShortcut(QKeySequence(f"Ctrl+{idx}"), self)
            sc.activated.connect(lambda r=route: self._navigate_shortcut(r))

        sc_mode = QShortcut(QKeySequence("Ctrl+M"), self)
        sc_mode.activated.connect(self.mode_manager.toggle_mode)

        sc_settings = QShortcut(QKeySequence("Ctrl+,"), self)
        sc_settings.activated.connect(self._open_current_mode_settings)

        sc_about = QShortcut(QKeySequence("F1"), self)
        sc_about.activated.connect(self._open_about)

    def _navigate_shortcut(self, adv_route: str) -> None:
        if self.mode_manager.is_simple:
            self.navigate_simple(_ADVANCED_TO_SIMPLE_ROUTE.get(adv_route, "home"))
        else:
            self.navigate_to(adv_route)

    def _open_current_mode_settings(self) -> None:
        if self.mode_manager.is_simple:
            self.navigate_simple("settings")
        else:
            self.navigate_to("settings")

    def _open_about(self) -> None:
        if self.mode_manager.is_simple:
            self.navigate_simple("settings")
        else:
            self.navigate_to("about")

    def _handle_do_another(self) -> None:
        if self.mode_manager.is_simple:
            self.navigate_simple("home")

    def open_dependencies_settings(self) -> None:
        """Abre a aba de configuracao de componentes no Modo Avancado (sob demanda contextual)."""
        self.set_interface_mode(InterfaceMode.ADVANCED)
        self.navigate_to("settings")
        self.settings_page.tabs.setCurrentIndex(1)

    def set_interface_mode(self, mode: InterfaceMode | str, *, persist: bool = True) -> None:
        """Alterna instantaneamente entre Modo Simples e Modo Avancado preservando contexto e tarefas."""
        prev_simple = self.mode_manager.is_simple
        new_mode = self.mode_manager.set_mode(mode, persist=persist)
        if new_mode == InterfaceMode.ADVANCED and prev_simple:
            mapped = _SIMPLE_TO_ADVANCED_ROUTE.get(self._current_simple_route, "home")
            self.navigate_to(mapped)
        elif new_mode == InterfaceMode.SIMPLE and not prev_simple:
            mapped = _ADVANCED_TO_SIMPLE_ROUTE.get(self._current_adv_route, "home")
            self.navigate_simple(mapped)
        self._apply_interface_mode_ui(new_mode.value)

    def _apply_interface_mode_ui(self, mode_value: str) -> None:
        is_simple = mode_value != InterfaceMode.ADVANCED.value
        self.mode_switcher.set_active_mode(mode_value)
        self.mode_stack.setCurrentIndex(0 if is_simple else 1)
        self.queue_panel.set_simple_mode(is_simple)
        if is_simple:
            self.simple_settings_page.sync_from_settings()
            self.simple_history_page.reload()
        else:
            self.history_page.reload()
            self.home_page.refresh_recent_tasks()

    def navigate_simple(self, route: str) -> None:
        idx = self._simple_indices.get(route)
        if idx is None:
            return
        self._current_simple_route = route
        self.simple_stack.setCurrentIndex(idx)
        if route == "history":
            self.simple_history_page.reload()
        elif route == "settings":
            self.simple_settings_page.sync_from_settings()
        elif route == "tools":
            self.simple_tools_page.select_tool(self.simple_tools_page._active_spec.tool_id)

    def navigate_to(self, route: str) -> None:
        idx = self._page_indices.get(route)
        if idx is None:
            return
        self._current_adv_route = route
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
        elif route == "diagnostics":
            self.diagnostics_page.refresh_report()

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
        updated = self._ctx.settings.validated()
        updated.theme = next_mode
        self._ctx.update_settings(updated)
        self.apply_theme_mode(next_mode)
        self.simple_settings_page.sync_from_settings()

    def retranslate_ui(self, _language: str = "") -> None:
        self.mode_switcher.retranslate()
        self.simple_home_page.retranslate()
        self.simple_converter_page.retranslate()
        self.simple_downloader_page.retranslate()
        self.simple_tools_page.retranslate()
        self.simple_settings_page.retranslate()
        self.simple_history_page.retranslate()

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
        self.diagnostics_page.header.set_texts(
            self._ctx.i18n.t("diagnostics.title"),
            self._ctx.i18n.t("diagnostics.subtitle"),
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
        self.simple_history_page.reload()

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
