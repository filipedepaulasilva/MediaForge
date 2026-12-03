"""Testes abrangentes de interacao GUI em todas as paginas, dialogos e painel de fila."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from PIL import Image
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox

from mediaforge.core.constants import TaskState
from mediaforge.models.download import AnalyzedMedia, MediaFormatOption, PlaylistEntryInfo
from mediaforge.services.app_context import AppContext
from mediaforge.ui.dialogs.preset_dialog import PresetManagerDialog
from mediaforge.ui.main_window import MainWindow


@pytest.fixture
def gui_app_ctx(tmp_path: Path) -> AppContext:
    ctx = AppContext(base_override=tmp_path / "gui_full", portable=True)
    yield ctx
    ctx.shutdown()


@pytest.mark.gui
def test_gui_compressor_image_pdf_archives_media_downloader_settings_and_presets(
    qtbot: Any,
    gui_app_ctx: AppContext,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Evita popups bloqueantes em testes automatizados
    monkeypatch.setattr(QMessageBox, "information", lambda *_a, **_kw: QMessageBox.StandardButton.Ok)
    monkeypatch.setattr(QMessageBox, "warning", lambda *_a, **_kw: QMessageBox.StandardButton.Ok)
    monkeypatch.setattr(QMessageBox, "question", lambda *_a, **_kw: QMessageBox.StandardButton.Yes)

    window = MainWindow(gui_app_ctx, defer_startup_probes=True)
    qtbot.addWidget(window)
    window.set_interface_mode("advanced", persist=False)
    window.show()

    out_dir = tmp_path / "gui_outputs"
    out_dir.mkdir()

    # 1. PresetManagerDialog: criar e excluir preset personalizado
    dlg = PresetManagerDialog(gui_app_ctx, window)
    qtbot.addWidget(dlg)
    dlg.name_edit.setText("Meu Preset Teste")
    dlg.cat_combo.setCurrentText("image")
    dlg.fmt_edit.setText("webp")
    dlg.quality_spin.setValue(80)
    dlg.max_dim_spin.setValue(1280)
    qtbot.mouseClick(dlg.save_btn, Qt.MouseButton.LeftButton)
    assert any(p.name == "Meu Preset Teste" for p in gui_app_ctx.preset_repo.list_custom("image"))
    # Seleciona ultimo item (custom) e exclui
    dlg.list_widget.setCurrentRow(dlg.list_widget.count() - 1)
    qtbot.mouseClick(dlg.delete_btn, Qt.MouseButton.LeftButton)
    dlg.close()

    # 2. CompressorPage com imagem real
    img_path = tmp_path / "foto.png"
    Image.new("RGB", (200, 150), (10, 90, 200)).save(img_path, format="PNG")
    window.navigate_to("compressor")
    window.compressor_page.output_picker.set_dir(out_dir)
    window.compressor_page.drop_list.add_paths([img_path])
    qtbot.mouseClick(window.compressor_page.run_btn, Qt.MouseButton.LeftButton)
    assert gui_app_ctx.task_manager.wait_all(timeout=10.0)

    # 3. ImageToolsPage: gerar icone ICO e combinar em PDF
    window.navigate_to("images")
    window.image_tools_page.output_picker.set_dir(out_dir)
    window.image_tools_page.drop_list.add_paths([img_path])
    qtbot.mouseClick(window.image_tools_page.ico_btn, Qt.MouseButton.LeftButton)
    qtbot.mouseClick(window.image_tools_page.to_pdf_btn, Qt.MouseButton.LeftButton)
    assert gui_app_ctx.task_manager.wait_all(timeout=10.0)
    generated_pdfs = list(out_dir.glob("*.pdf"))
    assert len(generated_pdfs) >= 1

    # 4. PdfToolsPage: rotacionar, marca-dagua, numerar, comprimir, extrair texto, proteger, propriedades
    pdf_src = generated_pdfs[0]
    window.navigate_to("pdf")
    p = window.pdf_page
    p.output_picker.set_dir(out_dir)
    p.drop_list.add_paths([pdf_src])
    p.watermark_edit.setText("TESTE")
    p.protect_pwd_edit.setText("Senha123")
    p._run_rotate()
    p._run_watermark()
    p._run_numbering()
    p._run_compress()
    p._run_extract_text()
    p._run_protect()
    p._show_properties()
    assert gui_app_ctx.task_manager.wait_all(timeout=15.0)

    # 5. MediaToolsPage: converter legenda real SRT -> VTT
    srt_path = tmp_path / "fala.srt"
    srt_path.write_text("1\n00:00:01,000 --> 00:00:02,000\nOi!\n", encoding="utf-8")
    window.navigate_to("media")
    window.media_tools_page.output_picker.set_dir(out_dir)
    window.media_tools_page.drop_list.add_paths([srt_path])
    window.media_tools_page.sub_fmt_combo.setCurrentIndex(1)  # VTT
    window.media_tools_page.sub_shift_spin.setValue(500)
    window.media_tools_page._run_subtitle_convert()
    assert gui_app_ctx.task_manager.wait_all(timeout=10.0)
    assert len(list(out_dir.glob("*.vtt"))) == 1

    # 6. ArchivesPage: compactar ZIP, inspecionar, verificar integridade e extrair
    window.navigate_to("archives")
    a = window.archives_page
    a.output_picker.set_dir(out_dir)
    a.drop_list.add_paths([srt_path])
    a.pack_name_edit.setText("meu_pacote")
    a._run_pack()
    assert gui_app_ctx.task_manager.wait_all(timeout=10.0)
    zips = list(out_dir.glob("meu_pacote*.zip"))
    assert len(zips) == 1

    a.drop_list.clear()
    a.drop_list.add_paths([zips[0]])
    a._inspect_first_archive()
    assert a.contents_list.count() == 1
    a._verify_first_archive()
    a._run_extract()
    assert gui_app_ctx.task_manager.wait_all(timeout=10.0)

    # 7. DownloaderPage: renderizacao de video e playlist analisados
    window.navigate_to("downloads")
    dl = window.downloader_page
    dl._render_analyzed(
        AnalyzedMedia(
            url="https://www.youtube.com/watch?v=demo",
            title="Demo Video",
            extractor="Youtube",
            duration_seconds=120,
            available_heights=(1080, 720),
            formats=(
                MediaFormatOption("137", "mp4", "1080p", 1080, 1920, 30.0, "avc1", "none", 10_000_000, None, None, None),
            ),
        )
    )
    assert dl.quality_combo.count() == 3
    dl._render_analyzed(
        AnalyzedMedia(
            url="https://www.youtube.com/playlist?list=PL1",
            title="Demo Playlist",
            extractor="YoutubeTab",
            is_playlist=True,
            playlist_entries=(
                PlaylistEntryInfo(1, "v1", "Aula 1", "https://www.youtube.com/watch?v=v1", 60),
                PlaylistEntryInfo(2, "v2", "Aula 2", "https://www.youtube.com/watch?v=v2", 90),
            ),
        )
    )
    assert dl.playlist_card.isVisible()
    assert dl.playlist_list.count() == 2
    dl._set_all_playlist_checked(False)
    dl._set_all_playlist_checked(True)

    # 8. SettingsPage: salvar, exportar/importar, resetar
    window.navigate_to("settings")
    s_page = window.settings_page
    s_page.concurrency_spin.setValue(3)
    s_page._save_general()
    assert gui_app_ctx.settings.max_concurrent_tasks == 3

    # 9. HistoryPage: recarregar, filtrar e limpar com confirmacao
    window.navigate_to("history")
    assert window.history_page.table.rowCount() >= 5
    window.history_page.search_edit.setText("fala")
    window.history_page._confirm_clear()
    assert window.history_page.table.rowCount() == 0

    # 10. TaskQueuePanel: toggle e limpar concluidas
    window.queue_panel._toggle_collapsed()
    window.queue_panel._toggle_collapsed()
    gui_app_ctx.task_manager.clear_finished()
    completed = [t for t in gui_app_ctx.task_manager.list_tasks() if t.state == TaskState.COMPLETED]
    assert len(completed) == 0

    # 11. Atalho de preset rapido na Home
    window._open_converter_with_preset("video_whatsapp")
    assert window.stack.currentIndex() == window._page_indices["converter"]
