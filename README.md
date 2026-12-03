<p align="center">
  <img src="assets/logo.svg" alt="MediaForge Logo" width="112" height="112">
</p>

<h1 align="center">MediaForge</h1>

<p align="center">
  <strong>Convert. Download. Simplify.</strong><br>
  Um conversor universal de arquivos e gerenciador de downloads gratuito, open source e com duas interfaces: simples e avançada.
</p>

<p align="center">
  <a href="README.en.md">English Version</a> •
  <a href="docs/USER_GUIDE.md">Guia do Usuário</a> •
  <a href="docs/FORMAT_COMPATIBILITY.md">Matriz de Formatos</a> •
  <a href="docs/SECURITY_ARCHITECTURE.md">Segurança</a> •
  <a href="CHANGELOG.md">Changelog</a>
</p>

---

## Por que usar o MediaForge?

- **Gratuito e Open Source (MIT)**: sem anúncios, sem assinaturas, sem paywalls, sem conta obrigatória e sem limites artificiais de tamanho ou quantidade.
- **100% Local e Privado**: seus arquivos nunca são enviados para servidores externos. Todas as conversões, ferramentas de PDF, imagens e arquivos compactados funcionam offline no seu computador, sem telemetria nem rastreamento.
- **Seguro por Padrão**: seus arquivos originais **nunca** são alterados ou excluídos automaticamente. Toda saída passa por arquivo temporário exclusivo (`.mediaforge.tmp`), validação independente, movimentação atômica e proteção contra sobrescrita (`arquivo (1).ext`).
- **Fácil para Qualquer Pessoa, Completo para Usuários Técnicos**:
  - **Modo Simples (padrão na primeira abertura)**: tela calma e direta (*"O que você quer fazer?"*), fluxo em 3 passos, zero jargões técnicos, resultados claros com *Abrir arquivo*, *Abrir pasta* e *Fazer outra operação*.
  - **Modo Avançado (1 clique ou `Ctrl+M`)**: todos os controles técnicos (codec validado, CRF, bitrate, FPS, sample rate, canais, stream específico do downloader, presets, compressão, PDF completo, ferramentas de imagem/mídia/compactados e central de **Diagnóstico Avançado**).
  - **Alternância instantânea**: troque entre **Modo Simples** e **Modo Avançado** a qualquer momento no topo direito (`[ Modo Simples | Modo Avançado ]`) sem reiniciar e sem perder tarefas em andamento, arquivos selecionados ou links analisados.

---

## Capturas Reais de Tela

### Modo Simples (padrão para uso diário)

| Início — Modo Simples (Claro) | Início — Modo Simples (Escuro) |
| :---: | :---: |
| ![Início Modo Simples Claro](assets/screenshots/simple/home_light.png) | ![Início Modo Simples Escuro](assets/screenshots/simple/home_dark.png) |

| Conversor em 3 Passos | Baixar Vídeos e Áudios |
| :---: | :---: |
| ![Conversor Simples](assets/screenshots/simple/converter_with_files.png) | ![Downloader Simples](assets/screenshots/simple/downloader.png) |

| Mais Ferramentas | Conclusão Clara da Operação |
| :---: | :---: |
| ![Mais Ferramentas](assets/screenshots/simple/more_tools.png) | ![Operação Concluída](assets/screenshots/simple/operation_completed.png) |

### Modo Avançado (controle técnico opcional)

| Início — Modo Avançado | Conversor Universal (Parâmetros Técnicos) |
| :---: | :---: |
| ![Início Modo Avançado](assets/screenshots/advanced/home_dark.png) | ![Conversor Avançado](assets/screenshots/advanced/converter_params.png) |

| Downloader Avançado | Diagnóstico Avançado |
| :---: | :---: |
| ![Downloader Avançado](assets/screenshots/advanced/downloader.png) | ![Diagnóstico Avançado](assets/screenshots/advanced/diagnostics.png) |

---

## Guia para Usuários Comuns

### Requisitos
- **Windows 10 ou Windows 11 (64 bits)**.
- **Não precisa ser administrador** para usar no dia a dia nem para rodar a versão portátil.

### Como instalar ou usar sem instalar
Baixe os arquivos na aba [Releases do GitHub](https://github.com/filipedepaulasilva/MediaForge/releases) e confira a integridade em `SHA256SUMS.txt`:

1. **Instalador Windows (recomendado)**: execute `MediaForge-v<versao>-windows-x64-setup.exe`. Instala para o seu usuário, cria atalho no Menu Iniciar e inclui desinstalador.
2. **Versão Portátil (sem instalação)**: extraia `MediaForge-v<versao>-windows-x64-portable.zip` em qualquer pasta ou pendrive e abra `MediaForge.exe`. O arquivo `portable.marker` mantém configurações e histórico dentro da própria pasta.

> **Aviso sobre o Windows SmartScreen**: por ser um projeto gratuito e open source sem certificado comercial pago (Authenticode), o Windows pode exibir um aviso inicial (*"O Windows protegeu o computador"*). Verifique sempre o hash SHA-256 em `SHA256SUMS.txt` antes de executar.

### Como usar em 3 passos (Modo Simples)
1. Abra o **MediaForge** e clique em **Converter arquivos** ou **Baixar vídeos e áudios**.
2. Arraste seus arquivos (ou cole um link autorizado, como YouTube) e escolha o formato desejado (ex.: MP4, MP3, JPG, PDF).
3. Clique em **Converter agora** (ou **Baixar agora**). Ao terminar, clique em **Abrir arquivo** ou **Abrir pasta**.

Precisa juntar PDFs, reduzir tamanho de vídeo/imagem ou extrair um arquivo ZIP/7Z? Clique em **Mais ferramentas** na tela inicial. Quer ajustar codec, CRF, bitrate, stream exato ou ver o diagnóstico técnico? Clique em **Modo Avançado** no canto superior direito (`Ctrl+M`).

---

## O que o MediaForge faz

- **Conversor Universal (799 regras na matriz central)**:
  - **Vídeos**: MP4, MKV, AVI, MOV, WEBM, WMV, FLV, MPEG, MPG, M4V, TS, MTS, M2TS, 3GP, OGV — com remux sem perda quando compatível e aceleração GPU validada em teste real (NVIDIA NVENC, Intel QSV, AMD AMF) + fallback automático para CPU.
  - **Áudios**: MP3, WAV, FLAC, AAC, M4A, OGG, OPUS, WMA, AIFF, AC3 (e leitura AMR) — extração de áudio de vídeos, normalização EBU R128, ganho dB, corte, fade e junção com normalização de taxa de amostragem.
  - **Imagens**: JPG, JPEG, PNG, WEBP, AVIF, HEIC, HEIF, BMP, TIFF, GIF, ICO, SVG (rasterização), PSD (leitura composta), TGA, PPM — redimensionar, recortar, rotacionar, escala de cinza, remover EXIF, criar `.ico` e Imagens → PDF.
  - **Documentos, Planilhas e Apresentações**: PDF, DOCX, ODT, RTF, TXT, HTML, Markdown, XLSX, CSV, TSV, ODS, JSON, PPTX, ODP (+ DOC/XLS/PPT via LibreOffice opcional), sem execução de macros e com proteção contra CSV Formula Injection.
  - **E-books e Legendas**: EPUB nativo (+ MOBI/AZW3/FB2 via Calibre opcional, sem remoção de DRM) e legendas SRT, VTT, ASS, SSA (sincronização, encoding, extração e incorporação).
- **Ferramentas PDF & OCR**: juntar, dividir, extrair, reordenar, remover, rotacionar páginas, PDF → imagens, imagens → PDF, extrair texto, comprimir, marca-d'água, numeração, propriedades, proteção AES-256 e OCR via Tesseract (português/inglês).
- **Arquivos Compactados**: ZIP (AES), 7Z, TAR, GZ, BZ2, XZ e extração RAR (via 7-Zip opcional), verificação de integridade e defesa contra Zip Slip, Path Traversal, symlinks maliciosos e archive bombs.
- **MediaForge Downloader (`yt-dlp` + `yt-dlp-ejs` + Deno/Node)**: detecção de formatos/streams realmente disponíveis, modo Vídeo MP4 compatível ou somente áudio, playlists com seleção individual, legendas, miniaturas, limite de velocidade, staging temporário seguro e cancelamento sem arquivos órfãos.

Consulte todos os formatos e limitações em [docs/FORMAT_COMPATIBILITY.md](docs/FORMAT_COMPATIBILITY.md) e as ferramentas essenciais/opcionais em [docs/DEPENDENCIES.md](docs/DEPENDENCIES.md).

---

## Guia para Desenvolvedores

```powershell
# 1. Instalar dependências reproduzíveis (Python 3.12+ e uv)
uv sync --extra dev

# 2. Baixar FFmpeg LGPL-shared e Deno oficiais localmente em .tools/
.venv\Scripts\python.exe scripts\bootstrap_dev_tools.py

# 3. Executar aplicativo
.venv\Scripts\python.exe -m mediaforge

# 4. Qualidade, tipagem, segurança e testes (149 testes + E2E)
.venv\Scripts\ruff.exe check src tests scripts
.venv\Scripts\mypy.exe src
.venv\Scripts\bandit.exe -c pyproject.toml -r src
.venv\Scripts\pip-audit.exe --desc off
.venv\Scripts\pytest.exe --ignore=tests/e2e --cov=mediaforge

# 5. Empacotar executável (--onedir), portátil ZIP e instalador Inno Setup
.venv\Scripts\python.exe scripts\build_release.py
.venv\Scripts\pytest.exe tests/e2e/test_packaged_app.py -v
```

Consulte também [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md), [docs/TESTING.md](docs/TESTING.md) e [docs/BUILD.md](docs/BUILD.md).

---

## Licenciamento

- **Código-fonte próprio do MediaForge**: [MIT License](LICENSE).
- **Componentes de terceiros**: consulte [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), a pasta [licenses/](licenses/) e [reports/LICENSE_REPORT.md](reports/LICENSE_REPORT.md).
- O empacotamento utiliza **PyInstaller `--onedir`** para total conformidade com `PySide6` (LGPL-3.0-only) e `py7zr` (LGPL-2.1-or-later), acompanhado de **FFmpeg LGPL-shared** (sem builds GPL) e **Deno (MIT)**.

## Limitações Conhecidas

- PDF → DOCX é uma **reconstrução textual aproximada** (layouts complexos e colunas podem variar); PDFs digitalizados requerem OCR (Tesseract opcional).
- Conversão de imagens raster para SVG (vetorização) e edição de camadas PSD não são suportadas.
- Criação de arquivos RAR não é suportada (RAR possui apenas extração quando 7-Zip CLI estiver instalado).
- Formatos legados Office (`.doc`, `.xls`, `.ppt`) requerem LibreOffice Headless opcional.
- Em builds LGPL de FFmpeg sem GPU NVIDIA/AMD/Intel compatível, HEVC por CPU pode estar indisponível caso o encoder CPU falhe no teste real (nesse caso o MediaForge seleciona H.264/AV1/VP9 automaticamente).

## Aviso de Uso Responsável

O **MediaForge Downloader** destina-se exclusivamente ao download de conteúdos de sua própria titularidade, de domínio público ou cujo download seja expressamente autorizado pelos detentores de direitos e pelos termos da plataforma. O MediaForge **não** remove DRM, **não** quebra senhas, **não** contorna paywalls e **não** coleta cookies ou credenciais de navegadores.

## Como Contribuir

Contribuições são bem-vindas! Leia [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) e [SECURITY.md](SECURITY.md).
