# Python API Pagination: Get Every Page with Requests (Tested)

Python API pagination with requests: page numbers, offsets, cursors and Link headers, the traps that lose or repeat data, and a tested module you can reuse.

Full walkthrough, explanations and test results: [Python API Pagination: Get Every Page with Requests (Tested)](https://ctrlautomate.dev/blog/python-api-pagination)

## Files

- `export_all.py`
- `github_commits.py`
- `naive.py`
- `paginate.py`
- `use_it.py`

## Install

```bash
pip install -r requirements.txt
```

## Tested with

Python 3.14.6, Python 3.11.18, requests 2.34.2, urllib3 2.8.1, Linux (tested 2026-12-17).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
