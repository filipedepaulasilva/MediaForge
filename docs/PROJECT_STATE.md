# Estado do Projeto — MediaForge

> Documento vivo atualizado ao concluir cada marco relevante para permitir retomada autônoma e rastreabilidade completa.

## Resumo Atual
- **Versão atual**: `0.1.0-alpha` (`0.1.0a1`)
- **Marco atual**: `M2 — Interface Desktop PySide6` (iniciando após conclusão verificada de M1)
- **Status geral**: M0 e M1 concluídos com 25/25 testes aprovados, `ruff` zerado e `mypy` zerado.

## Ambiente Detectado (M0)
- **Sistema Operacional**: Windows 11 x64 (`Microsoft Windows NT 10.0.26300.0`)
- **CPUs lógicas**: 12
- **Python disponível**: Python 3.14.8 (sistema), Python 3.11.9 (local), `uv 0.12.23`
- **Git**: `git version 2.56.0.windows.2`
- **Node.js**: `v24.21.0` (`C:\Program Files\nodejs\node.exe`)
- **Ferramentas externas no PATH inicial**:
  - `ffmpeg` / `ffprobe`: ausentes no PATH (serão baixados localmente em `.tools/` de fonte oficial BtbN para testes reais de integração)
  - `deno`: ausente no PATH (será baixado localmente em `.tools/` de release oficial `denoland/deno` + suporte a Node.js >= 20 já presente)
  - `soffice`, `pandoc`, `tesseract`, `7z`, `ebook-convert`, `magick`, `ISCC`: ausentes no PATH (módulos suportam execução nativa offline quando possível e degradação elegante quando opcionais ausentes; Inno Setup será avaliado em M8)

## Decisões Técnicas Registradas
1. **Python & Gerenciamento de Dependências**: `uv` com `.venv` local e `uv.lock` + exportação de `requirements.lock` para reprodutibilidade.
2. **Licenciamento Seguro**: Código próprio sob **MIT**; empacotamento PyInstaller **`--onedir`** para conformidade com `PySide6` (LGPLv3) e `py7zr` (LGPLv2.1+); exclusão deliberada de `ebooklib` (AGPLv3) em favor de parser EPUB próprio (stdlib + `defusedxml`) + Calibre CLI opcional.
3. **yt-dlp moderno**: Uso de `yt-dlp[default]` (inclui `yt-dlp-ejs` localmente, sem habilitar `--remote-components` arbitrários) com suporte configurável a Deno (preferencial) e Node.js >= 20 via `--js-runtimes`.
4. **SVG sem dependências nativas pesadas**: Rasterização de SVG feita via `PySide6.QtSvg.QSvgRenderer`, evitando dependências GTK/Cairo no Windows.

## Etapas Concluídas
- [x] Inspeção inicial do workspace, SO, Python, Git e ferramentas externas.
- [x] Consulta de documentação oficial (`yt-dlp` EJS/Deno, PySide6 LGPLv3 + PyInstaller `--onedir`, BtbN FFmpeg builds, licenças PyPI).
- [x] Criação de `.gitignore`, `pyproject.toml`, `AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/PROJECT_STATE.md`.
- [x] Inicialização Git (`main`) e `.venv` Python 3.14.7 com `uv.lock` sem dependências GPL (`mutagen` removido).
- [x] M1 — Fundação completa (`core`, `models`, `security`, `storage`, `services`: `TaskManager`, `DependencyManager`, `HardwareDetector`, `UpdateService`) com 25/25 testes unitários e de segurança aprovados, `ruff` e `mypy` limpos.

## Etapas Pendentes
- [ ] M2 — Interface PySide6 (identidade visual, tema, i18n, 11 páginas, widgets, testes GUI).
- [ ] M3 — Motores multimídia (FFmpeg/FFprobe, vídeo, áudio, imagens, presets, lote, testes reais).
- [ ] M4 — Downloader (`yt-dlp`, JS runtime, análise, formatos, playlists, progresso, testes).
- [ ] M5 — Documentos, planilhas, apresentações, PDF, OCR, arquivos compactados, e-books, legendas.
- [ ] M6 — Integração final (histórico, configurações, Dependency Manager, detecção GPU real, updater).
- [ ] M7 — Auditoria completa (unit, integration, gui, security, performance, licenças, cobertura >= 85%).
- [ ] M8 — Empacotamento e distribuição (PyInstaller `--onedir`, instalador Inno Setup, portable ZIP, SHA-256, SBOM, GitHub Actions, docs).
- [ ] M9 — Validação final e relatório consolidado.

## Próxima Tarefa Concreta
Inicializar o repositório Git, criar o ambiente virtual Python com todas as dependências resolvidas e travadas (`uv.lock`), e obter FFmpeg/FFprobe + Deno portáteis em `.tools/` (fora do versionamento) para viabilizar testes reais desde o início.

## Impedimentos / Observações
- Escrita em `.git` dentro do sandbox Windows retornou `Permission denied`; comandos `git` de escrita e downloads de rede exigem `BypassSandbox: true`.
- `Get-CimInstance` foi bloqueado pelo sandbox; coleta de hardware (GPU/RAM/CPU) para benchmark será feita via Python/Win32 ou no M7 fora do sandbox se autorizado.
