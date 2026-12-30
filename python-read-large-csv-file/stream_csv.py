import csv
from collections import defaultdict

orders = defaultdict(int)
revenue = defaultdict(float)

with open("orders.csv", newline="", encoding="utf-8") as f:
    rows = csv.reader(f)
    header = next(rows)
    country = header.index("country")
    qty = header.index("quantity")
    price = header.index("unit_price")
    for row in rows:
        orders[row[country]] += 1
        revenue[row[country]] += int(row[qty]) * float(row[price])

for c in sorted(orders):
    print(f"{c}  {orders[c]:>9,}  {revenue[c]:>17,.2f}")
