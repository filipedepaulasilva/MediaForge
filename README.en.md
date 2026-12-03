<p align="center">
  <img src="assets/logo.svg" alt="MediaForge Logo" width="112" height="112">
</p>

<h1 align="center">MediaForge</h1>

<p align="center">
  <strong>Convert. Download. Simplify.</strong><br>
  A free, open-source universal file converter and local media downloader with two interfaces: Simple Mode and Advanced Mode.
</p>

<p align="center">
  <a href="README.md">Versão em Português</a> •
  <a href="docs/USER_GUIDE.md">User Guide (PT-BR)</a> •
  <a href="docs/FORMAT_COMPATIBILITY.md">Format Matrix</a> •
  <a href="docs/SECURITY_ARCHITECTURE.md">Security</a> •
  <a href="CHANGELOG.md">Changelog</a>
</p>

---

## Why MediaForge?

- **Free & Open Source (MIT)**: no ads, no subscriptions, no mandatory accounts, no telemetry, and no artificial file limits.
- **100% Local & Private**: conversions, PDF tools, image tools, and archive operations run offline on your machine; your files are never uploaded to external servers.
- **File Safety First**: original files are **never** modified or deleted automatically. Every output uses an isolated `.mediaforge.tmp` file, independent verification, atomic promotion, and collision numbering (`file (1).ext`).
- **Dual Interface (Simple + Advanced)**:
  - **Simple Mode (default on first launch)**: calm, uncluttered home screen, 3-step file conversion and media downloading, plain language with no technical jargon, and clear completion actions (*Open file*, *Open folder*, *Do another operation*).
  - **Advanced Mode (1 click or `Ctrl+M`)**: full technical control over validated codecs, CRF, bitrate, FPS, sample rate, audio channels, exact downloader streams (`format_id`), presets, PDF/image/media/archive power tools, and an **Advanced Diagnostics** center with sanitized export.
  - **Instant live switching**: switch between `[ Simple Mode | Advanced Mode ]` at any time without restarting and without losing active queue tasks, selected files, or analyzed links.

## Real Screenshots

| Simple Mode — Home (Light) | Simple Mode — Home (Dark) |
| :---: | :---: |
| ![Simple Home Light](assets/screenshots/simple/home_light.png) | ![Simple Home Dark](assets/screenshots/simple/home_dark.png) |

| Simple Converter (3 Steps) | Advanced Mode — Converter |
| :---: | :---: |
| ![Simple Converter](assets/screenshots/simple/converter_with_files.png) | ![Advanced Converter](assets/screenshots/advanced/converter_params.png) |

## Installation (Windows 10/11 x64)

Download official artifacts from [GitHub Releases](https://github.com/filipedepaulasilva/MediaForge/releases) and verify hashes against `SHA256SUMS.txt`:

1. **Windows Installer**: run `MediaForge-v<version>-windows-x64-setup.exe` (per-user install, no admin privileges required).
2. **Portable Edition**: extract `MediaForge-v<version>-windows-x64-portable.zip` to any writable folder and run `MediaForge.exe` (`portable.marker` isolates settings, SQLite history, and cache inside the folder).

> **Windows SmartScreen notice**: unsigned open-source builds may trigger a first-run SmartScreen prompt. Always verify the SHA-256 checksum in `SHA256SUMS.txt`.

## Developer Quick Start

```powershell
uv sync --extra dev
.venv\Scripts\python.exe scripts\bootstrap_dev_tools.py
.venv\Scripts\python.exe -m mediaforge

# Checks & test suite
.venv\Scripts\ruff.exe check src tests scripts
.venv\Scripts\mypy.exe src
.venv\Scripts\bandit.exe -c pyproject.toml -r src
.venv\Scripts\pip-audit.exe --desc off
.venv\Scripts\pytest.exe --ignore=tests/e2e --cov=mediaforge

# Package Windows x64 (--onedir, portable ZIP, Inno Setup)
.venv\Scripts\python.exe scripts\build_release.py
.venv\Scripts\pytest.exe tests/e2e/test_packaged_app.py -v
```

## Licensing & Responsible Use

- MediaForge source code is licensed under the **[MIT License](LICENSE)**.
- Third-party notices and full licenses are provided in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and [licenses/](licenses/). Packaged builds use PyInstaller `--onedir` for LGPL compliance (`PySide6` LGPL-3.0, `py7zr` LGPL-2.1+, FFmpeg LGPL-shared, Deno MIT).
- **Responsible Use**: MediaForge Downloader is strictly intended for content you own, public-domain works, or media you are authorized to download. It does **not** bypass DRM, paywalls, or browser cookies.
