import requests

page, quotes = 1, []
while True:
    data = requests.get(
        "https://quotes.toscrape.com/api/quotes", params={"page": page}, timeout=10
    ).json()
    quotes.extend(data["quotes"])
    if not data["has_next"]:
        break
    page += 1

print(len(quotes), quotes[0]["author"]["name"])   # 100 Albert Einstein
