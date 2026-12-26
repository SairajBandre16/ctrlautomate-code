# Python RSS Feed Reader: Alerts for New Posts and Releases

Build a Python RSS feed reader with feedparser that sends Discord alerts for new posts and PyPI releases, with timeouts, ETags and no duplicate alerts.

Full walkthrough, explanations and test results: [Python RSS Feed Reader: Alerts for New Posts and Releases](https://ctrlautomate.dev/blog/python-rss-feed-reader)

## Files

- `first_look.py`
- `rss_alert.py`

## Install

The post installs the dependencies with:

```bash
pip install "feedparser==6.0.14" "requests==2.34.2"
uv add "feedparser==6.0.14" "requests==2.34.2"
```

Or with pip: `pip install -r requirements.txt`.

## Tested with

Python 3.14, Python 3.11, feedparser 6.0.14, requests 2.34.2, Linux (tested 2026-12-11).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
