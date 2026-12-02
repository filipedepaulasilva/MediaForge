"""Bootstrap oficial da aplicacao desktop MediaForge."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from mediaforge import __app_name__, __version__
from mediaforge.core.constants import ThemeMode
from mediaforge.services.app_context import AppContext
from mediaforge.ui.main_window import MainWindow
from mediaforge.ui.themes.theme_manager import apply_theme


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="mediaforge", description="MediaForge Desktop")
    parser.add_argument("--version", action="store_true", help="Exibe a versão do MediaForge e sai.")
    parser.add_argument("--portable", action="store_true", help="Força execução em modo portátil.")
    parser.add_argument(
        "--smoke-test",
        action="store_true",
        help="Inicia a interface, valida todas as telas e encerra com código 0 (uso em CI/build).",
    )
    parser.add_argument(
        "--screenshots-dir",
        type=str,
        default="",
        help="Salva capturas de tela reais das telas principais no diretório informado e sai.",
    )
    return parser.parse_args(argv)


def _capture_screenshots(window: MainWindow, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    app = QApplication.instance()
    # Garante exibicao de caminhos neutros (sem expor nome de usuario da maquina) nas capturas publicas
    neutral_out = Path("Documents/MediaForge/Output")
    for page in (
        window.converter_page,
        window.downloader_page,
        window.compressor_page,
        window.pdf_page,
        window.image_tools_page,
        window.media_tools_page,
        window.archives_page,
    ):
        page.output_picker.set_dir(neutral_out)
    window.settings_page.default_out_picker.set_dir(neutral_out)

    # Popula dependencias sincronamente para que o estado real apareca na captura
    deps = window._ctx.dep_manager.detect_all()
    window.home_page._render_dependencies(deps)
    window.settings_page._populate_dep_table(deps)

    shots = [
        ("home_dark.png", "home", ThemeMode.DARK.value),
        ("converter_dark.png", "converter", ThemeMode.DARK.value),
        ("downloader_dark.png", "downloads", ThemeMode.DARK.value),
        ("pdf_tools_light.png", "pdf", ThemeMode.LIGHT.value),
        ("settings_light.png", "settings", ThemeMode.LIGHT.value),
    ]
    for filename, route, theme in shots:
        window.apply_theme_mode(theme)
        window.navigate_to(route)
        if app is not None:
            app.processEvents()
        pixmap = window.grab()
        pixmap.save(str(out_dir / filename), "PNG")


def main(argv: list[str] | None = None) -> int:
    """Ponto de entrada principal da interface desktop."""
    args = _parse_args(argv)
    if args.version:
        print(f"{__app_name__} {__version__}")
        return 0

    app = QApplication(sys.argv if argv is None else ["mediaforge", *argv])
    app.setApplicationName(__app_name__)
    app.setApplicationVersion(__version__)
    app.setOrganizationName(__app_name__)

    ctx = AppContext(portable=True if args.portable else None)
    apply_theme(app, ctx.settings.theme)

    defer_probes = bool(args.smoke_test)
    window = MainWindow(ctx, defer_startup_probes=defer_probes)
    window.show()

    if args.screenshots_dir:
        out_dir = Path(args.screenshots_dir).expanduser().resolve()

        def _do_shots() -> None:
            _capture_screenshots(window, out_dir)
            window.close()

        QTimer.singleShot(500, _do_shots)
    elif args.smoke_test:
        def _do_smoke() -> None:
            for route in (
                "home",
                "converter",
                "downloads",
                "compressor",
                "pdf",
                "images",
                "media",
                "archives",
                "history",
                "settings",
                "about",
            ):
                window.navigate_to(route)
                app.processEvents()
            window.close()

        QTimer.singleShot(150, _do_smoke)

    return app.exec()
