"""Process CSV files dropped into inbox/, one at a time; stop cleanly on SIGTERM or Ctrl+C."""
import csv
import json
import logging
import os
import signal
import sys
import time
from pathlib import Path

from graceful import GracefulShutdown

INBOX, DONE, ARCHIVE = Path("inbox"), Path("done"), Path("archive")
POLL_SECONDS = float(os.environ.get("POLL_SECONDS", "30"))
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("worker")


def write_json_atomic(path: Path, data: dict) -> None:
    """Write to a temp file, then rename: readers see the old file or the new one, never half."""
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def process(src: Path) -> None:
    rows = total = 0
    with open(src, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows += 1
            total += float(row["amount"])
            time.sleep(float(os.environ.get("ROW_DELAY", "0")))  # stand-in for real work
    write_json_atomic(DONE / f"{src.stem}.json", {"file": src.name, "rows": rows, "total": round(total, 2)})
    src.replace(ARCHIVE / src.name)  # moved last: a crash before this means "do it again"
    log.info("%s: %d rows, total %.2f", src.name, rows, total)


def main() -> int:
    for d in (INBOX, DONE, ARCHIVE):
        d.mkdir(exist_ok=True)
    with GracefulShutdown(grace=20) as stop:
        log.info("watching %s/ every %.0fs (pid %d)", INBOX, POLL_SECONDS, os.getpid())
        while not stop.requested:
            for src in sorted(INBOX.glob("*.csv")):
                if stop.requested:
                    break  # check between files, never in the middle of one
                process(src)
            stop.wait(POLL_SECONDS)
        left = len(list(INBOX.glob("*.csv")))
        log.info("stopped by %s, %d file(s) left in %s/", signal.Signals(stop.signum).name, left, INBOX)
    return stop.exit_code


if __name__ == "__main__":
    sys.exit(main())
