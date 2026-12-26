"""Zip a folder into a dated backup, verify it, and delete old backups.

Usage: python backup.py SOURCE DEST [--keep-daily 7] [--keep-weekly 4] [--keep-monthly 6]
"""
import argparse
import fnmatch
import logging
import os
import sys
import zipfile
import zlib
from datetime import datetime
from pathlib import Path

STAMP = "%Y%m%d-%H%M%S"
DEFAULT_EXCLUDES = [".git", "__pycache__", "node_modules", ".venv", "*.tmp", "*.part", "~$*"]

log = logging.getLogger("backup")


def is_excluded(name: str, patterns: list[str]) -> bool:
    return any(fnmatch.fnmatch(name, p) for p in patterns)


def collect_files(source: Path, dest: Path, excludes: list[str]) -> list[Path]:
    """Every regular file under source, minus excluded names, symlinks and the backup folder."""
    files = []
    for folder, dirs, names in os.walk(source):
        here = Path(folder)
        # Prune in place so os.walk never enters excluded folders (or the backup folder)
        dirs[:] = [d for d in dirs if not is_excluded(d, excludes) and (here / d).resolve() != dest]
        for name in names:
            path = here / name
            if is_excluded(name, excludes):
                continue
            if path.is_symlink():
                log.info("Skipping symlink %s", path.relative_to(source))
                continue
            files.append(path)
    return sorted(files)


def create_zip(source: Path, files: list[Path], target: Path, compression: int) -> list[str]:
    """Write files into target. Returns the archive names that were written."""
    written = []
    with zipfile.ZipFile(target, "x", compression=compression, strict_timestamps=False) as zf:
        for path in files:
            arcname = path.relative_to(source).as_posix()
            try:
                zf.write(path, arcname)
            except (FileNotFoundError, PermissionError) as exc:
                log.warning("Skipped %s: %s", arcname, exc)  # deleted or locked mid-backup
                continue
            written.append(arcname)
    return written


def verify_zip(target: Path, expected: list[str]) -> None:
    """Re-read every byte and check CRCs. Raises ValueError if the archive is bad."""
    try:
        with zipfile.ZipFile(target) as zf:
            if sorted(zf.namelist()) != sorted(expected):
                raise ValueError("file list in the archive does not match")
            bad = zf.testzip()
    except (zipfile.BadZipFile, zlib.error, EOFError, NotImplementedError) as exc:
        raise ValueError(f"cannot read archive: {exc}") from exc
    if bad is not None:
        raise ValueError(f"CRC check failed for {bad}")


def backup_time(path: Path, prefix: str) -> datetime | None:
    try:
        return datetime.strptime(path.name.removeprefix(prefix + "-").removesuffix(".zip"), STAMP)
    except ValueError:
        return None  # not one of our backups, never touch it


def choose_keepers(stamps: list[datetime], daily: int, weekly: int, monthly: int) -> set[datetime]:
    """Grandfather-father-son: newest backup of each of the last N days, weeks and months."""
    keep = set()
    for count, bucket in ((daily, "%Y-%m-%d"), (weekly, "%G-W%V"), (monthly, "%Y-%m")):
        seen = set()
        for stamp in sorted(stamps, reverse=True):
            key = stamp.strftime(bucket)
            if key not in seen and len(seen) < count:
                seen.add(key)
                keep.add(stamp)
    return keep


def rotate(dest: Path, prefix: str, daily: int, weekly: int, monthly: int, dry_run: bool) -> None:
    backups = {t: p for p in dest.glob(f"{prefix}-*.zip") if (t := backup_time(p, prefix))}
    keep = choose_keepers(list(backups), daily, weekly, monthly)
    for stamp, path in sorted(backups.items()):
        if stamp in keep:
            continue
        log.info("%s %s", "Would delete" if dry_run else "Deleting", path.name)
        if not dry_run:
            path.unlink()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--keep-daily", type=int, default=7)
    parser.add_argument("--keep-weekly", type=int, default=4)
    parser.add_argument("--keep-monthly", type=int, default=6)
    parser.add_argument("--exclude", action="append", default=[], help="extra name pattern to skip")
    parser.add_argument("--zstd", action="store_true", help="Zstandard compression (Python 3.14+)")
    parser.add_argument("--dry-run", action="store_true", help="show what rotation would delete")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    source, dest = args.source.resolve(), args.dest.resolve()
    if not source.is_dir():
        log.error("Source folder not found: %s", source)
        return 1
    dest.mkdir(parents=True, exist_ok=True)
    compression = zipfile.ZIP_DEFLATED
    if args.zstd:
        compression = getattr(zipfile, "ZIP_ZSTANDARD", None)
        if compression is None:
            log.error("--zstd needs Python 3.14 or newer")
            return 1

    prefix = source.name
    final = dest / f"{prefix}-{datetime.now().strftime(STAMP)}.zip"
    partial = final.with_name(final.name + ".part")
    if final.exists() or partial.exists():
        log.error("%s already exists. Is another backup running?", final.name)
        return 1
    files = collect_files(source, dest, DEFAULT_EXCLUDES + args.exclude)
    try:
        written = create_zip(source, files, partial, compression)
        verify_zip(partial, written)
    except FileExistsError:
        log.error("%s already exists. Is another backup running?", partial.name)
        return 1  # not our file, so don't delete it
    except (OSError, ValueError) as exc:
        log.error("Backup failed: %s", exc)
        partial.unlink(missing_ok=True)
        return 1
    partial.replace(final)  # only a verified archive ever gets a .zip name
    size_mb = final.stat().st_size / 1_000_000
    log.info("Created %s (%d files, %.1f MB)", final.name, len(written), size_mb)

    rotate(dest, prefix, args.keep_daily, args.keep_weekly, args.keep_monthly, args.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
