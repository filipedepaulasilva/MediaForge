"""Testes unitarios abrangentes de servicos, motores, parsers e utilitarios (M7)."""

from __future__ import annotations

import hashlib
import io
import sys
import zipfile
from pathlib import Path
from typing import Any

import pytest
from PIL import Image
from pypdf import PdfWriter

from mediaforge.core.constants import HardwareBackend, TaskType
from mediaforge.core.errors import ConversionError, DependencyMissingError, SecurityError, ValidationError
from mediaforge.core.events import EventBus
from mediaforge.core.logging_setup import configure_logging
from mediaforge.core.paths import AppPaths
from mediaforge.core.presets import ConversionPreset
from mediaforge.engines.archives.archive_engine import ArchiveEngine
from mediaforge.engines.documents.ocr_engine import OcrEngine
from mediaforge.engines.documents.pdf_engine import parse_page_spec
from mediaforge.engines.documents.spreadsheet_engine import SpreadsheetEngine
from mediaforge.engines.media.ffmpeg_progress import FfmpegProgressParser
from mediaforge.engines.media.ffprobe import _parse_fps, probe_media
from mediaforge.models.dependency import DependencyStatus
from mediaforge.models.task import TaskItem, TaskResult
from mediaforge.services.dependency_manager import DependencyManager
from mediaforge.services.hardware_detector import HardwareDetector
from mediaforge.services.task_manager import TaskContext, TaskManager
from mediaforge.services.update_service import ReleaseAssetInfo, UpdateService
from mediaforge.utilities.formatters import format_bytes, format_duration, format_speed


def _ctx() -> TaskContext:
    import threading

    return TaskContext(TaskItem(title="T", task_type=TaskType.CONVERSION), threading.Event(), lambda _: None)


@pytest.mark.unit
def test_formatters_and_paths_and_logging(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert format_bytes(None) == "—"
    assert format_bytes(512) == "512 B"
    assert format_bytes(2048) == "2.0 KB"
    assert format_bytes(5 * 1024 * 1024) == "5.0 MB"
    assert format_speed(None) == "—"
    assert format_speed(1024.0) == "1.0 KB/s"
    assert format_duration(None) == "—"
    assert format_duration(65) == "01:05"
    assert format_duration(3665) == "01:01:05"

    monkeypatch.setenv("MEDIAFORGE_DATA_DIR", str(tmp_path / "env_data"))
    p = AppPaths.resolve()
    assert p.data_dir == (tmp_path / "env_data").resolve()

    log_f = configure_logging(tmp_path / "logs_c", enable_console=True)
    assert log_f.is_file()

    preset = ConversionPreset.from_dict(
        {
            "preset_id": "p1",
            "name": "Custom",
            "category": "image",
            "target_format": "webp",
            "options": {"quality": 80},
        }
    )
    assert preset.to_dict()["preset_id"] == "p1"


@pytest.mark.unit
def test_ffmpeg_progress_and_ffprobe_parsers(tmp_path: Path) -> None:
    parser = FfmpegProgressParser(total_duration_seconds=10.0)
    assert parser.parse_progress_line("sem_igual") is None
    assert parser.parse_progress_line("out_time_us=5000000") is None
    assert parser.parse_progress_line("speed=2.5x") is None
    snap = parser.parse_progress_line("progress=continue")
    assert snap is not None
    assert snap.percent == pytest.approx(50.0)
    assert snap.speed_text == "2.5x"

    end_snap = parser.parse_progress_line("progress=end")
    assert end_snap is not None
    assert end_snap.ended is True
    assert end_snap.percent == 99.0

    # Fallback stderr
    s_snap = parser.parse_stderr_line("frame=120 fps=30 time=00:00:07.50 bitrate=500kbits/s speed=1.8x")
    assert s_snap is not None
    assert s_snap.percent == pytest.approx(75.0)
    assert s_snap.speed_text == "1.8x"
    assert parser.parse_stderr_line("linha comum") is None

    # Sem duracao total -> nao inventa percentual
    no_total = FfmpegProgressParser(None)
    no_total.parse_progress_line("out_time_us=2000000")
    s2 = no_total.parse_progress_line("progress=continue")
    assert s2 is not None
    assert s2.percent is None

    assert _parse_fps("30000/1001") == pytest.approx(29.97, abs=0.01)
    assert _parse_fps("0/0") is None
    assert _parse_fps("25") == 25.0
    assert _parse_fps("invalid") is None

    with pytest.raises(ConversionError):
        probe_media(tmp_path / "nao_existe.mp4", Path(sys.executable))


@pytest.mark.unit
def test_pdf_page_spec_edge_cases() -> None:
    assert parse_page_spec("", 4) == [0, 1, 2, 3]
    assert parse_page_spec("1-2,4", 5) == [0, 1, 3]
    with pytest.raises(ValidationError):
        parse_page_spec("1", 0)
    with pytest.raises(ValidationError):
        parse_page_spec("3-1", 5)
    with pytest.raises(ValidationError):
        parse_page_spec("abc", 5)
    with pytest.raises(ValidationError):
        parse_page_spec("9", 5)


@pytest.mark.unit
def test_update_service_unconfigured_configured_and_verified_download(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    svc = UpdateService()
    unconf = svc.check_for_updates()
    assert unconf.configured is False
    assert unconf.update_available is False

    svc.set_repo_slug("invalid slug")
    with pytest.raises(ValidationError):
        svc.check_for_updates()

    svc.set_repo_slug("mediaforge-org/MediaForge")
    payload_bytes = b"mediaforge-release-binary"
    sha_hex = hashlib.sha256(payload_bytes).hexdigest()

    class _FakeResp:
        def __init__(self, json_data: dict[str, Any] | None = None, raw: bytes = b"") -> None:
            self._json = json_data
            self._raw = raw
            self.headers: dict[str, str] = {"Content-Length": str(len(raw))}

        def __enter__(self) -> _FakeResp:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, Any]:
            return self._json or {}

        def iter_content(self, chunk_size: int = 8192) -> list[bytes]:
            return [self._raw]

    def _fake_get(url: str, **_kwargs: Any) -> _FakeResp:
        if "api.github.com" in url:
            return _FakeResp(
                json_data={
                    "tag_name": "v2.0.0",
                    "html_url": "https://github.com/mediaforge-org/MediaForge/releases/tag/v2.0.0",
                    "body": "Melhorias gerais.",
                    "assets": [
                        {
                            "name": "MediaForge-v2.0.0-portable.zip",
                            "browser_download_url": "https://github.com/mediaforge-org/MediaForge/releases/download/v2.0.0/MediaForge-v2.0.0-portable.zip",
                            "size": len(payload_bytes),
                        }
                    ],
                }
            )
        return _FakeResp(raw=payload_bytes)

    monkeypatch.setattr("requests.get", _fake_get)
    res = svc.check_for_updates()
    assert res.update_available is True
    assert res.latest_version == "2.0.0"
    assert len(res.assets) == 1

    # Download verificado por SHA-256
    downloaded = svc.download_release_asset(res.assets[0], tmp_path, expected_sha256=sha_hex)
    assert downloaded.read_bytes() == payload_bytes

    # SHA-256 incorreto rejeita e apaga arquivo
    with pytest.raises(SecurityError):
        svc.download_release_asset(res.assets[0], tmp_path / "bad", expected_sha256="0" * 64)

    # Host nao-GitHub bloqueado
    evil_asset = ReleaseAssetInfo("evil.exe", "https://evil.example.com/evil.exe", 10)
    with pytest.raises(SecurityError):
        svc.download_release_asset(evil_asset, tmp_path)


@pytest.mark.unit
def test_dependency_manager_custom_paths_official_zip_and_errors(
    dep_manager: DependencyManager,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert len(dep_manager.list_specs()) >= 10
    with pytest.raises(ValidationError):
        dep_manager.set_custom_path("inexistente", "x")

    # Caminho invalido
    bad = dep_manager.set_custom_path("pandoc", str(tmp_path / "nao_existe.exe"))
    assert bad.status == DependencyStatus.INVALID

    # Limpa caminho customizado
    dep_manager.set_custom_path("pandoc", "")
    with pytest.raises(DependencyMissingError):
        dep_manager.require_executable("calibre")

    # Bloqueio de host nao oficial
    with pytest.raises(SecurityError):
        dep_manager.install_zip_from_official_url(
            dep_key="deno",
            url="https://unofficial.example.com/deno.zip",
        )

    # Teste de install_zip_from_official_url com ZIP valido e SHA-256
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("readme.txt", "ok")
    zip_bytes = buf.getvalue()
    sha = hashlib.sha256(zip_bytes).hexdigest()

    class _FakeStream:
        headers = {"Content-Length": str(len(zip_bytes))}

        def __enter__(self) -> _FakeStream:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def raise_for_status(self) -> None:
            return None

        def iter_content(self, chunk_size: int = 1024) -> list[bytes]:
            return [zip_bytes]

    monkeypatch.setattr("requests.get", lambda *_a, **_kw: _FakeStream())
    progress_calls: list[float] = []
    dep_manager.install_zip_from_official_url(
        dep_key="deno",
        url="https://github.com/denoland/deno/releases/download/v2.0.0/deno.zip",
        expected_sha256=sha,
        progress_cb=lambda pct, _msg: progress_calls.append(pct),
    )
    assert progress_calls[-1] == 100.0
    assert isinstance(dep_manager.summary_dict(), dict)
    assert "PATH" in dep_manager.get_env_with_tools()


@pytest.mark.unit
def test_ocr_engine_with_mocked_tesseract_and_language_validation(
    dep_manager: DependencyManager,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ocr = OcrEngine(dep_manager)
    assert isinstance(ocr.list_installed_languages(), list)

    with pytest.raises(ValidationError):
        ocr.install_language_pack("por;rm -rf")

    # Mock de execucao Tesseract para TXT e PDF pesquisavel
    fake_img = tmp_path / "scan.png"
    Image.new("RGB", (100, 50), (255, 255, 255)).save(fake_img, format="PNG")

    monkeypatch.setattr(dep_manager, "require_executable", lambda _k: Path(sys.executable))

    def _fake_run(cmd: list[str], **_kw: Any) -> Any:
        out_base = Path(cmd[2])
        if "pdf" in cmd:
            w = PdfWriter()
            w.add_blank_page(200, 200)
            with Path(f"{out_base}.pdf").open("wb") as fh:
                w.write(fh)
        else:
            Path(f"{out_base}.txt").write_text("Texto reconhecido por OCR.", encoding="utf-8")

        class _Res:
            returncode = 0
            stdout = ""
            stderr = ""

        return _Res()

    monkeypatch.setattr("mediaforge.engines.documents.ocr_engine.run_subprocess", _fake_run)

    res_txt = ocr.run_ocr(fake_img, tmp_path / "out", languages="por+eng", output_format="txt", ctx=_ctx())
    assert "OCR" in res_txt.output_paths[0].read_text(encoding="utf-8")

    res_pdf = ocr.run_ocr(fake_img, tmp_path / "out", languages="por", output_format="pdf", ctx=_ctx())
    assert res_pdf.output_paths[0].suffix == ".pdf"


@pytest.mark.unit
def test_archive_all_tar_bz2_xz_gz_and_ods_spreadsheet(
    dep_manager: DependencyManager,
    tmp_path: Path,
) -> None:
    arc = ArchiveEngine(dep_manager)
    f = tmp_path / "doc.txt"
    f.write_text("Conteudo de teste MediaForge", encoding="utf-8")

    # TAR, BZ2, XZ, GZ arquivo unico + listagem + integridade + extracao
    for fmt in ("tar", "gz", "bz2", "xz"):
        created = arc.create_archive([f], tmp_path / "arc_out", fmt, {"archive_name": f"one_{fmt}"}, _ctx())
        out_p = created.output_paths[0]
        assert len(arc.list_contents(out_p)) >= 1
        ok, _ = arc.verify_integrity(out_p)
        assert ok is True
        ext = arc.extract_archive(out_p, tmp_path / f"ext_{fmt}", {}, _ctx())
        assert len(ext.output_paths) == 1

    # 7Z com senha + extracao
    z7_pwd = arc.create_archive([f], tmp_path / "arc_out", "7z", {"archive_name": "sec7", "password": "abc"}, _ctx())
    ext7 = arc.extract_archive(z7_pwd.output_paths[0], tmp_path / "ext_7z", {"password": "abc"}, _ctx())
    assert len(ext7.output_paths) == 1

    # ODS minimo valido -> CSV e XLSX
    ods_path = tmp_path / "planilha.ods"
    with zipfile.ZipFile(ods_path, "w") as zf:
        zf.writestr(
            "content.xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
            'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
            'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">'
            '<office:body><office:spreadsheet><table:table table:name="Aba1">'
            '<table:table-row><table:table-cell><text:p>Nome</text:p></table:table-cell>'
            '<table:table-cell><text:p>Valor</text:p></table:table-cell></table:table-row>'
            '<table:table-row><table:table-cell><text:p>ItemA</text:p></table:table-cell>'
            '<table:table-cell><text:p>42</text:p></table:table-cell></table:table-row>'
            "</table:table></office:spreadsheet></office:body></office:document-content>",
        )
    ss = SpreadsheetEngine(dep_manager)
    assert ss.list_sheets(ods_path) == ["Aba1"]
    csv_r = ss.convert(ods_path, tmp_path / "ods_out", "csv", {}, _ctx())
    assert "ItemA,42" in csv_r.output_paths[0].read_text(encoding="utf-8")


@pytest.mark.unit
def test_task_manager_extra_controls_and_hardware_fallback(dep_manager: DependencyManager) -> None:
    bus = EventBus()
    tm = TaskManager(event_bus=bus, max_concurrent_tasks=1)
    try:
        tm.set_max_concurrent_tasks(3)
        assert tm.max_concurrent_tasks == 3
        assert tm.overall_progress() is None

        t = TaskItem(title="Rapida", task_type=TaskType.CONVERSION)
        tm.submit(t, lambda _i, _c: TaskResult(summary="ok"))
        assert tm.wait_all(timeout=5.0)
        assert tm.overall_progress() == 100.0
        assert tm.remove_task(t.task_id) is True

        t2 = TaskItem(title="Limpar", task_type=TaskType.CONVERSION)
        tm.submit(t2, lambda _i, _c: TaskResult(summary="ok2"))
        assert tm.wait_all(timeout=5.0)
        assert tm.clear_finished() == 1
    finally:
        tm.shutdown()

    # HardwareDetector sem FFmpeg disponivel
    hw = HardwareDetector(dep_manager)
    enc, backend, note = hw.resolve_video_encoder(
        "h264",
        preferred_backend=HardwareBackend.QSV,
        allow_cpu_fallback=False,
    )
    assert enc is None
    assert backend == HardwareBackend.QSV
    assert "fallback" in note.lower() or "indisponível" in note.lower() or "disponível" in note.lower()
