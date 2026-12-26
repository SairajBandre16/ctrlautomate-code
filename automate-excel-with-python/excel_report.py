# /// script
# requires-python = ">=3.11"
# dependencies = ["pandas", "openpyxl"]
# ///
from datetime import date
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

SOURCE = Path("sales.csv")
OUTPUT = Path(f"sales_report_{date.today():%Y-%m}.xlsx")

HEADER_FILL = PatternFill("solid", start_color="1F4E78")
HEADER_FONT = Font(bold=True, color="FFFFFF")
MONEY = '"$"#,##0.00'


def load_sales(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["date"])
    df = df.dropna(subset=["units", "unit_price"])
    df["revenue"] = df["units"] * df["unit_price"]
    return df


def build_summaries(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    by_region = (
        df.groupby("region", as_index=False)
        .agg(orders=("revenue", "size"), units=("units", "sum"), revenue=("revenue", "sum"))
        .sort_values("revenue", ascending=False)
    )
    by_product = df.pivot_table(
        index="product", columns="region", values="revenue", aggfunc="sum", fill_value=0
    ).reset_index()
    return {"By region": by_region, "By product": by_product, "Raw data": df}


def write_workbook(sheets: dict[str, pd.DataFrame], path: Path) -> None:
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        for name, frame in sheets.items():
            frame.to_excel(writer, sheet_name=name, index=False)


def style_sheet(ws, money_columns: list[str]) -> None:
    headers = [cell.value for cell in ws[1]]
    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center")

    for idx, header in enumerate(headers, start=1):
        letter = get_column_letter(idx)
        if header in money_columns:
            for cell in ws[letter][1:]:
                cell.number_format = MONEY
        longest = max(len(str(c.value)) if c.value is not None else 0 for c in ws[letter])
        ws.column_dimensions[letter].width = min(longest + 4, 40)

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def add_extras(wb) -> None:
    raw = wb["Raw data"]
    for cell in raw["A"][1:]:
        cell.number_format = "yyyy-mm-dd"

    ws = wb["By region"]
    last = ws.max_row
    ws.conditional_formatting.add(
        f"D2:D{last}",
        ColorScaleRule(start_type="min", start_color="F8696B", end_type="max", end_color="63BE7B"),
    )
    ws.cell(row=last + 2, column=1, value="Total").font = Font(bold=True)
    total = ws.cell(row=last + 2, column=4, value=f"=SUM(D2:D{last})")
    total.font = Font(bold=True)
    total.number_format = MONEY

    chart = BarChart()
    chart.title = "Revenue by region"
    chart.y_axis.title = "Revenue ($)"
    data = Reference(ws, min_col=4, min_row=1, max_row=last)
    labels = Reference(ws, min_col=1, min_row=2, max_row=last)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(labels)
    chart.legend = None
    ws.add_chart(chart, "F2")


def main() -> None:
    df = load_sales(SOURCE)
    sheets = build_summaries(df)
    write_workbook(sheets, OUTPUT)

    wb = load_workbook(OUTPUT)
    style_sheet(wb["By region"], money_columns=["revenue"])
    style_sheet(wb["By product"], money_columns=list(sheets["By product"].columns[1:]))
    style_sheet(wb["Raw data"], money_columns=["unit_price", "revenue"])
    add_extras(wb)
    wb.save(OUTPUT)
    print(f"Saved {OUTPUT} ({len(df)} rows, total revenue ${df['revenue'].sum():,.2f})")


if __name__ == "__main__":
    main()
