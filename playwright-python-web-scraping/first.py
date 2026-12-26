from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto("https://quotes.toscrape.com/js/")

    quotes = page.locator("div.quote")
    quotes.first.wait_for()          # wait until JavaScript has added the quotes
    print(quotes.count())            # 10
    print(quotes.first.locator("span.text").inner_text())

    page.screenshot(path="page.png")
    browser.close()
