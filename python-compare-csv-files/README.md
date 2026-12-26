# Python Compare Two CSV Files: Added, Removed, Changed Rows

Python compare two CSV files by key, tested on 1M rows: why diff and pandas mislead, Excel BOM and duplicate key traps, plus a script that lists every change.

Full walkthrough, explanations and test results: [Python Compare Two CSV Files: Added, Removed, Changed Rows](https://ctrlautomate.dev/blog/python-compare-csv-files)

## Files

- `compare_pandas.py`
- `csv_compare.py`
- `inventory_watch.py`
- `new.csv`
- `nightly.sh`
- `old.csv`
- `quick_compare.py`
- `telegram_alert.py`

`telegram_alert.py` comes from [telegram-notifications-python](https://ctrlautomate.dev/blog/telegram-notifications-python) and is copied here unchanged so the scripts run.

## Install

```bash
pip install -r requirements.txt
```

## Tested with

Python 3.14.6, Python 3.11.18, pandas 3.1.1, csv-diff 1.2, GNU diffutils 3.10, Linux (tested 2026-12-17).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
