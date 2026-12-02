"""Testes unitarios, de seguranca e integracao HTTP local do MediaForge Downloader (M4)."""

from __future__ import annotations

import functools
import http.server
import socketserver
import threading
from pathlib import Path
from typing import Any

import pytest

from mediaforge.core.constants import TaskType
from mediaforge.core.errors import DownloadError, SecurityError, TaskCancelledError, ValidationError
from mediaforge.core.paths import AppPaths
from mediaforge.downloader.progress_parser import parse_postprocessor_hook, parse_ytdlp_progress
from mediaforge.downloader.url_policy import validate_download_url
from mediaforge.downloader.ytdlp_engine import YtDlpDownloaderEngine
from mediaforge.engines.media.ffprobe import probe_media
from mediaforge.models.download import DownloadRequest
from mediaforge.models.task import TaskItem
from mediaforge.security.subprocess_runner import run_subprocess
from mediaforge.services.dependency_manager import DependencyManager
from mediaforge.services.task_manager import TaskContext


def _ctx(title: str = "Download") -> tuple[TaskContext, threading.Event]:
    ev = threading.Event()
    task = TaskItem(title=title, task_type=TaskType.DOWNLOAD)
    return TaskContext(task, ev, lambda _: None), ev


class _RangeHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    """Servidor HTTP local silencioso com suporte a HTTP Range (para testar retomada parcial)."""

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return


@pytest.fixture
def local_media_server(tmp_path: Path) -> tuple[str, Path]:
    root = Path(__file__).resolve().parents[2]
    paths = AppPaths.resolve(base_override=tmp_path / "srv_data", portable=True, app_root=root)
    dm = DependencyManager(
        AppPaths(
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
    )
    ff = dm.detect_one("ffmpeg")
    if not ff.is_available or ff.executable_path is None:
        pytest.skip("FFmpeg indisponível para gerar mídia de teste HTTP local.")

    serve_dir = tmp_path / "www"
    serve_dir.mkdir()
    sample_mp4 = serve_dir / "sample_public_domain.mp4"
    res = run_subprocess(
        [
            str(ff.executable_path),
            "-hide_banner",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=320x180:rate=20:duration=2",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:sample_rate=44100:duration=2",
            "-c:v",
            "mpeg4",
            "-c:a",
            "aac",
            "-shortest",
            str(sample_mp4),
        ],
        timeout=25.0,
    )
    assert res.returncode == 0, res.stderr

    handler = functools.partial(_RangeHTTPRequestHandler, directory=str(serve_dir))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}", sample_mp4
    finally:
        httpd.shutdown()
        httpd.server_close()


@pytest.mark.unit
@pytest.mark.security
def test_url_policy_authorizes_youtube_and_direct_media_and_blocks_unsafe() -> None:
    yt = validate_download_url("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    assert yt.source_kind == "youtube"

    direct = validate_download_url("https://example.org/videos/public_domain.mp4")
    assert direct.source_kind == "direct_media"

    # Bloqueia DRM
    with pytest.raises(SecurityError):
        validate_download_url("https://www.netflix.com/watch/12345")

    # Bloqueia protocolos inseguros e credenciais embutidas
    with pytest.raises(SecurityError):
        validate_download_url("file:///C:/Windows/win.ini")
    with pytest.raises(SecurityError):
        validate_download_url("https://user:secret@youtube.com/watch?v=123")
    with pytest.raises(SecurityError):
        validate_download_url("http://127.0.0.1:8080/video.mp4", allow_localhost=False)
    with pytest.raises(SecurityError):
        validate_download_url("http://192.168.1.10/video.mp4")
    with pytest.raises(ValidationError):
        validate_download_url("https://site-desconhecido-qualquer.invalid/pagina")


@pytest.mark.unit
def test_ytdlp_progress_parser_never_invents_unknown_fields() -> None:
    p1 = parse_ytdlp_progress({"status": "downloading", "downloaded_bytes": 500, "total_bytes": 1000, "speed": 250.0, "eta": 2})
    assert p1.percent is not None
    assert 45.0 <= p1.percent <= 50.0
    assert p1.speed_bytes_per_sec == 250.0
    assert p1.eta_seconds == 2.0

    # Quando tamanho total nao e conhecido, percentual permanece None (nao inventa!)
    p2 = parse_ytdlp_progress({"status": "downloading", "downloaded_bytes": 500})
    assert p2.percent is None
    assert p2.total_bytes is None
    assert p2.speed_bytes_per_sec is None

    msg, pct = parse_postprocessor_hook({"status": "started", "postprocessor": "FFmpegExtractAudio"})
    assert "FFmpegExtractAudio" in msg
    assert pct is not None


@pytest.mark.unit
def test_ytdlp_analyze_simulated_video_and_playlist(
    dep_manager: DependencyManager,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    engine = YtDlpDownloaderEngine(dep_manager)

    fake_video_info = {
        "id": "abc123",
        "title": "Public Domain Talk",
        "extractor_key": "Youtube",
        "uploader": "Open Archive",
        "duration": 125,
        "thumbnail": "https://i.ytimg.com/vi/abc123/hqdefault.jpg",
        "formats": [
            {"format_id": "137", "ext": "mp4", "height": 1080, "width": 1920, "fps": 30, "vcodec": "avc1", "acodec": "none", "filesize": 15_000_000},
            {"format_id": "136", "ext": "mp4", "height": 720, "width": 1280, "fps": 30, "vcodec": "avc1", "acodec": "none", "filesize_approx": 8_000_000},
            {"format_id": "251", "ext": "webm", "vcodec": "none", "acodec": "opus", "abr": 160, "filesize": 2_000_000},
        ],
        "subtitles": {"pt": [{"name": "Português"}], "en": [{"name": "English"}]},
    }

    class _FakeYDL:
        def __init__(self, opts: dict[str, Any]) -> None:
            # Garante invariantes de seguranca nas opcoes passadas ao yt-dlp
            assert opts["nocheckcertificate"] is False
            assert opts["cookiesfrombrowser"] is None
            assert opts["remote_components"] == []

        def __enter__(self) -> _FakeYDL:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def extract_info(self, url: str, download: bool = False) -> dict[str, Any]:
            if "list=" in url:
                return {
                    "_type": "playlist",
                    "id": "PL123",
                    "title": "Aulas Abertas",
                    "extractor_key": "YoutubeTab",
                    "entries": [
                        {"id": "v1", "title": "Aula 1", "duration": 60},
                        {"id": "v2", "title": "Aula 2", "duration": 90},
                    ],
                }
            return fake_video_info

    monkeypatch.setattr("yt_dlp.YoutubeDL", _FakeYDL)

    media = engine.analyze_url("https://www.youtube.com/watch?v=abc123")
    assert media.title == "Public Domain Talk"
    assert media.available_heights == (1080, 720)
    assert len(media.formats) == 3
    assert len(media.subtitles) == 2

    playlist = engine.analyze_url("https://www.youtube.com/playlist?list=PL123")
    assert playlist.is_playlist is True
    assert len(playlist.playlist_entries) == 2
    assert playlist.playlist_entries[0].url == "https://www.youtube.com/watch?v=v1"


@pytest.mark.integration
def test_downloader_real_local_http_video_audio_cancel_and_404(
    local_media_server: tuple[str, Path],
    tmp_path: Path,
) -> None:
    base_url, _ = local_media_server
    root = Path(__file__).resolve().parents[2]
    paths = AppPaths.resolve(base_override=tmp_path / "dl_data", portable=True, app_root=root)
    dm = DependencyManager(
        AppPaths(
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
    )
    dm.detect_all()
    ffprobe = dm.require_executable("ffprobe")
    engine = YtDlpDownloaderEngine(dm, allow_localhost=True)

    url = f"{base_url}/sample_public_domain.mp4"

    # 1. Analise real via HTTP local
    analyzed = engine.analyze_url(url)
    assert analyzed.title

    # 2. Download real de video + verificacao com FFprobe
    out_video_dir = tmp_path / "dl_video"
    ctx, _ = _ctx("DL Video")
    res_vid = engine.download(
        DownloadRequest(url=url, output_dir=out_video_dir, mode="video", video_container="mp4"),
        ctx,
    )
    assert len(res_vid.output_paths) == 1
    vid_file = res_vid.output_paths[0]
    assert vid_file.is_file()
    info_vid = probe_media(vid_file, ffprobe)
    assert info_vid.primary_video is not None

    # 3. Download somente audio + conversao automatica para MP3 via FFmpeg
    out_audio_dir = tmp_path / "dl_audio"
    ctx_a, _ = _ctx("DL Audio")
    res_aud = engine.download(
        DownloadRequest(
            url=url,
            output_dir=out_audio_dir,
            mode="audio",
            audio_format="mp3",
            audio_bitrate_kbps=192,
        ),
        ctx_a,
    )
    assert len(res_aud.output_paths) == 1
    aud_file = res_aud.output_paths[0]
    assert aud_file.suffix.lower() == ".mp3"
    info_aud = probe_media(aud_file, ffprobe)
    assert info_aud.primary_audio is not None
    assert info_aud.primary_audio.codec_name == "mp3"

    # 4. Erro de rede / HTTP 404 tratado com mensagem amigavel
    ctx_err, _ = _ctx("DL 404")
    with pytest.raises(DownloadError) as exc_info:
        engine.download(
            DownloadRequest(url=f"{base_url}/inexistente.mp4", output_dir=tmp_path / "err"),
            ctx_err,
        )
    assert "404" in exc_info.value.user_message or "não encontrado" in exc_info.value.user_message.lower()

    # 5. Cancelamento antes de baixar
    ctx_cancel, cancel_ev = _ctx("DL Cancel")
    cancel_ev.set()
    with pytest.raises(TaskCancelledError):
        engine.download(
            DownloadRequest(url=url, output_dir=tmp_path / "cancelled"),
            ctx_cancel,
        )
