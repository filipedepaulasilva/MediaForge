"""Auditoria parametrizada M10: conversoes reais com validacao independente e preservacao de originais."""

from __future__ import annotations

import hashlib
import threading
import zipfile
from pathlib import Path

import openpyxl
import pytest
from docx import Document
from PIL import Image
from pptx import Presentation
from pypdf import PdfReader

from mediaforge.core.constants import HardwareBackend, TaskType
from mediaforge.core.events import EventBus
from mediaforge.core.format_registry import DEFAULT_FORMAT_REGISTRY, SupportStatus
from mediaforge.core.paths import AppPaths
from mediaforge.engines.media.ffprobe import probe_media
from mediaforge.models.task import TaskItem
from mediaforge.security.subprocess_runner import run_subprocess
from mediaforge.services.conversion_service import ConversionService
from mediaforge.services.dependency_manager import DependencyManager
from mediaforge.services.hardware_detector import HardwareDetector
from mediaforge.services.task_manager import TaskContext, TaskManager


def _sha256_bytes(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _ctx(title: str = "m10") -> TaskContext:
    return TaskContext(TaskItem(title=title, task_type=TaskType.CONVERSION), threading.Event(), lambda _: None)


@pytest.fixture(scope="module")
def m10_services(tmp_path_factory: pytest.TempPathFactory) -> tuple[ConversionService, DependencyManager, HardwareDetector]:
    root = Path(__file__).resolve().parents[2]
    data = tmp_path_factory.mktemp("m10_services")
    paths = AppPaths.resolve(base_override=data, portable=True, app_root=root)
    dm = DependencyManager(paths)
    dm.detect_all()
    hw = HardwareDetector(dm)
    hw.get_capabilities(force_refresh=True)
    tm = TaskManager(event_bus=EventBus(), max_concurrent_tasks=2)
    cs = ConversionService(task_manager=tm, dep_manager=dm, hw_detector=hw)
    yield cs, dm, hw
    tm.shutdown()


@pytest.fixture(scope="module")
def synthetic_video_mp4(
    tmp_path_factory: pytest.TempPathFactory,
    m10_services: tuple[ConversionService, DependencyManager, HardwareDetector],
) -> Path:
    _, dm, _ = m10_services
    ff = dm.detect_one("ffmpeg")
    if not ff.is_available or ff.executable_path is None:
        pytest.skip("FFmpeg indisponível no ambiente de teste.")
    out_dir = tmp_path_factory.mktemp("m10_vid")
    mp4 = out_dir / "origem_m10.mp4"
    res = run_subprocess(
        [
            str(ff.executable_path),
            "-y",
            "-f",
            "lavfi",
            "-i",
            "testsrc=duration=1.2:size=320x240:rate=24",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=1.2:sample_rate=44100",
            "-c:v",
            "libopenh264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            str(mp4),
        ]
    )
    assert res.returncode == 0
    return mp4


@pytest.fixture(scope="module")
def synthetic_audio_wav(
    tmp_path_factory: pytest.TempPathFactory,
    m10_services: tuple[ConversionService, DependencyManager, HardwareDetector],
) -> Path:
    _, dm, _ = m10_services
    ff = dm.detect_one("ffmpeg")
    if not ff.is_available or ff.executable_path is None:
        pytest.skip("FFmpeg indisponível no ambiente de teste.")
    out_dir = tmp_path_factory.mktemp("m10_aud")
    wav = out_dir / "origem_m10.wav"
    res = run_subprocess(
        [
            str(ff.executable_path),
            "-y",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=1.2:sample_rate=44100",
            "-c:a",
            "pcm_s16le",
            str(wav),
        ]
    )
    assert res.returncode == 0
    return wav


@pytest.mark.integration
@pytest.mark.parametrize("target_ext", ["mp4", "mkv", "avi", "mov", "webm", "wmv", "flv", "mpeg", "m4v", "ts", "3gp", "ogv"])
def test_m10_video_all_containers_cpu_and_ffprobe(
    target_ext: str,
    synthetic_video_mp4: Path,
    m10_services: tuple[ConversionService, DependencyManager, HardwareDetector],
    tmp_path: Path,
) -> None:
    cs, dm, _ = m10_services
    orig_hash = _sha256_bytes(synthetic_video_mp4)
    res = cs.convert_sync(
        synthetic_video_mp4,
        tmp_path,
        target_ext,
        {"hardware_backend": HardwareBackend.CPU.value, "crf": 26},
        _ctx(f"vid->{target_ext}"),
    )
    out_file = res.output_paths[0]
    assert out_file.is_file()
    assert out_file.suffix.lstrip(".") == target_ext
    info = probe_media(out_file, dm.require_executable("ffprobe"))
    assert info.video_streams
    assert info.primary_video is not None
    assert info.primary_video.width == 320
    assert (info.duration_seconds or 0.0) >= 0.8
    assert _sha256_bytes(synthetic_video_mp4) == orig_hash


@pytest.mark.integration
def test_m10_video_mov_webm_avi_to_mp4_and_remux_and_runtime_gpu_fallback(
    synthetic_video_mp4: Path,
    m10_services: tuple[ConversionService, DependencyManager, HardwareDetector],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cs, dm, hw = m10_services
    ffp = dm.require_executable("ffprobe")
    for mid_ext in ("mov", "webm", "avi"):
        mid = cs.convert_sync(synthetic_video_mp4, tmp_path, mid_ext, {"hardware_backend": "cpu"}, _ctx()).output_paths[0]
        back = cs.convert_sync(mid, tmp_path, "mp4", {}, _ctx()).output_paths[0]
        assert probe_media(back, ffp).video_streams

    remuxed = cs.convert_sync(synthetic_video_mp4, tmp_path, "mkv", {"remux": True}, _ctx()).output_paths[0]
    assert probe_media(remuxed, ffp).video_streams

    # Valida que encoder CPU com segfault/falha (ex: libkvazaar) nunca e retornado pelo HardwareDetector
    caps = hw.get_capabilities()
    if "libkvazaar" in caps.failed_cpu_encoders:
        enc_cpu, _, _ = hw.resolve_video_encoder("hevc", preferred_backend=HardwareBackend.CPU)
        assert enc_cpu != "libkvazaar"

    # Valida fallback automatico de runtime GPU -> CPU quando GPU falha com um video real
    calls: list[list[str]] = []
    real_run = run_subprocess

    def _fail_gpu_once(cmd: list[str], **kwargs: object) -> object:
        calls.append(list(cmd))
        if len(calls) == 1 and any(tok.endswith(("_nvenc", "_amf", "_qsv")) for tok in cmd):
            from mediaforge.security.subprocess_runner import SubprocessResult  # noqa: PLC0415

            return SubprocessResult(
                command=cmd,
                returncode=1,
                stdout="",
                stderr="Simulated NVENC runtime error",
                duration_seconds=0.1,
            )
        return real_run(cmd, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr("mediaforge.engines.media.video_engine.run_subprocess", _fail_gpu_once)
    if caps.recommended_backend != HardwareBackend.CPU:
        fb_res = cs.convert_sync(
            synthetic_video_mp4,
            tmp_path,
            "mp4",
            {"hardware_backend": caps.recommended_backend.value, "allow_cpu_fallback": True},
            _ctx("gpu-fallback"),
        )
        assert fb_res.output_paths[0].is_file()
        assert any("CPU" in w for w in fb_res.warnings)


@pytest.mark.integration
@pytest.mark.parametrize("target_ext", ["mp3", "wav", "flac", "aac", "m4a", "ogg", "opus", "wma", "aiff", "ac3"])
def test_m10_audio_all_outputs_and_mismatched_join(
    target_ext: str,
    synthetic_audio_wav: Path,
    m10_services: tuple[ConversionService, DependencyManager, HardwareDetector],
    tmp_path: Path,
) -> None:
    cs, dm, _ = m10_services
    orig_hash = _sha256_bytes(synthetic_audio_wav)
    res = cs.convert_sync(synthetic_audio_wav, tmp_path, target_ext, {}, _ctx(f"aud->{target_ext}"))
    out_file = res.output_paths[0]
    assert out_file.is_file()
    info = probe_media(out_file, dm.require_executable("ffprobe"))
    assert info.audio_streams
    assert _sha256_bytes(synthetic_audio_wav) == orig_hash


@pytest.mark.integration
def test_m10_audio_join_different_sample_rates_and_channels(
    synthetic_audio_wav: Path,
    m10_services: tuple[ConversionService, DependencyManager, HardwareDetector],
    tmp_path: Path,
) -> None:
    cs, dm, _ = m10_services
    ff = str(dm.require_executable("ffmpeg"))
    wav2 = tmp_path / "stereo_48k.wav"
    run_subprocess(
        [ff, "-y", "-f", "lavfi", "-i", "sine=frequency=660:duration=1.0:sample_rate=48000", "-ac", "2", "-c:a", "pcm_s16le", str(wav2)]
    )
    joined = cs.audio_engine.join_audio_files([synthetic_audio_wav, wav2], tmp_path, "mp3", {}, _ctx()).output_paths[0]
    info = probe_media(joined, dm.require_executable("ffprobe"))
    assert info.audio_streams
    assert (info.duration_seconds or 0.0) >= 2.0


@pytest.mark.integration
@pytest.mark.parametrize("target_ext", ["jpg", "png", "webp", "avif", "heic", "bmp", "tiff", "gif", "ico", "tga", "ppm", "pdf"])
def test_m10_images_all_outputs_verified(
    target_ext: str,
    m10_services: tuple[ConversionService, DependencyManager, HardwareDetector],
    tmp_path: Path,
) -> None:
    cs, _, _ = m10_services
    src = tmp_path / "img.png"
    Image.new("RGBA", (96, 96), (37, 99, 235, 180)).save(src)
    orig_hash = _sha256_bytes(src)
    res = cs.convert_sync(src, tmp_path / "out", target_ext, {"quality": 85}, _ctx(f"img->{target_ext}"))
    out_file = res.output_paths[0]
    assert out_file.is_file()
    if target_ext == "pdf":
        assert len(PdfReader(str(out_file)).pages) == 1
    else:
        with Image.open(out_file) as im:
            im.verify()
    if target_ext == "jpg":
        assert any("transpar" in w.lower() for w in res.warnings)
    assert _sha256_bytes(src) == orig_hash


@pytest.mark.integration
def test_m10_documents_spreadsheets_presentations_archives_subtitles_ebooks(
    m10_services: tuple[ConversionService, DependencyManager, HardwareDetector],
    tmp_path: Path,
) -> None:
    cs, _, _ = m10_services
    out = tmp_path / "out"
    out.mkdir()

    # DOCX -> PDF -> DOCX & TXT
    docx_p = tmp_path / "relatorio.docx"
    doc = Document()
    doc.add_heading("Auditoria M10", level=1)
    doc.add_paragraph("Preservação de conteúdo com acentuação: ação, coração.")
    doc.save(str(docx_p))
    pdf_from_docx = cs.convert_sync(docx_p, out, "pdf", {}, _ctx()).output_paths[0]
    assert len(PdfReader(str(pdf_from_docx)).pages) >= 1
    docx_from_pdf = cs.convert_sync(pdf_from_docx, out, "docx", {}, _ctx()).output_paths[0]
    assert any("Auditoria M10" in p.text for p in Document(str(docx_from_pdf)).paragraphs)
    txt_from_pdf = cs.convert_sync(pdf_from_docx, out, "txt", {}, _ctx()).output_paths[0]
    assert "Auditoria M10" in txt_from_pdf.read_text(encoding="utf-8")

    # ODT -> DOCX
    odt_p = tmp_path / "texto.odt"
    with zipfile.ZipFile(odt_p, "w") as zf:
        zf.writestr("mimetype", "application/vnd.oasis.opendocument.text")
        zf.writestr(
            "content.xml",
            '<?xml version="1.0" encoding="UTF-8"?><office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"><office:body><office:text><text:p>Texto ODT validado</text:p></office:text></office:body></office:document-content>',
        )
    docx_from_odt = cs.convert_sync(odt_p, out, "docx", {}, _ctx()).output_paths[0]
    assert any("Texto ODT validado" in p.text for p in Document(str(docx_from_odt)).paragraphs)

    # MD -> HTML
    md_p = tmp_path / "doc.md"
    md_p.write_text("# MediaForge\n\nParágrafo **ok**.\n", encoding="utf-8")
    html_out = cs.convert_sync(md_p, out, "html", {}, _ctx()).output_paths[0]
    assert "<h1" in html_out.read_text(encoding="utf-8")

    # XLSX <-> CSV & XLSX -> PDF
    xlsx_p = tmp_path / "dados.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.append(["Item", "Valor"])
    ws.append(["A", 10])
    ws.append(["@SUM(1,2)", -5])
    wb.save(str(xlsx_p))
    csv_out = cs.convert_sync(xlsx_p, out, "csv", {}, _ctx()).output_paths[0]
    assert "'@SUM(1,2)" in csv_out.read_text(encoding="utf-8")
    xlsx_back = cs.convert_sync(csv_out, out, "xlsx", {}, _ctx()).output_paths[0]
    assert openpyxl.load_workbook(str(xlsx_back), read_only=True).sheetnames
    xlsx_pdf = cs.convert_sync(xlsx_p, out, "pdf", {}, _ctx()).output_paths[0]
    assert len(PdfReader(str(xlsx_pdf)).pages) >= 1

    # PPTX -> PDF & PNG
    pptx_p = tmp_path / "apresentacao.pptx"
    prs = Presentation()
    s1 = prs.slides.add_slide(prs.slide_layouts[0])
    assert s1.shapes.title is not None
    s1.shapes.title.text = "Slide Validado"
    prs.save(str(pptx_p))
    pptx_pdf = cs.convert_sync(pptx_p, out, "pdf", {}, _ctx()).output_paths[0]
    assert len(PdfReader(str(pptx_pdf)).pages) == 1
    pptx_imgs = cs.convert_sync(pptx_p, out, "png", {}, _ctx()).output_paths
    assert len(pptx_imgs) == 1
    assert pptx_imgs[0].is_file()

    # SRT -> VTT & EPUB
    srt_p = tmp_path / "legenda.srt"
    srt_p.write_text("1\n00:00:00,500 --> 00:00:02,000\nOlá mundo\n", encoding="utf-8")
    vtt_out = cs.convert_sync(srt_p, out, "vtt", {}, _ctx()).output_paths[0]
    assert "WEBVTT" in vtt_out.read_text(encoding="utf-8")
    epub_out = cs.convert_sync(md_p, out, "epub", {}, _ctx()).output_paths[0]
    assert cs.convert_sync(epub_out, out, "txt", {}, _ctx()).output_paths[0].is_file()

    # ZIP <-> 7Z <-> TAR
    z_res = cs.archive_engine.create_archive([md_p, srt_p], out, "zip", {}, _ctx())
    z7_out = cs.convert_sync(z_res.output_paths[0], out, "7z", {}, _ctx()).output_paths[0]
    tar_out = cs.convert_sync(z7_out, out, "tar", {}, _ctx()).output_paths[0]
    assert cs.archive_engine.verify_integrity(z7_out)[0]
    assert cs.archive_engine.verify_integrity(tar_out)[0]


@pytest.mark.unit
def test_m10_matrix_honest_classification_and_quality_applicability() -> None:
    summary = DEFAULT_FORMAT_REGISTRY.status_summary()
    assert summary[SupportStatus.IMPLEMENTED_VALIDATED] > 500
    assert summary[SupportStatus.IMPLEMENTED_PARTIAL] > 0
    assert summary[SupportStatus.OPTIONAL_DEPENDENCY] > 0
    assert DEFAULT_FORMAT_REGISTRY.get_rule("odp", "png") is not None
    assert DEFAULT_FORMAT_REGISTRY.get_rule("psd", "png") is not None
    assert DEFAULT_FORMAT_REGISTRY.get_rule("psd", "png").status == SupportStatus.IMPLEMENTED_PARTIAL  # type: ignore[union-attr]
    assert DEFAULT_FORMAT_REGISTRY.is_quality_adjustable("mp4") is True
    assert DEFAULT_FORMAT_REGISTRY.is_quality_adjustable("jpg") is True
    assert DEFAULT_FORMAT_REGISTRY.is_quality_adjustable("mp3") is True
    assert DEFAULT_FORMAT_REGISTRY.is_quality_adjustable("txt") is False
    assert DEFAULT_FORMAT_REGISTRY.is_quality_adjustable("wav") is False
    assert DEFAULT_FORMAT_REGISTRY.is_quality_adjustable("zip") is False
