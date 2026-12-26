# Automate PDFs with Python: Merge, Split and Extract Text

Automate PDFs with Python and pypdf: merge, split, rotate, extract text, watermark and password protect files. A tested script plus a batch invoice job.

Full walkthrough, explanations and test results: [Automate PDFs with Python: Merge, Split and Extract Text](https://ctrlautomate.dev/blog/automate-pdf-python)

## Files

- `invoices_to_csv.py`
- `merge.py`
- `pdf_tool.py`
- `split.py`

## Install

The post installs the dependencies with:

```bash
uv add "pypdf[crypto]"
pip install "pypdf[crypto]"
```

Or with pip: `pip install -r requirements.txt`.

## Tested with

Python 3.10, pypdf 6.20.0, Windows 11 (tested 2026-11-27).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
