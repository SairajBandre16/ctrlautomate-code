import csv
import random
from datetime import date, timedelta

COUNTRIES = ["DE", "FR", "IN", "US", "GB", "NL", "ES", "IT", "PL", "SE"]
PRODUCTS = [f"SKU-{n:04d}" for n in range(2_000)]
NOTES = ["", "", "", "", "", "", "", "", "gift wrap, no invoice", 'customer said "urgent"',
         "leave at door\nring twice"]

rng = random.Random(42)
start = date(2025, 1, 1)
with open("orders.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["order_id", "order_date", "customer_id", "country", "product",
                "quantity", "unit_price", "note"])
    for i in range(1, 10_000_001):
        w.writerow([i, (start + timedelta(days=rng.randrange(700))).isoformat(),
                    rng.randrange(1, 500_000), rng.choice(COUNTRIES), rng.choice(PRODUCTS),
                    rng.randint(1, 9), f"{rng.uniform(2, 400):.2f}", rng.choice(NOTES)])
