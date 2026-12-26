# Python Environment Variables and .env Files (dotenv Guide)

Use Python environment variables safely: read them with os.environ, load .env files with python-dotenv, check settings at startup and keep secrets out of Git.

Full walkthrough, explanations and test results: [Python Environment Variables and .env Files (dotenv Guide)](https://ctrlautomate.dev/blog/python-environment-variables-dotenv)

## Files

- `.env.example`
- `.gitignore`
- `config.py`
- `report.py`
- `settings.py`

## Install

The post installs the dependencies with:

```bash
uv add python-dotenv
pip install python-dotenv
pip install pydantic-settings
pip install "python-dotenv[cli]"
```

Or with pip: `pip install -r requirements.txt`.

## Tested with

Python 3.10, python-dotenv 1.2.4, pydantic-settings 2.15.0, Windows 11 (tested 2026-10-12).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
