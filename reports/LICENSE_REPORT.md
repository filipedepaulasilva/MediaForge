# Relatório de Auditoria de Licenças — MediaForge

- **Versão auditada**: `1.0.0-rc.2`
- **Licença do código próprio**: `MIT` (separada das licenças de terceiros)
- **Dependências Python de runtime**: 45
- **Dependências Python exclusivas de dev/build**: 50
- **SBOM gerado**: `reports/sbom-cyclonedx.json` (CycloneDX 1.5)

## Decisões Jurídicas e de Redistribuição

1. **Código próprio em MIT**: compatível com todas as dependências de runtime escolhidas.
2. **PySide6 / Qt (`LGPL-3.0-only`) e py7zr (`LGPL-2.1-or-later`)**: empacotamento obrigatório em PyInstaller **`--onedir`** (DLLs e bibliotecas dinâmicas soltas e substituíveis), com inclusão dos avisos de licença em `licenses/` e `THIRD_PARTY_NOTICES.md`, além da publicação integral do arquivo `.spec` e instruções de rebuild.
3. **Ausência de dependências GPL/AGPL no bundle Python**: `mutagen` (GPL-2.0-or-later) foi removido explicitamente (substituído por `yt-dlp` + `yt-dlp-ejs` + FFmpeg) e `ebooklib` (AGPL-3.0) não foi adotado (substituído por parser/gerador EPUB nativo com `zipfile` + `defusedxml`).
4. **FFmpeg / FFprobe**: utiliza-se exclusivamente build **LGPL-shared** (`BtbN/FFmpeg-Builds` `win64-lgpl-shared`, sem `libx264`/`libx265` GPL) para redistribuição opcional/local, ou obtenção direta pelo usuário via Dependency Manager a partir da fonte oficial. Builds GPL do FFmpeg não são embutidos no instalador.
5. **Deno**: licenciado sob **MIT**, totalmente compatível para empacotamento ou download oficial com verificação SHA-256.
6. **Ferramentas opcionais externas** (LibreOffice MPL-2.0, Pandoc GPL-2.0+, Tesseract Apache-2.0, Calibre GPL-3.0, ImageMagick, 7-Zip LGPL/unRAR): **NÃO são empacotadas** nos binários do MediaForge; são invocadas apenas como processos CLI separados quando instaladas pelo próprio usuário.

## Inventário de Dependências de Runtime (Empacotadas)

| Pacote | Versão | Licença | Classificação |
| :--- | :--- | :--- | :--- |
| `beautifulsoup4` | `4.15.0` | MIT License | Permissiva / Domínio Público |
| `brotli` | `1.2.1` | MIT | Permissiva / Domínio Público |
| `certifi` | `2026.11.20` | MPL-2.0 | Permissiva / Domínio Público |
| `cffi` | `2.1.1` | MIT-0 | Permissiva / Domínio Público |
| `charset-normalizer` | `3.5.3` | MIT | Permissiva / Domínio Público |
| `cryptography` | `51.0.0` | Apache-2.0 OR BSD-3-Clause | Permissiva / Domínio Público |
| `defusedxml` | `0.7.1` | PSFL | Permissiva / Domínio Público |
| `et_xmlfile` | `2.0.0` | MIT | Permissiva / Domínio Público |
| `idna` | `3.20` | BSD-3-Clause | Permissiva / Domínio Público |
| `inflate64` | `1.0.4` | LGPL-2.1-or-later | Weak Copyleft (LGPL — compatível com MIT via --onedir) |
| `lxml` | `6.2.1` | BSD-3-Clause | Permissiva / Domínio Público |
| `Markdown` | `3.11.4` | BSD-3-Clause | Permissiva / Domínio Público |
| `multivolumefile` | `0.2.3` | LGPL-2.1+ | Weak Copyleft (LGPL — compatível com MIT via --onedir) |
| `openpyxl` | `3.1.5` | MIT | Permissiva / Domínio Público |
| `packaging` | `26.4` | Apache-2.0 OR BSD-2-Clause | Permissiva / Domínio Público |
| `pillow` | `13.0.0` | MIT-CMU | Permissiva / Domínio Público |
| `pillow_heif` | `1.9.0` | BSD-3-Clause | Permissiva / Domínio Público |
| `psutil` | `7.2.2` | BSD-3-Clause | Permissiva / Domínio Público |
| `py7zr` | `1.1.4` | LGPL-2.1-or-later | Weak Copyleft (LGPL — compatível com MIT via --onedir) |
| `pybcj` | `1.0.8` | LGPL-2.1-or-later | Weak Copyleft (LGPL — compatível com MIT via --onedir) |
| `pycparser` | `3.12` | BSD-3-Clause | Permissiva / Domínio Público |
| `pycryptodomex` | `3.24.2` | BSD, Public Domain | Permissiva / Domínio Público |
| `pypdf` | `7.2.0` | BSD-3-Clause | Permissiva / Domínio Público |
| `pypdfium2` | `5.15.2` | BSD-3-Clause, Apache-2.0, dependency licenses | Permissiva / Domínio Público |
| `pyppmd` | `1.3.1` | LGPL-2.1-or-later | Weak Copyleft (LGPL — compatível com MIT via --onedir) |
| `PySide6` | `6.12.1` | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | Weak Copyleft (LGPL — compatível com MIT via --onedir) |
| `PySide6_Addons` | `6.12.1` | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | Weak Copyleft (LGPL — compatível com MIT via --onedir) |
| `PySide6_Essentials` | `6.12.1` | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | Weak Copyleft (LGPL — compatível com MIT via --onedir) |
| `PySide6_Pdf` | `6.12.1.140` | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | Weak Copyleft (LGPL — compatível com MIT via --onedir) |
| `PySide6_WebEngine` | `6.12.1.140` | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | Weak Copyleft (LGPL — compatível com MIT via --onedir) |
| `pysubs2` | `1.9.1` | MIT | Permissiva / Domínio Público |
| `python-docx` | `1.2.0` | MIT | Permissiva / Domínio Público |
| `python-pptx` | `1.0.2` | MIT | Permissiva / Domínio Público |
| `pyzipper` | `0.4.0` | MIT | Permissiva / Domínio Público |
| `reportlab` | `5.1.3` | BSD license (see license.txt for details), Copyright (c) 2000-2025, ReportLab Inc. | Permissiva / Domínio Público |
| `requests` | `2.34.2` | Apache-2.0 | Permissiva / Domínio Público |
| `shiboken6` | `6.12.1` | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | Weak Copyleft (LGPL — compatível com MIT via --onedir) |
| `soupsieve` | `4.1.4` | MIT | Permissiva / Domínio Público |
| `texttable` | `1.7.4` | MIT | Permissiva / Domínio Público |
| `typing_extensions` | `4.16.0` | PSF-2.0 | Permissiva / Domínio Público |
| `urllib3` | `2.8.0` | MIT | Permissiva / Domínio Público |
| `websockets` | `17.4` | BSD-3-Clause | Permissiva / Domínio Público |
| `xlsxwriter` | `3.3.5` | BSD-2-Clause | Permissiva / Domínio Público |
| `yt-dlp` | `2026.11.23` | Unlicense | Permissiva / Domínio Público |
| `yt-dlp-ejs` | `0.8.0` | Unlicense AND MIT AND ISC | Permissiva / Domínio Público |

## Dependências Exclusivas de Desenvolvimento / Build (Não Redistribuídas)

| Pacote | Versão | Licença |
| :--- | :--- | :--- |
| `altgraph` | `0.17.5` | MIT |
| `ast_serialize` | `0.13.1` | MIT |
| `bandit` | `1.9.4` | Apache-2.0 |
| `boolean.py` | `5.0` | BSD-2-Clause |
| `CacheControl` | `0.15.0` | Apache-2.0 |
| `colorama` | `0.4.6` | BSD License |
| `coverage` | `7.18.0` | Apache-2.0 |
| `cyclonedx-python-lib` | `11.14.0` | Apache-2.0 |
| `filelock` | `4.3.2` | MIT |
| `iniconfig` | `2.3.1` | MIT |
| `librt` | `0.17.0` | MIT |
| `license-expression` | `30.4.4` | Apache-2.0 |
| `markdown-it-py` | `4.3.0` | MIT License |
| `mdurl` | `0.1.2` | MIT License |
| `msgpack` | `1.2.4` | Apache-2.0 |
| `mypy` | `2.4.1` | MIT |
| `mypy_extensions` | `1.2.0` | MIT |
| `packageurl-python` | `0.17.6` | MIT |
| `pathspec` | `1.1.1` | Mozilla Public License 2.0 (MPL 2.0) |
| `pefile` | `2024.8.26` | MIT |
| `pip` | `26.3` | MIT |
| `pip-requirements-parser` | `32.0.1` | MIT |
| `pip_api` | `0.0.35` | Apache License |
| `pip_audit` | `2.10.1` | Apache Software License |
| `platformdirs` | `4.14.9` | MIT |
| `pluggy` | `1.7.0` | MIT |
| `py-serializable` | `2.2.0` | Apache-2.0 |
| `Pygments` | `2.21.0` | BSD-2-Clause |
| `pyinstaller` | `6.22.3` | GNU General Public License v2 (GPLv2) |
| `pyinstaller-hooks-contrib` | `2026.10` | Apache Software License / GNU General Public License v2 (GPLv2) |
| `pyparsing` | `3.3.3` | MIT |
| `pytest` | `9.2.0` | MIT |
| `pytest-cov` | `7.1.0` | MIT |
| `pytest-qt` | `4.5.0` | MIT |
| `pywin32-ctypes` | `0.2.3` | BSD-3-Clause |
| `PyYAML` | `6.0.4` | MIT |
| `rich` | `15.0.0` | MIT |
| `ruff` | `0.17.6` | MIT |
| `setuptools` | `84.2.1` | MIT |
| `sortedcontainers` | `2.4.0` | Apache 2.0 |
| `stevedore` | `5.10.0` | Apache-2.0 |
| `tomli` | `2.5.0` | MIT |
| `tomli_w` | `1.2.0` | MIT License |
| `types-beautifulsoup4` | `4.12.0.20250516` | Apache-2.0 |
| `types-defusedxml` | `0.7.0.20260504` | Apache-2.0 |
| `types-html5lib` | `1.1.11.20260518` | Apache-2.0 |
| `types-Markdown` | `3.11.4.20261128` | Apache-2.0 |
| `types-psutil` | `7.2.2.20261122` | Apache-2.0 |
| `types-reportlab` | `5.1.0.20261122` | Apache-2.0 |
| `types-webencodings` | `0.6.0.20261104` | Apache-2.0 |
