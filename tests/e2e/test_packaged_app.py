"""Testes E2E do aplicativo empacotado (MediaForge.exe --onedir, versao portatil ZIP, instalador Inno Setup e preservacao rc.1)."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import zipfile
from pathlib import Path

import pytest

from mediaforge import __version__

ROOT = Path(__file__).resolve().parents[2]
EXE_PATH = ROOT / "dist" / "MediaForge" / "MediaForge.exe"
RELEASE_DIR = ROOT / "dist" / "release"
PORTABLE_ZIP = RELEASE_DIR / f"MediaForge-v{__version__}-windows-x64-portable.zip"
SETUP_EXE = RELEASE_DIR / f"MediaForge-v{__version__}-windows-x64-setup.exe"
SHA256_FILE = RELEASE_DIR / "SHA256SUMS.txt"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


@pytest.mark.e2e
def test_packaged_executable_version_smoke_and_real_conversions(tmp_path: Path) -> None:
    if not EXE_PATH.is_file():
        pytest.skip("Executável empacotado ainda não gerado (execute scripts/build_release.py).")

    ver = subprocess.run(
        [str(EXE_PATH), "--version"],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    assert __version__ in ver.stdout

    env = os.environ.copy()
    env["MEDIAFORGE_DATA_DIR"] = str(tmp_path / "profile")
    smoke = subprocess.run(
        [str(EXE_PATH), "--smoke-test"],
        env=env,
        capture_output=True,
        text=True,
        check=True,
        timeout=90,
    )
    assert smoke.returncode == 0
    assert (tmp_path / "profile" / "mediaforge.db").is_file()

    # Auto-teste E2E real dentro do MediaForge.exe empacotado (video, audio, imagem, DOCX->PDF, PDF merge, ZIP->7Z)
    e2e_dir = tmp_path / "exe_e2e"
    self_test = subprocess.run(
        [str(EXE_PATH), "--self-test-dir", str(e2e_dir)],
        env=env,
        capture_output=True,
        text=True,
        check=True,
        timeout=180,
    )
    assert self_test.returncode == 0
    report_path = e2e_dir / "e2e_report.json"
    assert report_path.is_file()
    report = json.loads(report_path.read_text(encoding="utf-8"))
    checks = report["checks"]
    for key in ("image", "document_and_pdf", "archive", "video_and_audio"):
        val = str(checks.get(key) or "")
        assert val.startswith("OK"), f"Check E2E falhou: {key} -> {val}"


@pytest.mark.e2e
def test_portable_zip_structure_licenses_and_isolated_execution(tmp_path: Path) -> None:
    if not PORTABLE_ZIP.is_file():
        pytest.skip("Versão portátil ZIP ainda não gerada (execute scripts/build_release.py).")

    with zipfile.ZipFile(PORTABLE_ZIP, "r") as zf:
        names = zf.namelist()
        assert any(n.endswith("/portable.marker") for n in names)
        assert any(n.endswith("/LICENSE") for n in names)
        assert any(n.endswith("/THIRD_PARTY_NOTICES.md") for n in names)
        assert any(n.endswith("/MediaForge.exe") for n in names)
        assert any("/licenses/" in n for n in names)
        # Conformidade LGPLv3: DLLs Qt soltas (--onedir)
        assert any(n.endswith("Qt6Core.dll") for n in names)
        # Ferramentas essenciais LGPL/MIT redistribuiveis
        assert any(n.endswith("/tools/ffmpeg/bin/ffmpeg.exe") for n in names)
        assert any(n.endswith("/tools/deno/deno.exe") for n in names)

        extract_dir = tmp_path / "portable_run"
        zf.extractall(extract_dir)  # noqa: S202

    portable_exe = next(extract_dir.rglob("MediaForge.exe"))
    portable_root = portable_exe.parent
    assert (portable_root / "portable.marker").is_file()

    env = os.environ.copy()
    env.pop("MEDIAFORGE_DATA_DIR", None)
    res = subprocess.run(
        [str(portable_exe), "--smoke-test"],
        cwd=str(portable_root),
        env=env,
        capture_output=True,
        text=True,
        check=True,
        timeout=90,
    )
    assert res.returncode == 0
    # Modo portatil deve criar data/mediaforge.db dentro da propria pasta portatil!
    assert (portable_root / "data" / "mediaforge.db").is_file()

    # Executa conversoes reais tambem a partir do ZIP portatil extraido
    port_e2e = tmp_path / "portable_e2e"
    res2 = subprocess.run(
        [str(portable_exe), "--self-test-dir", str(port_e2e)],
        cwd=str(portable_root),
        env=env,
        capture_output=True,
        text=True,
        check=True,
        timeout=180,
    )
    assert res2.returncode == 0
    report = json.loads((port_e2e / "e2e_report.json").read_text(encoding="utf-8"))
    for key in ("image", "document_and_pdf", "archive", "video_and_audio"):
        assert str(report["checks"].get(key) or "").startswith("OK")


@pytest.mark.e2e
def test_installer_checksums_sbom_and_previous_release_preservation() -> None:
    if not PORTABLE_ZIP.is_file():
        pytest.skip("Artefatos de release ainda não gerados.")

    assert SHA256_FILE.is_file()
    assert (RELEASE_DIR / "sbom-cyclonedx.json").is_file()
    sha_text = SHA256_FILE.read_text(encoding="utf-8")
    assert _sha256(PORTABLE_ZIP) in sha_text

    if SETUP_EXE.is_file():
        with SETUP_EXE.open("rb") as fh:
            assert fh.read(2) == b"MZ"
        assert _sha256(SETUP_EXE) in sha_text

    # Verifica preservacao dos artefatos rc.1 anteriores quando presentes no workspace
    rc1_zip = RELEASE_DIR / "MediaForge-v1.0.0-rc.1-windows-x64-portable.zip"
    if rc1_zip.is_file():
        assert rc1_zip.stat().st_size > 1024 * 1024
