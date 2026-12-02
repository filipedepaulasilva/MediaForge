"""Testes adicionais de casos de borda para atingir >=85% global e >=93% seguranca (M7)."""

from __future__ import annotations

import threading
import zipfile
from pathlib import Path
from typing import Any

import pytest

from mediaforge.core.constants import TaskType
from mediaforge.core.errors import SecurityError, ValidationError
from mediaforge.downloader.progress_parser import parse_postprocessor_hook, parse_ytdlp_progress
from mediaforge.downloader.ytdlp_engine import YtDlpDownloaderEngine
from mediaforge.engines.archives.archive_engine import ArchiveEngine
from mediaforge.engines.documents.document_engine import DocumentEngine
from mediaforge.engines.documents.presentation_engine import PresentationEngine
from mediaforge.engines.ebooks.ebook_engine import EbookEngine
from mediaforge.engines.media.video_engine import _escape_ffmpeg_filter_path, _parse_timecode_to_seconds
from mediaforge.models.download import DownloadRequest
from mediaforge.models.task import TaskItem
from mediaforge.services.dependency_manager import DependencyManager
from mediaforge.services.task_manager import TaskContext


def _ctx(title: str = "edge") -> TaskContext:
    return TaskContext(TaskItem(title=title, task_type=TaskType.CONVERSION), threading.Event(), lambda _: None)


@pytest.mark.unit
def test_progress_parser_and_ytdlp_options_playlists_and_errors(
    dep_manager: DependencyManager,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Todos os ramos do progress_parser
    p_frag = parse_ytdlp_progress({"status": "downloading", "fragment_index": 3, "fragment_count": 6})
    assert p_frag.percent is not None
    assert p_frag.percent > 40.0
    assert parse_ytdlp_progress({"status": "finished"}).percent == 95.0
    assert parse_ytdlp_progress({"status": "error"}).stage == "error"
    assert parse_ytdlp_progress({"status": "waiting"}).stage == "waiting"

    assert parse_postprocessor_hook({"status": "processing", "postprocessor": "Merger"})[1] == 97.0
    assert parse_postprocessor_hook({"status": "finished", "postprocessor": "Merger"})[1] == 99.0
    assert parse_postprocessor_hook({"status": "other", "postprocessor": "Merger"})[1] is None

    # Mensagens amigaveis de erro
    assert "privado" in YtDlpDownloaderEngine._friendly_error_message("Private video").lower()
    assert "drm" in YtDlpDownloaderEngine._friendly_error_message("This video has DRM").lower()
    assert "404" in YtDlpDownloaderEngine._friendly_error_message("HTTP Error 404 Not Found")
    assert "conexão" in YtDlpDownloaderEngine._friendly_error_message("Read timed out").lower()
    assert "download" in YtDlpDownloaderEngine._friendly_error_message("Unknown xyz").lower()

    # Subtitles extraction com auto captions
    subs = YtDlpDownloaderEngine._extract_subtitles(
        {
            "subtitles": {"pt": [{"name": "Português"}]},
            "automatic_captions": {"en": [{"name": "English"}], "ja": [{"name": "Japanese"}]},
        }
    )
    assert len(subs) == 2

    # Validacoes de modo / container / formato de audio
    engine = YtDlpDownloaderEngine(dep_manager)
    with pytest.raises(ValidationError):
        engine.download(DownloadRequest("https://www.youtube.com/watch?v=1", tmp_path, mode="invalid"), _ctx())
    with pytest.raises(ValidationError):
        engine.download(DownloadRequest("https://www.youtube.com/watch?v=1", tmp_path, mode="video", video_container="avi"), _ctx())
    with pytest.raises(ValidationError):
        engine.download(DownloadRequest("https://www.youtube.com/watch?v=1", tmp_path, mode="audio", audio_format="wma"), _ctx())

    # Download mockado de playlist + FLAC warning + speed limit + subtitles + thumbnail
    produced = tmp_path / "dl_pl" / "Demo_Playlist" / "001 - Item.flac"

    class _FakePlaylistYDL:
        def __init__(self, opts: dict[str, Any]) -> None:
            self.opts = opts
            assert opts.get("ratelimit") == 500 * 1024
            assert opts.get("writesubtitles") is True
            assert opts.get("writethumbnail") is True
            assert opts.get("playlist_items") == "1,2"

        def __enter__(self) -> _FakePlaylistYDL:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def extract_info(self, _url: str, download: bool = True) -> dict[str, Any]:
            assert download is True
            produced.parent.mkdir(parents=True, exist_ok=True)
            produced.write_bytes(b"fLaC0000")
            for hook in self.opts.get("progress_hooks", []):
                hook({"status": "downloading", "downloaded_bytes": 50, "total_bytes": 100})
                hook({"status": "finished", "filename": str(produced)})
            for pph in self.opts.get("postprocessor_hooks", []):
                pph({"status": "finished", "postprocessor": "FFmpegExtractAudio", "info_dict": {"filepath": str(produced)}})
            return {"entries": [{"requested_downloads": [{"filepath": str(produced)}]}, None]}

        def prepare_filename(self, _info: Any) -> str:
            return str(produced)

    monkeypatch.setattr("yt_dlp.YoutubeDL", _FakePlaylistYDL)
    res = engine.download(
        DownloadRequest(
            url="https://www.youtube.com/playlist?list=PL123",
            output_dir=tmp_path / "dl_pl",
            mode="audio",
            audio_format="flac",
            speed_limit_kbps=500,
            download_subtitles=True,
            download_thumbnail=True,
            selected_playlist_indices=[1, 2],
            title_hint="Demo_Playlist",
        ),
        _ctx(),
    )
    assert len(res.output_paths) == 1
    assert any("não restaura" in w.lower() for w in res.warnings)
    assert res.metadata["error_count"] == 1


@pytest.mark.unit
def test_video_timecodes_ebooks_documents_odp_and_archive_directory(
    dep_manager: DependencyManager,
    tmp_path: Path,
) -> None:
    # Video helpers
    assert _parse_timecode_to_seconds("01:02:03.5") == pytest.approx(3723.5)
    assert _parse_timecode_to_seconds("02:10") == pytest.approx(130.0)
    assert _parse_timecode_to_seconds(12) == 12.0
    assert _parse_timecode_to_seconds("") is None
    with pytest.raises(ValidationError):
        _parse_timecode_to_seconds("abc")
    with pytest.raises(ValidationError):
        _parse_timecode_to_seconds("1:2:3:4")
    assert "\\:" in _escape_ffmpeg_filter_path(tmp_path / "sub.srt")

    # Documentos extras: TXT -> DOCX/HTML/MD, HTML -> DOCX/PDF, ODT -> PDF, RTF -> DOCX/PDF
    doc_eng = DocumentEngine(dep_manager)
    txt = tmp_path / "texto.txt"
    txt.write_text("Linha 1\nLinha 2", encoding="utf-8")
    for dst in ("docx", "html", "md"):
        assert doc_eng.convert(txt, tmp_path / "d_out", dst, {}, _ctx()).output_paths[0].is_file()

    html_f = tmp_path / "h.html"
    html_f.write_text("<html><body><h1>Titulo</h1><h2>Sub</h2><p>Corpo</p></body></html>", encoding="utf-8")
    assert doc_eng.convert(html_f, tmp_path / "d_out", "docx", {}, _ctx()).output_paths[0].is_file()
    assert doc_eng.convert(html_f, tmp_path / "d_out", "pdf", {}, _ctx()).output_paths[0].is_file()

    rtf_f = tmp_path / "r.rtf"
    rtf_f.write_text(r"{\rtf1\ansi Ola\tab mundo\par Segunda linha}", encoding="utf-8")
    assert doc_eng.convert(rtf_f, tmp_path / "d_out", "docx", {}, _ctx()).output_paths[0].is_file()
    assert doc_eng.convert(rtf_f, tmp_path / "d_out", "pdf", {}, _ctx()).output_paths[0].is_file()

    # E-books extras: TXT -> EPUB, HTML -> EPUB, EPUB -> HTML, encryption.xml DRM bloqueado
    eb = EbookEngine(dep_manager)
    ep1 = eb.convert(txt, tmp_path / "eb", "epub", {}, _ctx()).output_paths[0]
    assert eb.convert(ep1, tmp_path / "eb", "html", {}, _ctx()).output_paths[0].is_file()
    assert eb.convert(html_f, tmp_path / "eb", "epub", {}, _ctx()).output_paths[0].is_file()

    drm_enc = tmp_path / "aes_drm.epub"
    with zipfile.ZipFile(drm_enc, "w") as zf:
        zf.writestr("META-INF/encryption.xml", "<EncryptedData Algorithm='xmlenc#aes128-cbc'/>")
        zf.writestr("META-INF/container.xml", "<container/>")
    with pytest.raises(SecurityError):
        eb.convert(drm_enc, tmp_path / "eb", "txt", {}, _ctx())

    # Apresentacao ODP -> TXT e PDF
    odp_f = tmp_path / "slides.odp"
    with zipfile.ZipFile(odp_f, "w") as zf:
        zf.writestr(
            "content.xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
            'xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0">'
            "<office:body><office:presentation>"
            "<draw:page><draw:frame>Slide Um ODP</draw:frame></draw:page>"
            "</office:presentation></office:body></office:document-content>",
        )
    pres = PresentationEngine(dep_manager)
    assert "Slide Um ODP" in pres.convert(odp_f, tmp_path / "p_out", "txt", {}, _ctx()).output_paths[0].read_text(encoding="utf-8")
    assert pres.convert(odp_f, tmp_path / "p_out", "pdf", {}, _ctx()).output_paths[0].is_file()

    # ArchiveEngine compactando diretorio inteiro em tar.bz2 e tar.xz + ZIP corrompido
    folder = tmp_path / "pack_dir"
    folder.mkdir()
    (folder / "a.txt").write_text("aaa", encoding="utf-8")
    (folder / "b.txt").write_text("bbb", encoding="utf-8")
    arc = ArchiveEngine(dep_manager)
    for fmt in ("bz2", "xz"):
        r = arc.create_archive([folder], tmp_path / "a_out", fmt, {"archive_name": f"dir_{fmt}"}, _ctx())
        assert r.output_paths[0].name.endswith(f".tar.{fmt}")
        assert len(arc.list_contents(r.output_paths[0])) == 2
        ok, _ = arc.verify_integrity(r.output_paths[0])
        assert ok is True

    corrupt_zip = tmp_path / "corrupt.zip"
    corrupt_zip.write_bytes(b"PK\x03\x04corrupted_not_a_real_zip")
    ok_bad, _ = arc.verify_integrity(corrupt_zip)
    assert ok_bad is False


@pytest.mark.unit
def test_explorer_formatter_libreoffice_mock_and_database_errors(
    dep_manager: DependencyManager,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import sys

    from mediaforge.engines.documents.document_engine import ensure_libreoffice_or_explain
    from mediaforge.utilities.formatters import open_path_in_explorer

    sample_file = tmp_path / "openme.txt"
    sample_file.write_text("ok", encoding="utf-8")
    spawned: list[list[str]] = []
    monkeypatch.setattr("subprocess.Popen", lambda cmd, **_kw: spawned.append(cmd))
    assert open_path_in_explorer(sample_file) is True
    assert open_path_in_explorer(tmp_path) is True
    assert open_path_in_explorer(tmp_path / "missing_file.txt") is True
    assert len(spawned) == 3

    with pytest.raises(Exception, match="LibreOffice"):
        ensure_libreoffice_or_explain(dep_manager, "doc")

    # Mock de LibreOffice headless produzindo PDF
    doc_eng = DocumentEngine(dep_manager)
    monkeypatch.setattr(dep_manager, "require_executable", lambda _k: Path(sys.executable))

    def _fake_lo(cmd: list[str], **_kw: Any) -> Any:
        outdir = Path(cmd[cmd.index("--outdir") + 1])
        src_p = Path(cmd[-1])
        (outdir / f"{src_p.stem}.pdf").write_bytes(b"%PDF-1.4\n%%EOF\n")

        class _R:
            returncode = 0
            stdout = ""
            stderr = ""

        return _R()

    monkeypatch.setattr("mediaforge.engines.documents.document_engine.run_subprocess", _fake_lo)
    lo_res = doc_eng._convert_via_libreoffice(sample_file, tmp_path / "lo_out", "pdf", _ctx(), [])
    assert lo_res.output_paths[0].suffix == ".pdf"

    # Testa _run_subprocess erro do OCR de PDF com pypdfium2
    from mediaforge.engines.documents.ocr_engine import OcrEngine

    ocr = OcrEngine(dep_manager)
    monkeypatch.setattr("mediaforge.engines.documents.ocr_engine.run_subprocess", lambda cmd, **_kw: (
        Path(f"{cmd[2]}.txt").write_text("OCR PDF ok", encoding="utf-8"),
        type("_R", (), {"returncode": 0, "stdout": "", "stderr": ""})(),
    )[1])
    pdf_src = doc_eng.convert(sample_file, tmp_path / "ocr_src", "pdf", {"force_native": True}, _ctx()).output_paths[0]
    ocr_res = ocr.run_ocr(pdf_src, tmp_path / "ocr_out", languages="por+eng", output_format="txt", ctx=_ctx())
    assert "OCR PDF ok" in ocr_res.output_paths[0].read_text(encoding="utf-8")
