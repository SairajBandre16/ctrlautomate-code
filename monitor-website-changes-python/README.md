# Monitor a Website for Changes with Python (Free Alerts)

Monitor a website for changes with Python: a tested script that watches one part of a page, sends a Telegram alert with a diff, and runs free on GitHub Actions.

Full walkthrough, explanations and test results: [Monitor a Website for Changes with Python (Free Alerts)](https://ctrlautomate.dev/blog/monitor-website-changes-python)

## Files

- `.github/workflows/watch-pages.yml`
- `telegram_alert.py`
- `watch_pages.py`

`telegram_alert.py` comes from [telegram-notifications-python](https://ctrlautomate.dev/blog/telegram-notifications-python) and is copied here unchanged so the scripts run.

## Install

The post installs the dependencies with:

```bash
uv add requests beautifulsoup4
pip install requests beautifulsoup4
```

Or with pip: `pip install -r requirements.txt`.

## Tested with

Python 3.10, requests 2.34.2, beautifulsoup4 4.15.0, Windows 11 (tested 2026-11-23).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
