# Estado do Projeto — MediaForge

> Documento vivo mantido para rastreabilidade completa entre marcos de desenvolvimento.

## Resumo Atual
- **Versão atual**: `1.0.0-rc.2` (`1.0.0rc2` PEP 440)
- **Marco atual**: `M12 — Regressão Total, Empacotamento v1.0.0-rc.2, Kit de Homologação e Preparação de Release` (**Concluído na branch `refactor/dual-interface-audit` — aguardando homologação manual do mantenedor antes de merge em `main`**)
- **Repositório remoto**: `https://github.com/filipedepaulasilva/MediaForge.git`
  - Branch `main`: preservada em `cd420cf` (`v1.0.0-rc.1`) — **não mesclada ainda por regra explícita de validação final**.
  - Branch ativa: `refactor/dual-interface-audit` (`v1.0.0-rc.2`, M10 + M11 + M12).
- **Status geral**: Todos os marcos **M0 a M12** concluídos e validados com **152 testes aprovados** (**149** unitários/integração/segurança/GUI + **3** E2E reais nos artefatos empacotados, `0` falhas, `0` ignorados), **86,24%** de cobertura global de código (**93,87%** no pacote `security/`), `ruff` 0, `mypy` 0 (101 arquivos), `bandit` 0 (16.770 linhas), `pip-audit` 0 vulnerabilidades, screenshots reais inspecionados visualmente, benchmarks comparativos reais e artefatos `v1.0.0-rc.2` gerados preservando os artefatos `v1.0.0-rc.1`.

## Ambiente Validado
- **Sistema Operacional**: Windows 11 x64 (`10.0.26300`)
- **Hardware**: 12 CPUs lógicas, 15,32 GB RAM; aceleração FFmpeg validada em teste real: `CPU, NVENC, AMF` (recomendado: `NVENC`); encoder instável `libkvazaar` bloqueado automaticamente pelo `HardwareDetector` após teste real.
- **Python**: CPython `3.14.7` gerenciado via `uv` (`uv.lock` + `requirements.lock`)
- **Ferramentas locais em `.tools/` (ignoradas pelo Git)**:
  - FFmpeg / FFprobe `win64-lgpl-shared` (`BtbN/FFmpeg-Builds`, `N-129461-ga2c031c450`)
  - Deno `v2.9.8` (MIT, verificado por SHA-256)
  - Inno Setup `7.1.1` (`ISCC.exe`, instalação local por usuário)
- **Ferramentas opcionais não instaladas localmente**: LibreOffice, Pandoc, Tesseract, 7-Zip, Calibre, ImageMagick (integração, aviso contextual no Modo Simples e degradação graciosa validados via testes automatizados).

## Decisões Técnicas Consolidadas
1. **Interface Dupla com Infraestrutura Única**: **Modo Simples** (padrão na primeira instalação) e **Modo Avançado** compartilham 100% do mesmo `AppContext`, motores, `TaskManager`, `TaskQueuePanel`, `FormatRegistry`, histórico SQLite e estado sincronizado via `InterfaceModeManager`. Alternância medida em **12,16 ms** com variação de apenas **+0,8 MB** após 20 ciclos.
2. **Dependências reproduzíveis**: `uv.lock` + `requirements.lock`, `45` pacotes Python de runtime e `50` exclusivos de desenvolvimento/build, zero vulnerabilidades (`pip-audit`).
3. **Conformidade de Licenças**: código próprio em **MIT**; empacotamento PyInstaller **`--onedir`** para conformidade LGPLv3 (`PySide6`) e LGPLv2.1 (`py7zr`); zero dependências GPL/AGPL no bundle Python; avisos `BSD-2-CLAUSE-OPENH264.txt` e `PSF-2.0-NOTICE.txt` incluídos; FFmpeg exclusivamente `win64-lgpl-shared` + Deno MIT.
4. **Matriz de Compatibilidade Auditada**: `799` regras auditadas em `src/mediaforge/core/format_registry.py` (`688` Implementado e validado, `77` Implementado com validação parcial, `34` Dependente de ferramenta opcional, mais `6` entradas explícitas de Indisponível/Incompatível), sincronizada com `docs/FORMAT_COMPATIBILITY.md`.
5. **Hardening Adicional M10/M11**: bloqueio de `0.0.0.0`, `::`, multicast e IPv4-mapped IPv6 (`::ffff:127.0.0.1`) em `url_policy.py`; validação de senhas CLI e separador `--` em `archive_engine.py`; staging seguro e prioridade H.264/MP4 compatível no `ytdlp_engine.py`; abertura segura contra executáveis (`open_file_safely`); proteção de sinais Qt durante encerramento (`qt_bridge.py`).

## Marcos Concluídos
- [x] **M0–M9**: Fundação, Interface PySide6, Motores Multimídia/Imagem/Docs/PDF/OCR/Compactados/E-books/Legendas, Downloader `yt-dlp`+EJS+Deno, Auditoria M7, Build `v1.0.0-rc.1` e sincronização na branch `main`.
- [x] **M10**: Auditoria independente completa (FFmpeg LGPL real com correção de `libkvazaar`/AMF/fallback GPU→CPU, áudio heterogêneo, downloader compatível com staging atômico, auditoria das 799 regras, hardening SSRF/IPv6/CLI, licenças e 54 novos testes de auditoria/segurança; `reports/M10_RELEASE_READINESS.md`).
- [x] **M11**: Interface Dupla (`Modo Simples` padrão + `Modo Avançado` reorganizado + `Diagnóstico Avançado`), `InterfaceModeManager`, `ModeSwitcher` (`Ctrl+M`), 27 ferramentas prontas no Modo Simples, `open_file_safely`, controles avançados de codec/stream e inspeção visual de todas as telas (`reports/M11_DUAL_INTERFACE_REPORT.md`).
- [x] **M12**: Regressão total (**149 + 3 = 152 testes**, **86,24%** global, **93,87%** segurança), capturas reais em `simple/`, `advanced/` e `comparison/`, benchmarks comparativos `rc.1` vs `rc.2`, empacotamento `v1.0.0-rc.2` (preservando `rc.1`), E2E real dentro de `MediaForge.exe` e ZIP portátil, Kit de Homologação (`homologacao/`), documentação e relatórios completos (`reports/M12_FINAL_VALIDATION.md`, `reports/FINAL_AUDIT.md`).

## Pendências para Promoção de `1.0.0-rc.2` para `1.0.0` Estável
1. **Homologação manual pelo mantenedor** seguindo `homologacao/GUIA_DE_TESTES.md` e `homologacao/CHECKLIST.md` (incluindo teste ao vivo no YouTube com mídia pública autorizada e instalação interativa em Windows 10/11 limpo).
2. **Verificação visual dos workflows no GitHub Actions** (`https://github.com/filipedepaulasilva/MediaForge/actions`), pois o repositório é privado e não há `gh` CLI autenticado no ambiente local.
3. **Aprovação explícita do mantenedor** para merge de `refactor/dual-interface-audit` → `main` e posterior criação manual da Release oficial `v1.0.0` (o workflow `release.yml` gera apenas Draft Release).
