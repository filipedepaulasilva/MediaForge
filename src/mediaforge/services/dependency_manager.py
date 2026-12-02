"""Gerenciador central de dependencias essenciais e opcionais do MediaForge."""

from __future__ import annotations

import logging
import os
import re
import shutil
import tempfile
import urllib.parse
import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

import requests

from mediaforge.core.errors import DependencyMissingError, SecurityError, ValidationError
from mediaforge.core.paths import AppPaths
from mediaforge.models.dependency import DependencyInfo, DependencySpec, DependencyStatus, DependencyTier
from mediaforge.security.archive_guard import ArchiveMemberMeta, is_zip_info_symlink, validate_archive_members
from mediaforge.security.subprocess_runner import run_subprocess
from mediaforge.security.validators import verify_sha256
from mediaforge.storage.repositories import DependencyCacheRepository

logger = logging.getLogger(__name__)

# Fontes oficiais conhecidas (HTTPS estrito)
OFFICIAL_ALLOWED_DOWNLOAD_HOSTS = frozenset(
    {
        "github.com",
        "objects.githubusercontent.com",
        "release-assets.githubusercontent.com",
        "raw.githubusercontent.com",
    }
)

DEPENDENCY_SPECS: tuple[DependencySpec, ...] = (
    # --- ESSENCIAIS ---
    DependencySpec(
        key="ffmpeg",
        display_name="FFmpeg",
        tier=DependencyTier.ESSENTIAL,
        executables=("ffmpeg.exe", "ffmpeg"),
        affected_modules=("Conversor de vídeo", "Conversor de áudio", "Compressor multimídia", "Downloader (mesclagem)"),
        official_url="https://github.com/BtbN/FFmpeg-Builds/releases",
        license_name="LGPL-2.1+ (build LGPL) ou GPL-3.0 (build GPL)",
        supports_auto_download=True,
        version_args=("-version",),
        notes="Motor principal de vídeo, áudio e pós-processamento.",
    ),
    DependencySpec(
        key="ffprobe",
        display_name="FFprobe",
        tier=DependencyTier.ESSENTIAL,
        executables=("ffprobe.exe", "ffprobe"),
        affected_modules=("Inspeção de mídia", "Progresso de conversão", "Validação de saída"),
        official_url="https://github.com/BtbN/FFmpeg-Builds/releases",
        license_name="LGPL-2.1+ (build LGPL) ou GPL-3.0 (build GPL)",
        supports_auto_download=True,
        version_args=("-version",),
        notes="Instalado junto com o FFmpeg.",
    ),
    DependencySpec(
        key="yt-dlp",
        display_name="yt-dlp + yt-dlp-ejs",
        tier=DependencyTier.ESSENTIAL,
        executables=("yt-dlp.exe", "yt-dlp"),
        affected_modules=("MediaForge Downloader",),
        official_url="https://github.com/yt-dlp/yt-dlp",
        license_name="Unlicense",
        supports_auto_download=False,
        version_args=("--version",),
        notes="Integrado via biblioteca Python yt-dlp + yt-dlp-ejs.",
    ),
    DependencySpec(
        key="deno",
        display_name="Deno (Runtime JS)",
        tier=DependencyTier.ESSENTIAL,
        executables=("deno.exe", "deno"),
        affected_modules=("MediaForge Downloader (YouTube EJS)",),
        official_url="https://github.com/denoland/deno/releases",
        license_name="MIT",
        supports_auto_download=True,
        version_args=("--version",),
        notes="Runtime JavaScript recomendado oficialmente pelo yt-dlp para YouTube.",
    ),
    DependencySpec(
        key="node",
        display_name="Node.js (Runtime JS alternativo)",
        tier=DependencyTier.OPTIONAL,
        executables=("node.exe", "node"),
        affected_modules=("MediaForge Downloader (alternativa ao Deno)",),
        official_url="https://nodejs.org/",
        license_name="MIT",
        supports_auto_download=False,
        version_args=("--version",),
        notes="Alternativa oficialmente suportada pelo yt-dlp (Node.js >= 20).",
    ),
    # --- OPCIONAIS ---
    DependencySpec(
        key="libreoffice",
        display_name="LibreOffice Headless",
        tier=DependencyTier.OPTIONAL,
        executables=("soffice.exe", "soffice.com", "soffice"),
        affected_modules=("Documentos DOC/DOCX/ODT/RTF -> PDF fiel", "Planilhas XLS", "Apresentações PPT/PPTX/ODP"),
        official_url="https://www.libreoffice.org/download/download-libreoffice/",
        license_name="MPL-2.0",
        supports_auto_download=False,
        version_args=("--version",),
        notes="Opcional; melhora fidelidade visual de Office/PDF e habilita formatos legados DOC/XLS/PPT.",
    ),
    DependencySpec(
        key="pandoc",
        display_name="Pandoc",
        tier=DependencyTier.OPTIONAL,
        executables=("pandoc.exe", "pandoc"),
        affected_modules=("Conversões avançadas Markdown/HTML/DOCX/ODT",),
        official_url="https://pandoc.org/installing.html",
        license_name="GPL-2.0-or-later",
        supports_auto_download=False,
        version_args=("--version",),
        notes="Opcional; melhora conversão de documentos estruturados.",
    ),
    DependencySpec(
        key="tesseract",
        display_name="Tesseract OCR",
        tier=DependencyTier.OPTIONAL,
        executables=("tesseract.exe", "tesseract"),
        affected_modules=("OCR de PDFs digitalizados e imagens",),
        official_url="https://github.com/UB-Mannheim/tesseract/wiki",
        license_name="Apache-2.0",
        supports_auto_download=False,
        version_args=("--version",),
        notes="Necessário apenas para OCR de documentos digitalizados (suporta pt/en + idiomas extras).",
    ),
    DependencySpec(
        key="calibre",
        display_name="Calibre CLI (ebook-convert)",
        tier=DependencyTier.OPTIONAL,
        executables=("ebook-convert.exe", "ebook-convert"),
        affected_modules=("Conversão completa de e-books (MOBI, AZW3, FB2, EPUB)",),
        official_url="https://calibre-ebook.com/download_windows",
        license_name="GPL-3.0",
        supports_auto_download=False,
        version_args=("--version",),
        notes="Opcional; EPUB <-> TXT/HTML/PDF funciona sem Calibre. Sem remoção de DRM.",
    ),
    DependencySpec(
        key="imagemagick",
        display_name="ImageMagick",
        tier=DependencyTier.OPTIONAL,
        executables=("magick.exe", "magick"),
        affected_modules=("Formatos de imagem especializados (fallback opcional)",),
        official_url="https://imagemagick.org/script/download.php",
        license_name="ImageMagick License",
        supports_auto_download=False,
        version_args=("-version",),
        notes="Opcional; Pillow + pillow-heif + QtSvg já cobrem os formatos principais offline.",
    ),
    DependencySpec(
        key="7zip",
        display_name="7-Zip CLI",
        tier=DependencyTier.OPTIONAL,
        executables=("7z.exe", "7z"),
        affected_modules=("Extração de RAR", "Compactação 7Z acelerada"),
        official_url="https://www.7-zip.org/download.html",
        license_name="LGPL-2.1+ (com restrição unRAR)",
        supports_auto_download=False,
        version_args=(),
        notes="Opcional; ZIP/7Z/TAR/GZ/BZ2/XZ já funcionam nativamente offline. Necessário para extrair RAR.",
    ),
)

_WINDOWS_KNOWN_DIRS: dict[str, tuple[str, ...]] = {
    "libreoffice": (
        r"C:\Program Files\LibreOffice\program",
        r"C:\Program Files (x86)\LibreOffice\program",
    ),
    "tesseract": (
        r"C:\Program Files\Tesseract-OCR",
        r"C:\Program Files (x86)\Tesseract-OCR",
    ),
    "7zip": (
        r"C:\Program Files\7-Zip",
        r"C:\Program Files (x86)\7-Zip",
    ),
    "calibre": (
        r"C:\Program Files\Calibre2",
        r"C:\Program Files (x86)\Calibre2",
    ),
    "pandoc": (
        r"C:\Program Files\Pandoc",
    ),
    "node": (
        r"C:\Program Files\nodejs",
    ),
}

_VERSION_REGEX = re.compile(r"(\d+\.\d+(?:\.\d+)?(?:-[\w.]+)?)")


def _extract_version_string(output: str) -> str:
    """Extrai a primeira linha/versao limpa da saida de --version."""
    for line in output.splitlines():
        clean = line.strip()
        if not clean:
            continue
        match = _VERSION_REGEX.search(clean)
        if match:
            return match.group(1)
        return clean[:80]
    return ""


class DependencyManager:
    """Detecta, valida, cacheia e instala ferramentas externas em diretorio local gravavel."""

    def __init__(
        self,
        paths: AppPaths,
        *,
        custom_paths: dict[str, str] | None = None,
        cache_repo: DependencyCacheRepository | None = None,
    ) -> None:
        self._paths = paths
        self._custom_paths: dict[str, str] = dict(custom_paths or {})
        self._cache_repo = cache_repo
        self._specs: dict[str, DependencySpec] = {spec.key: spec for spec in DEPENDENCY_SPECS}
        self._detected: dict[str, DependencyInfo] = {}

    def list_specs(self) -> list[DependencySpec]:
        return list(DEPENDENCY_SPECS)

    def set_custom_paths(self, custom_paths: dict[str, str]) -> None:
        self._custom_paths = {k: v for k, v in custom_paths.items() if v}

    def set_custom_path(self, dep_key: str, executable_path: str) -> DependencyInfo:
        """Define caminho manual para uma dependencia e valida imediatamente."""
        if dep_key not in self._specs:
            raise ValidationError(f"Dependência desconhecida: {dep_key}")
        if executable_path.strip():
            self._custom_paths[dep_key] = executable_path.strip()
        else:
            self._custom_paths.pop(dep_key, None)
        return self.detect_one(dep_key)

    def detect_all(self) -> dict[str, DependencyInfo]:
        """Inspeciona todas as dependencias essenciais e opcionais."""
        results: dict[str, DependencyInfo] = {}
        for spec in DEPENDENCY_SPECS:
            results[spec.key] = self.detect_one(spec.key)
        self._detected = results
        return results

    def get_cached_or_detect(self, dep_key: str) -> DependencyInfo:
        if dep_key not in self._detected:
            return self.detect_one(dep_key)
        return self._detected[dep_key]

    def available_keys(self) -> set[str]:
        """Retorna conjunto de chaves atualmente disponiveis (para FormatRegistry)."""
        if not self._detected:
            self.detect_all()
        return {k for k, info in self._detected.items() if info.is_available}

    def require_executable(self, dep_key: str) -> Path:
        """Retorna caminho validado do executavel ou lanca DependencyMissingError."""
        info = self.get_cached_or_detect(dep_key)
        if not info.is_available or info.executable_path is None:
            info = self.detect_one(dep_key)
        if not info.is_available or info.executable_path is None:
            spec = self._specs.get(dep_key)
            name = spec.display_name if spec else dep_key
            raise DependencyMissingError(
                name,
                details=info.error_message or "Executável não localizado.",
            )
        return info.executable_path

    def detect_one(self, dep_key: str) -> DependencyInfo:
        """Detecta e valida uma dependencia especifica."""
        spec = self._specs.get(dep_key)
        if spec is None:
            raise ValidationError(f"Dependência desconhecida: {dep_key}")

        # Caso especial: yt-dlp + yt-dlp-ejs embutido como pacote Python
        if dep_key == "yt-dlp":
            info = self._detect_yt_dlp_python(spec)
            if info.is_available:
                self._record(info)
                return info

        # 1. Caminho customizado configurado pelo usuario
        custom_raw = self._custom_paths.get(dep_key, "").strip()
        if custom_raw:
            custom_path = Path(custom_raw).expanduser()
            info = self._validate_executable(spec, custom_path, source="custom")
            self._record(info)
            return info

        # 2. Diretorios locais (tools_dir do app + .tools do workspace dev)
        for candidate in self._local_candidates(spec):
            if candidate.is_file():
                info = self._validate_executable(spec, candidate, source="local_tools")
                if info.is_available:
                    self._record(info)
                    return info

        # 3. PATH do sistema
        for exe_name in spec.executables:
            found = shutil.which(exe_name)
            if found:
                info = self._validate_executable(spec, Path(found), source="system_path")
                if info.is_available:
                    self._record(info)
                    return info

        # 4. Diretorios padrao conhecidos no Windows
        for known_dir in _WINDOWS_KNOWN_DIRS.get(dep_key, ()):
            base = Path(known_dir)
            for exe_name in spec.executables:
                candidate = base / exe_name
                if candidate.is_file():
                    info = self._validate_executable(spec, candidate, source="system_known")
                    if info.is_available:
                        self._record(info)
                        return info

        missing = DependencyInfo(
            spec=spec,
            status=DependencyStatus.MISSING,
            error_message=f"{spec.display_name} não encontrado no sistema ou na pasta local de ferramentas.",
        )
        self._record(missing)
        return missing

    def _detect_yt_dlp_python(self, spec: DependencySpec) -> DependencyInfo:
        try:
            import yt_dlp  # noqa: PLC0415

            yt_ver = getattr(yt_dlp.version, "__version__", "unknown")
            ejs_status = ""
            try:
                import importlib.metadata  # noqa: PLC0415

                ejs_ver = importlib.metadata.version("yt-dlp-ejs")
                ejs_status = f" (ejs {ejs_ver})"
            except Exception:
                ejs_status = " (ejs não detectado)"
            return DependencyInfo(
                spec=spec,
                status=DependencyStatus.AVAILABLE,
                executable_path=Path(yt_dlp.__file__).resolve(),
                version=f"{yt_ver}{ejs_status}",
                source="python_pkg",
            )
        except Exception as exc:
            return DependencyInfo(
                spec=spec,
                status=DependencyStatus.MISSING,
                error_message=f"Pacote Python yt-dlp indisponível: {exc}",
            )

    def _local_candidates(self, spec: DependencySpec) -> list[Path]:
        search_roots = [
            self._paths.tools_dir,
            self._paths.tools_dir / spec.key,
            self._paths.tools_dir / "ffmpeg",
            self._paths.tools_dir / "ffmpeg" / "bin",
            self._paths.tools_dir / "deno",
            self._paths.root_dir / "tools",
            self._paths.root_dir / ".tools",
            self._paths.root_dir / ".tools" / spec.key,
            self._paths.root_dir / ".tools" / "ffmpeg",
            self._paths.root_dir / ".tools" / "ffmpeg" / "bin",
            self._paths.root_dir / ".tools" / "deno",
        ]
        # Se ffprobe for procurado e ffmpeg ja foi encontrado, inclui a pasta do ffmpeg
        if spec.key == "ffprobe":
            ff = self._detected.get("ffmpeg")
            if ff and ff.executable_path is not None:
                search_roots.insert(0, ff.executable_path.parent)
        candidates: list[Path] = []
        seen: set[Path] = set()
        for root in search_roots:
            if not root.is_dir():
                continue
            for exe_name in spec.executables:
                direct = (root / exe_name).resolve()
                if direct not in seen:
                    seen.add(direct)
                    candidates.append(direct)
                # Busca rasa (1-2 niveis) dentro do subdiretorio local da ferramenta
                for sub in root.glob(f"*/{exe_name}"):
                    resolved = sub.resolve()
                    if resolved not in seen:
                        seen.add(resolved)
                        candidates.append(resolved)
                for sub in root.glob(f"*/bin/{exe_name}"):
                    resolved = sub.resolve()
                    if resolved not in seen:
                        seen.add(resolved)
                        candidates.append(resolved)
        return candidates

    def _validate_executable(
        self,
        spec: DependencySpec,
        executable: Path,
        *,
        source: str,
    ) -> DependencyInfo:
        resolved = executable.resolve()
        if not resolved.is_file():
            return DependencyInfo(
                spec=spec,
                status=DependencyStatus.INVALID,
                executable_path=resolved,
                source=source,
                error_message=f"Caminho inválido ou inexistente: {resolved}",
            )

        cmd = [str(resolved), *spec.version_args]
        try:
            res = run_subprocess(cmd, timeout=10.0)
        except Exception as exc:
            return DependencyInfo(
                spec=spec,
                status=DependencyStatus.INVALID,
                executable_path=resolved,
                source=source,
                error_message=f"Falha ao validar executável '{resolved.name}': {exc}",
            )

        combined = f"{res.stdout}\n{res.stderr}".strip()
        # 7z sem argumentos retorna 0 e imprime banner; ferramentas com --version retornam 0
        if res.returncode != 0 and not combined:
            return DependencyInfo(
                spec=spec,
                status=DependencyStatus.INVALID,
                executable_path=resolved,
                source=source,
                error_message=f"Executável retornou código {res.returncode} sem informações válidas.",
            )

        version = _extract_version_string(combined) or "detectado"
        # Checagem de versao minima de Node.js (>= 20) exigida pelo yt-dlp
        if spec.key == "node":
            major_match = re.match(r"v?(\d+)", version)
            if major_match and int(major_match.group(1)) < 20:
                return DependencyInfo(
                    spec=spec,
                    status=DependencyStatus.INCOMPATIBLE,
                    executable_path=resolved,
                    version=version,
                    source=source,
                    error_message=f"Node.js {version} é inferior ao mínimo suportado pelo yt-dlp (v20+).",
                )

        return DependencyInfo(
            spec=spec,
            status=DependencyStatus.AVAILABLE,
            executable_path=resolved,
            version=version,
            source=source,
        )

    def _record(self, info: DependencyInfo) -> None:
        self._detected[info.spec.key] = info
        if self._cache_repo is not None:
            self._cache_repo.save_status(
                dep_key=info.spec.key,
                status=info.status.value,
                executable_path=str(info.executable_path) if info.executable_path else "",
                version=info.version,
                source=info.source,
                error_message=info.error_message,
            )

    def get_best_js_runtime(self, preference: str = "auto") -> tuple[str, Path] | None:
        """Retorna (nome_runtime, caminho_executavel) para yt-dlp (Deno preferencial, Node >= 20 fallback)."""
        order = (
            ("deno", "node")
            if preference == "auto"
            else (preference, "deno" if preference == "node" else "node")
        )
        for key in order:
            info = self.get_cached_or_detect(key)
            if info.is_available and info.executable_path is not None:
                return key, info.executable_path
        return None

    def get_tessdata_dir(self) -> Path:
        """Diretorio local gravavel para modelos .traineddata do Tesseract OCR."""
        tessdata = self._paths.tools_dir / "tessdata"
        tessdata.mkdir(parents=True, exist_ok=True)
        return tessdata

    def install_zip_from_official_url(
        self,
        *,
        dep_key: str,
        url: str,
        expected_sha256: str | None = None,
        progress_cb: Callable[[float, str], None] | None = None,
    ) -> DependencyInfo:
        """Baixa e extrai ferramenta oficial em `tools_dir/<dep_key>` com validacao HTTPS, SHA-256 e Zip Slip.

        Nunca modifica o PATH global nem instala fora do cache local da aplicacao.
        """
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme.lower() != "https" or parsed.hostname not in OFFICIAL_ALLOWED_DOWNLOAD_HOSTS:
            raise SecurityError(
                f"Download bloqueado: URL '{url}' não pertence a uma fonte oficial autorizada."
            )

        target_root = self._paths.tools_dir / dep_key
        target_root.mkdir(parents=True, exist_ok=True)

        with tempfile.TemporaryDirectory(prefix=f"mf_dep_{dep_key}_") as tmp_dir:
            zip_path = Path(tmp_dir) / f"{dep_key}.zip"
            if progress_cb:
                progress_cb(5.0, f"Baixando {dep_key} de fonte oficial...")

            with (
                requests.get(
                    url,
                    headers={"User-Agent": "MediaForge-DependencyManager/1.0"},
                    timeout=120,
                    stream=True,
                ) as resp,
                zip_path.open("wb") as out,
            ):
                resp.raise_for_status()
                total = int(resp.headers.get("Content-Length") or 0)
                downloaded = 0
                for chunk in resp.iter_content(chunk_size=256 * 1024):
                    if not chunk:
                        continue
                    out.write(chunk)
                    downloaded += len(chunk)
                    if progress_cb and total > 0:
                        pct = 5.0 + (downloaded / total) * 70.0
                        progress_cb(pct, f"Baixando {dep_key}... {downloaded // (1024 * 1024)} MB")

            if expected_sha256:
                if progress_cb:
                    progress_cb(78.0, "Verificando integridade SHA-256...")
                if not verify_sha256(zip_path, expected_sha256):
                    raise SecurityError(
                        f"Verificação SHA-256 falhou para '{dep_key}'. O pacote baixado foi descartado."
                    )

            if progress_cb:
                progress_cb(82.0, "Validando e extraindo arquivos com proteção Zip Slip...")

            with zipfile.ZipFile(zip_path, "r") as zf:
                members = [
                    ArchiveMemberMeta(
                        name=zi.filename,
                        uncompressed_size=zi.file_size,
                        compressed_size=zi.compress_size,
                        is_dir=zi.is_dir(),
                        is_symlink=is_zip_info_symlink(zi.external_attr),
                    )
                    for zi in zf.infolist()
                ]
                validated = validate_archive_members(members, target_root)
                for member, dest in validated:
                    if member.is_dir:
                        dest.mkdir(parents=True, exist_ok=True)
                    else:
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        with zf.open(member.name, "r") as src_f, dest.open("wb") as dst_f:
                            shutil.copyfileobj(src_f, dst_f)

        if progress_cb:
            progress_cb(95.0, "Validando executável instalado...")

        info = self.detect_one(dep_key)
        if dep_key == "ffmpeg":
            self.detect_one("ffprobe")
        if progress_cb:
            progress_cb(100.0, f"{info.spec.display_name}: {info.status.value}")
        return info

    def summary_dict(self) -> dict[str, Any]:
        """Resumo estruturado para telas e diagnosticos."""
        if not self._detected:
            self.detect_all()
        return {
            key: {
                "name": info.spec.display_name,
                "tier": info.spec.tier.value,
                "status": info.status.value,
                "version": info.version,
                "path": str(info.executable_path) if info.executable_path else "",
                "source": info.source,
            }
            for key, info in self._detected.items()
        }

    def get_env_with_tools(self) -> dict[str, str]:
        """Retorna copia do ambiente do processo incluindo ferramentas locais sem alterar PATH global."""
        env = os.environ.copy()
        extra_dirs: list[str] = []
        for info in self._detected.values():
            if info.is_available and info.executable_path and info.source != "python_pkg":
                parent = str(info.executable_path.parent)
                if parent not in extra_dirs:
                    extra_dirs.append(parent)
        if extra_dirs:
            env["PATH"] = os.pathsep.join(extra_dirs) + os.pathsep + env.get("PATH", "")
        return env
