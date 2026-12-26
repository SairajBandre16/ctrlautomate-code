from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    with page.expect_response(lambda r: "/api/quotes" in r.url) as response_info:
        page.goto("https://quotes.toscrape.com/scroll")
    data = response_info.value.json()
    print(response_info.value.url)   # https://quotes.toscrape.com/api/quotes?page=1
    print(list(data.keys()))         # ['has_next', 'page', 'quotes', 'tag', 'top_ten_tags']
    browser.close()
