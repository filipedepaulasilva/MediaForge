# Estratégia e Execução de Testes — MediaForge

## Camadas de Testes
1. **Unitários (`tests/unit/`)**: caminhos, modo portátil, i18n, registro de formatos, presets, SQLite/repositórios, TaskManager, parsers de progresso, UpdateService, DependencyManager, OCR mockado e formatadores.
2. **Segurança (`tests/security/`)**: sanitização de nomes Unicode/emojis/reservados Windows, colisões, preservação de originais, magic bytes (33 assinaturas incluindo PE/ELF disfarçados), Zip Slip, Path Traversal, symlinks, archive bombs, CSV Formula Injection, subprocessos sem shell, timeout, cancelamento e redação de logs.
3. **Integração Real (`tests/integration/`)**: executa os motores reais (FFmpeg, FFprobe, Pillow, pillow-heif, QtSvg, pypdf, pypdfium2, ReportLab, python-docx, openpyxl, python-pptx, pyzipper, py7zr, pysubs2, yt-dlp) sobre mídias sintéticas geradas localmente e servidor HTTP local (sem mídias protegidas por direitos autorais), validando a saída com ferramentas independentes.
4. **Interface Gráfica (`tests/gui/`)**: executa janelas e widgets reais com `pytest-qt`, cobrindo as 11 páginas, temas, internacionalização, seleção de arquivos, conversões reais pela UI, diálogos e fila de tarefas.
5. **Empacotamento / E2E (`tests/e2e/`)**: valida o executável gerado em `dist/MediaForge/MediaForge.exe` (`--version`, `--smoke-test --portable`) e a versão portátil ZIP.

## Comandos
```powershell
# Suíte completa com cobertura
.venv\Scripts\pytest.exe --cov=mediaforge --cov-report=term-missing

# Apenas testes de segurança
.venv\Scripts\pytest.exe -m security -v

# Apenas testes GUI
.venv\Scripts\pytest.exe -m gui -v

# Análise estática e auditoria de vulnerabilidades
.venv\Scripts\ruff.exe check src tests scripts
.venv\Scripts\mypy.exe src
.venv\Scripts\bandit.exe -c pyproject.toml -r src
.venv\Scripts\pip-audit.exe --desc off
```
