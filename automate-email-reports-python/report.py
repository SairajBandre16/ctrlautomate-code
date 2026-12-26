import csv
import logging
import os
import smtplib
import sys
from collections import Counter
from datetime import date
from email.message import EmailMessage
from html import escape
from pathlib import Path


def summarise_sales(csv_path: Path) -> dict:
    revenue_by_product = Counter()
    orders = 0

    with csv_path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            revenue = int(row["quantity"]) * float(row["unit_price"])
            revenue_by_product[row["product"]] += revenue
            orders += 1

    top_product, top_revenue = revenue_by_product.most_common(1)[0]
    return {
        "orders": orders,
        "total_revenue": sum(revenue_by_product.values()),
        "top_product": top_product,
        "top_revenue": top_revenue,
        "by_product": revenue_by_product.most_common(),
    }


def build_bodies(summary: dict) -> tuple[str, str]:
    today = date.today().strftime("%B %d, %Y")

    text = (
        f"Weekly sales report ({today})\n\n"
        f"Orders: {summary['orders']}\n"
        f"Revenue: ${summary['total_revenue']:,.2f}\n"
        f"Top product: {summary['top_product']} (${summary['top_revenue']:,.2f})\n"
    )

    rows = "".join(
        f"<tr><td style='padding:6px 12px'>{escape(name)}</td>"
        f"<td style='padding:6px 12px;text-align:right'>${rev:,.2f}</td></tr>"
        for name, rev in summary["by_product"]
    )
    html = f"""
    <h2 style="font-family:sans-serif">Weekly sales report</h2>
    <p style="font-family:sans-serif">{today}</p>
    <p style="font-family:sans-serif">
      <b>{summary['orders']}</b> orders ·
      <b>${summary['total_revenue']:,.2f}</b> revenue ·
      top product <b>{escape(summary['top_product'])}</b>
    </p>
    <table style="border-collapse:collapse;font-family:sans-serif" border="1">
      <tr><th style="padding:6px 12px">Product</th><th style="padding:6px 12px">Revenue</th></tr>
      {rows}
    </table>
    """
    return text, html


SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 465


def send_report(to_addrs: list[str], text: str, html: str, attachment: Path) -> None:
    sender = os.environ["REPORT_EMAIL"]
    password = os.environ["REPORT_APP_PASSWORD"]

    msg = EmailMessage()
    msg["Subject"] = f"Weekly sales report: {date.today():%Y-%m-%d}"
    msg["From"] = sender
    msg["To"] = ", ".join(to_addrs)
    msg.set_content(text)
    msg.add_alternative(html, subtype="html")
    msg.add_attachment(
        attachment.read_bytes(),
        maintype="text",
        subtype="csv",
        filename=attachment.name,
    )

    with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=30) as server:
        server.login(sender, password)
        server.send_message(msg)


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

RECIPIENTS = ["team@example.com"]
CSV_PATH = Path(__file__).parent / "sales.csv"


def main() -> int:
    try:
        summary = summarise_sales(CSV_PATH)
        text, html = build_bodies(summary)
        send_report(RECIPIENTS, text, html, CSV_PATH)
    except KeyError as e:
        logging.error("Missing environment variable or CSV column: %s", e)
        return 1
    except (smtplib.SMTPException, OSError) as e:
        logging.error("Could not send report: %s", e)
        return 1
    logging.info("Report sent to %s", ", ".join(RECIPIENTS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
