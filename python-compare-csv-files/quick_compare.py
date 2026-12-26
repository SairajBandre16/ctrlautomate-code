import csv


def load(path, key):
    with open(path, newline="", encoding="utf-8") as f:
        return {row[key]: row for row in csv.DictReader(f)}


old = load("old.csv", "sku")
new = load("new.csv", "sku")

added = new.keys() - old.keys()
removed = old.keys() - new.keys()
changed = {k for k in old.keys() & new.keys() if old[k] != new[k]}

print("added:  ", sorted(added))
print("removed:", sorted(removed))
for k in sorted(changed):
    diffs = {c: (old[k][c], new[k].get(c)) for c in old[k] if old[k][c] != new[k].get(c)}
    print("changed:", k, diffs)
