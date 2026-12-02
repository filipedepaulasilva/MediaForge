"""Pagina 11: Sobre o MediaForge — identidade, privacidade, licencas e atalhos."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPlainTextEdit, QVBoxLayout, QWidget

from mediaforge import __app_name__, __license__, __slogan__, __version__
from mediaforge.core.constants import APP_REPOSITORY_URL
from mediaforge.services.app_context import AppContext
from mediaforge.ui.widgets.page_header import PageHeader


class AboutPage(QWidget):
    """Informacoes de versao, modo local, garantia de privacidade e licenciamento de terceiros."""

    def __init__(self, ctx: AppContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._ctx = ctx

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 8)
        layout.setSpacing(12)

        self.header = PageHeader(ctx.i18n.t("about.title"), ctx.i18n.t("about.subtitle"))
        layout.addWidget(self.header)

        # Cartao principal com logotipo SVG proprio
        hero = QFrame()
        hero.setObjectName("Card")
        hl = QHBoxLayout(hero)
        hl.setContentsMargins(16, 16, 16, 16)
        hl.setSpacing(16)

        svg_path = Path(__file__).resolve().parents[2] / "resources" / "icons" / "mediaforge.svg"
        if svg_path.is_file():
            logo = QSvgWidget(str(svg_path))
            logo.setFixedSize(72, 72)
            hl.addWidget(logo, alignment=Qt.AlignmentFlag.AlignTop)

        info_col = QVBoxLayout()
        title = QLabel(f"{__app_name__} v{__version__}")
        title.setObjectName("PageTitle")
        slogan = QLabel(__slogan__)
        slogan.setObjectName("PageSubtitle")
        mode = "Portátil" if ctx.paths.is_portable else "Instalado (por usuário)"
        details = QLabel(
            f"Licença do código próprio: {__license__}\n"
            f"Repositório oficial: {APP_REPOSITORY_URL}\n"
            f"Modo de operação: {mode}\n"
            f"Diretório de dados: {ctx.paths.data_dir}\n"
            "Privacidade: 100% local, sem anúncios, sem contas obrigatórias, sem telemetria e sem envio de arquivos."
        )
        details.setWordWrap(True)
        info_col.addWidget(title)
        info_col.addWidget(slogan)
        info_col.addWidget(details)
        hl.addLayout(info_col, stretch=1)
        layout.addWidget(hero)

        # Licencas de terceiros e atalhos
        notices = QPlainTextEdit()
        notices.setReadOnly(True)
        notices_file = ctx.paths.root_dir / "THIRD_PARTY_NOTICES.md"
        if notices_file.is_file():
            notices.setPlainText(notices_file.read_text(encoding="utf-8"))
        else:
            notices.setPlainText(
                "Componentes de terceiros e licenças:\n"
                "- PySide6 / Qt for Python: LGPL-3.0-only (empacotado em modo --onedir permitindo substituição das DLLs Qt).\n"
                "- FFmpeg / FFprobe: LGPL-2.1+ (build LGPL) ou GPL-3.0 conforme build selecionado pelo usuário.\n"
                "- yt-dlp e yt-dlp-ejs: Unlicense / MIT / ISC.\n"
                "- Deno: MIT License.\n"
                "- Pillow, pillow-heif, pypdf, pypdfium2, ReportLab, python-docx, openpyxl, python-pptx, pysubs2: licenças permissivas (MIT/BSD/Apache-2.0).\n"
                "- py7zr: LGPL-2.1-or-later.\n\n"
                "Atalhos de teclado:\n"
                "- Ctrl+1 .. Ctrl+9: Navegar entre telas\n"
                "- Ctrl+, : Configurações\n"
                "- F1 : Sobre\n"
            )
        layout.addWidget(notices, stretch=1)
