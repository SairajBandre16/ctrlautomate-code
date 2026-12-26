# Python Backup Script: Zip, Verify and Rotate Old Backups

Build a Python backup script that zips a folder, checks every file in the archive, and keeps 7 daily, 4 weekly and 6 monthly copies. Tested code you can copy.

Full walkthrough, explanations and test results: [Python Backup Script: Zip, Verify and Rotate Old Backups](https://ctrlautomate.dev/blog/python-backup-script)

## Files

- `backup.py`
- `restore_check.py`

## Tested with

Python 3.11, Python 3.14, Info-ZIP UnZip 6.00, Linux (tested 2026-12-21).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
