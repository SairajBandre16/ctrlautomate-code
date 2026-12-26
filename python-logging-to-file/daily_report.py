import csv
from pathlib import Path

from log_setup import setup_logging

log = setup_logging("daily_report")
DATA = Path(__file__).with_name("sales.csv")


def main() -> None:
    log.info("Report started")
    total = 0.0
    with DATA.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    log.debug("Columns: %s", list(rows[0]) if rows else [])

    for line, row in enumerate(rows, start=2):  # line 1 is the header
        try:
            total += float(row["amount"])
        except ValueError:
            log.warning("Line %d: skipped, amount %r is not a number", line, row["amount"])

    log.info("Read %d rows, total %.2f", len(rows), total)


if __name__ == "__main__":
    main()
