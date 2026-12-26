# Find Duplicate Files with Python: Fast and Safe (Tested)

Find duplicate files with Python: a fast standard-library script that groups by size and hash, skips hard links and symlinks, and moves copies away safely.

Full walkthrough, explanations and test results: [Find Duplicate Files with Python: Fast and Safe (Tested)](https://ctrlautomate.dev/blog/find-duplicate-files-python)

## Files

- `find_dupes.py`
- `naive.py`
- `trash_dupes.py`

## Install

```bash
pip install -r requirements.txt
```

## Tested with

Python 3.14, Python 3.11, Send2Trash 2.1.0, Linux (tested 2026-11-07).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
