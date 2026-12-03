"""Sistema de temas Claro, Escuro e Automatico (Windows 10/11) com identidade propria MediaForge."""

from __future__ import annotations

import os
from dataclasses import dataclass

from PySide6.QtWidgets import QApplication

from mediaforge.core.constants import ThemeMode


@dataclass(frozen=True)
class ThemePalette:
    """Tokens visuais consistentes e acessiveis (contraste >= AA)."""

    name: str
    bg_window: str
    bg_sidebar: str
    bg_surface: str
    bg_surface_alt: str
    bg_input: str
    border: str
    border_strong: str
    text_primary: str
    text_secondary: str
    text_muted: str
    accent: str
    accent_hover: str
    accent_pressed: str
    accent_subtle: str
    spark: str
    success: str
    warning: str
    danger: str
    danger_hover: str


LIGHT_PALETTE = ThemePalette(
    name="light",
    bg_window="#F3F6FA",
    bg_sidebar="#EBF0F7",
    bg_surface="#FFFFFF",
    bg_surface_alt="#F8FAFC",
    bg_input="#FFFFFF",
    border="#D8E1EC",
    border_strong="#B8C7D9",
    text_primary="#0F172A",
    text_secondary="#334155",
    text_muted="#64748B",
    accent="#2563EB",
    accent_hover="#1D4ED8",
    accent_pressed="#1E40AF",
    accent_subtle="#DBEAFE",
    spark="#D97706",
    success="#15803D",
    warning="#B45309",
    danger="#DC2626",
    danger_hover="#B91C1C",
)

DARK_PALETTE = ThemePalette(
    name="dark",
    bg_window="#0F172A",
    bg_sidebar="#111C33",
    bg_surface="#17233B",
    bg_surface_alt="#1E2D4A",
    bg_input="#0F1A2E",
    border="#283A5A",
    border_strong="#3B537D",
    text_primary="#F1F5F9",
    text_secondary="#CBD5E1",
    text_muted="#94A3B8",
    accent="#3B82F6",
    accent_hover="#60A5FA",
    accent_pressed="#2563EB",
    accent_subtle="#1E3A5F",
    spark="#F59E0B",
    success="#22C55E",
    warning="#FBBF24",
    danger="#EF4444",
    danger_hover="#DC2626",
)


def detect_windows_dark_mode() -> bool:
    """Detecta se o Windows 10/11 esta em modo escuro via registro do usuario."""
    if os.name != "nt":
        return False
    try:
        import winreg  # noqa: PLC0415

        key_path = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            val, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
            return int(val) == 0
    except OSError:
        return False


def resolve_palette(theme_mode: str) -> ThemePalette:
    if theme_mode == ThemeMode.DARK.value:
        return DARK_PALETTE
    if theme_mode == ThemeMode.LIGHT.value:
        return LIGHT_PALETTE
    return DARK_PALETTE if detect_windows_dark_mode() else LIGHT_PALETTE


def build_stylesheet(p: ThemePalette) -> str:
    """Gera QSS moderno, responsivo e acessivel a partir da paleta ativa."""
    return f"""
    QMainWindow, QDialog {{
        background-color: {p.bg_window};
        color: {p.text_primary};
        font-family: "Segoe UI Variable Text", "Segoe UI", Arial, sans-serif;
        font-size: 13px;
    }}
    QWidget {{
        color: {p.text_primary};
    }}
    QFrame#Sidebar {{
        background-color: {p.bg_sidebar};
        border-right: 1px solid {p.border};
    }}
    QFrame#TopBar {{
        background-color: {p.bg_surface};
        border-bottom: 1px solid {p.border};
    }}
    QFrame#ModeSwitcher {{
        background-color: {p.bg_surface_alt};
        border: 1px solid {p.border};
        border-radius: 10px;
    }}
    QPushButton#ModeSegmentButton {{
        background-color: transparent;
        color: {p.text_secondary};
        border: none;
        border-radius: 7px;
        padding: 6px 14px;
        font-size: 12px;
        font-weight: 500;
    }}
    QPushButton#ModeSegmentButton:hover {{
        color: {p.text_primary};
    }}
    QPushButton#ModeSegmentButton[active="true"] {{
        background-color: {p.accent};
        color: #FFFFFF;
        font-weight: 600;
    }}
    QPushButton#IconButton {{
        background-color: transparent;
        border: 1px solid transparent;
        border-radius: 8px;
        padding: 6px 10px;
        font-size: 15px;
        color: {p.text_secondary};
    }}
    QPushButton#IconButton:hover {{
        background-color: {p.bg_surface_alt};
        border-color: {p.border};
        color: {p.text_primary};
    }}
    QLabel#HeroPrompt {{
        font-size: 28px;
        font-weight: 700;
        color: {p.text_primary};
    }}
    QPushButton#HeroCard {{
        background-color: {p.bg_surface};
        border: 1px solid {p.border};
        border-radius: 16px;
        padding: 26px 24px;
        text-align: left;
    }}
    QPushButton#HeroCard:hover {{
        background-color: {p.bg_surface_alt};
        border: 2px solid {p.accent};
    }}
    QPushButton#HeroCard:focus {{
        border: 2px solid {p.accent};
    }}
    QPushButton#SubtleLinkButton {{
        background-color: transparent;
        border: 1px solid {p.border};
        border-radius: 10px;
        padding: 9px 18px;
        color: {p.text_secondary};
        font-size: 13px;
        font-weight: 500;
    }}
    QPushButton#SubtleLinkButton:hover {{
        background-color: {p.bg_surface};
        border-color: {p.accent};
        color: {p.text_primary};
    }}
    QPushButton#ToggleChip {{
        background-color: {p.bg_surface_alt};
        border: 1px solid {p.border_strong};
        border-radius: 10px;
        padding: 10px 18px;
        font-size: 14px;
        font-weight: 600;
        color: {p.text_secondary};
    }}
    QPushButton#ToggleChip:checked {{
        background-color: {p.accent_subtle};
        border: 2px solid {p.accent};
        color: {p.accent};
    }}
    QPushButton#ToolTileButton {{
        background-color: {p.bg_surface};
        border: 1px solid {p.border};
        border-radius: 12px;
        padding: 12px 14px;
        text-align: left;
        font-size: 13px;
        font-weight: 500;
    }}
    QPushButton#ToolTileButton:hover {{
        background-color: {p.bg_surface_alt};
        border-color: {p.accent};
    }}
    QPushButton#ToolTileButton[active="true"] {{
        background-color: {p.accent};
        border: 2px solid {p.accent};
        color: #FFFFFF;
        font-weight: 600;
    }}
    QFrame#ResultSuccessCard {{
        background-color: {p.bg_surface};
        border: 1px solid {p.success};
        border-left: 5px solid {p.success};
        border-radius: 12px;
    }}
    QFrame#ResultErrorCard {{
        background-color: {p.bg_surface};
        border: 1px solid {p.danger};
        border-left: 5px solid {p.danger};
        border-radius: 12px;
    }}
    QFrame#SimpleFileRow {{
        background-color: {p.bg_surface};
        border: 1px solid {p.border};
        border-radius: 10px;
    }}
    QLabel#BrandTitle {{
        font-size: 18px;
        font-weight: 700;
        color: {p.text_primary};
    }}
    QLabel#BrandSlogan {{
        font-size: 11px;
        color: {p.text_muted};
    }}
    QLabel#PageTitle {{
        font-size: 22px;
        font-weight: 700;
        color: {p.text_primary};
    }}
    QLabel#PageSubtitle {{
        font-size: 13px;
        color: {p.text_secondary};
    }}
    QLabel#SectionTitle {{
        font-size: 15px;
        font-weight: 600;
        color: {p.text_primary};
    }}
    QLabel#MutedText {{
        color: {p.text_muted};
        font-size: 12px;
    }}
    QLabel#WarningBanner {{
        background-color: {p.bg_surface_alt};
        border: 1px solid {p.warning};
        border-left: 4px solid {p.warning};
        border-radius: 8px;
        padding: 8px 12px;
        color: {p.text_primary};
        font-size: 12px;
    }}
    QLabel#SafetyBanner {{
        background-color: {p.accent_subtle};
        border: 1px solid {p.accent};
        border-radius: 8px;
        padding: 6px 12px;
        color: {p.text_primary};
        font-size: 12px;
    }}
    QFrame#Card {{
        background-color: {p.bg_surface};
        border: 1px solid {p.border};
        border-radius: 12px;
    }}
    QFrame#DropZone {{
        background-color: {p.bg_surface_alt};
        border: 2px dashed {p.border_strong};
        border-radius: 12px;
    }}
    QFrame#DropZone[dragActive="true"] {{
        background-color: {p.accent_subtle};
        border: 2px dashed {p.accent};
    }}
    QPushButton {{
        background-color: {p.bg_surface};
        color: {p.text_primary};
        border: 1px solid {p.border_strong};
        border-radius: 8px;
        padding: 7px 14px;
        font-weight: 500;
    }}
    QPushButton:hover {{
        background-color: {p.bg_surface_alt};
        border-color: {p.accent};
    }}
    QPushButton:focus {{
        border: 2px solid {p.accent};
    }}
    QPushButton:disabled {{
        color: {p.text_muted};
        border-color: {p.border};
    }}
    QPushButton#PrimaryButton {{
        background-color: {p.accent};
        color: #FFFFFF;
        border: 1px solid {p.accent};
        font-weight: 600;
    }}
    QPushButton#PrimaryButton:hover {{
        background-color: {p.accent_hover};
    }}
    QPushButton#PrimaryButton:pressed {{
        background-color: {p.accent_pressed};
    }}
    QPushButton#DangerButton {{
        background-color: {p.danger};
        color: #FFFFFF;
        border: 1px solid {p.danger};
        font-weight: 600;
    }}
    QPushButton#DangerButton:hover {{
        background-color: {p.danger_hover};
    }}
    QPushButton#NavButton {{
        text-align: left;
        background-color: transparent;
        border: none;
        border-radius: 8px;
        padding: 9px 12px;
        font-size: 13px;
        font-weight: 500;
        color: {p.text_secondary};
    }}
    QPushButton#NavButton:hover {{
        background-color: {p.bg_surface_alt};
        color: {p.text_primary};
    }}
    QPushButton#NavButton[active="true"] {{
        background-color: {p.accent_subtle};
        color: {p.accent};
        font-weight: 700;
    }}
    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QTextEdit, QPlainTextEdit {{
        background-color: {p.bg_input};
        color: {p.text_primary};
        border: 1px solid {p.border_strong};
        border-radius: 8px;
        padding: 6px 10px;
        selection-background-color: {p.accent};
        selection-color: #FFFFFF;
    }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QTextEdit:focus {{
        border: 2px solid {p.accent};
    }}
    QComboBox::drop-down {{
        border: none;
        width: 24px;
    }}
    QTableWidget, QListWidget, QTreeWidget {{
        background-color: {p.bg_surface};
        alternate-background-color: {p.bg_surface_alt};
        color: {p.text_primary};
        border: 1px solid {p.border};
        border-radius: 8px;
        gridline-color: {p.border};
    }}
    QHeaderView::section {{
        background-color: {p.bg_surface_alt};
        color: {p.text_secondary};
        border: none;
        border-bottom: 1px solid {p.border};
        padding: 6px 8px;
        font-weight: 600;
    }}
    QProgressBar {{
        background-color: {p.bg_surface_alt};
        border: 1px solid {p.border};
        border-radius: 6px;
        text-align: center;
        height: 18px;
        color: {p.text_primary};
        font-size: 11px;
    }}
    QProgressBar::chunk {{
        background-color: {p.accent};
        border-radius: 5px;
    }}
    QTabWidget::pane {{
        border: 1px solid {p.border};
        border-radius: 10px;
        background-color: {p.bg_surface};
        padding: 8px;
    }}
    QTabBar::tab {{
        background-color: {p.bg_surface_alt};
        color: {p.text_secondary};
        border: 1px solid {p.border};
        border-bottom: none;
        border-top-left-radius: 8px;
        border-top-right-radius: 8px;
        padding: 7px 14px;
        margin-right: 4px;
    }}
    QTabBar::tab:selected {{
        background-color: {p.bg_surface};
        color: {p.accent};
        font-weight: 600;
    }}
    QScrollArea, QScrollArea > QWidget, QScrollArea > QWidget > QWidget {{
        border: none;
        background: transparent;
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: 10px;
        margin: 2px;
    }}
    QScrollBar::handle:vertical {{
        background: {p.border_strong};
        border-radius: 5px;
        min-height: 24px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    """


def apply_theme(app: QApplication, theme_mode: str) -> ThemePalette:
    """Aplica tema visual ao QApplication e retorna a paleta ativa."""
    palette = resolve_palette(theme_mode)
    app.setStyleSheet(build_stylesheet(palette))
    return palette
