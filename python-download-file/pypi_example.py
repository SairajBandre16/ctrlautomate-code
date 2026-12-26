"""Download the latest requests wheel from PyPI and check it against PyPI's SHA-256."""
import logging

import requests

from download import download

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
info = requests.get("https://pypi.org/pypi/requests/json", timeout=10).json()
wheel = next(f for f in info["urls"] if f["filename"].endswith(".whl"))
path = download(wheel["url"], wheel["filename"], sha256=wheel["digests"]["sha256"], progress=False)
print(path, wheel["digests"]["sha256"][:16])
