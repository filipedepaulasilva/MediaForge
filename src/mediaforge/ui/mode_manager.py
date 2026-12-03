"""Gerenciador de modos de interface (Modo Simples <-> Modo Avancado) com estado compartilhado."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, Signal

from mediaforge.core.constants import HardwareBackend, InterfaceMode, SimpleQualityPreset
from mediaforge.core.format_registry import normalize_ext
from mediaforge.models.download import AnalyzedMedia
from mediaforge.models.settings import AppSettings
from mediaforge.services.app_context import AppContext


def resolve_simple_conversion_options(
    target_ext: str,
    quality_preset: str,
    settings: AppSettings,
) -> dict[str, Any]:
    """Traduz escolhas simples (Alta / Equilibrada / Arquivo menor) em parametros seguros de motor.

    Retorna dicionario novo e imutavel por tarefa: nunca vaza configuracoes avancadas incompativeis
    e nunca expoe jargao tecnico ao usuario comum.
    """
    dst = normalize_ext(target_ext)
    q = (
        quality_preset
        if quality_preset in {p.value for p in SimpleQualityPreset}
        else SimpleQualityPreset.BALANCED.value
    )

    crf_map = {
        SimpleQualityPreset.HIGH.value: 19,
        SimpleQualityPreset.BALANCED.value: 23,
        SimpleQualityPreset.SMALLER.value: 29,
    }
    audio_kbps_map = {
        SimpleQualityPreset.HIGH.value: 320,
        SimpleQualityPreset.BALANCED.value: 192,
        SimpleQualityPreset.SMALLER.value: 128,
    }
    image_quality_map = {
        SimpleQualityPreset.HIGH.value: 94,
        SimpleQualityPreset.BALANCED.value: 84,
        SimpleQualityPreset.SMALLER.value: 68,
    }

    opts: dict[str, Any] = {
        "hardware_backend": HardwareBackend.AUTO.value,
        "allow_cpu_fallback": True,
        "preserve_metadata": settings.preserve_metadata_default,
        "csv_formula_protection": settings.csv_formula_protection,
        "remux": False,
        "simple_quality": q,
    }

    if dst in {"mp4", "mkv", "avi", "mov", "webm", "wmv", "flv", "mpeg", "mpg", "m4v", "ts", "3gp", "ogv"}:
        opts["crf"] = crf_map[q]
        opts["audio_bitrate_kbps"] = audio_kbps_map[q]
        if q == SimpleQualityPreset.SMALLER.value:
            opts["max_height"] = 720
    elif dst in {"mp3", "aac", "m4a", "ogg", "opus", "wma", "ac3"}:
        opts["audio_bitrate_kbps"] = audio_kbps_map[q]
    elif dst in {"jpg", "jpeg", "webp", "avif", "heic", "heif"}:
        opts["quality"] = image_quality_map[q]

    return opts


class InterfaceModeManager(QObject):
    """Controla a alternancia instantanea entre Modo Simples e Modo Avancado preservando contexto."""

    mode_changed = Signal(str)
    shared_files_changed = Signal(list)
    shared_url_changed = Signal(str)

    def __init__(self, ctx: AppContext, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._ctx = ctx
        raw_mode = ctx.settings.ui_mode
        self._mode = (
            InterfaceMode(raw_mode)
            if raw_mode in {m.value for m in InterfaceMode}
            else InterfaceMode.SIMPLE
        )
        self._shared_files: list[Path] = []
        self._shared_url: str = ""
        self._shared_analyzed: AnalyzedMedia | None = None
        self._syncing_files = False
        self._syncing_url = False

    @property
    def current_mode(self) -> InterfaceMode:
        return self._mode

    @property
    def is_simple(self) -> bool:
        return self._mode == InterfaceMode.SIMPLE

    def set_mode(self, mode: InterfaceMode | str, *, persist: bool = True) -> InterfaceMode:
        """Alterna o modo ativo sem reiniciar e persiste a preferencia do usuario."""
        target = (
            mode
            if isinstance(mode, InterfaceMode)
            else (
                InterfaceMode(mode)
                if mode in {m.value for m in InterfaceMode}
                else InterfaceMode.SIMPLE
            )
        )
        if target == self._mode:
            return self._mode

        self._mode = target
        if persist:
            updated = self._ctx.settings.validated()
            updated.ui_mode = target.value
            self._ctx.update_settings(updated)
        self.mode_changed.emit(target.value)
        return self._mode

    def toggle_mode(self) -> InterfaceMode:
        return self.set_mode(
            InterfaceMode.ADVANCED if self._mode == InterfaceMode.SIMPLE else InterfaceMode.SIMPLE
        )

    @property
    def shared_files(self) -> list[Path]:
        return list(self._shared_files)

    def update_shared_files(self, files: list[Path]) -> None:
        """Sincroniza arquivos selecionados entre o Conversor Simples e o Conversor Avancado."""
        if self._syncing_files:
            return
        normalized = list(dict.fromkeys(Path(p) for p in files))
        if normalized == self._shared_files:
            return
        self._syncing_files = True
        try:
            self._shared_files = normalized
            self.shared_files_changed.emit(list(normalized))
        finally:
            self._syncing_files = False

    @property
    def shared_url(self) -> str:
        return self._shared_url

    @property
    def shared_analyzed_media(self) -> AnalyzedMedia | None:
        return self._shared_analyzed

    def update_shared_download_state(
        self,
        url: str,
        analyzed: AnalyzedMedia | None = None,
    ) -> None:
        """Sincroniza link e midia analisada entre o Downloader Simples e o Avancado."""
        if self._syncing_url:
            return
        clean = url.strip()
        self._syncing_url = True
        try:
            changed = clean != self._shared_url
            media_updated = analyzed is not None and analyzed != self._shared_analyzed
            self._shared_url = clean
            if analyzed is not None or not clean:
                self._shared_analyzed = analyzed
            if changed or media_updated:
                self.shared_url_changed.emit(clean)
        finally:
            self._syncing_url = False
