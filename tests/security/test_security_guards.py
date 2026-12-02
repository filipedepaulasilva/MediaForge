"""Testes de seguranca da fundacao (M1): arquivos, colisoes, Zip Slip, bombs, CSV, subprocessos."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from mediaforge.core.errors import SecurityError, ValidationError
from mediaforge.security.archive_guard import (
    ArchiveMemberMeta,
    ArchiveSecurityLimits,
    validate_archive_members,
    validate_member_target,
)
from mediaforge.security.csv_guard import sanitize_csv_cell, sanitize_csv_row
from mediaforge.security.file_safety import (
    build_output_path,
    promote_temp_to_final,
    resolve_collision,
    safe_remove_temp_file,
    sanitize_filename,
    staged_output_file,
)
from mediaforge.security.log_redactor import redact_sensitive_text
from mediaforge.security.subprocess_runner import run_subprocess
from mediaforge.security.validators import (
    compute_sha256,
    validate_input_file,
    validate_safe_argument,
    verify_sha256,
)


@pytest.mark.security
def test_filename_sanitization_unicode_emojis_and_reserved() -> None:
    assert sanitize_filename("Relatório Final 🚀 2026.pdf") == "Relatório Final 🚀 2026.pdf"
    assert sanitize_filename("bad:name*with?chars<>|.mp4") == "bad_name_with_chars___.mp4"
    assert sanitize_filename("CON.txt").startswith("_CON")
    assert sanitize_filename("NUL").startswith("_NUL")
    assert sanitize_filename("   ").startswith("mediaforge")


@pytest.mark.security
def test_collision_resolution_and_original_preservation(tmp_path: Path) -> None:
    original = tmp_path / "video.mp4"
    original.write_bytes(b"ORIGINAL_DATA")

    first = resolve_collision(original)
    assert first.name == "video (1).mp4"
    first.write_bytes(b"FIRST")

    second = resolve_collision(original)
    assert second.name == "video (2).mp4"

    # Staging atomico nunca altera o original
    with staged_output_file(tmp_path, "video", "mp4", protected_sources=[original]) as (tmp_f, desired):
        tmp_f.write_bytes(b"CONVERTED")
        final = promote_temp_to_final(tmp_f, desired, protected_sources=[original])

    assert final != original
    assert final.name == "video (2).mp4"
    assert original.read_bytes() == b"ORIGINAL_DATA"


@pytest.mark.security
def test_safe_remove_refuses_non_temp_user_files(tmp_path: Path) -> None:
    user_file = tmp_path / "documento_importante.pdf"
    user_file.write_bytes(b"%PDF-1.4 content")
    safe_remove_temp_file(user_file)
    assert user_file.exists()


@pytest.mark.security
def test_input_validator_rejects_empty_missing_and_spoofed_executables(tmp_path: Path) -> None:
    with pytest.raises(ValidationError):
        validate_input_file(tmp_path / "nao_existe.pdf")

    empty = tmp_path / "vazio.txt"
    empty.write_bytes(b"")
    with pytest.raises(ValidationError):
        validate_input_file(empty)

    # Executavel Windows disfarcado de PDF
    spoofed_exe = tmp_path / "boleto.pdf"
    spoofed_exe.write_bytes(b"MZ\x90\x00\x03\x00\x00\x00fake_pe_header")
    with pytest.raises(SecurityError):
        validate_input_file(spoofed_exe)

    # Texto puro renomeado para .png
    fake_png = tmp_path / "falso.png"
    fake_png.write_text("isto nao e uma imagem png", encoding="utf-8")
    with pytest.raises(ValidationError):
        validate_input_file(fake_png)

    # Arquivo valido com acentos e espacos
    valid_pdf = tmp_path / "contrato ação 2026.pdf"
    valid_pdf.write_bytes(b"%PDF-1.7\n1 0 obj\n<<>>\nendobj\n")
    assert validate_input_file(valid_pdf) == valid_pdf.resolve()


@pytest.mark.security
@pytest.mark.parametrize(
    "malicious_name",
    [
        "../evil.txt",
        "subdir/../../evil.txt",
        "..\\..\\Windows\\System32\\evil.dll",
        "/etc/passwd",
        "C:\\Windows\\evil.exe",
        "\\\\server\\share\\evil.txt",
        "foo:bar.txt",
        "bad\x00name.txt",
    ],
)
def test_archive_guard_blocks_zip_slip_and_traversal(tmp_path: Path, malicious_name: str) -> None:
    dest = tmp_path / "extract"
    dest.mkdir()
    with pytest.raises(SecurityError):
        validate_member_target(malicious_name, dest)


@pytest.mark.security
def test_archive_guard_blocks_symlinks_and_bombs(tmp_path: Path) -> None:
    dest = tmp_path / "extract"
    dest.mkdir()

    # Symlink malicioso
    with pytest.raises(SecurityError):
        validate_archive_members(
            [ArchiveMemberMeta(name="link.txt", uncompressed_size=10, is_symlink=True)],
            dest,
        )

    # Archive bomb por razao de compressao extrema
    with pytest.raises(SecurityError):
        validate_archive_members(
            [
                ArchiveMemberMeta(
                    name="bomb.bin",
                    uncompressed_size=500 * 1024 * 1024,
                    compressed_size=1024,
                )
            ],
            dest,
        )

    # Archive bomb por contagem excessiva de arquivos
    limits = ArchiveSecurityLimits(max_entries=5)
    with pytest.raises(SecurityError):
        validate_archive_members(
            [ArchiveMemberMeta(name=f"f{i}.txt", uncompressed_size=10) for i in range(6)],
            dest,
            limits=limits,
        )


@pytest.mark.security
def test_csv_formula_injection_protection() -> None:
    assert sanitize_csv_cell("=CMD|' /C calc'!A0").startswith("'")
    assert sanitize_csv_cell("+1+1").startswith("'")
    assert sanitize_csv_cell("@SUM(A1:A2)").startswith("'")
    assert sanitize_csv_cell("-2+3").startswith("'")
    # Numeros negativos legitimos preservados
    assert sanitize_csv_cell("-42.5") == "-42.5"
    assert sanitize_csv_cell(-100) == "-100"
    assert sanitize_csv_row(["Nome", '=HYPERLINK("http://evil")']) == [
        "Nome",
        '\'=HYPERLINK("http://evil")',
    ]


@pytest.mark.security
def test_subprocess_runner_rejects_string_shell_and_null_bytes() -> None:
    with pytest.raises(SecurityError):
        run_subprocess("echo hello")  # type: ignore[arg-type]

    with pytest.raises(SecurityError):
        run_subprocess([sys.executable, "-c", "print('hi\x00')"])

    with pytest.raises(SecurityError):
        validate_safe_argument("abc\n--evil")

    res = run_subprocess([sys.executable, "-c", "print('safe-ok')"])
    assert res.returncode == 0
    assert "safe-ok" in res.stdout


@pytest.mark.security
def test_sha256_and_log_redaction(tmp_path: Path) -> None:
    sample = tmp_path / "sample.bin"
    sample.write_bytes(b"mediaforge-integrity-test")
    digest = compute_sha256(sample)
    assert verify_sha256(sample, digest) is True
    assert verify_sha256(sample, "0" * 64) is False

    redacted = redact_sensitive_text(
        "7z x -pMinhaSenhaSecreta archive.7z Bearer eyJhbGciOiJIUzI1NiJ9"
    )
    assert "MinhaSenhaSecreta" not in redacted
    assert "eyJhbGciOiJIUzI1NiJ9" not in redacted


@pytest.mark.security
def test_build_output_path_never_overwrites_source(tmp_path: Path) -> None:
    src = tmp_path / "foto.png"
    src.write_bytes(b"\x89PNG\r\n\x1a\n")
    out = build_output_path(tmp_path, "foto", "png", protected_sources=[src])
    assert out != src
    assert out.name == "foto (1).png"
