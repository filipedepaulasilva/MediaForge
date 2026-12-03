# Relatório de Testes — MediaForge v1.0.0-rc.2

- **Data**: 2026-12-02
- **Versão testada**: `1.0.0-rc.2` (branch `refactor/dual-interface-audit`)
- **Ambiente**: Windows 11 x64 (`10.0.26300`), Python `3.14.7`, PySide6 `6.12.1`, pytest `9.2.0`

---

## 1. Resumo de Execução

| Suíte | Arquivos | Testes | Passaram | Falharam | Ignorados | Tempo |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| GUI & Interface Dupla (`tests/gui/`) | 4 | 11 | **11** | 0 | 0 | incluso |
| Integração Real & Matriz M10 (`tests/integration/`) | 4 | 52 | **52** | 0 | 0 | incluso |
| Segurança & Regressões M10 (`tests/security/`) | 3 | 67 | **67** | 0 | 0 | incluso |
| Unitários (`tests/unit/`) | 3 | 19 | **19** | 0 | 0 | incluso |
| **Subtotal Suíte Principal (com cobertura)** | **14** | **149** | **149** | **0** | **0** | **172,04 s** |
| E2E Artefatos Empacotados (`tests/e2e/`) | 1 | 3 | **3** | 0 | 0 | **61,03 s** |
| **TOTAL CONSOLIDADO** | **15** | **152** | **152** | **0** | **0** | **233,07 s** |

---

## 2. Cobertura de Código (Medição Real via `pytest-cov` — Linhas + Branches)

> **Distinção explícita**: cobertura de código mede linhas e desvios executados pela suíte automatizada; ela **não** equivale à cobertura funcional de ferramentas opcionais externas ausentes no host local (ver Seção 3).

- **Cobertura Global (`src/mediaforge/`)**: **`86,24%`** (`10.146` statements, `2.670` branches — meta ≥ 85%: **APROVADA**).
- **Cobertura do Pacote de Segurança (`src/mediaforge/security/`)**: **`93,87%`** (`582` statements, `266` branches — meta ≥ 90%: **APROVADA**).

### Detalhamento por Camada Crítica
| Módulo / Camada | Cobertura Real | Observação |
| :--- | :---: | :--- |
| `security/csv_guard.py` | `100,0%` | Proteção contra CSV Formula Injection |
| `security/validators.py` | `97,0%` | 33 magic bytes, sanitização, paths, SHA-256 |
| `security/subprocess_runner.py` | `92,0%` | Sem `shell=True`, timeout, árvore de processos |
| `security/archive_guard.py` | `91,7%` | Zip Slip, symlinks, archive bombs |
| `security/file_safety.py` | `90,8%` | `.mediaforge.tmp`, atomic move, colisões |
| `security/log_redactor.py` | `88,5%` | Redação de tokens, senhas e credenciais |
| `downloader/url_policy.py` | `90,1%` | Inclui bloqueio `0.0.0.0`, `::`, `::ffff:127.0.0.1` |
| `core/format_registry.py` | `97,5%` | Matriz única com 799 regras auditadas |
| `ui/simple/home_page.py` | `100,0%` | Tela inicial Modo Simples |
| `ui/widgets/mode_switcher.py` | `95,7%` | Alternador `[ Modo Simples \| Modo Avançado ]` |
| `ui/widgets/task_queue_panel.py` | `95,0%` | Fila única compartilhada + banners conclusão/erro |
| `ui/mode_manager.py` | `92,2%` | Sincronização de estado sem duplicação |
| `ui/simple/settings_page.py` | `92,5%` | Configurações simplificadas |
| `ui/simple/history_page.py` | `91,8%` | Histórico simplificado |
| `ui/simple/downloader_page.py` | `87,3%` | Downloader em 3 passos + playlist |
| `ui/simple/tools_page.py` | `87,3%` | 27 ferramentas prontas + aviso componente opcional |
| `ui/simple/converter_page.py` | `85,6%` | Conversor em 3 passos + lote |
| `ui/advanced/diagnostics_page.py` | `84,8%` | Diagnóstico + exportação sanitizada |
| `ui/main_window.py` | `89,1%` | Janela unificada + alternância + atalhos |

---

## 3. Cobertura Funcional (Matriz Real vs Ferramentas Opcionais)

Das **799 regras** registradas em `src/mediaforge/core/format_registry.py` (+ 6 exclusões explícitas):
- **`688` regras (`Implementado e validado`)**: executadas com motores locais reais presentes no ambiente (`FFmpeg LGPL`, `FFprobe`, `Pillow`, `pillow-heif`, `QtSvg`, `pypdf`, `pypdfium2`, `ReportLab`, `python-docx`, `openpyxl`, `python-pptx`, `pyzipper`, `py7zr`, `pysubs2`) e verificadas por ferramentas independentes.
- **`77` regras (`Implementado com validação parcial`)**: funcionam nativamente offline com limitações documentadas (ex.: reconstrução textual aproximada de PDF→DOCX, perda de animações em PPTX→PDF sem LibreOffice, ou variação de layout).
- **`34` regras (`Dependente de ferramenta opcional`)**: requerem LibreOffice, Pandoc, Tesseract, Calibre, ImageMagick ou 7-Zip instalados pelo usuário; **não executadas com binário real neste host**, porém validadas quanto à detecção, bloqueio honesto, aviso contextual no Modo Simples e testes mockados.

---

## 4. Evolução da Suíte (`v1.0.0-rc.1` → `v1.0.0-rc.2`)
- `v1.0.0-rc.1`: `97` testes (`95` + `2` E2E), cobertura global `85,35%`.
- `v1.0.0-rc.2`: **`152` testes** (`149` + `3` E2E com conversões reais no executável e no ZIP portátil), **+55 testes reais** (auditoria M10, regressões de segurança, interface dupla M11, alternância ao vivo, responsividade e E2E empacotado), cobertura global **`86,24%`**.
