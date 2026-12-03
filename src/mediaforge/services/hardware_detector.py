"""Deteccao e validacao REAL de aceleracao por hardware (NVENC, QSV, AMF) no FFmpeg."""

from __future__ import annotations

import logging
import re

from mediaforge.core.constants import HardwareBackend
from mediaforge.models.hardware import HardwareCapabilities, HardwareEncoderProbe
from mediaforge.security.subprocess_runner import run_subprocess
from mediaforge.services.dependency_manager import DependencyManager

logger = logging.getLogger(__name__)

# Mapeamento oficial de encoders de hardware por backend e codec logico
HARDWARE_ENCODER_MAP: dict[HardwareBackend, dict[str, str]] = {
    HardwareBackend.NVENC: {
        "h264": "h264_nvenc",
        "hevc": "hevc_nvenc",
        "av1": "av1_nvenc",
    },
    HardwareBackend.QSV: {
        "h264": "h264_qsv",
        "hevc": "hevc_qsv",
        "av1": "av1_qsv",
    },
    HardwareBackend.AMF: {
        "h264": "h264_amf",
        "hevc": "hevc_amf",
        "av1": "av1_amf",
    },
}

# Encoders CPU em ordem de preferencia (respeita builds LGPL sem libx264/libx265!)
CPU_ENCODER_CANDIDATES: dict[str, tuple[str, ...]] = {
    "h264": ("libx264", "libopenh264", "mpeg4"),
    "hevc": ("libx265", "libkvazaar"),
    "av1": ("libsvtav1", "libaom-av1", "librav1e"),
    "vp8": ("libvpx",),
    "vp9": ("libvpx-vp9",),
    "mpeg4": ("mpeg4",),
    "mpeg2": ("mpeg2video",),
    "prores": ("prores_ks", "prores"),
}

_ENCODER_LINE_RE = re.compile(r"^\s*[VAS\.][F\.][S\.][X\.][B\.][D\.]\s+([A-Za-z0-9_\-]+)\s+")


class HardwareDetector:
    """Inspeciona encoders disponiveis no FFmpeg e executa teste real de codificacao GPU."""

    def __init__(self, dep_manager: DependencyManager) -> None:
        self._dep_manager = dep_manager
        self._cached: HardwareCapabilities | None = None

    def get_capabilities(self, *, force_refresh: bool = False) -> HardwareCapabilities:
        """Retorna capacidades reais cacheadas ou executa deteccao e testes reais."""
        if self._cached is not None and not force_refresh:
            return self._cached

        ffmpeg_info = self._dep_manager.detect_one("ffmpeg")
        if not ffmpeg_info.is_available or ffmpeg_info.executable_path is None:
            self._cached = HardwareCapabilities()
            return self._cached

        ffmpeg_bin = str(ffmpeg_info.executable_path)
        encoders = self._query_ffmpeg_encoders(ffmpeg_bin)
        probes: list[HardwareEncoderProbe] = []
        working_backends: list[HardwareBackend] = [HardwareBackend.CPU]
        working_cpu: set[str] = set()
        failed_cpu: set[str] = set()

        # Testa tambem os encoders CPU primarios (evita escolher encoders que crasheiam no build LGPL, ex.: libkvazaar)
        probed_cpu_names: set[str] = set()
        for codec, candidates in CPU_ENCODER_CANDIDATES.items():
            for cpu_enc in candidates:
                if cpu_enc in probed_cpu_names or cpu_enc not in encoders:
                    continue
                probed_cpu_names.add(cpu_enc)
                ok, details = self._probe_real_encode(ffmpeg_bin, cpu_enc)
                probes.append(
                    HardwareEncoderProbe(
                        backend=HardwareBackend.CPU,
                        codec=codec,
                        ffmpeg_encoder=cpu_enc,
                        available=ok,
                        tested=True,
                        details=details,
                    )
                )
                if ok:
                    working_cpu.add(cpu_enc)
                    break  # Primeiro encoder CPU funcional para este codec e suficiente
                failed_cpu.add(cpu_enc)

        for backend in (HardwareBackend.NVENC, HardwareBackend.QSV, HardwareBackend.AMF):
            backend_ok = False
            for codec, encoder_name in HARDWARE_ENCODER_MAP[backend].items():
                if encoder_name not in encoders:
                    probes.append(
                        HardwareEncoderProbe(
                            backend=backend,
                            codec=codec,
                            ffmpeg_encoder=encoder_name,
                            available=False,
                            tested=False,
                            details="Encoder não compilado neste build do FFmpeg.",
                        )
                    )
                    continue
                ok, details = self._probe_real_encode(ffmpeg_bin, encoder_name)
                probes.append(
                    HardwareEncoderProbe(
                        backend=backend,
                        codec=codec,
                        ffmpeg_encoder=encoder_name,
                        available=ok,
                        tested=True,
                        details=details,
                    )
                )
                if ok:
                    backend_ok = True
            if backend_ok:
                working_backends.append(backend)

        recommended = (
            working_backends[1] if len(working_backends) > 1 else HardwareBackend.CPU
        )
        self._cached = HardwareCapabilities(
            ffmpeg_encoders=encoders,
            probes=probes,
            recommended_backend=recommended,
            available_backends=working_backends,
            working_cpu_encoders=working_cpu,
            failed_cpu_encoders=failed_cpu,
        )
        return self._cached

    def _query_ffmpeg_encoders(self, ffmpeg_bin: str) -> set[str]:
        try:
            res = run_subprocess([ffmpeg_bin, "-hide_banner", "-encoders"], timeout=15.0)
        except Exception as exc:
            logger.warning("Nao foi possivel listar encoders do FFmpeg: %s", exc)
            return set()
        found: set[str] = set()
        for line in res.stdout.splitlines():
            match = _ENCODER_LINE_RE.match(line)
            if match:
                found.add(match.group(1))
        return found

    def _probe_real_encode(self, ffmpeg_bin: str, encoder_name: str) -> tuple[bool, str]:
        """Executa mini-codificacao sintetica real (2 frames 256x256) para provar que a GPU funciona."""
        cmd = [
            ffmpeg_bin,
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=c=black:s=256x256:d=0.1:r=25",
            "-frames:v",
            "2",
            "-c:v",
            encoder_name,
            "-f",
            "null",
            "-",
        ]
        try:
            res = run_subprocess(cmd, timeout=10.0)
        except Exception as exc:
            return False, f"Teste de codificação falhou: {exc}"
        if res.returncode == 0:
            return True, "Teste real de codificação aprovado."
        err_line = (res.stderr.strip().splitlines() or ["Encoder indisponível no hardware atual."])[-1]
        return False, err_line[:180]

    def resolve_video_encoder(
        self,
        logical_codec: str,
        *,
        preferred_backend: HardwareBackend = HardwareBackend.AUTO,
        allow_cpu_fallback: bool = True,
    ) -> tuple[str | None, HardwareBackend, str]:
        """Resolve o encoder real do FFmpeg, retornando `(encoder, backend_usado, aviso_fallback)`.

        Nunca retorna um encoder que nao exista no build real do FFmpeg.
        """
        caps = self.get_capabilities()
        codec = logical_codec.strip().lower()
        fallback_note = ""

        # Tenta backend GPU quando solicitado ou AUTO
        candidate_backends: list[HardwareBackend] = []
        if preferred_backend == HardwareBackend.AUTO:
            candidate_backends = [
                b for b in caps.available_backends if b != HardwareBackend.CPU
            ]
        elif preferred_backend != HardwareBackend.CPU:
            candidate_backends = [preferred_backend]

        for backend in candidate_backends:
            working = caps.get_working_encoder(backend, codec)
            if working:
                return working, backend, ""

        if preferred_backend not in (HardwareBackend.AUTO, HardwareBackend.CPU):
            if not allow_cpu_fallback:
                return (
                    None,
                    preferred_backend,
                    f"Encoder {codec.upper()} não está disponível em {preferred_backend.value.upper()} e fallback para CPU está desativado.",
                )
            fallback_note = (
                f"Aceleração {preferred_backend.value.upper()} indisponível para {codec.upper()}; "
                "alternado automaticamente para CPU."
            )

        # Fallback / escolha direta de CPU verificando build real e teste de codificacao
        for cpu_enc in CPU_ENCODER_CANDIDATES.get(codec, (codec,)):
            if caps.is_cpu_encoder_usable(cpu_enc):
                return cpu_enc, HardwareBackend.CPU, fallback_note

        return None, HardwareBackend.CPU, f"Codec '{codec}' não disponível neste build do FFmpeg."

    def list_supported_video_codecs(self) -> list[str]:
        """Lista apenas codecs logicos realmente presentes no build do FFmpeg instalado."""
        self.get_capabilities()
        supported: list[str] = []
        for logical in ("h264", "hevc", "av1", "vp9", "vp8", "mpeg4", "mpeg2", "prores"):
            enc, _, _ = self.resolve_video_encoder(
                logical,
                preferred_backend=HardwareBackend.AUTO,
                allow_cpu_fallback=True,
            )
            if enc is not None:
                supported.append(logical)
        return supported
