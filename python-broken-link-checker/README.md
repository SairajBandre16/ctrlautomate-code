# Python Broken Link Checker: Find 404s and Dead Anchors

Build a Python broken link checker that crawls your site, finds 404s, missing images and dead #anchors, and avoids false alarms from HEAD, 403 and 429.

Full walkthrough, explanations and test results: [Python Broken Link Checker: Find 404s and Dead Anchors](https://ctrlautomate.dev/blog/python-broken-link-checker)

## Files

- `link_checker.py`
- `naive.py`
- `redirects.py`

## Install

The post installs the dependencies with:

```bash
pip install "requests==2.34.2" "beautifulsoup4==4.15.0"
uv add "requests==2.34.2" "beautifulsoup4==4.15.0"
```

Or with pip: `pip install -r requirements.txt`.

## Tested with

Python 3.14, Python 3.11, requests 2.34.2, beautifulsoup4 4.15.0, Linux (tested 2026-11-17).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
