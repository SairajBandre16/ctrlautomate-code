import json

import pandas as pd

with open("orders.json", encoding="utf-8") as f:
    orders = json.load(f)

items = pd.json_normalize(
    orders,
    record_path="items",
    meta=["id", "status", ["customer", "name"]],
    meta_prefix="order.",
)
print(items.to_string(index=False))
print("orders:", len(orders), "order ids in items:", items["order.id"].nunique())
