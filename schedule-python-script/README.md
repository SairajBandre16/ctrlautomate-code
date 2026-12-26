# How to Schedule a Python Script (Windows, Mac, and Linux)

How to schedule a Python script to run automatically with Task Scheduler, cron, the schedule library, or GitHub Actions. Copy-paste commands for every OS.

Full walkthrough, explanations and test results: [How to Schedule a Python Script (Windows, Mac, and Linux)](https://ctrlautomate.dev/blog/schedule-python-script)

## Files

- `.github/workflows/weekly-report.yml`
- `runner.py`

Not included, because the post does not print it in full: `report.py`. See the post for what it holds.

## Install

The post installs the dependencies with:

```bash
pip install schedule
```

Or with pip: `pip install -r requirements.txt`.

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
