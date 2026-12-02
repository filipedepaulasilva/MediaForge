# Arquitetura do MediaForge

## 1. Princípios Arquiteturais
- **Separação estrita entre UI e domínio**: a camada `ui/` apenas dispara comandos para `services/` e `workers/` e escuta sinais Qt ou callbacks desacoplados.
- **Fonte única de verdade de formatos**: `core/format_registry.py` define categorias, formatos, regras de compatibilidade, motor responsável, dependências obrigatórias/opcionais, nível de fidelidade (sem perda adicional, com recodificação, reconstrução aproximada) e alertas ao usuário. A interface gráfica e `docs/FORMAT_COMPATIBILITY.md` consomem exatamente esse registro.
- **Execução segura e atômica**: todo motor escreve primeiro em um arquivo temporário exclusivo criado por `security/file_safety.py`, valida existência, tamanho > 0 e integridade básica (magic bytes / FFprobe / pypdf / Pillow) e só então move atomicamente para o destino final com resolução de colisão (`nome (1).ext`).
- **Assincronicidade real sem travar a UI**: todas as tarefas de conversão, download, análise de URL, PDF, OCR, compactação e detecção de GPU rodam em workers gerenciados pelo `TaskManager` com cancelamento cooperativo, limite de concorrência e rastreamento de subprocessos filhos para evitar processos órfãos.
- **Modo instalado vs Modo portátil**: `core/paths.py` detecta automaticamente a presença de `portable.marker` (ou `MEDIAFORGE_PORTABLE=1`) próximo ao executável, isolando configurações, banco SQLite, cache de dependências e logs na pasta portátil; no modo instalado utiliza `%LOCALAPPDATA%\MediaForge` (sem exigir privilégios administrativos).

## 2. Estrutura de Módulos (`src/mediaforge/`)

```text
src/mediaforge/
├── __init__.py             # Versão semântica e metadados do aplicativo
├── __main__.py             # Ponto de entrada `python -m mediaforge`
├── app.py                  # Bootstrap da aplicação Qt, tema, i18n, container de serviços
├── core/
│   ├── constants.py        # Constantes globais, limites de segurança e estados
│   ├── errors.py           # Hierarquia padronizada de exceções com mensagens amigáveis
│   ├── events.py           # Barramento de eventos desacoplado (independente do Qt)
│   ├── format_registry.py  # Registro central e matriz de compatibilidade de formatos
│   ├── i18n.py             # Internacionalização pt_BR e en_US
│   ├── logging_setup.py    # Logs rotativos com redação automática de dados sensíveis
│   ├── paths.py            # Resolução de diretórios (instalado vs portátil)
│   └── presets.py          # Presets embutidos + carregamento de presets personalizados
├── models/
│   ├── dependency.py       # Modelos de dependências essenciais/opcionais e status
│   ├── download.py         # Modelos de mídia analisada, formatos, playlists e opções
│   ├── hardware.py         # Modelos de aceleração por hardware (NVENC/QSV/AMF/CPU)
│   ├── media.py            # Metadados extraídos (FFprobe/Pillow/PDF/Archive)
│   ├── settings.py         # Preferências da aplicação com validação e serialização
│   └── task.py             # TaskItem, TaskState, TaskProgress, TaskResult, HistoryEntry
├── security/
│   ├── archive_guard.py    # Proteção contra Zip Slip, Path Traversal, symlinks e bombs
│   ├── csv_guard.py        # Neutralização opcional contra injeção de fórmulas em CSV
│   ├── file_safety.py      # Preservação de originais, staging temporário, atomic move, colisões
│   ├── log_redactor.py     # Filtro de redação para senhas, tokens e URLs sensíveis
│   ├── subprocess_runner.py# Execução segura sem shell=True, cancelamento e limpeza de órfãos
│   └── validators.py       # Validação de caminhos, magic bytes, URLs autorizadas e SHA-256
├── storage/
│   ├── database.py         # Conexão SQLite segura, WAL mode e execução de migrações
│   ├── migrations.py       # Migrações versionadas de schema
│   └── repositories.py     # Repositórios de histórico, configurações, presets, fila e deps
├── services/
│   ├── dependency_manager.py # Detecção, validação, download oficial com SHA-256 e cache local
│   ├── hardware_detector.py  # Detecção + teste real de codificação NVENC/QSV/AMF/CPU
│   ├── task_manager.py       # Gerenciador central de tarefas (fila, concorrência, recovery)
│   ├── conversion_service.py # Orquestração de conversões a partir do FormatRegistry
│   └── update_service.py     # Verificação segura de atualizações (GitHub Releases)
├── engines/
│   ├── base.py             # Interface abstrata ConversionEngine e ExecutionContext
│   ├── media/
│   │   ├── ffprobe.py      # Inspeção real de streams, codecs, resolução, duração e áudio
│   │   ├── ffmpeg_progress.py # Parser robusto de progresso do FFmpeg
│   │   ├── video_engine.py # Conversão, remux, corte, rotação, compressão, legendas e GPU
│   │   └── audio_engine.py # Conversão, normalização, ganho, corte, fade, junção e metadados
│   ├── images/
│   │   └── image_engine.py # Pillow + pillow-heif + QtSvg (SVG->raster), EXIF, GIF, ICO, PDF
│   ├── documents/
│   │   ├── document_engine.py     # DOCX, TXT, MD, HTML, RTF, ODT, PDF (nativo + LibreOffice/Pandoc)
│   │   ├── spreadsheet_engine.py  # XLSX, CSV, TSV, JSON, ODS, exportação PDF, proteção CSV
│   │   ├── presentation_engine.py # PPTX, ODP, PDF, extração de texto, slides -> imagens
│   │   ├── pdf_engine.py          # Merge, split, extract, reorder, rotate, compress, watermark, numeração, senha
│   │   └── ocr_engine.py          # Tesseract CLI + pypdfium2 para PDF/imagens digitalizadas (pt/en)
│   ├── archives/
│   │   └── archive_engine.py # ZIP, 7Z, TAR, GZ, BZ2, XZ, RAR(extração), listagem e integridade
│   ├── ebooks/
│   │   └── ebook_engine.py # EPUB/TXT/HTML nativo + Calibre CLI opcional (sem remoção de DRM)
│   └── subtitles/
│       └── subtitle_engine.py # SRT, VTT, ASS, SSA, shift de tempo, encoding, extração/mux
├── downloader/
│   ├── base.py             # Interface desacoplada do motor de download
│   ├── url_policy.py       # Política de fontes autorizadas e validação segura de URLs
│   ├── progress_parser.py  # Normalização honesta de progresso (sem inventar valores)
│   └── ytdlp_engine.py     # Integração yt-dlp + yt-dlp-ejs + Deno/Node + FFmpeg + playlists
├── workers/
│   └── qt_bridge.py        # Ponte Thread-Safe Qt (QObject/Signal) para o TaskManager
├── ui/
│   ├── main_window.py      # Janela principal com sidebar, barra de tarefas e fechamento seguro
│   ├── themes/             # Sistema de temas Claro, Escuro e Automático (Windows Registry)
│   ├── widgets/            # DropZone, TaskQueuePanel, EmptyState, DependencyBadge, MetricCard
│   ├── dialogs/            # Diálogos de fechamento ativo, presets, senha PDF/Archive, aviso legal
│   └── pages/              # 11 páginas reais do menu lateral
└── resources/
    └── icons/              # Logotipo SVG próprio e ícone ICO do MediaForge
```

## 3. Fluxo de Execução de uma Tarefa
1. A UI coleta parâmetros validados e solicita criação da tarefa ao `ConversionService`, módulo especialista ou `DownloaderService`.
2. O `TaskManager` persiste a tarefa no SQLite (`PENDING`), agenda respeitando prioridade e limite de concorrência (`max_concurrent_tasks`).
3. O worker muda o estado para `PREPARING` → valida arquivo de entrada, espaço/destino e dependência necessária.
4. O motor executa em `RUNNING`, gravando em caminho temporário gerenciado por `FileSafetyManager` e reportando progresso real via `TaskContext`.
5. Ao concluir (`FINALIZING`), o arquivo de saída passa por validação independente (existência, tamanho > 0 e probe/leitura real) e é promovido atomicamente ao caminho final sem sobrescrever arquivos existentes.
6. O estado muda para `COMPLETED`, o histórico é gravado no SQLite e arquivos temporários são limpos. Em caso de cancelamento ou erro, subprocessos são encerrados com segurança e temporários são removidos preservando integralmente os arquivos originais.

## 4. Decisões de Licenciamento (Resumo)
- Código próprio: **MIT License**.
- Dependências Python empacotadas: todas permissivas (MIT, BSD, Apache-2.0, PSF, Unlicense) exceto `PySide6` (`LGPL-3.0`) e `py7zr` (`LGPL-2.1-or-later`).
- Empacotamento obrigatório em PyInstaller **`--onedir`** para preservar a substituibilidade das bibliotecas LGPL, acompanhado dos textos integrais em `licenses/`, `THIRD_PARTY_NOTICES.md` e do arquivo `.spec`.
- Evitamos bibliotecas `AGPL`/`GPL` no pacote Python (por exemplo, não utilizamos `ebooklib` por ser AGPL-3.0).
- Ferramentas externas opcionais (LibreOffice, Pandoc, Tesseract, Calibre, ImageMagick, 7-Zip) e FFmpeg GPL são invocadas como processos externos independentes e obtidas de fontes oficiais pelo usuário ou pelo Dependency Manager com confirmação explícita.
