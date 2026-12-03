# Changelog — MediaForge

Todas as alterações notáveis deste projeto são documentadas neste arquivo, seguindo [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [1.0.0-rc.2] — 2026-12-02

### Adicionado
- **Interface Dupla (`Modo Simples` + `Modo Avançado`)**:
  - **Modo Simples (padrão na primeira abertura)**: tela inicial limpa (*"O que você quer fazer?"*) com dois cartões principais (**Converter arquivos** e **Baixar vídeos e áudios**) e acessos discretos (**Mais ferramentas** e **Histórico**).
  - **Conversor Simples em 3 passos**: área grande de arrastar e soltar, detecção automática de formatos compatíveis, qualidade contextual (`Alta` / `Equilibrada` / `Arquivo menor`) apenas quando aplicável e avisos simples de perda relevante ou componente opcional.
  - **Downloader Simples**: colar link autorizado com análise automática, escolha clara (`Vídeo MP4` ou `Áudio MP3`), qualidades realmente disponíveis e seleção simplificada de playlist.
  - **Mais Ferramentas (Modo Simples)**: 27 ações práticas organizadas em 5 grupos (PDF, Imagens, Vídeos e áudios, Arquivos compactados e Documentos/Legendas) com alerta contextual e botão *Configurar componente* quando falta ferramenta opcional.
  - **Alternador instantâneo no topo direito (`[ Modo Simples | Modo Avançado ]` e `Ctrl+M`)**: troca imediata (~12 ms) sem reiniciar, preservando tarefas ativas na fila compartilhada, arquivos selecionados, URL analisada, tema, idioma e histórico.
  - **Central de Diagnóstico Avançado** (Modo Avançado): versões, tabela de dependências, encoders FFmpeg validados, teste real GPU/CPU, últimas linhas sanitizadas de log, verificação de atualizações, resumo de licenciamento e exportação sanitizada sem caminhos pessoais ou segredos.
  - **Controles técnicos extras no Modo Avançado**: seleção dinâmica de codecs realmente validados pelo `HardwareDetector`, FPS, taxa de amostragem, canais de áudio, sufixo de nome e seletor de stream específico (`format_id`) no Downloader.
  - **Abertura segura de arquivos (`open_file_safely`)**: no banner de conclusão (*"Operação concluída."* → *Abrir arquivo* / *Abrir pasta*), extensões executáveis (`.exe`, `.bat`, `.ps1`, `.cmd`, `.msi`, etc.) nunca são executadas diretamente — abrem apenas no Windows Explorer.
  - **Auto-teste E2E no executável (`--self-test-dir`)** e **Kit de Homologação manual** (`homologacao/` com 16 arquivos sintéticos, guia de 20 passos, checklist e launcher).

### Corrigido e Endurecido (Auditoria M10 & Polimento M11/M12)
- **Estabilidade de encoders FFmpeg LGPL**: `HardwareDetector` passou a executar testes reais também nos encoders CPU críticos, bloqueando automaticamente encoders instáveis (como `libkvazaar`, que encerrava com `0xC0000005` em builds LGPL) e garantindo fallback automático GPU → CPU em tempo de execução no `VideoEngine`.
- **Qualidade AMD AMF e compatibilidade MP4**: mapeamento CQP (`-rc cqp -qp_i/-qp_p`) no `h264_amf`/`hevc_amf`, `-pix_fmt yuv420p` consistente em 8 bits e priorização de streams H.264/M4A reproduzíveis no player padrão do Windows (`prefer_compatible_mp4=True`) com staging temporário seguro (`.mf_dl_*.mediaforge.tmp`) e resolução atômica de colisões no `YtDlpEngine`.
- **Junção de áudios heterogêneos**: normalização automática via filtro `aformat` no `AudioEngine.join_audio_files` para concatenar faixas com taxas/canais diferentes sem falha.
- **Hardening de segurança**: bloqueio de `0.0.0.0`, `::`, multicast e IPv4-mapped IPv6 (`::ffff:127.0.0.1`, `::ffff:169.254.169.254`) em `url_policy.py`; validação de senhas CLI e separador `--` em `archive_engine.py`; proteção contra `RuntimeError` ao emitir sinais Qt durante o fechamento em `qt_bridge.py`.
- **Matriz de compatibilidade auditada**: 799 regras auditadas (`688` validadas, `77` parciais, `34` opcionais + 6 explicitamente indisponíveis/incompatíveis), inclusão de `odp→png`, `pptx→jpg`, `odp→jpg` e licenças adicionais (`BSD-2-CLAUSE-OPENH264.txt`, `PSF-2.0-NOTICE.txt`).
- **Polimento visual validado em capturas reais**: corrigidos glifos ausentes na fonte Segoe UI, fundos de `QScrollArea` no tema escuro, scroll no Conversor Avançado e dimensionamento da fila de atividades em 1280×720.

## [1.0.0-rc.1] — 2026-12-02

### Adicionado
- **Fundação e Segurança**: preservação garantida de arquivos originais, staging temporário exclusivo (`.mediaforge.tmp`) com movimentação atômica, resolução de colisões (`arquivo (1).ext`), validação de magic bytes, bloqueio de executáveis disfarçados, redação automática de segredos em logs, executor seguro sem `shell=True`, proteção contra Zip Slip / Path Traversal / symlinks / archive bombs e proteção contra CSV Formula Injection.
- **Interface Desktop PySide6**: identidade visual própria (`MediaForge — Convert. Download. Simplify.`), logotipo SVG e ícone multi-resolução `.ico`, temas Claro, Escuro e Automático (Windows 10/11), internacionalização `pt_BR` e `en_US`, 11 módulos funcionais no menu lateral, fila persistente com cancelamento seguro, atalhos de teclado e diálogo de fechamento seguro.
- **Conversor Universal**: registro central único (`FormatRegistry` + `docs/FORMAT_COMPATIBILITY.md`) com suporte real a Vídeo (FFmpeg/FFprobe + remux + GPU NVENC/QSV/AMF validada), Áudio (conversão, extração, normalização EBU R128, ganho, fade, junção), Imagens (Pillow + pillow-heif + QtSvg, HEIC/AVIF/WebP/ICO/GIF/SVG/PDF), Documentos (DOCX/PDF/TXT/MD/HTML/ODT/RTF + LibreOffice opcional), Planilhas (XLSX/CSV/TSV/ODS/JSON/PDF), Apresentações (PPTX/ODP -> PDF/TXT/PNG), E-books (EPUB nativo sem DRM + Calibre opcional) e Legendas (SRT/VTT/ASS/SSA, sincronização, encoding, extração e incorporação).
- **Ferramentas PDF & OCR**: juntar, dividir, extrair, reordenar, remover, rotacionar, PDF → imagens, imagens → PDF, extrair texto, comprimir, marca-d'água, numeração, propriedades, proteção AES-256 e OCR via Tesseract CLI (pt/en).
- **Arquivos Compactados**: ZIP (com AES), 7Z (com senha), TAR, GZ, BZ2, XZ e extração RAR (via 7-Zip opcional), listagem, verificação de integridade e defesa contra Zip Slip e archive bombs.
- **MediaForge Downloader**: integração moderna com `yt-dlp` + `yt-dlp-ejs` local + Deno/Node.js, política de URLs autorizadas (bloqueio de DRM/paywalls/protocolos inseguros), análise de metadados/formatos reais, playlists com seleção individual e numeração, progresso honesto e pós-processamento FFmpeg.
- **Gerenciador de Dependências, Presets, Histórico, Banco SQLite com migrações e Atualizações seguras via GitHub Releases**.
- **Auditoria e Distribuição**: suíte completa (unitários, integração real, segurança, GUI), Bandit 0 alertas, pip-audit 0 vulnerabilidades, SBOM CycloneDX 1.5, empacotamento PyInstaller `--onedir` compatível com LGPLv3, versão portátil ZIP, instalador Inno Setup (quando ISCC disponível) e workflows GitHub Actions.
