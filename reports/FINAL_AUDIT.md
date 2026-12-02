# Auditoria Final (M9) — MediaForge `1.0.0-rc.1`

- **Data da auditoria**: `2026-12-02`
- **Versão classificada**: `1.0.0-rc.1` (`1.0.0rc1` PEP 440)
- **Repositório oficial**: `https://github.com/filipedepaulasilva/MediaForge`
- **Justificativa da classificação (`1.0.0-rc.1` em vez de `1.0.0`)**: todos os critérios automatizados de funcionalidade, segurança, cobertura, desempenho, licenciamento e empacotamento foram aprovados, mas a validação manual em máquina Windows limpa (instalador interativo) e o teste ao vivo no YouTube com vídeo público autorizado permanecem sob validação final do mantenedor antes de publicar a release estável `v1.0.0`.

## 1. Checklist de Critérios de Aceite

| Critério | Status | Evidência Verificada |
| :--- | :---: | :--- |
| Compilação limpa e lockfiles reproduzíveis | Aprovado | `uv sync --frozen --extra dev` OK (`uv.lock` + `requirements.lock`) |
| Suíte automatizada completa | Aprovado | **97/97 aprovados** (95 unit/int/sec/GUI + 2 E2E empacotado/portátil), 0 falhas, 0 skips |
| Cobertura de testes >= 85% (branch) | Aprovado | **85.35%** global; **94.1%** em `src/mediaforge/security/` |
| Lint e tipagem estática | Aprovado | `ruff check src tests scripts`: 0 erros; `mypy src`: 0 erros em 90 arquivos |
| Segurança SAST e SCA | Aprovado | `bandit -c pyproject.toml -r src`: 0 alertas; `pip-audit`: 0 vulnerabilidades |
| Segurança de arquivos do usuário | Aprovado | `.mediaforge.tmp` + validação independente + `os.replace` atômico + `arquivo (1).ext` |
| Proteção contra ataques conhecidos | Aprovado | Zip Slip, Path Traversal, symlinks, archive bombs, magic bytes PE/ELF, CSV Formula Injection, log redaction, `shell=False` |
| Sem funcionalidades falsas/decorativas | Aprovado | Todas as 11 telas executam motores reais e exibem estado honesto de dependências |
| Licenciamento e SBOM | Aprovado | Código próprio `MIT`; `45` deps Python runtime (0 GPL/AGPL); `--onedir` (LGPLv3/LGPLv2.1); FFmpeg LGPL-shared + Deno MIT; CycloneDX 1.5 em `reports/sbom-cyclonedx.json` |
| Empacotamento Windows x64 | Aprovado | `MediaForge.exe` (`--onedir`), `portable.zip` (`portable.marker`) e `setup.exe` (Inno Setup 7) gerados e validados com `SHA256SUMS.txt` |
| Higiene de repositório pré-push | Aprovado | 0 credenciais, 0 tokens, 0 caminhos absolutos pessoais (`C:\Users\...`), `.tools/`/`dist/`/`build/`/`.venv/` fora do Git |
| Workflows GitHub Actions | Aprovado | `ci.yml`, `build-windows.yml`, `release.yml` (draft manual, sem auto-publicação) |

## 2. Artefatos Locais Gerados e Validados (`dist/`)

> Nota: `dist/` está no `.gitignore` para não poluir o repositório Git com binários grandes. Os artefatos abaixo foram gerados e verificados localmente via `scripts/build_release.py` e também são reproduzidos pelo workflow `.github/workflows/build-windows.yml`.

| Artefato | Tamanho | SHA-256 | Validação Executada |
| :--- | ---: | :--- | :--- |
| `dist/MediaForge/MediaForge.exe` | `19.69 MB` (`20.648.599 B`) | `ef9dbc6c22c1744955b60a6a7427e1802b4f456f7dd5f77a5875cb1e73cc5f94` | `--version`, `--smoke-test`, SQLite isolado (`tests/e2e/`) |
| `dist/release/MediaForge-v1.0.0-rc.1-windows-x64-portable.zip` | `211.99 MB` (`222.282.724 B`) | `ff32e6eb92636dbd989ac929a36589564dd2adf090d9091859537c1316dd6cdd` | Estrutura, licenças, `Qt6Core.dll` solta, `portable.marker`, extração + `--smoke-test` com DB interno (`tests/e2e/`) |
| `dist/release/MediaForge-v1.0.0-rc.1-windows-x64-setup.exe` | `154.43 MB` (`161.926.816 B`) | `dd89d2d7750e1948a3a96943fdee332375466dfa47c4030cc7b777dfdc57651a` | Compilação Inno Setup 7 sem erros, cabeçalho PE `MZ`, SHA-256 registrado em `SHA256SUMS.txt` |
| `dist/release/SHA256SUMS.txt` | `309 B` | — | Contém os 3 hashes oficiais |
| `dist/release/sbom-cyclonedx.json` | `28.76 KB` | — | Cópia do SBOM CycloneDX 1.5 (`reports/sbom-cyclonedx.json`) |

## 3. Limitações e Riscos Residuais Transparentes

1. **Sem assinatura digital Authenticode comercial**: os executáveis open source gerados não possuem certificado EV pago; o Microsoft Defender SmartScreen pode exibir aviso na primeira execução. A integridade deve ser verificada por `SHA256SUMS.txt`.
2. **YouTube ao vivo**: a arquitetura moderna (`yt-dlp` 2026.11.23 + `yt-dlp-ejs` 0.8.0 + Deno 2.9.8) foi validada contra servidor HTTP local e mocks estruturais, restando validação manual em rede externa com vídeo público autorizado.
3. **Ferramentas opcionais de terceiros**: LibreOffice Headless, Pandoc, Tesseract OCR, Calibre CLI, ImageMagick e 7-Zip CLI não são empacotados e precisam ser instalados pelo usuário apenas se desejar recursos opcionais (ex.: `.doc`/`.xls`/`.ppt`, OCR em PDF, MOBI/AZW3, extração RAR).
4. **Limites técnicos inerentes de formato**: PDF → DOCX é reconstrução textual aproximada; raster → SVG e edição de camadas PSD não são suportados; criação de RAR não é suportada.
