# Vector Search in Python: Embeddings, NumPy and Chroma

Vector search in Python with free local embeddings: search real blog posts with NumPy, then Chroma. Tested code, measured scores and the Chroma traps to avoid.

Full walkthrough, explanations and test results: [Vector Search in Python: Embeddings, NumPy and Chroma](https://ctrlautomate.dev/blog/vector-search-python)

## Files

- `build_index.py`
- `chroma_index.py`
- `chunks.py`
- `embed_demo.py`
- `search.py`

## Install

The post installs the dependencies with:

```bash
uv add chromadb numpy
```

Or with pip: `pip install -r requirements.txt`.

## Tested with

Python 3.14, chromadb 1.5.9, numpy 2.5.4, onnxruntime 1.31.1, all-MiniLM-L6-v2, Linux (tested 2026-11-21).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
