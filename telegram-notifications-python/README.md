# Send Telegram Messages from Python: Alerts for Your Scripts

Send Telegram messages from Python with a free bot in 10 minutes. Get alerts when scheduled scripts fail, send files, and copy a tested Python alert module.

Full walkthrough, explanations and test results: [Send Telegram Messages from Python: Alerts for Your Scripts](https://ctrlautomate.dev/blog/telegram-notifications-python)

## Files

- `daily_report.py`
- `hello_telegram.py`
- `telegram_alert.py`

## Install

The post installs the dependencies with:

```bash
uv add requests
```

Or with pip: `pip install -r requirements.txt`.

## Tested with

Python 3.10, requests 2.32.5 (tested 2026-10-03).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
