import difflib
import hashlib
import html
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests
from bs4 import BeautifulSoup

WATCHES = [
    {
        "name": "Python releases",
        "url": "https://www.python.org/downloads/",
        "selector": ".download-list-widget li .release-number a",
    },
    {
        "name": "Book price",
        "url": "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
        "selector": "p.price_color",
        "below": 45.00,  # only alert when the price drops under this
    },
]

STATE_FILE = Path(os.environ.get("WATCH_STATE_FILE", "page_state.json"))
HEADERS = {"User-Agent": "page-watcher/1.0 (personal script; you@example.com)"}
IGNORE = [re.compile(r"\d+ (seconds|minutes|hours) ago")]  # noise that changes on every load
MAX_DIFF_LINES = 20


def notify(text: str) -> None:
    """Send to Telegram when it's configured, otherwise print."""
    if os.environ.get("TELEGRAM_BOT_TOKEN"):
        from telegram_alert import send_message

        send_message(text)
    else:
        print(re.sub(r"<[^>]+>", "", html.unescape(text)))


def fetch(watch: dict, saved: dict) -> requests.Response:
    headers = dict(HEADERS)
    if saved.get("etag"):
        headers["If-None-Match"] = saved["etag"]
    if saved.get("last_modified"):
        headers["If-Modified-Since"] = saved["last_modified"]
    response = requests.get(watch["url"], headers=headers, timeout=30)
    response.raise_for_status()
    return response


def extract(page: bytes, selector: str) -> str:
    soup = BeautifulSoup(page, "html.parser")  # bytes, so the page's own charset is used
    element = soup.select_one(selector)
    if element is None:
        raise ValueError(f"selector {selector!r} matched nothing, the page layout may have changed")
    lines = []
    for line in element.get_text("\n", strip=True).splitlines():
        line = " ".join(line.split())
        for pattern in IGNORE:
            line = pattern.sub("", line).strip()
        if line:
            lines.append(line)
    return "\n".join(lines)


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def to_number(text: str) -> float:
    match = re.search(r"\d[\d,]*(?:\.\d+)?", text)
    if match is None:
        raise ValueError(f"no number found in {text!r}")
    return float(match.group().replace(",", ""))


def short_diff(old: str, new: str) -> str:
    lines = list(difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm="", n=1))[2:]
    if len(lines) > MAX_DIFF_LINES:
        lines = lines[:MAX_DIFF_LINES] + [f"... {len(lines) - MAX_DIFF_LINES} more lines"]
    return "\n".join(lines)


def check(watch: dict, saved: dict) -> dict:
    response = fetch(watch, saved)
    if response.status_code == 304:
        print(f"[{watch['name']}] not modified (304)")
        return saved

    text = extract(response.content, watch["selector"])
    digest = hashlib.sha256(text.encode()).hexdigest()
    state = {
        "hash": digest,
        "text": text,
        "etag": response.headers.get("ETag"),
        "last_modified": response.headers.get("Last-Modified"),
        "changed": saved.get("changed"),
    }
    name, url = html.escape(watch["name"]), html.escape(watch["url"])

    if "hash" not in saved:
        state["changed"] = now_utc()
        print(f"[{watch['name']}] first run, saved a baseline")
    elif digest != saved["hash"]:
        state["changed"] = now_utc()
        print(f"[{watch['name']}] changed")
        if "below" in watch:
            price = to_number(text)
            if price < watch["below"] <= to_number(saved["text"]):
                notify(f"📉 <b>{name}</b> dropped to <b>{html.escape(text)}</b>\n{url}")
        else:
            diff = html.escape(short_diff(saved["text"], text))
            notify(f"🔔 <b>{name}</b> changed\n<pre>{diff}</pre>\n{url}")
    else:
        print(f"[{watch['name']}] no change")
    return state


def main() -> int:
    state = json.loads(STATE_FILE.read_text("utf-8")) if STATE_FILE.exists() else {}
    failures = 0
    for watch in WATCHES:
        saved = state.get(watch["name"], {})
        try:
            state[watch["name"]] = check(watch, saved)
            state[watch["name"]].pop("failing_since", None)
        except (requests.RequestException, ValueError) as error:
            failures += 1
            print(f"[{watch['name']}] failed: {error}", file=sys.stderr)
            if "failing_since" not in saved:  # alert once, not on every run while it stays broken
                notify(f"⚠️ <b>{html.escape(watch['name'])}</b> check failed: {html.escape(str(error))}")
                saved["failing_since"] = now_utc()
            state[watch["name"]] = saved

    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", "utf-8")
    tmp.replace(STATE_FILE)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
