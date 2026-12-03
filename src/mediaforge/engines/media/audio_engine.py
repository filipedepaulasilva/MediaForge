"""Motor de conversao, extracao, normalizacao, corte, fade e juncao de audio via FFmpeg."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from mediaforge.core.errors import ConversionError, ValidationError
from mediaforge.core.format_registry import normalize_ext
from mediaforge.engines.base import ConversionEngine
from mediaforge.engines.media.ffmpeg_progress import FfmpegProgressParser
from mediaforge.engines.media.ffprobe import probe_media, verify_media_output
from mediaforge.engines.media.video_engine import _parse_timecode_to_seconds
from mediaforge.models.task import TaskResult
from mediaforge.security.file_safety import promote_temp_to_final, staged_output_file
from mediaforge.security.subprocess_runner import run_subprocess
from mediaforge.security.validators import validate_input_file
from mediaforge.services.dependency_manager import DependencyManager
from mediaforge.services.hardware_detector import HardwareDetector
from mediaforge.services.task_manager import TaskContext

logger = logging.getLogger(__name__)

# Mapeamento de formato de saida -> encoders candidatos em ordem de preferencia
AUDIO_TARGET_ENCODERS: dict[str, tuple[str, ...]] = {
    "mp3": ("libmp3lame", "mp3"),
    "wav": ("pcm_s16le",),
    "flac": ("flac",),
    "aac": ("aac",),
    "m4a": ("aac",),
    "ogg": ("libvorbis", "vorbis"),
    "opus": ("libopus", "opus"),
    "wma": ("wmav2",),
    "aiff": ("pcm_s16be",),
    "ac3": ("ac3",),
}

LOSSLESS_AUDIO_FORMATS = frozenset({"wav", "flac", "aiff"})


class AudioEngine(ConversionEngine):
    """Motor de processamento de audio (conversao, extracao, normalizacao, corte, fade e juncao)."""

    engine_name = "audio"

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
        """Converte audio ou extrai audio de um video preservando o arquivo original."""
        ctx.check_cancelled()
        src = validate_input_file(source_path, strict_signature=False)
        dst_ext = normalize_ext(target_format)
        ffmpeg_path = self._dep_manager.require_executable("ffmpeg")
        ffprobe_path = self._dep_manager.require_executable("ffprobe")

        probe = probe_media(src, ffprobe_path)
        if not probe.audio_streams:
            raise ValidationError(f"O arquivo '{src.name}' não contém faixa de áudio.")

        warnings: list[str] = []
        src_ext = normalize_ext(src.suffix)
        if dst_ext in LOSSLESS_AUDIO_FORMATS and src_ext not in LOSSLESS_AUDIO_FORMATS:
            warnings.append(
                f"Converter '{src_ext.upper()}' para '{dst_ext.upper()}' evita novas perdas, "
                "mas não restaura dados já descartados na compressão original."
            )

        caps = self._hw_detector.get_capabilities()
        encoder = self._pick_encoder(dst_ext, caps.ffmpeg_encoders)

        start_sec = _parse_timecode_to_seconds(options.get("start_time"))
        end_sec = _parse_timecode_to_seconds(options.get("end_time"))
        duration_sec = _parse_timecode_to_seconds(options.get("duration"))
        if start_sec is not None and end_sec is not None:
            if end_sec <= start_sec:
                raise ValidationError("O tempo final deve ser maior que o tempo inicial.")
            duration_sec = end_sec - start_sec

        expected_duration = probe.duration_seconds
        if duration_sec is not None:
            expected_duration = duration_sec
        elif start_sec is not None and expected_duration is not None:
            expected_duration = max(0.1, expected_duration - start_sec)

        # Filtros de audio: normalizacao, ganho dB, fade in/out
        af_filters: list[str] = []
        used_loudnorm = bool(options.get("normalize", False))
        if used_loudnorm:
            af_filters.append("loudnorm=I=-16:TP=-1.5:LRA=11")

        gain_db = options.get("gain_db")
        if gain_db is not None and float(gain_db) != 0.0:
            val = max(-40.0, min(40.0, float(gain_db)))
            af_filters.append(f"volume={val:+.2f}dB")

        fade_in = options.get("fade_in_seconds")
        if fade_in is not None and float(fade_in) > 0:
            af_filters.append(f"afade=t=in:st=0:d={float(fade_in):.3f}")

        fade_out = options.get("fade_out_seconds")
        if fade_out is not None and float(fade_out) > 0:
            fd = float(fade_out)
            if expected_duration is not None and expected_duration > fd:
                st = max(0.0, expected_duration - fd)
                af_filters.append(f"afade=t=out:st={st:.3f}:d={fd:.3f}")
            else:
                warnings.append("Fade-out ignorado pois a duração do áudio é menor que o fade solicitado.")

        # loudnorm converte internamente para 192kHz e emite blocos maiores que 65535 samples (quebra FLAC);
        # reamostramos e dividimos em frames seguros de 4096 samples.
        if used_loudnorm:
            target_sr = int(
                options.get("sample_rate")
                or (
                    probe.primary_audio.sample_rate
                    if probe.primary_audio and probe.primary_audio.sample_rate
                    else 48000
                )
            )
            af_filters.append(f"aresample={target_sr},asetnsamples=n=4096:p=0")

        suffix_tag = str(options.get("suffix_tag", ""))
        with staged_output_file(
            output_dir,
            src.stem,
            dst_ext,
            protected_sources=[src],
            suffix_tag=suffix_tag,
        ) as (temp_path, desired_final):
            ctx.register_temp_path(temp_path)
            cmd: list[str] = [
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
                cmd.extend(["-ss", f"{start_sec:.3f}"])

            cmd.extend(["-i", str(src)])

            if duration_sec is not None:
                cmd.extend(["-t", f"{duration_sec:.3f}"])

            cmd.append("-vn")  # Descarta video ao extrair/converter audio

            audio_track_idx = options.get("audio_stream_index")
            if audio_track_idx is not None:
                cmd.extend(["-map", f"0:a:{int(audio_track_idx)}"])
            else:
                cmd.extend(["-map", "0:a:0"])

            preserve_metadata = bool(options.get("preserve_metadata", True))
            cmd.extend(["-map_metadata", "0" if preserve_metadata else "-1"])

            if af_filters:
                cmd.extend(["-af", ",".join(af_filters)])

            cmd.extend(["-c:a", encoder])

            bitrate_kbps = options.get("audio_bitrate_kbps")
            if bitrate_kbps and dst_ext not in LOSSLESS_AUDIO_FORMATS:
                cmd.extend(["-b:a", f"{int(bitrate_kbps)}k"])

            sample_rate = options.get("sample_rate")
            if sample_rate:
                sr = int(sample_rate)
                # Opus aceita somente 8000, 12000, 16000, 24000, 48000 Hz
                if dst_ext == "opus" and sr not in {8000, 12000, 16000, 24000, 48000}:
                    sr = 48000
                cmd.extend(["-ar", str(sr)])

            channels = options.get("channels")
            if channels in {1, 2, "1", "2"}:
                cmd.extend(["-ac", str(int(channels))])

            cmd.append(str(temp_path))

            parser = FfmpegProgressParser(expected_duration)

            def _on_stdout(line: str) -> None:
                snap = parser.parse_progress_line(line)
                if snap is not None:
                    ctx.report_progress(percent=snap.percent, message="Processando áudio...", stage="encoding")

            res = run_subprocess(
                cmd,
                cancel_event=ctx.cancel_event,
                on_stdout_line=_on_stdout,
            )
            if res.returncode != 0:
                detail = res.stderr.strip()[-400:] if res.stderr else f"Código {res.returncode}"
                raise ConversionError(
                    f"FFmpeg falhou ao converter áudio '{src.name}' para {dst_ext.upper()}.",
                    details=detail,
                )

            verified = verify_media_output(temp_path, ffprobe_path, expect_audio=True)
            final_path = promote_temp_to_final(
                temp_path,
                desired_final,
                protected_sources=[src],
            )

        return TaskResult(
            output_paths=[final_path],
            summary=f"Áudio salvo em {final_path.name}",
            warnings=warnings,
            metadata={
                "format": verified.format_name,
                "duration_seconds": verified.duration_seconds,
                "audio_codec": verified.primary_audio.codec_name if verified.primary_audio else "",
                "sample_rate": verified.primary_audio.sample_rate if verified.primary_audio else None,
                "channels": verified.primary_audio.channels if verified.primary_audio else None,
            },
        )

    def join_audio_files(
        self,
        source_paths: list[Path],
        output_dir: Path,
        target_format: str,
        options: dict[str, Any],
        ctx: TaskContext,
    ) -> TaskResult:
        """Une multiplos arquivos de audio em sequencia usando filtro concat seguro."""
        if len(source_paths) < 2:
            raise ValidationError("Selecione ao menos 2 arquivos de áudio para juntar.")

        ctx.check_cancelled()
        ffmpeg_path = self._dep_manager.require_executable("ffmpeg")
        ffprobe_path = self._dep_manager.require_executable("ffprobe")
        validated_sources = [validate_input_file(p, strict_signature=False) for p in source_paths]

        total_dur = 0.0
        for src in validated_sources:
            info = probe_media(src, ffprobe_path)
            if not info.audio_streams:
                raise ValidationError(f"O arquivo '{src.name}' não possui faixa de áudio.")
            if info.duration_seconds:
                total_dur += info.duration_seconds

        dst_ext = normalize_ext(target_format)
        caps = self._hw_detector.get_capabilities()
        encoder = self._pick_encoder(dst_ext, caps.ffmpeg_encoders)

        base_name = str(options.get("output_name") or f"{validated_sources[0].stem}_joined")
        with staged_output_file(
            output_dir,
            base_name,
            dst_ext,
            protected_sources=validated_sources,
        ) as (temp_path, desired_final):
            ctx.register_temp_path(temp_path)
            cmd: list[str] = [
                str(ffmpeg_path),
                "-hide_banner",
                "-y",
                "-nostdin",
                "-loglevel",
                "error",
                "-progress",
                "pipe:1",
            ]
            for src in validated_sources:
                cmd.extend(["-i", str(src)])

            n = len(validated_sources)
            target_sr = int(options.get("sample_rate") or 48000)
            if dst_ext == "opus" and target_sr not in {8000, 12000, 16000, 24000, 48000}:
                target_sr = 48000
            norm_chains = [
                f"[{i}:a:0]aformat=sample_rates={target_sr}:channel_layouts=stereo[a{i}]"
                for i in range(n)
            ]
            inputs_ref = "".join(f"[a{i}]" for i in range(n))
            filter_complex = ";".join(norm_chains) + f";{inputs_ref}concat=n={n}:v=0:a=1[aout]"
            cmd.extend(
                [
                    "-filter_complex",
                    filter_complex,
                    "-map",
                    "[aout]",
                    "-c:a",
                    encoder,
                ]
            )
            if options.get("audio_bitrate_kbps") and dst_ext not in LOSSLESS_AUDIO_FORMATS:
                cmd.extend(["-b:a", f"{int(options['audio_bitrate_kbps'])}k"])
            cmd.append(str(temp_path))

            parser = FfmpegProgressParser(total_dur if total_dur > 0 else None)

            def _on_stdout(line: str) -> None:
                snap = parser.parse_progress_line(line)
                if snap is not None:
                    ctx.report_progress(percent=snap.percent, message="Unindo faixas de áudio...")

            res = run_subprocess(cmd, cancel_event=ctx.cancel_event, on_stdout_line=_on_stdout)
            if res.returncode != 0:
                raise ConversionError(
                    "Falha ao juntar os arquivos de áudio.",
                    details=res.stderr.strip()[-400:],
                )

            verified = verify_media_output(temp_path, ffprobe_path, expect_audio=True)
            final_path = promote_temp_to_final(
                temp_path,
                desired_final,
                protected_sources=validated_sources,
            )

        return TaskResult(
            output_paths=[final_path],
            summary=f"{n} áudios unidos em {final_path.name}",
            metadata={
                "duration_seconds": verified.duration_seconds,
                "source_count": n,
            },
        )

    @staticmethod
    def _pick_encoder(target_ext: str, available_encoders: set[str]) -> str:
        candidates = AUDIO_TARGET_ENCODERS.get(target_ext)
        if not candidates:
            raise ValidationError(f"Formato de saída de áudio não suportado: '{target_ext}'.")
        for cand in candidates:
            if not available_encoders or cand in available_encoders:
                return cand
        raise ConversionError(
            f"Nenhum encoder compatível para '{target_ext.upper()}' encontrado no build atual do FFmpeg."
        )
