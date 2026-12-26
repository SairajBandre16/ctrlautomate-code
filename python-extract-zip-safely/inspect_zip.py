import sys
import zipfile

with zipfile.ZipFile(sys.argv[1]) as zf:
    for i in zf.infolist():
        ratio = i.file_size / max(i.compress_size, 1)
        print(f"{i.filename}: {i.compress_size:,} bytes packed, "
              f"{i.file_size:,} declared, ratio {ratio:,.0f}:1")
