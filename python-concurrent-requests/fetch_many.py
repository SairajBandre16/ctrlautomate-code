"""Fetch many URLs concurrently with requests and a thread pool.

Python 3.10+, needs: pip install requests

  python fetch_many.py urls.txt                       # 10 threads, JSON Lines to stdout
  python fetch_many.py urls.txt -w 20 -o results.jsonl
  cat urls.txt | python fetch_many.py - --retries 0
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from collections.abc import Iterator
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from typing import TextIO

import requests
from requests.adapters import HTTPAdapter
from urllib3.util import Retry

_local = threading.local()
_sessions: list[requests.Session] = []
_sessions_lock = threading.Lock()


def make_session(retries: int) -> None:
    """Thread initializer: one Session (and connection pool) per worker thread."""
    retry = Retry(
        total=retries,
        backoff_factor=0.5,                     # waits 0 s, 1 s, 2 s, 4 s ... between attempts
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET", "HEAD"],
        respect_retry_after_header=True,        # a 429 with Retry-After: 30 waits 30 s
        raise_on_status=False,                  # after the last retry, return the response
    )
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.mount("http://", HTTPAdapter(max_retries=retry))
    session.headers["User-Agent"] = "fetch-many/1.0"
    _local.session = session
    with _sessions_lock:
        _sessions.append(session)


def fetch(index: int, url: str, timeout: tuple[float, float]) -> dict:
    """Fetch one URL. Never raises: every failure becomes a result row."""
    start = time.perf_counter()
    row = {"index": index, "url": url, "status": None, "ok": False, "bytes": 0, "error": None}
    try:
        resp = _local.session.get(url, timeout=timeout)
        row.update(status=resp.status_code, ok=resp.ok, bytes=len(resp.content))
    except requests.RequestException as exc:
        row["error"] = f"{type(exc).__name__}: {exc}"[:300]
    row["ms"] = round((time.perf_counter() - start) * 1000)
    return row


def read_urls(source: TextIO) -> Iterator[tuple[int, str]]:
    """Yield (line number, url), skipping blanks, comments and duplicates."""
    seen: set[str] = set()
    for number, line in enumerate(source, 1):
        url = line.strip()
        if url and not url.startswith("#") and url not in seen:
            seen.add(url)
            yield number, url


def run(urls: Iterator[tuple[int, str]], args: argparse.Namespace, out: TextIO) -> dict:
    counts = {"done": 0, "failed": 0}
    timeout = (args.connect_timeout, args.timeout)
    pool = ThreadPoolExecutor(max_workers=args.workers,
                              initializer=make_session, initargs=(args.retries,))
    pending: set[Future] = set()
    started = time.perf_counter()

    def collect(done: set[Future]) -> None:
        for future in done:
            row = future.result()
            counts["done"] += 1
            counts["failed"] += not row["ok"]
            out.write(json.dumps(row) + "\n")
        if counts["done"] % 100 == 0 or not pending:
            rate = counts["done"] / (time.perf_counter() - started)
            print(f"\r{counts['done']} done, {counts['failed']} failed, {rate:.0f}/s",
                  end="", file=sys.stderr, flush=True)

    try:
        for index, url in urls:
            # Keep at most 4 x workers URLs in flight: memory stays flat for any input size
            if len(pending) >= args.workers * 4:
                done, pending = wait(pending, return_when=FIRST_COMPLETED)
                collect(done)
            pending.add(pool.submit(fetch, index, url, timeout))
        while pending:
            done, pending = wait(pending, return_when=FIRST_COMPLETED)
            collect(done)
    except KeyboardInterrupt:
        print("\nInterrupted: cancelling queued URLs, waiting for the ones in flight...",
              file=sys.stderr)
        pool.shutdown(wait=True, cancel_futures=True)
        collect({f for f in pending if f.done() and not f.cancelled()})
        counts["interrupted"] = True
    finally:
        pool.shutdown(wait=True)
        for session in _sessions:
            session.close()
    print(file=sys.stderr)
    return counts


def main() -> int:
    ap = argparse.ArgumentParser(description="Fetch many URLs concurrently (JSON Lines out).")
    ap.add_argument("file", type=argparse.FileType("r", encoding="utf-8"),
                    help="file with one URL per line, or - for stdin")
    ap.add_argument("-w", "--workers", type=int, default=10, help="threads (default 10)")
    ap.add_argument("--timeout", type=float, default=30, help="read timeout in seconds")
    ap.add_argument("--connect-timeout", type=float, default=5, help="connect timeout")
    ap.add_argument("--retries", type=int, default=3, help="retries on 429, 5xx, timeouts")
    ap.add_argument("-o", "--output", type=argparse.FileType("w", encoding="utf-8"),
                    default=sys.stdout, help="JSON Lines output file (default stdout)")
    args = ap.parse_args()
    if not 1 <= args.workers <= 200:
        ap.error("--workers must be between 1 and 200")

    started = time.perf_counter()
    with args.file, args.output:
        counts = run(read_urls(args.file), args, args.output)
    print(f"{counts['done']} URLs in {time.perf_counter() - started:.1f}s, "
          f"{counts['failed']} failed", file=sys.stderr)
    if counts.get("interrupted"):
        return 130
    return 1 if counts["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
