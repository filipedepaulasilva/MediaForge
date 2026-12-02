"""Validadores de entrada, assinaturas reais (magic bytes), hashes SHA-256 e argumentos."""

from __future__ import annotations

import hashlib
import hmac
from pathlib import Path

from mediaforge.core.errors import SecurityError, ValidationError
from mediaforge.core.format_registry import normalize_ext

# Mapeamento de magic bytes para familias conhecidas
_ZIP_BASED_EXTS = frozenset({"zip", "docx", "xlsx", "pptx", "odt", "ods", "odp", "epub"})
_ISOBMFF_EXTS = frozenset({"mp4", "mov", "m4v", "m4a", "3gp", "heic", "heif", "avif"})
_RIFF_EXTS = frozenset({"avi", "wav", "webp"})
_EBML_EXTS = frozenset({"mkv", "webm"})
_OGG_EXTS = frozenset({"ogg", "ogv", "opus"})
_OLE2_EXTS = frozenset({"doc", "xls", "ppt", "wmv", "wma"})
_TEXT_EXTS = frozenset({"txt", "md", "html", "htm", "csv", "tsv", "json", "srt", "vtt", "ass", "ssa", "svg", "fb2"})


def detect_file_signature(path: Path) -> str:
    """Detecta o tipo real aproximado do arquivo a partir dos primeiros bytes (magic bytes)."""
    try:
        with path.open("rb") as fh:
            header = fh.read(64)
    except OSError as exc:
        raise ValidationError(
            f"Não foi possível ler o arquivo de entrada: {path.name}",
            details=str(exc),
            cause=exc,
        ) from exc

    if not header:
        return "empty"

    if header.startswith(b"%PDF-"):
        return "pdf"
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if header.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if header.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    if header.startswith(b"BM"):
        return "bmp"
    if header.startswith((b"II*\x00", b"MM\x00*")):
        return "tiff"
    if header.startswith(b"\x00\x00\x01\x00"):
        return "ico"
    if header.startswith(b"8BPS"):
        return "psd"
    if header.startswith((b"PK\x03\x04", b"PK\x05\x06")):
        return "zip_container"
    if header.startswith(b"7z\xbc\xaf\x27\x1c"):
        return "7z"
    if header.startswith(b"Rar!\x1a\x07"):
        return "rar"
    if header.startswith(b"\x1f\x8b"):
        return "gz"
    if header.startswith(b"BZh"):
        return "bz2"
    if header.startswith(b"\xfd7zXZ\x00"):
        return "xz"
    if header.startswith(b"RIFF") and len(header) >= 12:
        fourcc = header[8:12]
        if fourcc == b"WEBP":
            return "webp"
        if fourcc == b"WAVE":
            return "wav"
        if fourcc == b"AVI ":
            return "avi"
        return "riff"
    if len(header) >= 12 and header[4:8] == b"ftyp":
        return "isobmff"
    if header.startswith(b"\x1a\x45\xdf\xa3"):
        return "ebml"
    if header.startswith(b"fLaC"):
        return "flac"
    if header.startswith(b"OggS"):
        return "ogg"
    if header.startswith(b"ID3") or (len(header) >= 2 and header[0] == 0xFF and (header[1] & 0xE0) == 0xE0):
        return "mp3_or_mpeg"
    if header.startswith(b"FLV\x01"):
        return "flv"
    if header.startswith(b"FORM") and len(header) >= 12 and header[8:12] in (b"AIFF", b"AIFC"):
        return "aiff"
    if header.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
        return "ole2"
    if header.startswith(b"\x30\x26\xb2\x75\x8e\x66\xcf\x11"):
        return "asf"
    if header.startswith(b"{\\rtf"):
        return "rtf"
    if header.startswith((b"P3", b"P6")):
        return "ppm"
    if header.startswith(b"MZ"):
        return "pe_executable"
    if header.startswith(b"\x7fELF"):
        return "elf_executable"

    # Heuristica de TAR (magic 'ustar' no offset 257)
    try:
        with path.open("rb") as fh:
            fh.seek(257)
            if fh.read(5) == b"ustar":
                return "tar"
    except OSError:
        pass

    # Heuristica para texto (ausencia de bytes nulos nos primeiros bytes, exceto UTF-16 BOM)
    if header.startswith((b"\xff\xfe", b"\xfe\xff")) or b"\x00" not in header:
        return "text"
    return "binary"


def _signature_matches_extension(ext: str, signature: str) -> bool:
    """Verifica se a assinatura binaria e compativel com a extensao declarada."""
    if signature in {"pe_executable", "elf_executable"}:
        return False

    ext = normalize_ext(ext)
    if ext == "pdf":
        return signature == "pdf"
    if ext == "png":
        return signature == "png"
    if ext in {"jpg", "jpeg"}:
        return signature == "jpeg"
    if ext == "gif":
        return signature == "gif"
    if ext == "webp":
        return signature == "webp"
    if ext == "bmp":
        return signature == "bmp"
    if ext == "tiff":
        return signature == "tiff"
    if ext == "ico":
        return signature == "ico"
    if ext == "psd":
        return signature == "psd"
    if ext in _ZIP_BASED_EXTS:
        return signature == "zip_container"
    if ext == "7z":
        return signature == "7z"
    if ext == "rar":
        return signature == "rar"
    if ext == "gz":
        return signature == "gz"
    if ext == "bz2":
        return signature == "bz2"
    if ext == "xz":
        return signature == "xz"
    if ext == "tar":
        return signature in {"tar", "binary", "text"}
    if ext == "flac":
        return signature == "flac"
    if ext in _OGG_EXTS:
        return signature == "ogg"
    if ext == "wav":
        return signature == "wav"
    if ext == "avi":
        return signature == "avi"
    if ext in _EBML_EXTS:
        return signature == "ebml"
    if ext in _ISOBMFF_EXTS:
        return signature in {"isobmff", "binary"}
    if ext == "rtf":
        return signature in {"rtf", "text"}
    if ext in {"wmv", "wma"}:
        return signature in {"asf", "ole2", "binary"}
    if ext in _OLE2_EXTS:
        return signature == "ole2"
    if ext in _TEXT_EXTS:
        return signature == "text"
    return True


def validate_input_file(
    path: Path,
    *,
    allow_empty: bool = False,
    strict_signature: bool = True,
    max_size_bytes: int | None = None,
) -> Path:
    """Valida existencia, permissoes, tamanho e integridade basica do arquivo de entrada."""
    resolved = path.expanduser().resolve()
    if not resolved.exists():
        raise ValidationError(f"Arquivo não encontrado: {resolved.name}")
    if not resolved.is_file():
        raise ValidationError(f"O caminho informado não é um arquivo válido: {resolved.name}")

    try:
        stat = resolved.stat()
    except OSError as exc:
        raise ValidationError(
            f"Não foi possível acessar o arquivo: {resolved.name}",
            details=str(exc),
            cause=exc,
        ) from exc

    if not allow_empty and stat.st_size <= 0:
        raise ValidationError(f"O arquivo está vazio (0 bytes): {resolved.name}")

    if max_size_bytes is not None and stat.st_size > max_size_bytes:
        raise SecurityError(
            f"O arquivo excede o limite de segurança configurado ({resolved.name})."
        )

    signature = detect_file_signature(resolved)
    if signature in {"pe_executable", "elf_executable"}:
        raise SecurityError(
            f"Arquivo executável disfarçado bloqueado por segurança: {resolved.name}"
        )

    if strict_signature and resolved.suffix:
        ext = normalize_ext(resolved.suffix)
        if not _signature_matches_extension(ext, signature):
            raise ValidationError(
                f"O conteúdo real de '{resolved.name}' ({signature}) não corresponde à extensão '.{ext}'. "
                "O arquivo pode estar corrompido ou renomeado incorretamente."
            )

    return resolved


def compute_sha256(path: Path, *, chunk_size: int = 1024 * 1024) -> str:
    """Calcula o hash SHA-256 em hexadecimal minusculo de um arquivo."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def verify_sha256(path: Path, expected_sha256: str) -> bool:
    """Compara o SHA-256 real do arquivo usando comparacao em tempo constante."""
    expected_clean = expected_sha256.strip().lower()
    if len(expected_clean) != 64:
        return False
    actual = compute_sha256(path)
    return hmac.compare_digest(actual, expected_clean)


def validate_safe_argument(value: str, *, field_name: str = "argumento") -> str:
    """Valida strings que serao passadas a subprocessos contra bytes nulos ou caracteres de controle."""
    if "\x00" in value or "\r" in value or "\n" in value:
        raise SecurityError(f"Valor inválido contendo caracteres de controle em '{field_name}'.")
    return value
