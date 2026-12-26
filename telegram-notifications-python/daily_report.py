import csv
from datetime import date
from pathlib import Path

from telegram_alert import alert_on_failure, send_file, send_message

OUT = Path(__file__).parent / f"report-{date.today()}.csv"


def build_report() -> int:
    rows = [{"product": "Widget", "sold": 42}, {"product": "Gadget", "sold": 17}]
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["product", "sold"])
        writer.writeheader()
        writer.writerows(rows)
    return sum(r["sold"] for r in rows)


with alert_on_failure("Daily sales report"):
    total = build_report()
    send_message(f"✅ Daily sales report: <b>{total}</b> units sold", silent=True)
    send_file(OUT, caption="Full report")
