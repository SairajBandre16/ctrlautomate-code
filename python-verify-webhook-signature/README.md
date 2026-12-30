# Python Verify Webhook Signature: HMAC, Replays, Raw Body

Verify a webhook signature in Python for GitHub, Stripe and Standard Webhooks: raw body, compare_digest, replay checks and a tested Flask receiver to copy.

Full walkthrough, explanations and test results: [Python Verify Webhook Signature: HMAC, Replays, Raw Body](https://ctrlautomate.dev/blog/python-verify-webhook-signature)

## Files

- `github_check.py`
- `process_inbox.py`
- `receiver.py`
- `send_test.py`
- `webhook_verify.py`

## Install

```bash
pip install -r requirements.txt
```

## Tested with

Python 3.14.6, Python 3.11.18, Flask 3.1.3, FastAPI 0.168.5, stripe 17.2.0, standardwebhooks 1.4.2, Linux (tested 2026-12-27).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
