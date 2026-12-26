from pathlib import Path

from safe_extract import Limits, UnsafeArchive, safe_extract

try:
    n = safe_extract(Path("posts.zip"), Path("inbox/posts"), Limits(max_total=50 << 20))
    print(f"ok, {n} members")
except UnsafeArchive as exc:
    print(f"rejected: {exc}")
