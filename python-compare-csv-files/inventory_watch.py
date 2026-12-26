"""Compare today's export with the last one, report what changed, then keep today's as the new baseline."""
import os
import shutil
import sys
from datetime import date
from pathlib import Path

from csv_compare import CsvError, compare, has_differences, summary, write_changes_csv

STATE = Path("state")
KEY = ["sku"]


def alert(text: str) -> None:
    try:
        from telegram_alert import send_message  # from the Telegram post; optional
        send_message(text)
    except ImportError:
        print(text)


def main(export: Path) -> int:
    STATE.mkdir(exist_ok=True)
    last = STATE / "last.csv"
    if not last.exists():
        shutil.copy2(export, last)
        print(f"first run: saved {export} as the baseline")
        return 0
    try:
        result = compare(last, export, KEY, ignore={"updated_at"}, strip=True, numbers=True)
    except CsvError as e:
        alert(f"Inventory check failed: {e}")
        return 2  # keep the old baseline: a broken export must not become "normal"
    if has_differences(result):
        out = STATE / f"changes-{date.today():%Y%m%d}.csv"
        write_changes_csv(result, KEY, out)
        alert(f"Inventory changed ({out.name})\n{summary(result, KEY, limit=10)}")
    tmp = last.with_suffix(".tmp")
    shutil.copy2(export, tmp)
    os.replace(tmp, last)  # atomic: a crash leaves the old baseline, never half a file
    return 1 if has_differences(result) else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
