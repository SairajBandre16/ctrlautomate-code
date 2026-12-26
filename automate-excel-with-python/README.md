# How to Automate Excel with Python (pandas + openpyxl)

Automate Excel with Python: turn raw CSV data into a formatted report with pandas and openpyxl, add a chart, merge files, and run it on a schedule. Tested code.

Full walkthrough, explanations and test results: [How to Automate Excel with Python (pandas + openpyxl)](https://ctrlautomate.dev/blog/automate-excel-with-python)

## Files

- `combine_excel.py`
- `excel_report.py`
- `make_sample_data.py`

## Install

The post installs the dependencies with:

```bash
pip install pandas openpyxl
```

Or with pip: `pip install -r requirements.txt`.

## Tested with

Python 3.13, pandas 3.0.6, openpyxl 3.1.5 (tested 2026-11-23).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
