# Python System Monitoring Script: CPU, RAM and Disk Alerts

Build a Python system monitoring script with psutil: CPU, RAM and disk alerts that skip short spikes, read container memory limits and post to Discord.

Full walkthrough, explanations and test results: [Python System Monitoring Script: CPU, RAM and Disk Alerts](https://ctrlautomate.dev/blog/python-system-monitoring-script)

## Files

- `monitor.py`
- `snapshot.py`

## Install

The post installs the dependencies with:

```bash
pip install "psutil==7.2.2"
uv add "psutil==7.2.2"
```

Or with pip: `pip install -r requirements.txt`.

## Tested with

Python 3.14, Python 3.11, psutil 7.2.2, Linux (tested 2026-11-25).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
