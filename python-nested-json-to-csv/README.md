# Python Nested JSON to CSV: Flatten API Data Safely (Tested)

Convert nested JSON to CSV in Python: what pandas json_normalize gets wrong with IDs, ZIP codes and lists, plus a tested standard library script you can reuse.

Full walkthrough, explanations and test results: [Python Nested JSON to CSV: Flatten API Data Safely (Tested)](https://ctrlautomate.dev/blog/python-nested-json-to-csv)

## Files

- `json2csv.py`
- `missing_id.py`
- `quick_pandas.py`
- `read_back.py`
- `read_json2csv.py`
- `record_path.py`

## Install

```bash
pip install -r requirements.txt
```

## Tested with

Python 3.14.6, Python 3.13.18, pandas 3.1.2, numpy 2.5.5, Linux (tested 2026-12-17).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
