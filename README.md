<p align="right">
  <strong>Português (Brasil)</strong> · <a href="README.en.md">English</a>
</p>

<p align="center">
  <img src="assets/logo.svg" alt="Logotipo oficial do MediaForge" width="96" height="96">
</p>

<h1 align="center">MediaForge</h1>

<p align="center">
  <strong>MediaForge — Simples para quem precisa. Poderoso para quem deseja.</strong><br>
  Conversor universal de arquivos, ferramentas multimídia e PDF, e gerenciador de downloads local para Windows.
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/static/v1?label=Licen%C3%A7a&message=MIT&color=2563EB&style=flat-square" alt="Licença MIT"></a>
  <a href="CHANGELOG.md"><img src="https://img.shields.io/static/v1?label=Vers%C3%A3o&message=1.0.0-rc.2&color=F97316&style=flat-square" alt="Versão 1.0.0-rc.2"></a>
  <a href="#instalação-e-uso"><img src="https://img.shields.io/static/v1?label=Plataforma&message=Windows%2010%2F11%20x64&color=0F172A&style=flat-square" alt="Windows 10/11 x64"></a>
  <a href="#documentação-técnica"><img src="https://img.shields.io/static/v1?label=Linguagem&message=Python%203.12%2B%20%C2%B7%20PySide6&color=1D4ED8&style=flat-square" alt="Python 3.12+ e PySide6"></a>
  <a href="https://github.com/filipedepaulasilva/MediaForge/actions/workflows/ci.yml"><img src="https://github.com/filipedepaulasilva/MediaForge/actions/workflows/ci.yml/badge.svg?branch=main" alt="Status do CI"></a>
</p>

<p align="center">
  <img src="assets/banner.png" alt="MediaForge — Interface Dupla: Modo Simples e Modo Avançado" width="100%">
</p>

> [!NOTE]
> **Release Candidate `v1.0.0-rc.2`**: versão em fase final de homologação manual. Os instaladores oficiais e pacotes portáteis serão publicados na aba Releases após a validação final e promoção para a versão `1.0.0` estável.

## Índice

- [Sobre o MediaForge](#sobre-o-mediaforge)
- [Duas Interfaces para Cada Necessidade](#duas-interfaces-para-cada-necessidade)
  - [Modo Simples](#modo-simples)
  - [Modo Avançado](#modo-avançado)
- [Funcionalidades](#funcionalidades)
- [Instalação e Uso](#instalação-e-uso)
- [Qualidade e Segurança](#qualidade-e-segurança)
- [Documentação Técnica](#documentação-técnica)

---

## Sobre o MediaForge

O **MediaForge** é um aplicativo desktop **gratuito e open source** para **Windows 10 e Windows 11 (64 bits)** que reúne conversão universal de arquivos, ferramentas práticas de PDF, imagens, vídeos, áudios e arquivos compactados, além de um gerenciador local de downloads para mídias autorizadas.

Ele foi pensado para substituir sites cheios de anúncios, limites artificiais e envio de arquivos pessoais para servidores desconhecidos:

- **Gratuito para todos**: código aberto sob licença MIT, sem versões pagas escondidas.
- **Sem anúncios, sem assinaturas e sem contas obrigatórias**: abra o programa e use imediatamente.
- **Sem telemetria**: nenhuma coleta de dados de uso, rastreamento ou envio de informações em segundo plano.
- **Processamento 100% local e privado**: seus vídeos, fotos, documentos e PDFs nunca saem do seu computador.
- **Preservação garantida dos arquivos originais**: o MediaForge **nunca** altera ou exclui automaticamente seus arquivos de origem. Toda operação grava primeiro em arquivo temporário isolado (`.mediaforge.tmp`), valida o resultado antes de salvar no destino e evita sobrescritas criando nomes numerados (`arquivo (1).ext`).
- **Conversão em lote**: converta vários arquivos ou pastas inteiras de uma só vez com fila organizada e cancelamento seguro.
- **Aceleração por hardware**: suporte a **NVIDIA NVENC**, **Intel Quick Sync (QSV)** e **AMD AMF**, ativado somente após teste real de codificação no equipamento, com retorno automático para CPU em caso de incompatibilidade.
- **Duas interfaces na `v1.0.0-rc.2`**: **Modo Simples** (padrão para o dia a dia) e **Modo Avançado** (controle técnico completo), operando sobre a mesma base e alternáveis em tempo real.

---

## Duas Interfaces para Cada Necessidade

Na `v1.0.0-rc.2`, o MediaForge oferece duas formas de uso integradas ao mesmo aplicativo. Você pode alternar entre **Modo Simples** e **Modo Avançado** a qualquer momento usando o seletor no canto superior direito ou o atalho **`Ctrl+M`** — **sem reiniciar o programa e sem interromper operações em andamento**. Arquivos selecionados, links analisados, fila ativa, tema e histórico permanecem preservados na troca.

### Modo Simples

O **Modo Simples** é a experiência padrão da `v1.0.0-rc.2`, criada para qualquer pessoa converter arquivos ou baixar mídias sem precisar entender termos técnicos.

- **Conversão em três passos**: arraste seus arquivos, escolha o formato desejado (como MP4, MP3, JPG ou PDF) e clique em **Converter agora**.
- **Download autorizado de vídeos e áudios**: cole um link autorizado (como YouTube), escolha **Vídeo MP4** ou **Áudio MP3** (incluindo playlists) e clique em **Baixar agora**.
- **Configurações automáticas**: ajustes técnicos ficam resolvidos nos bastidores, oferecendo apenas escolhas compreensíveis quando necessário (como qualidade *Alta*, *Equilibrada* ou *Arquivo menor*).
- **Interface minimalista**: tela inicial limpa (*"O que você quer fazer?"*) com suporte a tema claro, escuro ou automático do Windows.
- **Facilidade de utilização**: avisos diretos em linguagem clara e painel de conclusão com **Abrir arquivo**, **Abrir pasta** e **Fazer outra operação**.
- **Ferramentas adicionais**: acesso rápido em **Mais ferramentas** com 27 ações prontas (juntar/dividir/comprimir PDF, redimensionar imagem, cortar vídeo/áudio, extrair compactados e mais).

| Tela Inicial — Tema Escuro | Tela Inicial — Tema Claro |
| :---: | :---: |
| ![Tela inicial do Modo Simples no tema escuro](assets/screenshots/simple/home_dark.png) | ![Tela inicial do Modo Simples no tema claro](assets/screenshots/simple/home_light.png) |

| Conversor em 3 Passos | Downloader de Vídeos e Áudios |
| :---: | :---: |
| ![Conversor do Modo Simples com arquivos carregados](assets/screenshots/simple/converter_with_files.png) | ![Downloader do Modo Simples](assets/screenshots/simple/downloader.png) |

| Mais Ferramentas (27 ações prontas) | Operação Concluída com Segurança |
| :---: | :---: |
| ![Tela Mais Ferramentas do Modo Simples](assets/screenshots/simple/more_tools.png) | ![Conclusão de operação preservando o arquivo original](assets/screenshots/simple/operation_completed.png) |

### Modo Avançado

O **Modo Avançado** destina-se a usuários que precisam ajustar cada detalhe da conversão, do download ou do diagnóstico do ambiente.

- **Configuração de codecs**: selecione apenas codecs realmente validados no seu sistema (H.264, HEVC, AV1, VP9, entre outros).
- **Bitrate, CRF e áudio detalhado**: ajuste qualidade de vídeo (CRF), taxa de bits, taxa de amostragem (*sample rate*) e canais de áudio.
- **Resolução e FPS**: redimensione sem ampliação artificial (*upscaling*), configure taxa de quadros e ative remux sem recodificação quando compatível.
- **Aceleração por GPU**: escolha entre detecção automática, NVIDIA NVENC, Intel QSV, AMD AMF ou CPU, com fallback automático.
- **Presets**: utilize perfis prontos (como MP4 compatível, Vídeo WhatsApp, MP3 192 kbps, WebP otimizada) ou crie e salve presets personalizados.
- **Diagnósticos**: central de **Diagnóstico Avançado** exibindo versões, dependências detectadas, encoders validados, teste real de GPU/CPU, logs recentes e exportação sanitizada sem dados pessoais.
- **Ferramentas avançadas**: módulos dedicados para Compressor, Ferramentas PDF completas (16 ações + OCR), Imagens, Multimídia, Arquivos Compactados e seleção de stream específico (`format_id`) no Downloader.

| Painel Inicial — Modo Avançado | Conversor Universal (Parâmetros Técnicos) |
| :---: | :---: |
| ![Painel inicial do Modo Avançado](assets/screenshots/advanced/home_dark.png) | ![Conversor Avançado com codecs, CRF, FPS, bitrate e GPU](assets/screenshots/advanced/converter_params.png) |

| Downloader Avançado | Diagnóstico Avançado |
| :---: | :---: |
| ![Downloader Avançado com controle de streams e legendas](assets/screenshots/advanced/downloader.png) | ![Central de Diagnóstico Avançado](assets/screenshots/advanced/diagnostics.png) |

---

## Funcionalidades

### Por categoria

- **Conversão de vídeos**: converta entre MP4, MKV, AVI, MOV, WEBM, WMV, FLV, MPEG, MPG, M4V, TS, MTS, M2TS, 3GP e OGV, com remux sem perda quando compatível, ajuste de resolução, FPS, rotação, corte temporal e extração de áudio.
- **Conversão de áudios**: converta entre MP3, WAV, FLAC, AAC, M4A, OGG, OPUS, WMA, AIFF e AC3 (além de leitura AMR), com extração de áudio de vídeos, normalização EBU R128, ganho dB, corte, fade e junção de faixas mesmo com taxas diferentes.
- **Conversão de imagens**: suporte a JPG, JPEG, PNG, WEBP, AVIF, HEIC, HEIF, BMP, TIFF, GIF, ICO, TGA, PPM, rasterização de SVG e leitura composta de PSD; inclui redimensionamento, recorte, rotação, escala de cinza, remoção/correção de EXIF, criação de ícones `.ico`, extração de quadros de GIF e Imagens → PDF.
- **Conversão de documentos**: converta entre PDF, DOCX, ODT, RTF, TXT, HTML e Markdown offline; formatos legados `.doc` e conversões visuais mais fiéis contam com suporte opcional via LibreOffice ou Pandoc. Macros nunca são executadas.
- **Planilhas e apresentações**: converta XLSX, CSV, TSV, ODS, JSON e PPTX/ODP para PDF, texto ou imagens (PNG/JPG), com proteção contra *CSV Formula Injection*; formatos legados `.xls`/`.ppt` e `PPTX ↔ ODP` utilizam LibreOffice opcional.
- **Downloader**: análise de formatos e qualidades reais disponíveis via `yt-dlp` + `yt-dlp-ejs` + Deno/Node, modo vídeo MP4 compatível ou somente áudio, playlists com seleção individual, legendas, miniaturas, limite de velocidade e cancelamento sem arquivos órfãos.
- **Ferramentas PDF**: juntar, dividir, extrair, reordenar, remover e rotacionar páginas, PDF → imagens, imagens → PDF, extrair texto, comprimir, marca-d'água, numeração de páginas, edição de propriedades e proteção AES-256.
- **OCR**: reconhecimento de texto em PDFs digitalizados em português (`por`) e inglês (`eng`) utilizando Tesseract OCR (componente opcional).
- **Compressão**: redução prática de tamanho para vídeos, áudios, imagens e arquivos PDF diretamente no módulo Compressor ou no Modo Simples.
- **Arquivos compactados**: criar, listar, verificar integridade e extrair ZIP (inclusive AES), 7Z (com senha), TAR, GZ, BZ2 e XZ; extração de RAR via 7-Zip opcional. Proteção nativa contra Zip Slip, Path Traversal, symlinks maliciosos e *archive bombs*.
- **E-books**: criação e leitura nativa de EPUB (TXT/MD/HTML → EPUB e EPUB → TXT/HTML/PDF); formatos MOBI, AZW3 e FB2 via Calibre CLI opcional, sem remoção de DRM.
- **Legendas**: conversão entre SRT, VTT, ASS e SSA, ajuste de sincronização temporal, correção de codificação, extração e incorporação em vídeos.

### Tabela resumida de formatos e nível de validação

O MediaForge diferencia de forma transparente o que já funciona nativamente, o que tem reconstrução aproximada/validação parcial e o que depende de componentes opcionais instalados pelo usuário:

| Categoria | Validados (offline / nativos) | Parcialmente validadas (aproximadas ou raras) | Dependentes de componentes opcionais |
| :--- | :--- | :--- | :--- |
| **Vídeos** | MP4, MKV, AVI, MOV, WEBM, WMV, FLV, MPEG, MPG, M4V, TS, 3GP, OGV (FFmpeg LGPL + GPU/CPU) | Entradas raras de transporte (`MTS`, `M2TS`) sem fixture proprietária completa | — |
| **Áudios** | MP3, WAV, FLAC, AAC, M4A, OGG, OPUS, WMA, AIFF, AC3 e extração de vídeo | Leitura de `AMR` (conforme decoder disponível no build) | — |
| **Imagens** | JPG, JPEG, PNG, WEBP, AVIF, HEIC, HEIF, BMP, TIFF, GIF, ICO, TGA, PPM, SVG → raster, Imagens → PDF | Leitura composta de `PSD` (sem edição de camadas) | ImageMagick (fallback opcional especializado) |
| **Documentos** | TXT ↔ DOCX/PDF/HTML/MD, DOCX → PDF/TXT/HTML/MD, MD ↔ HTML/PDF/DOCX/TXT, PDF/ODT/RTF/HTML → TXT | PDF → DOCX (reconstrução textual aproximada), ODT/RTF/HTML → DOCX/PDF sem LibreOffice | `DOC` → DOCX/PDF/TXT (LibreOffice); conversões visuais avançadas (LibreOffice / Pandoc) |
| **Planilhas e apresentações** | XLSX ↔ CSV/TSV/JSON/PDF, ODS → XLSX/CSV/TSV/JSON/PDF, PPTX/ODP → PDF/PNG/JPG/TXT | PPTX/ODP → PDF/imagens no modo nativo (sem animações/layout complexo) | `XLS` → XLSX/CSV/PDF, `PPT` → PPTX/PDF, `PPTX ↔ ODP` (LibreOffice) |
| **PDF e OCR** | 15 ações nativas de PDF (juntar, dividir, comprimir, proteger AES-256, marca-d'água, páginas, texto, imagens) | Compressão varia conforme a estrutura interna do PDF | OCR em PDFs digitalizados (Tesseract OCR) |
| **Compactados** | ZIP (AES), 7Z, TAR, GZ, BZ2, XZ (criação, extração e reempacotamento seguro) | — | Extração de `RAR` (7-Zip CLI; criação de RAR indisponível) |
| **E-books** | EPUB nativo (TXT/MD/HTML ↔ EPUB, EPUB → PDF/HTML/TXT) | EPUB → PDF nativo (reconstrução textual dos capítulos) | `MOBI`, `AZW3` e `FB2` (Calibre CLI, sem remoção de DRM) |
| **Legendas** | SRT, VTT, ASS, SSA (conversão, sincronização, encoding, extração e incorporação) | Simplificação de estilos ao converter ASS/SSA → SRT/VTT | — |
| **Downloader** | `yt-dlp` + `yt-dlp-ejs` + Deno validados em ambiente local controlado (MP4 compatível, áudio, playlists, staging atômico) | Teste ao vivo no YouTube público pendente da homologação manual | Node.js ≥ 20 (alternativa opcional ao Deno) |

**Explicitamente não suportado**: vetorização de imagem raster para SVG, criação de arquivos RAR, edição de camadas proprietárias PSD, remoção de DRM e quebra de senhas. Consulte a matriz completa em [docs/FORMAT_COMPATIBILITY.md](docs/FORMAT_COMPATIBILITY.md) e a lista de ferramentas em [docs/DEPENDENCIES.md](docs/DEPENDENCIES.md).

> **Aviso de uso responsável**: o **MediaForge Downloader** destina-se exclusivamente a conteúdos de sua própria titularidade, de domínio público ou cujo download seja expressamente autorizado pelos detentores de direitos e pelos termos da plataforma. O MediaForge não remove DRM, não contorna paywalls e não acessa cookies ou senhas de navegadores.

---

## Instalação e Uso

> [!IMPORTANT]
> **Releases oficiais ainda não publicadas**: a `v1.0.0-rc.2` encontra-se em homologação final. Os instaladores oficiais e pacotes portáteis serão disponibilizados na página de Releases do repositório assim que a homologação for concluída. Até lá, usuários avançados e contribuidores podem executar ou compilar o aplicativo pelo código-fonte (veja [Documentação Técnica](#documentação-técnica)).

### Requisitos mínimos

- **Sistema operacional**: Windows 10 ou Windows 11 (64 bits / x64).
- **Permissões**: **não exige conta de administrador** para instalar (instalação por usuário) nem para usar a versão portátil.
- **Armazenamento**: cerca de 500 MB livres para o aplicativo e motores essenciais embutidos (FFmpeg LGPL e Deno), além do espaço para seus arquivos.
- **Internet**: opcional — necessária apenas ao utilizar o Downloader. Todas as conversões e ferramentas locais funcionam offline.

### Modalidades de distribuição (após a publicação das releases)

1. **Instalador Windows (`MediaForge-v<versao>-windows-x64-setup.exe`) — recomendado para a maioria das pessoas**
   - Baixe o instalador oficial e o arquivo `SHA256SUMS.txt` quando a release for publicada.
   - Confira o hash SHA-256 antes de executar.
   - Execute o instalador e siga os passos na tela: ele instala na pasta do seu usuário, cria atalho no Menu Iniciar e inclui desinstalador sem apagar seus arquivos pessoais.
2. **Versão Portátil (`MediaForge-v<versao>-windows-x64-portable.zip`) — sem instalação**
   - Extraia o arquivo `.zip` em qualquer pasta gravável ou pendrive.
   - Abra `MediaForge.exe`. O arquivo `portable.marker` mantém configurações, histórico e cache contidos dentro da própria pasta.

### Como começar a usar

1. Abra o **MediaForge** — na primeira abertura, o **Modo Simples** é carregado automaticamente.
2. Escolha **Converter arquivos** ou **Baixar vídeos e áudios** (ou clique em **Mais ferramentas** para tarefas como juntar PDFs ou reduzir o tamanho de vídeos e imagens).
3. Arraste seus arquivos (ou cole um link autorizado), escolha o formato desejado e clique em **Converter agora** ou **Baixar agora**. Ao final, utilize **Abrir arquivo** ou **Abrir pasta**.
4. Sempre que quiser ajustes detalhados de codec, bitrate, GPU ou diagnóstico, pressione **`Ctrl+M`** ou clique em **Modo Avançado** no canto superior direito.

### Aviso sobre o Windows SmartScreen

Por ser um projeto gratuito e open source sem certificado comercial pago (Authenticode), o Windows pode exibir na primeira execução o aviso *"O Windows protegeu o computador"* (Microsoft Defender SmartScreen). Antes de clicar em **Mais informações → Executar assim mesmo**, verifique sempre a integridade do arquivo baixado comparando o hash SHA-256 com o `SHA256SUMS.txt` oficial da release.

### Como verificar a integridade SHA-256 no Windows

Abra o PowerShell na pasta onde o arquivo foi salvo e execute:

```powershell
Get-FileHash .\MediaForge-v<versao>-windows-x64-setup.exe -Algorithm SHA256
```

Compare o código exibido em `Hash` com o valor listado no arquivo oficial `SHA256SUMS.txt` da respectiva release. Os valores devem ser idênticos.

---

## Qualidade e Segurança

Os resultados abaixo refletem as medições reais executadas nos marcos **M10, M11 e M12** para a **`v1.0.0-rc.2`** (detalhes em [reports/M12_FINAL_VALIDATION.md](reports/M12_FINAL_VALIDATION.md), [reports/TEST_REPORT.md](reports/TEST_REPORT.md) e [reports/SECURITY_REPORT.md](reports/SECURITY_REPORT.md)):

| Indicador (`v1.0.0-rc.2`) | Resultado real | Observação |
| :--- | :--- | :--- |
| **Testes principais** | **149 aprovados** (`0` falhas, `0` ignorados) | Unitários (19), integração real (52), segurança (67) e GUI/Interface Dupla (11) |
| **Testes E2E empacotados** | **3 aprovados** (`0` falhas, `0` ignorados) | Conversões reais dentro de `MediaForge.exe`, portátil ZIP e validação do instalador |
| **Cobertura global de código** | **86,24%** | Linhas e branches em `src/mediaforge/` (meta ≥ 85%) |
| **Cobertura do pacote de segurança** | **93,87%** | Módulos em `src/mediaforge/security/` (meta ≥ 90%) |
| **Análise estática e CVEs** | `ruff`: 0 · `mypy`: 0 · `bandit`: 0 · `pip-audit`: 0 | 101 arquivos tipados, 16.770 linhas auditadas, 0 processos órfãos |
| **Matriz de compatibilidade** | **799 regras registradas** | **688** validadas · **77** parcialmente validadas · **34** dependentes de componentes opcionais |

> [!NOTE]
> **Transparência sobre métricas**: o total de **799 regras** contabiliza as combinações origem → destino catalogadas e classificadas na matriz central (`format_registry.py`), e **não** significa que todas as 799 combinações isoladas tenham sido executadas individualmente com arquivos proprietários de terceiros. Da mesma forma, a cobertura de código (86,24%) mede linhas e desvios exercitados pelos testes automatizados e não substitui testes com binários externos opcionais.

### Proteções de segurança ativas nos dois modos

- Originais preservados com escrita temporária `.mediaforge.tmp`, validação independente e movimentação atômica.
- Bloqueio de executáveis disfarçados (33 assinaturas de *magic bytes*), Zip Slip, Path Traversal, symlinks maliciosos, *archive bombs* e *CSV Formula Injection*.
- Execução segura de subprocessos sem `shell=True`, limpeza completa de processos filhos e redação automática de dados sensíveis nos logs e diagnósticos exportados.
- Proteção contra SSRF no Downloader (bloqueando protocolos inseguros, endereços locais/privados, multicast e IPv4-mapped IPv6) e abertura segura pós-operação (`open_file_safely`), que nunca executa arquivos `.exe`, `.bat`, `.ps1`, `.cmd` ou `.msi` diretamente.

### Limitações conhecidas e testes pendentes de homologação

- **Instalação interativa em Windows limpo**: o instalador Inno Setup foi gerado e validado quanto ao executável e SHA-256, mas o fluxo interativo completo em uma máquina Windows 10/11 limpa aguarda a homologação manual.
- **Download ao vivo no YouTube público**: os testes automatizados validam `yt-dlp` + `yt-dlp-ejs` + Deno contra servidor HTTP local controlado; o teste ao vivo com mídia pública autorizada faz parte do [guia de homologação](homologacao/GUIA_DE_TESTES.md).
- **Componentes opcionais externos**: LibreOffice, Pandoc, Tesseract, Calibre, ImageMagick e 7-Zip foram validados quanto à detecção, avisos contextuais e degradação graciosa (sem execução com binários reais instalados no ambiente de build).
- **Verificação dos workflows remotos no GitHub Actions**: conferência visual pendente na aba Actions do repositório.
- **Limitações técnicas conhecidas**: PDF → DOCX é reconstrução textual aproximada (PDFs digitalizados exigem Tesseract OCR); em builds LGPL de FFmpeg sem GPU compatível, HEVC por CPU pode ficar indisponível caso o encoder falhe no teste real (com seleção automática de H.264/AV1/VP9); os binários abertos ainda não possuem assinatura digital Authenticode comercial.

---

## Documentação Técnica

Esta seção reúne informações direcionadas a desenvolvedores, empacotadores e revisores de código.

### Tecnologias utilizadas

- **Linguagem e interface**: Python 3.12+ (validado em CPython 3.14.7 x64) e PySide6 (Qt 6).
- **Multimídia e downloads**: FFmpeg e FFprobe (`win64-lgpl-shared`), `yt-dlp`, `yt-dlp-ejs` e Deno (runtime JS).
- **Imagens, documentos, PDF, legendas e arquivos**: Pillow, `pillow-heif`, `QtSvg`, `pypdf`, `pypdfium2`, ReportLab, `python-docx`, `openpyxl`, `python-pptx`, `pysubs2`, `pyzipper`, `py7zr` e SQLite em modo WAL.
- **Qualidade e segurança**: `pytest`, `pytest-qt`, `pytest-cov`, `ruff`, `mypy`, `bandit` e `pip-audit`.

### Arquitetura

O MediaForge separa estritamente a interface gráfica (`ui/`) dos motores de conversão/download (`engines/`, `downloader/`), da camada de segurança (`security/`) e do armazenamento (`storage/`). O **Modo Simples** e o **Modo Avançado** compartilham uma **única infraestrutura**: mesma instância de `AppContext`, mesmos motores, mesmo `TaskManager`, mesma fila (`TaskQueuePanel`), mesmo banco SQLite e a mesma fonte única de verdade em `src/mediaforge/core/format_registry.py`. A coordenação de estado entre modos ocorre via `InterfaceModeManager` (`~12,16 ms` por alternância em benchmark). Consulte a visão completa de camadas em [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

### Instalação pelo código-fonte

Pré-requisitos: Windows 10/11 x64, Python 3.12+, Git e [`uv`](https://docs.astral.sh/uv/).

```powershell
# 1. Clonar o repositório e instalar dependências reproduzíveis
git clone https://github.com/filipedepaulasilva/MediaForge.git
cd MediaForge
uv sync --extra dev

# 2. Obter localmente FFmpeg LGPL-shared e Deno oficiais em .tools/ (verificados por SHA-256)
.venv\Scripts\python.exe scripts\bootstrap_dev_tools.py

# 3. Executar o aplicativo
.venv\Scripts\python.exe -m mediaforge
```

### Compilação e empacotamento

```powershell
# Gera dist/MediaForge (--onedir), versão portátil ZIP, instalador Inno Setup (se ISCC disponível) e SHA256SUMS.txt
.venv\Scripts\python.exe scripts\build_release.py
```

Mais detalhes sobre substituição de bibliotecas LGPL e empacotamento em [docs/BUILD.md](docs/BUILD.md).

### Execução dos testes e verificações

```powershell
# Qualidade, tipagem estática e auditoria de segurança
.venv\Scripts\ruff.exe check src tests scripts
.venv\Scripts\mypy.exe src
.venv\Scripts\bandit.exe -c pyproject.toml -r src
.venv\Scripts\pip-audit.exe --desc off

# Suíte principal (unitários, integração, segurança e GUI) com cobertura
.venv\Scripts\pytest.exe --ignore=tests/e2e --cov=mediaforge --cov-report=term-missing

# Testes E2E nos artefatos empacotados
.venv\Scripts\pytest.exe tests/e2e/test_packaged_app.py -v
```

### Como contribuir

Contribuições, relatos de falhas e melhorias de documentação são bem-vindos. Leia antes [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) e [SECURITY.md](SECURITY.md).

### Licenciamento e avisos de terceiros

- **Código-fonte do MediaForge**: [MIT License](LICENSE).
- **Conformidade LGPL e redistribuição**: o empacotamento utiliza obrigatoriamente **PyInstaller `--onedir`** mantendo DLLs substituíveis para conformidade com `PySide6` (`LGPL-3.0-only`) e `py7zr` (`LGPL-2.1-or-later`), sem dependências GPL/AGPL no bundle Python (`45` pacotes de runtime e `50` de desenvolvimento). O pacote inclui exclusivamente **FFmpeg `win64-lgpl-shared`** (com OpenH264 sob `BSD-2-Clause`) e **Deno (`MIT`)**.
- **Avisos completos e SBOM**: consulte [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), a pasta [licenses/](licenses/), [reports/LICENSE_REPORT.md](reports/LICENSE_REPORT.md) e [reports/sbom-cyclonedx.json](reports/sbom-cyclonedx.json).

### Documentação complementar

| Documento | Conteúdo |
| :--- | :--- |
| [docs/USER_GUIDE.md](docs/USER_GUIDE.md) | Guia prático de uso do MediaForge |
| [docs/FORMAT_COMPATIBILITY.md](docs/FORMAT_COMPATIBILITY.md) | Matriz completa das 799 regras de compatibilidade |
| [docs/DEPENDENCIES.md](docs/DEPENDENCIES.md) | Ferramentas essenciais e componentes opcionais |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Arquitetura de módulos e infraestrutura única |
| [docs/SECURITY_ARCHITECTURE.md](docs/SECURITY_ARCHITECTURE.md) | Modelo de ameaças e controles de segurança |
| [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) · [docs/TESTING.md](docs/TESTING.md) · [docs/BUILD.md](docs/BUILD.md) | Guias de desenvolvimento, testes e empacotamento |
| [CHANGELOG.md](CHANGELOG.md) · [ROADMAP.md](ROADMAP.md) | Histórico de mudanças e planejamento |
| [reports/M10_RELEASE_READINESS.md](reports/M10_RELEASE_READINESS.md) · [reports/M11_DUAL_INTERFACE_REPORT.md](reports/M11_DUAL_INTERFACE_REPORT.md) · [reports/M12_FINAL_VALIDATION.md](reports/M12_FINAL_VALIDATION.md) | Relatórios técnicos dos marcos M10, M11 e M12 |
| [reports/FINAL_AUDIT.md](reports/FINAL_AUDIT.md) · [homologacao/GUIA_DE_TESTES.md](homologacao/GUIA_DE_TESTES.md) | Auditoria final e kit de homologação da `v1.0.0-rc.2` |
