import csv
import json

with open("out.csv", newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        tags = json.loads(row["tags"])
        print(row["id"], row["customer.address.zip"], tags, repr(row["customer.email"]))
