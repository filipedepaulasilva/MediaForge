# Arquitetura do MediaForge

## 1. Princípios Arquiteturais
- **Interface Dupla sobre Infraestrutura Única**: o **Modo Simples** (padrão) e o **Modo Avançado** são duas visões independentes conectadas ao mesmo `AppContext`, mesmos motores (`engines/`, `downloader/`), mesmo `TaskManager`, mesma fila (`TaskQueuePanel`), mesmo banco SQLite e mesmo `FormatRegistry`. O `InterfaceModeManager` mantém sincronizados modo ativo, arquivos selecionados e URL/mídia analisada entre os dois modos sem reiniciar e sem duplicar filas ou workers.
- **Separação estrita entre UI e domínio**: a camada `ui/` apenas dispara comandos para `services/` e `workers/` e escuta sinais Qt ou callbacks desacoplados.
- **Fonte única de verdade de formatos**: `core/format_registry.py` define categorias, formatos, regras de compatibilidade (`799` regras auditadas + `6` exclusões explícitas), motor responsável, dependências obrigatórias/opcionais, nível de fidelidade e alertas ao usuário. A interface gráfica (ambos os modos) e `docs/FORMAT_COMPATIBILITY.md` consomem exatamente esse registro.
- **Execução segura e atômica**: todo motor escreve primeiro em arquivo temporário exclusivo criado por `security/file_safety.py` (`.mediaforge.tmp`), valida existência, tamanho > 0 e integridade básica (magic bytes / FFprobe / pypdf / Pillow) e só então move atomicamente para o destino final com resolução de colisão (`nome (1).ext`).
- **Assincronicidade real sem travar a UI**: todas as tarefas de conversão, download, análise de URL, PDF, OCR, compactação e detecção de GPU/CPU rodam fora da thread principal via `TaskManager` e `qt_bridge`, com cancelamento cooperativo, limite de concorrência e encerramento limpo de subprocessos filhos.
- **Modo instalado vs Modo portátil**: `core/paths.py` detecta automaticamente a presença de `portable.marker` (ou `MEDIAFORGE_PORTABLE=1`) próximo ao executável, isolando configurações, banco SQLite, cache de dependências e logs na pasta portátil; no modo instalado utiliza `%LOCALAPPDATA%\MediaForge` (sem exigir privilégios administrativos).

## 2. Estrutura de Módulos (`src/mediaforge/`)

```text
src/mediaforge/
├── __init__.py             # Versão semântica (1.0.0-rc.2) e metadados do aplicativo
├── __main__.py             # Ponto de entrada `python -m mediaforge`
├── app.py                  # Bootstrap Qt, --version, --smoke-test, --self-test-dir, --screenshots-dir
├── core/
│   ├── constants.py        # Constantes globais, InterfaceMode, SimpleQualityPreset, limites e estados
│   ├── errors.py           # Hierarquia padronizada de exceções com mensagens amigáveis
│   ├── events.py           # Barramento de eventos desacoplado (independente do Qt)
│   ├── format_registry.py  # Registro central e matriz de compatibilidade (fonte única)
│   ├── i18n.py             # Internacionalização pt_BR e en_US (ambos os modos)
│   ├── logging_setup.py    # Logs rotativos com redação automática de dados sensíveis
│   ├── paths.py            # Resolução de diretórios (instalado vs portátil)
│   └── presets.py          # Presets embutidos + carregamento de presets personalizados
├── models/                 # Dataclasses tipadas (dependency, download, hardware, media, settings, task)
├── security/
│   ├── archive_guard.py    # Defesa contra Zip Slip, Path Traversal, symlinks e archive bombs
│   ├── csv_guard.py        # Neutralização opcional contra injeção de fórmulas em CSV
│   ├── file_safety.py      # Preservação de originais, staging temporário, atomic move, colisões
│   ├── log_redactor.py     # Filtro de redação para senhas, tokens e URLs sensíveis
│   ├── subprocess_runner.py# Execução segura sem shell=True, cancelamento e limpeza de órfãos
│   └── validators.py       # Validação de caminhos, magic bytes, URLs autorizadas e SHA-256
├── storage/                # SQLite WAL, migrações versionadas e repositórios
├── services/
│   ├── app_context.py      # Container único compartilhado pelos dois modos de interface
│   ├── dependency_manager.py # Detecção, validação, download oficial com SHA-256 e cache local
│   ├── hardware_detector.py  # Teste real de codificação GPU (NVENC/QSV/AMF) e CPU (bloqueio de instáveis)
│   ├── task_manager.py       # Fila central, concorrência, recovery e histórico
│   ├── conversion_service.py # Orquestração de conversões a partir do FormatRegistry
│   └── update_service.py     # Verificação segura de atualizações (GitHub Releases)
├── engines/                # Motores reais: media (video/audio/ffprobe), images, documents/pdf/ocr, archives, ebooks, subtitles
├── downloader/             # url_policy (incl. bloqueio IPv4-mapped IPv6/SSRF), progress_parser, ytdlp_engine
├── workers/
│   └── qt_bridge.py        # Ponte Thread-Safe Qt (QObject/Signal) protegida contra shutdown
├── utilities/
│   └── formatters.py       # Formatação legível, open_path_in_explorer e open_file_safely
├── ui/
│   ├── main_window.py      # Janela unificada: TopBar + ModeSwitcher + mode_stack + TaskQueuePanel
│   ├── mode_manager.py     # Sincronização instantânea entre Modo Simples e Modo Avançado
│   ├── simple/             # 6 telas do Modo Simples (home, converter, downloader, tools, history, settings)
│   ├── advanced/           # Central de Diagnóstico Avançado com exportação sanitizada
│   ├── pages/              # 11 páginas avançadas existentes (reorganizadas em 3 grupos na sidebar)
│   ├── widgets/            # ModeSwitcher, TaskQueuePanel adaptável, DropZone, OutputDirPicker, PageHeader
│   ├── dialogs/            # Diálogos de fechamento ativo, presets, senha e aviso legal
│   └── themes/             # Temas Claro, Escuro e Automático (Fluent/clean design)
└── resources/icons/        # Logotipo SVG próprio e ícone ICO multi-resolução
```

## 3. Fluxo de Execução e Alternância de Modos
1. A janela abre em `InterfaceMode.SIMPLE` na primeira execução (e persiste a última escolha em SQLite).
2. O usuário dispara conversões, ferramentas ou downloads por qualquer um dos dois modos; ambos submetem ao mesmo `TaskManager` / `ConversionService` / `YtDlpEngine`.
3. Ao clicar em `[ Modo Simples | Modo Avançado ]` (ou pressionar `Ctrl+M`), `MainWindow.set_interface_mode()` alterna o `QStackedWidget` principal, adapta a densidade da fila compartilhada (`TaskQueuePanel.set_simple_mode()`), mapeia a rota equivalente e preserva tarefas em execução, arquivos carregados e link analisado em ~12 ms.
4. Todo arquivo gerado passa por validação independente antes da promoção atômica e, ao clicar em **Abrir arquivo**, `open_file_safely()` recusa a execução direta de extensões executáveis (`.exe`, `.bat`, `.ps1`, `.cmd`, `.msi`, etc.), abrindo-as apenas selecionadas no Windows Explorer.

## 4. Decisões de Licenciamento (Resumo)
- Código próprio: **MIT License**.
- Dependências Python empacotadas: 45 runtime (permissivas + `PySide6` LGPL-3.0-only + `py7zr` LGPL-2.1-or-later; zero GPL/AGPL).
- Empacotamento obrigatório em PyInstaller **`--onedir`** preservando DLLs substituíveis, acompanhado dos textos integrais em `licenses/` (incluindo `BSD-2-CLAUSE-OPENH264.txt` e `PSF-2.0-NOTICE.txt`), `THIRD_PARTY_NOTICES.md` e `installer/mediaforge.spec`.
- Ferramentas redistribuídas em `tools/`: exclusivamente **FFmpeg LGPL-shared** e **Deno (MIT)**. Ferramentas opcionais (LibreOffice, Pandoc, Tesseract, Calibre, ImageMagick, 7-Zip) são invocadas apenas como processos externos independentes quando instaladas pelo usuário.
