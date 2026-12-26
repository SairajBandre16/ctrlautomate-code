# Playwright Python Web Scraping: Scrape JavaScript Websites

Playwright Python web scraping tutorial: scrape JavaScript-heavy pages, follow pagination, handle infinite scroll, and grab hidden JSON APIs. All code tested.

Full walkthrough, explanations and test results: [Playwright Python Web Scraping: Scrape JavaScript Websites](https://ctrlautomate.dev/blog/playwright-python-web-scraping)

## Files

- `api_direct.py`
- `check_requests.py`
- `find_api.py`
- `first.py`
- `quotes_js.py`
- `scroll.py`

## Install

The post installs the dependencies with:

```bash
pip install playwright
uv add playwright
```

Or with pip: `pip install -r requirements.txt`.

## Tested with

Python 3.12, Playwright 1.63 (tested 2026-09-29).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
