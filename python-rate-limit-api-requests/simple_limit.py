import time

import requests

INTERVAL = 1 / 4.5  # API allows 5 per second: stay about 10% under it
next_at = time.monotonic()

for item_id in range(50):
    now = time.monotonic()
    if next_at > now:
        time.sleep(next_at - now)  # wait for this request's slot
    next_at = max(next_at, now) + INTERVAL  # counted from the start, not the end
    r = requests.get(f"https://api.example.com/items/{item_id}", timeout=10)
    r.raise_for_status()  # a 429 is a normal response, not an exception
