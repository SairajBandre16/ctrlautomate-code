import pandas as pd

print(pd.read_csv("orders_pandas.csv")["customer.address.zip"].tolist())
print(pd.read_csv("orders_pandas.csv", dtype=str, keep_default_na=False)["customer.address.zip"].tolist())
