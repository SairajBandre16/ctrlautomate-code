# Python Bulk Rename Files Safely: Dry Run and Undo (Tested)

Python bulk rename files script, tested on Linux: dry run, regex, numbering, EXIF dates and undo, plus the silent overwrite that lost 2 of 3 files in my test.

Full walkthrough, explanations and test results: [Python Bulk Rename Files Safely: Dry Run and Undo (Tested)](https://ctrlautomate.dev/blog/python-bulk-rename-files)

## Files

- `bulk_rename.py`

## Install

```bash
pip install -r requirements.txt
```

## Tested with

Python 3.14.6, Python 3.11.18, Pillow 13.0.0, Linux (tested 2026-12-07).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
