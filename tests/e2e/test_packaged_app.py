"""Testes E2E do aplicativo empacotado (MediaForge.exe --onedir e versao portatil ZIP)."""

from __future__ import annotations

import os
import subprocess
import zipfile
from pathlib import Path

import pytest

from mediaforge import __version__

ROOT = Path(__file__).resolve().parents[2]
EXE_PATH = ROOT / "dist" / "MediaForge" / "MediaForge.exe"
PORTABLE_ZIP = ROOT / "dist" / "release" / f"MediaForge-v{__version__}-windows-x64-portable.zip"


@pytest.mark.e2e
def test_packaged_executable_version_and_smoke_test(tmp_path: Path) -> None:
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
        timeout=60,
    )
    assert smoke.returncode == 0
    assert (tmp_path / "profile" / "mediaforge.db").is_file()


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
        timeout=60,
    )
    assert res.returncode == 0
    # Modo portatil deve criar data/mediaforge.db dentro da propria pasta portatil!
    assert (portable_root / "data" / "mediaforge.db").is_file()
