# Changelog — MediaForge

Todas as alterações notáveis deste projeto são documentadas neste arquivo, seguindo [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e [Versionamento Semântico](https://semver.org/lang/pt-BR/).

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
