"""Watch a folder and sort new files as soon as they finish downloading."""
import os
import sys
import time
from pathlib import Path

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

from organize_files import log, move_file, organize, should_skip

SETTLE_SECONDS = 3  # a file must stay unchanged this long before it moves


class NewFileHandler(FileSystemEventHandler):
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.pending: dict[Path, float] = {}  # path -> time of the last event

    def _track(self, raw_path: str | bytes) -> None:
        path = Path(os.fsdecode(raw_path))
        if path.parent == self.folder:  # ignore files inside the category folders
            self.pending[path] = time.monotonic()

    def on_created(self, event: FileSystemEvent) -> None:
        if not event.is_directory:
            self._track(event.src_path)

    def on_modified(self, event: FileSystemEvent) -> None:
        if not event.is_directory:
            self._track(event.src_path)

    def on_moved(self, event: FileSystemEvent) -> None:
        # Browsers rename "file.pdf.crdownload" to "file.pdf" when a download ends
        if not event.is_directory:
            self._track(event.dest_path)


def main() -> None:
    target = sys.argv[1] if len(sys.argv) > 1 else Path.home() / "Downloads"
    folder = Path(target).expanduser().resolve()
    organize(folder, apply=True)  # sort what is already there first

    handler = NewFileHandler(folder)
    observer = Observer()
    observer.schedule(handler, str(folder), recursive=False)
    observer.start()
    log.info("Watching %s (Ctrl+C to stop)", folder)
    try:
        while True:
            time.sleep(1)
            now = time.monotonic()
            for path, last_event in list(handler.pending.items()):
                if now - last_event < SETTLE_SECONDS:
                    continue  # still being written
                handler.pending.pop(path, None)
                if path.exists() and not should_skip(path):
                    try:
                        move_file(path, folder, apply=True)
                    except OSError as exc:
                        log.warning("SKIP %s: %s", path.name, exc)
    except KeyboardInterrupt:
        log.info("Stopped.")
    finally:
        observer.stop()
        observer.join()


if __name__ == "__main__":
    main()
