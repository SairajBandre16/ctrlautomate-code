# Python subprocess.run: Timeouts, Output and Errors (Tested)

Python subprocess, tested: why timeouts leave processes running, how pipes deadlock and output gets lost, plus a reusable helper that fixes every case.

Full walkthrough, explanations and test results: [Python subprocess.run: Timeouts, Output and Errors (Tested)](https://ctrlautomate.dev/blog/python-subprocess-run)

## Files

- `basics.py`
- `nightly.py`
- `run_cmd.py`
- `timeout_test.py`

## Tested with

Python 3.14.6, Python 3.11.18, bash 5.2, git 2.43, Linux (tested 2026-12-23).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
