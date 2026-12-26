# Self-Host n8n with Docker: Compose, Backups and Updates

Self-host n8n with Docker Compose: Postgres, Caddy HTTPS, Python in the Code node, a tested Python backup script, and updates that keep your credentials safe.

Full walkthrough, explanations and test results: [Self-Host n8n with Docker: Compose, Backups and Updates](https://ctrlautomate.dev/blog/self-host-n8n-docker)

## Files

- `Caddyfile`
- `compose.yaml`
- `n8n_backup.py`
- `n8n_code_node.py`

## Tested with

n8n 2.46.6, n8n 2.45.5, Docker 29.9.2, Postgres 18.6, Caddy 2.11.9, Python 3.14, Python 3.11, Linux (tested 2026-12-25).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
