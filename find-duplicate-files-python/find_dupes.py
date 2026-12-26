"""Find duplicate files by size, then a partial hash, then a full hash.

Usage: python find_dupes.py DIR [DIR ...] [--min-size 1] [--exclude NAME] [--keep oldest|newest|shortest]
       [--prefer DIR] [--json FILE] [--move-to DIR | --link] [--apply]
Without --apply nothing is changed. Exit code: 0 on success, 1 when a file could not be read or acted on.
"""
import argparse
import filecmp
import hashlib
import json
import os
import stat
import sys
from collections import defaultdict
from pathlib import Path

CHUNK = 64 * 1024  # bytes read for the partial hash
SKIP_DIRS = {".git", ".hg", ".svn", "__pycache__", "node_modules", ".venv", "venv"}
errors = 0


def warn(msg: str) -> None:
    global errors
    errors += 1
    print(f"WARN  {msg}", file=sys.stderr)


def scan(roots: list[Path], min_size: int, skip: set[str]) -> dict[int, list[Path]]:
    """Group regular files by size. Symlinks, pipes and sockets are skipped, and a file reached
    twice (overlapping folders, hard links) is counted once, by (device, inode)."""
    by_size, seen = defaultdict(list), set()
    for root in roots:
        for folder, dirs, files in os.walk(root, onerror=lambda e: warn(f"{e.filename}: {e.strerror}")):
            dirs[:] = sorted(d for d in dirs if d not in skip)  # os.walk does not follow dir symlinks
            for name in sorted(files):
                path = Path(folder, name)
                try:
                    st = path.stat(follow_symlinks=False)
                except OSError as e:
                    warn(f"{path}: {e.strerror}")
                    continue
                if not stat.S_ISREG(st.st_mode) or st.st_size < min_size:
                    continue  # symlink, FIFO, socket, device, or too small
                if (st.st_dev, st.st_ino) in seen:
                    continue  # same file again: a hard link or a folder scanned twice
                seen.add((st.st_dev, st.st_ino))
                by_size[st.st_size].append(path)
    return {size: paths for size, paths in by_size.items() if len(paths) > 1}


def digest(path: Path, partial: bool) -> str | None:
    try:
        with open(path, "rb") as f:
            if partial:
                return hashlib.sha256(f.read(CHUNK)).hexdigest()
            return hashlib.file_digest(f, "sha256").hexdigest()  # Python 3.11+, reads in chunks
    except OSError as e:
        warn(f"{path}: {e.strerror}")
        return None


def group_by(paths: list[Path], partial: bool) -> list[list[Path]]:
    groups = defaultdict(list)
    for path in paths:
        if (h := digest(path, partial)) is not None:
            groups[h].append(path)
    return [g for g in groups.values() if len(g) > 1]


def find_duplicates(roots: list[Path], min_size: int, skip: set[str]) -> list[list[Path]]:
    dupes = []
    for size, paths in scan(roots, min_size, skip).items():
        for candidates in group_by(paths, partial=True):
            if size <= CHUNK:
                dupes.append(candidates)  # the partial hash already covered the whole file
            else:
                dupes.extend(group_by(candidates, partial=False))
    return dupes


def pick_keeper(group: list[Path], keep: str, prefer: Path | None) -> Path:
    def rank(p: Path):
        preferred = prefer is not None and p.resolve().is_relative_to(prefer)
        mtime = p.stat().st_mtime
        key = {"oldest": mtime, "newest": -mtime, "shortest": len(str(p))}[keep]
        return (not preferred, key, str(p))
    return min(group, key=rank)


def act(keeper: Path, dupe: Path, move_to: Path | None, base: Path, apply: bool) -> None:
    """Move a duplicate away (keeping its folder structure), or replace it with a hard link."""
    if not filecmp.cmp(keeper, dupe, shallow=False):  # byte check right before touching anything
        warn(f"{dupe}: changed since the scan, skipped")
        return
    if move_to:
        target = move_to / dupe.resolve().relative_to(base)
        print(f"  move {dupe} -> {target}")
        if target.exists():
            raise FileExistsError(f"{target} already exists")  # os.rename would overwrite it
        if apply:
            target.parent.mkdir(parents=True, exist_ok=True)
            os.rename(dupe, target)  # same disk only: fails instead of copying
    else:
        print(f"  link {dupe} -> {keeper}")
        if apply:
            tmp = dupe.with_name(f".{dupe.name}.dupe-link")
            os.link(keeper, tmp)  # same disk only
            try:
                os.replace(tmp, dupe)  # atomic: the path always points at the same bytes
            finally:
                tmp.unlink(missing_ok=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("roots", nargs="+", type=Path)
    ap.add_argument("--min-size", type=int, default=1, help="ignore smaller files (default 1: skip empty files)")
    ap.add_argument("--exclude", action="append", default=[], help="folder name to skip, repeatable")
    ap.add_argument("--keep", choices=["oldest", "newest", "shortest"], default="oldest")
    ap.add_argument("--prefer", type=Path, help="always keep the copy inside this folder")
    ap.add_argument("--json", type=Path, help="write the groups to a JSON file")
    action = ap.add_mutually_exclusive_group()
    action.add_argument("--move-to", type=Path, help="move duplicates into this folder")
    action.add_argument("--link", action="store_true", help="replace duplicates with hard links")
    ap.add_argument("--apply", action="store_true", help="really move or link (default: dry run)")
    args = ap.parse_args()
    prefer = args.prefer.resolve() if args.prefer else None
    base = Path(os.path.commonpath([r.resolve() for r in args.roots]))
    if args.move_to and any(args.move_to.resolve().is_relative_to(r.resolve()) for r in args.roots):
        ap.error("--move-to must be outside the scanned folders")

    groups = find_duplicates(args.roots, args.min_size, SKIP_DIRS | set(args.exclude))
    report, wasted = [], 0
    for group in sorted(groups, key=lambda g: -g[0].stat().st_size * (len(g) - 1)):
        keeper = pick_keeper(group, args.keep, prefer)
        size = keeper.stat().st_size
        wasted += size * (len(group) - 1)
        print(f"{len(group)} x {size:,} bytes, keep {keeper}")
        for dupe in (p for p in group if p != keeper):
            if args.move_to or args.link:
                try:
                    act(keeper, dupe, args.move_to, base, args.apply)
                except OSError as e:
                    warn(f"{dupe}: {e}")
            else:
                print(f"  dupe {dupe}")
        report.append({"size": size, "keep": str(keeper), "dupes": [str(p) for p in group if p != keeper]})
    if args.json:
        args.json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"{len(groups)} groups, {wasted / 1024**2:,.1f} MiB in duplicates"
          + ("" if args.apply or not (args.move_to or args.link) else " (dry run, add --apply)"))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
