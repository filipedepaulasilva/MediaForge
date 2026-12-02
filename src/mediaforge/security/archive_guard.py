"""Protecao contra Zip Slip, Path Traversal, symlinks maliciosos e archive bombs."""

from __future__ import annotations

import os
import posixpath
from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath

from mediaforge.core.constants import (
    DEFAULT_MAX_ARCHIVE_COMPRESSION_RATIO,
    DEFAULT_MAX_ARCHIVE_ENTRIES,
    DEFAULT_MAX_ARCHIVE_SINGLE_FILE_BYTES,
    DEFAULT_MAX_ARCHIVE_UNCOMPRESSED_BYTES,
)
from mediaforge.core.errors import SecurityError


@dataclass(frozen=True)
class ArchiveSecurityLimits:
    """Limites configuraveis contra archive bombs e consumo abusivo de disco."""

    max_entries: int = DEFAULT_MAX_ARCHIVE_ENTRIES
    max_total_uncompressed_bytes: int = DEFAULT_MAX_ARCHIVE_UNCOMPRESSED_BYTES
    max_single_file_bytes: int = DEFAULT_MAX_ARCHIVE_SINGLE_FILE_BYTES
    max_compression_ratio: float = DEFAULT_MAX_ARCHIVE_COMPRESSION_RATIO


@dataclass(frozen=True)
class ArchiveMemberMeta:
    """Metadados normalizados de uma entrada interna de arquivo compactado."""

    name: str
    uncompressed_size: int
    compressed_size: int | None = None
    is_dir: bool = False
    is_symlink: bool = False
    is_hardlink: bool = False
    is_device: bool = False


def validate_member_target(member_name: str, destination_dir: Path) -> Path:
    """Valida que um caminho interno de arquivo compactado permanece estritamente dentro de destination_dir.

    Bloqueia:
    - Caminhos absolutos POSIX (`/etc/passwd`) e Windows (`C:\\Windows\\...`, `\\server\\share`)
    - Sequencias `..` (Zip Slip / Path Traversal)
    - Bytes nulos ou drives incorporados (`:`)
    """
    if not member_name or "\x00" in member_name:
        raise SecurityError(f"Entrada de arquivo compactado inválida ou com byte nulo: {member_name!r}")

    normalized_slashes = member_name.replace("\\", "/")

    # Bloqueia caminhos absolutos, UNC e drives Windows
    if (
        normalized_slashes.startswith("/")
        or PurePosixPath(normalized_slashes).is_absolute()
        or PureWindowsPath(member_name).is_absolute()
        or PureWindowsPath(member_name).drive
    ):
        raise SecurityError(
            f"Extração bloqueada (caminho absoluto/UNC detectado): {member_name}"
        )

    parts = [part for part in normalized_slashes.split("/") if part not in ("", ".")]
    if any(part == ".." for part in parts):
        raise SecurityError(
            f"Extração bloqueada (Zip Slip / path traversal detectado): {member_name}"
        )

    # Verifica tambem se algum segmento possui dois-pontos (ADS do NTFS ou drive)
    if any(":" in part for part in parts):
        raise SecurityError(
            f"Extração bloqueada (caractere proibido ':' em caminho interno): {member_name}"
        )

    posix_norm = posixpath.normpath(normalized_slashes)
    if posix_norm.startswith(("..", "/")):
        raise SecurityError(
            f"Extração bloqueada (normalização escapou da raiz): {member_name}"
        )

    base_resolved = destination_dir.resolve()
    target_path = (base_resolved.joinpath(*parts)).resolve() if parts else base_resolved

    try:
        target_path.relative_to(base_resolved)
    except ValueError as exc:
        raise SecurityError(
            f"Extração bloqueada: destino final escaparia da pasta escolhida ({member_name})."
        ) from exc

    # Verifica que nenhum componente intermediario existente no disco e symlink
    cursor = base_resolved
    for part in parts[:-1]:
        cursor = cursor / part
        if cursor.exists() and cursor.is_symlink():
            raise SecurityError(
                f"Extração bloqueada: link simbólico intermediário detectado em {cursor}."
            )

    return target_path


def validate_archive_members(
    members: list[ArchiveMemberMeta],
    destination_dir: Path,
    *,
    limits: ArchiveSecurityLimits | None = None,
) -> list[tuple[ArchiveMemberMeta, Path]]:
    """Audita todas as entradas de um arquivo compactado antes de extrair qualquer byte."""
    active_limits = limits or ArchiveSecurityLimits()

    if len(members) > active_limits.max_entries:
        raise SecurityError(
            f"Arquivo compactado excede o limite de {active_limits.max_entries} entradas (possível archive bomb)."
        )

    total_uncompressed = 0
    validated: list[tuple[ArchiveMemberMeta, Path]] = []

    for member in members:
        if member.is_symlink or member.is_hardlink or member.is_device:
            raise SecurityError(
                f"Extração bloqueada: link simbólico/hardlink/dispositivo malicioso detectado ({member.name})."
            )

        if member.uncompressed_size < 0:
            raise SecurityError(f"Tamanho descompactado inválido em entrada: {member.name}")

        if member.uncompressed_size > active_limits.max_single_file_bytes:
            raise SecurityError(
                f"Entrada '{member.name}' excede o limite de tamanho por arquivo ({active_limits.max_single_file_bytes} bytes)."
            )

        total_uncompressed += member.uncompressed_size
        if total_uncompressed > active_limits.max_total_uncompressed_bytes:
            raise SecurityError(
                "Tamanho total descompactado excede o limite de segurança (proteção contra archive bomb)."
            )

        # Verifica razao de compressao suspeita apenas para arquivos relevantes (> 1 MB descompactado)
        if (
            not member.is_dir
            and member.uncompressed_size >= 1024 * 1024
            and member.compressed_size is not None
            and member.compressed_size > 0
        ):
            ratio = member.uncompressed_size / member.compressed_size
            if ratio > active_limits.max_compression_ratio:
                raise SecurityError(
                    f"Taxa de compressão suspeita ({ratio:.1f}x) em '{member.name}' (proteção contra archive bomb)."
                )

        target_path = validate_member_target(member.name, destination_dir)
        validated.append((member, target_path))

    return validated


def is_zip_info_symlink(external_attr: int) -> bool:
    """Detecta se uma entrada ZIP representa um link simbolico POSIX (S_IFLNK = 0o120000)."""
    mode = (external_attr >> 16) & 0o170000
    return mode == 0o120000


def ensure_not_symlink_on_disk(path: Path) -> None:
    """Garante que o caminho alvo nao aponta para um symlink ja existente no disco."""
    if os.path.islink(path):
        raise SecurityError(f"Operação bloqueada: link simbólico detectado em {path}.")
