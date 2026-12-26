from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

session = requests.Session()
urls = [f"http://127.0.0.1:8001/item/{i}" for i in range(200)]


def fetch(url: str) -> int:
    return session.get(url, timeout=10).status_code


with ThreadPoolExecutor(max_workers=20) as pool:
    futures = {pool.submit(fetch, url): url for url in urls}
    for future in as_completed(futures):
        try:
            print(futures[future], future.result())
        except Exception as exc:
            print(futures[future], "failed:", exc)
