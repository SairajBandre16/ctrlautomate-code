"""Print the latest PyPI version of each package, with an HTTP cache in front of PyPI."""

import sys
import time

from api_cache import describe, make_session

PACKAGES = sys.argv[1:] or ["requests", "requests-cache", "urllib3", "httpx", "pandas"]

session = make_session("pypi_cache", expire_after=3600)
start = time.perf_counter()
for name in PACKAGES:
    r = session.get(f"https://pypi.org/pypi/{name}/json", timeout=(5, 20))
    r.raise_for_status()
    info = r.json()["info"]
    print(f"{name:16} {info['version']:10} {len(r.content) / 1024:7.0f} KB  {describe(r)}")
print(f"{len(PACKAGES)} packages in {time.perf_counter() - start:.2f} s")
