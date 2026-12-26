import csv
from pathlib import Path

import anthropic

from extract_invoice import Invoice, extract_invoice

INBOX = Path("emails")
FIELDS = ["file", "vendor", "invoice_number", "invoice_date", "due_date", "currency", "total", "items"]


def looks_consistent(invoice: Invoice) -> bool:
    """The line items (before tax) should never add up to more than the total."""
    items_total = sum(item.quantity * item.unit_price for item in invoice.line_items)
    return items_total <= invoice.total + 0.01


def main() -> None:
    rows = []
    for path in sorted(INBOX.glob("*.txt")):
        try:
            invoice = extract_invoice(path.read_text(encoding="utf-8"))
        except (anthropic.APIError, ValueError) as e:
            print(f"Skipped {path.name}: {e}")
            continue
        if not looks_consistent(invoice):
            print(f"Check by hand: {path.name}")
        rows.append({
            "file": path.name,
            **invoice.model_dump(exclude={"line_items"}),
            "items": len(invoice.line_items),
        })
        print(f"{path.name}: {invoice.vendor} {invoice.currency} {invoice.total:.2f}")

    with open("invoices.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved {len(rows)} invoices to invoices.csv")


if __name__ == "__main__":
    main()
