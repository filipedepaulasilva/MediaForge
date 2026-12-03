"""Modelos de aceleracao por hardware validada por teste real."""

from __future__ import annotations

from dataclasses import dataclass, field

from mediaforge.core.constants import HardwareBackend


@dataclass(frozen=True)
class HardwareEncoderProbe:
    """Resultado de teste real de codificacao para um backend/codec."""

    backend: HardwareBackend
    codec: str  # "h264", "hevc", "av1"
    ffmpeg_encoder: str  # ex: "h264_nvenc", "h264_qsv", "h264_amf"
    available: bool
    tested: bool
    details: str = ""


@dataclass
class HardwareCapabilities:
    """Mapa de aceleradores e encoders reais validados no build do FFmpeg."""

    ffmpeg_encoders: set[str] = field(default_factory=set)
    probes: list[HardwareEncoderProbe] = field(default_factory=list)
    recommended_backend: HardwareBackend = HardwareBackend.CPU
    available_backends: list[HardwareBackend] = field(
        default_factory=lambda: [HardwareBackend.CPU]
    )
    working_cpu_encoders: set[str] = field(default_factory=set)
    failed_cpu_encoders: set[str] = field(default_factory=set)

    def has_encoder(self, encoder_name: str) -> bool:
        """Verifica se o encoder existe no build real do FFmpeg."""
        return encoder_name in self.ffmpeg_encoders

    def is_cpu_encoder_usable(self, encoder_name: str) -> bool:
        """Indica se o encoder CPU existe e nao falhou em teste real de codificacao."""
        if not self.has_encoder(encoder_name):
            return False
        return encoder_name not in self.failed_cpu_encoders

    def get_working_encoder(self, backend: HardwareBackend, codec: str) -> str | None:
        """Retorna o nome do encoder validado para backend+codec, se disponivel."""
        for probe in self.probes:
            if probe.backend == backend and probe.codec == codec and probe.available:
                return probe.ffmpeg_encoder
        return None
