# Python Extract Zip and Tar Files Safely: Zip Slip and Bombs

Extract zip and tar files safely in Python: what zipfile, tarfile and shutil do with ../ paths, symlinks and zip bombs, plus a tested safe_extract.py script.

Full walkthrough, explanations and test results: [Python Extract Zip and Tar Files Safely: Zip Slip and Bombs](https://ctrlautomate.dev/blog/python-extract-zip-safely)

## Files

- `inspect_zip.py`
- `make_evil.py`
- `naive_tar.py`
- `naive_zip.py`
- `safe_extract.py`
- `use_it.py`

## Tested with

Python 3.14.6, Python 3.13.18, Python 3.11.15, Linux (tested 2026-12-21).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
