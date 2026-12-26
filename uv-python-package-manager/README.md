# uv Python Tutorial: Replace pip and venv with One Fast Tool

A hands-on uv Python tutorial for 2026: install uv, create projects, add packages, pin Python versions, and run scripts 10x faster than pip. Copy-paste ready.

Full walkthrough, explanations and test results: [uv Python Tutorial: Replace pip and venv with One Fast Tool](https://ctrlautomate.dev/blog/uv-python-package-manager)

## Files

- `.github/workflows/run.yml`
- `check_stars.py`
- `main.py`
- `pyproject.toml`

## Install

The post installs the dependencies with:

```bash
uv add requests
```

Or with pip: `pip install -r requirements.txt`.

## Tested with

uv 0.12.20, Windows 11 (tested 2026-10-21).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
