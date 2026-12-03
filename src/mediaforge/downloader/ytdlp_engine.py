"""Integracao moderna do yt-dlp + yt-dlp-ejs + Deno/Node + FFmpeg no MediaForge Downloader."""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path
from typing import Any

import yt_dlp

from mediaforge.core.constants import TEMP_FILE_SUFFIX
from mediaforge.core.errors import DownloadError, TaskCancelledError, ValidationError
from mediaforge.core.format_registry import normalize_ext
from mediaforge.downloader.base import DownloaderEngine
from mediaforge.downloader.progress_parser import parse_postprocessor_hook, parse_ytdlp_progress
from mediaforge.downloader.url_policy import validate_download_url
from mediaforge.models.download import (
    AnalyzedMedia,
    DownloadRequest,
    MediaFormatOption,
    PlaylistEntryInfo,
    SubtitleTrackOption,
)
from mediaforge.models.task import TaskResult
from mediaforge.security.file_safety import (
    ensure_writable_directory,
    promote_temp_to_final,
    safe_remove_temp_file,
    sanitize_filename,
)
from mediaforge.services.dependency_manager import DependencyManager
from mediaforge.services.task_manager import TaskContext

logger = logging.getLogger(__name__)

ALLOWED_VIDEO_CONTAINERS = frozenset({"mp4", "mkv", "webm"})
ALLOWED_AUDIO_FORMATS = frozenset({"mp3", "wav", "flac", "aac", "m4a", "opus", "ogg"})


class _InternalCancelAbortError(Exception):
    """Excecao interna usada para abortar o yt-dlp imediatamente em progress_hooks."""


class _YtDlpSilentLogger:
    """Logger controlado que redireciona avisos do yt-dlp ao logger do MediaForge sem vazar segredos."""

    def __init__(self, warnings_sink: list[str]) -> None:
        self._warnings = warnings_sink

    def debug(self, msg: str) -> None:
        if msg.startswith("[debug]"):
            logger.debug("yt-dlp: %s", msg)

    def info(self, msg: str) -> None:
        logger.debug("yt-dlp info: %s", msg)

    def warning(self, msg: str) -> None:
        logger.warning("yt-dlp warning: %s", msg)
        if len(self._warnings) < 20:
            self._warnings.append(msg)

    def error(self, msg: str) -> None:
        logger.error("yt-dlp error: %s", msg)


class YtDlpDownloaderEngine(DownloaderEngine):
    """Motor oficial de downloads baseado em yt-dlp + yt-dlp-ejs (local) + Deno/Node."""

    def __init__(
        self,
        dep_manager: DependencyManager,
        *,
        js_runtime_preference: str = "auto",
        allow_localhost: bool = False,
    ) -> None:
        self._dep_manager = dep_manager
        self._js_runtime_preference = js_runtime_preference
        self._allow_localhost = allow_localhost

    def set_js_runtime_preference(self, preference: str) -> None:
        self._js_runtime_preference = preference

    def _base_ydl_opts(self, warnings_sink: list[str]) -> dict[str, Any]:
        """Monta opcoes seguras do yt-dlp: TLS estrito, sem cookies de browser, sem remote_components."""
        opts: dict[str, Any] = {
            "quiet": True,
            "no_warnings": False,
            "nocolor": True,
            "logger": _YtDlpSilentLogger(warnings_sink),
            # Seguranca estrita: nunca desabilitar TLS, nunca coletar cookies de navegador
            "nocheckcertificate": False,
            "cookiesfrombrowser": None,
            # Nao executar componentes remotos arbitrarios (usa yt-dlp-ejs empacotado localmente)
            "remote_components": [],
            "continuedl": True,
            "part": True,
            "overwrites": False,
            "retries": 3,
            "fragment_retries": 3,
            "socket_timeout": 30,
        }

        # Localizacao do FFmpeg/FFprobe gerenciado pelo DependencyManager
        ffmpeg_info = self._dep_manager.get_cached_or_detect("ffmpeg")
        if ffmpeg_info.is_available and ffmpeg_info.executable_path is not None:
            opts["ffmpeg_location"] = str(ffmpeg_info.executable_path.parent)

        # Runtime JavaScript oficial (Deno preferencial, Node >= 20 fallback)
        runtime = self._dep_manager.get_best_js_runtime(self._js_runtime_preference)
        if runtime is not None:
            rt_name, rt_path = runtime
            opts["js_runtimes"] = {rt_name: {"path": str(rt_path)}}

        return opts

    def analyze_url(self, url: str) -> AnalyzedMedia:
        """Analisa metadados, formatos reais disponiveis e itens de playlist sem baixar midia."""
        validated = validate_download_url(url, allow_localhost=self._allow_localhost)
        warnings_sink: list[str] = []
        opts = self._base_ydl_opts(warnings_sink)
        if validated.is_local:
            opts["proxy"] = ""
        opts.update(
            {
                "skip_download": True,
                "extract_flat": "in_playlist",
                "ignoreerrors": True,
            }
        )

        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(validated.url, download=False)
        except Exception as exc:
            raise DownloadError(
                self._friendly_error_message(str(exc)),
                details=str(exc),
                cause=exc,
            ) from exc

        if not info or not isinstance(info, dict):
            raise DownloadError("Não foi possível obter informações válidas para esta URL.")

        is_playlist = info.get("_type") == "playlist" or bool(info.get("entries"))
        if is_playlist:
            raw_entries = [e for e in (info.get("entries") or []) if isinstance(e, dict)]
            playlist_entries: list[PlaylistEntryInfo] = []
            for idx, entry in enumerate(raw_entries, start=1):
                entry_url = str(entry.get("webpage_url") or entry.get("url") or "")
                entry_id = str(entry.get("id") or idx)
                if (
                    (not entry_url or not entry_url.startswith(("http://", "https://")))
                    and validated.source_kind == "youtube"
                    and entry_id
                ):
                    entry_url = f"https://www.youtube.com/watch?v={entry_id}"
                playlist_entries.append(
                    PlaylistEntryInfo(
                        index=idx,
                        entry_id=entry_id,
                        title=str(entry.get("title") or f"Item {idx}"),
                        url=entry_url,
                        duration_seconds=self._opt_float(entry.get("duration")),
                        uploader=str(entry.get("uploader") or entry.get("channel") or ""),
                    )
                )
            return AnalyzedMedia(
                url=validated.url,
                title=str(info.get("title") or "Playlist"),
                extractor=str(info.get("extractor_key") or info.get("extractor") or validated.source_kind),
                is_playlist=True,
                media_id=str(info.get("id") or ""),
                uploader=str(info.get("uploader") or info.get("channel") or ""),
                thumbnail_url=str(info.get("thumbnail") or ""),
                playlist_entries=tuple(playlist_entries),
                warnings=tuple(warnings_sink),
            )

        formats, heights = self._extract_formats(info)
        subtitles = self._extract_subtitles(info)

        return AnalyzedMedia(
            url=validated.url,
            title=str(info.get("title") or "Mídia sem título"),
            extractor=str(info.get("extractor_key") or info.get("extractor") or validated.source_kind),
            is_playlist=False,
            media_id=str(info.get("id") or ""),
            uploader=str(info.get("uploader") or info.get("channel") or ""),
            duration_seconds=self._opt_float(info.get("duration")),
            thumbnail_url=str(info.get("thumbnail") or ""),
            formats=formats,
            available_heights=heights,
            subtitles=subtitles,
            warnings=tuple(warnings_sink),
        )

    def download(self, request: DownloadRequest, ctx: TaskContext) -> TaskResult:
        """Executa download real com suporte a video, somente audio, legendas, playlists e retomada."""
        ctx.check_cancelled()
        validated = validate_download_url(request.url, allow_localhost=self._allow_localhost)

        mode = request.mode.strip().lower()
        if mode not in {"video", "audio"}:
            raise ValidationError("Modo de download inválido. Use 'video' ou 'audio'.")

        video_container = normalize_ext(request.video_container or "mp4")
        if mode == "video" and video_container not in ALLOWED_VIDEO_CONTAINERS:
            raise ValidationError("Contêiner de vídeo inválido. Use MP4, MKV ou WEBM.")

        audio_format = normalize_ext(request.audio_format or "mp3")
        if mode == "audio" and audio_format not in ALLOWED_AUDIO_FORMATS:
            raise ValidationError(
                "Formato de áudio inválido. Use MP3, WAV, FLAC, AAC, M4A, OPUS ou OGG."
            )

        base_out = ensure_writable_directory(request.output_dir)
        target_dir = base_out
        is_playlist_request = bool(request.selected_playlist_indices)

        if is_playlist_request and request.playlist_subfolder:
            folder_name = sanitize_filename(request.title_hint or "Playlist", max_length=80)
            target_dir = ensure_writable_directory(base_out / folder_name)

        warnings_sink: list[str] = []
        if mode == "audio" and audio_format in {"flac", "wav"}:
            warnings_sink.append(
                f"Nota técnica: exportar stream comprimido para {audio_format.upper()} evita perdas "
                "adicionais, mas não restaura informações perdidas na codificação original da plataforma."
            )

        opts = self._base_ydl_opts(warnings_sink)
        if validated.is_local:
            opts["proxy"] = ""
        downloaded_files: list[Path] = []
        item_errors: list[str] = []

        # Pasta de staging exclusiva do MediaForge dentro do destino:
        # 1) Mantem retomada (.part) para a mesma URL + modo + formato
        # 2) Permite promover o arquivo final atomicamente resolvendo colisoes (arquivo (1).ext)
        #    sem sobrescrever arquivos existentes e sem pular downloads repetidos.
        stage_key = hashlib.sha256(
            f"{validated.url}|{mode}|{video_container if mode == 'video' else audio_format}|{request.max_height}|{request.format_id}".encode()
        ).hexdigest()[:12]
        staging_dir = target_dir / f".mf_dl_{stage_key}{TEMP_FILE_SUFFIX}"
        staging_dir.mkdir(parents=True, exist_ok=True)
        work_dir = target_dir if is_playlist_request else staging_dir

        # Prevencao de duplicatas em playlists sem sobrescrever arquivos existentes
        if is_playlist_request:
            opts["ignoreerrors"] = True
            opts["noplaylist"] = False
            if request.selected_playlist_indices:
                indices_str = ",".join(str(int(i)) for i in request.selected_playlist_indices)
                opts["playlist_items"] = indices_str
            prefix = "%(playlist_index)03d - " if request.playlist_numbering else ""
            outtmpl = str(work_dir / f"{prefix}%(title).120B [%(id)s].%(ext)s")
        else:
            opts["noplaylist"] = True
            outtmpl = str(work_dir / "%(title).140B [%(id)s].%(ext)s")

        opts["outtmpl"] = outtmpl
        opts["restrictfilenames"] = False
        opts["windowsfilenames"] = True

        if request.speed_limit_kbps and request.speed_limit_kbps > 0:
            opts["ratelimit"] = int(request.speed_limit_kbps) * 1024

        # Selecao de formato real
        ffmpeg_available = self._dep_manager.get_cached_or_detect("ffmpeg").is_available
        postprocessors: list[dict[str, Any]] = []

        if mode == "audio":
            opts["format"] = request.format_id or "bestaudio/best"
            if ffmpeg_available:
                postprocessors.append(
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": audio_format,
                        "preferredquality": str(int(request.audio_bitrate_kbps or 192)),
                    }
                )
            else:
                warnings_sink.append(
                    "FFmpeg ausente: o áudio foi mantido no contêiner original entregue pela plataforma."
                )
        else:
            compat_mp4 = video_container == "mp4" and request.prefer_compatible_mp4
            if request.format_id:
                opts["format"] = (
                    f"{request.format_id}+bestaudio/best"
                    if ffmpeg_available and "+" not in request.format_id
                    else request.format_id
                )
            elif request.max_height:
                mh = int(request.max_height)
                if ffmpeg_available and compat_mp4:
                    opts["format"] = (
                        f"bestvideo[height<={mh}][ext=mp4][vcodec^=avc1]+bestaudio[ext=m4a]/"
                        f"bestvideo[height<={mh}][ext=mp4]+bestaudio[ext=m4a]/"
                        f"bestvideo[height<={mh}]+bestaudio/best[height<={mh}]/best"
                    )
                elif ffmpeg_available:
                    opts["format"] = f"bestvideo[height<={mh}]+bestaudio/best[height<={mh}]/best"
                else:
                    opts["format"] = f"best[height<={mh}]/best"
            else:
                if ffmpeg_available and compat_mp4:
                    opts["format"] = (
                        "bestvideo[ext=mp4][vcodec^=avc1]+bestaudio[ext=m4a]/"
                        "bestvideo[ext=mp4]+bestaudio[ext=m4a]/"
                        "bestvideo+bestaudio/best"
                    )
                else:
                    opts["format"] = "bestvideo+bestaudio/best" if ffmpeg_available else "best"

            if ffmpeg_available:
                opts["merge_output_format"] = video_container

        if request.embed_metadata and ffmpeg_available:
            postprocessors.append({"key": "FFmpegMetadata", "add_metadata": True})

        if request.download_subtitles:
            opts["writesubtitles"] = True
            opts["writeautomaticsub"] = False
            if request.subtitle_languages:
                opts["subtitleslangs"] = list(request.subtitle_languages)

        if request.download_thumbnail:
            opts["writethumbnail"] = True

        if postprocessors:
            opts["postprocessors"] = postprocessors

        def _progress_hook(d: dict[str, Any]) -> None:
            if ctx.is_cancelled:
                raise _InternalCancelAbortError()
            prog = parse_ytdlp_progress(d)
            ctx.report_progress(
                percent=prog.percent,
                message=prog.message,
                stage=prog.stage,
                speed_bytes_per_sec=prog.speed_bytes_per_sec,
                downloaded_bytes=prog.downloaded_bytes,
                total_bytes=prog.total_bytes,
                eta_seconds=prog.eta_seconds,
            )
            if d.get("status") == "finished":
                fname = d.get("filename")
                if fname:
                    p = Path(str(fname))
                    if p.is_file() and p not in downloaded_files:
                        downloaded_files.append(p)

        def _pp_hook(d: dict[str, Any]) -> None:
            if ctx.is_cancelled:
                raise _InternalCancelAbortError()
            msg, pct = parse_postprocessor_hook(d)
            ctx.report_progress(percent=pct, message=msg, stage="postprocessing")
            if d.get("status") == "finished":
                info_dict = d.get("info_dict") or {}
                fp = info_dict.get("filepath")
                if fp:
                    p = Path(str(fp))
                    if p.is_file() and p not in downloaded_files:
                        downloaded_files.append(p)

        opts["progress_hooks"] = [_progress_hook]
        opts["postprocessor_hooks"] = [_pp_hook]

        ctx.report_progress(percent=1.0, message="Conectando à fonte de mídia...", stage="preparing")

        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(validated.url, download=True)
                self._collect_final_paths(info, ydl, downloaded_files, item_errors)
        except _InternalCancelAbortError as exc:
            raise TaskCancelledError("Download cancelado pelo usuário.") from exc
        except TaskCancelledError:
            raise
        except Exception as exc:
            raise DownloadError(
                self._friendly_error_message(str(exc)),
                details=str(exc),
                cause=exc,
            ) from exc

        # Filtra apenas arquivos finais realmente existentes no disco e promove do staging com resolucao de colisoes
        raw_existing = [p for p in dict.fromkeys(downloaded_files) if p.is_file()]
        existing_outputs: list[Path] = []
        if not is_playlist_request and staging_dir.is_dir():
            # Inclui tambem arquivos auxiliares baixados no staging (legendas, miniaturas)
            staged_files = list(raw_existing)
            for extra in sorted(staging_dir.iterdir()):
                if extra.is_file() and not extra.name.endswith(".part") and extra not in staged_files:
                    staged_files.append(extra)
            for staged in staged_files:
                if staged.parent.resolve() == staging_dir.resolve() and staged.is_file():
                    desired = target_dir / sanitize_filename(staged.name, max_length=180)
                    promoted = promote_temp_to_final(staged, desired)
                    existing_outputs.append(promoted)
                elif staged.is_file():
                    existing_outputs.append(staged)
            safe_remove_temp_file(staging_dir)
        else:
            existing_outputs = raw_existing
            if staging_dir.is_dir():
                safe_remove_temp_file(staging_dir)

        if not existing_outputs and not item_errors:
            raise DownloadError("Nenhum arquivo final foi produzido pelo download.")

        summary = (
            f"{len(existing_outputs)} arquivo(s) baixado(s)"
            + (f" ({len(item_errors)} com erro)" if item_errors else "")
        )
        return TaskResult(
            output_paths=existing_outputs,
            summary=summary,
            warnings=[*warnings_sink, *item_errors],
            metadata={
                "source_kind": validated.source_kind,
                "downloaded_count": len(existing_outputs),
                "error_count": len(item_errors),
                "output_dir": str(target_dir),
            },
        )

    @staticmethod
    def _collect_final_paths(
        info: Any,
        ydl: yt_dlp.YoutubeDL,
        sink: list[Path],
        errors: list[str],
    ) -> None:
        if info is None:
            errors.append("Um item da playlist não pôde ser baixado.")
            return
        if isinstance(info, dict) and info.get("entries"):
            for entry in info["entries"]:
                YtDlpDownloaderEngine._collect_final_paths(entry, ydl, sink, errors)
            return
        if not isinstance(info, dict):
            return

        # yt-dlp popula requested_downloads com o filepath apos merge/conversao
        req_downloads = info.get("requested_downloads") or []
        added = False
        for item in req_downloads:
            fp = item.get("filepath")
            if fp and Path(fp).is_file():
                p = Path(fp)
                if p not in sink:
                    sink.append(p)
                added = True
        if not added:
            try:
                guess = Path(ydl.prepare_filename(info))
                if guess.is_file() and guess not in sink:
                    sink.append(guess)
            except Exception as exc:
                logger.debug("Nao foi possivel inferir caminho final via prepare_filename: %s", exc)

    @staticmethod
    def _extract_formats(
        info: dict[str, Any],
    ) -> tuple[tuple[MediaFormatOption, ...], tuple[int, ...]]:
        raw_formats = info.get("formats") or []
        parsed: list[MediaFormatOption] = []
        heights: set[int] = set()

        for fmt in raw_formats:
            if not isinstance(fmt, dict):
                continue
            fid = str(fmt.get("format_id") or "")
            if not fid:
                continue
            vcodec = str(fmt.get("vcodec") or "none")
            acodec = str(fmt.get("acodec") or "none")
            height = fmt.get("height")
            width = fmt.get("width")
            height_int = int(height) if isinstance(height, (int, float)) and height > 0 else None
            width_int = int(width) if isinstance(width, (int, float)) and width > 0 else None

            if height_int and vcodec != "none":
                heights.add(height_int)
                res_label = f"{height_int}p"
            elif acodec != "none" and vcodec == "none":
                res_label = "audio only"
            else:
                res_label = str(fmt.get("resolution") or "desconhecida")

            parsed.append(
                MediaFormatOption(
                    format_id=fid,
                    ext=str(fmt.get("ext") or ""),
                    resolution=res_label,
                    height=height_int,
                    width=width_int,
                    fps=YtDlpDownloaderEngine._opt_float(fmt.get("fps")),
                    vcodec=vcodec,
                    acodec=acodec,
                    filesize_bytes=YtDlpDownloaderEngine._opt_int(fmt.get("filesize")),
                    filesize_approx_bytes=YtDlpDownloaderEngine._opt_int(fmt.get("filesize_approx")),
                    tbr_kbps=YtDlpDownloaderEngine._opt_float(fmt.get("tbr")),
                    abr_kbps=YtDlpDownloaderEngine._opt_float(fmt.get("abr")),
                    note=str(fmt.get("format_note") or ""),
                )
            )

        # Se nao houver lista de formatos (ex: link direto simples), cria entrada unica real
        if not parsed and info.get("ext"):
            h = YtDlpDownloaderEngine._opt_int(info.get("height"))
            if h:
                heights.add(h)
            parsed.append(
                MediaFormatOption(
                    format_id=str(info.get("format_id") or "direct"),
                    ext=str(info.get("ext") or ""),
                    resolution=f"{h}p" if h else "original",
                    height=h,
                    width=YtDlpDownloaderEngine._opt_int(info.get("width")),
                    fps=YtDlpDownloaderEngine._opt_float(info.get("fps")),
                    vcodec=str(info.get("vcodec") or "unknown"),
                    acodec=str(info.get("acodec") or "unknown"),
                    filesize_bytes=YtDlpDownloaderEngine._opt_int(info.get("filesize")),
                    filesize_approx_bytes=None,
                    tbr_kbps=None,
                    abr_kbps=None,
                    note="Arquivo direto",
                )
            )

        return tuple(parsed), tuple(sorted(heights, reverse=True))

    @staticmethod
    def _extract_subtitles(info: dict[str, Any]) -> tuple[SubtitleTrackOption, ...]:
        tracks: list[SubtitleTrackOption] = []
        seen: set[tuple[str, bool]] = set()
        for lang, items in (info.get("subtitles") or {}).items():
            if not isinstance(items, list) or not items:
                continue
            key = (str(lang), False)
            if key not in seen:
                seen.add(key)
                name = str(items[0].get("name") or lang) if isinstance(items[0], dict) else str(lang)
                tracks.append(SubtitleTrackOption(language=str(lang), name=name, is_auto_generated=False))
        for lang, items in (info.get("automatic_captions") or {}).items():
            if not isinstance(items, list) or not items:
                continue
            key = (str(lang), True)
            if key not in seen and str(lang) in {"pt", "pt-BR", "en", "es"}:
                seen.add(key)
                name = str(items[0].get("name") or lang) if isinstance(items[0], dict) else str(lang)
                tracks.append(SubtitleTrackOption(language=str(lang), name=f"{name} (auto)", is_auto_generated=True))
        return tuple(tracks)

    @staticmethod
    def _opt_float(val: Any) -> float | None:
        try:
            return float(val) if val is not None else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _opt_int(val: Any) -> int | None:
        try:
            return int(val) if val is not None else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _friendly_error_message(raw_error: str) -> str:
        low = raw_error.lower()
        if "private video" in low or "members-only" in low or "sign in" in low:
            return (
                "Este conteúdo é privado, restrito ou exige autenticação na plataforma. "
                "O MediaForge não contorna restrições de acesso nem coleta sessões de navegador."
            )
        if "drm" in low:
            return "Este conteúdo possui proteção DRM e não pode ser baixado pelo MediaForge."
        if "404" in low or "not found" in low:
            return "Conteúdo não encontrado na URL informada (HTTP 404)."
        if "timed out" in low or "connection" in low or "getaddrinfo" in low:
            return "Falha de conexão de rede ao acessar a fonte. Verifique sua internet e tente novamente."
        return f"Não foi possível concluir a operação de download: {raw_error[:220]}"
