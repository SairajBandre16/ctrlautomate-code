import pandas as pd

KEY = "sku"
read = dict(dtype=str, keep_default_na=False, encoding="utf-8-sig")
old = pd.read_csv("old.csv", **read).set_index(KEY)
new = pd.read_csv("new.csv", **read).set_index(KEY)

added = new.loc[new.index.difference(old.index)]
removed = old.loc[old.index.difference(new.index)]

common = old.index.intersection(new.index)
cols = old.columns.intersection(new.columns)
changed = old.loc[common, cols].compare(new.loc[common, cols], result_names=("old", "new"))

print(f"added:\n{added}\n\nremoved:\n{removed}\n\nchanged:\n{changed}")
