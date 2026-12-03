# Avisos de Software de Terceiros — MediaForge

O código-fonte original do **MediaForge** é licenciado sob a **Licença MIT** (consulte `LICENSE`).
O MediaForge utiliza e/ou se integra aos seguintes componentes de terceiros, cada qual regido por sua própria licença:

## Componentes Python Empacotados

| Componente | Versão | Licença | Referência |
| :--- | :--- | :--- | :--- |
| beautifulsoup4 | 4.15.0 | MIT License | https://www.crummy.com/software/BeautifulSoup/bs4/download/ |
| brotli | 1.2.1 | MIT | https://github.com/google/brotli |
| certifi | 2026.11.20 | MPL-2.0 | https://github.com/certifi/python-certifi |
| cffi | 2.1.1 | MIT-0 | https://cffi.readthedocs.io/ |
| charset-normalizer | 3.5.3 | MIT | https://github.com/jawah/charset_normalizer/blob/master/CHANGELOG.md |
| cryptography | 51.0.0 | Apache-2.0 OR BSD-3-Clause | https://cryptography.io/en/latest/changelog/ |
| defusedxml | 0.7.1 | PSFL | https://github.com/tiran/defusedxml |
| et_xmlfile | 2.0.0 | MIT | https://foss.heptapod.net/openpyxl/et_xmlfile |
| idna | 3.20 | BSD-3-Clause | https://github.com/kjd/idna/blob/master/HISTORY.md |
| inflate64 | 1.0.4 | LGPL-2.1-or-later | https://github.com/miurahr/inflate64 |
| lxml | 6.2.1 | BSD-3-Clause | https://lxml.de/ |
| Markdown | 3.11.4 | BSD-3-Clause | https://Python-Markdown.github.io/ |
| multivolumefile | 0.2.3 | LGPL-2.1+ | https://github.com/miurahr/multivolume |
| openpyxl | 3.1.5 | MIT | https://openpyxl.readthedocs.io |
| packaging | 26.4 | Apache-2.0 OR BSD-2-Clause | https://packaging.pypa.io/ |
| pillow | 13.0.0 | MIT-CMU | https://pillow.readthedocs.io/en/stable/releasenotes/index.html |
| pillow_heif | 1.9.0 | BSD-3-Clause | https://github.com/bigcat88/pillow_heif |
| psutil | 7.2.2 | BSD-3-Clause | https://github.com/giampaolo/psutil |
| py7zr | 1.1.4 | LGPL-2.1-or-later | https://py7zr.readthedocs.io/ |
| pybcj | 1.0.8 | LGPL-2.1-or-later | https://pypi.org/project/pybcj |
| pycparser | 3.12 | BSD-3-Clause | https://github.com/eliben/pycparser |
| pycryptodomex | 3.24.2 | BSD, Public Domain | https://www.pycryptodome.org |
| pypdf | 7.2.0 | BSD-3-Clause | https://github.com/py-pdf/pypdf/issues |
| pypdfium2 | 5.15.2 | BSD-3-Clause, Apache-2.0, dependency licenses | https://github.com/pypdfium2-team/pypdfium2 |
| pyppmd | 1.3.1 | LGPL-2.1-or-later | https://github.com/miurahr/pyppmd |
| PySide6 | 6.12.1 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | https://pyside.org |
| PySide6_Addons | 6.12.1 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | https://pyside.org |
| PySide6_Essentials | 6.12.1 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | https://pyside.org |
| PySide6_Pdf | 6.12.1.140 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | https://pyside.org |
| PySide6_WebEngine | 6.12.1.140 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | https://pyside.org |
| pysubs2 | 1.9.1 | MIT | https://github.com/tkarabela/pysubs2 |
| python-docx | 1.2.0 | MIT | https://github.com/python-openxml/python-docx/blob/master/HISTORY.rst |
| python-pptx | 1.0.2 | MIT | https://github.com/scanny/python-pptx/blob/master/HISTORY.rst |
| pyzipper | 0.4.0 | MIT | https://github.com/danifus/pyzipper |
| reportlab | 5.1.3 | BSD license (see license.txt for details), Copyright (c) 2000-2025, ReportLab Inc. | https://www.reportlab.com/ |
| requests | 2.34.2 | Apache-2.0 | https://requests.readthedocs.io |
| shiboken6 | 6.12.1 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | https://pyside.org |
| soupsieve | 4.1.4 | MIT | https://github.com/facelessuser/soupsieve |
| texttable | 1.7.4 | MIT | https://github.com/foutaise/texttable/ |
| typing_extensions | 4.16.0 | PSF-2.0 | https://github.com/python/typing_extensions/issues |
| urllib3 | 2.8.0 | MIT | https://github.com/urllib3/urllib3/blob/main/CHANGES.rst |
| websockets | 17.4 | BSD-3-Clause | https://github.com/python-websockets/websockets |
| xlsxwriter | 3.3.5 | BSD-2-Clause | https://github.com/jmcnamara/XlsxWriter |
| yt-dlp | 2026.11.23 | Unlicense | https://github.com/yt-dlp/yt-dlp#readme |
| yt-dlp-ejs | 0.8.0 | Unlicense AND MIT AND ISC | https://github.com/yt-dlp/ejs#readme |

## Obrigações LGPL e Código-Fonte Correspondente (PySide6/Qt, py7zr, FFmpeg, CPython)

- **CPython Runtime**: redistribuído sob a licença **PSF-2.0** (https://docs.python.org/3/license.html; consulte `licenses/PSF-2.0-NOTICE.txt`).
- **Qt for Python (PySide6)** (`LGPL-3.0-only`) e **py7zr** (`LGPL-2.1-or-later`):
  - Os pacotes distribuídos (instalador e versão portátil) são gerados obrigatoriamente em formato PyInstaller **`--onedir`** mantendo as bibliotecas dinâmicas (`.dll`/`.pyd`) soltas e substituíveis pelo usuário.
  - Código-fonte correspondente do PySide6/Qt: https://code.qt.io/cgit/pyside/pyside-setup.git/
  - Código-fonte correspondente do py7zr: https://github.com/miurahr/py7zr
  - Script de empacotamento e rebuild do MediaForge: `installer/mediaforge.spec` e `docs/BUILD.md`.
- Os avisos e textos de referência das licenças encontram-se no diretório `licenses/`.

## Ferramentas Externas (Obtidas Separadamente ou em Build LGPL/MIT/BSD)

- **FFmpeg / FFprobe** — **LGPL-2.1+** (build `win64-lgpl-shared` de https://github.com/BtbN/FFmpeg-Builds, código-fonte oficial em https://ffmpeg.org/download.html; bibliotecas compartilhadas `.dll` soltas em `tools/ffmpeg/bin/` permitindo substituição). Builds GPL não são embutidos por padrão.
- **OpenH264 (`libopenh264`)** — **BSD-2-Clause** (embutido no build LGPL do FFmpeg para codificação H.264 em CPU sem GPL; https://github.com/cisco/openh264; consulte `licenses/BSD-2-CLAUSE-OPENH264.txt`).
- **Deno** — **MIT License** (https://github.com/denoland/deno).
- **yt-dlp e yt-dlp-ejs** — **Unlicense / MIT / ISC** (https://github.com/yt-dlp/yt-dlp).
- **Ferramentas opcionais instaladas pelo usuário** (NÃO empacotadas nos binários): LibreOffice (MPL-2.0), Pandoc (GPL-2.0+), Tesseract OCR (Apache-2.0), Calibre (GPL-3.0), ImageMagick (ImageMagick License), 7-Zip (LGPL-2.1+ com cláusula unRAR).
