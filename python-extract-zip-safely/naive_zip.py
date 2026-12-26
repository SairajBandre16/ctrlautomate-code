import zipfile

with zipfile.ZipFile("evil.zip") as zf:
    zf.extractall("out")
