from pathlib import Path

from PIL import Image

out = Path("out-naive")
out.mkdir(exist_ok=True)
for path in Path("photos").rglob("*.*"):
    im = Image.open(path)
    im.thumbnail((1600, 1600))
    im.save(out / f"{path.stem}.webp")
    print("saved", path.name)
