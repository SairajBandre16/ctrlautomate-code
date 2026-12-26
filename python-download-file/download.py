"""Download a file over HTTP(S): streamed, resumable, verified, never half-written.

Usage as a module:  from download import download
Usage from a shell: python download.py URL [DEST] [--sha256 HEX]
Needs requests; shows a progress bar if tqdm is installed. Python 3.10+.
"""
import hashlib
import json
import logging
import os
import re
import sys
import time
from contextlib import nullcontext
from pathlib import Path

import requests
from requests.exceptions import ChunkedEncodingError  # cut-off body; not a ConnectionError

log = logging.getLogger("download")
CHUNK = 1024 * 1024  # 1 MiB: iter_content() defaults to 1 byte
RETRY_STATUS = {429, 500, 502, 503, 504}

try:
    from tqdm import tqdm
except ImportError:  # progress bar is optional
    tqdm = None


class DownloadError(Exception):
    pass


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(CHUNK):
            h.update(block)
    return h.hexdigest()


def download(url: str, dest: str | Path, *, sha256: str | None = None, retries: int = 5,
             timeout: tuple[float, float] = (10, 30), max_seconds: float = 3600,
             session: requests.Session | None = None, progress: bool = True) -> Path:
    dest = Path(dest)
    part = dest.with_name(dest.name + ".part")  # bytes so far
    meta = dest.with_name(dest.name + ".part.json")  # url + ETag, to resume only the same file
    http = session or requests.Session()
    deadline = time.monotonic() + max_seconds  # read timeouts are per read, not per file
    state = json.loads(meta.read_text()) if meta.exists() and part.exists() else {}
    if state.get("url") != url:
        part.unlink(missing_ok=True)
        state = {"url": url}
    total, failures = None, 0

    while True:
        have = part.stat().st_size if part.exists() else 0
        # identity: Range offsets and Content-Length then count the bytes we write
        headers = {"Accept-Encoding": "identity"}
        if have and state.get("resume", True):
            headers["Range"] = f"bytes={have}-"
            if state.get("validator"):
                headers["If-Range"] = state["validator"]  # changed file -> server sends all of it
        try:
            with http.get(url, headers=headers, stream=True, timeout=timeout) as r:
                if r.status_code == 416 and have:  # nothing left to send: done, or a different file
                    m = re.fullmatch(r"bytes \*/(\d+)", r.headers.get("Content-Range", ""))
                    if m and int(m.group(1)) == have:
                        total = have
                        break
                    part.unlink()
                    continue
                if r.status_code in RETRY_STATUS:
                    raise requests.HTTPError(f"HTTP {r.status_code}", response=r)
                r.raise_for_status()  # 404, 403... are not worth retrying
                if r.status_code == 206:
                    m = re.fullmatch(r"bytes (\d+)-\d+/(\d+|\*)", r.headers.get("Content-Range", ""))
                    if not m or int(m.group(1)) != have:
                        raise DownloadError(f"bad Content-Range: {r.headers.get('Content-Range')}")
                    total = int(m.group(2)) if m.group(2) != "*" else None
                    mode = "ab"
                else:  # 200: Range ignored or the file changed; start over, never append
                    if have:
                        log.warning("server sent the whole file, restarting from 0")
                    have, mode = 0, "wb"
                    length = r.headers.get("Content-Length")
                    total = int(length) if length else None
                state["validator"] = r.headers.get("ETag") or r.headers.get("Last-Modified")
                if r.headers.get("Content-Encoding", "identity") != "identity":
                    total, state["resume"] = None, False  # compressed anyway: sizes and offsets don't match
                meta.write_text(json.dumps(state))

                bar = (tqdm(total=total, initial=have, unit="B", unit_scale=True, unit_divisor=1024,
                            desc=dest.name) if tqdm and progress else nullcontext())
                with open(part, mode) as f, bar as pbar:  # pbar is None without tqdm
                    for chunk in r.iter_content(CHUNK):
                        f.write(chunk)
                        if pbar is not None:
                            pbar.update(len(chunk))
                        if time.monotonic() > deadline:
                            raise DownloadError(f"gave up after {max_seconds}s: {url}")
                    f.flush()
                    os.fsync(f.fileno())  # on disk before we rename it
            break  # urllib3 raises if fewer bytes than Content-Length arrived
        except (requests.ConnectionError, requests.Timeout, ChunkedEncodingError, requests.HTTPError) as e:
            status = getattr(e.response, "status_code", None)
            if isinstance(e, requests.HTTPError) and status not in RETRY_STATUS:
                raise DownloadError(f"HTTP {status} for {url}") from e
            got = part.stat().st_size if part.exists() else 0
            failures = 0 if got > have else failures + 1  # only count attempts that got nowhere
            if failures > retries or time.monotonic() > deadline:
                raise DownloadError(f"failed {failures} times in a row: {e}") from e
            wait = min(2 ** failures, 30) if failures else 1
            log.warning("%s, %d bytes kept, retrying in %ds", type(e).__name__, got, wait)
            time.sleep(wait)

    size = part.stat().st_size
    if total is not None and size != total:
        raise DownloadError(f"size mismatch: got {size} bytes, expected {total}")
    if sha256:
        digest = _sha256(part)
        if digest != sha256.lower():
            part.unlink()  # corrupt: do not resume from it
            meta.unlink(missing_ok=True)
            raise DownloadError(f"SHA-256 mismatch: got {digest}, expected {sha256}")
    os.replace(part, dest)  # atomic: dest is either the old file or the complete new one
    meta.unlink(missing_ok=True)
    log.info("saved %s (%d bytes)", dest, size)
    return dest


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Resumable, verified download.")
    ap.add_argument("url")
    ap.add_argument("dest", nargs="?")
    ap.add_argument("--sha256")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    name = a.dest or Path(requests.utils.urlparse(a.url).path).name or "download.bin"
    try:
        download(a.url, name, sha256=a.sha256)
    except DownloadError as e:
        log.error("%s", e)
        sys.exit(1)
