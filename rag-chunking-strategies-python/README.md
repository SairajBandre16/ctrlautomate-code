# RAG Chunking Strategies in Python: 5 Methods Tested

RAG chunking strategies tested in Python: fixed, recursive, sentence, heading and semantic chunks scored on 45 real questions. See which one won and why.

Full walkthrough, explanations and test results: [RAG Chunking Strategies in Python: 5 Methods Tested](https://ctrlautomate.dev/blog/rag-chunking-strategies-python)

## Files

- `chunkers.py`
- `corpus.py`
- `demo.py`
- `evaluate.py`
- `questions.py`

## Install

The post installs the dependencies with:

```bash
uv add chromadb numpy langchain-text-splitters
```

Or with pip: `pip install -r requirements.txt`.

## Tested with

Python 3.14.6, chromadb 1.5.9, numpy 2.5.5, onnxruntime 1.32.0, langchain-text-splitters 1.1.3, all-MiniLM-L6-v2, Linux (tested 2026-12-05).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
