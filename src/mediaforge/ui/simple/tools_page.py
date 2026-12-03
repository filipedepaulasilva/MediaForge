"""Mais Ferramentas (Modo Simples): 5 grupos simples com fluxos reais sem jargao tecnico."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from mediaforge.core.constants import HardwareBackend, TaskType
from mediaforge.core.format_registry import normalize_ext
from mediaforge.models.task import TaskItem, TaskResult
from mediaforge.services.app_context import AppContext
from mediaforge.services.task_manager import TaskContext
from mediaforge.ui.widgets.file_drop_zone import FileDropListWidget
from mediaforge.ui.widgets.output_dir_picker import OutputDirPicker


@dataclass(frozen=True)
class SimpleToolSpec:
    """Definicao de uma ferramenta real exibida em Mais Ferramentas."""

    tool_id: str
    group: str
    label: str
    description: str
    action_label: str
    file_filter: str
    min_files: int = 1
    required_dep: str = ""
    target_choices: tuple[str, ...] = ()


SIMPLE_TOOL_SPECS: tuple[SimpleToolSpec, ...] = (
    # --- PDF ---
    SimpleToolSpec("pdf_merge", "PDF", "Juntar PDF", "Combine dois ou mais arquivos PDF em um único documento.", "Juntar agora", "PDF (*.pdf)", min_files=2),
    SimpleToolSpec("pdf_split", "PDF", "Dividir PDF", "Separe as páginas do PDF em arquivos individuais ou intervalos.", "Dividir agora", "PDF (*.pdf)"),
    SimpleToolSpec("pdf_compress", "PDF", "Comprimir PDF", "Reduza o tamanho do PDF preservando o arquivo original.", "Comprimir agora", "PDF (*.pdf)"),
    SimpleToolSpec("pdf_to_word", "PDF", "PDF para Word", "Reconstrua o texto do PDF em um documento Word (.docx).", "Converter para Word", "PDF (*.pdf)"),
    SimpleToolSpec("word_to_pdf", "PDF", "Word para PDF", "Transforme documentos Word (.docx) em PDF pronto para compartilhar.", "Converter para PDF", "Documentos Word (*.docx *.odt *.rtf)"),
    SimpleToolSpec("images_to_pdf", "PDF", "Imagens para PDF", "Reúna uma ou mais imagens em um único arquivo PDF.", "Criar PDF", "Imagens (*.png *.jpg *.jpeg *.webp *.bmp *.tiff)"),
    SimpleToolSpec("pdf_ocr", "PDF", "Reconhecer texto", "Extraia texto de PDFs ou imagens digitalizadas (OCR).", "Reconhecer texto", "PDF e Imagens (*.pdf *.png *.jpg *.jpeg *.tiff)", required_dep="tesseract"),
    # --- Imagens ---
    SimpleToolSpec("img_convert", "Imagens", "Converter imagem", "Mude o formato da imagem (PNG, JPG, WebP, AVIF, BMP, TIFF).", "Converter agora", "Imagens (*.png *.jpg *.jpeg *.webp *.avif *.heic *.heif *.bmp *.tiff *.gif *.svg)", target_choices=("jpg", "png", "webp", "avif", "bmp", "tiff", "pdf")),
    SimpleToolSpec("img_resize", "Imagens", "Redimensionar", "Altere largura e altura mantendo a proporção da imagem.", "Redimensionar agora", "Imagens (*.png *.jpg *.jpeg *.webp *.bmp *.tiff)"),
    SimpleToolSpec("img_compress", "Imagens", "Comprimir imagem", "Diminua o tamanho do arquivo mantendo boa aparência.", "Comprimir agora", "Imagens (*.png *.jpg *.jpeg *.webp *.avif)"),
    SimpleToolSpec("img_crop", "Imagens", "Recortar", "Recorte uma região retangular da imagem.", "Recortar agora", "Imagens (*.png *.jpg *.jpeg *.webp *.bmp)"),
    SimpleToolSpec("img_strip_meta", "Imagens", "Remover metadados", "Remova localização, câmera e dados EXIF antes de compartilhar.", "Limpar metadados", "Imagens (*.jpg *.jpeg *.png *.webp *.tiff)"),
    SimpleToolSpec("img_ico", "Imagens", "Criar ícones", "Gere arquivo de ícone do Windows (.ico) em múltiplos tamanhos.", "Criar ícone (.ico)", "Imagens (*.png *.jpg *.jpeg *.webp *.svg)"),
    # --- Videos e audios ---
    SimpleToolSpec("vid_compress", "Vídeos e áudios", "Comprimir vídeo", "Reduza o tamanho de vídeos mantendo boa compatibilidade em MP4.", "Comprimir vídeo", "Vídeos (*.mp4 *.mkv *.mov *.avi *.webm *.wmv *.m4v)", required_dep="ffmpeg"),
    SimpleToolSpec("vid_extract_audio", "Vídeos e áudios", "Extrair áudio", "Salve apenas o som do vídeo em MP3, M4A ou WAV.", "Extrair áudio", "Vídeos (*.mp4 *.mkv *.mov *.avi *.webm *.wmv *.m4v)", required_dep="ffmpeg", target_choices=("mp3", "m4a", "wav", "flac")),
    SimpleToolSpec("vid_cut", "Vídeos e áudios", "Cortar vídeo", "Recorte um trecho específico escolhendo início e fim.", "Cortar vídeo", "Vídeos (*.mp4 *.mkv *.mov *.avi *.webm)", required_dep="ffmpeg"),
    SimpleToolSpec("aud_cut", "Vídeos e áudios", "Cortar áudio", "Recorte um trecho de uma faixa de áudio.", "Cortar áudio", "Áudios (*.mp3 *.wav *.flac *.m4a *.aac *.ogg *.opus)", required_dep="ffmpeg"),
    SimpleToolSpec("aud_join", "Vídeos e áudios", "Juntar arquivos compatíveis", "Una dois ou mais áudios em sequência em um único arquivo.", "Juntar áudios", "Áudios (*.mp3 *.wav *.flac *.m4a *.aac *.ogg *.opus)", min_files=2, required_dep="ffmpeg", target_choices=("mp3", "wav", "m4a", "flac")),
    SimpleToolSpec("aud_normalize", "Vídeos e áudios", "Normalizar volume", "Equilibre o volume do áudio automaticamente.", "Normalizar volume", "Áudios (*.mp3 *.wav *.flac *.m4a *.aac *.ogg *.opus)", required_dep="ffmpeg"),
    # --- Arquivos compactados ---
    SimpleToolSpec("arc_pack", "Arquivos compactados", "Compactar", "Reúna arquivos em um pacote ZIP, 7Z ou TAR.", "Compactar agora", "Todos os arquivos (*.*)", target_choices=("zip", "7z", "tar")),
    SimpleToolSpec("arc_extract", "Arquivos compactados", "Extrair", "Extraia arquivos compactados com verificação de segurança.", "Extrair agora", "Compactados (*.zip *.7z *.tar *.gz *.bz2 *.xz *.rar)"),
    SimpleToolSpec("arc_verify", "Arquivos compactados", "Verificar integridade", "Confira se o arquivo compactado está íntegro e sem corrupção.", "Verificar agora", "Compactados (*.zip *.7z *.tar *.gz *.bz2 *.xz *.rar)"),
    # --- Documentos ---
    SimpleToolSpec("doc_convert", "Documentos", "Converter documentos", "Converta DOCX, PDF, TXT, Markdown, HTML, ODT ou RTF.", "Converter documento", "Documentos (*.docx *.pdf *.txt *.md *.html *.odt *.rtf)", target_choices=("pdf", "docx", "txt", "html", "md")),
    SimpleToolSpec("sheet_convert", "Documentos", "Converter planilhas", "Converta XLSX, CSV, TSV, JSON ou ODS com proteção segura.", "Converter planilha", "Planilhas (*.xlsx *.csv *.tsv *.json *.ods)", target_choices=("csv", "xlsx", "pdf", "json", "tsv")),
    SimpleToolSpec("pres_convert", "Documentos", "Converter apresentações", "Exporte apresentações PPTX ou ODP para PDF, texto ou imagens.", "Converter apresentação", "Apresentações (*.pptx *.odp)", target_choices=("pdf", "png", "txt")),
    SimpleToolSpec("ebook_convert", "Documentos", "Converter e-books", "Converta EPUB, TXT, HTML ou Markdown sem remover DRM.", "Converter e-book", "E-books (*.epub *.txt *.html *.md)", target_choices=("epub", "pdf", "txt", "html")),
    SimpleToolSpec("sub_convert", "Documentos", "Converter legendas", "Converta legendas entre SRT, VTT, ASS e SSA.", "Converter legenda", "Legendas (*.srt *.vtt *.ass *.ssa)", target_choices=("vtt", "srt", "ass", "ssa")),
)

TOOL_GROUPS: tuple[str, ...] = (
    "PDF",
    "Imagens",
    "Vídeos e áudios",
    "Arquivos compactados",
    "Documentos",
)


class SimpleToolsPage(QWidget):
    """Pagina 'Mais ferramentas' com catalogo agrupado e painel simples funcional por ferramenta."""

    def __init__(
        self,
        ctx: AppContext,
        *,
        on_back: Callable[[], None],
        on_configure_component: Callable[[], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._ctx = ctx
        self._on_back = on_back
        self._on_configure_component = on_configure_component
        self._specs_by_id: dict[str, SimpleToolSpec] = {s.tool_id: s for s in SIMPLE_TOOL_SPECS}
        self._tile_buttons: dict[str, QPushButton] = {}
        self._active_spec: SimpleToolSpec = SIMPLE_TOOL_SPECS[0]

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 12, 20, 10)
        outer.setSpacing(10)

        # Cabecalho
        top = QHBoxLayout()
        self.back_btn = QPushButton(ctx.i18n.t("simple.back"))
        self.back_btn.setObjectName("SubtleLinkButton")
        self.back_btn.clicked.connect(self._on_back)
        self.title_label = QLabel(ctx.i18n.t("simple.tools.title"))
        self.title_label.setObjectName("PageTitle")
        self.subtitle_label = QLabel(ctx.i18n.t("simple.tools.subtitle"))
        self.subtitle_label.setObjectName("PageSubtitle")
        top.addWidget(self.back_btn)
        top.addSpacing(10)
        top.addWidget(self.title_label)
        top.addSpacing(12)
        top.addWidget(self.subtitle_label)
        top.addStretch(1)
        outer.addLayout(top)

        # Corpo dividido: grade de ferramentas à esquerda + workspace simples à direita
        body = QHBoxLayout()
        body.setSpacing(14)

        catalog_scroll = QScrollArea()
        catalog_scroll.setWidgetResizable(True)
        catalog_scroll.setMinimumWidth(330)
        catalog_scroll.setMaximumWidth(440)
        cat_widget = QWidget()
        cat_layout = QVBoxLayout(cat_widget)
        cat_layout.setContentsMargins(0, 0, 6, 0)
        cat_layout.setSpacing(12)

        for group in TOOL_GROUPS:
            grp_title = QLabel(group)
            grp_title.setObjectName("SectionTitle")
            cat_layout.addWidget(grp_title)
            grid = QGridLayout()
            grid.setSpacing(6)
            group_specs = [s for s in SIMPLE_TOOL_SPECS if s.group == group]
            for idx, spec in enumerate(group_specs):
                btn = QPushButton(spec.label)
                btn.setObjectName("ToolTileButton")
                btn.setCursor(Qt.CursorShape.PointingHandCursor)
                btn.setProperty("active", False)
                btn.clicked.connect(lambda _=False, sid=spec.tool_id: self.select_tool(sid))
                self._tile_buttons[spec.tool_id] = btn
                grid.addWidget(btn, idx // 2, idx % 2)
            cat_layout.addLayout(grid)

        cat_layout.addStretch(1)
        catalog_scroll.setWidget(cat_widget)
        body.addWidget(catalog_scroll)

        # Painel de execucao da ferramenta selecionada
        work_card = QFrame()
        work_card.setObjectName("Card")
        wl = QVBoxLayout(work_card)
        wl.setContentsMargins(18, 16, 18, 16)
        wl.setSpacing(10)

        self.tool_title_label = QLabel("")
        self.tool_title_label.setStyleSheet("font-size: 18px; font-weight: 700;")
        self.tool_desc_label = QLabel("")
        self.tool_desc_label.setObjectName("PageSubtitle")
        self.tool_desc_label.setWordWrap(True)
        wl.addWidget(self.tool_title_label)
        wl.addWidget(self.tool_desc_label)

        # Aviso contextual caso componente opcional seja necessario
        self.missing_dep_frame = QFrame()
        self.missing_dep_frame.setVisible(False)
        mdl = QHBoxLayout(self.missing_dep_frame)
        mdl.setContentsMargins(0, 0, 0, 0)
        self.missing_dep_label = QLabel(ctx.i18n.t("simple.tools.missing_component"))
        self.missing_dep_label.setObjectName("WarningBanner")
        self.missing_dep_label.setWordWrap(True)
        self.configure_dep_btn = QPushButton(ctx.i18n.t("simple.tools.configure_component"))
        self.configure_dep_btn.clicked.connect(self._on_configure_component)
        mdl.addWidget(self.missing_dep_label, stretch=1)
        mdl.addWidget(self.configure_dep_btn)
        wl.addWidget(self.missing_dep_frame)

        self.drop_list = FileDropListWidget(hint_text="Arraste seus arquivos aqui ou clique em Adicionar")
        wl.addWidget(self.drop_list, stretch=1)

        # Controles contextuais minimos (mostrados apenas quando a ferramenta precisa!)
        self.options_row = QWidget()
        orl = QHBoxLayout(self.options_row)
        orl.setContentsMargins(0, 0, 0, 0)
        orl.setSpacing(10)

        self.target_label = QLabel("Formato:")
        self.target_combo = QComboBox()
        self.target_combo.setMinimumWidth(110)

        self.param1_label = QLabel("Início:")
        self.param1_edit = QLineEdit()
        self.param1_edit.setMaximumWidth(120)

        self.param2_label = QLabel("Fim:")
        self.param2_edit = QLineEdit()
        self.param2_edit.setMaximumWidth(120)

        self.width_label = QLabel("Largura:")
        self.width_spin = QSpinBox()
        self.width_spin.setRange(16, 12000)
        self.width_spin.setValue(1280)
        self.width_spin.setSuffix(" px")

        self.height_label = QLabel("Altura:")
        self.height_spin = QSpinBox()
        self.height_spin.setRange(16, 12000)
        self.height_spin.setValue(720)
        self.height_spin.setSuffix(" px")

        for w in (
            self.target_label,
            self.target_combo,
            self.param1_label,
            self.param1_edit,
            self.param2_label,
            self.param2_edit,
            self.width_label,
            self.width_spin,
            self.height_label,
            self.height_spin,
        ):
            orl.addWidget(w)
        orl.addStretch(1)
        wl.addWidget(self.options_row)

        self.output_picker = OutputDirPicker(ctx.default_output_dir, label_text=ctx.i18n.t("common.output_dir") + ":")
        wl.addWidget(self.output_picker)

        act_row = QHBoxLayout()
        act_row.addStretch(1)
        self.run_btn = QPushButton("Executar")
        self.run_btn.setObjectName("PrimaryButton")
        self.run_btn.setMinimumHeight(40)
        self.run_btn.setMinimumWidth(180)
        self.run_btn.clicked.connect(self.run_active_tool)
        act_row.addWidget(self.run_btn)
        wl.addLayout(act_row)

        body.addWidget(work_card, stretch=1)
        outer.addLayout(body, stretch=1)

        self.select_tool(SIMPLE_TOOL_SPECS[0].tool_id)

    def select_tool(self, tool_id: str) -> None:
        spec = self._specs_by_id.get(tool_id)
        if spec is None:
            return
        self._active_spec = spec
        for tid, btn in self._tile_buttons.items():
            btn.setProperty("active", tid == tool_id)
            btn.style().unpolish(btn)
            btn.style().polish(btn)

        self.tool_title_label.setText(spec.label)
        self.tool_desc_label.setText(spec.description)
        self.run_btn.setText(spec.action_label)
        self.drop_list.set_file_filter(spec.file_filter)

        # Componente opcional/necessario
        dep_missing = False
        if spec.required_dep:
            info = self._ctx.dep_manager.get_cached_or_detect(spec.required_dep)
            dep_missing = not info.is_available
        self.missing_dep_frame.setVisible(dep_missing)
        self.run_btn.setEnabled(not dep_missing)

        # Mostra somente controles relevantes para a ferramenta atual
        has_targets = bool(spec.target_choices)
        self.target_label.setVisible(has_targets)
        self.target_combo.setVisible(has_targets)
        self.target_combo.clear()
        for fmt in spec.target_choices:
            self.target_combo.addItem(fmt.upper(), fmt)

        show_cut = tool_id in {"vid_cut", "aud_cut"}
        show_pages = tool_id == "pdf_split"
        show_dims = tool_id in {"img_resize", "img_crop"}
        show_ocr_lang = tool_id == "pdf_ocr"

        self.param1_label.setVisible(show_cut or show_pages or show_ocr_lang)
        self.param1_edit.setVisible(show_cut or show_pages or show_ocr_lang)
        self.param2_label.setVisible(show_cut)
        self.param2_edit.setVisible(show_cut)

        if show_cut:
            self.param1_label.setText("Início:")
            self.param1_edit.setPlaceholderText("00:00:00")
            self.param1_edit.setText("0")
            self.param2_label.setText("Fim:")
            self.param2_edit.setPlaceholderText("00:00:10")
            self.param2_edit.setText("10")
        elif show_pages:
            self.param1_label.setText("Páginas (opcional):")
            self.param1_edit.setPlaceholderText("Todas ou ex: 1-3")
            self.param1_edit.setText("")
        elif show_ocr_lang:
            self.param1_label.setText("Idioma OCR:")
            self.param1_edit.setPlaceholderText("por+eng")
            self.param1_edit.setText("por+eng")

        self.width_label.setVisible(show_dims)
        self.width_spin.setVisible(show_dims)
        self.height_label.setVisible(show_dims)
        self.height_spin.setVisible(show_dims)
        if tool_id == "img_crop":
            self.width_label.setText("Largura recorte:")
            self.height_label.setText("Altura recorte:")
            self.width_spin.setValue(400)
            self.height_spin.setValue(400)
        elif tool_id == "img_resize":
            self.width_label.setText("Largura máx.:")
            self.height_label.setText("Altura máx.:")
            self.width_spin.setValue(1280)
            self.height_spin.setValue(720)

        self.options_row.setVisible(has_targets or show_cut or show_pages or show_dims or show_ocr_lang)

    def run_active_tool(self) -> None:
        spec = self._active_spec
        files = self.drop_list.files()
        if len(files) < spec.min_files:
            msg = (
                f"Adicione ao menos {spec.min_files} arquivo(s) para usar '{spec.label}'."
            )
            QMessageBox.warning(self, spec.label, msg)
            return

        out_dir = self.output_picker.current_dir()
        tid = spec.tool_id
        cs = self._ctx.conversion_service

        if tid == "pdf_merge":
            self._submit(
                "Juntar PDFs",
                TaskType.PDF_TOOL,
                files,
                out_dir,
                "pdf",
                lambda _i, ctx: cs.pdf_engine.merge_pdfs(files, out_dir, {}, ctx),
            )
        elif tid == "pdf_split":
            page_spec = self.param1_edit.text().strip()
            for f in files:
                if page_spec:
                    def _run_extract(_i: TaskItem, ctx: TaskContext, p: Path = f, ps: str = page_spec) -> TaskResult:
                        return cs.pdf_engine.extract_pages(p, out_dir, ps, {}, ctx)

                    self._submit(
                        f"Extrair páginas: {f.name}",
                        TaskType.PDF_TOOL,
                        [f],
                        out_dir,
                        "pdf",
                        _run_extract,
                    )
                else:
                    def _run_split(_i: TaskItem, ctx: TaskContext, p: Path = f) -> TaskResult:
                        return cs.pdf_engine.split_pdf(p, out_dir, {}, ctx)

                    self._submit(
                        f"Dividir PDF: {f.name}",
                        TaskType.PDF_TOOL,
                        [f],
                        out_dir,
                        "pdf",
                        _run_split,
                    )
        elif tid == "pdf_compress":
            for f in files:
                def _run_comp(_i: TaskItem, ctx: TaskContext, p: Path = f) -> TaskResult:
                    return cs.pdf_engine.compress_pdf(p, out_dir, {}, ctx)

                self._submit(
                    f"Comprimir PDF: {f.name}",
                    TaskType.PDF_TOOL,
                    [f],
                    out_dir,
                    "pdf",
                    _run_comp,
                )
        elif tid == "pdf_to_word":
            cs.enqueue_batch(files, out_dir, "docx")
        elif tid == "word_to_pdf":
            cs.enqueue_batch(files, out_dir, "pdf")
        elif tid == "images_to_pdf":
            self._submit(
                f"Imagens para PDF ({len(files)})",
                TaskType.PDF_TOOL,
                files,
                out_dir,
                "pdf",
                lambda _i, ctx: cs.image_engine.images_to_pdf(files, out_dir, {}, ctx),
            )
        elif tid == "pdf_ocr":
            lang = self.param1_edit.text().strip() or "por+eng"
            for f in files:
                def _run_ocr(_i: TaskItem, ctx: TaskContext, p: Path = f, lg: str = lang) -> TaskResult:
                    return cs.ocr_engine.run_ocr(p, out_dir, languages=lg, output_format="txt", ctx=ctx)

                self._submit(
                    f"OCR: {f.name}",
                    TaskType.OCR_TOOL,
                    [f],
                    out_dir,
                    "txt",
                    _run_ocr,
                )
        elif tid == "img_convert":
            dst = str(self.target_combo.currentData() or "jpg")
            cs.enqueue_batch(files, out_dir, dst, options={"quality": 86})
        elif tid == "img_resize":
            w, h = self.width_spin.value(), self.height_spin.value()
            for f in files:
                dst = normalize_ext(f.suffix) or "png"
                cs.enqueue_conversion(
                    f,
                    out_dir,
                    dst,
                    options={"width": w, "height": h, "keep_aspect": True, "suffix_tag": "_redim"},
                    task_type=TaskType.IMAGE_TOOL,
                )
        elif tid == "img_compress":
            for f in files:
                ext = normalize_ext(f.suffix)
                dst = ext if ext in {"jpg", "jpeg", "webp", "avif", "png"} else "webp"
                cs.enqueue_conversion(
                    f,
                    out_dir,
                    dst,
                    options={"quality": 72, "suffix_tag": "_comp"},
                    task_type=TaskType.COMPRESSION,
                )
        elif tid == "img_crop":
            w, h = self.width_spin.value(), self.height_spin.value()
            for f in files:
                dst = normalize_ext(f.suffix) or "png"
                cs.enqueue_conversion(
                    f,
                    out_dir,
                    dst,
                    options={"crop_box": (0, 0, w, h), "suffix_tag": "_recorte"},
                    task_type=TaskType.IMAGE_TOOL,
                )
        elif tid == "img_strip_meta":
            for f in files:
                dst = normalize_ext(f.suffix) or "jpg"
                cs.enqueue_conversion(
                    f,
                    out_dir,
                    dst,
                    options={"strip_exif": True, "suffix_tag": "_sem_meta"},
                    task_type=TaskType.IMAGE_TOOL,
                )
        elif tid == "img_ico":
            cs.enqueue_batch(files, out_dir, "ico", task_type=TaskType.IMAGE_TOOL)
        elif tid == "vid_compress":
            cs.enqueue_batch(
                files,
                out_dir,
                "mp4",
                options={
                    "crf": 28,
                    "max_height": 720,
                    "audio_bitrate_kbps": 128,
                    "hardware_backend": HardwareBackend.AUTO.value,
                    "allow_cpu_fallback": True,
                    "suffix_tag": "_comp",
                },
                task_type=TaskType.COMPRESSION,
            )
        elif tid == "vid_extract_audio":
            dst = str(self.target_combo.currentData() or "mp3")
            cs.enqueue_batch(files, out_dir, dst, options={"audio_bitrate_kbps": 192}, task_type=TaskType.MEDIA_TOOL)
        elif tid == "vid_cut":
            st, en = self.param1_edit.text().strip(), self.param2_edit.text().strip()
            for f in files:
                cs.enqueue_conversion(
                    f,
                    out_dir,
                    "mp4",
                    options={"start_time": st, "end_time": en, "suffix_tag": "_corte", "allow_cpu_fallback": True},
                    task_type=TaskType.MEDIA_TOOL,
                )
        elif tid == "aud_cut":
            st, en = self.param1_edit.text().strip(), self.param2_edit.text().strip()
            for f in files:
                dst = normalize_ext(f.suffix) or "mp3"
                cs.enqueue_conversion(
                    f,
                    out_dir,
                    dst,
                    options={"start_time": st, "end_time": en, "suffix_tag": "_corte"},
                    task_type=TaskType.MEDIA_TOOL,
                )
        elif tid == "aud_join":
            dst = str(self.target_combo.currentData() or "mp3")
            self._submit(
                f"Juntar {len(files)} áudios",
                TaskType.MEDIA_TOOL,
                files,
                out_dir,
                dst,
                lambda _i, ctx: cs.audio_engine.join_audio_files(files, out_dir, dst, {}, ctx),
            )
        elif tid == "aud_normalize":
            for f in files:
                dst = normalize_ext(f.suffix) or "mp3"
                cs.enqueue_conversion(
                    f,
                    out_dir,
                    dst,
                    options={"normalize": True, "suffix_tag": "_norm"},
                    task_type=TaskType.MEDIA_TOOL,
                )
        elif tid == "arc_pack":
            dst = str(self.target_combo.currentData() or "zip")
            self._submit(
                f"Compactar ({dst.upper()})",
                TaskType.ARCHIVE_TOOL,
                files,
                out_dir,
                dst,
                lambda _i, ctx: cs.archive_engine.create_archive(files, out_dir, dst, {}, ctx),
            )
        elif tid == "arc_extract":
            for f in files:
                def _run_arc_extract(_i: TaskItem, ctx: TaskContext, p: Path = f) -> TaskResult:
                    return cs.archive_engine.extract_archive(p, out_dir, {}, ctx)

                self._submit(
                    f"Extrair: {f.name}",
                    TaskType.ARCHIVE_TOOL,
                    [f],
                    out_dir,
                    "",
                    _run_arc_extract,
                )
        elif tid == "arc_verify":
            msgs: list[str] = []
            for f in files:
                ok, msg = cs.archive_engine.verify_integrity(f)
                msgs.append(f"{f.name}: {'OK' if ok else 'Problema'} — {msg}")
            QMessageBox.information(self, "Verificação de integridade", "\n".join(msgs))
        elif tid in {"doc_convert", "sheet_convert", "pres_convert", "ebook_convert", "sub_convert"}:
            dst = str(self.target_combo.currentData() or "")
            if dst:
                cs.enqueue_batch(files, out_dir, dst)

    def _submit(
        self,
        title: str,
        task_type: TaskType,
        sources: list[Path],
        out_dir: Path,
        target_fmt: str,
        runner: Callable[[TaskItem, TaskContext], TaskResult],
    ) -> None:
        task = TaskItem(
            title=title,
            task_type=task_type,
            source_paths=list(sources),
            output_dir=out_dir,
            target_format=target_fmt,
        )
        self._ctx.task_manager.submit(task, runner)

    def retranslate(self) -> None:
        i18n = self._ctx.i18n
        self.back_btn.setText(i18n.t("simple.back"))
        self.title_label.setText(i18n.t("simple.tools.title"))
        self.subtitle_label.setText(i18n.t("simple.tools.subtitle"))
        self.missing_dep_label.setText(i18n.t("simple.tools.missing_component"))
        self.configure_dep_btn.setText(i18n.t("simple.tools.configure_component"))
