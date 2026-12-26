import json

import pandas as pd

with open("orders.json", encoding="utf-8") as f:
    orders = json.load(f)

df = pd.json_normalize(orders)
print(df.columns.tolist())
df.to_csv("orders_pandas.csv", index=False)
