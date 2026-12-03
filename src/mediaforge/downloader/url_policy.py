"""Politica de validacao de URLs e fontes autorizadas do MediaForge Downloader."""

from __future__ import annotations

import ipaddress
import urllib.parse
from dataclasses import dataclass

from mediaforge.core.errors import SecurityError, ValidationError

# Dominios explicitamente avaliados e suportados (sem habilitar extratores indiscriminados)
AUTHORIZED_PLATFORM_HOSTS: frozenset[str] = frozenset(
    {
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com",
        "music.youtube.com",
        "youtu.be",
        "vimeo.com",
        "www.vimeo.com",
        "player.vimeo.com",
        "archive.org",
        "www.archive.org",
        "commons.wikimedia.org",
        "upload.wikimedia.org",
        "soundcloud.com",
        "www.soundcloud.com",
        "m.soundcloud.com",
    }
)

# Plataformas protegidas por DRM / assinatura fechada bloqueadas com aviso claro
BLOCKED_DRM_HOSTS: frozenset[str] = frozenset(
    {
        "netflix.com",
        "www.netflix.com",
        "primevideo.com",
        "www.primevideo.com",
        "disneyplus.com",
        "www.disneyplus.com",
        "max.com",
        "play.max.com",
        "spotify.com",
        "open.spotify.com",
        "tv.apple.com",
        "globoplay.globo.com",
        "paramountplus.com",
        "crunchyroll.com",
    }
)

DIRECT_MEDIA_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".mp4",
        ".mkv",
        ".webm",
        ".mov",
        ".avi",
        ".m4v",
        ".ogv",
        ".mp3",
        ".wav",
        ".flac",
        ".aac",
        ".m4a",
        ".ogg",
        ".opus",
    }
)


@dataclass(frozen=True)
class ValidatedUrl:
    """URL validada com classificacao de fonte."""

    url: str
    host: str
    source_kind: str  # "youtube", "direct_media", "evaluated_platform", "local_test"
    is_local: bool = False


def _extract_ip(host: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    try:
        ip = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        return None
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        return ip.ipv4_mapped
    return ip


def _is_loopback_host(host: str) -> bool:
    if host in {"localhost", "127.0.0.1", "::1"}:
        return True
    ip = _extract_ip(host)
    return bool(ip and ip.is_loopback)


def _is_private_non_loopback_ip(host: str) -> bool:
    ip = _extract_ip(host)
    if ip is None:
        return False
    return bool(
        (ip.is_private or ip.is_link_local or ip.is_reserved or ip.is_unspecified or ip.is_multicast)
        and not ip.is_loopback
    )


def validate_download_url(
    raw_url: str,
    *,
    allow_localhost: bool = False,
) -> ValidatedUrl:
    """Valida seguranca e politica de fontes autorizadas de uma URL de download."""
    cleaned = (raw_url or "").strip()
    if not cleaned:
        raise ValidationError("Informe uma URL válida para analisar ou baixar.")

    if any(ch in cleaned for ch in ("\x00", "\r", "\n", " ", "\t")):
        raise SecurityError("A URL contém espaços ou caracteres de controle inválidos.")

    if len(cleaned) > 2048:
        raise ValidationError("A URL informada excede o comprimento máximo suportado.")

    parsed = urllib.parse.urlparse(cleaned)
    scheme = parsed.scheme.lower()
    if scheme not in {"http", "https"}:
        raise SecurityError(
            f"Protocolo '{scheme or 'desconhecido'}' bloqueado. Apenas HTTP e HTTPS são permitidos."
        )

    host = (parsed.hostname or "").lower()
    if not host:
        raise ValidationError("URL inválida: domínio ausente.")

    # Bloqueia credenciais embutidas na URL (user:pass@host)
    if parsed.username or parsed.password:
        raise SecurityError(
            "URLs contendo credenciais embutidas não são permitidas por segurança."
        )

    # Bloqueia explicitamente servicos protegidos por DRM / paywall
    if host in BLOCKED_DRM_HOSTS or any(host.endswith(f".{d}") for d in BLOCKED_DRM_HOSTS):
        raise SecurityError(
            f"O serviço '{host}' utiliza proteção DRM/restrições de acesso e não é suportado pelo MediaForge."
        )

    # Loopback permitido apenas quando explicitamente habilitado (ex.: servidor HTTP local de testes)
    if _is_loopback_host(host):
        if allow_localhost:
            return ValidatedUrl(url=cleaned, host=host, source_kind="local_test", is_local=True)
        raise SecurityError(
            "Endereços locais (localhost/127.0.0.1) são bloqueados por padrão na interface."
        )

    # Bloqueia IPs privados/link-local (protecao SSRF basica)
    if _is_private_non_loopback_ip(host):
        raise SecurityError(
            "Endereços IP privados ou internos de rede não são permitidos no downloader."
        )

    # 1. YouTube (prioridade principal: videos, Shorts, playlists)
    if host in {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be"}:
        if scheme != "https":
            raise SecurityError("Use HTTPS para URLs do YouTube.")
        return ValidatedUrl(url=cleaned, host=host, source_kind="youtube")

    # 2. Outras plataformas abertas avaliadas individualmente
    if host in AUTHORIZED_PLATFORM_HOSTS:
        return ValidatedUrl(url=cleaned, host=host, source_kind="evaluated_platform")

    # 3. URL direta para arquivo de midia autorizado (extensao conhecida no path)
    path_lower = parsed.path.lower()
    if any(path_lower.endswith(ext) for ext in DIRECT_MEDIA_EXTENSIONS):
        return ValidatedUrl(url=cleaned, host=host, source_kind="direct_media")

    raise ValidationError(
        f"O domínio '{host}' não está na lista de fontes avaliadas do MediaForge e não aponta "
        "para um arquivo direto de mídia suportado. O MediaForge prioriza YouTube, URLs diretas "
        "de mídia autorizada e fontes abertas avaliadas individualmente."
    )
