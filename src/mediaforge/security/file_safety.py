"""Seguranca de arquivos do usuario: preservacao de originais, staging e movimentacao atomica."""

from __future__ import annotations

import logging
import os
import re
import shutil
import threading
import uuid
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from pathlib import Path

from mediaforge.core.constants import TEMP_FILE_SUFFIX
from mediaforge.core.errors import SecurityError, ValidationError

logger = logging.getLogger(__name__)

# Caracteres proibidos em nomes de arquivo no Windows + caracteres de controle
_INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')

# Nomes reservados pelo sistema de arquivos do Windows
_WINDOWS_RESERVED_NAMES = frozenset(
    {
        "CON",
        "PRN",
        "AUX",
        "NUL",
        *(f"COM{i}" for i in range(1, 10)),
        *(f"LPT{i}" for i in range(1, 10)),
    }
)

_COLLISION_LOCK = threading.Lock()


def sanitize_filename(name: str, *, max_length: int = 160, fallback: str = "mediaforge_output") -> str:
    """Saneia um nome de arquivo preservando Unicode/acentos/emojis seguros no Windows."""
    if not name or not name.strip():
        return fallback

    cleaned = _INVALID_FILENAME_CHARS.sub("_", name)
    # Remove barras/pontos finais e espacos nas extremidades (proibidos no Windows)
    cleaned = cleaned.strip().rstrip(". ")
    cleaned = re.sub(r"\s+", " ", cleaned)

    if not cleaned:
        return fallback

    # Separa base e extensao para validar nomes reservados do Windows
    path_obj = Path(cleaned)
    stem = path_obj.stem
    suffix = path_obj.suffix

    if stem.upper() in _WINDOWS_RESERVED_NAMES:
        stem = f"_{stem}"

    # Limita comprimento mantendo a extensao intacta
    allowed_stem_len = max(1, max_length - len(suffix))
    if len(stem) > allowed_stem_len:
        stem = stem[:allowed_stem_len].rstrip(". ")
        if not stem:
            stem = fallback

    result = f"{stem}{suffix}".rstrip(". ")
    return result or fallback


def ensure_writable_directory(directory: Path) -> Path:
    """Garante que o diretorio de saida existe e aceita gravacao."""
    resolved = directory.expanduser().resolve()
    try:
        resolved.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise ValidationError(
            f"Não foi possível criar ou acessar a pasta de saída: {resolved}",
            details=str(exc),
            cause=exc,
        ) from exc

    probe = resolved / f".mf_write_probe_{uuid.uuid4().hex[:8]}{TEMP_FILE_SUFFIX}"
    try:
        probe.write_bytes(b"ok")
        probe.unlink(missing_ok=True)
    except OSError as exc:
        raise ValidationError(
            f"Sem permissão de escrita na pasta de saída: {resolved}",
            details=str(exc),
            cause=exc,
        ) from exc
    return resolved


def resolve_collision(
    desired_path: Path,
    *,
    protected_paths: Iterable[Path] = (),
) -> Path:
    """Resolve conflitos de nomes sem sobrescrever arquivos existentes ou originais.

    Exemplo:
        video.mp4 -> video (1).mp4 -> video (2).mp4
    """
    resolved_protected = {p.resolve() for p in protected_paths}
    parent = desired_path.parent
    stem = desired_path.stem
    suffix = desired_path.suffix

    candidate = desired_path
    counter = 1
    while candidate.exists() or candidate.resolve() in resolved_protected:
        candidate = parent / f"{stem} ({counter}){suffix}"
        counter += 1
        if counter > 100_000:
            raise SecurityError("Limite excedido ao resolver conflito de nomes no destino.")
    return candidate


def check_disk_space(target_dir: Path, required_bytes: int) -> None:
    """Valida se ha espaco livre minimo antes de iniciar gravacao pesada."""
    if required_bytes <= 0:
        return
    try:
        usage = shutil.disk_usage(target_dir)
    except OSError:
        return
    if usage.free < required_bytes:
        free_mb = usage.free / (1024 * 1024)
        req_mb = required_bytes / (1024 * 1024)
        raise ValidationError(
            f"Espaço em disco insuficiente na pasta de destino ({free_mb:.1f} MB livres, estimado {req_mb:.1f} MB necessários)."
        )


def build_output_path(
    output_dir: Path,
    base_name: str,
    target_ext: str,
    *,
    protected_sources: Iterable[Path] = (),
    suffix_tag: str = "",
) -> Path:
    """Constroi caminho de saida seguro, saneado e livre de colisoes."""
    safe_dir = ensure_writable_directory(output_dir)
    ext = target_ext.strip().lstrip(".").lower()
    raw_stem = f"{base_name}{suffix_tag}" if suffix_tag else base_name
    safe_name = sanitize_filename(f"{raw_stem}.{ext}" if ext else raw_stem)
    desired = safe_dir / safe_name
    return resolve_collision(desired, protected_paths=protected_sources)


def create_temp_staging_path(
    target_dir: Path,
    *,
    target_ext: str = "",
    prefix: str = "mf",
) -> Path:
    """Cria caminho temporario exclusivo no mesmo diretorio do destino para atomic move.

    Nota: Mantem a extensao real antes do sufixo ou logo no final quando motores como FFmpeg
    dependem da extensao; para compatibilidade com FFmpeg/Pillow/pypdf, coloca o marcador
    `.mediaforge.tmp` no nome preservando a extensao quando `target_ext` for informada.
    """
    safe_dir = ensure_writable_directory(target_dir)
    token = uuid.uuid4().hex[:12]
    ext = target_ext.strip().lstrip(".").lower()
    filename = (
        f".{prefix}_{token}{TEMP_FILE_SUFFIX}.{ext}"
        if ext
        else f".{prefix}_{token}{TEMP_FILE_SUFFIX}"
    )
    return safe_dir / filename


def is_mediaforge_temp_file(path: Path) -> bool:
    """Verifica se o arquivo pertence explicitamente ao staging temporario do MediaForge."""
    return TEMP_FILE_SUFFIX in path.name


def safe_remove_temp_file(path: Path | None) -> None:
    """Remove um arquivo somente se ele for um arquivo temporario do MediaForge."""
    if path is None:
        return
    if not is_mediaforge_temp_file(path):
        logger.warning("Recusada remocao de arquivo que nao e temporario do MediaForge: %s", path)
        return
    try:
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path, ignore_errors=True)
        else:
            path.unlink(missing_ok=True)
    except OSError as exc:
        logger.warning("Nao foi possivel limpar temporario %s: %s", path, exc)


def promote_temp_to_final(
    temp_path: Path,
    desired_final_path: Path,
    *,
    protected_sources: Iterable[Path] = (),
    validator: Callable[[Path], None] | None = None,
    allow_empty: bool = False,
) -> Path:
    """Valida a saida temporaria e a promove atomicamente sem sobrescrever arquivos existentes."""
    if not temp_path.is_file():
        raise ValidationError("O motor não gerou o arquivo de saída esperado.")

    if not allow_empty and temp_path.stat().st_size <= 0:
        safe_remove_temp_file(temp_path)
        raise ValidationError("O arquivo de saída gerado está vazio e foi descartado.")

    if validator is not None:
        try:
            validator(temp_path)
        except Exception:
            safe_remove_temp_file(temp_path)
            raise

    protected_resolved = {p.resolve() for p in protected_sources}
    if desired_final_path.resolve() in protected_resolved:
        desired_final_path = resolve_collision(
            desired_final_path,
            protected_paths=protected_resolved,
        )

    with _COLLISION_LOCK:
        final_path = resolve_collision(
            desired_final_path,
            protected_paths=protected_resolved,
        )
        final_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.replace(temp_path, final_path)
        except OSError:
            # Fallback seguro entre volumes diferentes (copia para tmp local e replace atomico)
            same_vol_tmp = create_temp_staging_path(
                final_path.parent,
                target_ext=final_path.suffix.lstrip("."),
                prefix="promote",
            )
            try:
                shutil.copy2(temp_path, same_vol_tmp)
                os.replace(same_vol_tmp, final_path)
            finally:
                safe_remove_temp_file(same_vol_tmp)
                safe_remove_temp_file(temp_path)
    return final_path


@contextmanager
def staged_output_file(
    output_dir: Path,
    base_name: str,
    target_ext: str,
    *,
    protected_sources: Iterable[Path] = (),
    suffix_tag: str = "",
) -> Iterator[tuple[Path, Path]]:
    """Context manager que fornece `(temp_path, desired_final_path)` e limpa falhas automaticamente."""
    desired_final = build_output_path(
        output_dir,
        base_name,
        target_ext,
        protected_sources=protected_sources,
        suffix_tag=suffix_tag,
    )
    temp_path = create_temp_staging_path(desired_final.parent, target_ext=target_ext)
    try:
        yield temp_path, desired_final
    except Exception:
        safe_remove_temp_file(temp_path)
        raise


def cleanup_stale_temp_files(directory: Path) -> int:
    """Remove apenas arquivos temporarios orfaos do MediaForge em um diretorio controlado."""
    removed = 0
    if not directory.is_dir():
        return 0
    for child in directory.iterdir():
        if is_mediaforge_temp_file(child):
            safe_remove_temp_file(child)
            removed += 1
    return removed
