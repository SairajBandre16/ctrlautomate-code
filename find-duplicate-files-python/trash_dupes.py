import json

from send2trash import send2trash

for group in json.load(open("report.json", encoding="utf-8")):
    for path in group["dupes"]:
        send2trash(path)  # Recycle Bin, macOS Trash or ~/.local/share/Trash
        print("trashed", path)
