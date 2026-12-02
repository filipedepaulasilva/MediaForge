"""Testes de integracao reais (M3): FFmpeg, FFprobe, video, audio, imagens e GPU."""

from __future__ import annotations

import threading
from pathlib import Path

import pytest
from PIL import Image
from pypdf import PdfReader

from mediaforge.core.constants import HardwareBackend, TaskType
from mediaforge.core.paths import AppPaths
from mediaforge.engines.images.image_engine import ImageEngine
from mediaforge.engines.media.audio_engine import AudioEngine
from mediaforge.engines.media.ffprobe import probe_media
from mediaforge.engines.media.video_engine import VideoEngine
from mediaforge.models.task import TaskItem
from mediaforge.security.subprocess_runner import run_subprocess
from mediaforge.services.dependency_manager import DependencyManager
from mediaforge.services.hardware_detector import HardwareDetector
from mediaforge.services.task_manager import TaskContext


def _make_ctx(title: str) -> TaskContext:
    task = TaskItem(title=title, task_type=TaskType.CONVERSION)
    return TaskContext(task, threading.Event(), lambda _: None)


@pytest.fixture(scope="module")
def real_dep_manager(tmp_path_factory: pytest.TempPathFactory) -> DependencyManager:
    root = Path(__file__).resolve().parents[2]
    data_dir = tmp_path_factory.mktemp("mf_media_test")
    paths = AppPaths.resolve(base_override=data_dir, portable=True, app_root=root)
    # Permite descobrir `.tools` do workspace dev
    dev_paths = AppPaths(
        root_dir=root,
        data_dir=paths.data_dir,
        config_dir=paths.config_dir,
        logs_dir=paths.logs_dir,
        cache_dir=paths.cache_dir,
        tools_dir=paths.tools_dir,
        temp_dir=paths.temp_dir,
        db_path=paths.db_path,
        default_output_dir=paths.default_output_dir,
        is_portable=True,
    )
    dm = DependencyManager(dev_paths)
    dm.detect_all()
    return dm


@pytest.fixture(scope="module")
def synthetic_video(
    tmp_path_factory: pytest.TempPathFactory,
    real_dep_manager: DependencyManager,
) -> Path:
    ffmpeg_info = real_dep_manager.detect_one("ffmpeg")
    if not ffmpeg_info.is_available or ffmpeg_info.executable_path is None:
        pytest.skip("FFmpeg não disponível no ambiente de testes.")

    out_dir = tmp_path_factory.mktemp("mf_fixtures")
    video_path = out_dir / "vídeo ação 🎬.mp4"
    # Usa mpeg4/aac para funcionar em qualquer build FFmpeg (LGPL ou GPL)
    res = run_subprocess(
        [
            str(ffmpeg_info.executable_path),
            "-hide_banner",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=640x360:rate=25:duration=2",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:sample_rate=44100:duration=2",
            "-c:v",
            "mpeg4",
            "-q:v",
            "5",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-shortest",
            str(video_path),
        ],
        timeout=30.0,
    )
    assert res.returncode == 0, res.stderr
    return video_path


@pytest.fixture(scope="module")
def synthetic_wav(
    tmp_path_factory: pytest.TempPathFactory,
    real_dep_manager: DependencyManager,
) -> Path:
    ffmpeg_info = real_dep_manager.detect_one("ffmpeg")
    if not ffmpeg_info.is_available or ffmpeg_info.executable_path is None:
        pytest.skip("FFmpeg não disponível no ambiente de testes.")

    out_dir = tmp_path_factory.mktemp("mf_audio_fixtures")
    wav_path = out_dir / "tom_senoidal.wav"
    res = run_subprocess(
        [
            str(ffmpeg_info.executable_path),
            "-hide_banner",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=520:sample_rate=44100:duration=1.5",
            "-c:a",
            "pcm_s16le",
            str(wav_path),
        ],
        timeout=20.0,
    )
    assert res.returncode == 0, res.stderr
    return wav_path


@pytest.mark.integration
def test_hardware_detector_probes_real_ffmpeg(real_dep_manager: DependencyManager) -> None:
    if not real_dep_manager.detect_one("ffmpeg").is_available:
        pytest.skip("FFmpeg não disponível.")
    detector = HardwareDetector(real_dep_manager)
    caps = detector.get_capabilities(force_refresh=True)
    assert HardwareBackend.CPU in caps.available_backends
    assert len(caps.ffmpeg_encoders) > 20
    supported = detector.list_supported_video_codecs()
    assert len(supported) >= 1


@pytest.mark.integration
def test_video_remux_resize_rotate_trim_and_preserve_original(
    real_dep_manager: DependencyManager,
    synthetic_video: Path,
    tmp_path: Path,
) -> None:
    ffprobe = real_dep_manager.require_executable("ffprobe")
    detector = HardwareDetector(real_dep_manager)
    engine = VideoEngine(real_dep_manager, detector)
    original_bytes = synthetic_video.read_bytes()

    # 1. Remux sem recodificacao MP4 -> MKV
    remux_res = engine.convert(
        synthetic_video,
        tmp_path,
        "mkv",
        {"remux": True},
        _make_ctx("Remux MKV"),
    )
    mkv_path = remux_res.output_paths[0]
    assert mkv_path.is_file()
    mkv_info = probe_media(mkv_path, ffprobe)
    assert mkv_info.primary_video is not None
    assert mkv_info.primary_video.width == 640
    assert mkv_info.primary_video.height == 360

    # 2. Redimensionamento (240p), rotacao 90 graus e recorte temporal (1s)
    edit_res = engine.convert(
        synthetic_video,
        tmp_path,
        "mp4",
        {
            "max_height": 240,
            "rotation": 90,
            "start_time": "0.5",
            "end_time": "1.5",
            "preserve_metadata": False,
            "suffix_tag": "_edit",
        },
        _make_ctx("Edit MP4"),
    )
    edit_path = edit_res.output_paths[0]
    edit_info = probe_media(edit_path, ffprobe)
    assert edit_info.primary_video is not None
    # Apos escalar para 240p (426x240) e rotacionar 90 graus -> 240x426
    assert edit_info.primary_video.width == 240
    assert edit_info.duration_seconds is not None
    assert 0.7 <= edit_info.duration_seconds <= 1.4

    # 3. Conversao para WebM
    webm_res = engine.convert(
        synthetic_video,
        tmp_path,
        "webm",
        {"video_codec": "vp8", "audio_codec": "libopus", "max_height": 240},
        _make_ctx("WebM"),
    )
    assert webm_res.output_paths[0].is_file()
    assert probe_media(webm_res.output_paths[0], ffprobe).primary_video is not None

    # Original intacto byte a byte
    assert synthetic_video.read_bytes() == original_bytes


@pytest.mark.integration
def test_audio_extract_convert_effects_and_join(
    real_dep_manager: DependencyManager,
    synthetic_video: Path,
    synthetic_wav: Path,
    tmp_path: Path,
) -> None:
    ffprobe = real_dep_manager.require_executable("ffprobe")
    detector = HardwareDetector(real_dep_manager)
    engine = AudioEngine(real_dep_manager, detector)

    # 1. Extracao de audio de video para MP3
    mp3_res = engine.convert(
        synthetic_video,
        tmp_path,
        "mp3",
        {"audio_bitrate_kbps": 192, "sample_rate": 44100, "channels": 2},
        _make_ctx("Extract MP3"),
    )
    mp3_info = probe_media(mp3_res.output_paths[0], ffprobe)
    assert mp3_info.primary_audio is not None
    assert mp3_info.primary_audio.codec_name == "mp3"
    assert mp3_info.primary_audio.sample_rate == 44100

    # 2. WAV -> FLAC com normalizacao, ganho e fade in/out em mono
    flac_res = engine.convert(
        synthetic_wav,
        tmp_path,
        "flac",
        {
            "normalize": True,
            "gain_db": 2.0,
            "fade_in_seconds": 0.2,
            "fade_out_seconds": 0.2,
            "channels": 1,
            "sample_rate": 48000,
        },
        _make_ctx("WAV to FLAC"),
    )
    flac_info = probe_media(flac_res.output_paths[0], ffprobe)
    assert flac_info.primary_audio is not None
    assert flac_info.primary_audio.codec_name == "flac"
    assert flac_info.primary_audio.channels == 1
    assert flac_info.primary_audio.sample_rate == 48000

    # 3. WAV -> OPUS
    opus_res = engine.convert(
        synthetic_wav,
        tmp_path,
        "opus",
        {"audio_bitrate_kbps": 96},
        _make_ctx("WAV to OPUS"),
    )
    assert probe_media(opus_res.output_paths[0], ffprobe).primary_audio is not None

    # 4. Juncao de 2 arquivos WAV
    joined_res = engine.join_audio_files(
        [synthetic_wav, synthetic_wav],
        tmp_path,
        "wav",
        {"output_name": "unido"},
        _make_ctx("Join WAV"),
    )
    joined_info = probe_media(joined_res.output_paths[0], ffprobe)
    assert joined_info.duration_seconds is not None
    assert joined_info.duration_seconds >= 2.8


@pytest.mark.integration
def test_image_conversions_svg_heic_avif_ico_gif_and_pdf(tmp_path: Path) -> None:
    engine = ImageEngine()

    # Cria PNG RGBA com transparencia
    src_png = tmp_path / "logo teste ✨.png"
    img = Image.new("RGBA", (320, 200), (30, 144, 255, 180))
    img.save(src_png, format="PNG")
    orig_bytes = src_png.read_bytes()

    # 1. PNG -> JPG (com aviso de achatamento de alfa, resize e escala de cinza)
    jpg_res = engine.convert(
        src_png,
        tmp_path,
        "jpg",
        {"quality": 85, "width": 160, "grayscale": True, "strip_exif": True},
        _make_ctx("PNG->JPG"),
    )
    jpg_path = jpg_res.output_paths[0]
    assert jpg_path.is_file()
    assert any("transparência" in w.lower() for w in jpg_res.warnings)
    with Image.open(jpg_path) as out_jpg:
        assert out_jpg.size == (160, 100)

    # 2. PNG -> WEBP, AVIF, HEIC, ICO
    for fmt in ("webp", "avif", "heic", "ico"):
        res = engine.convert(src_png, tmp_path, fmt, {"quality": 80}, _make_ctx(f"PNG->{fmt}"))
        assert res.output_paths[0].is_file()
        assert res.output_paths[0].stat().st_size > 0

    # 3. SVG -> PNG (rasterizacao real via QtSvg)
    src_svg = tmp_path / "icone.svg"
    src_svg.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128">'
        '<rect width="128" height="128" rx="20" fill="#2563EB"/>'
        '<circle cx="64" cy="64" r="36" fill="#FFFFFF"/></svg>',
        encoding="utf-8",
    )
    svg_res = engine.convert(src_svg, tmp_path, "png", {"width": 256}, _make_ctx("SVG->PNG"))
    with Image.open(svg_res.output_paths[0]) as raster:
        assert raster.size == (256, 256)

    # 4. Multiplas imagens -> PDF unico
    pdf_res = engine.images_to_pdf(
        [src_png, jpg_path],
        tmp_path,
        {"output_name": "album"},
        _make_ctx("Imgs->PDF"),
    )
    reader = PdfReader(str(pdf_res.output_paths[0]))
    assert len(reader.pages) == 2

    # 5. Extracao de quadros de GIF animado (3 frames)
    src_gif = tmp_path / "anim.gif"
    f1 = Image.new("RGB", (64, 64), (255, 0, 0))
    f2 = Image.new("RGB", (64, 64), (0, 255, 0))
    f3 = Image.new("RGB", (64, 64), (0, 0, 255))
    f1.save(src_gif, save_all=True, append_images=[f2, f3], duration=100, loop=0)

    frames_dir = tmp_path / "frames"
    gif_res = engine.extract_gif_frames(src_gif, frames_dir, "png", _make_ctx("GIF frames"))
    assert len(gif_res.output_paths) == 3

    # Original preservado
    assert src_png.read_bytes() == orig_bytes
