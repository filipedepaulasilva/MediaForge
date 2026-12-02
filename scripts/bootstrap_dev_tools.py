"""Baixa ferramentas essenciais locais (FFmpeg LGPL-shared oficial e Deno oficial) em `.tools/`.

Uso estrito para desenvolvimento e testes locais no workspace; nao altera o sistema global.
"""

from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path

from mediaforge.core.paths import AppPaths
from mediaforge.services.dependency_manager import DependencyManager

FFMPEG_RELEASES_API = "https://api.github.com/repos/BtbN/FFmpeg-Builds/releases/tags/latest"
DENO_RELEASES_API = "https://api.github.com/repos/denoland/deno/releases/latest"


def _fetch_json(url: str) -> dict:
    req = urllib.request.Request(  # noqa: S310
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "MediaForge-DevBootstrap/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    tools_root = root / ".tools"
    tools_root.mkdir(parents=True, exist_ok=True)

    paths = AppPaths.resolve(base_override=tools_root / "_bootstrap_state", portable=True)
    # Direciona tools_dir diretamente para `.tools` do workspace
    dep_paths = AppPaths(
        root_dir=root,
        data_dir=paths.data_dir,
        config_dir=paths.config_dir,
        logs_dir=paths.logs_dir,
        cache_dir=paths.cache_dir,
        tools_dir=tools_root,
        temp_dir=paths.temp_dir,
        db_path=paths.db_path,
        default_output_dir=paths.default_output_dir,
        is_portable=True,
    )
    dm = DependencyManager(dep_paths)

    ffmpeg_info = dm.detect_one("ffmpeg")
    if not ffmpeg_info.is_available:
        print("Consultando release oficial BtbN/FFmpeg-Builds (build win64-lgpl-shared)...")
        release = _fetch_json(FFMPEG_RELEASES_API)
        asset_url = ""
        for asset in release.get("assets", []):
            name = str(asset.get("name", ""))
            # Prefere build estavel LGPL-shared (compativel com distribuicao LGPL)
            if name.endswith("-win64-lgpl-shared.zip") and "master" not in name:
                asset_url = str(asset["browser_download_url"])
                break
        if not asset_url:
            for asset in release.get("assets", []):
                name = str(asset.get("name", ""))
                if name.endswith("-win64-lgpl-shared.zip"):
                    asset_url = str(asset["browser_download_url"])
                    break
        if asset_url:
            print(f"Baixando FFmpeg oficial: {asset_url}")
            info = dm.install_zip_from_official_url(dep_key="ffmpeg", url=asset_url)
            print(f"FFmpeg instalado: {info.status.value} | {info.version} | {info.executable_path}")
        else:
            print("AVISO: Asset win64-lgpl-shared.zip nao encontrado na release BtbN.")
    else:
        print(f"FFmpeg ja disponivel: {ffmpeg_info.version} ({ffmpeg_info.executable_path})")

    deno_info = dm.detect_one("deno")
    if not deno_info.is_available:
        print("Consultando release oficial denoland/deno...")
        release = _fetch_json(DENO_RELEASES_API)
        asset_url = ""
        sha_url = ""
        for asset in release.get("assets", []):
            name = str(asset.get("name", ""))
            if name == "deno-x86_64-pc-windows-msvc.zip":
                asset_url = str(asset["browser_download_url"])
            elif name == "deno-x86_64-pc-windows-msvc.zip.sha256sum":
                sha_url = str(asset["browser_download_url"])
        expected_sha = None
        if sha_url:
            req = urllib.request.Request(sha_url, headers={"User-Agent": "MediaForge-DevBootstrap/1.0"})  # noqa: S310
            with urllib.request.urlopen(req, timeout=20) as resp:  # noqa: S310
                sha_text = resp.read().decode("utf-8")
                match = re.search(r"\b([0-9a-fA-F]{64})\b", sha_text)
                expected_sha = match.group(1) if match else None
        if asset_url:
            print(f"Baixando Deno oficial: {asset_url}")
            info = dm.install_zip_from_official_url(
                dep_key="deno",
                url=asset_url,
                expected_sha256=expected_sha,
            )
            print(f"Deno instalado: {info.status.value} | {info.version} | {info.executable_path}")
        else:
            print("AVISO: Asset deno-x86_64-pc-windows-msvc.zip nao encontrado.")
    else:
        print(f"Deno ja disponivel: {deno_info.version} ({deno_info.executable_path})")


if __name__ == "__main__":
    main()
