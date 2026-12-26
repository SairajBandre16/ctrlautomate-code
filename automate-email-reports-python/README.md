# How to Automate Email Reports with Python (Step-by-Step)

Learn how to automate email reports with Python using smtplib, CSV data, and HTML tables. No paid tools or APIs, just one script you can schedule today.

Full walkthrough, explanations and test results: [How to Automate Email Reports with Python (Step-by-Step)](https://ctrlautomate.dev/blog/automate-email-reports-python)

## Files

- `report.py`
- `sales.csv`

Some files are built up in steps in the post. Here the steps are joined into one file: `report.py`.

## Install

The post installs the dependencies with:

```bash
pip install aiosmtpd
```

Or with pip: `pip install -r requirements.txt`.

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
