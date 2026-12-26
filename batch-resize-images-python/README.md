# Batch Resize Images with Python: Pillow to WebP (Tested)

Batch resize images with Python and Pillow 13: convert a folder to WebP with the right rotation, colours and file names, and skip broken files safely.

Full walkthrough, explanations and test results: [Batch Resize Images with Python: Pillow to WebP (Tested)](https://ctrlautomate.dev/blog/batch-resize-images-python)

## Files

- `naive.py`
- `orientation.py`
- `resize_images.py`

## Install

The post installs the dependencies with:

```bash
pip install "pillow==13.0.0"
uv add "pillow==13.0.0"
```

Or with pip: `pip install -r requirements.txt`.

## Tested with

Python 3.14, Python 3.13, Python 3.11, Pillow 13.0.0, Linux (tested 2026-12-03).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
