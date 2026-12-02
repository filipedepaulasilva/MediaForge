"""Testes GUI adicionais cobrindo todas as acoes de paginas, drag-and-drop, workers e app.py."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from PIL import Image
from PySide6.QtCore import QMimeData, QUrl
from PySide6.QtWidgets import QFileDialog, QMessageBox

from mediaforge import app as app_module
from mediaforge.core.paths import AppPaths
from mediaforge.models.download import AnalyzedMedia, MediaFormatOption
from mediaforge.models.task import TaskResult
from mediaforge.services.app_context import AppContext
from mediaforge.services.dependency_manager import DependencyManager
from mediaforge.ui.main_window import MainWindow
from mediaforge.workers.qt_bridge import run_in_background


@pytest.fixture
def full_gui_ctx(tmp_path: Path) -> AppContext:
    ctx = AppContext(base_override=tmp_path / "gui_cov", portable=True)
    yield ctx
    ctx.shutdown()


@pytest.mark.gui
def test_app_cli_args_screenshots_and_background_workers(
    qtbot: Any,
    full_gui_ctx: AppContext,
    tmp_path: Path,
) -> None:
    assert app_module.main(["--version"]) == 0
    parsed = app_module._parse_args(["--portable", "--smoke-test"])
    assert parsed.portable is True
    assert parsed.smoke_test is True

    # Testa run_in_background sucesso e falha
    results: list[object] = []
    errors: list[Exception] = []
    run_in_background(lambda: 42, on_success=results.append)
    run_in_background(
        lambda: (_ for _ in ()).throw(ValueError("boom")),
        on_error=errors.append,
    )
    qtbot.waitUntil(lambda: results == [42] and len(errors) == 1, timeout=5000)

    # Testa _capture_screenshots diretamente na janela
    window = MainWindow(full_gui_ctx, defer_startup_probes=True)
    qtbot.addWidget(window)
    window.show()
    shot_dir = tmp_path / "shots"
    app_module._capture_screenshots(window, shot_dir)
    assert (shot_dir / "home_dark.png").is_file()
    assert (shot_dir / "settings_light.png").is_file()


@pytest.mark.gui
def test_gui_all_remaining_page_actions_and_drop_zone(
    qtbot: Any,
    full_gui_ctx: AppContext,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(QMessageBox, "information", lambda *_a, **_kw: QMessageBox.StandardButton.Ok)
    monkeypatch.setattr(QMessageBox, "warning", lambda *_a, **_kw: QMessageBox.StandardButton.Ok)
    monkeypatch.setattr(QMessageBox, "question", lambda *_a, **_kw: QMessageBox.StandardButton.Yes)

    window = MainWindow(full_gui_ctx, defer_startup_probes=True)
    qtbot.addWidget(window)
    out_dir = tmp_path / "out_all"
    out_dir.mkdir()

    # 1. FileDropListWidget: pasta recursiva, selecao, remocao e limpeza
    folder = tmp_path / "lote_pasta"
    folder.mkdir()
    img1 = folder / "a.png"
    img2 = folder / "b.png"
    Image.new("RGB", (64, 64), (200, 30, 30)).save(img1, format="PNG")
    Image.new("RGB", (64, 64), (30, 200, 30)).save(img2, format="PNG")
    gif_p = folder / "anim.gif"
    Image.new("RGB", (32, 32), (0, 0, 255)).save(
        gif_p,
        save_all=True,
        append_images=[Image.new("RGB", (32, 32), (255, 255, 0))],
        duration=100,
    )

    dl_widget = window.image_tools_page.drop_list
    assert dl_widget.add_paths([folder]) == 3
    dl_widget.list_widget.setCurrentRow(0)
    dl_widget.remove_selected()
    assert len(dl_widget.files()) == 2
    dl_widget.add_paths([img1])

    # 2. ImageToolsPage: processar lote com resize/DPI/rotacao + extrair GIF
    itp = window.image_tools_page
    itp.output_picker.set_dir(out_dir)
    itp.width_spin.setValue(48)
    itp.height_spin.setValue(48)
    itp.dpi_spin.setValue(96)
    itp.rotation_combo.setCurrentIndex(1)
    itp.grayscale_check.setChecked(True)
    itp._process_batch()
    itp._extract_gif()
    assert full_gui_ctx.task_manager.wait_all(timeout=15.0)

    # 3. PdfToolsPage: merge, split, extract, reorder, remove, pdf_to_images, images_to_pdf
    pdf_p = window.pdf_page
    pdf_p.output_picker.set_dir(out_dir)
    pdf_p.drop_list.add_paths([img1, img2])
    pdf_p._run_images_to_pdf()
    assert full_gui_ctx.task_manager.wait_all(timeout=10.0)
    base_pdf = next(out_dir.glob("*.pdf"))

    pdf_p.drop_list.clear()
    pdf_p.drop_list.add_paths([base_pdf])
    # Duplica para merge
    base_pdf2 = tmp_path / "copia.pdf"
    base_pdf2.write_bytes(base_pdf.read_bytes())
    pdf_p.drop_list.add_paths([base_pdf2])
    pdf_p._run_merge()
    assert full_gui_ctx.task_manager.wait_all(timeout=10.0)

    merged_pdf = max(out_dir.glob("*merged*.pdf"), key=lambda p: p.stat().st_mtime)
    pdf_p.drop_list.clear()
    pdf_p.drop_list.add_paths([merged_pdf])
    pdf_p.page_spec_edit.setText("1")
    pdf_p._run_split()
    pdf_p._run_extract()
    pdf_p.page_spec_edit.setText("2,1")
    pdf_p._run_reorder()
    pdf_p.page_spec_edit.setText("1")
    pdf_p._run_remove()
    pdf_p._run_pdf_to_images()
    assert full_gui_ctx.task_manager.wait_all(timeout=15.0)

    # 4. CompressorPage com PDF
    comp = window.compressor_page
    comp.output_picker.set_dir(out_dir)
    comp.drop_list.add_paths([merged_pdf])
    comp._compress_all()
    assert full_gui_ctx.task_manager.wait_all(timeout=10.0)

    # 5. DownloaderPage: analyze + enqueue mockado
    dl_page = window.downloader_page
    dl_page.output_picker.set_dir(out_dir)
    monkeypatch.setattr(
        full_gui_ctx.downloader_engine,
        "analyze_url",
        lambda url: AnalyzedMedia(
            url=url,
            title="Video Teste",
            extractor="Youtube",
            available_heights=(720,),
            formats=(MediaFormatOption("22", "mp4", "720p", 720, 1280, 30.0, "avc1", "mp4a", 5_000_000, None, None, None),),
        ),
    )
    monkeypatch.setattr(
        full_gui_ctx.downloader_engine,
        "download",
        lambda _req, _ctx: TaskResult(output_paths=[img1], summary="Baixado mock"),
    )
    dl_page.url_edit.setText("https://www.youtube.com/watch?v=test123")
    dl_page._analyze_url()
    qtbot.waitUntil(lambda: dl_page._analyzed is not None, timeout=5000)
    dl_page._enqueue_download()
    assert full_gui_ctx.task_manager.wait_all(timeout=10.0)

    # 6. SettingsPage: export, import, reset, check updates, hardware probe, dep table
    sp = window.settings_page
    export_json = tmp_path / "exported_cfg.json"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_a, **_kw: (str(export_json), ""))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_a, **_kw: (str(export_json), ""))
    sp._export_settings()
    assert export_json.is_file()
    sp._import_settings()
    sp._reset_settings()
    # Garante teste 100% offline sem chamada externa ao GitHub durante o teste GUI
    sp.repo_slug_edit.setText("")
    sp._check_updates_async()
    sp._run_hw_probe_async()
    sp.refresh_dependencies_async()
    qtbot.waitUntil(lambda: sp.check_upd_btn.isEnabled() and sp.probe_gpu_btn.isEnabled(), timeout=8000)

    # 7. HomePage: refresh dependencies async
    window.home_page.refresh_dependencies_async()
    qtbot.waitUntil(lambda: window.home_page.refresh_deps_btn.isEnabled(), timeout=8000)

    # 8. ConverterPage: arquivos incompativeis (PNG + SRT nao tem destino comum) e opcoes avancadas
    srt_incompat = tmp_path / "incompat.srt"
    srt_incompat.write_text("1\n00:00:01,000 --> 00:00:02,000\nOi\n", encoding="utf-8")
    cp = window.converter_page
    cp.output_picker.set_dir(out_dir)
    cp.drop_list.add_paths([img1, srt_incompat])
    assert cp.convert_btn.isEnabled() is False
    cp.drop_list.clear()
    cp.drop_list.add_paths([img1])
    cp.apply_preset_by_id("image_web")
    assert cp.convert_btn.isEnabled() is True

    # Verifica drag-and-drop URL MIME valido
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(img2))])
    assert mime.hasUrls()


@pytest.mark.integration
def test_subtitle_extract_from_mkv_and_media_tools_page_video_audio(
    qtbot: Any,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(QMessageBox, "warning", lambda *_a, **_kw: QMessageBox.StandardButton.Ok)
    root = Path(__file__).resolve().parents[2]
    ctx = AppContext(base_override=tmp_path / "sub_mkv_data", portable=True)
    # Permite descobrir .tools do workspace dev
    ctx.dep_manager = DependencyManager(
        AppPaths(
            root_dir=root,
            data_dir=ctx.paths.data_dir,
            config_dir=ctx.paths.config_dir,
            logs_dir=ctx.paths.logs_dir,
            cache_dir=ctx.paths.cache_dir,
            tools_dir=ctx.paths.tools_dir,
            temp_dir=ctx.paths.temp_dir,
            db_path=ctx.paths.db_path,
            default_output_dir=ctx.paths.default_output_dir,
            is_portable=True,
        )
    )
    ctx.conversion_service.video_engine._dep_manager = ctx.dep_manager
    ctx.conversion_service.audio_engine._dep_manager = ctx.dep_manager
    ctx.conversion_service.subtitle_engine._dep_manager = ctx.dep_manager
    ctx.hw_detector._dep_manager = ctx.dep_manager

    ff = ctx.dep_manager.detect_one("ffmpeg")
    if not ff.is_available or ff.executable_path is None:
        ctx.shutdown()
        pytest.skip("FFmpeg não disponível.")

    try:
        from mediaforge.security.subprocess_runner import run_subprocess

        vid = tmp_path / "v.mp4"
        srt = tmp_path / "s.srt"
        srt.write_text("1\n00:00:00,100 --> 00:00:00,900\nLegenda embutida!\n", encoding="utf-8")
        res = run_subprocess(
            [
                str(ff.executable_path),
                "-hide_banner",
                "-y",
                "-f",
                "lavfi",
                "-i",
                "testsrc=size=320x180:rate=20:duration=1",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=440:sample_rate=44100:duration=1",
                "-c:v",
                "mpeg4",
                "-c:a",
                "aac",
                "-shortest",
                str(vid),
            ],
            timeout=20.0,
        )
        assert res.returncode == 0

        out_dir = tmp_path / "mt_out"
        out_dir.mkdir()
        window = MainWindow(ctx, defer_startup_probes=True)
        qtbot.addWidget(window)
        mt = window.media_tools_page
        mt.output_picker.set_dir(out_dir)
        mt.drop_list.add_paths([vid])
        mt.sub_embed_edit.setText(str(srt))
        mt._run_subtitle_embed()
        mt._run_extract_audio()
        mt._run_video_edit()
        assert ctx.task_manager.wait_all(timeout=25.0)

        mkv_with_sub = next(out_dir.glob("*_legendado*.mkv"))
        mt.drop_list.clear()
        mt.drop_list.add_paths([mkv_with_sub])
        mt._run_subtitle_extract()
        assert ctx.task_manager.wait_all(timeout=15.0)
        extracted_subs = list(out_dir.glob("*_legenda_*.srt"))
        assert len(extracted_subs) == 1
        assert "Legenda embutida" in extracted_subs[0].read_text(encoding="utf-8")

        # Testa audio effects e join na pagina
        mp3 = next(out_dir.glob("*.mp3"))
        mp3_copy = tmp_path / "v2.mp3"
        mp3_copy.write_bytes(mp3.read_bytes())
        mt.drop_list.clear()
        mt.drop_list.add_paths([mp3, mp3_copy])
        mt._run_audio_effects()
        mt._run_audio_join()
        assert ctx.task_manager.wait_all(timeout=20.0)
    finally:
        ctx.shutdown()
