<p align="center">
  <img src="assets/logo.svg" alt="MediaForge Logo" width="112" height="112">
</p>

<h1 align="center">MediaForge</h1>

<p align="center">
  <strong>Convert. Download. Simplify.</strong><br>
  Central desktop gratuita, open source, local-first e sem telemetria para conversão universal de arquivos, ferramentas de PDF/imagens/multimídia/arquivos compactados e download local de mídias autorizadas.
</p>

<p align="center">
  <a href="README.en.md">English Version</a> •
  <a href="docs/USER_GUIDE.md">Guia do Usuário</a> •
  <a href="docs/FORMAT_COMPATIBILITY.md">Matriz de Formatos</a> •
  <a href="docs/SECURITY_ARCHITECTURE.md">Segurança</a> •
  <a href="CHANGELOG.md">Changelog</a>
</p>

---

## Principais Recursos

- **100% Local e Privado**: funciona offline para todas as conversões e ferramentas (com motores locais instalados); zero anúncios, zero contas obrigatórias, zero telemetria e zero envio de arquivos para nuvem.
- **Proteção Absoluta dos Arquivos Originais**: seus originais nunca são alterados ou excluídos automaticamente. Toda saída usa arquivos temporários exclusivos (`.mediaforge.tmp`), validação independente antes da movimentação atômica e resolução de colisões (`video (1).mp4`, `video (2).mp4`).
- **Conversor Universal em Lote**:
  - **Vídeos**: MP4, MKV, AVI, MOV, WEBM, WMV, FLV, MPEG, MPG, M4V, TS, MTS, M2TS, 3GP, OGV — remux sem recodificação, resolução, CRF/bitrate, FPS, rotação, recorte temporal e aceleração GPU validada (NVIDIA NVENC, Intel QSV, AMD AMF) com fallback automático para CPU.
  - **Áudios**: MP3, WAV, FLAC, AAC, M4A, OGG, OPUS, WMA, AIFF, AC3 (e leitura AMR) — extração de áudio, normalização EBU R128, ganho dB, fade in/out, mono/estéreo, corte e junção de faixas.
  - **Imagens**: JPG, JPEG, PNG, WEBP, AVIF, HEIC, HEIF, BMP, TIFF, GIF, ICO, SVG (rasterização), PSD (leitura composta), TGA, PPM — redimensionamento, recorte, rotação, escala de cinza, remoção/correção EXIF, geração de ícones `.ico`, extração de quadros de GIF e Imagens → PDF.
  - **Documentos, Planilhas e Apresentações**: PDF, DOCX, ODT, RTF, TXT, HTML, Markdown, XLSX, CSV, TSV, ODS, JSON, PPTX, ODP (+ DOC/XLS/PPT via LibreOffice opcional), sem execução de macros e com proteção contra CSV Formula Injection.
  - **E-books e Legendas**: EPUB nativo (+ MOBI/AZW3/FB2 via Calibre opcional, sem remoção de DRM) e legendas SRT, VTT, ASS, SSA com ajuste de sincronização, encoding, extração e incorporação (soft/burn-in).
- **Ferramentas PDF & OCR**: juntar, dividir, extrair, reordenar, remover, rotacionar páginas, PDF → imagens, imagens → PDF, extrair texto, comprimir, marca-d'água, numeração, propriedades, proteção AES-256 e OCR via Tesseract (português/inglês).
- **Arquivos Compactados**: ZIP (AES), 7Z, TAR, GZ, BZ2, XZ e extração RAR (via 7-Zip opcional), listagem, verificação de integridade e defesa rigorosa contra Zip Slip, Path Traversal, symlinks maliciosos e archive bombs.
- **MediaForge Downloader (`yt-dlp` + `yt-dlp-ejs` + Deno/Node)**: análise de metadados e formatos realmente disponíveis, seleção de vídeo ou somente áudio, legendas, miniaturas, playlists com seleção individual e numeração, limite de velocidade, retomada e cancelamento seguro.

## Capturas Reais de Tela

| Tela Inicial (Tema Escuro) | Conversor Universal (Tema Escuro) |
| :---: | :---: |
| ![Tela Inicial](assets/screenshots/home_dark.png) | ![Conversor](assets/screenshots/converter_dark.png) |

| MediaForge Downloader (Tema Escuro) | Ferramentas PDF (Tema Claro) |
| :---: | :---: |
| ![Downloader](assets/screenshots/downloader_dark.png) | ![Ferramentas PDF](assets/screenshots/pdf_tools_light.png) |

## Requisitos

- **Sistema Operacional**: Windows 10 ou Windows 11 (x64).
- **Privilégios**: não requer conta de administrador para uso diário nem para a versão portátil.
- **Desenvolvimento a partir do código-fonte**: Python 3.12+ e `uv` (ou `pip`/`venv`).

## Instalação e Versão Portátil

Baixe os artefatos oficiais na aba [Releases do GitHub](https://github.com/filipedepaulasilva/MediaForge/releases) e verifique a integridade via `SHA256SUMS.txt`:

1. **Instalador Windows x64**: execute `MediaForge-v<versao>-windows-x64-setup.exe` (instalação guiada por usuário, com desinstalador e preservação das configurações).
2. **Versão Portátil**: extraia `MediaForge-v<versao>-windows-x64-portable.zip` em qualquer pasta gravável e execute `MediaForge.exe`. O arquivo `portable.marker` mantém configurações, banco SQLite e cache de dependências dentro da própria pasta.

> **Aviso sobre SmartScreen**: builds abertas não assinadas com certificado comercial Authenticode podem exibir um aviso inicial do Windows SmartScreen. Sempre verifique o hash SHA-256 publicado em `SHA256SUMS.txt`.

## Guia Rápido

1. Abra o **MediaForge** e escolha o módulo desejado no menu lateral (ou use `Ctrl+1` a `Ctrl+9`).
2. Arraste arquivos ou pastas para a área pontilhada.
3. Escolha o formato de destino (somente combinações compatíveis da matriz são exibidas) ou um **Preset**.
4. Clique em **Converter fila** / **Iniciar** e acompanhe o progresso na fila inferior sem travar a interface.

## Formatos Suportados e Dependências

- Consulte a matriz completa (gerada diretamente do código) em [docs/FORMAT_COMPATIBILITY.md](docs/FORMAT_COMPATIBILITY.md).
- Consulte detalhes de dependências essenciais (FFmpeg LGPL-shared, FFprobe, yt-dlp/yt-dlp-ejs, Deno) e opcionais (LibreOffice, Pandoc, Tesseract, Calibre, ImageMagick, 7-Zip) em [docs/DEPENDENCIES.md](docs/DEPENDENCIES.md).

## Desenvolvimento e Compilação

```powershell
# Instalar dependências reproduzíveis
uv sync --extra dev

# Baixar FFmpeg LGPL-shared e Deno oficiais localmente (.tools/)
.venv\Scripts\python.exe scripts\bootstrap_dev_tools.py

# Executar aplicativo
.venv\Scripts\python.exe -m mediaforge

# Executar suíte completa de testes, lint, tipagem e segurança
.venv\Scripts\ruff.exe check src tests scripts
.venv\Scripts\mypy.exe src
.venv\Scripts\bandit.exe -c pyproject.toml -r src
.venv\Scripts\pytest.exe --cov=mediaforge

# Empacotar executável (--onedir), versão portátil ZIP e instalador
.venv\Scripts\python.exe scripts\build_release.py
```

Mais detalhes em [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) e [docs/BUILD.md](docs/BUILD.md).

## Licenciamento

- **Código-fonte próprio do MediaForge**: [MIT License](LICENSE).
- **Componentes de terceiros**: consulte [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), o diretório [licenses/](licenses/) e [reports/LICENSE_REPORT.md](reports/LICENSE_REPORT.md). O empacotamento utiliza PyInstaller `--onedir` para total conformidade com PySide6 (LGPL-3.0-only) e `py7zr` (LGPL-2.1-or-later).

## Limitações Conhecidas

- PDF → DOCX é uma **reconstrução textual aproximada** (layouts complexos e colunas podem variar); PDFs digitalizados requerem OCR (Tesseract).
- Conversão de imagens raster para SVG (vetorização) e edição de camadas PSD não são suportadas.
- Criação de arquivos RAR não é suportada (RAR possui apenas extração quando 7-Zip estiver instalado).
- Formatos legados Office (`.doc`, `.xls`, `.ppt`) requerem LibreOffice Headless instalado opcionalmente.

## Perguntas Frequentes (FAQ)

- **O MediaForge envia meus arquivos para algum servidor?** Não. Todo processamento ocorre localmente no seu computador.
- **Meus arquivos originais podem ser sobrescritos?** Não. O MediaForge grava sempre em um novo arquivo com resolução automática de colisões (`nome (1).ext`).
- **Preciso instalar LibreOffice, Tesseract ou Calibre?** Não. Todas as ferramentas opcionais são totalmente facultativas; se ausentes, apenas os recursos que dependem delas ficam desabilitados.

## Aviso de Uso Responsável

O **MediaForge Downloader** destina-se exclusivamente ao download de conteúdos de sua própria titularidade, de domínio público ou cujo download seja expressamente autorizado pelos detentores de direitos e pelos termos da plataforma. O MediaForge **não** remove DRM, **não** quebra senhas, **não** contorna paywalls e **não** coleta cookies ou credenciais de navegadores.

## Como Contribuir

Contribuições são muito bem-vindas! Leia [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) e [SECURITY.md](SECURITY.md).
