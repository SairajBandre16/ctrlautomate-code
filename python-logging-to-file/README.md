# Python Logging to a File: A Practical Guide for Scripts

Set up Python logging to a file the right way: basicConfig, UTF-8, rotating logs, tracebacks for crashes and Telegram alerts for errors, in one small module.

Full walkthrough, explanations and test results: [Python Logging to a File: A Practical Guide for Scripts](https://ctrlautomate.dev/blog/python-logging-to-file)

## Files

- `batch.py`
- `daily_report.py`
- `log_setup.py`
- `report.py`

## Install

```bash
pip install -r requirements.txt
```

## Tested with

Python 3.10, Python 3.14, requests 2.34.2, Windows 11 (tested 2026-11-25).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
