"""Pagina 1: Inicio — Acesso rapido, atalhos populares, tarefas recentes e estado das dependencias."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from mediaforge import __version__
from mediaforge.models.dependency import DependencyInfo, DependencyTier
from mediaforge.services.app_context import AppContext
from mediaforge.ui.widgets.page_header import PageHeader
from mediaforge.workers.qt_bridge import run_in_background


class HomePage(QWidget):
    """Tela inicial enxuta com atalhos reais e monitoramento do ambiente local."""

    def __init__(
        self,
        ctx: AppContext,
        on_navigate: Callable[[str], None],
        on_quick_preset: Callable[[str], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._ctx = ctx
        self._on_navigate = on_navigate
        self._on_quick_preset = on_quick_preset

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(4, 4, 4, 12)
        layout.setSpacing(14)

        mode_text = "Modo Portátil" if ctx.paths.is_portable else "Modo Instalado"
        self.header = PageHeader(
            f"MediaForge {__version__}",
            f"{ctx.i18n.t('home.welcome')} • {mode_text}",
            safety_notice=ctx.i18n.t("common.preserve_originals_notice"),
        )
        layout.addWidget(self.header)

        # 1. Cartoes de acesso rapido as ferramentas principais
        quick_card = QFrame()
        quick_card.setObjectName("Card")
        ql = QVBoxLayout(quick_card)
        ql.setContentsMargins(14, 12, 14, 14)
        ql.setSpacing(10)
        q_title = QLabel(ctx.i18n.t("home.quick_access"))
        q_title.setObjectName("SectionTitle")
        ql.addWidget(q_title)

        grid = QGridLayout()
        grid.setSpacing(10)
        quick_items = [
            ("Converter arquivos", "Vídeos, áudios, imagens, docs e mais", "converter"),
            ("Baixar mídia (yt-dlp)", "YouTube, playlists e URLs autorizadas", "downloads"),
            ("Comprimir arquivos", "Reduza tamanho de vídeo, áudio, imagem e PDF", "compressor"),
            ("Ferramentas PDF && OCR", "Juntar, dividir, marca-d'água, senha e OCR", "pdf"),
            ("Ferramentas de imagem", "Resize, recorte, EXIF, ICO, GIF e SVG", "images"),
            ("Arquivos compactados", "ZIP, 7Z, TAR/GZ com proteção Zip Slip", "archives"),
        ]
        for idx, (label, desc, route) in enumerate(quick_items):
            btn = QPushButton(f"{label}\n{desc}")
            btn.setMinimumHeight(64)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _=False, r=route: self._on_navigate(r))
            grid.addWidget(btn, idx // 3, idx % 3)
        ql.addLayout(grid)
        layout.addWidget(quick_card)

        # 2. Atalhos para conversoes populares (abre o Conversor com preset aplicado)
        popular_card = QFrame()
        popular_card.setObjectName("Card")
        pl = QVBoxLayout(popular_card)
        pl.setContentsMargins(14, 12, 14, 14)
        pl.setSpacing(8)
        p_title = QLabel(ctx.i18n.t("home.popular_shortcuts"))
        p_title.setObjectName("SectionTitle")
        pl.addWidget(p_title)

        pop_row = QHBoxLayout()
        pop_row.setSpacing(8)
        shortcuts = [
            ("MP4 compatível", "video_mp4_compatible"),
            ("Vídeo WhatsApp", "video_whatsapp"),
            ("Extrair MP3 192 kbps", "audio_mp3_192"),
            ("Imagem WebP otimizada", "image_web"),
            ("Ícone Windows (.ico)", "image_windows_icon"),
        ]
        for text, preset_id in shortcuts:
            b = QPushButton(text)
            b.clicked.connect(lambda _=False, pid=preset_id: self._on_quick_preset(pid))
            pop_row.addWidget(b)
        pop_row.addStretch(1)
        pl.addLayout(pop_row)
        layout.addWidget(popular_card)

        # 3. Duas colunas inferiores: Estado das dependencias + Tarefas recentes
        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(12)

        # Dependencias
        dep_card = QFrame()
        dep_card.setObjectName("Card")
        dl = QVBoxLayout(dep_card)
        dl.setContentsMargins(14, 12, 14, 14)
        dep_head = QHBoxLayout()
        dep_title = QLabel(ctx.i18n.t("home.dependencies_status"))
        dep_title.setObjectName("SectionTitle")
        dep_head.addWidget(dep_title)
        dep_head.addStretch(1)
        self.refresh_deps_btn = QPushButton("Verificar")
        self.manage_deps_btn = QPushButton("Gerenciar")
        dep_head.addWidget(self.refresh_deps_btn)
        dep_head.addWidget(self.manage_deps_btn)
        dl.addLayout(dep_head)

        self.deps_list = QListWidget()
        self.deps_list.setMinimumHeight(150)
        dl.addWidget(self.deps_list)
        bottom_row.addWidget(dep_card, stretch=1)

        # Tarefas recentes
        recent_card = QFrame()
        recent_card.setObjectName("Card")
        rl = QVBoxLayout(recent_card)
        rl.setContentsMargins(14, 12, 14, 14)
        rec_head = QHBoxLayout()
        rec_title = QLabel(ctx.i18n.t("home.recent_tasks"))
        rec_title.setObjectName("SectionTitle")
        rec_head.addWidget(rec_title)
        rec_head.addStretch(1)
        self.active_badge = QLabel("0 ativa(s)")
        self.active_badge.setObjectName("MutedText")
        rec_head.addWidget(self.active_badge)
        open_hist_btn = QPushButton("Ver histórico")
        open_hist_btn.clicked.connect(lambda: self._on_navigate("history"))
        rec_head.addWidget(open_hist_btn)
        rl.addLayout(rec_head)

        self.recent_list = QListWidget()
        self.recent_list.setMinimumHeight(150)
        rl.addWidget(self.recent_list)
        bottom_row.addWidget(recent_card, stretch=1)

        layout.addLayout(bottom_row)
        layout.addStretch(1)

        scroll.setWidget(content)
        outer.addWidget(scroll)

        self.refresh_deps_btn.clicked.connect(self.refresh_dependencies_async)
        self.manage_deps_btn.clicked.connect(lambda: self._on_navigate("settings"))

        self.refresh_recent_tasks()

    def refresh_recent_tasks(self) -> None:
        """Atualiza lista de tarefas recentes e contador de operacoes ativas."""
        active = self._ctx.task_manager.active_count()
        self.active_badge.setText(f"{active} operação(ões) ativa(s)")
        self.recent_list.clear()
        entries = self._ctx.history_repo.list_entries(limit=10)
        if not entries:
            self.recent_list.addItem(QListWidgetItem("Nenhuma operação registrada ainda."))
            return
        for entry in entries:
            icon = "✓" if entry.state == "completed" else "✕" if entry.state == "error" else "•"
            text = f"{icon} {entry.title} — {entry.summary or entry.error_message or entry.state}"
            self.recent_list.addItem(QListWidgetItem(text))

    def refresh_dependencies_async(self) -> None:
        """Executa deteccao de dependencias em background para nao travar a UI."""
        self.refresh_deps_btn.setEnabled(False)
        self.deps_list.clear()
        self.deps_list.addItem(QListWidgetItem("Verificando dependências locais..."))

        def _done(results: dict[str, DependencyInfo]) -> None:
            self._render_dependencies(results)

        def _err(exc: Exception) -> None:
            self.deps_list.clear()
            self.deps_list.addItem(QListWidgetItem(f"Erro ao verificar dependências: {exc}"))

        run_in_background(
            self._ctx.dep_manager.detect_all,
            on_success=_done,
            on_error=_err,
            on_finished=lambda: self.refresh_deps_btn.setEnabled(True),
        )

    def _render_dependencies(self, results: dict[str, DependencyInfo]) -> None:
        self.deps_list.clear()
        for info in results.values():
            tier_label = "Essencial" if info.spec.tier == DependencyTier.ESSENTIAL else "Opcional"
            if info.is_available:
                badge = f"● OK ({info.version})"
            elif info.spec.tier == DependencyTier.ESSENTIAL:
                badge = "▲ Ausente (configurar)"
            else:
                badge = "○ Opcional não instalado"
            item = QListWidgetItem(f"[{tier_label}] {info.spec.display_name}: {badge}")
            item.setToolTip(f"Módulos afetados: {', '.join(info.spec.affected_modules)}")
            self.deps_list.addItem(item)
