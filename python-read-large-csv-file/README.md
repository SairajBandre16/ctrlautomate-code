# Python Read Large CSV File: 6 Ways, Peak Memory Measured

Read a large CSV file in Python without running out of memory: csv, pandas chunksize, Polars and DuckDB measured on 10M rows, plus a tested script to copy.

Full walkthrough, explanations and test results: [Python Read Large CSV File: 6 Ways, Peak Memory Measured](https://ctrlautomate.dev/blog/python-read-large-csv-file)

## Files

- `csv_totals.py`
- `duckdb_totals.py`
- `make_orders.py`
- `pandas_chunks.py`
- `polars_totals.py`
- `stream_csv.py`

## Install

```bash
pip install -r requirements.txt
```

## Tested with

Python 3.14.6, Python 3.13.18, pandas 3.1.2, Polars 2.2.0, DuckDB 2.0.1, Linux (tested 2026-12-29).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
