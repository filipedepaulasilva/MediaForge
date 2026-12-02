# Relatório de Testes e Cobertura — MediaForge

- **Versão**: `1.0.0-rc.1` (`1.0.0rc1` PEP 440)
- **Ambiente**: Windows 11 x64 (`10.0.26300`), CPython `3.14.7`, PySide6 `6.12.1`, pytest `9.2.0`
- **Ferramentas locais validadas**: FFmpeg/FFprobe LGPL-shared (`N-129461-ga2c031c450`), Deno `2.9.8` (verificado por SHA-256), Node.js `24.21.0`, yt-dlp `2026.11.23` + yt-dlp-ejs `0.8.0`, Inno Setup `7.1.1`

## Resumo da Execução (Suíte Completa)
- **Total geral**: **97 executados, 97 aprovados, 0 reprovados, 0 ignorados**
  - **Unitários, integração real, segurança e GUI (`tests/unit`, `tests/integration`, `tests/security`, `tests/gui`)**: **95/95 aprovados** em `80.72 s`
  - **E2E do aplicativo empacotado e portátil (`tests/e2e/test_packaged_app.py`)**: **2/2 aprovados** em `15.90 s`
    - `test_packaged_executable_version_and_smoke_test`: validou `MediaForge.exe --version`, `MediaForge.exe --smoke-test` e criação isolada de `mediaforge.db`.
    - `test_portable_zip_structure_licenses_and_isolated_execution`: validou `portable.marker`, `LICENSE`, `THIRD_PARTY_NOTICES.md`, `licenses/`, DLL solta `Qt6Core.dll` (conformidade LGPLv3 `--onedir`), extração completa do portátil ZIP, execução `MediaForge.exe --smoke-test` e criação de `data/mediaforge.db` dentro da pasta portátil.
- **Cobertura global (statement + branch)**: **85.35%** (meta mínima: 85.0% — atingida)
- **Cobertura da camada crítica de segurança (`src/mediaforge/security/`)**: **94.1%** (meta mínima: 90.0% — atingida)
  - `csv_guard.py`: 100.0%
  - `validators.py`: 97.0%
  - `subprocess_runner.py`: 92.0%
  - `archive_guard.py`: 91.7%
  - `file_safety.py`: 90.8%
  - `log_redactor.py`: 88.5%
- **Lint (`ruff check src tests scripts`)**: 0 erros
- **Tipagem (`mypy src`)**: 0 erros em 90 arquivos-fonte
- **SAST (`bandit -c pyproject.toml -r src`)**: 0 alertas (0 High, 0 Medium, 0 Low, sem `# nosec`)
- **SCA (`pip-audit --desc off`)**: `No known vulnerabilities found`

## Bugs Reais Encontrados e Corrigidos Durante os Testes
1. **FFprobe em pasta compartilhada do FFmpeg**: `DependencyManager._local_candidates` passou a inspecionar também o diretório `bin/` do FFmpeg localizado.
2. **Aviso de transparência com `grayscale=True` → JPEG**: `ImageEngine` passou a checar presença de canal alfa antes da conversão em escala de cinza.
3. **FFmpeg `loudnorm` + FLAC (`invalid block size: 71984`)**: `AudioEngine` passou a encadear `aresample=<sr>,asetnsamples=n=4096:p=0` ao usar `loudnorm`, respeitando o limite de 65535 samples do codec FLAC.
4. **Compatibilidade `pypdf 7.2.0`**: páginas passaram a ser anexadas ao `PdfWriter` antes de `merge_page()`; `compress_identical_objects` atualizado para `remove_duplicates=True, remove_unreferenced=True`; `cryptography` adicionado para criptografia AES-256 em PDFs.
5. **Reconstrução de URL em playlists YouTube**: `YtDlpDownloaderEngine` passou a reconstruir `https://www.youtube.com/watch?v=<id>` mesmo quando `extract_flat` omite o campo `url`.
6. **Coleta de lixo prematura de `QRunnable` no PySide6**: `workers/qt_bridge.py` passou a manter referência ativa em `_ACTIVE_RUNNABLES` até o sinal `finished` ser entregue na thread principal, evitando perda silenciosa de callbacks em background.
7. **Normalização PEP 503 na geração de SBOM/licenças**: `scripts/generate_sbom_and_licenses.py` passou a derivar o conjunto exato de pacotes de runtime diretamente de `requirements.lock` (45 runtime, 50 dev).

## Pendências Explícitas de Teste
- **YouTube em rede externa**: validado via política de URLs, opções seguras do `yt-dlp` + `yt-dlp-ejs` + Deno e download/pós-processamento real em servidor HTTP local (loopback), mas o acesso ao vivo ao YouTube depende da validação manual pelo mantenedor usando mídia pública ou própria autorizada.
- **Ferramentas opcionais não instaladas neste ambiente**: LibreOffice Headless, Pandoc, Tesseract OCR, Calibre CLI, ImageMagick e 7-Zip CLI tiveram sua degradação graciosa e wrappers validados via mocks/unitários; testes end-to-end com esses binários opcionais requerem sua instalação no sistema.
- **Instalação interativa do setup em Windows limpo**: o instalador `MediaForge-v1.0.0-rc.1-windows-x64-setup.exe` foi compilado e validado quanto ao cabeçalho PE e hash SHA-256; o fluxo interativo completo de instalação/desinstalação em máquina limpa permanece para validação final do mantenedor.
