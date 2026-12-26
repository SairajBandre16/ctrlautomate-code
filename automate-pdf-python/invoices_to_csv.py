#!/usr/bin/env python3
"""Read every invoice PDF in a folder, pull out key fields, save them to a CSV."""
import csv
import re
import sys
from pathlib import Path

from pypdf import PdfReader

FIELDS = {
    "number": r"Invoice number:\s*(\S+)",
    "date": r"Invoice date:\s*(\d{4}-\d{2}-\d{2})",
    "client": r"Bill to:\s*(.+)",
    "total": r"Total due\s+EUR\s*([\d,]+\.\d{2})",
}


def read_invoice(path: Path) -> dict:
    reader = PdfReader(path)
    text = "\n".join(page.extract_text() for page in reader.pages)
    row = {"file": path.name}
    for field, pattern in FIELDS.items():
        match = re.search(pattern, text)
        row[field] = match.group(1).strip() if match else ""
    if row["total"]:
        row["total"] = row["total"].replace(",", "")
    return row


def main() -> None:
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else "invoices")
    rename = "--rename" in sys.argv
    rows = []
    for path in sorted(folder.glob("*.pdf")):
        row = read_invoice(path)
        missing = [f for f in FIELDS if not row[f]]
        if missing:
            print(f"SKIP {path.name}: could not find {', '.join(missing)}")
            continue
        if rename:
            client = re.sub(r"[^A-Za-z0-9]+", "-", row["client"]).strip("-")
            new_path = path.with_name(f"{row['date']}_{client}_{row['number']}.pdf")
            if not new_path.exists():
                path.rename(new_path)
                row["file"] = new_path.name
        rows.append(row)
        print(f"OK   {row['file']}: {row['client']} {row['total']}")

    out = folder / "invoices.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["file", *FIELDS])
        writer.writeheader()
        writer.writerows(rows)
    total = sum(float(r["total"]) for r in rows)
    print(f"Saved {len(rows)} invoices to {out}, total EUR {total:,.2f}")


if __name__ == "__main__":
    main()
