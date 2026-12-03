# Estratégia e Execução de Testes — MediaForge

## Camadas de Testes (152 testes automatizados)
1. **Unitários (`tests/unit/`)**: caminhos, modo portátil, i18n, registro de formatos, presets, SQLite/repositórios, TaskManager, parsers de progresso, UpdateService, DependencyManager, OCR mockado e formatadores.
2. **Segurança (`tests/security/`)**: sanitização de nomes Unicode/emojis/reservados Windows, colisões, preservação de originais, magic bytes (33 assinaturas incluindo PE/ELF disfarçados), Zip Slip, Path Traversal, symlinks, archive bombs, CSV Formula Injection, subprocessos sem shell, timeout, cancelamento, redação de logs, bloqueio de SSRF/IPv6 (`0.0.0.0`, `::`, `::ffff:127.0.0.1`), validação de senhas CLI e abertura segura contra executáveis (`open_file_safely`).
3. **Integração Real (`tests/integration/`)**: executa os motores reais (FFmpeg LGPL, FFprobe, Pillow, pillow-heif, QtSvg, pypdf, pypdfium2, ReportLab, python-docx, openpyxl, python-pptx, pyzipper, py7zr, pysubs2, yt-dlp) sobre mídias sintéticas e servidor HTTP local, incluindo auditoria das conversões da matriz central (`test_matrix_audit_m10.py`).
4. **Interface Gráfica & Interface Dupla (`tests/gui/`)**: executa janelas e widgets reais com `pytest-qt`, validando abertura padrão no Modo Simples, persistência de modo/tema/idioma, alternância em tempo real durante conversão e download ativos sem perda de estado, Mais Ferramentas, Diagnóstico Avançado com exportação sanitizada, 20 ciclos de alternância, responsividade (1280×720, 1366×768, 1920×1080, 2560×1440), as 12 páginas do Modo Avançado e `_run_packaged_self_test`.
5. **Empacotamento / E2E Real (`tests/e2e/`)**: valida o executável gerado em `dist/MediaForge/MediaForge.exe` (`--version`, `--smoke-test` nos dois modos, `--self-test-dir` com conversões reais de vídeo, áudio, imagem, DOCX→PDF, merge PDF e ZIP→7Z), a versão portátil ZIP extraída isoladamente (estrutura, conformidade LGPLv3 `Qt6Core.dll`, `portable.marker`, `data/mediaforge.db` e `--self-test-dir`), o instalador Inno Setup (`MZ`), `SHA256SUMS.txt`, `sbom-cyclonedx.json` e preservação de artefatos anteriores.

## Comandos
```powershell
# Suíte completa (unitários + integração + segurança + GUI) com cobertura
.venv\Scripts\pytest.exe --ignore=tests/e2e --cov=mediaforge --cov-report=term-missing --cov-fail-under=85

# Testes E2E nos artefatos empacotados v1.0.0-rc.2
.venv\Scripts\pytest.exe tests/e2e/test_packaged_app.py -v

# Apenas testes de segurança
.venv\Scripts\pytest.exe -m security -v

# Apenas testes GUI e Interface Dupla
.venv\Scripts\pytest.exe -m gui -v

# Análise estática e auditoria de vulnerabilidades
.venv\Scripts\ruff.exe check src tests scripts
.venv\Scripts\mypy.exe src
.venv\Scripts\bandit.exe -c pyproject.toml -r src
.venv\Scripts\pip-audit.exe --desc off
```
