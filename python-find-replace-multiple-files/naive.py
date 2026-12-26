from pathlib import Path

for path in Path("proj").rglob("*"):
    if path.is_file():
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace("old.example.com", "api.example.org"), encoding="utf-8")
