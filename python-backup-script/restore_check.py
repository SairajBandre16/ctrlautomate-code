"""Extract a backup to a temp folder and compare it with the source."""
import filecmp
import sys
import tempfile
import zipfile
from pathlib import Path

archive, source = Path(sys.argv[1]), Path(sys.argv[2])
with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(archive) as zf:
    zf.extractall(tmp)
    names = [n for n in zf.namelist() if not n.endswith("/")]
    match, mismatch, errors = filecmp.cmpfiles(source, tmp, names, shallow=False)
print(f"{len(match)} identical, {len(mismatch)} different, {len(errors)} missing")
for name in mismatch + errors:
    print("  ", name)
sys.exit(1 if mismatch or errors else 0)
