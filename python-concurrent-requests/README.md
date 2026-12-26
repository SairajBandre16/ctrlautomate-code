# Python Concurrent Requests with ThreadPoolExecutor (Tested)

Python concurrent requests with ThreadPoolExecutor, tested: 200 URLs in 0.9 s instead of 40 s, the pool size warning, 429s, Ctrl+C, and when httpx async helps.

Full walkthrough, explanations and test results: [Python Concurrent Requests with ThreadPoolExecutor (Tested)](https://ctrlautomate.dev/blog/python-concurrent-requests)

## Files

- `async_fetch.py`
- `fetch_many.py`
- `sequential.py`
- `threaded.py`

## Install

```bash
pip install -r requirements.txt
```

## Tested with

Python 3.14.6, Python 3.11.18, requests 2.34.2, urllib3 2.8.0, httpx 0.29.0, aiohttp 3.14.5, Linux (tested 2026-12-09).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
