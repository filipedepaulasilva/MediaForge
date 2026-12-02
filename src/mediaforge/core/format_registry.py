"""Registro central e matriz de compatibilidade de formatos do MediaForge.

Este modulo e a UNICA fonte de verdade para:
- Formatos reconhecidos por categoria
- Regras de conversao origem -> destino realmente suportadas
- Motor e dependencias obrigatorias/opcionais de cada conversao
- Avisos de perda de fidelidade ou reconstrucao aproximada
- Geracao sincronizada da matriz `docs/FORMAT_COMPATIBILITY.md`
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class FormatCategory(StrEnum):
    """Categorias de formatos suportadas pelo MediaForge."""

    VIDEO = "video"
    AUDIO = "audio"
    IMAGE = "image"
    DOCUMENT = "document"
    SPREADSHEET = "spreadsheet"
    PRESENTATION = "presentation"
    EBOOK = "ebook"
    SUBTITLE = "subtitle"
    ARCHIVE = "archive"


class ConversionFidelity(StrEnum):
    """Classificacao transparente de fidelidade da conversao."""

    LOSSLESS_REMUX = "lossless_remux"
    LOSSLESS = "lossless"
    LOSSY_OR_REENCODE = "lossy_or_reencode"
    APPROXIMATE_RECONSTRUCTION = "approximate_reconstruction"
    EXTRACT_ONLY = "extract_only"


class SupportStatus(StrEnum):
    """Estado de implementacao e validacao da regra na matriz."""

    IMPLEMENTED_VALIDATED = "Implementado e validado"
    IMPLEMENTED_PARTIAL = "Implementado com validação parcial"
    EXPERIMENTAL = "Experimental"
    OPTIONAL_DEPENDENCY = "Dependente de ferramenta opcional"
    INCOMPATIBLE = "Incompatível"
    UNAVAILABLE = "Indisponível"


# Formatos em que a escolha de qualidade (Alta / Equilibrada / Arquivo menor) faz sentido real
QUALITY_ADJUSTABLE_OUTPUTS: frozenset[str] = frozenset(
    {
        "mp4",
        "mkv",
        "avi",
        "mov",
        "webm",
        "wmv",
        "flv",
        "mpeg",
        "mpg",
        "m4v",
        "ts",
        "3gp",
        "ogv",
        "mp3",
        "aac",
        "m4a",
        "ogg",
        "opus",
        "wma",
        "ac3",
        "jpg",
        "jpeg",
        "webp",
        "avif",
        "heic",
        "heif",
    }
)

# Conversoes explicitamente documentadas como incompativeis ou indisponiveis por politica/tecnica
EXPLICIT_UNSUPPORTED_RULES: tuple[tuple[str, str, SupportStatus, str], ...] = (
    ("Imagens raster (PNG/JPG/WEBP/...)", "SVG", SupportStatus.UNAVAILABLE, "Vetorização automática de imagens raster não é suportada (apenas SVG → raster)."),
    ("Qualquer formato", "RAR", SupportStatus.UNAVAILABLE, "Criação de arquivos RAR é proprietária e indisponível; RAR suporta apenas extração via 7-Zip opcional."),
    ("E-books com DRM", "Qualquer formato", SupportStatus.UNAVAILABLE, "O MediaForge não remove DRM nem quebra proteções técnicas de direitos autorais."),
    ("PSD (Photoshop)", "PSD (camadas)", SupportStatus.UNAVAILABLE, "Apenas leitura composta de PSD; edição/escrita de camadas proprietárias não é suportada."),
    ("Vídeo / Áudio", "Documentos / Planilhas", SupportStatus.INCOMPATIBLE, "Categorias incompatíveis sem transcrição dedicada."),
    ("Documentos / Planilhas", "Vídeo / Áudio", SupportStatus.INCOMPATIBLE, "Categorias incompatíveis."),
)


@dataclass(frozen=True)
class FormatInfo:
    """Metadados de um formato de arquivo conhecido."""

    extension: str
    name: str
    category: FormatCategory
    can_read: bool = True
    can_write: bool = True
    notes: str = ""


@dataclass(frozen=True)
class ConversionRule:
    """Regra explicita de conversao entre dois formatos."""

    source: str
    target: str
    engine: str
    required_dependencies: tuple[str, ...] = ()
    optional_dependencies: tuple[str, ...] = ()
    fidelity: ConversionFidelity = ConversionFidelity.LOSSY_OR_REENCODE
    warning: str = ""
    status: SupportStatus = SupportStatus.IMPLEMENTED_PARTIAL


def normalize_ext(extension: str) -> str:
    """Normaliza extensao para minusculas sem ponto inicial (ex: '.MP4' -> 'mp4')."""
    ext = extension.strip().lower()
    while ext.startswith("."):
        ext = ext[1:]
    return ext


# Catalogo de formatos declarados por categoria
FORMATS: tuple[FormatInfo, ...] = (
    # 8.1 Videos
    FormatInfo("mp4", "MP4 Video", FormatCategory.VIDEO),
    FormatInfo("mkv", "Matroska Video", FormatCategory.VIDEO),
    FormatInfo("avi", "AVI Video", FormatCategory.VIDEO),
    FormatInfo("mov", "QuickTime Movie", FormatCategory.VIDEO),
    FormatInfo("webm", "WebM Video", FormatCategory.VIDEO),
    FormatInfo("wmv", "Windows Media Video", FormatCategory.VIDEO),
    FormatInfo("flv", "Flash Video", FormatCategory.VIDEO),
    FormatInfo("mpeg", "MPEG Video", FormatCategory.VIDEO),
    FormatInfo("mpg", "MPG Video", FormatCategory.VIDEO),
    FormatInfo("m4v", "M4V Video", FormatCategory.VIDEO),
    FormatInfo("ts", "MPEG Transport Stream", FormatCategory.VIDEO),
    FormatInfo("mts", "AVCHD Transport Stream", FormatCategory.VIDEO, can_write=False, notes="Entrada suportada; saida recomendada: MP4/MKV/TS."),
    FormatInfo("m2ts", "Blu-ray Transport Stream", FormatCategory.VIDEO, can_write=False, notes="Entrada suportada; saida recomendada: MP4/MKV/TS."),
    FormatInfo("3gp", "3GPP Mobile Video", FormatCategory.VIDEO),
    FormatInfo("ogv", "Ogg Video", FormatCategory.VIDEO),
    # 8.2 Audios
    FormatInfo("mp3", "MP3 Audio", FormatCategory.AUDIO),
    FormatInfo("wav", "WAV PCM Audio", FormatCategory.AUDIO),
    FormatInfo("flac", "FLAC Lossless Audio", FormatCategory.AUDIO),
    FormatInfo("aac", "AAC Audio", FormatCategory.AUDIO),
    FormatInfo("m4a", "M4A Audio", FormatCategory.AUDIO),
    FormatInfo("ogg", "Ogg Vorbis Audio", FormatCategory.AUDIO),
    FormatInfo("opus", "Opus Audio", FormatCategory.AUDIO),
    FormatInfo("wma", "Windows Media Audio", FormatCategory.AUDIO),
    FormatInfo("aiff", "AIFF Audio", FormatCategory.AUDIO),
    FormatInfo("ac3", "Dolby AC-3 Audio", FormatCategory.AUDIO),
    FormatInfo("amr", "AMR Audio", FormatCategory.AUDIO, can_write=False, notes="Depende do suporte a libopencore_amrnb/wb no FFmpeg."),
    # 8.3 Imagens
    FormatInfo("jpg", "JPEG Image", FormatCategory.IMAGE),
    FormatInfo("jpeg", "JPEG Image", FormatCategory.IMAGE),
    FormatInfo("png", "PNG Image", FormatCategory.IMAGE),
    FormatInfo("webp", "WebP Image", FormatCategory.IMAGE),
    FormatInfo("avif", "AVIF Image", FormatCategory.IMAGE),
    FormatInfo("heic", "HEIC Image", FormatCategory.IMAGE),
    FormatInfo("heif", "HEIF Image", FormatCategory.IMAGE),
    FormatInfo("bmp", "Bitmap Image", FormatCategory.IMAGE),
    FormatInfo("tiff", "TIFF Image", FormatCategory.IMAGE),
    FormatInfo("gif", "GIF Image", FormatCategory.IMAGE),
    FormatInfo("ico", "Windows Icon", FormatCategory.IMAGE),
    FormatInfo("svg", "Scalable Vector Graphics", FormatCategory.IMAGE, can_write=False, notes="Apenas entrada para rasterizacao (nao vetoriza raster)."),
    FormatInfo("psd", "Adobe Photoshop", FormatCategory.IMAGE, can_write=False, notes="Somente leitura basica da imagem composta."),
    FormatInfo("tga", "Truevision TGA", FormatCategory.IMAGE),
    FormatInfo("ppm", "Portable Pixmap", FormatCategory.IMAGE),
    # 8.4 Documentos
    FormatInfo("pdf", "PDF Document", FormatCategory.DOCUMENT),
    FormatInfo("docx", "Word Document (DOCX)", FormatCategory.DOCUMENT),
    FormatInfo("doc", "Word Legacy (DOC)", FormatCategory.DOCUMENT, can_write=False, notes="Requer LibreOffice para leitura/conversao."),
    FormatInfo("odt", "OpenDocument Text", FormatCategory.DOCUMENT),
    FormatInfo("rtf", "Rich Text Format", FormatCategory.DOCUMENT),
    FormatInfo("txt", "Plain Text", FormatCategory.DOCUMENT),
    FormatInfo("html", "HTML Document", FormatCategory.DOCUMENT),
    FormatInfo("md", "Markdown Document", FormatCategory.DOCUMENT),
    # 8.5 Planilhas
    FormatInfo("xlsx", "Excel Workbook (XLSX)", FormatCategory.SPREADSHEET),
    FormatInfo("xls", "Excel Legacy (XLS)", FormatCategory.SPREADSHEET, can_write=False, notes="Requer LibreOffice para leitura/conversao."),
    FormatInfo("csv", "Comma-Separated Values", FormatCategory.SPREADSHEET),
    FormatInfo("tsv", "Tab-Separated Values", FormatCategory.SPREADSHEET),
    FormatInfo("ods", "OpenDocument Spreadsheet", FormatCategory.SPREADSHEET),
    FormatInfo("json", "JSON Tabular Data", FormatCategory.SPREADSHEET),
    # 8.6 Apresentacoes
    FormatInfo("pptx", "PowerPoint Presentation", FormatCategory.PRESENTATION),
    FormatInfo("ppt", "PowerPoint Legacy (PPT)", FormatCategory.PRESENTATION, can_write=False, notes="Requer LibreOffice."),
    FormatInfo("odp", "OpenDocument Presentation", FormatCategory.PRESENTATION),
    # 8.7 E-books
    FormatInfo("epub", "EPUB E-book", FormatCategory.EBOOK),
    FormatInfo("mobi", "MOBI E-book", FormatCategory.EBOOK, notes="Requer Calibre CLI (ebook-convert); sem remocao de DRM."),
    FormatInfo("azw3", "AZW3 E-book", FormatCategory.EBOOK, notes="Requer Calibre CLI (ebook-convert); sem remocao de DRM."),
    FormatInfo("fb2", "FictionBook2 E-book", FormatCategory.EBOOK, notes="Requer Calibre CLI (ebook-convert)."),
    # 8.8 Legendas
    FormatInfo("srt", "SubRip Subtitle", FormatCategory.SUBTITLE),
    FormatInfo("vtt", "WebVTT Subtitle", FormatCategory.SUBTITLE),
    FormatInfo("ass", "Advanced SubStation Alpha", FormatCategory.SUBTITLE),
    FormatInfo("ssa", "SubStation Alpha", FormatCategory.SUBTITLE),
    # 10 Arquivos compactados
    FormatInfo("zip", "ZIP Archive", FormatCategory.ARCHIVE),
    FormatInfo("7z", "7-Zip Archive", FormatCategory.ARCHIVE),
    FormatInfo("tar", "TAR Archive", FormatCategory.ARCHIVE),
    FormatInfo("gz", "GZip / TAR.GZ Archive", FormatCategory.ARCHIVE),
    FormatInfo("bz2", "BZip2 / TAR.BZ2 Archive", FormatCategory.ARCHIVE),
    FormatInfo("xz", "XZ / TAR.XZ Archive", FormatCategory.ARCHIVE),
    FormatInfo("rar", "RAR Archive", FormatCategory.ARCHIVE, can_write=False, notes="Somente extracao quando 7-Zip estiver instalado; criacao RAR indisponivel."),
)

VIDEO_INPUTS = ("mp4", "mkv", "avi", "mov", "webm", "wmv", "flv", "mpeg", "mpg", "m4v", "ts", "mts", "m2ts", "3gp", "ogv")
VIDEO_OUTPUTS = ("mp4", "mkv", "avi", "mov", "webm", "wmv", "flv", "mpeg", "mpg", "m4v", "ts", "3gp", "ogv")
AUDIO_INPUTS = ("mp3", "wav", "flac", "aac", "m4a", "ogg", "opus", "wma", "aiff", "ac3", "amr")
AUDIO_OUTPUTS = ("mp3", "wav", "flac", "aac", "m4a", "ogg", "opus", "wma", "aiff", "ac3")
IMAGE_RASTER_INPUTS = ("jpg", "jpeg", "png", "webp", "avif", "heic", "heif", "bmp", "tiff", "gif", "ico", "psd", "tga", "ppm")
IMAGE_OUTPUTS = ("jpg", "jpeg", "png", "webp", "avif", "heic", "heif", "bmp", "tiff", "gif", "ico", "tga", "ppm", "pdf")
SUBTITLE_FORMATS = ("srt", "vtt", "ass", "ssa")


class FormatRegistry:
    """Registro central de formatos e regras de conversao."""

    def __init__(self) -> None:
        self._formats: dict[str, FormatInfo] = {fmt.extension: fmt for fmt in FORMATS}
        self._rules: dict[tuple[str, str], ConversionRule] = {}
        self._build_rules()

    def _add_rule(self, rule: ConversionRule) -> None:
        key = (normalize_ext(rule.source), normalize_ext(rule.target))
        self._rules[key] = rule

    def _build_rules(self) -> None:
        # 1. Video -> Video (via FFmpeg)
        for src in VIDEO_INPUTS:
            for dst in VIDEO_OUTPUTS:
                fidelity = (
                    ConversionFidelity.LOSSLESS_REMUX
                    if src == dst
                    else ConversionFidelity.LOSSY_OR_REENCODE
                )
                status = (
                    SupportStatus.IMPLEMENTED_PARTIAL
                    if src in {"mts", "m2ts"}
                    else SupportStatus.IMPLEMENTED_VALIDATED
                )
                self._add_rule(
                    ConversionRule(
                        source=src,
                        target=dst,
                        engine="video",
                        required_dependencies=("ffmpeg", "ffprobe"),
                        fidelity=fidelity,
                        warning=(
                            "Remux sem recodificação disponível quando os codecs forem compatíveis com o contêiner de destino."
                            if dst in {"mp4", "mkv", "mov", "ts"}
                            else "Pode exigir recodificação de vídeo/áudio conforme compatibilidade do contêiner."
                        ),
                        status=status,
                    )
                )

        # 2. Video -> Audio (extracao de audio via FFmpeg)
        for src in VIDEO_INPUTS:
            for dst in AUDIO_OUTPUTS:
                status = (
                    SupportStatus.IMPLEMENTED_PARTIAL
                    if src in {"mts", "m2ts"}
                    else SupportStatus.IMPLEMENTED_VALIDATED
                )
                self._add_rule(
                    ConversionRule(
                        source=src,
                        target=dst,
                        engine="audio",
                        required_dependencies=("ffmpeg", "ffprobe"),
                        fidelity=ConversionFidelity.LOSSY_OR_REENCODE,
                        warning="Extrai a faixa de áudio do vídeo; converter de formato com perdas para FLAC/WAV não restaura dados perdidos.",
                        status=status,
                    )
                )

        # 3. Audio -> Audio (via FFmpeg)
        for src in AUDIO_INPUTS:
            for dst in AUDIO_OUTPUTS:
                lossless_pair = src in {"wav", "flac", "aiff"} and dst in {"wav", "flac", "aiff"}
                status = (
                    SupportStatus.IMPLEMENTED_PARTIAL
                    if src == "amr"
                    else SupportStatus.IMPLEMENTED_VALIDATED
                )
                self._add_rule(
                    ConversionRule(
                        source=src,
                        target=dst,
                        engine="audio",
                        required_dependencies=("ffmpeg", "ffprobe"),
                        fidelity=(
                            ConversionFidelity.LOSSLESS
                            if lossless_pair
                            else ConversionFidelity.LOSSY_OR_REENCODE
                        ),
                        warning=(
                            ""
                            if lossless_pair
                            else "Recodificação com perdas ou a partir de fonte comprimida não restaura detalhes perdidos."
                        ),
                        status=status,
                    )
                )

        # 4. Imagens raster -> Imagens raster e PDF (Pillow + pillow-heif)
        for src in IMAGE_RASTER_INPUTS:
            for dst in IMAGE_OUTPUTS:
                warning = ""
                if dst in {"jpg", "jpeg", "bmp"} and src in {"png", "webp", "gif", "ico", "tiff", "avif", "heic", "heif", "psd"}:
                    warning = "O formato de destino não suporta transparência (canal alfa será achatado em fundo sólido)."
                elif src == "psd":
                    warning = "Leitura básica da imagem composta do PSD; camadas editáveis não são preservadas."
                status = (
                    SupportStatus.IMPLEMENTED_PARTIAL
                    if src == "psd"
                    else SupportStatus.IMPLEMENTED_VALIDATED
                )
                self._add_rule(
                    ConversionRule(
                        source=src,
                        target=dst,
                        engine="image",
                        required_dependencies=(),
                        optional_dependencies=("imagemagick",),
                        fidelity=(
                            ConversionFidelity.LOSSLESS
                            if dst in {"png", "bmp", "tiff", "tga", "ppm"}
                            else ConversionFidelity.LOSSY_OR_REENCODE
                        ),
                        warning=warning,
                        status=status,
                    )
                )

        # 5. SVG -> Imagens raster e PDF (via QtSvg, somente rasterizacao)
        for dst in ("png", "jpg", "jpeg", "webp", "bmp", "tiff", "ico", "pdf"):
            self._add_rule(
                ConversionRule(
                    source="svg",
                    target=dst,
                    engine="image",
                    required_dependencies=(),
                    fidelity=ConversionFidelity.LOSSY_OR_REENCODE,
                    warning="SVG é rasterizado na resolução escolhida.",
                    status=SupportStatus.IMPLEMENTED_VALIDATED,
                )
            )

        # 6. Documentos (nativos + LibreOffice/Pandoc quando instalados)
        native_doc_rules: list[ConversionRule] = [
            ConversionRule(
                source="docx",
                target="pdf",
                engine="document",
                optional_dependencies=("libreoffice",),
                fidelity=ConversionFidelity.APPROXIMATE_RECONSTRUCTION,
                warning="Usa LibreOffice para maior fidelidade quando instalado; no modo offline nativo, gera PDF estruturado (layout complexo pode variar).",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="docx",
                target="txt",
                engine="document",
                fidelity=ConversionFidelity.EXTRACT_ONLY,
                warning="Extrai apenas texto puro, removendo formatação visual e imagens.",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="docx",
                target="html",
                engine="document",
                optional_dependencies=("pandoc", "libreoffice"),
                fidelity=ConversionFidelity.APPROXIMATE_RECONSTRUCTION,
                warning="Converte parágrafos e tabelas principais; estilos avançados do Word podem simplificar.",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="docx",
                target="md",
                engine="document",
                optional_dependencies=("pandoc",),
                fidelity=ConversionFidelity.APPROXIMATE_RECONSTRUCTION,
                warning="Converte títulos e texto para Markdown; formatação complexa será simplificada.",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="pdf",
                target="txt",
                engine="document",
                fidelity=ConversionFidelity.EXTRACT_ONLY,
                warning="Extrai texto pesquisável do PDF; PDFs digitalizados requerem OCR.",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="pdf",
                target="docx",
                engine="document",
                fidelity=ConversionFidelity.APPROXIMATE_RECONSTRUCTION,
                warning="RECONSTRUÇÃO APROXIMADA: extrai texto por página e reconstrói em DOCX; layout original, colunas e gráficos podem não ser preservados. PDFs digitalizados requerem OCR.",
                status=SupportStatus.IMPLEMENTED_PARTIAL,
            ),
            ConversionRule(
                source="pdf",
                target="png",
                engine="pdf",
                fidelity=ConversionFidelity.LOSSY_OR_REENCODE,
                warning="Renderiza páginas do PDF em imagens PNG.",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="pdf",
                target="jpg",
                engine="pdf",
                fidelity=ConversionFidelity.LOSSY_OR_REENCODE,
                warning="Renderiza páginas do PDF em imagens JPEG.",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="txt",
                target="pdf",
                engine="document",
                fidelity=ConversionFidelity.LOSSLESS,
                warning="",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="txt",
                target="docx",
                engine="document",
                fidelity=ConversionFidelity.LOSSLESS,
                warning="",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="txt",
                target="html",
                engine="document",
                fidelity=ConversionFidelity.LOSSLESS,
                warning="",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="txt",
                target="md",
                engine="document",
                fidelity=ConversionFidelity.LOSSLESS,
                warning="",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="md",
                target="html",
                engine="document",
                optional_dependencies=("pandoc",),
                fidelity=ConversionFidelity.LOSSLESS,
                warning="",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="md",
                target="pdf",
                engine="document",
                optional_dependencies=("pandoc", "libreoffice"),
                fidelity=ConversionFidelity.APPROXIMATE_RECONSTRUCTION,
                warning="Renderiza Markdown estruturado para PDF.",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="md",
                target="docx",
                engine="document",
                optional_dependencies=("pandoc",),
                fidelity=ConversionFidelity.APPROXIMATE_RECONSTRUCTION,
                warning="Converte estrutura Markdown para DOCX.",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="md",
                target="txt",
                engine="document",
                fidelity=ConversionFidelity.EXTRACT_ONLY,
                warning="Remove marcações Markdown mantendo o conteúdo textual.",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="html",
                target="pdf",
                engine="document",
                optional_dependencies=("libreoffice",),
                fidelity=ConversionFidelity.APPROXIMATE_RECONSTRUCTION,
                warning="CSS avançado/JavaScript não são executados; use LibreOffice para layout mais fiel.",
                status=SupportStatus.IMPLEMENTED_PARTIAL,
            ),
            ConversionRule(
                source="html",
                target="txt",
                engine="document",
                fidelity=ConversionFidelity.EXTRACT_ONLY,
                warning="Extrai texto legível removendo tags HTML e scripts.",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="html",
                target="docx",
                engine="document",
                optional_dependencies=("pandoc",),
                fidelity=ConversionFidelity.APPROXIMATE_RECONSTRUCTION,
                warning="Converte estrutura textual de HTML para DOCX; estilos CSS avançados podem variar.",
                status=SupportStatus.IMPLEMENTED_PARTIAL,
            ),
            ConversionRule(
                source="odt",
                target="docx",
                engine="document",
                optional_dependencies=("libreoffice", "pandoc"),
                fidelity=ConversionFidelity.APPROXIMATE_RECONSTRUCTION,
                warning="Sem LibreOffice, extrai parágrafos XML do ODT (reconstrução aproximada).",
                status=SupportStatus.IMPLEMENTED_PARTIAL,
            ),
            ConversionRule(
                source="odt",
                target="txt",
                engine="document",
                fidelity=ConversionFidelity.EXTRACT_ONLY,
                warning="Extrai texto puro do ODT.",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="odt",
                target="pdf",
                engine="document",
                optional_dependencies=("libreoffice",),
                fidelity=ConversionFidelity.APPROXIMATE_RECONSTRUCTION,
                warning="Usa LibreOffice quando disponível; no modo nativo gera PDF a partir do texto extraído.",
                status=SupportStatus.IMPLEMENTED_PARTIAL,
            ),
            ConversionRule(
                source="rtf",
                target="txt",
                engine="document",
                optional_dependencies=("libreoffice",),
                fidelity=ConversionFidelity.EXTRACT_ONLY,
                warning="Extrai texto puro do RTF; formatação visual é removida.",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="rtf",
                target="pdf",
                engine="document",
                optional_dependencies=("libreoffice",),
                fidelity=ConversionFidelity.APPROXIMATE_RECONSTRUCTION,
                warning="Usa LibreOffice para maior fidelidade; no modo nativo gera PDF do texto extraído.",
                status=SupportStatus.IMPLEMENTED_PARTIAL,
            ),
            ConversionRule(
                source="rtf",
                target="docx",
                engine="document",
                optional_dependencies=("libreoffice",),
                fidelity=ConversionFidelity.APPROXIMATE_RECONSTRUCTION,
                warning="Usa LibreOffice quando instalado; caso contrário realiza reconstrução textual aproximada.",
                status=SupportStatus.IMPLEMENTED_PARTIAL,
            ),
            # Formatos legados que dependem obrigatoriamente de LibreOffice
            ConversionRule(
                source="doc",
                target="pdf",
                engine="document",
                required_dependencies=("libreoffice",),
                fidelity=ConversionFidelity.LOSSY_OR_REENCODE,
                warning="Requer LibreOffice Headless instalado. Macros não são executadas.",
                status=SupportStatus.OPTIONAL_DEPENDENCY,
            ),
            ConversionRule(
                source="doc",
                target="docx",
                engine="document",
                required_dependencies=("libreoffice",),
                fidelity=ConversionFidelity.LOSSY_OR_REENCODE,
                warning="Requer LibreOffice Headless instalado. Macros não são executadas.",
                status=SupportStatus.OPTIONAL_DEPENDENCY,
            ),
            ConversionRule(
                source="doc",
                target="txt",
                engine="document",
                required_dependencies=("libreoffice",),
                fidelity=ConversionFidelity.EXTRACT_ONLY,
                warning="Requer LibreOffice Headless instalado.",
                status=SupportStatus.OPTIONAL_DEPENDENCY,
            ),
        ]
        for rule in native_doc_rules:
            self._add_rule(rule)

        # 7. Planilhas (XLSX, CSV, TSV, JSON, ODS, PDF; XLS via LibreOffice)
        tabular_native = ("xlsx", "csv", "tsv", "json", "ods")
        for src in tabular_native:
            for dst in ("xlsx", "csv", "tsv", "json", "pdf"):
                if src == dst:
                    continue
                warning_parts: list[str] = ["Macros nunca são executadas."]
                if dst in {"csv", "tsv", "json"}:
                    warning_parts.append(
                        "Pode perder fórmulas (exporta valores), gráficos, estilos e múltiplas abas."
                    )
                if dst == "csv":
                    warning_parts.append(
                        "Proteção contra injeção de fórmulas em CSV ativa por padrão."
                    )
                if dst == "pdf":
                    warning_parts.append(
                        "Exporta os dados tabulares selecionados para tabela em PDF."
                    )
                self._add_rule(
                    ConversionRule(
                        source=src,
                        target=dst,
                        engine="spreadsheet",
                        optional_dependencies=("libreoffice",) if dst == "pdf" else (),
                        fidelity=(
                            ConversionFidelity.APPROXIMATE_RECONSTRUCTION
                            if dst == "pdf"
                            else ConversionFidelity.LOSSY_OR_REENCODE
                        ),
                        warning=" ".join(warning_parts),
                        status=SupportStatus.IMPLEMENTED_VALIDATED,
                    )
                )
        for dst in ("xlsx", "csv", "pdf"):
            self._add_rule(
                ConversionRule(
                    source="xls",
                    target=dst,
                    engine="spreadsheet",
                    required_dependencies=("libreoffice",),
                    fidelity=ConversionFidelity.LOSSY_OR_REENCODE,
                    warning="Formato XLS legado requer LibreOffice Headless. Macros nunca são executadas.",
                    status=SupportStatus.OPTIONAL_DEPENDENCY,
                )
            )

        # 8. Apresentacoes (PPTX, ODP, PPT)
        presentation_rules: list[ConversionRule] = [
            ConversionRule(
                source="pptx",
                target="pdf",
                engine="presentation",
                optional_dependencies=("libreoffice",),
                fidelity=ConversionFidelity.APPROXIMATE_RECONSTRUCTION,
                warning="Animações e transições são perdidas em PDF. Com LibreOffice preserva layout visual; no modo nativo gera resumo estruturado dos slides.",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="pptx",
                target="txt",
                engine="presentation",
                fidelity=ConversionFidelity.EXTRACT_ONLY,
                warning="Extrai o texto de todos os slides selecionados (sem layout/imagens).",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="pptx",
                target="png",
                engine="presentation",
                optional_dependencies=("libreoffice",),
                fidelity=ConversionFidelity.APPROXIMATE_RECONSTRUCTION,
                warning="Exporta slides como imagens PNG (maior fidelidade com LibreOffice instalado).",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="pptx",
                target="jpg",
                engine="presentation",
                optional_dependencies=("libreoffice",),
                fidelity=ConversionFidelity.APPROXIMATE_RECONSTRUCTION,
                warning="Exporta slides como imagens JPEG (maior fidelidade com LibreOffice instalado).",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="pptx",
                target="odp",
                engine="presentation",
                required_dependencies=("libreoffice",),
                fidelity=ConversionFidelity.LOSSY_OR_REENCODE,
                warning="Requer LibreOffice. Animações, fontes especiais e transições podem variar.",
                status=SupportStatus.OPTIONAL_DEPENDENCY,
            ),
            ConversionRule(
                source="odp",
                target="pdf",
                engine="presentation",
                optional_dependencies=("libreoffice",),
                fidelity=ConversionFidelity.APPROXIMATE_RECONSTRUCTION,
                warning="Animações e transições são perdidas em PDF.",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="odp",
                target="txt",
                engine="presentation",
                fidelity=ConversionFidelity.EXTRACT_ONLY,
                warning="Extrai o texto dos slides ODP.",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="odp",
                target="png",
                engine="presentation",
                optional_dependencies=("libreoffice",),
                fidelity=ConversionFidelity.APPROXIMATE_RECONSTRUCTION,
                warning="Exporta slides ODP como imagens PNG (maior fidelidade com LibreOffice instalado).",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="odp",
                target="jpg",
                engine="presentation",
                optional_dependencies=("libreoffice",),
                fidelity=ConversionFidelity.APPROXIMATE_RECONSTRUCTION,
                warning="Exporta slides ODP como imagens JPEG (maior fidelidade com LibreOffice instalado).",
                status=SupportStatus.IMPLEMENTED_VALIDATED,
            ),
            ConversionRule(
                source="odp",
                target="pptx",
                engine="presentation",
                required_dependencies=("libreoffice",),
                fidelity=ConversionFidelity.LOSSY_OR_REENCODE,
                warning="Requer LibreOffice. Animações e fontes podem variar.",
                status=SupportStatus.OPTIONAL_DEPENDENCY,
            ),
            ConversionRule(
                source="ppt",
                target="pdf",
                engine="presentation",
                required_dependencies=("libreoffice",),
                fidelity=ConversionFidelity.LOSSY_OR_REENCODE,
                warning="Formato PPT legado requer LibreOffice. Animações são removidas.",
                status=SupportStatus.OPTIONAL_DEPENDENCY,
            ),
            ConversionRule(
                source="ppt",
                target="pptx",
                engine="presentation",
                required_dependencies=("libreoffice",),
                fidelity=ConversionFidelity.LOSSY_OR_REENCODE,
                warning="Formato PPT legado requer LibreOffice.",
                status=SupportStatus.OPTIONAL_DEPENDENCY,
            ),
        ]
        for rule in presentation_rules:
            self._add_rule(rule)

        # 9. E-books (EPUB nativo sem DRM + Calibre CLI para MOBI/AZW3/FB2)
        ebook_native = (
            ("epub", "txt", ConversionFidelity.EXTRACT_ONLY, "Extrai texto dos capítulos EPUB (sem remoção de DRM)."),
            ("epub", "html", ConversionFidelity.APPROXIMATE_RECONSTRUCTION, "Consolida capítulos XHTML do EPUB em HTML único (sem remoção de DRM)."),
            ("epub", "pdf", ConversionFidelity.APPROXIMATE_RECONSTRUCTION, "Usa Calibre quando instalado; no modo nativo gera PDF textual dos capítulos."),
            ("txt", "epub", ConversionFidelity.LOSSLESS, "Cria arquivo EPUB 3 válido a partir do texto."),
            ("html", "epub", ConversionFidelity.APPROXIMATE_RECONSTRUCTION, "Cria arquivo EPUB 3 a partir do conteúdo HTML."),
            ("md", "epub", ConversionFidelity.APPROXIMATE_RECONSTRUCTION, "Converte Markdown para arquivo EPUB 3."),
        )
        for src, dst, fidelity, warning in ebook_native:
            self._add_rule(
                ConversionRule(
                    source=src,
                    target=dst,
                    engine="ebook",
                    optional_dependencies=("calibre",),
                    fidelity=fidelity,
                    warning=warning,
                    status=SupportStatus.IMPLEMENTED_VALIDATED,
                )
            )
        calibre_formats = ("epub", "mobi", "azw3", "fb2", "txt", "html", "pdf")
        for src in ("mobi", "azw3", "fb2", "epub"):
            for dst in calibre_formats:
                if src == dst or (src, dst) in self._rules:
                    continue
                self._add_rule(
                    ConversionRule(
                        source=src,
                        target=dst,
                        engine="ebook",
                        required_dependencies=("calibre",),
                        fidelity=ConversionFidelity.APPROXIMATE_RECONSTRUCTION,
                        warning="Requer Calibre CLI (ebook-convert). Remoção de DRM não é suportada.",
                        status=SupportStatus.OPTIONAL_DEPENDENCY,
                    )
                )

        # 10. Legendas (SRT, VTT, ASS, SSA)
        for src in SUBTITLE_FORMATS:
            for dst in SUBTITLE_FORMATS:
                self._add_rule(
                    ConversionRule(
                        source=src,
                        target=dst,
                        engine="subtitle",
                        fidelity=(
                            ConversionFidelity.LOSSLESS
                            if src == dst or (src in {"ass", "ssa"} and dst in {"ass", "ssa"})
                            else ConversionFidelity.LOSSY_OR_REENCODE
                        ),
                        warning=(
                            "Estilos avançados ASS/SSA podem ser simplificados ao converter para SRT/VTT."
                            if src in {"ass", "ssa"} and dst in {"srt", "vtt"}
                            else ""
                        ),
                        status=SupportStatus.IMPLEMENTED_VALIDATED,
                    )
                )

        # 11. Arquivos compactados (conversao entre containers seguros)
        for src in ("zip", "7z", "tar", "gz", "bz2", "xz"):
            for dst in ("zip", "7z", "tar", "gz", "bz2", "xz"):
                if src == dst:
                    continue
                self._add_rule(
                    ConversionRule(
                        source=src,
                        target=dst,
                        engine="archive",
                        optional_dependencies=("7zip",),
                        fidelity=ConversionFidelity.LOSSLESS,
                        warning="Reempacota com verificação contra Zip Slip, symlinks maliciosos e archive bombs.",
                        status=SupportStatus.IMPLEMENTED_VALIDATED,
                    )
                )
        for dst in ("zip", "7z", "tar"):
            self._add_rule(
                ConversionRule(
                    source="rar",
                    target=dst,
                    engine="archive",
                    required_dependencies=("7zip",),
                    fidelity=ConversionFidelity.LOSSLESS,
                    warning="Extração RAR requer 7-Zip instalado; criação de RAR não é suportada.",
                    status=SupportStatus.OPTIONAL_DEPENDENCY,
                )
            )

    def get_format(self, extension: str) -> FormatInfo | None:
        """Retorna informacoes de um formato pela extensao."""
        return self._formats.get(normalize_ext(extension))

    def list_formats(self, category: FormatCategory | None = None) -> list[FormatInfo]:
        """Lista todos os formatos conhecidos, filtrando opcionalmente por categoria."""
        if category is None:
            return list(self._formats.values())
        return [fmt for fmt in self._formats.values() if fmt.category == category]

    def get_rule(self, source_ext: str, target_ext: str) -> ConversionRule | None:
        """Retorna a regra explicita de conversao ou None se nao suportada."""
        return self._rules.get((normalize_ext(source_ext), normalize_ext(target_ext)))

    def can_convert(self, source_ext: str, target_ext: str) -> bool:
        """Indica se ha regra valida para converter source_ext -> target_ext."""
        rule = self.get_rule(source_ext, target_ext)
        return rule is not None and rule.status != SupportStatus.UNAVAILABLE

    def get_targets_for(
        self,
        source_ext: str,
        *,
        available_dependencies: set[str] | None = None,
    ) -> list[ConversionRule]:
        """Retorna as conversoes suportadas a partir da extensao de origem."""
        src = normalize_ext(source_ext)
        matches = [rule for (r_src, _), rule in self._rules.items() if r_src == src]
        if available_dependencies is not None:
            matches = [
                rule
                for rule in matches
                if all(dep in available_dependencies for dep in rule.required_dependencies)
            ]
        return sorted(matches, key=lambda r: r.target)

    def get_common_targets(
        self,
        source_extensions: list[str],
        *,
        available_dependencies: set[str] | None = None,
    ) -> list[str]:
        """Retorna destinos comuns para conversao em lote de multiplos arquivos."""
        if not source_extensions:
            return []
        sets = [
            {
                rule.target
                for rule in self.get_targets_for(
                    ext,
                    available_dependencies=available_dependencies,
                )
            }
            for ext in source_extensions
        ]
        common = set.intersection(*sets) if sets else set()
        return sorted(common)

    def all_rules(self) -> list[ConversionRule]:
        """Retorna todas as regras ordenadas por motor, origem e destino."""
        return sorted(self._rules.values(), key=lambda r: (r.engine, r.source, r.target))

    def status_summary(self) -> dict[SupportStatus, int]:
        """Retorna contagem de regras por estado de implementacao/validacao."""
        counts: dict[SupportStatus, int] = dict.fromkeys(SupportStatus, 0)
        for rule in self._rules.values():
            counts[rule.status] = counts.get(rule.status, 0) + 1
        return counts

    @staticmethod
    def is_quality_adjustable(target_ext: str) -> bool:
        """Indica se faz sentido oferecer seletor de qualidade simples para o destino."""
        return normalize_ext(target_ext) in QUALITY_ADJUSTABLE_OUTPUTS

    def generate_markdown_matrix(self) -> str:
        """Gera a documentacao sincronizada `docs/FORMAT_COMPATIBILITY.md`."""
        summary = self.status_summary()
        lines: list[str] = [
            "# Matriz de Compatibilidade de Formatos — MediaForge",
            "",
            "> Gerada diretamente a partir de `src/mediaforge/core/format_registry.py` (fonte única de verdade utilizada pelas interfaces Simples e Avançada e pelos motores).",
            "",
            "## Classificação Auditada das Regras (M10)",
            "",
            "| Classificação | Quantidade de regras | Significado |",
            "| :--- | ---: | :--- |",
            f"| **{SupportStatus.IMPLEMENTED_VALIDATED.value}** | {summary[SupportStatus.IMPLEMENTED_VALIDATED]} | Testadas com execução real dos motores e validação independente da saída |",
            f"| **{SupportStatus.IMPLEMENTED_PARTIAL.value}** | {summary[SupportStatus.IMPLEMENTED_PARTIAL]} | Implementadas no motor com reconstrução aproximada ou entrada rara sem fixture proprietária completa |",
            f"| **{SupportStatus.OPTIONAL_DEPENDENCY.value}** | {summary[SupportStatus.OPTIONAL_DEPENDENCY]} | Requerem componente opcional externo instalado pelo usuário (LibreOffice, Calibre ou 7-Zip) |",
            f"| **{SupportStatus.EXPERIMENTAL.value}** | {summary[SupportStatus.EXPERIMENTAL]} | Suporte experimental |",
            f"| **Total de regras suportadas registradas** | **{len(self._rules)}** | Soma das combinações válidas origem → destino |",
            "",
            "## Conversões Explicitamente Incompatíveis ou Indisponíveis",
            "",
            "| Origem | Destino | Classificação | Motivo técnico / política |",
            "| :--- | :--- | :--- | :--- |",
        ]
        for u_src, u_dst, u_status, u_reason in EXPLICIT_UNSUPPORTED_RULES:
            lines.append(f"| {u_src} | {u_dst} | **{u_status.value}** | {u_reason} |")

        lines.extend(
            [
                "",
                "## Resumo por Categoria",
                "",
                "| Categoria | Formatos de entrada | Motor principal | Observações importantes |",
                "| :--- | :--- | :--- | :--- |",
            ]
        )
        by_cat: dict[FormatCategory, list[str]] = {}
        for fmt in FORMATS:
            by_cat.setdefault(fmt.category, []).append(fmt.extension.upper())

        cat_meta = {
            FormatCategory.VIDEO: ("`video` (FFmpeg/FFprobe)", "Codecs oferecidos refletem os encoders reais do FFmpeg instalado."),
            FormatCategory.AUDIO: ("`audio` (FFmpeg/FFprobe)", "Recodificação não restaura informações perdidas em fontes comprimidas."),
            FormatCategory.IMAGE: ("`image` (Pillow + pillow-heif + QtSvg)", "SVG apenas para rasterização; PSD somente leitura composta."),
            FormatCategory.DOCUMENT: ("`document` (pypdf, python-docx, ReportLab, LibreOffice/Pandoc)", "PDF → DOCX é explicitamente marcado como reconstrução aproximada."),
            FormatCategory.SPREADSHEET: ("`spreadsheet` (openpyxl, CSV/TSV/JSON/ODS, LibreOffice)", "Macros nunca são executadas; proteção contra injeção de fórmulas em CSV."),
            FormatCategory.PRESENTATION: ("`presentation` (python-pptx, LibreOffice)", "Animações e transições são perdidas na exportação para PDF/imagens."),
            FormatCategory.EBOOK: ("`ebook` (EPUB nativo + Calibre CLI opcional)", "Sem remoção de DRM."),
            FormatCategory.SUBTITLE: ("`subtitle` (pysubs2 + FFmpeg)", "Suporta conversão, sincronização, encoding, extração e incorporação."),
            FormatCategory.ARCHIVE: ("`archive` (zipfile/pyzipper, py7zr, tarfile, 7-Zip opcional)", "RAR somente extração; proteção contra Zip Slip e archive bombs."),
        }
        for cat in FormatCategory:
            engine_desc, obs = cat_meta[cat]
            exts = ", ".join(by_cat.get(cat, []))
            lines.append(f"| **{cat.value.title()}** | {exts} | {engine_desc} | {obs} |")

        lines.extend(
            [
                "",
                "## Matriz Detalhada de Conversões Representativas e Regras",
                "",
                f"Total de combinações origem → destino registradas: **{len(self._rules)}**.",
                "",
                "| Origem | Destino | Motor | Dependências obrigatórias | Dependências opcionais | Fidelidade | Estado | Observações / Possíveis perdas |",
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
            ]
        )

        # Para evitar tabela ilegivel com centenas de linhas repetitivas de video x video,
        # agrupamos pares homogeneos de video/audio/imagem e listamos explicitamente
        # documentos, planilhas, apresentacoes, ebooks, legendas e arquivos.
        grouped_rows = [
            ("MP4, MKV, AVI, MOV, WEBM, WMV, FLV, MPEG, MPG, M4V, TS, MTS, M2TS, 3GP, OGV", "MP4, MKV, AVI, MOV, WEBM, WMV, FLV, MPEG, MPG, M4V, TS, 3GP, OGV", "`video`", "ffmpeg, ffprobe", "GPU (NVENC/QSV/AMF)", "Remux sem perda ou recodificação", SupportStatus.IMPLEMENTED_VALIDATED.value, "Remux sem recodificação quando codecs forem compatíveis; codecs reais verificados no FFmpeg."),
            ("Qualquer vídeo suportado", "MP3, WAV, FLAC, AAC, M4A, OGG, OPUS, WMA, AIFF, AC3", "`audio`", "ffmpeg, ffprobe", "—", "Extração / recodificação", SupportStatus.IMPLEMENTED_VALIDATED.value, "Extrai faixa de áudio; conversão para lossless não restaura dados perdidos."),
            ("MP3, WAV, FLAC, AAC, M4A, OGG, OPUS, WMA, AIFF, AC3, AMR", "MP3, WAV, FLAC, AAC, M4A, OGG, OPUS, WMA, AIFF, AC3", "`audio`", "ffmpeg, ffprobe", "—", "Sem perda (PCM/FLAC) ou recodificação", SupportStatus.IMPLEMENTED_VALIDATED.value, "AMR somente quando o build do FFmpeg incluir decoder/encoder."),
            ("JPG, JPEG, PNG, WEBP, AVIF, HEIC, HEIF, BMP, TIFF, GIF, ICO, PSD (leitura), TGA, PPM", "JPG, JPEG, PNG, WEBP, AVIF, HEIC, HEIF, BMP, TIFF, GIF, ICO, TGA, PPM, PDF", "`image`", "Nenhuma (offline)", "ImageMagick", "Sem perda (PNG/BMP/TIFF) ou com perdas", SupportStatus.IMPLEMENTED_VALIDATED.value, "JPEG/BMP removem transparência; PSD somente leitura composta."),
            ("SVG", "PNG, JPG, JPEG, WEBP, BMP, TIFF, ICO, PDF", "`image`", "Nenhuma (QtSvg)", "—", "Rasterização", SupportStatus.IMPLEMENTED_VALIDATED.value, "Rasterização vetorial; conversão raster → SVG não é prometida."),
        ]
        for row in grouped_rows:
            lines.append("| " + " | ".join(row) + " |")

        for rule in self.all_rules():
            if rule.engine in {"video", "audio", "image"}:
                continue
            req = ", ".join(rule.required_dependencies) or "Nenhuma (offline)"
            opt = ", ".join(rule.optional_dependencies) or "—"
            warn = rule.warning.replace("|", "/") or "—"
            lines.append(
                f"| `{rule.source.upper()}` | `{rule.target.upper()}` | `{rule.engine}` | {req} | {opt} | `{rule.fidelity.value}` | {rule.status.value} | {warn} |"
            )

        lines.append("")
        return "\n".join(lines)


# Instancia compartilhada somente leitura
DEFAULT_FORMAT_REGISTRY = FormatRegistry()
