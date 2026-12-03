"""Testes abrangentes M11/M12 da Interface Dupla (Modo Simples <-> Modo Avancado), fila compartilhada, diagnostico e responsividade."""

from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Any

import pytest
from PIL import Image
from pypdf import PdfReader
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QFileDialog, QMessageBox

from mediaforge.app import _run_packaged_self_test
from mediaforge.core.constants import InterfaceMode, SimpleQualityPreset, TaskState, TaskType, ThemeMode
from mediaforge.models.download import AnalyzedMedia, MediaFormatOption, PlaylistEntryInfo
from mediaforge.models.task import TaskItem, TaskProgress, TaskResult
from mediaforge.services.app_context import AppContext
from mediaforge.services.task_manager import TaskContext
from mediaforge.ui.advanced.diagnostics_page import sanitize_diagnostic_text
from mediaforge.ui.main_window import MainWindow
from mediaforge.ui.mode_manager import resolve_simple_conversion_options
from mediaforge.utilities import formatters


@pytest.mark.gui
def test_dual_interface_opens_simple_by_default_and_persists_mode_theme_language(
    qtbot: Any,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(QMessageBox, "information", lambda *_a, **_kw: QMessageBox.StandardButton.Ok)
    data_dir = tmp_path / "profile_dual"

    ctx1 = AppContext(base_override=data_dir, portable=True)
    try:
        win1 = MainWindow(ctx1, defer_startup_probes=True)
        qtbot.addWidget(win1)

        # 1. Primeira abertura obrigatoriamente no Modo Simples
        assert win1.mode_manager.current_mode == InterfaceMode.SIMPLE
        assert win1.mode_stack.currentIndex() == 0
        assert win1.mode_switcher.simple_btn.isChecked()
        assert not win1.mode_switcher.advanced_btn.isChecked()

        # 2. Alterna para Modo Avancado + tema escuro + ingles
        win1.set_interface_mode(InterfaceMode.ADVANCED)
        assert win1.mode_manager.current_mode == InterfaceMode.ADVANCED
        assert win1.mode_stack.currentIndex() == 1
        assert win1.mode_switcher.advanced_btn.isChecked()

        s = ctx1.settings.validated()
        s.theme = ThemeMode.DARK.value
        s.language = "en_US"
        ctx1.update_settings(s)
        win1.retranslate_ui("en_US")
        assert win1.mode_switcher.simple_btn.text() == "Simple Mode"
        assert win1.mode_switcher.advanced_btn.text() == "Advanced Mode"
    finally:
        ctx1.shutdown()

    # 3. Reabre com novo AppContext no mesmo perfil: modo, tema e idioma persistidos!
    ctx2 = AppContext(base_override=data_dir, portable=True)
    try:
        win2 = MainWindow(ctx2, defer_startup_probes=True)
        qtbot.addWidget(win2)
        assert win2.mode_manager.current_mode == InterfaceMode.ADVANCED
        assert win2.mode_stack.currentIndex() == 1
        assert ctx2.settings.theme == ThemeMode.DARK.value
        assert ctx2.settings.language == "en_US"

        # Retorna ao Modo Simples
        win2.set_interface_mode(InterfaceMode.SIMPLE)
        assert win2.mode_manager.current_mode == InterfaceMode.SIMPLE
        assert win2.mode_stack.currentIndex() == 0
        assert ctx2.settings.ui_mode == InterfaceMode.SIMPLE.value
    finally:
        ctx2.shutdown()


@pytest.mark.gui
def test_dual_interface_preserves_files_url_and_active_conversion_and_download_during_mode_switch(
    qtbot: Any,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(QMessageBox, "information", lambda *_a, **_kw: QMessageBox.StandardButton.Ok)
    monkeypatch.setattr(QMessageBox, "warning", lambda *_a, **_kw: QMessageBox.StandardButton.Ok)

    ctx = AppContext(base_override=tmp_path / "dual_live", portable=True)
    try:
        win = MainWindow(ctx, defer_startup_probes=True)
        qtbot.addWidget(win)
        out_dir = tmp_path / "out"
        out_dir.mkdir()

        # 1. Preserva arquivos selecionados entre Conversor Simples e Avancado
        img = tmp_path / "foto.png"
        Image.new("RGBA", (80, 80), (15, 100, 220, 200)).save(img)
        txt = tmp_path / "nota.txt"
        txt.write_text("MediaForge Dual UI", encoding="utf-8")

        win.navigate_simple("converter")
        win.simple_converter_page.output_picker.set_dir(out_dir)
        assert win.simple_converter_page.add_files([img]) == 1
        assert win.simple_converter_page.quality_row_widget.isVisible() or win.simple_converter_page.convert_btn.isEnabled()

        # Alterna para Avancado -> mesmo arquivo preservado!
        win.set_interface_mode(InterfaceMode.ADVANCED)
        assert win.converter_page.drop_list.files() == [img]

        # Volta ao Simples e inicia conversao real controlada para testar alternancia MID-FLIGHT
        win.set_interface_mode(InterfaceMode.SIMPLE)
        win.navigate_simple("converter")
        started_ev = threading.Event()
        release_ev = threading.Event()
        real_convert = ctx.conversion_service.image_engine.convert

        def _slow_img_convert(src: Path, odir: Path, dst: str, opts: dict[str, Any], tctx: TaskContext) -> TaskResult:
            started_ev.set()
            release_ev.wait(timeout=5.0)
            return real_convert(src, odir, dst, opts, tctx)

        monkeypatch.setattr(ctx.conversion_service.image_engine, "convert", _slow_img_convert)

        win.simple_converter_page.start_conversion()
        assert started_ev.wait(timeout=5.0)
        qtbot.wait(50)

        # Alterna Simples -> Avancado -> Simples COM A TAREFA RODANDO!
        tasks_before = ctx.task_manager.list_tasks()
        assert len(tasks_before) == 1
        tid = tasks_before[0].task_id

        win.set_interface_mode(InterfaceMode.ADVANCED)
        qtbot.wait(30)
        assert win.queue_panel.table.rowCount() == 1

        win.set_interface_mode(InterfaceMode.SIMPLE)
        qtbot.wait(30)
        assert win.queue_panel.table.rowCount() == 1

        release_ev.set()
        assert ctx.task_manager.wait_all(timeout=10.0)
        qtbot.wait(80)

        # Apenas 1 tarefa (sem duplicacao), concluida com sucesso e historico compartilhado!
        tasks_after = ctx.task_manager.list_tasks()
        assert len(tasks_after) == 1
        assert tasks_after[0].task_id == tid
        assert tasks_after[0].state == TaskState.COMPLETED
        assert tasks_after[0].result is not None
        assert tasks_after[0].result.output_paths[0].is_file()
        assert len(ctx.history_repo.list_entries(limit=10)) == 1
        assert img.is_file()

        # 2. Alternancia durante Download ativo + preservacao da URL analisada
        dl_started = threading.Event()
        dl_release = threading.Event()
        fake_url = "https://www.youtube.com/watch?v=dualtest123"
        fake_out = out_dir / "video_baixado.mp4"
        fake_out.write_bytes(b"ftypmp42mediaforge")

        monkeypatch.setattr(
            ctx.downloader_engine,
            "analyze_url",
            lambda u: AnalyzedMedia(
                url=u,
                title="Video Autorizado Teste",
                extractor="Youtube",
                duration_seconds=95.0,
                available_heights=(1080, 720, 480),
                formats=(
                    MediaFormatOption("137", "mp4", "1080p", 1080, 1920, 30.0, "avc1", "none", 20_000_000, None, None, None),
                    MediaFormatOption("22", "mp4", "720p", 720, 1280, 30.0, "avc1", "mp4a", 9_000_000, None, None, None),
                ),
            ),
        )

        def _slow_dl(_req: Any, _tctx: TaskContext) -> TaskResult:
            dl_started.set()
            dl_release.wait(timeout=5.0)
            return TaskResult(output_paths=[fake_out], summary="1 arquivo baixado")

        monkeypatch.setattr(ctx.downloader_engine, "download", _slow_dl)

        win.navigate_simple("downloader")
        win.simple_downloader_page.output_picker.set_dir(out_dir)
        win.simple_downloader_page.url_edit.setText(fake_url)
        win.simple_downloader_page.analyze_url()
        qtbot.waitUntil(lambda: win.simple_downloader_page._analyzed is not None, timeout=5000)

        # Alterna para Avancado: URL e midia analisada + streams preservados!
        win.set_interface_mode(InterfaceMode.ADVANCED)
        assert win.downloader_page.url_edit.text() == fake_url
        assert win.downloader_page.stream_combo.count() >= 3

        # Volta ao Simples e inicia download; alterna durante execucao
        win.set_interface_mode(InterfaceMode.SIMPLE)
        win.navigate_simple("downloader")
        win.simple_downloader_page.start_download()
        assert dl_started.wait(timeout=5.0)

        win.set_interface_mode(InterfaceMode.ADVANCED)
        win.set_interface_mode(InterfaceMode.SIMPLE)
        dl_release.set()
        assert ctx.task_manager.wait_all(timeout=10.0)
        qtbot.wait(80)
        assert len(ctx.task_manager.list_tasks()) == 2
        assert all(t.state == TaskState.COMPLETED for t in ctx.task_manager.list_tasks())
    finally:
        ctx.shutdown()


@pytest.mark.gui
def test_simple_tools_settings_history_diagnostics_stability_and_responsiveness(
    qtbot: Any,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(QMessageBox, "information", lambda *_a, **_kw: QMessageBox.StandardButton.Ok)
    monkeypatch.setattr(QMessageBox, "warning", lambda *_a, **_kw: QMessageBox.StandardButton.Ok)
    monkeypatch.setattr(QMessageBox, "question", lambda *_a, **_kw: QMessageBox.StandardButton.Yes)

    ctx = AppContext(base_override=tmp_path / "dual_tools", portable=True)
    try:
        win = MainWindow(ctx, defer_startup_probes=True)
        qtbot.addWidget(win)
        out_dir = tmp_path / "out_tools"
        out_dir.mkdir()

        # 1. Qualidade simples: valida que retorna opcoes seguras sem vazar avancado
        opts_vid = resolve_simple_conversion_options("mp4", SimpleQualityPreset.SMALLER.value, ctx.settings)
        assert opts_vid["crf"] == 29
        assert opts_vid["max_height"] == 720
        opts_txt = resolve_simple_conversion_options("txt", SimpleQualityPreset.BALANCED.value, ctx.settings)
        assert "crf" not in opts_txt

        # 2. Mais Ferramentas (Modo Simples): Imagens -> PDF, PDF merge/compress, resize, strip_meta, ico, compactar/verificar, legenda
        img1 = tmp_path / "i1.png"
        img2 = tmp_path / "i2.png"
        Image.new("RGB", (64, 64), (20, 120, 200)).save(img1)
        Image.new("RGB", (64, 64), (200, 120, 20)).save(img2)

        win.navigate_simple("tools")
        tp = win.simple_tools_page
        tp.output_picker.set_dir(out_dir)

        tp.select_tool("images_to_pdf")
        tp.drop_list.add_paths([img1, img2])
        tp.run_active_tool()
        assert ctx.task_manager.wait_all(timeout=10.0)
        pdf_file = next(out_dir.glob("*.pdf"))
        assert len(PdfReader(str(pdf_file)).pages) == 2

        tp.select_tool("pdf_compress")
        tp.drop_list.clear()
        tp.drop_list.add_paths([pdf_file])
        tp.run_active_tool()

        tp.select_tool("img_resize")
        tp.drop_list.clear()
        tp.drop_list.add_paths([img1])
        tp.run_active_tool()

        tp.select_tool("img_ico")
        tp.run_active_tool()

        tp.select_tool("arc_pack")
        tp.run_active_tool()
        assert ctx.task_manager.wait_all(timeout=15.0)

        zip_file = next(out_dir.glob("*.zip"))
        tp.select_tool("arc_verify")
        tp.drop_list.clear()
        tp.drop_list.add_paths([zip_file])
        tp.run_active_tool()

        # OCR quando Tesseract ausente deve mostrar aviso contextual + botao Configurar componente
        tp.select_tool("pdf_ocr")
        if not ctx.dep_manager.get_cached_or_detect("tesseract").is_available:
            assert tp.missing_dep_frame.isVisible() or not tp.run_btn.isEnabled()

        # 3. Configuracoes Simples + Historico Simples
        win.navigate_simple("settings")
        win.simple_settings_page._save()
        win.navigate_simple("history")
        win.simple_history_page.reload()
        assert win.simple_history_page.table.rowCount() >= 4

        # 4. Diagnostico Avancado + exportacao sanitizada
        win.set_interface_mode(InterfaceMode.ADVANCED)
        win.navigate_to("diagnostics")
        diag_path = tmp_path / "diag_export.txt"
        monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_a, **_kw: (str(diag_path), ""))
        exported = win.diagnostics_page.export_sanitized_report()
        assert exported == diag_path
        assert diag_path.is_file()
        fake_token = "ghp_" + "1234567890" * 2
        san = sanitize_diagnostic_text(f"token={fake_token} path={Path.home()}")
        assert "ghp_123456" not in san
        assert "<USER_HOME>" in san

        # 5. Estabilidade em 20 alternancias repetidas + medicao de latencia
        t0 = time.perf_counter()
        for _ in range(10):
            win.set_interface_mode(InterfaceMode.SIMPLE, persist=False)
            win.set_interface_mode(InterfaceMode.ADVANCED, persist=False)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0 / 20.0
        assert elapsed_ms < 250.0  # Alternancia instantanea

        # 6. Responsividade nas 4 resolucoes exigidas (1280x720, 1366x768, 1920x1080, 2560x1440)
        # Nota: no Windows real o DWM limita a altura cliente a area util do monitor fisico.
        assert win.minimumWidth() <= 1280
        assert win.minimumHeight() <= 720
        win.show()
        for w, h in ((1280, 720), (1366, 768), (1920, 1080), (2560, 1440)):
            win.resize(w, h)
            for mode in (InterfaceMode.SIMPLE, InterfaceMode.ADVANCED):
                win.set_interface_mode(mode, persist=False)
                qtbot.wait(10)
                assert win.width() >= min(w, 1280)
                assert win.height() >= min(h, 660)
                assert win.mode_switcher.isVisible()
                assert win.mode_switcher.width() > 100
    finally:
        ctx.shutdown()


@pytest.mark.gui
def test_simple_flows_error_banners_safe_open_and_packaged_self_test(
    qtbot: Any,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Exercita caminhos adicionais do Modo Simples, fila compartilhada, abertura segura e self-test E2E."""
    monkeypatch.setattr(QMessageBox, "information", lambda *_a, **_kw: QMessageBox.StandardButton.Ok)
    monkeypatch.setattr(QMessageBox, "warning", lambda *_a, **_kw: QMessageBox.StandardButton.Ok)
    monkeypatch.setattr(QMessageBox, "question", lambda *_a, **_kw: QMessageBox.StandardButton.Yes)

    # 1. Seguranca da abertura de arquivo (open_file_safely): executaveis nunca sao executados diretamente
    explorer_calls: list[Path] = []
    desktop_calls: list[str] = []
    monkeypatch.setattr(formatters, "open_path_in_explorer", lambda p: explorer_calls.append(p) or True)
    monkeypatch.setattr(QDesktopServices, "openUrl", lambda u: desktop_calls.append(u.toLocalFile()) or True)

    exe_fake = tmp_path / "payload.exe"
    exe_fake.write_bytes(b"MZ")
    txt_ok = tmp_path / "nota.txt"
    txt_ok.write_text("ok\n", encoding="utf-8")

    assert formatters.open_file_safely(tmp_path / "nao_existe.txt") is False
    assert formatters.open_file_safely(exe_fake) is True
    assert len(explorer_calls) == 1
    assert len(desktop_calls) == 0
    assert formatters.open_file_safely(txt_ok) is True
    assert len(desktop_calls) == 1

    ctx = AppContext(base_override=tmp_path / "dual_extra", portable=True)
    try:
        win = MainWindow(ctx, defer_startup_probes=True)
        qtbot.addWidget(win)
        out_dir = tmp_path / "out_extra"
        out_dir.mkdir()

        # 2. Conversor Simples: multiplos arquivos, troca de qualidade, remocao e botao avancado
        img1 = tmp_path / "a.png"
        img2 = tmp_path / "b.png"
        Image.new("RGB", (64, 64), (10, 80, 180)).save(img1)
        Image.new("RGB", (64, 64), (180, 80, 10)).save(img2)

        win.navigate_simple("converter")
        sc = win.simple_converter_page
        sc.output_picker.set_dir(out_dir)
        sc.clear_files()
        sc.start_conversion()  # Lista vazia -> alerta amigavel

        sc.add_files([img1, img2])
        assert len(sc.files()) == 2
        idx_webp = sc.common_target_combo.findData("webp")
        if idx_webp >= 0:
            sc.common_target_combo.setCurrentIndex(idx_webp)
            sc._apply_common_format()
        for q_key in (SimpleQualityPreset.HIGH.value, SimpleQualityPreset.SMALLER.value, SimpleQualityPreset.BALANCED.value):
            q_idx = sc.quality_combo.findData(q_key)
            if q_idx >= 0:
                sc.quality_combo.setCurrentIndex(q_idx)
        sc.start_conversion()
        assert ctx.task_manager.wait_all(timeout=15.0)
        assert len(list(out_dir.glob("*.webp"))) >= 2
        sc._remove_file(img2)
        assert len(sc.files()) == 1

        # 3. Downloader Simples: modo audio, playlist e tratamento de erro
        win.navigate_simple("downloader")
        sd = win.simple_downloader_page
        sd.output_picker.set_dir(out_dir)
        sd._select_kind("audio")
        assert sd.format_combo.count() >= 3
        sd._select_kind("video")
        sd.url_edit.setText("")
        sd.analyze_url(silent_errors=False)
        sd.start_download()

        playlist_media = AnalyzedMedia(
            url="https://www.youtube.com/playlist?list=PLTEST123456",
            extractor="youtube:tab",
            title="Playlist Teste",
            is_playlist=True,
            playlist_entries=[
                PlaylistEntryInfo(index=1, entry_id="aaa", title="Ep 1", url="https://www.youtube.com/watch?v=aaaaaaaaaaa", duration_seconds=45),
                PlaylistEntryInfo(index=2, entry_id="bbb", title="Ep 2", url="https://www.youtube.com/watch?v=bbbbbbbbbbb", duration_seconds=60),
            ],
            available_heights=[1080, 720],
            formats=[
                MediaFormatOption(
                    format_id="22",
                    ext="mp4",
                    resolution="720p",
                    height=720,
                    width=1280,
                    fps=30.0,
                    vcodec="avc1",
                    acodec="mp4a",
                    filesize_bytes=123456,
                    filesize_approx_bytes=None,
                    tbr_kbps=1500.0,
                    abr_kbps=128.0,
                )
            ],
        )
        sd.url_edit.setText(playlist_media.url)
        sd._auto_analyze_timer.stop()
        sd._analyzed = playlist_media
        sd._render_media(playlist_media)
        assert sd.playlist_list.count() == 2
        sd._set_playlist_checked(False)
        sd.start_download()  # Nenhum item selecionado -> aviso
        sd._set_playlist_checked(True)

        # 4. Mais Ferramentas (Modo Simples): PDF merge/split, imagens crop/compress/strip_meta/convert, legendas, extrair ZIP
        win.navigate_simple("tools")
        tp = win.simple_tools_page
        tp.output_picker.set_dir(out_dir)

        tp.select_tool("img_convert")
        tp.drop_list.clear()
        tp.drop_list.add_paths([img1])
        tp.run_active_tool()

        tp.select_tool("img_compress")
        tp.run_active_tool()

        tp.select_tool("img_crop")
        tp.run_active_tool()

        tp.select_tool("img_strip_meta")
        tp.run_active_tool()

        srt_file = tmp_path / "legenda.srt"
        srt_file.write_text("1\n00:00:01,000 --> 00:00:02,000\nMediaForge\n", encoding="utf-8")
        tp.select_tool("sub_convert")
        tp.drop_list.clear()
        tp.drop_list.add_paths([srt_file])
        tp.run_active_tool()

        tp.select_tool("doc_convert")
        tp.drop_list.clear()
        tp.drop_list.add_paths([txt_ok])
        tp.run_active_tool()

        tp.select_tool("images_to_pdf")
        tp.drop_list.clear()
        tp.drop_list.add_paths([img1, img2])
        tp.run_active_tool()
        assert ctx.task_manager.wait_all(timeout=20.0)

        pdfs = sorted(out_dir.glob("*.pdf"))
        assert len(pdfs) >= 2
        tp.select_tool("pdf_merge")
        tp.drop_list.clear()
        tp.drop_list.add_paths(pdfs[:2])
        tp.run_active_tool()

        tp.select_tool("pdf_split")
        tp.drop_list.clear()
        tp.drop_list.add_paths([pdfs[0]])
        tp.param1_edit.setText("1")
        tp.run_active_tool()
        tp.param1_edit.setText("")
        tp.run_active_tool()

        tp.select_tool("arc_pack")
        tp.drop_list.clear()
        tp.drop_list.add_paths([txt_ok])
        tp.run_active_tool()
        assert ctx.task_manager.wait_all(timeout=20.0)

        zips = sorted(out_dir.glob("*.zip"))
        assert zips
        tp.select_tool("arc_extract")
        tp.drop_list.clear()
        tp.drop_list.add_paths([zips[0]])
        tp.run_active_tool()
        assert ctx.task_manager.wait_all(timeout=15.0)

        # 5. TaskQueuePanel: banners de sucesso, erro com detalhes tecnicos, cancelamento e recolhimento
        qp = win.queue_panel
        ok_task = TaskItem(
            task_id="t-ok",
            title="Conversão OK",
            task_type=TaskType.CONVERSION,
            state=TaskState.COMPLETED,
            progress=TaskProgress(percent=100.0, message="Concluído"),
            result=TaskResult(output_paths=[txt_ok], summary="Pronto"),
        )
        qp.upsert_task(ok_task)
        assert not qp.result_banner.isHidden()
        qp._open_banner_file()
        qp._open_banner_folder()
        qp._handle_do_another()

        err_task = TaskItem(
            task_id="t-err",
            title="Conversão Falha",
            task_type=TaskType.CONVERSION,
            state=TaskState.ERROR,
            error_message="Arquivo corrompido.",
            error_details="Traceback: ffmpeg exit 1",
        )
        qp.upsert_task(err_task)
        assert not qp.tech_details_btn.isHidden()
        qp._show_banner_tech_details()

        canc_task = TaskItem(
            task_id="t-canc",
            title="Cancelada",
            task_type=TaskType.CONVERSION,
            state=TaskState.CANCELLED,
        )
        qp.upsert_task(canc_task)
        qp._toggle_collapsed()
        qp._toggle_collapsed()
        qp._clear_done_and_banner()

        # 6. Auto-teste E2E real do app.py (_run_packaged_self_test)
        self_test_dir = tmp_path / "self_test"
        rc = _run_packaged_self_test(ctx, self_test_dir)
        assert rc == 0
        assert (self_test_dir / "e2e_report.json").is_file()
    finally:
        ctx.shutdown()
