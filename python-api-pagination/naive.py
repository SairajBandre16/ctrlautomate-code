import requests

BASE = "http://127.0.0.1:8765"

def naive_short_page(per_page):
    items, page = [], 1
    while True:
        r = requests.get(f"{BASE}/v1/page", params={"page": page, "per_page": per_page}, timeout=10)
        r.raise_for_status()
        batch = r.json()["items"]
        items.extend(batch)
        if len(batch) < per_page:   # "a short page means the last page"
            break
        page += 1
    return items, page

for pp in (50, 100, 500):
    items, pages = naive_short_page(pp)
    print(f"per_page={pp}: {len(items)} items in {pages} requests")
