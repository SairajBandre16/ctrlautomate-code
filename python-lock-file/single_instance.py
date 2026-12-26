"""Make sure only one copy of a script runs at a time.

Linux and macOS, standard library only. Uses flock(), so the operating system
drops the lock when the process ends, even after kill -9 or a power cut.
"""
import fcntl
import functools
import json
import os
import socket
import sys
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


class AlreadyRunning(Exception):
    def __init__(self, path: Path, holder: dict):
        self.path = path
        self.holder = holder
        self.age = time.time() - holder["started"] if "started" in holder else None
        since = f", running for {self.age:.0f} s" if self.age is not None else ""
        super().__init__(f"{path.stem} is already running (pid {holder.get('pid', '?')}{since})")


def default_lock_dir() -> Path:
    # Same folder for cron and for you: not XDG_RUNTIME_DIR, which cron usually doesn't set
    return Path(os.getenv("LOCK_DIR") or tempfile.gettempdir())


def read_holder(path: Path) -> dict:
    """Who holds the lock, as written by the holder. Empty if unknown."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}  # missing, or the holder is between truncate and write


@contextmanager
def single_instance(name: str, wait: float = 0, lock_dir: str | Path | None = None):
    """Hold an exclusive lock called `name` for the duration of the with block.

    wait=0 fails at once if another copy holds it; wait=N retries for N seconds.
    Raises AlreadyRunning when the lock stays taken.
    """
    path = Path(lock_dir or default_lock_dir()) / f"{name}.lock"
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)  # not O_TRUNC: the holder's details stay readable
    try:
        deadline = time.monotonic() + wait
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise AlreadyRunning(path, read_holder(path)) from None
                time.sleep(0.2)
        holder = {"pid": os.getpid(), "host": socket.gethostname(), "started": time.time(),
                  "started_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                  "cmd": " ".join(sys.argv)}
        os.ftruncate(fd, 0)
        os.pwrite(fd, json.dumps(holder).encode(), 0)
        yield path
    finally:
        os.close(fd)  # releases the lock. Never delete the file: see "Don't delete the lock file"


def one_at_a_time(name: str | None = None, wait: float = 0, stuck_after: float | None = None):
    """Decorator for a script's main(): skip quietly if another copy runs, fail loudly if it looks stuck."""
    def decorate(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            lock_name = name or Path(sys.argv[0]).stem
            try:
                with single_instance(lock_name, wait=wait):
                    return func(*args, **kwargs)
            except AlreadyRunning as exc:
                if stuck_after is not None and exc.age is not None and exc.age > stuck_after:
                    print(f"ERROR: {exc}, longer than {stuck_after:.0f} s. Is it stuck?", file=sys.stderr)
                    sys.exit(1)
                print(f"Skipped: {exc}", file=sys.stderr)
                sys.exit(0)
        return wrapper
    return decorate
