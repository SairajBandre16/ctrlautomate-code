import requests_cache

session = requests_cache.CachedSession("demo_cache", expire_after=3600)

for i in range(3):
    r = session.get("http://127.0.0.1:8765/items")
    print(i, r.status_code, r.from_cache, r.json()["hit"])
