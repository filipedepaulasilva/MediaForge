"""Testes automatizados de interface grafica (M2/M6) usando pytest-qt."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from PIL import Image
from PySide6.QtCore import Qt

from mediaforge.core.constants import TaskState, ThemeMode
from mediaforge.services.app_context import AppContext
from mediaforge.ui.main_window import NAV_ITEMS, MainWindow
from mediaforge.ui.themes.theme_manager import apply_theme


@pytest.fixture
def gui_ctx(tmp_path: Path) -> AppContext:
    ctx = AppContext(base_override=tmp_path / "gui_data", portable=True)
    yield ctx
    ctx.shutdown()


@pytest.mark.gui
def test_main_window_opens_navigates_all_11_pages_and_switches_themes_and_i18n(
    qtbot: Any,
    gui_ctx: AppContext,
) -> None:
    window = MainWindow(gui_ctx, defer_startup_probes=True)
    qtbot.addWidget(window)
    window.show()

    assert window.isVisible()
    assert len(NAV_ITEMS) == 12
    # Abre no Modo Simples por padrao e permite alternar para o Modo Avancado
    assert window.mode_manager.is_simple
    window.set_interface_mode("advanced", persist=False)

    # Navega por todas as 11 telas reais
    for route, _, _ in NAV_ITEMS:
        window.navigate_to(route)
        assert window.stack.currentIndex() == window._page_indices[route]

    # Alternancia de tema claro e escuro
    window.apply_theme_mode(ThemeMode.DARK.value)
    window.apply_theme_mode(ThemeMode.LIGHT.value)
    qtbot.mouseClick(window.theme_toggle_btn, Qt.MouseButton.LeftButton)
    assert gui_ctx.settings.theme in {ThemeMode.DARK.value, ThemeMode.LIGHT.value}

    # Troca dinamica de idioma pt_BR -> en_US
    gui_ctx.i18n.set_language("en_US")
    window.retranslate_ui("en_US")
    assert "Home" in window._nav_buttons["home"].text()
    assert "Converter" in window._nav_buttons["converter"].text()
    assert window.converter_page.header.title_label.text() == "Universal Converter"


@pytest.mark.gui
def test_converter_page_file_selection_format_matrix_and_real_conversion(
    qtbot: Any,
    gui_ctx: AppContext,
    tmp_path: Path,
) -> None:
    window = MainWindow(gui_ctx, defer_startup_probes=True)
    qtbot.addWidget(window)
    window.navigate_to("converter")

    # Cria imagem PNG real e adiciona ao conversor
    src_img = tmp_path / "amostra.png"
    Image.new("RGB", (120, 80), (40, 120, 220)).save(src_img, format="PNG")
    out_dir = tmp_path / "saida_gui"
    out_dir.mkdir()

    conv = window.converter_page
    conv.output_picker.set_dir(out_dir)
    conv.drop_list.add_paths([src_img])

    # Verifica que o ComboBox usa a matriz real (inclui WEBP e NAO inclui SVG/RAR)
    targets = [conv.target_combo.itemData(i) for i in range(conv.target_combo.count())]
    assert "webp" in targets
    assert "svg" not in targets
    assert "rar" not in targets

    # Seleciona WEBP e clica no botao real de converter
    idx = conv.target_combo.findData("webp")
    assert idx >= 0
    conv.target_combo.setCurrentIndex(idx)
    qtbot.mouseClick(conv.convert_btn, Qt.MouseButton.LeftButton)

    assert gui_ctx.task_manager.wait_all(timeout=10.0)
    qtbot.waitUntil(lambda: len(list(out_dir.glob("*.webp"))) == 1, timeout=5000)

    tasks = gui_ctx.task_manager.list_tasks()
    assert len(tasks) == 1
    assert tasks[0].state == TaskState.COMPLETED
    # Original preservado intacto
    assert src_img.is_file()

    # Historico recebeu a tarefa concluida
    window.navigate_to("history")
    assert window.history_page.table.rowCount() >= 1


@pytest.mark.gui
def test_archives_page_never_offers_rar_creation_and_pdf_page_tabs_work(
    qtbot: Any,
    gui_ctx: AppContext,
) -> None:
    window = MainWindow(gui_ctx, defer_startup_probes=True)
    qtbot.addWidget(window)

    window.navigate_to("archives")
    arc_formats = [
        window.archives_page.pack_fmt_combo.itemData(i)
        for i in range(window.archives_page.pack_fmt_combo.count())
    ]
    assert "zip" in arc_formats
    assert "7z" in arc_formats
    assert "rar" not in arc_formats

    window.navigate_to("pdf")
    assert window.pdf_page.tabs.count() == 4
    apply_theme(window.window().property("app") if False else __import__("PySide6.QtWidgets").QtWidgets.QApplication.instance(), ThemeMode.DARK.value)
