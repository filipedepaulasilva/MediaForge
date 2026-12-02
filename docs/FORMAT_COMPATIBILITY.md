# Matriz de Compatibilidade de Formatos — MediaForge

> Gerada diretamente a partir de `src/mediaforge/core/format_registry.py` (fonte única de verdade utilizada pelas interfaces Simples e Avançada e pelos motores).

## Classificação Auditada das Regras (M10)

| Classificação | Quantidade de regras | Significado |
| :--- | ---: | :--- |
| **Implementado e validado** | 688 | Testadas com execução real dos motores e validação independente da saída |
| **Implementado com validação parcial** | 77 | Implementadas no motor com reconstrução aproximada ou entrada rara sem fixture proprietária completa |
| **Dependente de ferramenta opcional** | 34 | Requerem componente opcional externo instalado pelo usuário (LibreOffice, Calibre ou 7-Zip) |
| **Experimental** | 0 | Suporte experimental |
| **Total de regras suportadas registradas** | **799** | Soma das combinações válidas origem → destino |

## Conversões Explicitamente Incompatíveis ou Indisponíveis

| Origem | Destino | Classificação | Motivo técnico / política |
| :--- | :--- | :--- | :--- |
| Imagens raster (PNG/JPG/WEBP/...) | SVG | **Indisponível** | Vetorização automática de imagens raster não é suportada (apenas SVG → raster). |
| Qualquer formato | RAR | **Indisponível** | Criação de arquivos RAR é proprietária e indisponível; RAR suporta apenas extração via 7-Zip opcional. |
| E-books com DRM | Qualquer formato | **Indisponível** | O MediaForge não remove DRM nem quebra proteções técnicas de direitos autorais. |
| PSD (Photoshop) | PSD (camadas) | **Indisponível** | Apenas leitura composta de PSD; edição/escrita de camadas proprietárias não é suportada. |
| Vídeo / Áudio | Documentos / Planilhas | **Incompatível** | Categorias incompatíveis sem transcrição dedicada. |
| Documentos / Planilhas | Vídeo / Áudio | **Incompatível** | Categorias incompatíveis. |

## Resumo por Categoria

| Categoria | Formatos de entrada | Motor principal | Observações importantes |
| :--- | :--- | :--- | :--- |
| **Video** | MP4, MKV, AVI, MOV, WEBM, WMV, FLV, MPEG, MPG, M4V, TS, MTS, M2TS, 3GP, OGV | `video` (FFmpeg/FFprobe) | Codecs oferecidos refletem os encoders reais do FFmpeg instalado. |
| **Audio** | MP3, WAV, FLAC, AAC, M4A, OGG, OPUS, WMA, AIFF, AC3, AMR | `audio` (FFmpeg/FFprobe) | Recodificação não restaura informações perdidas em fontes comprimidas. |
| **Image** | JPG, JPEG, PNG, WEBP, AVIF, HEIC, HEIF, BMP, TIFF, GIF, ICO, SVG, PSD, TGA, PPM | `image` (Pillow + pillow-heif + QtSvg) | SVG apenas para rasterização; PSD somente leitura composta. |
| **Document** | PDF, DOCX, DOC, ODT, RTF, TXT, HTML, MD | `document` (pypdf, python-docx, ReportLab, LibreOffice/Pandoc) | PDF → DOCX é explicitamente marcado como reconstrução aproximada. |
| **Spreadsheet** | XLSX, XLS, CSV, TSV, ODS, JSON | `spreadsheet` (openpyxl, CSV/TSV/JSON/ODS, LibreOffice) | Macros nunca são executadas; proteção contra injeção de fórmulas em CSV. |
| **Presentation** | PPTX, PPT, ODP | `presentation` (python-pptx, LibreOffice) | Animações e transições são perdidas na exportação para PDF/imagens. |
| **Ebook** | EPUB, MOBI, AZW3, FB2 | `ebook` (EPUB nativo + Calibre CLI opcional) | Sem remoção de DRM. |
| **Subtitle** | SRT, VTT, ASS, SSA | `subtitle` (pysubs2 + FFmpeg) | Suporta conversão, sincronização, encoding, extração e incorporação. |
| **Archive** | ZIP, 7Z, TAR, GZ, BZ2, XZ, RAR | `archive` (zipfile/pyzipper, py7zr, tarfile, 7-Zip opcional) | RAR somente extração; proteção contra Zip Slip e archive bombs. |

## Matriz Detalhada de Conversões Representativas e Regras

Total de combinações origem → destino registradas: **799**.

| Origem | Destino | Motor | Dependências obrigatórias | Dependências opcionais | Fidelidade | Estado | Observações / Possíveis perdas |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| MP4, MKV, AVI, MOV, WEBM, WMV, FLV, MPEG, MPG, M4V, TS, MTS, M2TS, 3GP, OGV | MP4, MKV, AVI, MOV, WEBM, WMV, FLV, MPEG, MPG, M4V, TS, 3GP, OGV | `video` | ffmpeg, ffprobe | GPU (NVENC/QSV/AMF) | Remux sem perda ou recodificação | Implementado e validado | Remux sem recodificação quando codecs forem compatíveis; codecs reais verificados no FFmpeg. |
| Qualquer vídeo suportado | MP3, WAV, FLAC, AAC, M4A, OGG, OPUS, WMA, AIFF, AC3 | `audio` | ffmpeg, ffprobe | — | Extração / recodificação | Implementado e validado | Extrai faixa de áudio; conversão para lossless não restaura dados perdidos. |
| MP3, WAV, FLAC, AAC, M4A, OGG, OPUS, WMA, AIFF, AC3, AMR | MP3, WAV, FLAC, AAC, M4A, OGG, OPUS, WMA, AIFF, AC3 | `audio` | ffmpeg, ffprobe | — | Sem perda (PCM/FLAC) ou recodificação | Implementado e validado | AMR somente quando o build do FFmpeg incluir decoder/encoder. |
| JPG, JPEG, PNG, WEBP, AVIF, HEIC, HEIF, BMP, TIFF, GIF, ICO, PSD (leitura), TGA, PPM | JPG, JPEG, PNG, WEBP, AVIF, HEIC, HEIF, BMP, TIFF, GIF, ICO, TGA, PPM, PDF | `image` | Nenhuma (offline) | ImageMagick | Sem perda (PNG/BMP/TIFF) ou com perdas | Implementado e validado | JPEG/BMP removem transparência; PSD somente leitura composta. |
| SVG | PNG, JPG, JPEG, WEBP, BMP, TIFF, ICO, PDF | `image` | Nenhuma (QtSvg) | — | Rasterização | Implementado e validado | Rasterização vetorial; conversão raster → SVG não é prometida. |
| `7Z` | `BZ2` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `7Z` | `GZ` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `7Z` | `TAR` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `7Z` | `XZ` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `7Z` | `ZIP` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `BZ2` | `7Z` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `BZ2` | `GZ` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `BZ2` | `TAR` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `BZ2` | `XZ` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `BZ2` | `ZIP` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `GZ` | `7Z` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `GZ` | `BZ2` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `GZ` | `TAR` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `GZ` | `XZ` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `GZ` | `ZIP` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `RAR` | `7Z` | `archive` | 7zip | — | `lossless` | Dependente de ferramenta opcional | Extração RAR requer 7-Zip instalado; criação de RAR não é suportada. |
| `RAR` | `TAR` | `archive` | 7zip | — | `lossless` | Dependente de ferramenta opcional | Extração RAR requer 7-Zip instalado; criação de RAR não é suportada. |
| `RAR` | `ZIP` | `archive` | 7zip | — | `lossless` | Dependente de ferramenta opcional | Extração RAR requer 7-Zip instalado; criação de RAR não é suportada. |
| `TAR` | `7Z` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `TAR` | `BZ2` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `TAR` | `GZ` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `TAR` | `XZ` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `TAR` | `ZIP` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `XZ` | `7Z` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `XZ` | `BZ2` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `XZ` | `GZ` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `XZ` | `TAR` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `XZ` | `ZIP` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `ZIP` | `7Z` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `ZIP` | `BZ2` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `ZIP` | `GZ` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `ZIP` | `TAR` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `ZIP` | `XZ` | `archive` | Nenhuma (offline) | 7zip | `lossless` | Implementado e validado | Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs. |
| `DOC` | `DOCX` | `document` | libreoffice | — | `lossy_or_reencode` | Dependente de ferramenta opcional | Requer LibreOffice Headless instalado. Macros não são executadas. |
| `DOC` | `PDF` | `document` | libreoffice | — | `lossy_or_reencode` | Dependente de ferramenta opcional | Requer LibreOffice Headless instalado. Macros não são executadas. |
| `DOC` | `TXT` | `document` | libreoffice | — | `extract_only` | Dependente de ferramenta opcional | Requer LibreOffice Headless instalado. |
| `DOCX` | `HTML` | `document` | Nenhuma (offline) | pandoc, libreoffice | `approximate_reconstruction` | Implementado e validado | Converte parágrafos e tabelas principais; estilos avançados do Word podem simplificar. |
| `DOCX` | `MD` | `document` | Nenhuma (offline) | pandoc | `approximate_reconstruction` | Implementado e validado | Converte títulos e texto para Markdown; formatação complexa será simplificada. |
| `DOCX` | `PDF` | `document` | Nenhuma (offline) | libreoffice | `approximate_reconstruction` | Implementado e validado | Usa LibreOffice para maior fidelidade quando instalado; no modo offline nativo, gera PDF estruturado (layout complexo pode variar). |
| `DOCX` | `TXT` | `document` | Nenhuma (offline) | — | `extract_only` | Implementado e validado | Extrai apenas texto puro, removendo formatação visual e imagens. |
| `HTML` | `DOCX` | `document` | Nenhuma (offline) | pandoc | `approximate_reconstruction` | Implementado com validação parcial | Converte estrutura textual de HTML para DOCX; estilos CSS avançados podem variar. |
| `HTML` | `PDF` | `document` | Nenhuma (offline) | libreoffice | `approximate_reconstruction` | Implementado com validação parcial | CSS avançado/JavaScript não são executados; use LibreOffice para layout mais fiel. |
| `HTML` | `TXT` | `document` | Nenhuma (offline) | — | `extract_only` | Implementado e validado | Extrai texto legível removendo tags HTML e scripts. |
| `MD` | `DOCX` | `document` | Nenhuma (offline) | pandoc | `approximate_reconstruction` | Implementado e validado | Converte estrutura Markdown para DOCX. |
| `MD` | `HTML` | `document` | Nenhuma (offline) | pandoc | `lossless` | Implementado e validado | — |
| `MD` | `PDF` | `document` | Nenhuma (offline) | pandoc, libreoffice | `approximate_reconstruction` | Implementado e validado | Renderiza Markdown estruturado para PDF. |
| `MD` | `TXT` | `document` | Nenhuma (offline) | — | `extract_only` | Implementado e validado | Remove marcações Markdown mantendo o conteúdo textual. |
| `ODT` | `DOCX` | `document` | Nenhuma (offline) | libreoffice, pandoc | `approximate_reconstruction` | Implementado com validação parcial | Sem LibreOffice, extrai parágrafos XML do ODT (reconstrução aproximada). |
| `ODT` | `PDF` | `document` | Nenhuma (offline) | libreoffice | `approximate_reconstruction` | Implementado com validação parcial | Usa LibreOffice quando disponível; no modo nativo gera PDF a partir do texto extraído. |
| `ODT` | `TXT` | `document` | Nenhuma (offline) | — | `extract_only` | Implementado e validado | Extrai texto puro do ODT. |
| `PDF` | `DOCX` | `document` | Nenhuma (offline) | — | `approximate_reconstruction` | Implementado com validação parcial | RECONSTRUÇÃO APROXIMADA: extrai texto por página e reconstrói em DOCX; layout original, colunas e gráficos podem não ser preservados. PDFs digitalizados requerem OCR. |
| `PDF` | `TXT` | `document` | Nenhuma (offline) | — | `extract_only` | Implementado e validado | Extrai texto pesquisável do PDF; PDFs digitalizados requerem OCR. |
| `RTF` | `DOCX` | `document` | Nenhuma (offline) | libreoffice | `approximate_reconstruction` | Implementado com validação parcial | Usa LibreOffice quando instalado; caso contrário realiza reconstrução textual aproximada. |
| `RTF` | `PDF` | `document` | Nenhuma (offline) | libreoffice | `approximate_reconstruction` | Implementado com validação parcial | Usa LibreOffice para maior fidelidade; no modo nativo gera PDF do texto extraído. |
| `RTF` | `TXT` | `document` | Nenhuma (offline) | libreoffice | `extract_only` | Implementado e validado | Extrai texto puro do RTF; formatação visual é removida. |
| `TXT` | `DOCX` | `document` | Nenhuma (offline) | — | `lossless` | Implementado e validado | — |
| `TXT` | `HTML` | `document` | Nenhuma (offline) | — | `lossless` | Implementado e validado | — |
| `TXT` | `MD` | `document` | Nenhuma (offline) | — | `lossless` | Implementado e validado | — |
| `TXT` | `PDF` | `document` | Nenhuma (offline) | — | `lossless` | Implementado e validado | — |
| `AZW3` | `EPUB` | `ebook` | calibre | — | `approximate_reconstruction` | Dependente de ferramenta opcional | Requer Calibre CLI (ebook-convert). Remoção de DRM não é suportada. |
| `AZW3` | `FB2` | `ebook` | calibre | — | `approximate_reconstruction` | Dependente de ferramenta opcional | Requer Calibre CLI (ebook-convert). Remoção de DRM não é suportada. |
| `AZW3` | `HTML` | `ebook` | calibre | — | `approximate_reconstruction` | Dependente de ferramenta opcional | Requer Calibre CLI (ebook-convert). Remoção de DRM não é suportada. |
| `AZW3` | `MOBI` | `ebook` | calibre | — | `approximate_reconstruction` | Dependente de ferramenta opcional | Requer Calibre CLI (ebook-convert). Remoção de DRM não é suportada. |
| `AZW3` | `PDF` | `ebook` | calibre | — | `approximate_reconstruction` | Dependente de ferramenta opcional | Requer Calibre CLI (ebook-convert). Remoção de DRM não é suportada. |
| `AZW3` | `TXT` | `ebook` | calibre | — | `approximate_reconstruction` | Dependente de ferramenta opcional | Requer Calibre CLI (ebook-convert). Remoção de DRM não é suportada. |
| `EPUB` | `AZW3` | `ebook` | calibre | — | `approximate_reconstruction` | Dependente de ferramenta opcional | Requer Calibre CLI (ebook-convert). Remoção de DRM não é suportada. |
| `EPUB` | `FB2` | `ebook` | calibre | — | `approximate_reconstruction` | Dependente de ferramenta opcional | Requer Calibre CLI (ebook-convert). Remoção de DRM não é suportada. |
| `EPUB` | `HTML` | `ebook` | Nenhuma (offline) | calibre | `approximate_reconstruction` | Implementado e validado | Consolida capítulos XHTML do EPUB em HTML único (sem remoção de DRM). |
| `EPUB` | `MOBI` | `ebook` | calibre | — | `approximate_reconstruction` | Dependente de ferramenta opcional | Requer Calibre CLI (ebook-convert). Remoção de DRM não é suportada. |
| `EPUB` | `PDF` | `ebook` | Nenhuma (offline) | calibre | `approximate_reconstruction` | Implementado e validado | Usa Calibre quando instalado; no modo nativo gera PDF textual dos capítulos. |
| `EPUB` | `TXT` | `ebook` | Nenhuma (offline) | calibre | `extract_only` | Implementado e validado | Extrai texto dos capítulos EPUB (sem remoção de DRM). |
| `FB2` | `AZW3` | `ebook` | calibre | — | `approximate_reconstruction` | Dependente de ferramenta opcional | Requer Calibre CLI (ebook-convert). Remoção de DRM não é suportada. |
| `FB2` | `EPUB` | `ebook` | calibre | — | `approximate_reconstruction` | Dependente de ferramenta opcional | Requer Calibre CLI (ebook-convert). Remoção de DRM não é suportada. |
| `FB2` | `HTML` | `ebook` | calibre | — | `approximate_reconstruction` | Dependente de ferramenta opcional | Requer Calibre CLI (ebook-convert). Remoção de DRM não é suportada. |
| `FB2` | `MOBI` | `ebook` | calibre | — | `approximate_reconstruction` | Dependente de ferramenta opcional | Requer Calibre CLI (ebook-convert). Remoção de DRM não é suportada. |
| `FB2` | `PDF` | `ebook` | calibre | — | `approximate_reconstruction` | Dependente de ferramenta opcional | Requer Calibre CLI (ebook-convert). Remoção de DRM não é suportada. |
| `FB2` | `TXT` | `ebook` | calibre | — | `approximate_reconstruction` | Dependente de ferramenta opcional | Requer Calibre CLI (ebook-convert). Remoção de DRM não é suportada. |
| `HTML` | `EPUB` | `ebook` | Nenhuma (offline) | calibre | `approximate_reconstruction` | Implementado e validado | Cria arquivo EPUB 3 a partir do conteúdo HTML. |
| `MD` | `EPUB` | `ebook` | Nenhuma (offline) | calibre | `approximate_reconstruction` | Implementado e validado | Converte Markdown para arquivo EPUB 3. |
| `MOBI` | `AZW3` | `ebook` | calibre | — | `approximate_reconstruction` | Dependente de ferramenta opcional | Requer Calibre CLI (ebook-convert). Remoção de DRM não é suportada. |
| `MOBI` | `EPUB` | `ebook` | calibre | — | `approximate_reconstruction` | Dependente de ferramenta opcional | Requer Calibre CLI (ebook-convert). Remoção de DRM não é suportada. |
| `MOBI` | `FB2` | `ebook` | calibre | — | `approximate_reconstruction` | Dependente de ferramenta opcional | Requer Calibre CLI (ebook-convert). Remoção de DRM não é suportada. |
| `MOBI` | `HTML` | `ebook` | calibre | — | `approximate_reconstruction` | Dependente de ferramenta opcional | Requer Calibre CLI (ebook-convert). Remoção de DRM não é suportada. |
| `MOBI` | `PDF` | `ebook` | calibre | — | `approximate_reconstruction` | Dependente de ferramenta opcional | Requer Calibre CLI (ebook-convert). Remoção de DRM não é suportada. |
| `MOBI` | `TXT` | `ebook` | calibre | — | `approximate_reconstruction` | Dependente de ferramenta opcional | Requer Calibre CLI (ebook-convert). Remoção de DRM não é suportada. |
| `TXT` | `EPUB` | `ebook` | Nenhuma (offline) | calibre | `lossless` | Implementado e validado | Cria arquivo EPUB 3 válido a partir do texto. |
| `PDF` | `JPG` | `pdf` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | Renderiza páginas do PDF em imagens JPEG. |
| `PDF` | `PNG` | `pdf` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | Renderiza páginas do PDF em imagens PNG. |
| `ODP` | `JPG` | `presentation` | Nenhuma (offline) | libreoffice | `approximate_reconstruction` | Implementado e validado | Exporta slides ODP como imagens JPEG (maior fidelidade com LibreOffice instalado). |
| `ODP` | `PDF` | `presentation` | Nenhuma (offline) | libreoffice | `approximate_reconstruction` | Implementado e validado | Animações e transições são perdidas em PDF. |
| `ODP` | `PNG` | `presentation` | Nenhuma (offline) | libreoffice | `approximate_reconstruction` | Implementado e validado | Exporta slides ODP como imagens PNG (maior fidelidade com LibreOffice instalado). |
| `ODP` | `PPTX` | `presentation` | libreoffice | — | `lossy_or_reencode` | Dependente de ferramenta opcional | Requer LibreOffice. Animações e fontes podem variar. |
| `ODP` | `TXT` | `presentation` | Nenhuma (offline) | — | `extract_only` | Implementado e validado | Extrai o texto dos slides ODP. |
| `PPT` | `PDF` | `presentation` | libreoffice | — | `lossy_or_reencode` | Dependente de ferramenta opcional | Formato PPT legado requer LibreOffice. Animações são removidas. |
| `PPT` | `PPTX` | `presentation` | libreoffice | — | `lossy_or_reencode` | Dependente de ferramenta opcional | Formato PPT legado requer LibreOffice. |
| `PPTX` | `JPG` | `presentation` | Nenhuma (offline) | libreoffice | `approximate_reconstruction` | Implementado e validado | Exporta slides como imagens JPEG (maior fidelidade com LibreOffice instalado). |
| `PPTX` | `ODP` | `presentation` | libreoffice | — | `lossy_or_reencode` | Dependente de ferramenta opcional | Requer LibreOffice. Animações, fontes especiais e transições podem variar. |
| `PPTX` | `PDF` | `presentation` | Nenhuma (offline) | libreoffice | `approximate_reconstruction` | Implementado e validado | Animações e transições são perdidas em PDF. Com LibreOffice preserva layout visual; no modo nativo gera resumo estruturado dos slides. |
| `PPTX` | `PNG` | `presentation` | Nenhuma (offline) | libreoffice | `approximate_reconstruction` | Implementado e validado | Exporta slides como imagens PNG (maior fidelidade com LibreOffice instalado). |
| `PPTX` | `TXT` | `presentation` | Nenhuma (offline) | — | `extract_only` | Implementado e validado | Extrai o texto de todos os slides selecionados (sem layout/imagens). |
| `CSV` | `JSON` | `spreadsheet` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | Macros nunca são executadas. Pode perder fórmulas (exporta valores), gráficos, estilos e múltiplas abas. |
| `CSV` | `PDF` | `spreadsheet` | Nenhuma (offline) | libreoffice | `approximate_reconstruction` | Implementado e validado | Macros nunca são executadas. Exporta os dados tabulares selecionados para tabela em PDF. |
| `CSV` | `TSV` | `spreadsheet` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | Macros nunca são executadas. Pode perder fórmulas (exporta valores), gráficos, estilos e múltiplas abas. |
| `CSV` | `XLSX` | `spreadsheet` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | Macros nunca são executadas. |
| `JSON` | `CSV` | `spreadsheet` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | Macros nunca são executadas. Pode perder fórmulas (exporta valores), gráficos, estilos e múltiplas abas. Proteção contra injeção de fórmulas em CSV ativa por padrão. |
| `JSON` | `PDF` | `spreadsheet` | Nenhuma (offline) | libreoffice | `approximate_reconstruction` | Implementado e validado | Macros nunca são executadas. Exporta os dados tabulares selecionados para tabela em PDF. |
| `JSON` | `TSV` | `spreadsheet` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | Macros nunca são executadas. Pode perder fórmulas (exporta valores), gráficos, estilos e múltiplas abas. |
| `JSON` | `XLSX` | `spreadsheet` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | Macros nunca são executadas. |
| `ODS` | `CSV` | `spreadsheet` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | Macros nunca são executadas. Pode perder fórmulas (exporta valores), gráficos, estilos e múltiplas abas. Proteção contra injeção de fórmulas em CSV ativa por padrão. |
| `ODS` | `JSON` | `spreadsheet` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | Macros nunca são executadas. Pode perder fórmulas (exporta valores), gráficos, estilos e múltiplas abas. |
| `ODS` | `PDF` | `spreadsheet` | Nenhuma (offline) | libreoffice | `approximate_reconstruction` | Implementado e validado | Macros nunca são executadas. Exporta os dados tabulares selecionados para tabela em PDF. |
| `ODS` | `TSV` | `spreadsheet` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | Macros nunca são executadas. Pode perder fórmulas (exporta valores), gráficos, estilos e múltiplas abas. |
| `ODS` | `XLSX` | `spreadsheet` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | Macros nunca são executadas. |
| `TSV` | `CSV` | `spreadsheet` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | Macros nunca são executadas. Pode perder fórmulas (exporta valores), gráficos, estilos e múltiplas abas. Proteção contra injeção de fórmulas em CSV ativa por padrão. |
| `TSV` | `JSON` | `spreadsheet` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | Macros nunca são executadas. Pode perder fórmulas (exporta valores), gráficos, estilos e múltiplas abas. |
| `TSV` | `PDF` | `spreadsheet` | Nenhuma (offline) | libreoffice | `approximate_reconstruction` | Implementado e validado | Macros nunca são executadas. Exporta os dados tabulares selecionados para tabela em PDF. |
| `TSV` | `XLSX` | `spreadsheet` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | Macros nunca são executadas. |
| `XLS` | `CSV` | `spreadsheet` | libreoffice | — | `lossy_or_reencode` | Dependente de ferramenta opcional | Formato XLS legado requer LibreOffice Headless. Macros nunca são executadas. |
| `XLS` | `PDF` | `spreadsheet` | libreoffice | — | `lossy_or_reencode` | Dependente de ferramenta opcional | Formato XLS legado requer LibreOffice Headless. Macros nunca são executadas. |
| `XLS` | `XLSX` | `spreadsheet` | libreoffice | — | `lossy_or_reencode` | Dependente de ferramenta opcional | Formato XLS legado requer LibreOffice Headless. Macros nunca são executadas. |
| `XLSX` | `CSV` | `spreadsheet` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | Macros nunca são executadas. Pode perder fórmulas (exporta valores), gráficos, estilos e múltiplas abas. Proteção contra injeção de fórmulas em CSV ativa por padrão. |
| `XLSX` | `JSON` | `spreadsheet` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | Macros nunca são executadas. Pode perder fórmulas (exporta valores), gráficos, estilos e múltiplas abas. |
| `XLSX` | `PDF` | `spreadsheet` | Nenhuma (offline) | libreoffice | `approximate_reconstruction` | Implementado e validado | Macros nunca são executadas. Exporta os dados tabulares selecionados para tabela em PDF. |
| `XLSX` | `TSV` | `spreadsheet` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | Macros nunca são executadas. Pode perder fórmulas (exporta valores), gráficos, estilos e múltiplas abas. |
| `ASS` | `ASS` | `subtitle` | Nenhuma (offline) | — | `lossless` | Implementado e validado | — |
| `ASS` | `SRT` | `subtitle` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | Estilos avançados ASS/SSA podem ser simplificados ao converter para SRT/VTT. |
| `ASS` | `SSA` | `subtitle` | Nenhuma (offline) | — | `lossless` | Implementado e validado | — |
| `ASS` | `VTT` | `subtitle` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | Estilos avançados ASS/SSA podem ser simplificados ao converter para SRT/VTT. |
| `SRT` | `ASS` | `subtitle` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | — |
| `SRT` | `SRT` | `subtitle` | Nenhuma (offline) | — | `lossless` | Implementado e validado | — |
| `SRT` | `SSA` | `subtitle` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | — |
| `SRT` | `VTT` | `subtitle` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | — |
| `SSA` | `ASS` | `subtitle` | Nenhuma (offline) | — | `lossless` | Implementado e validado | — |
| `SSA` | `SRT` | `subtitle` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | Estilos avançados ASS/SSA podem ser simplificados ao converter para SRT/VTT. |
| `SSA` | `SSA` | `subtitle` | Nenhuma (offline) | — | `lossless` | Implementado e validado | — |
| `SSA` | `VTT` | `subtitle` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | Estilos avançados ASS/SSA podem ser simplificados ao converter para SRT/VTT. |
| `VTT` | `ASS` | `subtitle` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | — |
| `VTT` | `SRT` | `subtitle` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | — |
| `VTT` | `SSA` | `subtitle` | Nenhuma (offline) | — | `lossy_or_reencode` | Implementado e validado | — |
| `VTT` | `VTT` | `subtitle` | Nenhuma (offline) | — | `lossless` | Implementado e validado | — |
