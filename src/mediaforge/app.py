"""Bootstrap oficial da aplicacao desktop MediaForge."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import threading
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from mediaforge import __app_name__, __version__
from mediaforge.core.constants import InterfaceMode, TaskState, TaskType, ThemeMode
from mediaforge.models.task import TaskItem, TaskProgress, TaskResult
from mediaforge.services.app_context import AppContext
from mediaforge.services.task_manager import TaskContext
from mediaforge.ui.main_window import MainWindow
from mediaforge.ui.themes.theme_manager import apply_theme


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="mediaforge", description="MediaForge Desktop")
    parser.add_argument("--version", action="store_true", help="Exibe a versão do MediaForge e sai.")
    parser.add_argument("--portable", action="store_true", help="Força execução em modo portátil.")
    parser.add_argument(
        "--smoke-test",
        action="store_true",
        help="Inicia a interface, valida ambos os modos e encerra com código 0 (uso em CI/build).",
    )
    parser.add_argument(
        "--screenshots-dir",
        type=str,
        default="",
        help="Salva capturas reais dos modos Simples, Avançado e Comparação no diretório informado e sai.",
    )
    parser.add_argument(
        "--self-test-dir",
        type=str,
        default="",
        help="Executa conversões reais (vídeo, áudio, imagem, documento, PDF, arquivo) para validação E2E do executável.",
    )
    return parser.parse_args(argv)


def _run_packaged_self_test(ctx: AppContext, work_dir: Path) -> int:
    """Executa verificacao real ponta-a-ponta dentro do proprio binario empacotado."""
    from docx import Document  # noqa: PLC0415
    from PIL import Image  # noqa: PLC0415
    from pypdf import PdfReader  # noqa: PLC0415

    from mediaforge.engines.media.ffprobe import probe_media  # noqa: PLC0415
    from mediaforge.security.subprocess_runner import run_subprocess  # noqa: PLC0415

    work_dir.mkdir(parents=True, exist_ok=True)
    out = work_dir / "out"
    out.mkdir(parents=True, exist_ok=True)
    cs = ctx.conversion_service
    dm = ctx.dep_manager
    deps = dm.detect_all()

    def _ctx(name: str) -> TaskContext:
        return TaskContext(TaskItem(title=name, task_type=TaskType.CONVERSION), threading.Event(), lambda _: None)

    summary: dict[str, object] = {
        "version": __version__,
        "frozen": bool(getattr(sys, "frozen", False)),
        "portable": ctx.paths.is_portable,
        "ffmpeg": deps["ffmpeg"].is_available,
        "ffprobe": deps["ffprobe"].is_available,
        "deno": deps["deno"].is_available,
        "yt_dlp": deps["yt-dlp"].is_available,
        "checks": {},
    }
    checks: dict[str, str] = {}

    # 1. Imagem PNG -> JPG & WEBP
    png = work_dir / "img.png"
    Image.new("RGBA", (96, 96), (37, 99, 235, 200)).save(png)
    jpg_res = cs.convert_sync(png, out, "jpg", {"quality": 85}, _ctx("img-jpg"))
    webp_res = cs.convert_sync(png, out, "webp", {"quality": 84}, _ctx("img-webp"))
    checks["image"] = f"OK ({jpg_res.output_paths[0].name}, {webp_res.output_paths[0].name})"

    # 2. Documento DOCX -> PDF + PDF Merge
    docx_p = work_dir / "doc.docx"
    d = Document()
    d.add_heading("MediaForge E2E", level=1)
    d.add_paragraph("Validação real dentro do executável empacotado.")
    d.save(str(docx_p))
    pdf1 = cs.convert_sync(docx_p, out, "pdf", {}, _ctx("docx-pdf")).output_paths[0]
    pdf2 = work_dir / "doc_copy.pdf"
    pdf2.write_bytes(pdf1.read_bytes())
    merged = cs.pdf_engine.merge_pdfs([pdf1, pdf2], out, {}, _ctx("pdf-merge")).output_paths[0]
    assert len(PdfReader(str(merged)).pages) == 2
    checks["document_and_pdf"] = f"OK ({merged.name}, 2 pages)"

    # 3. Arquivo compactado ZIP -> 7Z
    z_res = cs.archive_engine.create_archive([png, docx_p], out, "zip", {}, _ctx("zip"))
    z7_res = cs.convert_sync(z_res.output_paths[0], out, "7z", {}, _ctx("zip-7z"))
    ok_arc, _ = cs.archive_engine.verify_integrity(z7_res.output_paths[0])
    assert ok_arc
    checks["archive"] = f"OK ({z7_res.output_paths[0].name})"

    # 4. Video e Audio reais (quando FFmpeg disponivel no bundle)
    if deps["ffmpeg"].is_available and deps["ffprobe"].is_available:
        ff = str(dm.require_executable("ffmpeg"))
        ffp = dm.require_executable("ffprobe")
        mp4 = work_dir / "sample.mp4"
        run_subprocess(
            [
                ff,
                "-y",
                "-f",
                "lavfi",
                "-i",
                "testsrc=duration=1.0:size=320x240:rate=24",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=440:duration=1.0:sample_rate=44100",
                "-c:v",
                "libopenh264",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                str(mp4),
            ]
        )
        mkv = cs.convert_sync(mp4, out, "mkv", {"hardware_backend": "cpu"}, _ctx("vid-mkv")).output_paths[0]
        assert probe_media(mkv, ffp).video_streams
        mp3 = cs.convert_sync(mp4, out, "mp3", {}, _ctx("vid-mp3")).output_paths[0]
        assert probe_media(mp3, ffp).audio_streams
        checks["video_and_audio"] = f"OK ({mkv.name}, {mp3.name})"
    else:
        checks["video_and_audio"] = "SKIPPED (ffmpeg missing)"

    summary["checks"] = checks
    (work_dir / "e2e_report.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return 0


def _capture_screenshots(window: MainWindow, out_dir: Path) -> None:
    """Captura telas reais organizadas em simple/, advanced/ e comparison/ sem expor caminhos pessoais."""
    from PIL import Image  # noqa: PLC0415

    simple_dir = out_dir / "simple"
    adv_dir = out_dir / "advanced"
    comp_dir = out_dir / "comparison"
    for d in (out_dir, simple_dir, adv_dir, comp_dir):
        d.mkdir(parents=True, exist_ok=True)

    app = QApplication.instance()
    neutral_out = Path("Documents/MediaForge/Output")
    prev_default_out = window._ctx.settings.default_output_dir
    window._ctx.settings.default_output_dir = str(neutral_out)
    for page in (
        window.converter_page,
        window.downloader_page,
        window.compressor_page,
        window.pdf_page,
        window.image_tools_page,
        window.media_tools_page,
        window.archives_page,
        window.simple_converter_page,
        window.simple_downloader_page,
        window.simple_tools_page,
        window.simple_settings_page,
    ):
        page.output_picker.set_dir(neutral_out)
    window.settings_page.default_out_picker.set_dir(neutral_out)

    deps = window._ctx.dep_manager.detect_all()
    window.home_page._render_dependencies(deps)
    window.settings_page._populate_dep_table(deps)
    window.diagnostics_page.refresh_report()

    def _grab(target_path: Path) -> None:
        if app is not None:
            app.processEvents()
        window.grab().save(str(target_path), "PNG")

    with tempfile.TemporaryDirectory(prefix="mf_shot_") as tmp:
        sample_img = Path(tmp) / "foto_ferias.png"
        Image.new("RGBA", (128, 128), (37, 99, 235, 220)).save(sample_img)
        sample_doc = Path(tmp) / "contrato.txt"
        sample_doc.write_text("MediaForge demo\n", encoding="utf-8")

        # --- MODO SIMPLES ---
        window.set_interface_mode(InterfaceMode.SIMPLE, persist=False)
        window.apply_theme_mode(ThemeMode.LIGHT.value)

        window.navigate_simple("home")
        _grab(simple_dir / "home_light.png")
        _grab(comp_dir / "simple_home_light.png")

        window.apply_theme_mode(ThemeMode.DARK.value)
        _grab(simple_dir / "home_dark.png")
        _grab(out_dir / "home_dark.png")
        _grab(comp_dir / "simple_home_dark.png")

        window.navigate_simple("converter")
        window.simple_converter_page.clear_files()
        _grab(simple_dir / "converter_empty.png")

        window.simple_converter_page.add_files([sample_img, sample_doc])
        _grab(simple_dir / "converter_with_files.png")
        _grab(out_dir / "converter_dark.png")

        window.navigate_simple("downloader")
        _grab(simple_dir / "downloader.png")
        _grab(out_dir / "downloader_dark.png")

        window.navigate_simple("tools")
        _grab(simple_dir / "more_tools.png")

        window.navigate_simple("settings")
        window.simple_settings_page.output_picker.set_dir(neutral_out)
        window.apply_theme_mode(ThemeMode.LIGHT.value)
        _grab(simple_dir / "settings.png")

        # Estados reais de operacao em andamento e concluida na fila compartilhada
        window.apply_theme_mode(ThemeMode.DARK.value)
        window.navigate_simple("converter")
        running_task = TaskItem(
            task_id="demo-run",
            title="foto_ferias.png → JPG",
            task_type=TaskType.CONVERSION,
            state=TaskState.RUNNING,
            progress=TaskProgress(percent=62.0, message="Convertendo..."),
        )
        window.queue_panel.upsert_task(running_task)
        _grab(simple_dir / "operation_running.png")

        done_task = TaskItem(
            task_id="demo-run",
            title="foto_ferias.png → JPG",
            task_type=TaskType.CONVERSION,
            state=TaskState.COMPLETED,
            progress=TaskProgress(percent=100.0, message="Concluído"),
            result=TaskResult(output_paths=[sample_img], summary="Salvo em foto_ferias.jpg"),
        )
        window.queue_panel.upsert_task(done_task)
        _grab(simple_dir / "operation_completed.png")
        window.queue_panel.remove_task("demo-run")
        window.queue_panel.result_banner.setVisible(False)
        window.queue_panel._refresh_summary()

        # --- MODO AVANCADO ---
        window.set_interface_mode(InterfaceMode.ADVANCED, persist=False)
        window.apply_theme_mode(ThemeMode.DARK.value)

        window.navigate_to("home")
        _grab(adv_dir / "home_dark.png")
        _grab(comp_dir / "advanced_home_dark.png")

        window.navigate_to("converter")
        _grab(adv_dir / "converter_params.png")

        window.navigate_to("downloads")
        _grab(adv_dir / "downloader.png")

        window.apply_theme_mode(ThemeMode.LIGHT.value)
        window.navigate_to("pdf")
        _grab(adv_dir / "pdf_tools_light.png")
        _grab(out_dir / "pdf_tools_light.png")
        _grab(comp_dir / "advanced_light.png")

        window.apply_theme_mode(ThemeMode.DARK.value)
        window.navigate_to("diagnostics")
        _grab(adv_dir / "diagnostics.png")

        window.apply_theme_mode(ThemeMode.LIGHT.value)
        window.navigate_to("settings")
        window.settings_page.tabs.setCurrentIndex(1)
        _grab(adv_dir / "dependencies.png")
        window.settings_page.tabs.setCurrentIndex(0)
        window.settings_page.default_out_picker.set_dir(neutral_out)
        _grab(adv_dir / "settings_light.png")
        _grab(out_dir / "settings_light.png")
    window._ctx.settings.default_output_dir = prev_default_out


def main(argv: list[str] | None = None) -> int:
    """Ponto de entrada principal da interface desktop."""
    args = _parse_args(argv)
    if args.version:
        print(f"{__app_name__} {__version__}")
        return 0

    if args.self_test_dir:
        ctx = AppContext(portable=True if args.portable else None)
        try:
            return _run_packaged_self_test(ctx, Path(args.self_test_dir).expanduser().resolve())
        finally:
            ctx.shutdown()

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
            try:
                _capture_screenshots(window, out_dir)
            finally:
                window.close()

        QTimer.singleShot(500, _do_shots)
    elif args.smoke_test:
        def _do_smoke() -> None:
            # Valida Modo Simples
            window.set_interface_mode(InterfaceMode.SIMPLE, persist=False)
            for s_route in ("home", "converter", "downloader", "tools", "history", "settings"):
                window.navigate_simple(s_route)
                app.processEvents()
            # Valida alternancia e todas as telas do Modo Avancado
            window.set_interface_mode(InterfaceMode.ADVANCED, persist=False)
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
                "diagnostics",
                "settings",
                "about",
            ):
                window.navigate_to(route)
                app.processEvents()
            # Retorna ao Modo Simples
            window.set_interface_mode(InterfaceMode.SIMPLE, persist=False)
            app.processEvents()
            window.close()

        QTimer.singleShot(150, _do_smoke)

    return app.exec()
