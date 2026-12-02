# Estado do Projeto — MediaForge

> Documento vivo mantido para rastreabilidade completa entre marcos de desenvolvimento.

## Resumo Atual
- **Versão atual**: `1.0.0-rc.1` (`1.0.0rc1` PEP 440)
- **Marco atual**: `M9 — Auditoria Final, Empacotamento e Sincronização GitHub` (**Concluído**)
- **Repositório remoto**: `https://github.com/filipedepaulasilva/MediaForge.git` (branch `main`)
- **Status geral**: Todos os marcos **M0 a M9** concluídos e validados com **97/97 testes aprovados**, **85.35%** de cobertura global (**94.1%** em `security/`), `ruff` 0, `mypy` 0, `bandit` 0, `pip-audit` 0, e artefatos reais gerados (executável `--onedir`, portátil ZIP e instalador Inno Setup).

## Ambiente Validado
- **Sistema Operacional**: Windows 11 x64 (`10.0.26300`)
- **Hardware**: 12 CPUs lógicas, 15.32 GB RAM; aceleração GPU FFmpeg validada em teste real: `CPU, NVENC, AMF` (recomendado: `NVENC`)
- **Python**: CPython `3.14.7` gerenciado via `uv` (`uv.lock` + `requirements.lock`)
- **Ferramentas locais em `.tools/` (ignoradas pelo Git)**:
  - FFmpeg / FFprobe `win64-lgpl-shared` (`BtbN/FFmpeg-Builds`, `N-129461-ga2c031c450`)
  - Deno `v2.9.8` (MIT, verificado por SHA-256)
  - Inno Setup `7.1.1` (`ISCC.exe`, instalação local por usuário)
- **Ferramentas opcionais não instaladas localmente**: LibreOffice, Pandoc, Tesseract, 7-Zip, Calibre, ImageMagick (integração e degradação graciosa validadas via testes unitários e mocks).

## Decisões Técnicas Consolidadas
1. **Dependências reproduzíveis**: `uv.lock` + `requirements.lock`, `45` pacotes Python de runtime e `50` exclusivos de desenvolvimento/build, zero vulnerabilidades (`pip-audit`).
2. **Conformidade de Licenças**: código próprio em **MIT**; empacotamento PyInstaller **`--onedir`** para conformidade LGPLv3 (`PySide6`) e LGPLv2.1 (`py7zr`); zero dependências GPL/AGPL no bundle Python (`mutagen` e `ebooklib` explicitamente excluídos); FFmpeg exclusivamente `win64-lgpl-shared` + Deno MIT.
3. **Downloader moderno**: `yt-dlp` 2026.11.23 + `yt-dlp-ejs` 0.8.0 local + Deno/Node.js, sem `remote_components`, sem `cookiesfrombrowser`, bloqueio explícito de DRM/paywalls/protocolos inseguros.
4. **Arquitetura limpa**: matriz única em `src/mediaforge/core/format_registry.py` sincronizada em `docs/FORMAT_COMPATIBILITY.md`; UI PySide6 desacoplada executando trabalho pesado via `TaskManager` e `qt_bridge`.

## Marcos Concluídos
- [x] **M0**: Auditoria inicial, arquitetura, decisões de licenciamento e ambiente reproduzível.
- [x] **M1**: Fundação (`core`, `models`, `security`, `storage`, `services`: `TaskManager`, `DependencyManager`, `HardwareDetector`, `UpdateService`).
- [x] **M2**: Interface desktop PySide6 (identidade própria SVG/ICO, temas Claro/Escuro/Auto, i18n `pt_BR`/`en_US`, 11 módulos completos e capturas reais).
- [x] **M3**: Motores multimídia e imagem reais (FFmpeg/FFprobe, vídeo, áudio, imagens, presets, lote, GPU validada).
- [x] **M4**: MediaForge Downloader (`yt-dlp` + `yt-dlp-ejs` + Deno/Node, política de URLs, formatos, playlists, progresso e testes HTTP locais).
- [x] **M5**: Documentos, planilhas, apresentações, PDF (16 recursos), OCR (Tesseract), arquivos compactados (com defesa Zip Slip/bombs), e-books (EPUB3 nativo) e legendas.
- [x] **M6**: Integração completa (histórico, configurações, gerenciador de dependências, hardware real, verificador seguro de atualizações apontando para `filipedepaulasilva/MediaForge`).
- [x] **M7**: Auditoria de testes (95+2=97 aprovados, 85.35% cobertura, 94.1% segurança), Bandit 0, pip-audit 0, benchmarks reais e SBOM CycloneDX 1.5.
- [x] **M8**: Empacotamento Windows x64 (`MediaForge.exe`, `portable.zip`, `setup.exe`, `SHA256SUMS.txt`), documentação completa e workflows GitHub Actions (`ci.yml`, `build-windows.yml`, `release.yml`).
- [x] **M9**: Testes E2E nos artefatos empacotados, auditoria final (`reports/FINAL_AUDIT.md`), configuração do remoto GitHub e sincronização na branch `main`.

## Pendências para Promoção de `1.0.0-rc.1` para `1.0.0`
- Validação manual pelo mantenedor em máquina Windows 10/11 (instalador interativo + portátil + teste ao vivo no YouTube com mídia pública autorizada).
- Publicação manual da Release oficial no GitHub após aprovação do mantenedor (workflow `.github/workflows/release.yml` cria apenas Draft Release).
