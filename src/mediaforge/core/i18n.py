"""Internacionalizacao do MediaForge com suporte a Portugues (Brasil) e Ingles."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

SUPPORTED_LANGUAGES: tuple[str, ...] = ("pt_BR", "en_US")
DEFAULT_LANGUAGE = "pt_BR"

TRANSLATIONS: dict[str, dict[str, str]] = {
    "pt_BR": {
        "app.name": "MediaForge",
        "app.slogan": "Convert. Download. Simplify.",
        "nav.home": "Início",
        "nav.converter": "Converter",
        "nav.downloads": "Downloads",
        "nav.compressor": "Compressor",
        "nav.pdf": "Ferramentas PDF",
        "nav.images": "Ferramentas de imagem",
        "nav.media": "Ferramentas multimídia",
        "nav.archives": "Arquivos compactados",
        "nav.history": "Histórico",
        "nav.settings": "Configurações",
        "nav.diagnostics": "Diagnóstico",
        "nav.about": "Sobre",
        "mode.simple": "Modo Simples",
        "mode.advanced": "Modo Avançado",
        "mode.tooltip": "Alterna entre a interface simplificada e os controles técnicos sem interromper suas tarefas.",
        "simple.home.prompt": "O que você quer fazer?",
        "simple.home.convert_title": "Converter arquivos",
        "simple.home.convert_desc": "Converta seus arquivos para outros formatos.",
        "simple.home.download_title": "Baixar vídeos e áudios",
        "simple.home.download_desc": "Baixe mídias de fontes autorizadas.",
        "simple.home.more_tools": "Mais ferramentas",
        "simple.home.history": "Histórico",
        "simple.back": "← Início",
        "simple.converter.title": "Converter arquivos",
        "simple.converter.drop": "Arraste seus arquivos aqui ou clique para escolher",
        "simple.converter.convert_now": "Converter agora",
        "simple.converter.apply_all": "Aplicar formato a todos:",
        "simple.converter.quality": "Qualidade:",
        "simple.quality.high": "Alta qualidade",
        "simple.quality.balanced": "Equilibrada",
        "simple.quality.smaller": "Arquivo menor",
        "simple.downloader.title": "Baixar vídeos e áudios",
        "simple.downloader.placeholder": "Cole o link aqui...",
        "simple.downloader.video_mp4": "Vídeo MP4",
        "simple.downloader.audio_mp3": "Áudio MP3",
        "simple.downloader.other_format": "Formato:",
        "simple.downloader.quality": "Qualidade:",
        "simple.downloader.best": "Melhor disponível",
        "simple.downloader.download_now": "Baixar agora",
        "simple.downloader.analyzing": "Verificando link...",
        "simple.tools.title": "Mais ferramentas",
        "simple.tools.subtitle": "Escolha uma ferramenta pronta para usar.",
        "simple.tools.missing_component": "Para utilizar esta ferramenta, é necessário instalar um componente adicional.",
        "simple.tools.configure_component": "Configurar componente",
        "simple.settings.title": "Configurações",
        "simple.settings.subtitle": "Ajuste as preferências básicas do MediaForge.",
        "simple.settings.switch_advanced": "Abrir Modo Avançado",
        "simple.status.processing": "Processando...",
        "simple.status.done": "Operação concluída.",
        "simple.status.failed": "Não foi possível concluir a operação.",
        "simple.status.open_file": "Abrir arquivo",
        "simple.status.open_folder": "Abrir pasta",
        "simple.status.another": "Fazer outra operação",
        "simple.status.tech_details": "Ver detalhes técnicos",
        "diagnostics.title": "Diagnóstico Avançado",
        "diagnostics.subtitle": "Versões, dependências, encoders FFmpeg validados, aceleração GPU, logs e exportação sanitizada.",
        "common.output_dir": "Pasta de destino",
        "common.open_file": "Abrir arquivo",
        "common.add_files": "Adicionar arquivos",
        "common.add_folder": "Adicionar pasta",
        "common.clear": "Limpar lista",
        "common.browse": "Escolher pasta...",
        "common.start": "Iniciar",
        "common.cancel": "Cancelar",
        "common.retry": "Repetir",
        "common.remove": "Remover",
        "common.save": "Salvar",
        "common.reset": "Restaurar padrões",
        "common.close": "Fechar",
        "common.open_folder": "Abrir pasta",
        "common.refresh": "Atualizar",
        "common.status": "Status",
        "common.progress": "Progresso",
        "common.ready": "Pronto",
        "common.empty_queue": "Nenhuma tarefa na fila no momento.",
        "common.drop_hint": "Arraste e solte arquivos aqui ou clique para selecionar",
        "common.preserve_originals_notice": (
            "Segurança ativa: seus arquivos originais nunca são alterados ou excluídos."
        ),
        "home.welcome": "Central local de conversão, ferramentas e downloads",
        "home.quick_access": "Acesso rápido",
        "home.popular_shortcuts": "Conversões populares",
        "home.recent_tasks": "Tarefas recentes",
        "home.dependencies_status": "Estado das dependências",
        "home.active_operations": "Operações em andamento",
        "converter.title": "Conversor Universal",
        "converter.subtitle": "Converta vídeos, áudios, imagens, documentos, planilhas, apresentações, e-books e legendas localmente.",
        "converter.target_format": "Formato de destino",
        "converter.preset": "Preset",
        "converter.start_batch": "Converter fila",
        "converter.no_files": "Adicione um ou mais arquivos para ver os formatos de destino compatíveis.",
        "downloader.title": "MediaForge Downloader",
        "downloader.subtitle": "Baixe vídeos e áudios de fontes autorizadas utilizando yt-dlp local.",
        "downloader.url_placeholder": "Cole a URL do vídeo ou playlist autorizada (ex.: YouTube)...",
        "downloader.analyze": "Analisar URL",
        "downloader.download": "Adicionar à fila de download",
        "downloader.legal_notice": (
            "Uso responsável: utilize o downloader apenas para conteúdos de sua titularidade, "
            "domínio público ou expressamente autorizados pelos titulares e termos da plataforma. "
            "O MediaForge não remove DRM, não contorna paywalls e não coleta cookies de navegadores."
        ),
        "compressor.title": "Compressor Inteligente",
        "compressor.subtitle": "Reduza o tamanho de vídeos, áudios, imagens e PDFs preservando o arquivo original.",
        "pdf.title": "Ferramentas PDF",
        "pdf.subtitle": "Junte, divida, reordene, rotacione, comprima, proteja, adicione marca-d'água ou execute OCR em PDFs.",
        "images.title": "Ferramentas de Imagem",
        "images.subtitle": "Redimensione, recorte, rotacione, remova EXIF, gere ícones ICO, extraia quadros de GIF ou crie PDF.",
        "media.title": "Ferramentas Multimídia",
        "media.subtitle": "Corte, remux sem recodificação, extração de áudio, normalização, fade, junção de áudios e legendas.",
        "archives.title": "Arquivos Compactados",
        "archives.subtitle": "Crie, inspecione, valide e extraia ZIP, 7Z, TAR/GZ/BZ2/XZ (e extração RAR) com proteção contra Zip Slip e bombs.",
        "history.title": "Histórico de Operações",
        "history.subtitle": "Consulte conversões e downloads concluídos, reabra pastas de saída ou limpe registros locais.",
        "history.clear_confirm": "Deseja realmente limpar todo o histórico local? Nenhum arquivo convertido será excluído.",
        "settings.title": "Configurações",
        "settings.subtitle": "Personalize tema, idioma, diretórios, concorrência, aceleração por hardware, dependências e atualizações.",
        "about.title": "Sobre o MediaForge",
        "about.subtitle": "Software desktop gratuito, open source, local-first e sem telemetria.",
        "state.pending": "Pendente",
        "state.preparing": "Preparando",
        "state.running": "Em execução",
        "state.paused": "Pausado",
        "state.cancelling": "Cancelando",
        "state.finalizing": "Finalizando",
        "state.completed": "Concluído",
        "state.cancelled": "Cancelado",
        "state.error": "Erro",
        "state.interrupted": "Interrompido",
        "dialog.active_tasks_title": "Operações em andamento",
        "dialog.active_tasks_body": (
            "Existem {count} operação(ões) ativa(s). Encerrar agora cancelará os processos "
            "com segurança e limpará arquivos temporários, preservando seus originais."
        ),
        "dialog.active_tasks_cancel_and_exit": "Cancelar tarefas e sair",
        "dialog.active_tasks_keep_running": "Continuar executando",
    },
    "en_US": {
        "app.name": "MediaForge",
        "app.slogan": "Convert. Download. Simplify.",
        "nav.home": "Home",
        "nav.converter": "Converter",
        "nav.downloads": "Downloads",
        "nav.compressor": "Compressor",
        "nav.pdf": "PDF Tools",
        "nav.images": "Image Tools",
        "nav.media": "Media Tools",
        "nav.archives": "Archives",
        "nav.history": "History",
        "nav.settings": "Settings",
        "nav.diagnostics": "Diagnostics",
        "nav.about": "About",
        "mode.simple": "Simple Mode",
        "mode.advanced": "Advanced Mode",
        "mode.tooltip": "Switch between the simplified interface and full technical controls without stopping active tasks.",
        "simple.home.prompt": "What would you like to do?",
        "simple.home.convert_title": "Convert files",
        "simple.home.convert_desc": "Convert your files to other formats.",
        "simple.home.download_title": "Download videos & audio",
        "simple.home.download_desc": "Download media from authorized sources.",
        "simple.home.more_tools": "More tools",
        "simple.home.history": "History",
        "simple.back": "← Home",
        "simple.converter.title": "Convert files",
        "simple.converter.drop": "Drag your files here or click to select",
        "simple.converter.convert_now": "Convert now",
        "simple.converter.apply_all": "Apply format to all:",
        "simple.converter.quality": "Quality:",
        "simple.quality.high": "High quality",
        "simple.quality.balanced": "Balanced",
        "simple.quality.smaller": "Smaller file",
        "simple.downloader.title": "Download videos & audio",
        "simple.downloader.placeholder": "Paste the link here...",
        "simple.downloader.video_mp4": "MP4 Video",
        "simple.downloader.audio_mp3": "MP3 Audio",
        "simple.downloader.other_format": "Format:",
        "simple.downloader.quality": "Quality:",
        "simple.downloader.best": "Best available",
        "simple.downloader.download_now": "Download now",
        "simple.downloader.analyzing": "Checking link...",
        "simple.tools.title": "More tools",
        "simple.tools.subtitle": "Choose a ready-to-use tool.",
        "simple.tools.missing_component": "To use this tool, an additional component needs to be installed.",
        "simple.tools.configure_component": "Configure component",
        "simple.settings.title": "Settings",
        "simple.settings.subtitle": "Adjust basic MediaForge preferences.",
        "simple.settings.switch_advanced": "Open Advanced Mode",
        "simple.status.processing": "Processing...",
        "simple.status.done": "Operation completed.",
        "simple.status.failed": "Could not complete the operation.",
        "simple.status.open_file": "Open file",
        "simple.status.open_folder": "Open folder",
        "simple.status.another": "Do another operation",
        "simple.status.tech_details": "View technical details",
        "diagnostics.title": "Advanced Diagnostics",
        "diagnostics.subtitle": "Component versions, dependencies, verified FFmpeg encoders, GPU test, logs, and sanitized export.",
        "common.output_dir": "Destination folder",
        "common.open_file": "Open file",
        "common.add_files": "Add files",
        "common.add_folder": "Add folder",
        "common.clear": "Clear list",
        "common.browse": "Choose folder...",
        "common.start": "Start",
        "common.cancel": "Cancel",
        "common.retry": "Retry",
        "common.remove": "Remove",
        "common.save": "Save",
        "common.reset": "Restore defaults",
        "common.close": "Close",
        "common.open_folder": "Open folder",
        "common.refresh": "Refresh",
        "common.status": "Status",
        "common.progress": "Progress",
        "common.ready": "Ready",
        "common.empty_queue": "No tasks in the queue right now.",
        "common.drop_hint": "Drag and drop files here or click to browse",
        "common.preserve_originals_notice": (
            "File safety active: your original files are never modified or deleted."
        ),
        "home.welcome": "Local hub for conversion, tools, and authorized downloads",
        "home.quick_access": "Quick access",
        "home.popular_shortcuts": "Popular conversions",
        "home.recent_tasks": "Recent tasks",
        "home.dependencies_status": "Dependencies status",
        "home.active_operations": "Active operations",
        "converter.title": "Universal Converter",
        "converter.subtitle": "Convert videos, audio, images, documents, spreadsheets, presentations, e-books, and subtitles locally.",
        "converter.target_format": "Target format",
        "converter.preset": "Preset",
        "converter.start_batch": "Convert queue",
        "converter.no_files": "Add one or more files to inspect compatible target formats.",
        "downloader.title": "MediaForge Downloader",
        "downloader.subtitle": "Download video and audio from authorized sources using local yt-dlp.",
        "downloader.url_placeholder": "Paste an authorized video or playlist URL (e.g., YouTube)...",
        "downloader.analyze": "Analyze URL",
        "downloader.download": "Add to download queue",
        "downloader.legal_notice": (
            "Responsible use: use the downloader only for content you own, public domain media, "
            "or media explicitly authorized by rights holders and platform terms. "
            "MediaForge never removes DRM, bypasses paywalls, or collects browser cookies."
        ),
        "compressor.title": "Smart Compressor",
        "compressor.subtitle": "Reduce the size of videos, audio, images, and PDFs while preserving originals.",
        "pdf.title": "PDF Tools",
        "pdf.subtitle": "Merge, split, reorder, rotate, compress, protect, watermark, number, or OCR PDF files.",
        "images.title": "Image Tools",
        "images.subtitle": "Resize, crop, rotate, strip EXIF, generate ICO icons, extract GIF frames, or build PDFs.",
        "media.title": "Media Tools",
        "media.subtitle": "Trim, lossless remux, audio extraction, normalization, fade, audio merge, and subtitles.",
        "archives.title": "Archives",
        "archives.subtitle": "Create, inspect, test, and extract ZIP, 7Z, TAR/GZ/BZ2/XZ (and RAR extraction) with Zip Slip and bomb guards.",
        "history.title": "Operation History",
        "history.subtitle": "Review completed conversions and downloads, open output folders, or clear local records.",
        "history.clear_confirm": "Clear all local history entries? No converted files will be deleted.",
        "settings.title": "Settings",
        "settings.subtitle": "Configure theme, language, directories, concurrency, hardware acceleration, dependencies, and updates.",
        "about.title": "About MediaForge",
        "about.subtitle": "Free, open source, local-first desktop software with zero telemetry.",
        "state.pending": "Pending",
        "state.preparing": "Preparing",
        "state.running": "Running",
        "state.paused": "Paused",
        "state.cancelling": "Cancelling",
        "state.finalizing": "Finalizing",
        "state.completed": "Completed",
        "state.cancelled": "Cancelled",
        "state.error": "Error",
        "state.interrupted": "Interrupted",
        "dialog.active_tasks_title": "Active operations",
        "dialog.active_tasks_body": (
            "There are {count} active operation(s). Closing now will safely cancel running "
            "processes and clean up temporary files while keeping originals intact."
        ),
        "dialog.active_tasks_cancel_and_exit": "Cancel tasks and exit",
        "dialog.active_tasks_keep_running": "Keep running",
    },
}


class I18nManager:
    """Gerenciador de traducoes com suporte a troca dinamica de idioma."""

    def __init__(self, language: str = DEFAULT_LANGUAGE) -> None:
        self._language = language if language in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE
        self._listeners: list[Callable[[str], None]] = []

    @property
    def language(self) -> str:
        """Retorna o codigo do idioma ativo."""
        return self._language

    def set_language(self, language: str) -> None:
        """Altera o idioma ativo e notifica ouvintes registrados."""
        if language not in SUPPORTED_LANGUAGES:
            language = DEFAULT_LANGUAGE
        if language != self._language:
            self._language = language
            for listener in list(self._listeners):
                listener(language)

    def subscribe(self, listener: Callable[[str], None]) -> None:
        """Inscreve um callback para mudancas de idioma."""
        if listener not in self._listeners:
            self._listeners.append(listener)

    def t(self, key: str, **kwargs: Any) -> str:
        """Traduz uma chave com interpolacao opcional segura."""
        table = TRANSLATIONS.get(self._language, TRANSLATIONS[DEFAULT_LANGUAGE])
        template = table.get(key) or TRANSLATIONS[DEFAULT_LANGUAGE].get(key) or key
        if kwargs:
            try:
                return template.format(**kwargs)
            except (KeyError, ValueError):
                return template
        return template
