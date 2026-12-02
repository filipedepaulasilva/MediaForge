"""Testes profundos da camada critica de seguranca (>90% cobertura em src/mediaforge/security)."""

from __future__ import annotations

import logging
import sys
import threading
import time
from pathlib import Path

import pytest

from mediaforge.core.errors import SecurityError, TaskCancelledError, ValidationError
from mediaforge.security.archive_guard import (
    ArchiveMemberMeta,
    ArchiveSecurityLimits,
    ensure_not_symlink_on_disk,
    is_zip_info_symlink,
    validate_archive_members,
    validate_member_target,
)
from mediaforge.security.csv_guard import sanitize_csv_cell
from mediaforge.security.file_safety import (
    check_disk_space,
    cleanup_stale_temp_files,
    create_temp_staging_path,
    ensure_writable_directory,
    is_mediaforge_temp_file,
    promote_temp_to_final,
    safe_remove_temp_file,
    sanitize_filename,
    staged_output_file,
)
from mediaforge.security.log_redactor import LogRedactorFilter, redact_sensitive_text
from mediaforge.security.subprocess_runner import (
    ActiveProcessRegistry,
    run_subprocess,
    terminate_process_tree,
)
from mediaforge.security.validators import (
    detect_file_signature,
    validate_input_file,
    verify_sha256,
)


@pytest.mark.security
@pytest.mark.parametrize(
    ("filename", "payload", "expected_sig"),
    [
        ("a.pdf", b"%PDF-1.7\n1 0 obj", "pdf"),
        ("a.png", b"\x89PNG\r\n\x1a\nxxxx", "png"),
        ("a.jpg", b"\xff\xd8\xff\xe0xxxx", "jpeg"),
        ("a.gif", b"GIF89a000000", "gif"),
        ("a.bmp", b"BM00000000", "bmp"),
        ("a.tiff", b"II*\x00xxxx", "tiff"),
        ("a.ico", b"\x00\x00\x01\x00xxxx", "ico"),
        ("a.psd", b"8BPS\x00\x01xxxx", "psd"),
        ("a.zip", b"PK\x03\x04xxxx", "zip_container"),
        ("a.7z", b"7z\xbc\xaf\x27\x1cxxxx", "7z"),
        ("a.rar", b"Rar!\x1a\x07\x01\x00", "rar"),
        ("a.gz", b"\x1f\x8b\x08\x00xxxx", "gz"),
        ("a.bz2", b"BZh91AY&SY", "bz2"),
        ("a.xz", b"\xfd7zXZ\x00xxxx", "xz"),
        ("a.webp", b"RIFF\x00\x00\x00\x00WEBP", "webp"),
        ("a.wav", b"RIFF\x00\x00\x00\x00WAVE", "wav"),
        ("a.avi", b"RIFF\x00\x00\x00\x00AVI ", "avi"),
        ("a.bin", b"RIFF\x00\x00\x00\x00XXXX", "riff"),
        ("a.mp4", b"\x00\x00\x00\x18ftypisom", "isobmff"),
        ("a.mkv", b"\x1a\x45\xdf\xa3xxxx", "ebml"),
        ("a.flac", b"fLaC\x00\x00\x00\x22", "flac"),
        ("a.ogg", b"OggS\x00\x02xxxx", "ogg"),
        ("a.mp3", b"ID3\x03\x00\x00\x00", "mp3_or_mpeg"),
        ("a.flv", b"FLV\x01\x05\x00\x00", "flv"),
        ("a.aiff", b"FORM\x00\x00\x00\x00AIFF", "aiff"),
        ("a.doc", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1xxxx", "ole2"),
        ("a.wmv", b"\x30\x26\xb2\x75\x8e\x66\xcf\x11xxxx", "asf"),
        ("a.rtf", b"{\\rtf1\\ansi test}", "rtf"),
        ("a.ppm", b"P6\n1 1\n255\n\x00\x00\x00", "ppm"),
        ("a.exe", b"MZ\x90\x00\x03\x00", "pe_executable"),
        ("a.elf", b"\x7fELF\x02\x01\x01", "elf_executable"),
        ("a.txt", b"Texto simples UTF-8", "text"),
        ("a.dat", b"\x01\x00\x02\x00\x03\x00\x04", "binary"),
    ],
)
def test_detect_all_file_signatures_and_extension_validation(
    tmp_path: Path,
    filename: str,
    payload: bytes,
    expected_sig: str,
) -> None:
    fp = tmp_path / filename
    fp.write_bytes(payload)
    assert detect_file_signature(fp) == expected_sig

    if expected_sig in {"pe_executable", "elf_executable"}:
        with pytest.raises(SecurityError):
            validate_input_file(fp)
    elif filename not in {"a.bin", "a.dat"}:
        assert validate_input_file(fp) == fp.resolve()


@pytest.mark.security
def test_validators_tar_empty_dir_maxsize_and_sha256(tmp_path: Path) -> None:
    # TAR magic no offset 257
    tar_fp = tmp_path / "sample.tar"
    tar_fp.write_bytes(b"\x00" * 257 + b"ustar" + b"\x00" * 50)
    assert detect_file_signature(tar_fp) == "tar"
    assert validate_input_file(tar_fp) == tar_fp.resolve()

    # Diretorio nao e arquivo valido
    with pytest.raises(ValidationError):
        validate_input_file(tmp_path)

    # Limite de tamanho maximo
    big = tmp_path / "big.txt"
    big.write_bytes(b"a" * 200)
    with pytest.raises(SecurityError):
        validate_input_file(big, max_size_bytes=50)

    # SHA-256 invalido por comprimento
    assert verify_sha256(big, "short") is False


@pytest.mark.security
def test_file_safety_edge_cases_cleanup_and_disk_check(tmp_path: Path) -> None:
    # Nome muito longo truncado mantendo extensao
    long_name = sanitize_filename("a" * 250 + ".mp4", max_length=40)
    assert long_name.endswith(".mp4")
    assert len(long_name) <= 40

    # Espaco em disco absurdo deve falhar
    with pytest.raises(ValidationError):
        check_disk_space(tmp_path, 10**18)
    check_disk_space(tmp_path, 0)

    # Staging sem extensao + limpeza de temporarios orfaos
    tmp_no_ext = create_temp_staging_path(tmp_path)
    tmp_no_ext.write_bytes(b"tmp")
    assert is_mediaforge_temp_file(tmp_no_ext)

    user_keep = tmp_path / "manter.txt"
    user_keep.write_text("preservar", encoding="utf-8")
    removed = cleanup_stale_temp_files(tmp_path)
    assert removed == 1
    assert user_keep.exists()
    assert not tmp_no_ext.exists()

    # Promocao de arquivo temporario inexistente ou vazio falha
    with pytest.raises(ValidationError):
        promote_temp_to_final(tmp_path / "nao_existe.mediaforge.tmp", tmp_path / "dst.txt")

    empty_tmp = create_temp_staging_path(tmp_path, target_ext="txt")
    empty_tmp.write_bytes(b"")
    with pytest.raises(ValidationError):
        promote_temp_to_final(empty_tmp, tmp_path / "dst.txt")
    assert not empty_tmp.exists()

    # Validador falhando limpa o temporario
    bad_tmp = create_temp_staging_path(tmp_path, target_ext="txt")
    bad_tmp.write_bytes(b"bad")
    with pytest.raises(ValueError, match="corrompido"):
        promote_temp_to_final(
            bad_tmp,
            tmp_path / "dst.txt",
            validator=lambda _p: (_ for _ in ()).throw(ValueError("corrompido")),
        )
    assert not bad_tmp.exists()

    # Context manager staged_output_file limpa temporario em excecao
    created_tmp: list[Path] = []

    def _fail_inside_stage() -> None:
        with staged_output_file(tmp_path, "falha", "txt") as (tf, _):
            tf.write_bytes(b"parcial")
            created_tmp.append(tf)
            raise RuntimeError("abort")

    with pytest.raises(RuntimeError, match="abort"):
        _fail_inside_stage()
    assert not created_tmp[0].exists()

    # safe_remove_temp_file com diretorio temporario e None
    safe_remove_temp_file(None)
    tmp_dir = create_temp_staging_path(tmp_path, prefix="dir")
    tmp_dir.mkdir()
    (tmp_dir / "x.txt").write_text("x", encoding="utf-8")
    safe_remove_temp_file(tmp_dir)
    assert not tmp_dir.exists()

    assert ensure_writable_directory(tmp_path / "sub_ok").is_dir()


@pytest.mark.security
def test_archive_guard_and_csv_and_redactor_edge_cases(tmp_path: Path) -> None:
    dest = tmp_path / "extract"
    dest.mkdir()
    assert validate_member_target("pasta/sub/arquivo.txt", dest) == (dest / "pasta/sub/arquivo.txt").resolve()

    # Tamanho negativo e limite de arquivo unico/total
    with pytest.raises(SecurityError):
        validate_archive_members([ArchiveMemberMeta("a.txt", -1)], dest)
    with pytest.raises(SecurityError):
        validate_archive_members(
            [ArchiveMemberMeta("huge.bin", 200)],
            dest,
            limits=ArchiveSecurityLimits(max_single_file_bytes=100),
        )
    with pytest.raises(SecurityError):
        validate_archive_members(
            [ArchiveMemberMeta("a.bin", 60), ArchiveMemberMeta("b.bin", 60)],
            dest,
            limits=ArchiveSecurityLimits(max_total_uncompressed_bytes=100),
        )

    assert is_zip_info_symlink(0o120777 << 16) is True
    assert is_zip_info_symlink(0o100644 << 16) is False
    ensure_not_symlink_on_disk(dest / "nao_link.txt")

    # CSV guard edge cases
    assert sanitize_csv_cell(None) == ""
    assert sanitize_csv_cell("   ") == "   "
    assert sanitize_csv_cell("=1+1", enabled=False) == "=1+1"

    # LogRedactorFilter com texto vazio e formatacao
    assert redact_sensitive_text("") == ""
    flt = LogRedactorFilter()
    rec = logging.LogRecord("mf", logging.INFO, "", 1, "token=%s", ("segredo123",), None)
    assert flt.filter(rec) is True
    assert "segredo123" not in str(rec.msg)


@pytest.mark.security
def test_subprocess_runner_cancel_timeout_and_registry() -> None:
    reg = ActiveProcessRegistry()

    # Cancelamento durante execucao real de subprocesso
    cancel_ev = threading.Event()

    def _trigger_cancel() -> None:
        time.sleep(0.15)
        cancel_ev.set()

    threading.Thread(target=_trigger_cancel, daemon=True).start()
    with pytest.raises(TaskCancelledError):
        run_subprocess(
            [sys.executable, "-c", "import time; time.sleep(10)"],
            cancel_event=cancel_ev,
            registry=reg,
        )
    assert reg.active_pids() == []

    # Timeout real
    with pytest.raises(TimeoutError):
        run_subprocess(
            [sys.executable, "-c", "import time; time.sleep(10)"],
            timeout=0.2,
            registry=reg,
        )
    assert reg.active_pids() == []

    # Cancelamento ja disparado antes de iniciar
    already_cancelled = threading.Event()
    already_cancelled.set()
    with pytest.raises(TaskCancelledError):
        run_subprocess([sys.executable, "-c", "print(1)"], cancel_event=already_cancelled)

    # Encerrar PID inexistente nao falha
    terminate_process_tree(999_999_999)
    assert reg.terminate_all() == 0

    # Registro com processo vivo encerrado via terminate_all()
    import subprocess as sp

    live_proc = sp.Popen(
        [sys.executable, "-c", "import time; time.sleep(20)"],
        stdout=sp.PIPE,
        stderr=sp.PIPE,
        text=True,
    )
    reg.register(live_proc)
    assert live_proc.pid in reg.active_pids()
    assert reg.terminate_all(timeout=2.0) == 1
    assert reg.active_pids() == []
    if live_proc.stdout:
        live_proc.stdout.close()
    if live_proc.stderr:
        live_proc.stderr.close()


@pytest.mark.security
def test_file_safety_cross_volume_fallback_and_nonexistent_dir(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import os

    # Testa fallback de os.replace quando levanta OSError (ex.: cross-volume) na 1a tentativa
    tmp_f = create_temp_staging_path(tmp_path, target_ext="txt")
    tmp_f.write_text("conteudo-fallback", encoding="utf-8")
    desired = tmp_path / "promovido.txt"
    real_replace = os.replace
    calls = {"n": 0}

    def _flaky_replace(src: object, dst: object) -> None:
        calls["n"] += 1
        if calls["n"] == 1:
            raise OSError("EXDEV simulated")
        real_replace(src, dst)  # type: ignore[arg-type]

    monkeypatch.setattr(os, "replace", _flaky_replace)
    final = promote_temp_to_final(tmp_f, desired)
    assert final.read_text(encoding="utf-8") == "conteudo-fallback"
    assert cleanup_stale_temp_files(tmp_path / "dir_inexistente") == 0
