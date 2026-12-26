r"""Find and replace text in many files, with a dry run, diffs and safe writes.

Python 3.10+, standard library only.

  python replace_in_files.py src -r old.example.com new.example.com          # preview
  python replace_in_files.py src -r old.example.com new.example.com --apply  # write
  python replace_in_files.py . --glob "*.py" --regex --diff \
      -r "requests\.get\((\w+)\)" "http.get(\1)"
"""

from __future__ import annotations

import argparse
import difflib
import fnmatch
import os
import re
import shutil
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

SKIP_DIRS = {".git", ".hg", ".svn", "node_modules", ".venv", "venv", "__pycache__",
             ".mypy_cache", ".pytest_cache", ".ruff_cache", ".tox", "dist", "build"}


@dataclass
class Stats:
    scanned: int = 0
    changed: int = 0
    replacements: int = 0
    skipped: dict[str, list[str]] = field(default_factory=dict)

    def skip(self, path: Path, reason: str) -> None:
        self.skipped.setdefault(reason, []).append(str(path))


def build_replacer(pairs: list[list[str]], regex: bool, ignore_case: bool, word: bool):
    """Return a function text -> (new_text, count). All literal pairs run in ONE pass."""
    flags = re.IGNORECASE if ignore_case else 0
    if regex:
        if len(pairs) != 1:
            raise ValueError("--regex takes exactly one -r pair")
        pattern, repl = pairs[0]
        if word:
            pattern = rf"\b(?:{pattern})\b"
        rx = re.compile(pattern, flags)
        rx.sub(repl, "")  # check the replacement template now (bad escape, bad group)
        return lambda text: rx.subn(repl, text)

    # Literal mode: longest first, so "foo.bar" wins over "foo"; one pass, so a->b, b->a swaps
    table = {old.casefold() if ignore_case else old: new for old, new in pairs}
    alternation = "|".join(re.escape(old) for old, _ in sorted(pairs, key=lambda p: -len(p[0])))
    if word:
        alternation = rf"\b(?:{alternation})\b"
    rx = re.compile(alternation, flags)

    def lookup(m: re.Match[str]) -> str:  # a function: backslashes in NEW stay literal
        found = m.group(0)
        return table[found.casefold() if ignore_case else found]

    return lambda text: rx.subn(lookup, text)


def iter_files(paths: list[Path], globs: list[str], excludes: list[str]):
    """Yield files below each path, skipping VCS, venv and build folders."""
    def wanted(name: str) -> bool:
        return (any(fnmatch.fnmatch(name, g) for g in globs)
                and not any(fnmatch.fnmatch(name, x) for x in excludes))

    for top in paths:
        if top.is_file():
            yield top
            continue
        for root, dirs, files in os.walk(top):  # does not follow symlinked folders
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS
                             and not any(fnmatch.fnmatch(d, x) for x in excludes))
            for name in sorted(files):
                if wanted(name):
                    yield Path(root, name)


def write_atomic(path: Path, data: bytes, before: os.stat_result) -> None:
    """Write to a temp file next to `path`, copy its permissions, then swap it in."""
    if before.st_nlink > 1:  # os.replace would split the hard link: write in place instead
        with open(path, "r+b") as f:
            f.write(data)
            f.truncate()
        return
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        shutil.copymode(path, tmp)  # mkstemp creates 0600: keep the original mode (and +x)
        os.replace(tmp, path)       # atomic: readers see the old file or the new one
    except BaseException:
        os.unlink(tmp)
        raise


def process(path: Path, replace, args: argparse.Namespace, stats: Stats) -> None:
    if path.is_symlink():
        return stats.skip(path, "symlink")
    before = path.stat()
    if before.st_size > args.max_size:
        return stats.skip(path, "too large")
    raw = path.read_bytes()
    stats.scanned += 1
    if b"\x00" in raw[:8192]:
        return stats.skip(path, "binary")
    try:
        text = raw.decode(args.encoding)  # bytes.decode keeps \r\n and a BOM exactly as is
    except UnicodeDecodeError as exc:
        return stats.skip(path, f"not {args.encoding} (byte {exc.start}), see --encoding")
    new_text, count = replace(text)
    if not count or new_text == text:
        return
    stats.changed += 1
    stats.replacements += count
    print(f"{path}: {count} replacement(s)")
    if args.diff:
        sys.stdout.writelines(difflib.unified_diff(
            text.splitlines(keepends=True), new_text.splitlines(keepends=True),
            fromfile=f"a/{path}", tofile=f"b/{path}", n=1))
    if not args.apply:
        return
    now = path.stat()
    if (now.st_mtime_ns, now.st_size) != (before.st_mtime_ns, before.st_size):
        stats.changed -= 1
        stats.replacements -= count
        return stats.skip(path, "changed while running")
    if args.backup:
        shutil.copy2(path, path.with_name(path.name + ".bak"))
    write_atomic(path, new_text.encode(args.encoding), before)


def main() -> int:
    ap = argparse.ArgumentParser(description="Find and replace in files. Preview unless --apply.")
    ap.add_argument("paths", nargs="+", type=Path, help="files or folders (searched recursively)")
    ap.add_argument("-r", "--replace", nargs=2, action="append", required=True,
                    metavar=("OLD", "NEW"), help="text to find and its replacement (repeatable)")
    ap.add_argument("--glob", action="append", help='names to include, e.g. "*.py" (repeatable)')
    ap.add_argument("--exclude", action="append", default=[], help="file or folder names to skip")
    ap.add_argument("--regex", action="store_true", help="OLD is a regex, NEW can use \\1")
    ap.add_argument("-i", "--ignore-case", action="store_true")
    ap.add_argument("-w", "--word", action="store_true", help="whole words only")
    ap.add_argument("--encoding", default="utf-8", help="file encoding (default utf-8)")
    ap.add_argument("--max-size", type=int, default=10_000_000, help="skip larger files (bytes)")
    ap.add_argument("--diff", action="store_true", help="show a unified diff per file")
    ap.add_argument("--backup", action="store_true", help="keep a .bak copy of each changed file")
    ap.add_argument("--apply", action="store_true", help="write the changes")
    args = ap.parse_args()

    try:
        replace = build_replacer(args.replace, args.regex, args.ignore_case, args.word)
    except (re.error, ValueError, IndexError) as exc:
        ap.error(f"bad pattern or replacement: {exc}")
    if any(not old for old, _ in args.replace):
        ap.error("OLD must not be empty")

    stats = Stats()
    for path in iter_files(args.paths, args.glob or ["*"], args.exclude):
        try:
            process(path, replace, args, stats)
        except OSError as exc:  # permission denied, file vanished, disk full
            stats.skip(path, f"error: {exc.strerror or exc}")

    verb = "Changed" if args.apply else "Would change"
    print(f"\n{verb} {stats.changed} file(s), {stats.replacements} replacement(s); "
          f"{stats.scanned} file(s) read.")
    errors = 0
    for reason, files in sorted(stats.skipped.items()):
        print(f"Skipped {len(files)} ({reason}): {', '.join(files[:5])}"
              + (" ..." if len(files) > 5 else ""), file=sys.stderr)
        errors += reason not in ("binary", "symlink", "too large")
    if not args.apply and stats.changed:
        print("Dry run: nothing was written. Add --apply to write the changes.")
    if errors:
        return 2
    return 0 if stats.changed else 1


if __name__ == "__main__":
    sys.exit(main())
