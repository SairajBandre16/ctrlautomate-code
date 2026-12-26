import csv
from pathlib import Path

from playwright.sync_api import sync_playwright

START_URL = "https://quotes.toscrape.com/js/"


def scrape_quotes(max_pages: int = 10) -> list[dict]:
    rows = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(user_agent="quotes-scraper-tutorial/1.0 (learning project)")
        page.goto(START_URL)

        for page_number in range(1, max_pages + 1):
            page.locator("div.quote").first.wait_for()
            for quote in page.locator("div.quote").all():
                rows.append({
                    "text": quote.locator("span.text").inner_text().strip("“”"),
                    "author": quote.locator("small.author").inner_text(),
                    "tags": ", ".join(quote.locator("a.tag").all_inner_texts()),
                })
            print(f"Page {page_number}: {len(rows)} quotes so far")

            next_button = page.locator("li.next > a")
            if next_button.count() == 0:
                break
            next_button.click()
            page.wait_for_load_state("domcontentloaded")

        browser.close()
    return rows


if __name__ == "__main__":
    quotes = scrape_quotes()
    with Path("quotes.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["text", "author", "tags"])
        writer.writeheader()
        writer.writerows(quotes)
    print(f"Saved {len(quotes)} quotes to quotes.csv")
