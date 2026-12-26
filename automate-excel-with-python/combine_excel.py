# /// script
# requires-python = ">=3.11"
# dependencies = ["pandas", "openpyxl"]
# ///
from pathlib import Path

import pandas as pd

frames = []
for path in sorted(Path("monthly").glob("*.xlsx")):
    frame = pd.read_excel(path)
    frame["source_file"] = path.name
    frames.append(frame)

combined = pd.concat(frames, ignore_index=True)
combined.to_excel("all_sales.xlsx", index=False)
print(f"Combined {len(frames)} files into all_sales.xlsx ({len(combined)} rows)")
