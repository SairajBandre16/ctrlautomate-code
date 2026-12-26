from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    # Skip images and fonts: we only need text, and pages load faster without them
    page.route("**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2}", lambda route: route.abort())
    page.goto("https://quotes.toscrape.com/scroll")

    quotes = page.locator("div.quote")
    quotes.first.wait_for()
    previous = 0
    while quotes.count() > previous:
        previous = quotes.count()
        page.mouse.wheel(0, 20_000)      # scroll far down
        page.wait_for_timeout(1_500)     # give the next batch time to load
    print(f"Loaded {quotes.count()} quotes")   # Loaded 100 quotes
    browser.close()
