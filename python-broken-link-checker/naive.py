import sys
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

start = sys.argv[1]
html = requests.get(start).text
for a in BeautifulSoup(html, "html.parser").find_all("a", href=True):
    url = urljoin(start, a["href"])
    if not url.startswith("http"):
        continue
    status = requests.head(url).status_code
    if status >= 400:
        print(status, url)
