"""safe_extract.py: unpack zip and tar archives you did not create yourself.

Checks every member before writing anything, extracts into a temporary
folder next to the destination and renames it into place only on success.
Standard library only, Python 3.10+.
"""
from __future__ import annotations

import argparse
import shutil
import stat
import sys
import tarfile
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


class UnsafeArchive(Exception):
    """The archive breaks a rule, so nothing was extracted."""


@dataclass
class Limits:
    max_files: int = 10_000
    max_total: int = 1 << 30  # 1 GiB unpacked
    max_ratio: float = 100.0  # unpacked bytes per byte of archive


def check_name(name: str, is_dir: bool) -> str:
    """Refuse names that zipfile would silently rewrite and tarfile might obey."""
    path = PurePosixPath(name.replace("\\", "/"))  # "./a/" -> "a", "." stays "."
    if path.is_absolute() or ".." in path.parts:
        raise UnsafeArchive(f"path leaves the folder: {name!r}")
    if path.parts and ":" in path.parts[0]:
        raise UnsafeArchive(f"drive letter in path: {name!r}")
    if not path.parts and not is_dir:
        raise UnsafeArchive(f"file with an empty name: {name!r}")
    return path.as_posix().casefold()


def check_totals(count: int, total: int, archive: Path, limits: Limits) -> None:
    if count > limits.max_files:
        raise UnsafeArchive(f"{count:,} members, limit is {limits.max_files:,}")
    if total > limits.max_total:
        raise UnsafeArchive(f"{total:,} bytes unpacked, limit is {limits.max_total:,}")
    ratio = total / max(archive.stat().st_size, 1)
    if ratio > limits.max_ratio:
        raise UnsafeArchive(f"expands {ratio:,.0f}:1, limit is {limits.max_ratio:,.0f}:1")


def plan_zip(zf: zipfile.ZipFile, archive: Path, limits: Limits) -> int:
    seen: set[str] = set()
    total = 0
    for info in zf.infolist():
        key = check_name(info.filename, info.is_dir())
        if key in seen:  # exact or case-only duplicate: one would overwrite the other
            raise UnsafeArchive(f"duplicate name: {info.filename!r}")
        seen.add(key)
        if stat.S_ISLNK(info.external_attr >> 16):
            raise UnsafeArchive(f"symlink entry: {info.filename!r}")
        if info.flag_bits & 0x1:
            raise UnsafeArchive(f"encrypted entry: {info.filename!r}")
        total += info.file_size  # zipfile never writes more than this (tested)
    check_totals(len(seen), total, archive, limits)
    return len(seen)


def plan_tar(tf: tarfile.TarFile, archive: Path, limits: Limits) -> int:
    if not hasattr(tarfile, "data_filter"):
        raise UnsafeArchive("this Python has no tarfile filters, upgrade it")
    seen: set[str] = set()
    total = 0
    for member in tf:  # reads one header at a time
        key = check_name(member.name, member.isdir())
        if key in seen:
            raise UnsafeArchive(f"duplicate name: {member.name!r}")
        seen.add(key)
        if not (member.isfile() or member.isdir() or member.issym() or member.islnk()):
            raise UnsafeArchive(f"device or fifo: {member.name!r}")
        total += member.size
        # Check before the loop asks for the next header: in a .tar.gz, reaching
        # it means decompressing this member's data first
        check_totals(len(seen), total, archive, limits)
    return len(seen)


def safe_extract(archive: Path, dest: Path, limits: Limits | None = None) -> int:
    """Extract archive into dest (which must not exist). Returns the member count."""
    limits = limits or Limits()
    if dest.exists():
        raise UnsafeArchive(f"{dest} already exists, pick a new folder")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=f".{dest.name}-", dir=dest.parent))
    try:
        if zipfile.is_zipfile(archive):
            with zipfile.ZipFile(archive) as zf:
                count = plan_zip(zf, archive, limits)
                zf.extractall(tmp)
        elif tarfile.is_tarfile(archive):
            with tarfile.open(archive) as tf:
                count = plan_tar(tf, archive, limits)
                tf.extractall(tmp, filter="data")  # links stay inside, no setuid
        else:
            raise UnsafeArchive(f"{archive} is not a zip or tar file")
        tmp.chmod(0o755)  # mkdtemp creates it as 0700
        tmp.rename(dest)
        return count
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("archive", type=Path)
    ap.add_argument("dest", type=Path, help="new folder to create")
    ap.add_argument("--max-files", type=int, default=Limits.max_files)
    ap.add_argument("--max-total-mb", type=int, default=Limits.max_total >> 20)
    ap.add_argument("--max-ratio", type=float, default=Limits.max_ratio)
    args = ap.parse_args()
    limits = Limits(args.max_files, args.max_total_mb << 20, args.max_ratio)
    try:
        count = safe_extract(args.archive, args.dest, limits)
    except (UnsafeArchive, zipfile.BadZipFile, tarfile.TarError, OSError) as exc:
        print(f"refused {args.archive.name}: {exc}", file=sys.stderr)
        return 1
    print(f"extracted {count} members to {args.dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
