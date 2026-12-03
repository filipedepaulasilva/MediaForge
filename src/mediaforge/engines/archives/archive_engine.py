"""Motor seguro de arquivos compactados (ZIP, 7Z, TAR, GZ, BZ2, XZ e extracao RAR) com defesa contra Zip Slip e bombs."""

from __future__ import annotations

import bz2
import gzip
import lzma
import shutil
import tarfile
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import py7zr
import pyzipper

from mediaforge.core.errors import ConversionError, SecurityError, ValidationError
from mediaforge.core.format_registry import normalize_ext
from mediaforge.engines.base import ConversionEngine
from mediaforge.models.task import TaskResult
from mediaforge.security.archive_guard import (
    ArchiveMemberMeta,
    ArchiveSecurityLimits,
    ensure_not_symlink_on_disk,
    is_zip_info_symlink,
    validate_archive_members,
)
from mediaforge.security.file_safety import (
    ensure_writable_directory,
    promote_temp_to_final,
    resolve_collision,
    staged_output_file,
)
from mediaforge.security.subprocess_runner import run_subprocess
from mediaforge.security.validators import validate_input_file
from mediaforge.services.dependency_manager import DependencyManager
from mediaforge.services.task_manager import TaskContext


@dataclass(frozen=True)
class ArchiveEntryInfo:
    """Entrada listada de um arquivo compactado para visualizacao na UI."""

    name: str
    size_bytes: int
    compressed_bytes: int | None
    is_dir: bool
    is_encrypted: bool = False


def _validate_cli_password(password: str | None) -> str | None:
    """Valida senha passada ao 7-Zip CLI contra caracteres de controle."""
    if not password:
        return None
    if any(ch in password for ch in ("\x00", "\r", "\n")):
        raise SecurityError("A senha informada contém caracteres de controle inválidos.")
    return password


def _detect_archive_kind(path: Path) -> str:
    lower = path.name.lower()
    if lower.endswith((".tar.gz", ".tgz")):
        return "tar.gz"
    if lower.endswith((".tar.bz2", ".tbz2")):
        return "tar.bz2"
    if lower.endswith((".tar.xz", ".txz")):
        return "tar.xz"
    return normalize_ext(path.suffix)


def _open_compressed_stream(kind: str, path: Path) -> Any:
    if kind == "gz":
        return gzip.open(path, "rb")
    if kind == "bz2":
        return bz2.open(path, "rb")
    return lzma.open(path, "rb")


class ArchiveEngine(ConversionEngine):
    """Gerencia compactacao, extracao segura, listagem e verificacao de integridade."""

    engine_name = "archive"

    def __init__(
        self,
        dep_manager: DependencyManager,
        *,
        limits: ArchiveSecurityLimits | None = None,
    ) -> None:
        self._dep_manager = dep_manager
        self._limits = limits or ArchiveSecurityLimits()

    def list_contents(self, archive_path: Path, *, password: str | None = None) -> list[ArchiveEntryInfo]:
        """Lista as entradas internas do arquivo compactado sem extrair."""
        src = validate_input_file(archive_path, strict_signature=False)
        kind = _detect_archive_kind(src)

        if kind == "zip":
            with pyzipper.AESZipFile(src, "r") as zf:
                return [
                    ArchiveEntryInfo(
                        name=zi.filename,
                        size_bytes=zi.file_size,
                        compressed_bytes=zi.compress_size,
                        is_dir=zi.is_dir(),
                        is_encrypted=bool(zi.flag_bits & 0x1),
                    )
                    for zi in zf.infolist()
                ]

        if kind == "7z":
            with py7zr.SevenZipFile(src, mode="r", password=password) as z7:
                return [
                    ArchiveEntryInfo(
                        name=info.filename,
                        size_bytes=int(info.uncompressed or 0),
                        compressed_bytes=int(info.compressed) if info.compressed is not None else None,
                        is_dir=bool(info.is_directory),
                        is_encrypted=bool(z7.needs_password()),
                    )
                    for info in z7.list()
                ]

        if kind in {"tar", "tar.gz", "tar.bz2", "tar.xz"}:
            mode = {"tar": "r:", "tar.gz": "r:gz", "tar.bz2": "r:bz2", "tar.xz": "r:xz"}[kind]
            with tarfile.open(src, mode) as tf:  # type: ignore[call-overload]
                return [
                    ArchiveEntryInfo(
                        name=m.name,
                        size_bytes=int(m.size),
                        compressed_bytes=None,
                        is_dir=m.isdir(),
                    )
                    for m in tf.getmembers()
                ]

        if kind in {"gz", "bz2", "xz"}:
            inner_name = src.stem or f"{src.name}.out"
            return [
                ArchiveEntryInfo(
                    name=inner_name,
                    size_bytes=src.stat().st_size,
                    compressed_bytes=src.stat().st_size,
                    is_dir=False,
                )
            ]

        if kind == "rar":
            seven_zip = self._dep_manager.require_executable("7zip")
            safe_pwd = _validate_cli_password(password)
            cmd = [str(seven_zip), "l", "-slt"]
            if safe_pwd:
                cmd.append(f"-p{safe_pwd}")
            cmd.extend(["--", str(src)])
            res = run_subprocess(cmd, timeout=60.0)
            if res.returncode != 0:
                raise ConversionError("Falha ao listar conteúdo do arquivo RAR.", details=res.stderr[-300:])
            entries: list[ArchiveEntryInfo] = []
            cur_path = ""
            cur_size = 0
            cur_dir = False
            for line in res.stdout.splitlines():
                if line.startswith("Path = "):
                    if cur_path and cur_path != str(src):
                        entries.append(ArchiveEntryInfo(cur_path, cur_size, None, cur_dir))
                    cur_path = line[7:].strip()
                    cur_size = 0
                    cur_dir = False
                elif line.startswith("Size = "):
                    try:
                        cur_size = int(line[7:].strip() or 0)
                    except ValueError:
                        cur_size = 0
                elif line.startswith("Folder = +"):
                    cur_dir = True
            if cur_path and cur_path != str(src):
                entries.append(ArchiveEntryInfo(cur_path, cur_size, None, cur_dir))
            return entries

        raise ValidationError(f"Formato compactado não suportado para listagem: '{kind}'.")

    def verify_integrity(self, archive_path: Path, *, password: str | None = None) -> tuple[bool, str]:
        """Verifica integridade estrutural e de checksums do arquivo compactado."""
        src = validate_input_file(archive_path, strict_signature=False)
        kind = _detect_archive_kind(src)
        try:
            if kind == "zip":
                with pyzipper.AESZipFile(src, "r") as zf:
                    if password:
                        zf.setpassword(password.encode("utf-8"))
                    bad = zf.testzip()
                    if bad is not None:
                        return False, f"Entrada corrompida no ZIP: {bad}"
                return True, "Integridade ZIP verificada com sucesso."

            if kind == "7z":
                with py7zr.SevenZipFile(src, mode="r", password=password) as z7:
                    ok = z7.testzip()
                    if ok is not None:
                        return False, f"Entrada corrompida no 7Z: {ok}"
                return True, "Integridade 7Z verificada com sucesso."

            if kind in {"tar", "tar.gz", "tar.bz2", "tar.xz"}:
                mode = {"tar": "r:", "tar.gz": "r:gz", "tar.bz2": "r:bz2", "tar.xz": "r:xz"}[kind]
                with tarfile.open(src, mode) as tf:  # type: ignore[call-overload]
                    members = tf.getmembers()
                return True, f"Arquivo TAR íntegro ({len(members)} entrada(s))."

            if kind in {"gz", "bz2", "xz"}:
                with _open_compressed_stream(kind, src) as fh:
                    while fh.read(128 * 1024):
                        pass
                return True, f"Fluxo {kind.upper()} íntegro."

            if kind == "rar":
                seven_zip = self._dep_manager.require_executable("7zip")
                safe_pwd = _validate_cli_password(password)
                cmd = [str(seven_zip), "t"]
                if safe_pwd:
                    cmd.append(f"-p{safe_pwd}")
                cmd.extend(["--", str(src)])
                res = run_subprocess(cmd, timeout=120.0)
                if res.returncode == 0:
                    return True, "Integridade RAR verificada via 7-Zip."
                return False, "Falha na verificação de integridade RAR."
        except Exception as exc:
            return False, f"Arquivo compactado inválido ou senha incorreta: {exc}"

        return False, f"Formato não suportado para verificação: {kind}"

    def create_archive(
        self,
        source_paths: list[Path],
        output_dir: Path,
        target_format: str,
        options: dict[str, Any],
        ctx: TaskContext,
    ) -> TaskResult:
        """Compacta arquivos/pastas em ZIP, 7Z, TAR, GZ, BZ2 ou XZ (nunca RAR)."""
        if not source_paths:
            raise ValidationError("Selecione ao menos um arquivo ou pasta para compactar.")

        dst = normalize_ext(target_format)
        if dst == "rar":
            raise ValidationError(
                "Criação de arquivos RAR não é suportada (RAR possui apenas extração quando 7-Zip está instalado). "
                "Use ZIP ou 7Z."
            )
        if dst not in {"zip", "7z", "tar", "gz", "bz2", "xz"}:
            raise ValidationError(f"Formato de compactação não suportado: '{dst}'.")

        resolved_sources = [p.expanduser().resolve() for p in source_paths]
        for p in resolved_sources:
            if not p.exists():
                raise ValidationError(f"Arquivo ou pasta não encontrado: {p}")

        # Expande diretorios preservando caminhos relativos seguros
        items_to_pack: list[tuple[Path, str]] = []
        for p in resolved_sources:
            if p.is_dir():
                for child in p.rglob("*"):
                    if child.is_file() and not child.is_symlink():
                        arcname = str(Path(p.name) / child.relative_to(p)).replace("\\", "/")
                        items_to_pack.append((child, arcname))
            elif p.is_file():
                items_to_pack.append((p, p.name))

        if not items_to_pack:
            raise ValidationError("Nenhum arquivo válido encontrado para compactar.")

        level = max(0, min(9, int(options.get("compression_level", 6))))
        password = str(options.get("password") or "")
        base_name = str(options.get("archive_name") or resolved_sources[0].stem)

        # GZ/BZ2/XZ de multiplos arquivos empacota como .tar.gz / .tar.bz2 / .tar.xz
        file_ext = dst
        if dst in {"gz", "bz2", "xz"}:
            file_ext = f"tar.{dst}" if len(items_to_pack) > 1 or resolved_sources[0].is_dir() else dst

        warnings: list[str] = []
        if password and dst not in {"zip", "7z"}:
            warnings.append(
                f"O formato {dst.upper()} não suporta proteção por senha nativa; utilize ZIP ou 7Z para criptografia."
            )

        with staged_output_file(
            output_dir,
            base_name,
            file_ext,
            protected_sources=resolved_sources,
        ) as (temp_path, desired_final):
            ctx.register_temp_path(temp_path)

            if dst == "zip":
                comp = zipfile.ZIP_STORED if level == 0 else zipfile.ZIP_DEFLATED
                if password:
                    with pyzipper.AESZipFile(
                        temp_path,
                        "w",
                        compression=comp,
                        encryption=pyzipper.WZ_AES,
                        compresslevel=level if level > 0 else None,
                    ) as zf:
                        zf.setpassword(password.encode("utf-8"))
                        for idx, (fp, arcname) in enumerate(items_to_pack, start=1):
                            ctx.check_cancelled()
                            zf.write(fp, arcname=arcname)
                            ctx.report_progress(percent=(idx / len(items_to_pack)) * 95.0, message=f"Compactando {fp.name}...")
                else:
                    with zipfile.ZipFile(
                        temp_path,
                        "w",
                        compression=comp,
                        compresslevel=level if level > 0 else None,
                    ) as zf:
                        for idx, (fp, arcname) in enumerate(items_to_pack, start=1):
                            ctx.check_cancelled()
                            zf.write(fp, arcname=arcname)
                            ctx.report_progress(percent=(idx / len(items_to_pack)) * 95.0, message=f"Compactando {fp.name}...")

            elif dst == "7z":
                with py7zr.SevenZipFile(temp_path, mode="w", password=password or None) as z7:
                    for idx, (fp, arcname) in enumerate(items_to_pack, start=1):
                        ctx.check_cancelled()
                        z7.write(fp, arcname=arcname)
                        ctx.report_progress(percent=(idx / len(items_to_pack)) * 95.0, message=f"Compactando {fp.name}...")

            elif file_ext in {"tar", "tar.gz", "tar.bz2", "tar.xz"}:
                mode = {
                    "tar": "w:",
                    "tar.gz": "w:gz",
                    "tar.bz2": "w:bz2",
                    "tar.xz": "w:xz",
                }[file_ext]
                with tarfile.open(temp_path, mode) as tf:  # type: ignore[call-overload]
                    for idx, (fp, arcname) in enumerate(items_to_pack, start=1):
                        ctx.check_cancelled()
                        tf.add(fp, arcname=arcname, recursive=False)
                        ctx.report_progress(percent=(idx / len(items_to_pack)) * 95.0, message=f"Empacotando {fp.name}...")

            else:
                # Arquivo unico .gz / .bz2 / .xz
                single_file = items_to_pack[0][0]
                if dst == "gz":
                    with single_file.open("rb") as src_f, gzip.open(temp_path, "wb", compresslevel=level) as out_f:
                        shutil.copyfileobj(src_f, out_f)
                elif dst == "bz2":
                    with single_file.open("rb") as src_f, bz2.open(temp_path, "wb", compresslevel=max(1, level)) as out_f:
                        shutil.copyfileobj(src_f, out_f)
                elif dst == "xz":
                    with single_file.open("rb") as src_f, lzma.open(temp_path, "wb", preset=level) as out_f:
                        shutil.copyfileobj(src_f, out_f)

            final_path = promote_temp_to_final(
                temp_path,
                desired_final,
                protected_sources=resolved_sources,
            )

        return TaskResult(
            output_paths=[final_path],
            summary=f"Compactado(s) {len(items_to_pack)} arquivo(s) em {final_path.name}",
            warnings=warnings,
            metadata={"packed_files": len(items_to_pack), "format": file_ext},
        )

    def extract_archive(
        self,
        archive_path: Path,
        destination_dir: Path,
        options: dict[str, Any],
        ctx: TaskContext,
    ) -> TaskResult:
        """Extrai arquivo compactado com protecao total contra Zip Slip, symlinks, bombs e sobrescrita."""
        ctx.check_cancelled()
        src = validate_input_file(archive_path, strict_signature=False)
        dest_root = ensure_writable_directory(destination_dir)
        kind = _detect_archive_kind(src)
        password = str(options.get("password") or "") or None
        selected = set(options.get("selected_members") or [])
        limits = options.get("limits") or self._limits
        extracted: list[Path] = []

        if kind == "zip":
            with pyzipper.AESZipFile(src, "r") as zf:
                if password:
                    zf.setpassword(password.encode("utf-8"))
                infolist = [
                    zi for zi in zf.infolist() if not selected or zi.filename in selected
                ]
                metas = [
                    ArchiveMemberMeta(
                        name=zi.filename,
                        uncompressed_size=zi.file_size,
                        compressed_size=zi.compress_size,
                        is_dir=zi.is_dir(),
                        is_symlink=is_zip_info_symlink(zi.external_attr),
                    )
                    for zi in infolist
                ]
                validated = validate_archive_members(metas, dest_root, limits=limits)
                total_written = 0
                for idx, (meta, target_path) in enumerate(validated, start=1):
                    ctx.check_cancelled()
                    if meta.is_dir:
                        target_path.mkdir(parents=True, exist_ok=True)
                        continue
                    ensure_not_symlink_on_disk(target_path)
                    safe_target = resolve_collision(target_path)
                    safe_target.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(meta.name, "r") as src_f, safe_target.open("wb") as dst_f:
                        written = self._copy_stream_with_limit(
                            src_f,
                            dst_f,
                            max_bytes=limits.max_single_file_bytes,
                            total_so_far=total_written,
                            max_total=limits.max_total_uncompressed_bytes,
                        )
                        total_written += written
                    extracted.append(safe_target)
                    ctx.report_progress(percent=(idx / max(1, len(validated))) * 100.0, message=f"Extraindo {safe_target.name}...")

        elif kind in {"tar", "tar.gz", "tar.bz2", "tar.xz"}:
            mode = {"tar": "r:", "tar.gz": "r:gz", "tar.bz2": "r:bz2", "tar.xz": "r:xz"}[kind]
            with tarfile.open(src, mode) as tf:  # type: ignore[call-overload]
                members = [
                    m for m in tf.getmembers() if not selected or m.name in selected
                ]
                metas = [
                    ArchiveMemberMeta(
                        name=m.name,
                        uncompressed_size=int(m.size),
                        is_dir=m.isdir(),
                        is_symlink=m.issym(),
                        is_hardlink=m.islnk(),
                        is_device=m.isdev() or m.isfifo(),
                    )
                    for m in members
                ]
                validated = validate_archive_members(metas, dest_root, limits=limits)
                member_by_name = {m.name: m for m in members}
                total_written = 0
                for idx, (meta, target_path) in enumerate(validated, start=1):
                    ctx.check_cancelled()
                    if meta.is_dir:
                        target_path.mkdir(parents=True, exist_ok=True)
                        continue
                    ensure_not_symlink_on_disk(target_path)
                    safe_target = resolve_collision(target_path)
                    safe_target.parent.mkdir(parents=True, exist_ok=True)
                    raw_stream = tf.extractfile(member_by_name[meta.name])
                    if raw_stream is None:
                        continue
                    with raw_stream, safe_target.open("wb") as dst_f:
                        written = self._copy_stream_with_limit(
                            raw_stream,
                            dst_f,
                            max_bytes=limits.max_single_file_bytes,
                            total_so_far=total_written,
                            max_total=limits.max_total_uncompressed_bytes,
                        )
                        total_written += written
                    extracted.append(safe_target)
                    ctx.report_progress(percent=(idx / max(1, len(validated))) * 100.0, message=f"Extraindo {safe_target.name}...")

        elif kind == "7z":
            with py7zr.SevenZipFile(src, mode="r", password=password) as z7:
                all_infos = [
                    info for info in z7.list() if not selected or info.filename in selected
                ]
                metas = [
                    ArchiveMemberMeta(
                        name=info.filename,
                        uncompressed_size=int(info.uncompressed or 0),
                        compressed_size=int(info.compressed) if info.compressed is not None else None,
                        is_dir=bool(info.is_directory),
                        is_symlink=bool(getattr(info, "is_symlink", False)),
                    )
                    for info in all_infos
                ]
                validated = validate_archive_members(metas, dest_root, limits=limits)
                with tempfile.TemporaryDirectory(prefix="mf_7z_") as stage_dir:
                    stage = Path(stage_dir)
                    target_names = [m.name for m, _ in validated if not m.is_dir]
                    if target_names:
                        z7.extract(path=stage, targets=target_names)
                    for meta, target_path in validated:
                        if meta.is_dir:
                            target_path.mkdir(parents=True, exist_ok=True)
                            continue
                        staged_file = stage / meta.name
                        if staged_file.is_symlink():
                            raise SecurityError(f"Link simbólico bloqueado na extração 7Z: {meta.name}")
                        if staged_file.is_file():
                            safe_target = resolve_collision(target_path)
                            safe_target.parent.mkdir(parents=True, exist_ok=True)
                            shutil.move(str(staged_file), str(safe_target))
                            extracted.append(safe_target)

        elif kind in {"gz", "bz2", "xz"}:
            out_name = src.stem or f"{src.name}_extracted"
            safe_target = resolve_collision(dest_root / out_name)
            with _open_compressed_stream(kind, src) as src_f, safe_target.open("wb") as dst_f:
                self._copy_stream_with_limit(
                    src_f,
                    dst_f,
                    max_bytes=limits.max_single_file_bytes,
                    total_so_far=0,
                    max_total=limits.max_total_uncompressed_bytes,
                )
            extracted.append(safe_target)

        elif kind == "rar":
            seven_zip = self._dep_manager.require_executable("7zip")
            # Audita entradas ANTES de extrair qualquer byte via 7-Zip
            listed = self.list_contents(src, password=password)
            metas = [
                ArchiveMemberMeta(
                    name=e.name,
                    uncompressed_size=e.size_bytes,
                    is_dir=e.is_dir,
                )
                for e in listed
                if not selected or e.name in selected
            ]
            validated = validate_archive_members(metas, dest_root, limits=limits)
            with tempfile.TemporaryDirectory(prefix="mf_rar_") as stage_dir:
                safe_pwd = _validate_cli_password(password)
                cmd = [str(seven_zip), "x", "-y", f"-o{stage_dir}"]
                if safe_pwd:
                    cmd.append(f"-p{safe_pwd}")
                cmd.extend(["--", str(src)])
                res = run_subprocess(cmd, cancel_event=ctx.cancel_event, timeout=300.0)
                if res.returncode != 0:
                    raise ConversionError("Falha ao extrair arquivo RAR via 7-Zip.", details=res.stderr[-300:])
                stage = Path(stage_dir)
                for meta, target_path in validated:
                    if meta.is_dir:
                        target_path.mkdir(parents=True, exist_ok=True)
                        continue
                    staged_file = stage / meta.name
                    if staged_file.is_symlink():
                        raise SecurityError(f"Link simbólico bloqueado na extração RAR: {meta.name}")
                    if staged_file.is_file():
                        safe_target = resolve_collision(target_path)
                        safe_target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.move(str(staged_file), str(safe_target))
                        extracted.append(safe_target)
        else:
            raise ValidationError(f"Formato compactado não suportado para extração: '{kind}'.")

        return TaskResult(
            output_paths=extracted,
            summary=f"{len(extracted)} arquivo(s) extraído(s) com segurança em {dest_root.name}",
            metadata={"extracted_count": len(extracted), "destination": str(dest_root)},
        )

    def convert(
        self,
        source_path: Path,
        output_dir: Path,
        target_format: str,
        options: dict[str, Any],
        ctx: TaskContext,
    ) -> TaskResult:
        """Reempacota um arquivo compactado para outro formato passando pelas validacoes de seguranca."""
        src = validate_input_file(source_path, strict_signature=False)
        with tempfile.TemporaryDirectory(prefix="mf_repack_") as tmp_dir:
            extract_dir = Path(tmp_dir) / "extracted"
            extract_dir.mkdir()
            self.extract_archive(src, extract_dir, options, ctx)
            children = list(extract_dir.iterdir())
            if not children:
                raise ConversionError("O arquivo compactado de origem está vazio.")
            pack_opts = dict(options)
            pack_opts.setdefault("archive_name", src.stem)
            return self.create_archive(children, output_dir, target_format, pack_opts, ctx)

    @staticmethod
    def _copy_stream_with_limit(
        src_stream: Any,
        dst_stream: Any,
        *,
        max_bytes: int,
        total_so_far: int,
        max_total: int,
    ) -> int:
        written = 0
        while chunk := src_stream.read(128 * 1024):
            written += len(chunk)
            if written > max_bytes or (total_so_far + written) > max_total:
                raise SecurityError(
                    "Extração interrompida: fluxo real excedeu o limite seguro de bytes (proteção contra archive bomb)."
                )
            dst_stream.write(chunk)
        return written
