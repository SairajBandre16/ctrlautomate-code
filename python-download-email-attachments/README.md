# Python Download Email Attachments with IMAP (Tested)

Python download email attachments over IMAP, tested on a real mail server: safe file names, no overwrites, every file once, plus IMAP IDLE for instant saves.

Full walkthrough, explanations and test results: [Python Download Email Attachments with IMAP (Tested)](https://ctrlautomate.dev/blog/python-download-email-attachments)

## Files

- `fetch_attachments.py`
- `naive_download.py`
- `watch_inbox.py`

## Tested with

Python 3.14.6, Python 3.11.18, Dovecot 2.3.21, imap-tools 1.16.0, Linux (tested 2026-11-27).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
