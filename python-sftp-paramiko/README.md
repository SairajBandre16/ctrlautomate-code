# Python SFTP: Upload and Download Files with Paramiko

Python SFTP with Paramiko 5: a tested script that checks host keys, never leaves half-written files, survives dropped connections and skips unchanged files.

Full walkthrough, explanations and test results: [Python SFTP: Upload and Download Files with Paramiko](https://ctrlautomate.dev/blog/python-sftp-paramiko)

## Files

- `naive.py`
- `sftp_download.py`
- `sftp_upload.py`

## Install

The post installs the dependencies with:

```bash
pip install paramiko
uv add paramiko
```

Or with pip: `pip install -r requirements.txt`.

## Tested with

Paramiko 5.1.0, OpenSSH 9.6, Python 3.14, Python 3.11, Linux (tested 2026-11-15).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
