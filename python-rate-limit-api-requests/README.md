# Python Rate Limit API Requests: Stop 429 Errors (Tested)

Python rate limit API requests, tested: why sleep(), fixed windows and per-thread retries still get 429s, plus a thread-safe limiter that obeys Retry-After.

Full walkthrough, explanations and test results: [Python Rate Limit API Requests: Stop 429 Errors (Tested)](https://ctrlautomate.dev/blog/python-rate-limit-api-requests)

## Files

- `latest_versions.py`
- `rate_limiter.py`
- `simple_limit.py`

## Install

```bash
pip install -r requirements.txt
```

## Tested with

requests 2.34.2, requests-ratelimiter 0.10.0, pyrate-limiter 4.5.1, aiolimiter 1.3.0, Python 3.14.6, Python 3.11.18, Linux (tested 2026-12-15).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
