# Python Tail a Log File: Follow Rotation and Alert on Errors

Python tail a log file without losing lines: tested with logrotate and RotatingFileHandler, plus a script that survives rotation and alerts you on errors.

Full walkthrough, explanations and test results: [Python Tail a Log File: Follow Rotation and Alert on Errors](https://ctrlautomate.dev/blog/python-tail-log-file)

## Files

- `log_alert.py`
- `logrotate/shop`
- `logtail.py`
- `naive_tail.py`
- `use_logtail.py`

## Tested with

Python 3.14.6, Python 3.11.18, logrotate 3.21.0, GNU tail 9.4, pygtail 0.14.0, Linux (tested 2026-12-01).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
