from collections import defaultdict

import pandas as pd

orders = defaultdict(int)
revenue = defaultdict(float)

with pd.read_csv(
    "orders.csv",
    usecols=["country", "quantity", "unit_price"],
    dtype={"country": "category", "quantity": "int8"},
    chunksize=200_000,
) as reader:
    for chunk in reader:
        chunk["revenue"] = chunk["quantity"] * chunk["unit_price"]
        part = chunk.groupby("country", observed=True)["revenue"].agg(["size", "sum"])
        for c, (n, total) in part.iterrows():
            orders[c] += int(n)
            revenue[c] += total

for c in sorted(orders):
    print(f"{c}  {orders[c]:>9,}  {revenue[c]:>17,.2f}")
