"""Sort the files in a folder into subfolders by type."""
import argparse
import json
import logging
from datetime import datetime
from pathlib import Path

RULES = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".heic"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".md", ".odt", ".rtf"},
    "Spreadsheets": {".xls", ".xlsx", ".csv", ".ods"},
    "Slides": {".ppt", ".pptx", ".key", ".odp"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz"},
    "Installers": {".exe", ".msi", ".dmg", ".pkg", ".deb", ".appimage"},
    "Audio": {".mp3", ".wav", ".flac", ".m4a", ".ogg"},
    "Video": {".mp4", ".mov", ".mkv", ".avi", ".webm"},
    "Code": {".py", ".ipynb", ".js", ".ts", ".json", ".html", ".css", ".sql"},
}
# Browsers write these while a download is still running
SKIP_SUFFIXES = {".crdownload", ".part", ".tmp", ".download"}
LOG_FILE = ".organizer-log.jsonl"

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("organizer")


def category_for(path: Path) -> str:
    suffix = path.suffix.lower()
    for category, extensions in RULES.items():
        if suffix in extensions:
            return category
    return "Other"


def unique_destination(dest: Path) -> Path:
    """Return dest, or 'name (1).ext', 'name (2).ext' ... if it already exists."""
    if not dest.exists():
        return dest
    counter = 1
    while True:
        candidate = dest.with_name(f"{dest.stem} ({counter}){dest.suffix}")
        if not candidate.exists():
            return candidate
        counter += 1


def should_skip(path: Path) -> bool:
    return (
        not path.is_file()
        or path.name.startswith(".")
        or path.suffix.lower() in SKIP_SUFFIXES
    )


def move_file(path: Path, folder: Path, apply: bool = False, by_month: bool = False) -> Path:
    target_dir = folder / category_for(path)
    if by_month:
        modified = datetime.fromtimestamp(path.stat().st_mtime)
        target_dir = target_dir / modified.strftime("%Y-%m")
    dest = unique_destination(target_dir / path.name)
    if apply:
        target_dir.mkdir(parents=True, exist_ok=True)
        # rename() never half-moves a file: on failure, the original stays put
        path.rename(dest)
        # One JSON line per move, so --undo can put every file back
        with (folder / LOG_FILE).open("a", encoding="utf-8") as f:
            f.write(json.dumps({"from": str(path), "to": str(dest)}) + "\n")
    log.info("%s %s -> %s", "MOVE" if apply else "WOULD MOVE", path.name, dest.relative_to(folder))
    return dest


def organize(folder: Path, apply: bool = False, by_month: bool = False) -> int:
    moved = 0
    for path in sorted(folder.iterdir()):
        if should_skip(path):
            continue
        try:
            move_file(path, folder, apply, by_month)
        except OSError as exc:  # e.g. the file is open in another program on Windows
            log.warning("SKIP %s: %s", path.name, exc)
            continue
        moved += 1
    return moved


def undo(folder: Path) -> int:
    log_path = folder / LOG_FILE
    if not log_path.exists():
        log.info("Nothing to undo.")
        return 0
    entries = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines() if line]
    restored = 0
    for entry in reversed(entries):
        src, original = Path(entry["to"]), Path(entry["from"])
        if src.exists() and not original.exists():
            src.rename(original)
            restored += 1
            # Remove the category (and month) folders the move left empty
            for parent in (src.parent, src.parent.parent):
                if parent != folder and parent.is_dir() and not any(parent.iterdir()):
                    parent.rmdir()
    log_path.unlink()
    log.info("Restored %d file(s).", restored)
    return restored


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", default=str(Path.home() / "Downloads"))
    parser.add_argument("--apply", action="store_true", help="move files (default is a dry run)")
    parser.add_argument("--by-month", action="store_true", help="add a YYYY-MM subfolder")
    parser.add_argument("--undo", action="store_true", help="put files back where they were")
    args = parser.parse_args()

    folder = Path(args.folder).expanduser().resolve()
    if not folder.is_dir():
        parser.error(f"not a folder: {folder}")

    if args.undo:
        undo(folder)
        return
    count = organize(folder, apply=args.apply, by_month=args.by_month)
    if not args.apply:
        log.info("Dry run: %d file(s) would move. Add --apply to move them.", count)
    else:
        log.info("Moved %d file(s).", count)


if __name__ == "__main__":
    main()
