from datetime import date
from typing import Literal

import anthropic
from pydantic import BaseModel, Field


class LineItem(BaseModel):
    description: str
    quantity: int
    unit_price: float


class Invoice(BaseModel):
    vendor: str = Field(description="Company that sent the invoice")
    invoice_number: str | None = Field(description="Invoice ID, or null if the text has none")
    invoice_date: date
    due_date: date | None = Field(description="Payment due date, or null if not stated")
    currency: Literal["USD", "EUR", "GBP", "INR"]
    total: float = Field(description="Amount due including tax")
    line_items: list[LineItem]

SYSTEM_PROMPT = (
    "You extract invoice data from emails. Use only information stated in the text. "
    "If a field is missing, return null instead of guessing. "
    "Convert dates to YYYY-MM-DD and amounts to plain numbers."
)

client = anthropic.Anthropic()  # reads the ANTHROPIC_API_KEY environment variable


def extract_invoice(text: str) -> Invoice:
    response = client.messages.parse(
        model="claude-opus-5-5",
        max_tokens=16000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": text}],
        output_format=Invoice,
        output_config={"effort": "low"},  # simple task: think less, answer faster and cheaper
    )
    if response.stop_reason != "end_turn" or response.parsed_output is None:
        raise ValueError(f"Extraction failed (stop_reason={response.stop_reason})")
    return response.parsed_output

EMAIL = """
Hi Sam,

Thanks for your order! Please find the details below.

Invoice no. INV-2026-0419, issued 3 Sept 2026
Brightline Hosting Ltd.

2 x Managed VPS (September)     @ £18.00 each
1 x Daily backups add-on        @ £6.50

Subtotal £42.50, VAT (20%) £8.50. Total due: £51.00 by 17/09/2026.

Cheers,
Accounts team
"""

if __name__ == "__main__":
    invoice = extract_invoice(EMAIL)
    print(invoice.model_dump_json(indent=2))
