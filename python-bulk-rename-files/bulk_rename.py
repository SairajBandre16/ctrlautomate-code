"""Bulk rename files with a dry run, conflict checks and undo.

Python 3.10+, standard library (Pillow is optional, for EXIF dates).

  python bulk_rename.py PHOTOS --template "{date}_{n:03}"            # preview only
  python bulk_rename.py PHOTOS --template "{date}_{n:03}" --apply    # rename
  python bulk_rename.py --undo PHOTOS/.rename-20261203-101500.json   # put names back
"""

from __future__ import annotations

import argparse
import fnmatch
import functools
import json
import os
import re
import secrets
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

WINDOWS_BAD = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
WINDOWS_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)),
                    *(f"LPT{i}" for i in range(1, 10))}


def natural_key(name: str) -> list:
    """Sort IMG_2 before IMG_10."""
    parts = re.split(r"(\d+)", name.casefold())
    return [int(part) if part.isdigit() else part for part in parts]


def split_name(name: str) -> tuple[str, str]:
    """('photo', '.JPG'), ('archive.tar', '.gz'), ('.bashrc', ''), on every Python version."""
    stem, dot, ext = name.rpartition(".")
    if not stem or not ext:  # ".bashrc", "notes.", "README"
        return name, ""
    return stem, dot + ext


class Taken(datetime):
    """A datetime that prints as 2026-07-14 in a template, or {date:%Y%m%d} for your own."""

    def __format__(self, spec: str) -> str:
        return super().__format__(spec or "%Y-%m-%d")


@functools.cache  # read each file once, even when sorting by date
def photo_date(path: Path) -> Taken:
    """When the photo was taken (EXIF DateTimeOriginal), or the file's modification time."""
    try:
        from PIL import Image

        with Image.open(path) as img:
            exif = img.getexif()
            raw = exif.get_ifd(0x8769).get(36867) or exif.get(306)  # DateTimeOriginal, DateTime
        if raw:
            return Taken.strptime(str(raw).strip("\x00 "), "%Y:%m:%d %H:%M:%S")
    except Exception:  # not an image, no Pillow, bad EXIF date: fall back to mtime
        pass
    return Taken.fromtimestamp(path.stat().st_mtime)


def new_name(path: Path, n: int, args: argparse.Namespace) -> str:
    stem, ext = split_name(unicodedata.normalize("NFC", path.name))
    for pattern, repl in args.sub:
        stem = re.sub(pattern, repl, stem)
    if args.lower:
        stem, ext = stem.lower(), ext.lower()
    fields = {"stem": stem, "n": n}
    if "{date" in args.template:
        fields["date"] = photo_date(path)
    stem = args.template.format(**fields)
    stem = re.sub(r"\s+", " ", WINDOWS_BAD.sub("_", stem)).strip(" .")
    return stem + ext if stem else ""


Plan = list[tuple[Path, Path]]


def build_plan(folder: Path, args: argparse.Namespace) -> tuple[Plan, list[str]]:
    """Work out every rename first, and refuse the whole batch if any of them is unsafe."""
    files = sorted(
        (p for p in folder.iterdir()
         if p.is_file() and not p.is_symlink() and not p.name.startswith(".")
         and fnmatch.fnmatch(p.name.casefold(), args.match.casefold())),
        key=lambda p: natural_key(p.name),
    )
    if args.sort == "date":  # number photos in the order they were taken
        files.sort(key=photo_date)
    plan, errors, seen = [], [], {}
    sources = {p.name for p in files}
    for n, src in enumerate(files, start=args.start):
        name = new_name(src, n, args)
        target = folder / name
        if not name:
            problem = "new name is empty"
        elif name.split(".")[0].upper() in WINDOWS_RESERVED:
            problem = f"'{name}' is a reserved name on Windows"
        elif len(name.encode()) > 255:
            problem = f"'{name}' is longer than 255 bytes"
        elif name.casefold() in seen:
            problem = f"'{name}' is also the new name of {seen[name.casefold()]}"
        elif name not in sources and target.exists() and not target.samefile(src):
            problem = f"'{name}' already exists and is not part of this rename"
        else:
            problem = None
        if problem:
            errors.append(f"{src.name}: {problem}")
            continue
        seen[name.casefold()] = src.name
        if name != src.name:
            plan.append((src, target))
    return plan, errors


def move_no_clobber(src: Path, dst: Path) -> None:
    """Rename src to dst, but never replace a file (os.rename does on Linux and macOS)."""
    try:
        os.link(src, dst)  # atomic: raises FileExistsError if dst exists
    except FileExistsError:
        raise
    except OSError:  # no hard links here (FAT, exFAT, some network drives)
        if os.path.lexists(dst):
            raise FileExistsError(f"{dst} already exists") from None
        os.rename(src, dst)
        return
    os.unlink(src)


def save_journal(journal: Path, steps: list[tuple[Path, Path, Path]]) -> None:
    rows = [{"src": str(s), "tmp": str(t), "dst": str(d)} for s, t, d in steps]
    journal.write_text(json.dumps(rows, indent=1), encoding="utf-8")


def run_plan(plan: Plan, journal: Path) -> int:
    """Two phases, so swaps and chains (a->b, b->c) work: every file gets a temp name first."""
    tag = secrets.token_hex(4)
    steps = [(src, src.with_name(f".~{tag}-{i}"), dst) for i, (src, dst) in enumerate(plan)]
    save_journal(journal, steps)  # written first, so --undo also works after a crash
    failed = 0
    moved, done = [], []
    for src, tmp, dst in steps:
        try:
            os.rename(src, tmp)  # tmp names are new, nothing can be replaced
            moved.append((src, tmp, dst))
        except OSError as exc:
            print(f"SKIP  {src.name}: {exc}", file=sys.stderr)
            failed += 1
    for src, tmp, dst in moved:
        try:
            move_no_clobber(tmp, dst)
            done.append((src, tmp, dst))
        except OSError as exc:
            if not os.path.lexists(src):
                os.rename(tmp, src)  # put the original name back
            print(f"FAIL  {src.name} -> {dst.name}: {exc}", file=sys.stderr)
            failed += 1
    save_journal(journal, done)  # undo only what really happened
    print(f"Renamed {len(done)} file(s), {failed} failed. Undo: --undo {journal}")
    return 1 if failed else 0


def undo(journal: Path) -> int:
    plan = []
    for step in json.loads(journal.read_text(encoding="utf-8")):
        src, tmp, dst = (Path(step[k]) for k in ("src", "tmp", "dst"))
        current = dst if dst.exists() else tmp if tmp.exists() else None
        if current is None:
            print(f"MISSING  {dst.name} (moved or deleted since)", file=sys.stderr)
        elif current != src:
            plan.append((current, src))
    return run_plan(plan, journal.with_name(journal.stem + "-undo.json"))


def main() -> int:
    ap = argparse.ArgumentParser(description="Bulk rename files. Preview unless --apply.")
    ap.add_argument("folder", nargs="?", type=Path)
    ap.add_argument("--match", default="*", help='glob for file names, for example "*.jpg"')
    ap.add_argument("--sub", nargs=2, action="append", default=[], metavar=("REGEX", "REPL"),
                    help="regex replace in the name without extension (repeatable)")
    ap.add_argument("--lower", action="store_true", help="lowercase the name and extension")
    ap.add_argument("--template", default="{stem}",
                    help='new name without extension: {stem} {n} {date}, e.g. "{date}_{n:03}"')
    ap.add_argument("--sort", choices=("name", "date"), default="name", help="order for {n}")
    ap.add_argument("--start", type=int, default=1, help="first value of {n}")
    ap.add_argument("--apply", action="store_true", help="rename for real")
    ap.add_argument("--undo", type=Path, metavar="JOURNAL")
    args = ap.parse_args()

    if args.undo:
        return undo(args.undo)
    if not args.folder or not args.folder.is_dir():
        ap.error("folder is required and must be a directory")
    folder = args.folder.resolve()  # absolute paths in the journal: undo works from anywhere
    try:
        plan, errors = build_plan(folder, args)
    except (KeyError, ValueError, IndexError, re.error) as exc:  # bad template or regex
        ap.error(f"bad --template or --sub: {exc!r}")
    for src, dst in plan:
        print(f"{src.name}  ->  {dst.name}")
    if errors:
        print(f"\n{len(errors)} problem(s), nothing renamed:", *errors,
              sep="\n  ", file=sys.stderr)
        return 2
    if not plan:
        print("Nothing to rename.")
        return 0
    if not args.apply:
        print(f"\nDry run: {len(plan)} file(s) would be renamed. Add --apply to do it.")
        return 0
    journal = folder / f".rename-{datetime.now():%Y%m%d-%H%M%S}.json"
    return run_plan(plan, journal)


if __name__ == "__main__":
    sys.exit(main())
