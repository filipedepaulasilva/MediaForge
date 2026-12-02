"""Motor de conversao, remux, recorte, rotacao e compressao de video via FFmpeg."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from mediaforge.core.constants import HardwareBackend
from mediaforge.core.errors import ConversionError, ValidationError
from mediaforge.core.format_registry import normalize_ext
from mediaforge.engines.base import ConversionEngine
from mediaforge.engines.media.ffmpeg_progress import FfmpegProgressParser
from mediaforge.engines.media.ffprobe import probe_media, verify_media_output
from mediaforge.models.task import TaskResult
from mediaforge.security.file_safety import promote_temp_to_final, staged_output_file
from mediaforge.security.subprocess_runner import run_subprocess
from mediaforge.security.validators import validate_input_file, validate_safe_argument
from mediaforge.services.dependency_manager import DependencyManager
from mediaforge.services.hardware_detector import HardwareDetector
from mediaforge.services.task_manager import TaskContext

logger = logging.getLogger(__name__)

# Codec padrao recomendado por conteiner de saida
DEFAULT_CONTAINER_CODECS: dict[str, tuple[str, str]] = {
    "mp4": ("h264", "aac"),
    "m4v": ("h264", "aac"),
    "mov": ("h264", "aac"),
    "mkv": ("h264", "aac"),
    "ts": ("h264", "aac"),
    "flv": ("h264", "aac"),
    "avi": ("mpeg4", "mp3"),
    "webm": ("vp9", "libopus"),
    "ogv": ("libtheora", "libvorbis"),
    "wmv": ("wmv2", "wmav2"),
    "mpeg": ("mpeg2", "mp2"),
    "mpg": ("mpeg2", "mp2"),
    "3gp": ("h264", "aac"),
}

AUDIO_ENCODER_MAP: dict[str, tuple[str, ...]] = {
    "aac": ("aac",),
    "mp3": ("libmp3lame", "mp3"),
    "opus": ("libopus", "opus"),
    "libopus": ("libopus", "opus"),
    "vorbis": ("libvorbis", "vorbis"),
    "libvorbis": ("libvorbis", "vorbis"),
    "flac": ("flac",),
    "pcm": ("pcm_s16le",),
    "mp2": ("mp2",),
    "wmav2": ("wmav2",),
    "ac3": ("ac3",),
}


def _parse_timecode_to_seconds(value: str | float | int | None) -> float | None:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return float(value) if value >= 0 else None
    text = str(value).strip()
    if not text:
        return None
    if ":" not in text:
        try:
            sec = float(text)
            return sec if sec >= 0 else None
        except ValueError:
            raise ValidationError(f"Tempo inválido: '{value}'. Use segundos ou HH:MM:SS.") from None
    parts = text.split(":")
    if len(parts) not in (2, 3):
        raise ValidationError(f"Tempo inválido: '{value}'. Use MM:SS ou HH:MM:SS.")
    try:
        nums = [float(p) for p in parts]
    except ValueError as exc:
        raise ValidationError(f"Tempo inválido: '{value}'.") from exc
    if len(nums) == 2:
        return nums[0] * 60 + nums[1]
    return nums[0] * 3600 + nums[1] * 60 + nums[2]


def _escape_ffmpeg_filter_path(path: Path) -> str:
    """Escapa caminho de arquivo para o filtro `subtitles` do FFmpeg no Windows."""
    raw = str(path.resolve()).replace("\\", "/")
    raw = raw.replace(":", "\\:")
    return raw.replace("'", "\\'")


class VideoEngine(ConversionEngine):
    """Motor universal de video com suporte a remux, filtros, GPU real e validacao FFprobe."""

    engine_name = "video"

    def __init__(
        self,
        dep_manager: DependencyManager,
        hw_detector: HardwareDetector,
    ) -> None:
        self._dep_manager = dep_manager
        self._hw_detector = hw_detector

    def convert(
        self,
        source_path: Path,
        output_dir: Path,
        target_format: str,
        options: dict[str, Any],
        ctx: TaskContext,
    ) -> TaskResult:
        """Executa conversao ou processamento de video com preservacao total do original."""
        ctx.check_cancelled()
        src = validate_input_file(source_path, strict_signature=False)
        dst_ext = normalize_ext(target_format)
        ffmpeg_path = self._dep_manager.require_executable("ffmpeg")
        ffprobe_path = self._dep_manager.require_executable("ffprobe")

        probe = probe_media(src, ffprobe_path)
        if not probe.video_streams:
            raise ValidationError(f"O arquivo '{src.name}' não possui faixa de vídeo válida.")

        warnings: list[str] = []
        caps = self._hw_detector.get_capabilities()

        remux = bool(options.get("remux", False))
        start_sec = _parse_timecode_to_seconds(options.get("start_time"))
        end_sec = _parse_timecode_to_seconds(options.get("end_time"))
        duration_sec = _parse_timecode_to_seconds(options.get("duration"))
        if start_sec is not None and end_sec is not None:
            if end_sec <= start_sec:
                raise ValidationError("O tempo final do recorte deve ser maior que o tempo inicial.")
            duration_sec = end_sec - start_sec

        expected_duration = probe.duration_seconds
        if duration_sec is not None:
            expected_duration = duration_sec
        elif start_sec is not None and expected_duration is not None:
            expected_duration = max(0.1, expected_duration - start_sec)

        # Filtros de video desabilitam remux puro
        vf_filters: list[str] = []
        max_height = options.get("max_height")
        custom_width = options.get("width")
        custom_height = options.get("height")
        rotation = options.get("rotation")
        burn_subtitle = options.get("burn_subtitle_path")

        src_video = probe.primary_video
        if custom_width or custom_height:
            w = int(custom_width) if custom_width else -2
            h = int(custom_height) if custom_height else -2
            # Garante dimensoes pares para compatibilidade YUV420p
            if w > 0 and w % 2 != 0:
                w -= 1
            if h > 0 and h % 2 != 0:
                h -= 1
            if src_video and src_video.height and h > 0 and h > src_video.height:
                warnings.append(
                    f"Resolução personalizada ({h}p) é maior que a original ({src_video.height}p); "
                    "redimensionar para cima não restaura detalhes perdidos."
                )
            vf_filters.append(f"scale={w}:{h}")
        elif max_height:
            mh = int(max_height)
            # Nunca faz upscale automatico: reduz apenas se a altura original for maior
            vf_filters.append(f"scale=-2:'min(ih,{mh})'")

        if rotation in {90, "90"}:
            vf_filters.append("transpose=1")
        elif rotation in {180, "180"}:
            vf_filters.append("transpose=1,transpose=1")
        elif rotation in {270, "270"}:
            vf_filters.append("transpose=2")

        if burn_subtitle:
            sub_path = validate_input_file(Path(str(burn_subtitle)), strict_signature=False)
            escaped = _escape_ffmpeg_filter_path(sub_path)
            vf_filters.append(f"subtitles='{escaped}'")

        if vf_filters and remux:
            remux = False
            warnings.append("Filtros visuais aplicados; recodificação necessária em vez de remux.")

        suffix_tag = str(options.get("suffix_tag", ""))
        with staged_output_file(
            output_dir,
            src.stem,
            dst_ext,
            protected_sources=[src],
            suffix_tag=suffix_tag,
        ) as (temp_path, desired_final):
            ctx.register_temp_path(temp_path)

            used_backend = HardwareBackend.CPU
            logical_vcodec = ""
            allow_fallback = bool(options.get("allow_cpu_fallback", True))

            def _build_encode_cmd(force_cpu: bool = False) -> tuple[list[str], HardwareBackend]:
                c: list[str] = [
                    str(ffmpeg_path),
                    "-hide_banner",
                    "-y",
                    "-nostdin",
                    "-loglevel",
                    "error",
                    "-progress",
                    "pipe:1",
                ]
                if start_sec is not None:
                    c.extend(["-ss", f"{start_sec:.3f}"])
                c.extend(["-i", str(src)])
                if has_soft_sub and soft_sub_path is not None:
                    c.extend(["-i", str(soft_sub_path)])
                if duration_sec is not None:
                    c.extend(["-t", f"{duration_sec:.3f}"])

                c.extend(["-map", "0:v:0"])
                if probe.audio_streams:
                    if audio_track_idx is not None:
                        c.extend(["-map", f"0:a:{int(audio_track_idx)}?"])
                    else:
                        c.extend(["-map", "0:a:0?"])
                if has_soft_sub:
                    c.extend(["-map", "1:0"])
                elif subtitle_track_idx is not None:
                    c.extend(["-map", f"0:s:{int(subtitle_track_idx)}?"])

                c.extend(["-map_metadata", "0" if preserve_metadata else "-1"])

                chosen_backend = HardwareBackend.CPU
                if remux:
                    c.extend(["-c", "copy"])
                else:
                    default_v, default_a = DEFAULT_CONTAINER_CODECS.get(dst_ext, ("h264", "aac"))
                    nonlocal logical_vcodec
                    logical_vcodec = str(options.get("video_codec") or default_v).lower()
                    hw_backend_raw = (
                        HardwareBackend.CPU.value
                        if force_cpu
                        else str(options.get("hardware_backend") or HardwareBackend.AUTO.value)
                    )
                    hw_backend = HardwareBackend(hw_backend_raw)

                    v_encoder, chosen_backend, hw_note = self._hw_detector.resolve_video_encoder(
                        logical_vcodec,
                        preferred_backend=hw_backend,
                        allow_cpu_fallback=allow_fallback,
                    )
                    if hw_note and hw_note not in warnings:
                        warnings.append(hw_note)

                    if v_encoder is None:
                        if (
                            logical_vcodec in {"h264", "hevc"}
                            and caps.is_cpu_encoder_usable("mpeg4")
                            and dst_ext in {"mp4", "mkv", "avi", "mov"}
                        ):
                            v_encoder = "mpeg4"
                            chosen_backend = HardwareBackend.CPU
                            warnings.append(
                                f"Encoder {logical_vcodec.upper()} indisponível neste build do FFmpeg; utilizado MPEG-4."
                            )
                        else:
                            raise ConversionError(
                                f"Codec de vídeo '{logical_vcodec}' não disponível no build atual do FFmpeg.",
                                details=hw_note,
                            )

                    c.extend(["-c:v", v_encoder])

                    video_bitrate = options.get("video_bitrate_kbps")
                    crf = options.get("crf")
                    if video_bitrate:
                        c.extend(["-b:v", f"{int(video_bitrate)}k"])
                    elif crf is not None:
                        crf_val = max(0, min(51, int(crf)))
                        if v_encoder in {"libx264", "libx265", "libvpx-vp9", "libvpx", "libsvtav1"}:
                            c.extend(["-crf", str(crf_val)])
                            if v_encoder in {"libvpx-vp9", "libvpx"}:
                                c.extend(["-b:v", "0"])
                        elif v_encoder.endswith("_nvenc"):
                            c.extend(["-cq", str(crf_val)])
                        elif v_encoder.endswith("_amf"):
                            qp_val = max(16, min(46, crf_val))
                            c.extend(["-rc", "cqp", "-qp_i", str(qp_val), "-qp_p", str(qp_val)])
                        elif v_encoder.endswith("_qsv"):
                            c.extend(["-global_quality", str(crf_val)])
                        elif v_encoder == "libopenh264":
                            target_kbps = max(400, int(4500 - (crf_val - 18) * 200))
                            c.extend(["-b:v", f"{target_kbps}k"])
                        elif v_encoder in {"mpeg4", "mpeg2video", "wmv2", "libtheora", "flv"}:
                            qscale = max(2, min(31, int(crf_val / 2)))
                            c.extend(["-q:v", str(qscale)])

                    if v_encoder in {
                        "libx264",
                        "libx265",
                        "libopenh264",
                        "mpeg4",
                        "mpeg2video",
                        "wmv2",
                        "flv",
                        "libtheora",
                        "libvpx-vp9",
                        "libvpx",
                        "libsvtav1",
                        "h264_nvenc",
                        "hevc_nvenc",
                        "h264_amf",
                        "hevc_amf",
                        "h264_qsv",
                        "hevc_qsv",
                    }:
                        c.extend(["-pix_fmt", "yuv420p"])

                    fps = options.get("fps")
                    if fps:
                        c.extend(["-r", validate_safe_argument(str(fps), field_name="fps")])

                    if vf_filters:
                        c.extend(["-vf", ",".join(vf_filters)])

                    if probe.audio_streams:
                        logical_a = str(options.get("audio_codec") or default_a).lower()
                        a_encoder = self._resolve_audio_encoder(logical_a, caps.ffmpeg_encoders)
                        c.extend(["-c:a", a_encoder])
                        a_bitrate = options.get("audio_bitrate_kbps")
                        if a_bitrate and a_encoder not in {"flac", "pcm_s16le"}:
                            c.extend(["-b:a", f"{int(a_bitrate)}k"])

                    if has_soft_sub or subtitle_track_idx is not None:
                        c.extend(["-c:s", "mov_text" if dst_ext in {"mp4", "mov", "m4v"} else "srt"])

                if bool(options.get("faststart", dst_ext in {"mp4", "m4v", "mov"})) and dst_ext in {"mp4", "m4v", "mov"}:
                    c.extend(["-movflags", "+faststart"])

                c.append(str(temp_path))
                return c, chosen_backend

            soft_sub = options.get("soft_subtitle_path")
            soft_sub_path: Path | None = None
            has_soft_sub = False
            if soft_sub and not burn_subtitle:
                soft_sub_path = validate_input_file(Path(str(soft_sub)), strict_signature=False)
                has_soft_sub = True

            audio_track_idx = options.get("audio_stream_index")
            subtitle_track_idx = options.get("subtitle_stream_index")
            preserve_metadata = bool(options.get("preserve_metadata", True))

            cmd, used_backend = _build_encode_cmd(force_cpu=False)

            parser = FfmpegProgressParser(expected_duration)

            def _on_stdout(line: str) -> None:
                snap = parser.parse_progress_line(line)
                if snap is not None:
                    msg = f"Convertendo vídeo ({snap.speed_text})" if snap.speed_text else "Convertendo vídeo..."
                    ctx.report_progress(percent=snap.percent, message=msg, stage="encoding")

            def _on_stderr(line: str) -> None:
                snap = parser.parse_stderr_line(line)
                if snap is not None:
                    ctx.report_progress(percent=snap.percent, stage="encoding")

            ctx.report_progress(percent=1.0, message="Iniciando FFmpeg...", stage="encoding")
            res = run_subprocess(
                cmd,
                cancel_event=ctx.cancel_event,
                on_stdout_line=_on_stdout,
                on_stderr_line=_on_stderr,
            )

            # Fallback automatico de runtime GPU -> CPU se o encoder de hardware falhar com o arquivo real
            if (
                res.returncode != 0
                and not ctx.is_cancelled
                and not remux
                and used_backend != HardwareBackend.CPU
                and allow_fallback
            ):
                logger.warning(
                    "Encoder GPU (%s) falhou em tempo de execucao para '%s'; alternando para CPU.",
                    used_backend.value,
                    src.name,
                )
                warnings.append(
                    f"Aceleração {used_backend.value.upper()} falhou com este vídeo; "
                    "a conversão foi concluída automaticamente usando CPU."
                )
                temp_path.unlink(missing_ok=True)
                cpu_cmd, used_backend = _build_encode_cmd(force_cpu=True)
                parser = FfmpegProgressParser(expected_duration)
                ctx.report_progress(percent=2.0, message="Alternando para CPU...", stage="encoding")
                res = run_subprocess(
                    cpu_cmd,
                    cancel_event=ctx.cancel_event,
                    on_stdout_line=_on_stdout,
                    on_stderr_line=_on_stderr,
                )

            if res.returncode != 0:
                detail = res.stderr.strip()[-400:] if res.stderr else f"Código {res.returncode}"
                raise ConversionError(
                    f"FFmpeg falhou ao converter '{src.name}' para {dst_ext.upper()}.",
                    details=detail,
                )

            ctx.report_progress(percent=99.0, message="Validando integridade com FFprobe...", stage="verifying")
            verified_info = verify_media_output(
                temp_path,
                ffprobe_path,
                expect_video=True,
                expect_audio=False,
            )
            final_path = promote_temp_to_final(
                temp_path,
                desired_final,
                protected_sources=[src],
            )

        return TaskResult(
            output_paths=[final_path],
            summary=f"Convertido para {final_path.name}",
            warnings=warnings,
            metadata={
                "format": verified_info.format_name,
                "duration_seconds": verified_info.duration_seconds,
                "size_bytes": verified_info.size_bytes,
                "video_codec": verified_info.primary_video.codec_name if verified_info.primary_video else "",
                "width": verified_info.primary_video.width if verified_info.primary_video else None,
                "height": verified_info.primary_video.height if verified_info.primary_video else None,
            },
        )

    @staticmethod
    def _resolve_audio_encoder(logical_codec: str, available_encoders: set[str]) -> str:
        for candidate in AUDIO_ENCODER_MAP.get(logical_codec, (logical_codec,)):
            if not available_encoders or candidate in available_encoders:
                return candidate
        return "aac"
