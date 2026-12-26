# Python Cache API Responses with requests-cache (Tested)

Python cache API responses with requests-cache 1.3.3, tested: expiry, ETags, stale data when the API is down, plus a token leak and a crash I found in it.

Full walkthrough, explanations and test results: [Python Cache API Responses with requests-cache (Tested)](https://ctrlautomate.dev/blog/python-cache-api-responses)

## Files

- `api_cache.py`
- `basic_cache.py`
- `pkg_versions.py`

## Install

```bash
pip install -r requirements.txt
```

## Tested with

Python 3.14.6, Python 3.11.18, requests-cache 1.3.3, requests 2.34.2, urllib3 2.8.0, Linux (tested 2026-11-29).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
