# Dependências e Ferramentas Externas — MediaForge

O MediaForge separa suas dependências em **Essenciais** e **Opcionais**. A ausência de qualquer ferramenta opcional nunca impede o aplicativo de abrir nem bloqueia os demais módulos.

## Dependências Essenciais
| Ferramenta | Finalidade | Licença | Como obter |
| :--- | :--- | :--- | :--- |
| **FFmpeg & FFprobe** | Conversão de vídeo/áudio, remux, extração, mesclagem do downloader e validação de saída | LGPL-2.1+ (build `win64-lgpl-shared`) | Incluído no build LGPL ou via [BtbN/FFmpeg-Builds](https://github.com/BtbN/FFmpeg-Builds/releases) |
| **yt-dlp + yt-dlp-ejs** | Motor local de downloads + scripts EJS embutidos (sem componentes remotos arbitrários) | Unlicense / MIT / ISC | Empacotado no MediaForge |
| **Deno** (ou Node.js ≥ 20) | Runtime JavaScript oficialmente recomendado pelo `yt-dlp` para YouTube | MIT | Incluído ou via [denoland/deno](https://github.com/denoland/deno/releases) com SHA-256 |

## Dependências Opcionais
| Ferramenta | Módulos beneficiados | Licença | Fonte oficial |
| :--- | :--- | :--- | :--- |
| **LibreOffice Headless** | Conversão visual fiel de DOCX/ODT/RTF/PPTX para PDF e suporte a formatos legados DOC/XLS/PPT | MPL-2.0 | https://www.libreoffice.org/download/ |
| **Pandoc** | Conversões estruturadas avançadas entre Markdown, HTML, DOCX e ODT | GPL-2.0+ | https://pandoc.org/installing.html |
| **Tesseract OCR** | OCR em português (`por`), inglês (`eng`) e idiomas extras para PDFs digitalizados | Apache-2.0 | https://github.com/UB-Mannheim/tesseract/wiki |
| **Calibre CLI (`ebook-convert`)** | Conversão completa de e-books MOBI, AZW3, FB2 e EPUB avançado (sem remoção de DRM) | GPL-3.0 | https://calibre-ebook.com/download_windows |
| **ImageMagick** | Formatos de imagem especializados (fallback opcional) | ImageMagick License | https://imagemagick.org/ |
| **7-Zip CLI** | Extração de arquivos RAR (criação de RAR não é suportada) | LGPL-2.1+ (unRAR) | https://www.7-zip.org/download.html |

## Configuração Manual e Cache Portátil
Em **Configurações → Dependências**, você pode apontar o caminho manual de qualquer executável instalado ou deixar o MediaForge detectar automaticamente no diretório portátil local (`tools/`) ou no sistema, **sem jamais modificar o PATH global do Windows**.
