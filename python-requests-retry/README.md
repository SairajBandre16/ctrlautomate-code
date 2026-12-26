# Python Requests Retry: Handle Timeouts, 429s and 5xx Errors

Make Python requests retry failed calls the right way: urllib3 Retry with backoff, Retry-After for 429s, timeouts, safe POST retries and tenacity, all tested.

Full walkthrough, explanations and test results: [Python Requests Retry: Handle Timeouts, 429s and 5xx Errors](https://ctrlautomate.dev/blog/python-requests-retry)

## Files

- `fetch_with_tenacity.py`
- `http_session.py`
- `mock_server.py`
- `pypi_versions.py`

## Install

```bash
pip install -r requirements.txt
```

## Tested with

Python 3.11, requests 2.34.2, urllib3 2.8.0, tenacity 9.2.1, Linux (tested 2026-12-15).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
