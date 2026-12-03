<p align="right">
  <a href="README.md">Português (Brasil)</a> · <strong>English</strong>
</p>

<p align="center">
  <img src="assets/logo.svg" alt="MediaForge Official Logo" width="96" height="96">
</p>

<h1 align="center">MediaForge</h1>

<p align="center">
  <strong>MediaForge — Simple for those who need it. Powerful for those who want it.</strong><br>
  A free, open-source universal file converter, PDF & media toolkit, and local downloader for Windows.
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/static/v1?label=License&message=MIT&color=2563EB&style=flat-square" alt="MIT License"></a>
  <a href="https://github.com/filipedepaulasilva/MediaForge/tree/refactor/dual-interface-audit"><img src="https://img.shields.io/static/v1?label=Version&message=1.0.0-rc.1%20%7C%20RC.2%20in%20validation&color=F97316&style=flat-square" alt="main at 1.0.0-rc.1 and RC.2 in validation"></a>
  <a href="#installation-and-usage"><img src="https://img.shields.io/static/v1?label=Platform&message=Windows%2010%2F11%20x64&color=0F172A&style=flat-square" alt="Windows 10/11 x64"></a>
  <a href="#technical-documentation"><img src="https://img.shields.io/static/v1?label=Language&message=Python%203.12%2B%20%C2%B7%20PySide6&color=1D4ED8&style=flat-square" alt="Python 3.12+ and PySide6"></a>
  <a href="https://github.com/filipedepaulasilva/MediaForge/actions/workflows/ci.yml"><img src="https://github.com/filipedepaulasilva/MediaForge/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI Status"></a>
</p>

<p align="center">
  <img src="assets/banner-en.png" alt="MediaForge — Dual Interface: Simple Mode and Advanced Mode" width="100%">
</p>

> [!IMPORTANT]
> **Current branch status**: the `main` branch still holds the **`v1.0.0-rc.1`** codebase. Release Candidate **`v1.0.0-rc.2`** — introducing the **Dual Interface** (Simple Mode + Advanced Mode) and the complete **M10, M11, and M12** audit results — is currently in **final manual validation** on the **[`refactor/dual-interface-audit`](https://github.com/filipedepaulasilva/MediaForge/tree/refactor/dual-interface-audit)** branch. The screenshots and presentation on `main` were updated exclusively as documentation previewing `v1.0.0-rc.2` ahead of merging and release publication.

## Table of Contents

- [About MediaForge](#about-mediaforge)
- [RC.2 Preview and Branch Status](#rc2-preview-and-branch-status)
- [Two Interfaces for Every Workflow](#two-interfaces-for-every-workflow)
  - [Simple Mode](#simple-mode)
  - [Advanced Mode](#advanced-mode)
- [Features](#features)
- [Installation and Usage](#installation-and-usage)
- [Quality and Security](#quality-and-security)
- [Technical Documentation](#technical-documentation)

---

## About MediaForge

**MediaForge** is a **free, open-source** desktop application for **Windows 10 and Windows 11 (64-bit)** that brings together universal file conversion, practical PDF, image, video, audio, and archive tools, and a local downloader for authorized media.

It is built to replace ad-heavy online converters, artificial file caps, and uploading personal files to third-party servers:

- **Free for everyone**: open source under the MIT License, with no hidden paywalls.
- **No ads, no subscriptions, and no required accounts**: open the app and start right away.
- **Zero telemetry**: no usage analytics, tracking, or background data collection.
- **100% local processing and privacy**: your videos, photos, documents, and PDFs never leave your computer.
- **Original files are always preserved**: MediaForge **never** modifies or deletes source files automatically. Every output is written to an isolated temporary file (`.mediaforge.tmp`), independently verified before atomic placement, and collision-numbered (`file (1).ext`) so nothing is overwritten.
- **Batch conversion**: convert multiple files or entire folders at once with a shared task queue and safe cancellation.
- **Hardware acceleration**: supports **NVIDIA NVENC**, **Intel Quick Sync (QSV)**, and **AMD AMF** after real encoding verification on your hardware, with automatic CPU fallback if needed.
- **Dual interface in `v1.0.0-rc.2`**: **Simple Mode** (default for everyday tasks) and **Advanced Mode** (full technical control), powered by one shared engine and switchable on the fly.

---

## RC.2 Preview and Branch Status

For full transparency with users and contributors, the repository currently maintains two active branches:

| Branch | Codebase version | Contents | Status |
| :--- | :--- | :--- | :--- |
| **`main`** (current branch) | `v1.0.0-rc.1` | Initial single-interface baseline (11 modules) + updated documentation and screenshots | Kept intact pending final RC.2 approval |
| **[`refactor/dual-interface-audit`](https://github.com/filipedepaulasilva/MediaForge/tree/refactor/dual-interface-audit)** | **`v1.0.0-rc.2`** | **Dual Interface** (Simple + Advanced), M10 audit fixes, Advanced Diagnostics center, 152 passing tests, and manual validation kit | **In manual validation** (awaiting approval before merging to `main`) |

### Key improvements in `v1.0.0-rc.2` (Milestones M10, M11, and M12)

- **Dual Interface on a unified engine (M11)**: opens in **Simple Mode** by default (zero jargon, 3-step flows, and 27 ready-to-use actions in *More tools*), with instant switching to **Advanced Mode** via **`Ctrl+M`** without restarting or interrupting active tasks.
- **Real engine and security audit (M10)**: real CPU/GPU encoder probing for LGPL FFmpeg (blocking unstable encoders automatically), runtime GPU → CPU fallback, atomic staging with collision handling in the Downloader, SSRF/IPv6 hardening, and an audited compatibility matrix with **799 rules**.
- **Expanded verification and packaging (M12)**: **149 core tests + 3 packaged E2E tests** passing, **86.24%** overall coverage, **93.87%** security coverage, and zero findings across `ruff`, `mypy`, `bandit`, and `pip-audit`.

Explore the RC.2 codebase and full reports directly on **[`refactor/dual-interface-audit`](https://github.com/filipedepaulasilva/MediaForge/tree/refactor/dual-interface-audit)**.

---

## Two Interfaces for Every Workflow

In `v1.0.0-rc.2`, MediaForge offers two interfaces built on the same shared engine. Switch between **Simple Mode** and **Advanced Mode** at any time from the top-right switcher or by pressing **`Ctrl+M`** — **without restarting the app or interrupting running tasks**. Selected files, analyzed URLs, active queue items, theme, and history stay intact.

### Simple Mode

**Simple Mode** is the default experience in `v1.0.0-rc.2`, designed so anyone can convert files or download authorized media without facing technical jargon.

- **Three-step conversion**: drop your files, choose the target format (such as MP4, MP3, JPG, or PDF), and click **Convert now**.
- **Authorized video and audio downloads**: paste an authorized link (such as YouTube), choose **MP4 Video** or **MP3 Audio** (including playlists), and click **Download now**.
- **Automatic settings**: technical parameters are handled automatically, offering plain choices (*High*, *Balanced*, or *Smaller file*) only when relevant.
- **Minimalist interface**: calm home screen (*"What do you want to do?"*) with light, dark, and automatic Windows themes.
- **Clear completion flow**: plain-language warnings and a completion bar with **Open file**, **Open folder**, and **Do another operation**.
- **Extra ready-to-use tools**: **More tools** brings 27 everyday actions (merge/split/compress PDF, resize images, trim video/audio, extract archives, and more) in one place.

> Note: the screenshots below were captured from the Portuguese (`pt_BR`) UI; MediaForge includes built-in bilingual support (`pt_BR` and `en_US`).

| Home Screen — Dark Theme | Home Screen — Light Theme |
| :---: | :---: |
| ![Simple Mode Home Screen in Dark Theme](assets/screenshots/simple/home_dark.png) | ![Simple Mode Home Screen in Light Theme](assets/screenshots/simple/home_light.png) |

| 3-Step File Converter | Video & Audio Downloader |
| :---: | :---: |
| ![Simple Mode Converter with queued files](assets/screenshots/simple/converter_with_files.png) | ![Simple Mode Downloader](assets/screenshots/simple/downloader.png) |

| More Tools (27 Ready Actions) | Clear & Safe Completion |
| :---: | :---: |
| ![Simple Mode More Tools screen](assets/screenshots/simple/more_tools.png) | ![Operation completed preserving the original file](assets/screenshots/simple/operation_completed.png) |

### Advanced Mode

**Advanced Mode** is built for users who want granular technical control over conversions, downloads, and system diagnostics.

- **Codec configuration**: pick from codecs verified in real encoding probes on your machine (H.264, HEVC, AV1, VP9, and more).
- **Bitrate, CRF, and audio controls**: fine-tune video quality (CRF), bitrate, audio sample rate, and channel layout.
- **Resolution and FPS**: resize without fake upscaling, set frame rate, and enable lossless remuxing when codecs are compatible.
- **GPU acceleration**: choose automatic selection, NVIDIA NVENC, Intel QSV, AMD AMF, or CPU, with automatic fallback.
- **Presets**: use built-in profiles (compatible MP4, WhatsApp video, 192 kbps MP3, optimized WebP, Windows `.ico`) or save custom presets.
- **Diagnostics**: **Advanced Diagnostics** view with versions, detected dependencies, validated encoders, real GPU/CPU probe, recent logs, and sanitized export free of personal paths or secrets.
- **Power tools**: dedicated workspaces for Compression, full PDF Tools (16 actions + OCR), Image Tools, Media Tools, Archives, and exact stream (`format_id`) selection in the Downloader.

| Home Dashboard — Advanced Mode | Universal Converter (Technical Controls) |
| :---: | :---: |
| ![Advanced Mode Home Dashboard](assets/screenshots/advanced/home_dark.png) | ![Advanced Converter with codec, CRF, FPS, bitrate, and GPU options](assets/screenshots/advanced/converter_params.png) |

| Advanced Downloader | Advanced Diagnostics |
| :---: | :---: |
| ![Advanced Downloader with stream and subtitle controls](assets/screenshots/advanced/downloader.png) | ![Advanced Diagnostics center](assets/screenshots/advanced/diagnostics.png) |

---

## Features

### By category

- **Video conversion**: convert between MP4, MKV, AVI, MOV, WEBM, WMV, FLV, MPEG, MPG, M4V, TS, MTS, M2TS, 3GP, and OGV, with lossless remux when compatible, resolution scaling, FPS, rotation, trimming, and audio extraction.
- **Audio conversion**: convert between MP3, WAV, FLAC, AAC, M4A, OGG, OPUS, WMA, AIFF, and AC3 (plus AMR reading), with video audio extraction, EBU R128 loudness normalization, dB gain, trim, fade, and joining tracks even with differing sample rates.
- **Image conversion**: supports JPG, JPEG, PNG, WEBP, AVIF, HEIC, HEIF, BMP, TIFF, GIF, ICO, TGA, PPM, SVG rasterization, and composite PSD reading; includes resize, crop, rotate, grayscale, EXIF stripping/orientation fix, multi-size `.ico` creation, GIF frame extraction, and Images → PDF.
- **Document conversion**: convert offline between PDF, DOCX, ODT, RTF, TXT, HTML, and Markdown; legacy `.doc` files and higher-fidelity visual conversions are supported via optional LibreOffice or Pandoc. Macros are never executed.
- **Spreadsheets and presentations**: convert XLSX, CSV, TSV, ODS, JSON, and PPTX/ODP to PDF, text, or images (PNG/JPG) with CSV Formula Injection protection; legacy `.xls`/`.ppt` and `PPTX ↔ ODP` use optional LibreOffice.
- **Downloader**: real format and quality discovery via `yt-dlp` + `yt-dlp-ejs` + Deno/Node, compatible MP4 video or audio-only mode, playlists with per-item selection, subtitles, thumbnails, speed limits, and clean cancellation without orphaned files.
- **PDF tools**: merge, split, extract, reorder, remove, and rotate pages, PDF → images, images → PDF, text extraction, compression, watermarks, page numbering, document properties, and AES-256 protection.
- **OCR**: optical character recognition for scanned PDFs in Portuguese (`por`) and English (`eng`) via optional Tesseract OCR.
- **Compression**: practical file-size reduction for videos, audio, images, and PDF documents from the Compressor page or Simple Mode.
- **Archives**: create, inspect, verify integrity, and extract ZIP (including AES), 7Z (with password), TAR, GZ, BZ2, and XZ; RAR extraction via optional 7-Zip. Built-in defense against Zip Slip, Path Traversal, malicious symlinks, and archive bombs.
- **E-books**: native EPUB creation and reading (TXT/MD/HTML → EPUB and EPUB → TXT/HTML/PDF); MOBI, AZW3, and FB2 via optional Calibre CLI, with no DRM removal.
- **Subtitles**: convert between SRT, VTT, ASS, and SSA, adjust timing sync, fix character encoding, and extract or embed subtitles in videos.

### Summary of supported formats and validation status (RC.2)

MediaForge clearly separates features validated offline with bundled engines, features with partial/approximate validation, and features that depend on optional user-installed components:

| Category | Validated (offline / native) | Partially validated (approximate or rare) | Requires optional components |
| :--- | :--- | :--- | :--- |
| **Video** | MP4, MKV, AVI, MOV, WEBM, WMV, FLV, MPEG, MPG, M4V, TS, 3GP, OGV (FFmpeg LGPL + GPU/CPU) | Rare transport inputs (`MTS`, `M2TS`) without full proprietary fixtures | — |
| **Audio** | MP3, WAV, FLAC, AAC, M4A, OGG, OPUS, WMA, AIFF, AC3, and audio extraction from video | `AMR` reading (depends on FFmpeg build decoder) | — |
| **Images** | JPG, JPEG, PNG, WEBP, AVIF, HEIC, HEIF, BMP, TIFF, GIF, ICO, TGA, PPM, SVG → raster, Images → PDF | Composite `PSD` reading (no layer editing) | ImageMagick (optional specialized fallback) |
| **Documents** | TXT ↔ DOCX/PDF/HTML/MD, DOCX → PDF/TXT/HTML/MD, MD ↔ HTML/PDF/DOCX/TXT, PDF/ODT/RTF/HTML → TXT | PDF → DOCX (approximate text reconstruction), ODT/RTF/HTML → DOCX/PDF without LibreOffice | `DOC` → DOCX/PDF/TXT (LibreOffice); higher-fidelity layouts (LibreOffice / Pandoc) |
| **Spreadsheets & presentations** | XLSX ↔ CSV/TSV/JSON/PDF, ODS → XLSX/CSV/TSV/JSON/PDF, PPTX/ODP → PDF/PNG/JPG/TXT | Native PPTX/ODP → PDF/images (no animations/complex layouts) | `XLS` → XLSX/CSV/PDF, `PPT` → PPTX/PDF, `PPTX ↔ ODP` (LibreOffice) |
| **PDF & OCR** | 15 native PDF actions (merge, split, compress, AES-256 protect, watermark, pages, text, images) | Compression ratio depends on PDF structure | OCR for scanned PDFs (Tesseract OCR) |
| **Archives** | ZIP (AES), 7Z, TAR, GZ, BZ2, XZ (safe creation, extraction, and repacking) | — | `RAR` extraction (7-Zip CLI; RAR creation is not supported) |
| **E-books** | Native EPUB (TXT/MD/HTML ↔ EPUB, EPUB → PDF/HTML/TXT) | Native EPUB → PDF (text-based chapter rendering) | `MOBI`, `AZW3`, and `FB2` (Calibre CLI, no DRM removal) |
| **Subtitles** | SRT, VTT, ASS, SSA (conversion, sync shift, encoding, extraction, embedding) | Styling is simplified when converting ASS/SSA → SRT/VTT | — |
| **Downloader** | `yt-dlp` + `yt-dlp-ejs` + Deno verified in controlled local tests (compatible MP4, audio, playlists, atomic staging) | Live public YouTube test pending manual validation | Node.js ≥ 20 (optional alternative to Deno) |

**Explicitly unsupported**: raster-to-SVG vectorization, RAR archive creation, proprietary PSD layer editing, DRM removal, and password cracking. See the audited RC.2 matrix in [FORMAT_COMPATIBILITY.md (RC.2 branch)](https://github.com/filipedepaulasilva/MediaForge/blob/refactor/dual-interface-audit/docs/FORMAT_COMPATIBILITY.md) and tools overview in [docs/DEPENDENCIES.md](docs/DEPENDENCIES.md).

> **Responsible Use Notice**: **MediaForge Downloader** is strictly intended for content you own, public-domain works, or media explicitly authorized by rights holders and platform terms. MediaForge does not remove DRM, bypass paywalls, or extract browser cookies or credentials.

---

## Installation and Usage

> [!IMPORTANT]
> **No published releases yet**: `v1.0.0-rc.2` is currently undergoing final manual validation on the [`refactor/dual-interface-audit`](https://github.com/filipedepaulasilva/MediaForge/tree/refactor/dual-interface-audit) branch. Official installers and portable packages will be published on the repository's Releases page once validation is complete. In the meantime, advanced users and contributors can run or build MediaForge from source (see [Technical Documentation](#technical-documentation)).

### Minimum requirements

- **Operating system**: Windows 10 or Windows 11 (64-bit / x64).
- **Privileges**: **no administrator account required** for per-user installation or portable usage.
- **Disk space**: ~500 MB free for the packaged app and bundled essential tools (FFmpeg LGPL and Deno), plus space for your output files.
- **Internet**: optional — required only for the Downloader. All local conversions and file tools run offline.

### Distribution options (once releases are published)

1. **Windows Installer (`MediaForge-v<version>-windows-x64-setup.exe`) — recommended for most users**
   - Download the official installer and `SHA256SUMS.txt` once the release is published.
   - Verify the SHA-256 checksum before running.
   - Launch the installer and follow the guided steps: installs per user, adds a Start Menu shortcut, and includes an uninstaller that preserves your personal files.
2. **Portable Edition (`MediaForge-v<version>-windows-x64-portable.zip`) — no installation required**
   - Extract the `.zip` archive into any writable folder or USB drive.
   - Run `MediaForge.exe`. The included `portable.marker` keeps settings, history, and cache inside the same folder.

### Getting started (RC.2)

1. Open **MediaForge** — on first launch, **Simple Mode** opens automatically.
2. Choose **Convert files** or **Download videos and audio** (or click **More tools** for actions like merging PDFs or compressing videos and images).
3. Drop your files (or paste an authorized link), pick the output format, and click **Convert now** or **Download now**. When finished, use **Open file** or **Open folder**.
4. Whenever you want detailed codec, bitrate, GPU, or diagnostic controls, press **`Ctrl+M`** or click **Advanced Mode** in the top-right corner.

### Windows SmartScreen notice

Because MediaForge is a free, open-source project without a paid commercial Authenticode certificate, Windows may display *"Windows protected your PC"* (Microsoft Defender SmartScreen) on first launch. Before choosing **More info → Run anyway**, always confirm file integrity by comparing the SHA-256 checksum against the release's official `SHA256SUMS.txt`.

### Verifying SHA-256 integrity on Windows

Open PowerShell in the folder containing the downloaded file and run:

```powershell
Get-FileHash .\MediaForge-v<version>-windows-x64-setup.exe -Algorithm SHA256
```

Compare the resulting `Hash` with the corresponding entry in the official `SHA256SUMS.txt`. Both values must match exactly.

---

## Quality and Security

The figures below come directly from verified **M10, M11, and M12** test runs on the **`v1.0.0-rc.2`** branch ([M12_FINAL_VALIDATION.md](https://github.com/filipedepaulasilva/MediaForge/blob/refactor/dual-interface-audit/reports/M12_FINAL_VALIDATION.md), [TEST_REPORT.md](https://github.com/filipedepaulasilva/MediaForge/blob/refactor/dual-interface-audit/reports/TEST_REPORT.md), and [SECURITY_REPORT.md](https://github.com/filipedepaulasilva/MediaForge/blob/refactor/dual-interface-audit/reports/SECURITY_REPORT.md)):

| Metric (`v1.0.0-rc.2`) | Measured result | Details |
| :--- | :--- | :--- |
| **Core test suite** | **149 passed** (`0` failed, `0` skipped) | Unit (19), real integration (52), security (67), and GUI/Dual Interface (11) |
| **Packaged E2E tests** | **3 passed** (`0` failed, `0` skipped) | Real conversions inside `MediaForge.exe`, portable ZIP, and installer verification |
| **Overall code coverage** | **86.24%** | Lines and branches across `src/mediaforge/` (target ≥ 85%) |
| **Security package coverage** | **93.87%** | Modules under `src/mediaforge/security/` (target ≥ 90%) |
| **Static analysis & CVEs** | `ruff`: 0 · `mypy`: 0 · `bandit`: 0 · `pip-audit`: 0 | 101 typed files, 16,770 audited lines, 0 orphaned processes |
| **Compatibility matrix** | **799 registered rules** | **688** validated · **77** partially validated · **34** optional-component dependent |

> [!NOTE]
> **Transparency on metrics**: the **799 rules** count the source → target combinations cataloged and audited in the central registry (`format_registry.py`); it does **not** claim that every single one of the 799 isolated pairs was individually executed against third-party proprietary fixtures. Likewise, code coverage (86.24%) measures lines and branches exercised by automated tests and does not substitute manual testing with external optional binaries.

### Security safeguards active in both modes

- Original files preserved via isolated `.mediaforge.tmp` staging, independent verification, and atomic moves.
- Blocking of disguised executables (33 magic-byte signatures), Zip Slip, Path Traversal, malicious symlinks, archive bombs, and CSV Formula Injection.
- Safe subprocess execution without `shell=True`, full child-process cleanup, and automatic redaction of sensitive data in logs and exported diagnostics.
- Downloader SSRF hardening (blocking unsafe protocols, loopback/private IPs, multicast, and IPv4-mapped IPv6) and safe post-task opening (`open_file_safely`), which never directly executes `.exe`, `.bat`, `.ps1`, `.cmd`, or `.msi` files.

### Known limitations and pending validation

- **Interactive install on a clean Windows machine**: the Inno Setup installer was built and verified for PE header and SHA-256 integrity, but an end-to-end interactive install on a clean Windows 10/11 host is pending manual validation.
- **Live public YouTube download**: automated tests validate `yt-dlp` + `yt-dlp-ejs` + Deno against a controlled local HTTP server; live testing with authorized public media is part of the [manual validation guide (RC.2 branch)](https://github.com/filipedepaulasilva/MediaForge/blob/refactor/dual-interface-audit/homologacao/GUIA_DE_TESTES.md).
- **External optional tools**: LibreOffice, Pandoc, Tesseract, Calibre, ImageMagick, and 7-Zip were verified for detection, contextual warnings, and graceful degradation rather than native binary execution on the build host.
- **Remote GitHub Actions check**: visual verification of remote workflow runs in GitHub Actions is pending.
- **Known technical limitations**: PDF → DOCX is an approximate text reconstruction (scanned PDFs require Tesseract OCR); on LGPL FFmpeg builds without a compatible GPU, CPU HEVC may be unavailable if the encoder fails the real probe (MediaForge automatically falls back to H.264/AV1/VP9); open builds are not signed with a commercial Authenticode certificate.

---

## Technical Documentation

This section is intended for developers, packagers, and code reviewers.

### Technology stack

- **Language & UI**: Python 3.12+ (validated on CPython 3.14.7 x64) and PySide6 (Qt 6).
- **Media & Downloads**: FFmpeg & FFprobe (`win64-lgpl-shared`), `yt-dlp`, `yt-dlp-ejs`, and Deno (JS runtime).
- **Images, Docs, PDF, Subtitles & Archives**: Pillow, `pillow-heif`, `QtSvg`, `pypdf`, `pypdfium2`, ReportLab, `python-docx`, `openpyxl`, `python-pptx`, `pysubs2`, `pyzipper`, `py7zr`, and SQLite (WAL mode).
- **Quality & Security**: `pytest`, `pytest-qt`, `pytest-cov`, `ruff`, `mypy`, `bandit`, and `pip-audit`.

### Architecture

MediaForge strictly separates the UI layer (`ui/`) from conversion/download engines (`engines/`, `downloader/`), security guards (`security/`), and persistence (`storage/`). In `v1.0.0-rc.2`, **Simple Mode** and **Advanced Mode** share a **single unified infrastructure** (`AppContext`, `TaskManager`, `TaskQueuePanel`, `FormatRegistry`, and SQLite) synchronized via `InterfaceModeManager` (`~12.16 ms` per toggle). See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) (`main` / RC.1) or [ARCHITECTURE.md (RC.2 branch)](https://github.com/filipedepaulasilva/MediaForge/blob/refactor/dual-interface-audit/docs/ARCHITECTURE.md).

### Installing from source

Prerequisites: Windows 10/11 x64, Python 3.12+, Git, and [`uv`](https://docs.astral.sh/uv/).

```powershell
# 1. Clone the repository (pass -b refactor/dual-interface-audit to test v1.0.0-rc.2)
git clone https://github.com/filipedepaulasilva/MediaForge.git
cd MediaForge
uv sync --extra dev

# 2. Fetch official FFmpeg LGPL-shared and Deno locally into .tools/ (SHA-256 verified)
.venv\Scripts\python.exe scripts\bootstrap_dev_tools.py

# 3. Launch the application
.venv\Scripts\python.exe -m mediaforge
```

### Building and packaging

```powershell
# Builds dist/MediaForge (--onedir), portable ZIP, Inno Setup installer (when ISCC is installed), and SHA256SUMS.txt
.venv\Scripts\python.exe scripts\build_release.py
```

See [docs/BUILD.md](docs/BUILD.md) for build details and LGPL shared-library replacement instructions.

### Running tests and checks

```powershell
# Linting, static typing, and security auditing
.venv\Scripts\ruff.exe check src tests scripts
.venv\Scripts\mypy.exe src
.venv\Scripts\bandit.exe -c pyproject.toml -r src
.venv\Scripts\pip-audit.exe --desc off

# Main test suite (unit, integration, security, GUI) with coverage
.venv\Scripts\pytest.exe --ignore=tests/e2e --cov=mediaforge --cov-report=term-missing

# End-to-end tests against packaged artifacts
.venv\Scripts\pytest.exe tests/e2e/test_packaged_app.py -v
```

### Contributing

Contributions, bug reports, and documentation improvements are welcome. Please review [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), and [SECURITY.md](SECURITY.md) before opening an issue or pull request.

### Licensing and third-party notices

- **MediaForge source code**: [MIT License](LICENSE).
- **LGPL compliance & redistribution**: distributions use **PyInstaller `--onedir`** to keep shared libraries replaceable in compliance with `PySide6` (`LGPL-3.0-only`) and `py7zr` (`LGPL-2.1-or-later`), with zero GPL/AGPL dependencies in the Python bundle (`45` runtime and `50` dev packages in RC.2). Packaged binaries include only **FFmpeg `win64-lgpl-shared`** (with OpenH264 under `BSD-2-Clause`) and **Deno (`MIT`)**.
- **Full notices & SBOM**: see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), [licenses/](licenses/), [reports/LICENSE_REPORT.md](reports/LICENSE_REPORT.md), and [reports/sbom-cyclonedx.json](reports/sbom-cyclonedx.json).

### Additional documentation

| Document | Description |
| :--- | :--- |
| [docs/USER_GUIDE.md](docs/USER_GUIDE.md) · [docs/DEPENDENCIES.md](docs/DEPENDENCIES.md) | User guide and essential/optional tools (`main`, PT-BR) |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · [docs/SECURITY_ARCHITECTURE.md](docs/SECURITY_ARCHITECTURE.md) | Architecture and security controls (`main`, PT-BR) |
| [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) · [docs/TESTING.md](docs/TESTING.md) · [docs/BUILD.md](docs/BUILD.md) | Development, testing, and packaging guides (`main`, PT-BR) |
| [CHANGELOG.md](CHANGELOG.md) · [ROADMAP.md](ROADMAP.md) | Changelog (`main`) and project roadmap (PT-BR) |
| [`refactor/dual-interface-audit` branch](https://github.com/filipedepaulasilva/MediaForge/tree/refactor/dual-interface-audit) | Full **`v1.0.0-rc.2`** source code and updated documentation |
| [FORMAT_COMPATIBILITY.md (RC.2)](https://github.com/filipedepaulasilva/MediaForge/blob/refactor/dual-interface-audit/docs/FORMAT_COMPATIBILITY.md) | Audited compatibility matrix of all 799 rules (`v1.0.0-rc.2`, PT-BR) |
| [M10](https://github.com/filipedepaulasilva/MediaForge/blob/refactor/dual-interface-audit/reports/M10_RELEASE_READINESS.md) · [M11](https://github.com/filipedepaulasilva/MediaForge/blob/refactor/dual-interface-audit/reports/M11_DUAL_INTERFACE_REPORT.md) · [M12](https://github.com/filipedepaulasilva/MediaForge/blob/refactor/dual-interface-audit/reports/M12_FINAL_VALIDATION.md) · [Final Audit](https://github.com/filipedepaulasilva/MediaForge/blob/refactor/dual-interface-audit/reports/FINAL_AUDIT.md) | Official M10, M11, M12, and final audit reports for `v1.0.0-rc.2` (PT-BR) |
