"""Pipeline automatizado de build Windows x64: PyInstaller --onedir, Portable ZIP, Inno Setup e SHA-256."""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from mediaforge import __version__


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def _copy_redistributable_tools(root: Path, bundle_dir: Path) -> list[str]:
    """Copia apenas ferramentas essenciais legalmente redistribuiveis (Deno MIT e FFmpeg LGPL-shared)."""
    bundled: list[str] = []
    tools_src = root / ".tools"
    tools_dst = bundle_dir / "tools"
    tools_dst.mkdir(parents=True, exist_ok=True)

    # 1. Deno (MIT License)
    deno_exe = tools_src / "deno" / "deno.exe"
    if deno_exe.is_file():
        dst = tools_dst / "deno"
        dst.mkdir(parents=True, exist_ok=True)
        shutil.copy2(deno_exe, dst / "deno.exe")
        bundled.append("Deno (MIT)")

    # 2. FFmpeg LGPL-shared (LGPL-2.1+, NUNCA inclui builds GPL)
    ffmpeg_root = tools_src / "ffmpeg"
    if ffmpeg_root.is_dir():
        for candidate in ffmpeg_root.iterdir():
            if candidate.is_dir() and "lgpl" in candidate.name.lower() and "gpl" not in candidate.name.lower().replace("lgpl", ""):
                bin_dir = candidate / "bin"
                if (bin_dir / "ffmpeg.exe").is_file() and (bin_dir / "ffprobe.exe").is_file():
                    dst_bin = tools_dst / "ffmpeg" / "bin"
                    dst_bin.mkdir(parents=True, exist_ok=True)
                    for item in bin_dir.iterdir():
                        if item.is_file() and item.suffix.lower() in {".exe", ".dll"}:
                            shutil.copy2(item, dst_bin / item.name)
                    for lic_name in ("LICENSE.txt", "LICENSE"):
                        if (candidate / lic_name).is_file():
                            shutil.copy2(candidate / lic_name, tools_dst / "ffmpeg" / "LICENSE.txt")
                    bundled.append(f"FFmpeg LGPL-shared ({candidate.name})")
                    break
    return bundled


def _find_iscc(root: Path) -> Path | None:
    local_iscc = root / ".tools" / "innosetup" / "ISCC.exe"
    if local_iscc.is_file():
        return local_iscc
    found = shutil.which("ISCC") or shutil.which("iscc")
    if found:
        return Path(found)
    for candidate in (
        Path(r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"),
        Path(r"C:\Program Files\Inno Setup 6\ISCC.exe"),
        Path(r"C:\Program Files\Inno Setup 7\ISCC.exe"),
        Path.home() / "AppData" / "Local" / "Programs" / "Inno Setup 6" / "ISCC.exe",
        Path.home() / "AppData" / "Local" / "Programs" / "Inno Setup 7" / "ISCC.exe",
    ):
        if candidate.is_file():
            return candidate
    return None


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    dist_dir = root / "dist"
    bundle_dir = dist_dir / "MediaForge"
    release_dir = dist_dir / "release"
    release_dir.mkdir(parents=True, exist_ok=True)

    # 1. PyInstaller --onedir
    pyinstaller_bin = Path(sys.executable).parent / "pyinstaller.exe"
    if not pyinstaller_bin.is_file():
        pyinstaller_bin = Path(shutil.which("pyinstaller") or "pyinstaller")

    print(f"[1/6] Executando PyInstaller --onedir (MediaForge v{__version__})...")
    subprocess.run(
        [
            str(pyinstaller_bin),
            "--noconfirm",
            "--clean",
            str(root / "installer" / "mediaforge.spec"),
        ],
        cwd=str(root),
        check=True,
    )
    exe_path = bundle_dir / "MediaForge.exe"
    if not exe_path.is_file():
        raise RuntimeError(f"Executavel nao encontrado em {exe_path}")

    # 2. Copiar avisos legais na raiz do bundle + ferramentas essenciais LGPL/MIT
    print("[2/6] Integrando avisos legais e ferramentas essenciais redistribuiveis (LGPL/MIT)...")
    for doc_name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
        shutil.copy2(root / doc_name, bundle_dir / doc_name)
    if (bundle_dir / "licenses").exists():
        shutil.rmtree(bundle_dir / "licenses")
    shutil.copytree(root / "licenses", bundle_dir / "licenses")
    bundled_tools = _copy_redistributable_tools(root, bundle_dir)
    print(f"    Ferramentas redistribuiveis integradas: {bundled_tools or 'Nenhuma local'}")

    # 3. Validar executavel empacotado REAL (--version e --smoke-test --portable)
    print("[3/6] Testando executavel empacotado real...")
    ver_res = subprocess.run(
        [str(exe_path), "--version"],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    print(f"    --version: {ver_res.stdout.strip()}")

    with tempfile.TemporaryDirectory(prefix="mf_exe_smoke_") as tmp_prof:
        env = os.environ.copy()
        env["MEDIAFORGE_DATA_DIR"] = tmp_prof
        subprocess.run(
            [str(exe_path), "--smoke-test"],
            env=env,
            check=True,
            timeout=60,
        )
    print("    --smoke-test no MediaForge.exe APROVADO!")

    # 4. Gerar Versao Portatil ZIP (com portable.marker)
    portable_zip = release_dir / f"MediaForge-v{__version__}-windows-x64-portable.zip"
    print(f"[4/6] Gerando versao portatil: {portable_zip.name}...")
    with zipfile.ZipFile(portable_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        root_folder = f"MediaForge-v{__version__}-portable"
        zf.writestr(
            f"{root_folder}/portable.marker",
            "Este arquivo ativa o modo portatil do MediaForge.\n",
        )
        for file_path in sorted(bundle_dir.rglob("*")):
            if file_path.is_file():
                rel = file_path.relative_to(bundle_dir).as_posix()
                zf.write(file_path, arcname=f"{root_folder}/{rel}")

    # 5. Compilar Instalador Windows via Inno Setup (se ISCC disponivel)
    setup_exe = release_dir / f"MediaForge-v{__version__}-windows-x64-setup.exe"
    iscc = _find_iscc(root)
    if iscc is not None:
        print(f"[5/6] Compilando instalador Windows com Inno Setup ({iscc})...")
        subprocess.run(
            [
                str(iscc),
                f"/DAppVersion={__version__}",
                str(root / "installer" / "mediaforge.iss"),
            ],
            cwd=str(root),
            check=True,
        )
    else:
        print("[5/6] AVISO: Inno Setup 6 (ISCC.exe) nao encontrado localmente; instalador .exe sera gerado no workflow Windows ou apos instalar Inno Setup 6.")

    # 6. Gerar SHA-256 e copiar SBOM
    print("[6/6] Gerando hashes SHA-256 e copiando SBOM...")
    sbom_src = root / "reports" / "sbom-cyclonedx.json"
    if sbom_src.is_file():
        shutil.copy2(sbom_src, release_dir / "sbom-cyclonedx.json")

    artifacts = [p for p in (exe_path, portable_zip, setup_exe) if p.is_file()]
    sha_lines: list[str] = []
    for art in artifacts:
        digest = _sha256(art)
        size_mb = art.stat().st_size / (1024 * 1024)
        sha_lines.append(f"{digest}  {art.name}")
        print(f"    {art.name}: {size_mb:.2f} MB | SHA-256: {digest}")

    (release_dir / "SHA256SUMS.txt").write_text("\n".join(sha_lines) + "\n", encoding="utf-8")
    print(f"Build finalizado em {release_dir}")


if __name__ == "__main__":
    main()
