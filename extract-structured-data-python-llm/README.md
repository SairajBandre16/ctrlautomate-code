# Extract Structured Data from Text with Python and an LLM

Learn to extract structured data from emails and documents with Python, Pydantic, and an LLM API. Get validated JSON every time, then save it to CSV. Full code.

Full walkthrough, explanations and test results: [Extract Structured Data from Text with Python and an LLM](https://ctrlautomate.dev/blog/extract-structured-data-python-llm)

## Files

- `batch_to_csv.py`
- `extract_invoice.py`

Some files are built up in steps in the post. Here the steps are joined into one file: `extract_invoice.py`.

## Install

The post installs the dependencies with:

```bash
uv add anthropic pydantic
```

Or with pip: `pip install -r requirements.txt`.

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
