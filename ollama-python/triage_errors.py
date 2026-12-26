"""Sort error messages into categories with a local LLM through Ollama.

Reads one error per line from a file (or stdin), asks a local model to classify each
distinct error against a JSON schema, and prints a report grouped by category.
Python 3.10+, ollama 0.6+, pydantic 2. Nothing leaves your machine.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from typing import Literal

import httpx
from ollama import Client, ResponseError
from pydantic import BaseModel, Field, ValidationError

# The one-line definitions matter more than anything else here: without them my
# test set went from 34 to 24 of 36 correct.
CATEGORIES = {
    "disk": "disk full, low free space, quota",
    "permissions": "file or folder permission denied",
    "network": "DNS, timeouts, refused or reset connections, TLS (not a database)",
    "auth": "wrong or expired password, token or key (401)",
    "rate_limit": '429, "rate limit" or quota exceeded, even when sent as a 403',
    "code_bug": "an exception caused by our own code (KeyError, TypeError, AttributeError...)",
    "bad_input": "a file or payload we read is malformed or badly encoded (UnicodeDecodeError...)",
    "database": "any error raised by a database or its driver (sqlite3, psycopg, pymongo)",
    # The schema forces a pick from this list, so give the model a way out
    "other": "anything that fits none of the above",
}
Category = Literal[tuple(CATEGORIES)]  # type: ignore[valid-type]

MAX_CHARS = 600  # one error line is enough; long input is slow on a CPU


class Triage(BaseModel):
    category: Category
    summary: str = Field(description="one short sentence for a human")


PROMPT = (
    "Classify this error from an automation script into one category:\n"
    + "\n".join(f"- {name}: {meaning}" for name, meaning in CATEGORIES.items())
    + "\nReply with JSON with keys category and summary (one sentence, at most 15 words)."
    + "\n\nError: "
)


def classify(client: Client, model: str, error: str, attempts: int = 3) -> Triage:
    """Ask the model once; on invalid JSON try again with a little randomness."""
    last: Exception | None = None
    for attempt in range(attempts):
        response = client.chat(
            model=model,
            messages=[{"role": "user", "content": PROMPT + error[:MAX_CHARS]}],
            format=Triage.model_json_schema(),  # the server only lets valid JSON through
            think=False,  # thinking was 10x slower and no more accurate in my tests
            keep_alive="10m",  # keep the model in memory between items
            options={
                "temperature": 0 if attempt == 0 else 0.7,  # same input + 0 = same answer
                "num_ctx": 2048,
                "num_predict": 200,  # a stuck model stops here instead of running on
            },
        )
        try:
            return Triage.model_validate_json(response.message.content)
        except ValidationError as exc:  # cut off by num_predict, or empty
            last = exc
    raise RuntimeError(f"no valid answer after {attempts} attempts: {last}")


def check_model(client: Client, model: str) -> None:
    """Fail early with a clear message instead of 36 identical errors."""
    try:
        client.show(model)
    except ResponseError as exc:
        if exc.status_code == 404:
            sys.exit(f"Model {model!r} is not installed. Run: ollama pull {model}")
        raise
    except ConnectionError:  # ollama raises the built-in ConnectionError
        sys.exit("Ollama is not running. Start it with: ollama serve")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("file", nargs="?", type=argparse.FileType("r"), default=sys.stdin)
    parser.add_argument("--model", default="qwen3:1.7b")
    parser.add_argument("--host", default=None, help="default: $OLLAMA_HOST or localhost:11434")
    parser.add_argument("--timeout", type=float, default=120, help="seconds per request")
    parser.add_argument("--json", action="store_true", help="print one JSON object per error")
    args = parser.parse_args()

    client = Client(host=args.host, timeout=args.timeout)  # the default timeout is None
    check_model(client, args.model)

    # Logs repeat themselves: classify each distinct error once
    errors = Counter(line.strip() for line in args.file if line.strip())
    results: dict[str, list[tuple[int, str]]] = {}
    failed = 0
    start = time.perf_counter()
    for error, count in errors.items():
        try:
            triage = classify(client, args.model, error)
            category, summary = triage.category, triage.summary
        except (httpx.TimeoutException, RuntimeError) as exc:
            category, summary, failed = "unclassified", f"{type(exc).__name__}: {exc}", failed + 1
        except ConnectionError:
            sys.exit("Lost the connection to Ollama")
        if args.json:
            print(json.dumps({"error": error, "count": count, "category": category,
                              "summary": summary}, ensure_ascii=False), flush=True)
        results.setdefault(category, []).append((count, summary))

    if not args.json:
        for category, items in sorted(results.items(), key=lambda kv: -sum(c for c, _ in kv[1])):
            print(f"\n{category} ({sum(c for c, _ in items)})")
            for count, summary in sorted(items, reverse=True):
                print(f"  {count:>4}x  {summary}")
    took = time.perf_counter() - start
    print(f"\n{len(errors)} distinct errors in {took:.1f} s, {failed} unclassified",
          file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
