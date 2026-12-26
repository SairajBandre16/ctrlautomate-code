import pandas as pd

rows = [{"id": 9007199254740993, "total": 19.0}, {"total": 24.0}]  # second order has no id
df = pd.json_normalize(rows)
print(df.dtypes["id"])
df.to_csv("ids.csv", index=False)
print(open("ids.csv").read())
