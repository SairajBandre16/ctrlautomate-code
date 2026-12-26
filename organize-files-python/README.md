# Organize Files with Python: Auto-Sort Your Downloads Folder

Organize files with Python: a tested script that sorts your Downloads folder by file type, previews every move, can undo, and watches for new downloads.

Full walkthrough, explanations and test results: [Organize Files with Python: Auto-Sort Your Downloads Folder](https://ctrlautomate.dev/blog/organize-files-python)

## Files

- `organize_files.py`
- `systemd/downloads-organizer.service`
- `watch_folder.py`

## Install

The post installs the dependencies with:

```bash
pip install watchdog
uv add watchdog
```

Or with pip: `pip install -r requirements.txt`.

## Tested with

Python 3.10, watchdog 6.0.0, Windows 11 (tested 2026-12-03).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
