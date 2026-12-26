"""Look up the latest version of many PyPI packages, 4 threads, at most 4 requests per second."""
import logging
import time
from concurrent.futures import ThreadPoolExecutor

from rate_limiter import RateLimitedSession

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
PACKAGES = ["requests", "urllib3", "httpx", "pydantic", "pandas", "numpy", "openpyxl", "pypdf",
            "pillow", "paramiko", "tqdm", "tenacity", "feedparser", "psutil", "watchdog",
            "python-dotenv", "beautifulsoup4", "playwright", "pyrate-limiter", "aiolimiter"]

session = RateLimitedSession(rate=4, per=1.0)
session.headers["User-Agent"] = "version-checker/1.0 (+https://example.com/contact)"


def latest(name: str) -> tuple[str, str]:
    r = session.get(f"https://pypi.org/pypi/{name}/json", timeout=(5, 15))
    r.raise_for_status()  # a 429 that outlived the retries ends up here
    return name, r.json()["info"]["version"]


start = time.monotonic()
with ThreadPoolExecutor(max_workers=4) as pool:
    for name, version in pool.map(latest, PACKAGES):
        print(f"{name:16} {version}")
print(f"{len(PACKAGES)} packages in {time.monotonic() - start:.1f}s")
