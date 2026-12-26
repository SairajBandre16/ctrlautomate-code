# Check SSL Certificate Expiry with Python (Daily Alerts)

Check SSL certificate expiry with Python: a tested script that still reads expired certs, sends Discord alerts and runs daily from cron or GitHub Actions.

Full walkthrough, explanations and test results: [Check SSL Certificate Expiry with Python (Daily Alerts)](https://ctrlautomate.dev/blog/check-ssl-certificate-expiry-python)

## Files

- `.github/workflows/cert-check.yml`
- `cert_check.py`
- `days_left.py`
- `hosts.txt`
- `notify.py`

## Install

The post installs the dependencies with:

```bash
pip install "cryptography==50.0.2"
uv add "cryptography==50.0.2"
```

Or with pip: `pip install -r requirements.txt`.

## Tested with

Python 3.11, Python 3.14, cryptography 50.0.2, OpenSSL 3.0 and 3.5, Linux (tested 2026-10-25).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
