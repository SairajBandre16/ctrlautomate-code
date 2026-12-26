import hashlib
import os
import sys
from collections import defaultdict

hashes = defaultdict(list)
for root in sys.argv[1:]:
    for folder, _, files in os.walk(root):
        for name in files:
            path = os.path.join(folder, name)
            with open(path, "rb") as f:
                hashes[hashlib.md5(f.read()).hexdigest()].append(path)

for paths in hashes.values():
    if len(paths) > 1:
        print("DUPLICATE:", *paths, sep="\n  ")
