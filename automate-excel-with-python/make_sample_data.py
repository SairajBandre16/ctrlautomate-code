# /// script
# requires-python = ">=3.11"
# dependencies = ["pandas"]
# ///
import random
from datetime import date, timedelta

import pandas as pd

random.seed(42)
products = {"Keyboard": 49.0, "Mouse": 25.0, "Monitor": 219.0, "USB-C Hub": 39.0, "Webcam": 79.0}
regions = ["North", "South", "East", "West"]

rows = []
start = date(2026, 9, 1)
for day in range(30):
    for _ in range(random.randint(8, 15)):
        product = random.choice(list(products))
        rows.append({
            "date": start + timedelta(days=day),
            "region": random.choice(regions),
            "product": product,
            "units": random.randint(1, 12),
            "unit_price": products[product],
        })

pd.DataFrame(rows).to_csv("sales.csv", index=False)
print(f"Wrote {len(rows)} rows to sales.csv")
