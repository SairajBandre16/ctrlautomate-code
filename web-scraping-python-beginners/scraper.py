import csv
import re
import time
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

URL = "https://books.toscrape.com/"
HEADERS = {"User-Agent": "book-scraper-tutorial/1.0 (learning project)"}

response = requests.get(URL, headers=HEADERS, timeout=10)
response.raise_for_status()   # raises an error for 4xx/5xx responses
response.encoding = "utf-8"   # the site doesn't declare it; avoids "Â£" in prices

print(response.status_code)   # 200
print(response.text[:300])    # first 300 characters of HTML


RATINGS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


def parse_books(html: str, page_url: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    books = []
    for card in soup.select("article.product_pod"):
        link = card.select_one("h3 a")
        price_text = card.select_one("p.price_color").get_text()
        rating_class = card.select_one("p.star-rating")["class"][1]
        books.append({
            "title": link["title"],
            "price_gbp": float(re.sub(r"[^\d.]", "", price_text)),
            "rating": RATINGS.get(rating_class, 0),
            "in_stock": "In stock" in card.select_one("p.availability").get_text(),
            "url": urljoin(page_url, link["href"]),
        })
    return books


def scrape_all(start_url: str, max_pages: int = 50, delay: float = 1.0) -> list[dict]:
    session = requests.Session()
    session.headers.update(HEADERS)

    url, all_books = start_url, []
    for page in range(1, max_pages + 1):
        response = session.get(url, timeout=10)
        response.raise_for_status()
        response.encoding = "utf-8"

        all_books.extend(parse_books(response.text, url))
        print(f"Page {page}: {len(all_books)} books so far")

        next_link = BeautifulSoup(response.text, "html.parser").select_one("li.next > a")
        if next_link is None:
            break
        url = urljoin(url, next_link["href"])
        time.sleep(delay)   # be polite: one request per second

    return all_books


def save_csv(rows: list[dict], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    books = scrape_all(URL)
    save_csv(books, Path("books.csv"))
    print(f"Saved {len(books)} books to books.csv")
