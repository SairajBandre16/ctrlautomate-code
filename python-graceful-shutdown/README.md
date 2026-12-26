# Python Graceful Shutdown: SIGTERM, Ctrl+C and Docker

Python graceful shutdown, tested: why SIGTERM skips finally, Ctrl+C corrupts files and Docker waits 10 seconds, plus a helper that stops your scripts cleanly.

Full walkthrough, explanations and test results: [Python Graceful Shutdown: SIGTERM, Ctrl+C and Docker](https://ctrlautomate.dev/blog/python-graceful-shutdown)

## Files

- `async_stop.py`
- `graceful.py`
- `inbox_worker.py`
- `pool_stop.py`
- `stop_on_sigterm.py`

## Tested with

Python 3.14.6, Python 3.11.18, Python 3.14.10 (Docker), Docker 29.10.0, Linux (tested 2026-11-19).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
