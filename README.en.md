<p align="center">
  <img src="assets/logo.svg" alt="MediaForge Logo" width="112" height="112">
</p>

<h1 align="center">MediaForge</h1>

<p align="center">
  <strong>Convert. Download. Simplify.</strong><br>
  Free, open-source, local-first desktop hub for universal file conversion, PDF/image/media/archive tools, and authorized local media downloads — with zero telemetry.
</p>

<p align="center">
  <a href="README.md">Versão em Português</a> •
  <a href="docs/FORMAT_COMPATIBILITY.md">Format Matrix</a> •
  <a href="docs/SECURITY_ARCHITECTURE.md">Security</a> •
  <a href="docs/BUILD.md">Build Guide</a> •
  <a href="CHANGELOG.md">Changelog</a>
</p>

---

## Key Features

- **100% Local & Private**: works offline for all conversions and local tools; zero ads, zero mandatory accounts, zero telemetry, and zero file uploads to external servers.
- **Original File Safety**: original files are never modified or deleted automatically. Every operation writes to a dedicated temporary file (`.mediaforge.tmp`), validates the output independently, and promotes it atomically with collision resolution (`video (1).mp4`, `video (2).mp4`).
- **Universal Batch Converter**:
  - **Video**: MP4, MKV, AVI, MOV, WEBM, WMV, FLV, MPEG, MPG, M4V, TS, MTS, M2TS, 3GP, OGV — lossless remux, resolution scaling (no fake upscaling), CRF/bitrate, FPS, rotation, trim, and tested GPU acceleration (NVIDIA NVENC, Intel Quick Sync, AMD AMF) with CPU fallback.
  - **Audio**: MP3, WAV, FLAC, AAC, M4A, OGG, OPUS, WMA, AIFF, AC3 (plus AMR reading) — audio extraction, EBU R128 normalization, gain, fade in/out, mono/stereo, trim, and audio joining.
  - **Images**: JPG, JPEG, PNG, WEBP, AVIF, HEIC, HEIF, BMP, TIFF, GIF, ICO, SVG (rasterization), PSD (composite read), TGA, PPM — resize, crop, rotate, grayscale, EXIF stripping/orientation fix, multi-size `.ico` creation, GIF frame extraction, and Images → PDF.
  - **Documents, Spreadsheets & Presentations**: PDF, DOCX, ODT, RTF, TXT, HTML, Markdown, XLSX, CSV, TSV, ODS, JSON, PPTX, ODP (+ legacy DOC/XLS/PPT via optional LibreOffice), never executing macros and applying CSV Formula Injection protection.
  - **E-books & Subtitles**: Native EPUB support (+ MOBI/AZW3/FB2 via optional Calibre, no DRM removal) and SRT/VTT/ASS/SSA subtitle conversion, sync shifting, re-encoding, extraction, and embedding.
- **PDF & OCR Tools**: merge, split, extract, reorder, remove, rotate, PDF → images, images → PDF, extract text, compress, watermark, page numbering, properties, AES-256 protection, and Tesseract OCR (`por`/`eng`).
- **Archives**: create, inspect, verify, and extract ZIP (AES), 7Z, TAR, GZ, BZ2, XZ, and RAR extraction (via optional 7-Zip), guarded against Zip Slip, Path Traversal, malicious symlinks, and archive bombs.
- **MediaForge Downloader (`yt-dlp` + `yt-dlp-ejs` + Deno/Node)**: analyzes real available formats and resolutions, video or audio-only downloads, subtitles, thumbnails, playlist item selection and numbering, speed limits, resume support, and safe cancellation.

## Real Screenshots

| Home (Dark Theme) | Universal Converter (Dark Theme) |
| :---: | :---: |
| ![Home](assets/screenshots/home_dark.png) | ![Converter](assets/screenshots/converter_dark.png) |

| MediaForge Downloader (Dark Theme) | PDF Tools (Light Theme) |
| :---: | :---: |
| ![Downloader](assets/screenshots/downloader_dark.png) | ![PDF Tools](assets/screenshots/pdf_tools_light.png) |

## Requirements & Installation

- **OS**: Windows 10 or Windows 11 (x64). No administrator privileges required for normal use.
- **Downloads**: available on the official [GitHub Releases](https://github.com/filipedepaulasilva/MediaForge/releases) page.
- **Installer**: `MediaForge-v<version>-windows-x64-setup.exe` (per-user guided installer with uninstaller and settings preservation).
- **Portable**: `MediaForge-v<version>-windows-x64-portable.zip` (extract to any writable folder; `portable.marker` keeps all settings and caches inside the folder).
- Always verify downloads with `SHA256SUMS.txt`. Unsigned open-source builds may trigger a Windows SmartScreen notice on first run.

## Development & Building from Source

```powershell
uv sync --extra dev
.venv\Scripts\python.exe scripts\bootstrap_dev_tools.py
.venv\Scripts\python.exe -m mediaforge
.venv\Scripts\pytest.exe --cov=mediaforge
.venv\Scripts\python.exe scripts\build_release.py
```

## Licensing

- **MediaForge source code**: [MIT License](LICENSE).
- **Third-party components**: see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), [licenses/](licenses/), and [reports/LICENSE_REPORT.md](reports/LICENSE_REPORT.md). Windows distributions use PyInstaller `--onedir` for LGPLv3 (PySide6/Qt) and LGPLv2.1 (`py7zr`) compliance.

## Responsible Use Notice

**MediaForge Downloader** is intended strictly for content you own, public domain media, or media explicitly authorized by rights holders and platform terms. MediaForge does **not** remove DRM, crack passwords, bypass paywalls, or extract browser cookies/sessions.
