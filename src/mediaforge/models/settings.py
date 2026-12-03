"""Modelo tipado de configuracoes locais do MediaForge."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from mediaforge.core.constants import (
    APP_REPOSITORY_SLUG,
    DEFAULT_MAX_CONCURRENT_TASKS,
    MAX_CONCURRENT_TASKS,
    MIN_CONCURRENT_TASKS,
    HardwareBackend,
    InterfaceMode,
    SimpleQualityPreset,
    ThemeMode,
)
from mediaforge.core.i18n import DEFAULT_LANGUAGE, SUPPORTED_LANGUAGES


@dataclass
class AppSettings:
    """Preferencias persistidas independentes da interface grafica."""

    theme: str = ThemeMode.SYSTEM.value
    language: str = DEFAULT_LANGUAGE
    ui_mode: str = InterfaceMode.SIMPLE.value
    simple_quality: str = SimpleQualityPreset.BALANCED.value
    default_output_dir: str = ""
    max_concurrent_tasks: int = DEFAULT_MAX_CONCURRENT_TASKS
    hardware_backend: str = HardwareBackend.AUTO.value
    allow_cpu_fallback: bool = True
    check_updates_on_startup: bool = False
    update_repo_slug: str = APP_REPOSITORY_SLUG
    enable_local_notifications: bool = True
    preserve_metadata_default: bool = True
    csv_formula_protection: bool = True
    download_speed_limit_kbps: int = 0  # 0 = sem limite
    downloader_js_runtime: str = "auto"  # auto, deno, node
    max_archive_extract_mb: int = 4096
    custom_tool_paths: dict[str, str] = field(default_factory=dict)

    def validated(self) -> AppSettings:
        """Retorna copia saneada dentro de limites seguros."""
        theme = self.theme if self.theme in {m.value for m in ThemeMode} else ThemeMode.SYSTEM.value
        lang = self.language if self.language in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE
        ui_mode = (
            self.ui_mode
            if self.ui_mode in {m.value for m in InterfaceMode}
            else InterfaceMode.SIMPLE.value
        )
        simple_quality = (
            self.simple_quality
            if self.simple_quality in {q.value for q in SimpleQualityPreset}
            else SimpleQualityPreset.BALANCED.value
        )
        conc = max(MIN_CONCURRENT_TASKS, min(MAX_CONCURRENT_TASKS, int(self.max_concurrent_tasks)))
        hw = (
            self.hardware_backend
            if self.hardware_backend in {b.value for b in HardwareBackend}
            else HardwareBackend.AUTO.value
        )
        speed = max(0, int(self.download_speed_limit_kbps))
        js_rt = (
            self.downloader_js_runtime
            if self.downloader_js_runtime in {"auto", "deno", "node"}
            else "auto"
        )
        max_arc = max(64, min(65536, int(self.max_archive_extract_mb)))
        return AppSettings(
            theme=theme,
            language=lang,
            ui_mode=ui_mode,
            simple_quality=simple_quality,
            default_output_dir=str(self.default_output_dir or ""),
            max_concurrent_tasks=conc,
            hardware_backend=hw,
            allow_cpu_fallback=bool(self.allow_cpu_fallback),
            check_updates_on_startup=bool(self.check_updates_on_startup),
            update_repo_slug=str(self.update_repo_slug or "").strip(),
            enable_local_notifications=bool(self.enable_local_notifications),
            preserve_metadata_default=bool(self.preserve_metadata_default),
            csv_formula_protection=bool(self.csv_formula_protection),
            download_speed_limit_kbps=speed,
            downloader_js_runtime=js_rt,
            max_archive_extract_mb=max_arc,
            custom_tool_paths={
                str(k): str(v) for k, v in (self.custom_tool_paths or {}).items() if v
            },
        )

    def to_dict(self) -> dict[str, Any]:
        """Converte configuracoes para dicionario serializavel (sem credenciais)."""
        return asdict(self.validated())

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> AppSettings:
        """Carrega configuracoes a partir de dicionario ignorando campos desconhecidos."""
        valid_fields = set(cls.__dataclass_fields__)
        filtered = {k: v for k, v in raw.items() if k in valid_fields}
        return cls(**filtered).validated()
