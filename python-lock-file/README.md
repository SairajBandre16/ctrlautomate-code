# Python Lock File: Stop a Script From Running Twice

Use a Python lock file with fcntl.flock or filelock so a cron job never runs twice, survives kill -9 and avoids stale locks. Tested code and traps inside.

Full walkthrough, explanations and test results: [Python Lock File: Stop a Script From Running Twice](https://ctrlautomate.dev/blog/python-lock-file)

## Files

- `sales_report.py`
- `single_instance.py`

## Tested with

Python 3.11, Python 3.14, filelock 4.2.4, util-linux flock 2.39.3, Linux (tested 2026-12-23).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
