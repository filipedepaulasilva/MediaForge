"""Testes de regressao de seguranca M10: disco cheio, Unicode/emojis, SSRF IPv6, 7z CLI e colisoes."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import NamedTuple

import pytest

from mediaforge.core.errors import SecurityError, ValidationError
from mediaforge.downloader.url_policy import validate_download_url
from mediaforge.engines.archives.archive_engine import _validate_cli_password
from mediaforge.security.file_safety import (
    build_output_path,
    check_disk_space,
    promote_temp_to_final,
    sanitize_filename,
    staged_output_file,
)


class _FakeDiskUsage(NamedTuple):
    total: int
    used: int
    free: int


@pytest.mark.security
def test_m10_disk_full_detection(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(shutil, "disk_usage", lambda _p: _FakeDiskUsage(1000, 990, 10))
    with pytest.raises(ValidationError, match="Espaço em disco insuficiente"):
        check_disk_space(tmp_path, 50 * 1024 * 1024)


@pytest.mark.security
@pytest.mark.parametrize(
    "bad_url",
    [
        "https://0.0.0.0/video.mp4",
        "https://[::]/video.mp4",
        "https://[::ffff:127.0.0.1]/video.mp4",
        "https://[::ffff:192.168.1.5]/video.mp4",
        "https://[::ffff:169.254.169.254]/video.mp4",
        "https://224.0.0.1/video.mp4",
        "http://youtube.com/watch?v=abc",
        "https://user:pass@youtube.com/watch?v=abc",
        "file:///C:/Windows/System32/cmd.exe",
    ],
)
def test_m10_ssrf_ipv6_mapped_and_protocol_blocks(bad_url: str) -> None:
    with pytest.raises(SecurityError):
        validate_download_url(bad_url, allow_localhost=False)


@pytest.mark.security
def test_m10_unicode_accents_spaces_emojis_long_names_and_collisions(tmp_path: Path) -> None:
    orig = tmp_path / "vídeo ação café 🎬 (original).txt"
    orig.write_text("conteúdo intacto", encoding="utf-8")

    # 1. Nomes com espacos, acentos e emojis preservados e sem colisao
    out1 = build_output_path(tmp_path, orig.stem, "txt", protected_sources=[orig])
    assert out1 != orig
    assert "(1)" in out1.name

    with staged_output_file(tmp_path, orig.stem, "txt", protected_sources=[orig]) as (tmp_f, desired):
        tmp_f.write_text("novo arquivo", encoding="utf-8")
        final1 = promote_temp_to_final(tmp_f, desired, protected_sources=[orig])
    assert final1.is_file()
    assert orig.read_text(encoding="utf-8") == "conteúdo intacto"

    # 2. Nome excessivamente longo truncado com seguranca preservando extensao
    long_name = "a" * 300 + ".mp4"
    sanitized = sanitize_filename(long_name)
    assert len(sanitized) <= 160
    assert sanitized.endswith(".mp4")


@pytest.mark.security
def test_m10_archive_cli_password_control_char_rejection() -> None:
    assert _validate_cli_password("SenhaForte!123") == "SenhaForte!123"
    assert _validate_cli_password(None) is None
    with pytest.raises(SecurityError):
        _validate_cli_password("abc\ndef")
    with pytest.raises(SecurityError):
        _validate_cli_password("abc\x00def")
