"""Servico seguro de verificacao de atualizacoes via GitHub Releases."""

from __future__ import annotations

import re
import urllib.parse
from dataclasses import dataclass
from pathlib import Path

import requests
from packaging.version import InvalidVersion, Version

from mediaforge import __pep440_version__, __version__
from mediaforge.core.errors import SecurityError, ValidationError
from mediaforge.security.validators import verify_sha256

_REPO_SLUG_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_ALLOWED_RELEASE_HOSTS = frozenset(
    {
        "api.github.com",
        "github.com",
        "objects.githubusercontent.com",
        "release-assets.githubusercontent.com",
    }
)


@dataclass(frozen=True)
class ReleaseAssetInfo:
    """Artefato oficial publicado em uma GitHub Release."""

    name: str
    download_url: str
    size_bytes: int


@dataclass(frozen=True)
class UpdateCheckResult:
    """Resultado honesto de verificacao de atualizacoes."""

    installed_version: str
    latest_version: str
    update_available: bool
    release_url: str
    changelog: str
    assets: tuple[ReleaseAssetInfo, ...] = ()
    status_message: str = ""
    configured: bool = True


class UpdateService:
    """Verifica novas versoes no GitHub Releases sem telemetria e sem instalacao silenciosa."""

    def __init__(self, *, repo_slug: str = "", current_version: str = __pep440_version__) -> None:
        self._repo_slug = repo_slug.strip()
        self._current_version = current_version

    @property
    def repo_slug(self) -> str:
        return self._repo_slug

    def set_repo_slug(self, repo_slug: str) -> None:
        self._repo_slug = repo_slug.strip()

    def check_for_updates(self, *, timeout: float = 15.0) -> UpdateCheckResult:
        """Consulta GitHub Releases se um repositorio oficial estiver configurado."""
        if not self._repo_slug:
            return UpdateCheckResult(
                installed_version=__version__,
                latest_version=__version__,
                update_available=False,
                release_url="",
                changelog="",
                configured=False,
                status_message=(
                    "Repositório oficial de atualizações ainda não configurado. "
                    "Informe 'usuario/repositorio' em Configurações > Atualizações quando publicado no GitHub."
                ),
            )

        if not _REPO_SLUG_RE.match(self._repo_slug):
            raise ValidationError(
                "Identificador de repositório inválido. Use o formato 'usuario/repositorio'."
            )

        api_url = f"https://api.github.com/repos/{self._repo_slug}/releases/latest"
        try:
            resp = requests.get(
                api_url,
                headers={
                    "Accept": "application/vnd.github+json",
                    "User-Agent": "MediaForge-UpdateChecker/1.0",
                },
                timeout=timeout,
            )
            resp.raise_for_status()
            data = resp.json()
        except Exception as exc:
            return UpdateCheckResult(
                installed_version=__version__,
                latest_version=__version__,
                update_available=False,
                release_url="",
                changelog="",
                configured=True,
                status_message=f"Não foi possível consultar atualizações no momento: {exc}",
            )

        tag_name = str(data.get("tag_name") or "").lstrip("vV").strip()
        release_url = str(data.get("html_url") or "")
        changelog = str(data.get("body") or "").strip()
        raw_assets = data.get("assets") or []
        assets = tuple(
            ReleaseAssetInfo(
                name=str(item.get("name") or ""),
                download_url=str(item.get("browser_download_url") or ""),
                size_bytes=int(item.get("size") or 0),
            )
            for item in raw_assets
            if isinstance(item, dict) and item.get("browser_download_url")
        )

        is_newer = False
        if tag_name:
            try:
                is_newer = Version(tag_name) > Version(self._current_version)
            except InvalidVersion:
                is_newer = tag_name != __version__

        return UpdateCheckResult(
            installed_version=__version__,
            latest_version=tag_name or __version__,
            update_available=is_newer,
            release_url=release_url,
            changelog=changelog,
            assets=assets,
            configured=True,
            status_message=(
                f"Nova versão disponível: {tag_name}"
                if is_newer
                else "Você já está utilizando a versão mais recente."
            ),
        )

    def download_release_asset(
        self,
        asset: ReleaseAssetInfo,
        destination_dir: Path,
        *,
        expected_sha256: str | None = None,
    ) -> Path:
        """Baixa um artefato de release mediante confirmacao do usuario e valida SHA-256."""
        parsed = urllib.parse.urlparse(asset.download_url)
        if parsed.scheme.lower() != "https" or parsed.hostname not in _ALLOWED_RELEASE_HOSTS:
            raise SecurityError(
                "URL de download de atualização bloqueada: origem não pertence ao GitHub Releases."
            )

        destination_dir.mkdir(parents=True, exist_ok=True)
        safe_name = Path(asset.name).name
        target = destination_dir / safe_name

        with (
            requests.get(
                asset.download_url,
                headers={"User-Agent": "MediaForge-UpdateChecker/1.0"},
                timeout=180,
                stream=True,
            ) as resp,
            target.open("wb") as out,
        ):
            resp.raise_for_status()
            for chunk in resp.iter_content(chunk_size=256 * 1024):
                if chunk:
                    out.write(chunk)

        if expected_sha256 and not verify_sha256(target, expected_sha256):
            target.unlink(missing_ok=True)
            raise SecurityError(
                "Falha na verificação SHA-256 do arquivo de atualização. Download descartado."
            )
        return target
