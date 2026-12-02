"""Pagina 5: Ferramentas PDF completas (Secao 9) + OCR Tesseract (pt/en)."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from mediaforge.core.constants import TaskType
from mediaforge.core.errors import MediaForgeError
from mediaforge.models.task import TaskItem, TaskResult
from mediaforge.services.app_context import AppContext
from mediaforge.services.task_manager import TaskContext
from mediaforge.ui.widgets.file_drop_zone import FileDropListWidget
from mediaforge.ui.widgets.output_dir_picker import OutputDirPicker
from mediaforge.ui.widgets.page_header import PageHeader
from mediaforge.utilities.formatters import format_bytes


class PdfToolsPage(QWidget):
    """Modulo dedicado a todas as operacoes de PDF e OCR."""

    def __init__(self, ctx: AppContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._ctx = ctx

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 8)
        layout.setSpacing(10)

        self.header = PageHeader(
            ctx.i18n.t("pdf.title"),
            ctx.i18n.t("pdf.subtitle"),
            safety_notice=ctx.i18n.t("common.preserve_originals_notice"),
        )
        layout.addWidget(self.header)

        self.drop_list = FileDropListWidget(
            file_filter="Arquivos PDF e Imagens (*.pdf *.png *.jpg *.jpeg *.tiff)",
            allowed_extensions={"pdf", "png", "jpg", "jpeg", "tiff", "bmp", "webp"},
            hint_text="Arraste um ou mais PDFs (ou imagens para OCR / Imagens → PDF)",
        )
        layout.addWidget(self.drop_list)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_organize_tab(), "Juntar / Dividir / Páginas")
        self.tabs.addTab(self._build_transform_tab(), "Rotacionar / Marca-d'água / Comprimir")
        self.tabs.addTab(self._build_export_tab(), "Imagens / Texto / Proteção")
        self.tabs.addTab(self._build_ocr_tab(), "OCR (Digitalizados)")
        layout.addWidget(self.tabs)

        self.output_picker = OutputDirPicker(ctx.default_output_dir)
        layout.addWidget(self.output_picker)

    def _build_organize_tab(self) -> QWidget:
        tab = QWidget()
        v = QVBoxLayout(tab)
        form = QFormLayout()
        self.page_spec_edit = QLineEdit()
        self.page_spec_edit.setPlaceholderText("Ex.: 1-3,5 (para extrair/remover) ou 3,2,1 (reordenar)")
        self.split_pages_spin = QSpinBox()
        self.split_pages_spin.setRange(1, 500)
        self.split_pages_spin.setValue(1)
        self.pdf_open_pwd = QLineEdit()
        self.pdf_open_pwd.setEchoMode(QLineEdit.EchoMode.Password)
        self.pdf_open_pwd.setPlaceholderText("Opcional: senha se o PDF de entrada for protegido")
        form.addRow("Páginas / ordem:", self.page_spec_edit)
        form.addRow("Dividir a cada N páginas:", self.split_pages_spin)
        form.addRow("Senha de abertura (se houver):", self.pdf_open_pwd)
        v.addLayout(form)

        row = QHBoxLayout()
        merge_btn = QPushButton("Juntar PDFs")
        merge_btn.setObjectName("PrimaryButton")
        split_btn = QPushButton("Dividir PDF")
        extract_btn = QPushButton("Extrair páginas")
        reorder_btn = QPushButton("Reordenar páginas")
        remove_btn = QPushButton("Remover páginas")
        for b in (merge_btn, split_btn, extract_btn, reorder_btn, remove_btn):
            row.addWidget(b)
        v.addLayout(row)

        merge_btn.clicked.connect(self._run_merge)
        split_btn.clicked.connect(self._run_split)
        extract_btn.clicked.connect(self._run_extract)
        reorder_btn.clicked.connect(self._run_reorder)
        remove_btn.clicked.connect(self._run_remove)
        return tab

    def _build_transform_tab(self) -> QWidget:
        tab = QWidget()
        v = QVBoxLayout(tab)
        form = QFormLayout()
        self.rotate_combo = QComboBox()
        self.rotate_combo.addItem("90° horário", 90)
        self.rotate_combo.addItem("180°", 180)
        self.rotate_combo.addItem("270° (90° anti-horário)", 270)
        self.watermark_edit = QLineEdit()
        self.watermark_edit.setPlaceholderText("Ex.: CONFIDENCIAL ou RASCUNHO")
        self.numbering_template = QLineEdit("{n} / {total}")
        form.addRow("Rotação:", self.rotate_combo)
        form.addRow("Texto da marca-d'água:", self.watermark_edit)
        form.addRow("Formato da numeração:", self.numbering_template)
        v.addLayout(form)

        row = QHBoxLayout()
        rot_btn = QPushButton("Rotacionar páginas")
        wm_btn = QPushButton("Aplicar marca-d'água")
        num_btn = QPushButton("Adicionar numeração")
        comp_btn = QPushButton("Comprimir PDF")
        comp_btn.setObjectName("PrimaryButton")
        for b in (rot_btn, wm_btn, num_btn, comp_btn):
            row.addWidget(b)
        v.addLayout(row)

        rot_btn.clicked.connect(self._run_rotate)
        wm_btn.clicked.connect(self._run_watermark)
        num_btn.clicked.connect(self._run_numbering)
        comp_btn.clicked.connect(self._run_compress)
        return tab

    def _build_export_tab(self) -> QWidget:
        tab = QWidget()
        v = QVBoxLayout(tab)
        form = QFormLayout()
        self.img_fmt_combo = QComboBox()
        self.img_fmt_combo.addItems(["png", "jpg"])
        self.dpi_spin = QSpinBox()
        self.dpi_spin.setRange(72, 300)
        self.dpi_spin.setValue(150)
        self.protect_pwd_edit = QLineEdit()
        self.protect_pwd_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.protect_pwd_edit.setPlaceholderText("Senha para proteger PDF com AES-256")
        form.addRow("Formato PDF → Imagens:", self.img_fmt_combo)
        form.addRow("DPI de renderização:", self.dpi_spin)
        form.addRow("Nova senha (proteção):", self.protect_pwd_edit)
        v.addLayout(form)

        row = QHBoxLayout()
        pdf2img_btn = QPushButton("PDF → Imagens")
        img2pdf_btn = QPushButton("Imagens → PDF")
        txt_btn = QPushButton("Extrair texto")
        prot_btn = QPushButton("Proteger por senha")
        props_btn = QPushButton("Consultar propriedades")
        for b in (pdf2img_btn, img2pdf_btn, txt_btn, prot_btn, props_btn):
            row.addWidget(b)
        v.addLayout(row)

        pdf2img_btn.clicked.connect(self._run_pdf_to_images)
        img2pdf_btn.clicked.connect(self._run_images_to_pdf)
        txt_btn.clicked.connect(self._run_extract_text)
        prot_btn.clicked.connect(self._run_protect)
        props_btn.clicked.connect(self._show_properties)
        return tab

    def _build_ocr_tab(self) -> QWidget:
        tab = QWidget()
        v = QVBoxLayout(tab)
        self.ocr_status_label = QLabel("")
        self.ocr_status_label.setWordWrap(True)
        v.addWidget(self.ocr_status_label)

        form = QFormLayout()
        self.ocr_lang_combo = QComboBox()
        self.ocr_lang_combo.setEditable(True)
        self.ocr_lang_combo.addItems(["por+eng", "por", "eng", "spa", "fra"])
        self.ocr_out_combo = QComboBox()
        self.ocr_out_combo.addItem("Texto pesquisável (.txt)", "txt")
        self.ocr_out_combo.addItem("PDF pesquisável (.pdf)", "pdf")
        form.addRow("Idiomas OCR:", self.ocr_lang_combo)
        form.addRow("Formato de saída:", self.ocr_out_combo)
        v.addLayout(form)

        row = QHBoxLayout()
        self.ocr_run_btn = QPushButton("Executar OCR")
        self.ocr_run_btn.setObjectName("PrimaryButton")
        row.addWidget(self.ocr_run_btn)
        row.addStretch(1)
        v.addLayout(row)

        self.ocr_run_btn.clicked.connect(self._run_ocr)
        self.refresh_ocr_availability()
        return tab

    def refresh_ocr_availability(self) -> None:
        info = self._ctx.dep_manager.get_cached_or_detect("tesseract")
        if info.is_available:
            self.ocr_status_label.setText(f"Tesseract OCR disponível ({info.version}).")
            self.ocr_run_btn.setEnabled(True)
        else:
            self.ocr_status_label.setText(
                "Tesseract OCR (ferramenta opcional) não instalado. As demais ferramentas PDF continuam 100% funcionais."
            )
            self.ocr_run_btn.setEnabled(False)

    def _first_pdf(self) -> list:
        pdfs = [p for p in self.drop_list.files() if p.suffix.lower() == ".pdf"]
        if not pdfs:
            QMessageBox.warning(self, "Ferramentas PDF", "Adicione ao menos um arquivo PDF na lista.")
        return pdfs

    def _pwd(self) -> str | None:
        val = self.pdf_open_pwd.text()
        return val if val else None

    def _submit_pdf_task(self, title: str, fn: object) -> None:
        task = TaskItem(
            title=title,
            task_type=TaskType.PDF_TOOL,
            source_paths=self.drop_list.files(),
            output_dir=self.output_picker.current_dir(),
            target_format="pdf",
        )
        self._ctx.task_manager.submit(task, fn)  # type: ignore[arg-type]

    def _run_merge(self) -> None:
        pdfs = self._first_pdf()
        if len(pdfs) < 2:
            QMessageBox.warning(self, "Juntar PDFs", "Adicione ao menos 2 arquivos PDF.")
            return
        out_dir = self.output_picker.current_dir()
        pwd = self._pwd()
        self._submit_pdf_task(
            f"Juntar {len(pdfs)} PDFs",
            lambda _i, c: self._ctx.conversion_service.pdf_engine.merge_pdfs(pdfs, out_dir, {"password": pwd}, c),
        )

    def _run_split(self) -> None:
        pdfs = self._first_pdf()
        if not pdfs:
            return
        out_dir = self.output_picker.current_dir()
        ppf = self.split_pages_spin.value()
        pwd = self._pwd()
        self._submit_pdf_task(
            f"Dividir {pdfs[0].name}",
            lambda _i, c: self._ctx.conversion_service.pdf_engine.split_pdf(
                pdfs[0], out_dir, {"pages_per_file": ppf, "password": pwd}, c
            ),
        )

    def _run_extract(self) -> None:
        pdfs = self._first_pdf()
        if not pdfs:
            return
        spec = self.page_spec_edit.text().strip()
        if not spec:
            QMessageBox.warning(self, "Extrair páginas", "Informe as páginas (ex.: 1-3,5).")
            return
        out_dir = self.output_picker.current_dir()
        pwd = self._pwd()
        self._submit_pdf_task(
            f"Extrair páginas de {pdfs[0].name}",
            lambda _i, c: self._ctx.conversion_service.pdf_engine.extract_pages(
                pdfs[0], out_dir, spec, {"password": pwd}, c
            ),
        )

    def _run_reorder(self) -> None:
        pdfs = self._first_pdf()
        if not pdfs:
            return
        raw = self.page_spec_edit.text().strip()
        try:
            order = [int(x.strip()) for x in raw.split(",") if x.strip()]
        except ValueError:
            QMessageBox.warning(self, "Reordenar", "Informe os números separados por vírgula (ex.: 3,1,2).")
            return
        if not order:
            QMessageBox.warning(self, "Reordenar", "Informe a nova ordem das páginas (ex.: 2,1).")
            return
        out_dir = self.output_picker.current_dir()
        pwd = self._pwd()
        self._submit_pdf_task(
            f"Reordenar {pdfs[0].name}",
            lambda _i, c: self._ctx.conversion_service.pdf_engine.reorder_pages(
                pdfs[0], out_dir, order, {"password": pwd}, c
            ),
        )

    def _run_remove(self) -> None:
        pdfs = self._first_pdf()
        if not pdfs:
            return
        spec = self.page_spec_edit.text().strip()
        if not spec:
            QMessageBox.warning(self, "Remover páginas", "Informe quais páginas remover (ex.: 2,4).")
            return
        out_dir = self.output_picker.current_dir()
        pwd = self._pwd()
        self._submit_pdf_task(
            f"Remover páginas de {pdfs[0].name}",
            lambda _i, c: self._ctx.conversion_service.pdf_engine.remove_pages(
                pdfs[0], out_dir, spec, {"password": pwd}, c
            ),
        )

    def _run_rotate(self) -> None:
        pdfs = self._first_pdf()
        if not pdfs:
            return
        angle = int(self.rotate_combo.currentData() or 90)
        spec = self.page_spec_edit.text().strip()
        out_dir = self.output_picker.current_dir()
        pwd = self._pwd()
        self._submit_pdf_task(
            f"Rotacionar {pdfs[0].name} ({angle}°)",
            lambda _i, c: self._ctx.conversion_service.pdf_engine.rotate_pages(
                pdfs[0], out_dir, angle, spec, {"password": pwd}, c
            ),
        )

    def _run_watermark(self) -> None:
        pdfs = self._first_pdf()
        if not pdfs:
            return
        text = self.watermark_edit.text().strip()
        if not text:
            QMessageBox.warning(self, "Marca-d'água", "Digite o texto da marca-d'água.")
            return
        out_dir = self.output_picker.current_dir()
        pwd = self._pwd()
        self._submit_pdf_task(
            f"Marca-d'água em {pdfs[0].name}",
            lambda _i, c: self._ctx.conversion_service.pdf_engine.add_watermark(
                pdfs[0], out_dir, text, {"password": pwd}, c
            ),
        )

    def _run_numbering(self) -> None:
        pdfs = self._first_pdf()
        if not pdfs:
            return
        tpl = self.numbering_template.text().strip() or "{n} / {total}"
        out_dir = self.output_picker.current_dir()
        pwd = self._pwd()
        self._submit_pdf_task(
            f"Numerar {pdfs[0].name}",
            lambda _i, c: self._ctx.conversion_service.pdf_engine.add_page_numbers(
                pdfs[0], out_dir, {"template": tpl, "password": pwd}, c
            ),
        )

    def _run_compress(self) -> None:
        pdfs = self._first_pdf()
        if not pdfs:
            return
        out_dir = self.output_picker.current_dir()
        pwd = self._pwd()
        self._submit_pdf_task(
            f"Comprimir {pdfs[0].name}",
            lambda _i, c: self._ctx.conversion_service.pdf_engine.compress_pdf(
                pdfs[0], out_dir, {"password": pwd}, c
            ),
        )

    def _run_pdf_to_images(self) -> None:
        pdfs = self._first_pdf()
        if not pdfs:
            return
        fmt = self.img_fmt_combo.currentText()
        dpi = self.dpi_spin.value()
        spec = self.page_spec_edit.text().strip()
        out_dir = self.output_picker.current_dir()
        pwd = self._pwd()
        self._submit_pdf_task(
            f"PDF → {fmt.upper()}: {pdfs[0].name}",
            lambda _i, c: self._ctx.conversion_service.pdf_engine.pdf_to_images(
                pdfs[0], out_dir, target_format=fmt, dpi=dpi, page_spec=spec, password=pwd, ctx=c
            ),
        )

    def _run_images_to_pdf(self) -> None:
        imgs = [p for p in self.drop_list.files() if p.suffix.lower() != ".pdf"]
        if not imgs:
            QMessageBox.warning(self, "Imagens → PDF", "Adicione uma ou mais imagens na lista.")
            return
        out_dir = self.output_picker.current_dir()
        self._submit_pdf_task(
            f"{len(imgs)} imagem(ns) → PDF",
            lambda _i, c: self._ctx.conversion_service.image_engine.images_to_pdf(imgs, out_dir, {}, c),
        )

    def _run_extract_text(self) -> None:
        pdfs = self._first_pdf()
        if not pdfs:
            return
        out_dir = self.output_picker.current_dir()
        pwd = self._pwd()
        self._submit_pdf_task(
            f"Extrair texto de {pdfs[0].name}",
            lambda _i, c: self._ctx.conversion_service.pdf_engine.extract_text(
                pdfs[0], out_dir, password=pwd, ctx=c
            ),
        )

    def _run_protect(self) -> None:
        pdfs = self._first_pdf()
        if not pdfs:
            return
        new_pwd = self.protect_pwd_edit.text()
        if not new_pwd:
            QMessageBox.warning(self, "Proteger PDF", "Informe a nova senha no campo de proteção.")
            return
        out_dir = self.output_picker.current_dir()
        cur_pwd = self._pwd()
        self._submit_pdf_task(
            f"Proteger {pdfs[0].name}",
            lambda _i, c: self._ctx.conversion_service.pdf_engine.protect_pdf(
                pdfs[0], out_dir, user_password=new_pwd, current_password=cur_pwd, ctx=c
            ),
        )

    def _show_properties(self) -> None:
        pdfs = self._first_pdf()
        if not pdfs:
            return
        try:
            props = self._ctx.conversion_service.pdf_engine.inspect_properties(pdfs[0], password=self._pwd())
        except MediaForgeError as exc:
            QMessageBox.warning(self, "Propriedades do PDF", exc.user_message)
            return
        msg = (
            f"Arquivo: {props.path.name}\n"
            f"Páginas: {props.page_count}\n"
            f"Tamanho: {format_bytes(props.size_bytes)}\n"
            f"Criptografado: {'Sim' if props.is_encrypted else 'Não'}\n"
            f"Título: {props.title or '—'}\n"
            f"Autor: {props.author or '—'}\n"
            f"Produtor: {props.producer or '—'}"
        )
        QMessageBox.information(self, "Propriedades do PDF", msg)

    def _run_ocr(self) -> None:
        files = self.drop_list.files()
        if not files:
            QMessageBox.warning(self, "OCR", "Adicione um PDF ou imagem para executar OCR.")
            return
        langs = self.ocr_lang_combo.currentText().strip() or "por+eng"
        out_fmt = str(self.ocr_out_combo.currentData() or "txt")
        out_dir = self.output_picker.current_dir()
        pwd = self._pwd()
        task = TaskItem(
            title=f"OCR ({langs}): {files[0].name}",
            task_type=TaskType.OCR_TOOL,
            source_paths=[files[0]],
            output_dir=out_dir,
            target_format=out_fmt,
        )

        def _runner(_item: TaskItem, ctx: TaskContext) -> TaskResult:
            return self._ctx.conversion_service.ocr_engine.run_ocr(
                files[0],
                out_dir,
                languages=langs,
                output_format=out_fmt,
                options={"password": pwd},
                ctx=ctx,
            )

        self._ctx.task_manager.submit(task, _runner)
