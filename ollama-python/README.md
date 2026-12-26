# Ollama Python: Run Local LLMs in Your Scripts (Tested)

Ollama Python tutorial, tested on Linux: call a local LLM from scripts, get valid JSON with Pydantic, use tools, and skip the defaults that made it 10x slower.

Full walkthrough, explanations and test results: [Ollama Python: Run Local LLMs in Your Scripts (Tested)](https://ctrlautomate.dev/blog/ollama-python)

## Files

- `first_call.py`
- `stream.py`
- `structured.py`
- `tool_call.py`
- `triage_errors.py`

## Install

```bash
pip install -r requirements.txt
```

## Tested with

Python 3.14.6, Python 3.11.18, Ollama 0.40.19, ollama-python 0.6.3, Qwen3 1.7B Q4_K_M, Linux (tested 2026-12-13).

## Notes

- Read the post before running anything: it explains the settings, limits and safe defaults.
- Secrets come from environment variables. Never commit a `.env` file.

Part of [ctrlautomate-code](https://github.com/SairajBandre16/ctrlautomate-code): code for every post on [Ctrl+Automate](https://ctrlautomate.dev).
