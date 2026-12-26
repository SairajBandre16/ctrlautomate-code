"""Check RSS and Atom feeds and send one alert per new entry. Run it from cron.

Usage: python rss_alert.py            # feeds come from feeds.txt, one URL per line
Exit code: 0 when every feed was read and every alert sent, 1 otherwise.
"""
import hashlib
import io
import json
import os
import sys
from pathlib import Path
from urllib.parse import urljoin

import feedparser
import requests

HERE = Path(__file__).parent
FEEDS_FILE = Path(os.environ.get("RSS_FEEDS", HERE / "feeds.txt"))
STATE_FILE = Path(os.environ.get("RSS_STATE", HERE / "rss_state.json"))
WEBHOOK = os.environ.get("DISCORD_WEBHOOK_URL")  # optional: print alerts when it is not set
USER_AGENT = "rss-alert/1.0 (+https://example.com/contact)"  # say who you are
MAX_ALERTS = 5    # more new entries than this in one run become a single summary message
KEEP_SEEN = 500   # old keys remembered per feed, on top of what is in the feed now
FAIL_ALERT = 3    # alert once when a feed fails this many runs in a row

session = requests.Session()
session.headers["User-Agent"] = USER_AGENT


def entry_key(e) -> str:
    """A stable id for an entry: guid/id, then link, then a hash of title and date."""
    return e.get("id") or e.get("link") or hashlib.sha256(
        f"{e.get('title', '')}|{e.get('published', e.get('updated', ''))}".encode()).hexdigest()


def escape(text: str) -> str:
    for ch in "\\*_~`|>[]()#":
        text = text.replace(ch, "\\" + ch)
    return text


def send(text: str) -> bool:
    """Print the alert and post it to Discord. False if the post failed, so the next run retries."""
    print(text)
    if not WEBHOOK:
        return True
    try:
        r = session.post(WEBHOOK, timeout=10, json={
            "content": text[:2000],
            "allowed_mentions": {"parse": []},  # a feed title with @everyone must not ping anyone
        })
        r.raise_for_status()
        return True
    except requests.RequestException as exc:
        print(f"  not sent: {type(exc).__name__}", file=sys.stderr)  # the message would contain the URL
        return False


def fetch(url: str, s: dict):
    """Return (response, parsed feed), or (None, None) when nothing changed."""
    headers = {}
    if s.get("etag"):
        headers["If-None-Match"] = s["etag"]
    if s.get("modified"):
        headers["If-Modified-Since"] = s["modified"]
    r = session.get(url, headers=headers, timeout=(5, 20))  # feedparser.parse(url) has no timeout
    if r.status_code == 304:
        return None, None
    if r.status_code == 410:
        s["gone"] = True
        raise RuntimeError("410 Gone: the publisher removed this feed, remove it from feeds.txt")
    r.raise_for_status()
    # BytesIO, not bytes: feedparser treats a body that looks like a path or URL as one
    d = feedparser.parse(io.BytesIO(r.content), response_headers={"content-type": r.headers.get("content-type", "")})
    if not d.entries and not d.version:
        raise RuntimeError(f"not a feed ({d.get('bozo_exception', 'no entries')})")
    return r, d


def check(url: str, s: dict) -> bool:
    """Alert on new entries. False when an alert could not be sent."""
    r, d = fetch(url, s)
    if d is None:
        print(f"{url}: not modified")
        return True
    entries = list(reversed(d.entries))  # feeds list newest first; alert oldest first
    keys = [entry_key(e) for e in entries]
    if "seen" not in s:  # first run: remember what is there, don't alert on the backlog
        s["seen"] = keys
        s["etag"], s["modified"] = r.headers.get("ETag"), r.headers.get("Last-Modified")
        print(f"{url}: first run, {len(keys)} entries marked as seen")
        return True
    seen = set(s["seen"])
    new = [(k, e) for k, e in zip(keys, entries) if k not in seen]
    title = d.feed.get("title", url)
    lines = [f"**{escape(e.get('title', 'untitled'))}**\n<{urljoin(r.url, e.get('link', ''))}>" for _, e in new]
    if len(new) > MAX_ALERTS:
        sent = send(f"📰 {escape(title)}: {len(new)} new entries\n" + "\n".join(lines[-MAX_ALERTS:])
                    + f"\n...and {len(new) - MAX_ALERTS} more")
        done = [k for k, _ in new] if sent else []
    else:
        done = [k for (k, _), line in zip(new, lines) if send(f"📰 {escape(title)}\n{line}")]
    current = set(keys)
    old = [k for k in s["seen"] if k not in current][-KEEP_SEEN:]  # dropped off the feed, still remembered
    s["seen"] = old + [k for k in keys if k in seen or k in done]  # unsent entries stay new
    print(f"{url}: {len(entries)} entries, {len(new)} new, {len(done)} sent")
    if len(done) < len(new):
        return False  # keep the old ETag, or the next run gets a 304 and never retries
    s["etag"], s["modified"] = r.headers.get("ETag"), r.headers.get("Last-Modified")
    return True


def main() -> int:
    feeds = [l.strip() for l in FEEDS_FILE.read_text().splitlines() if l.strip() and not l.startswith("#")]
    state = json.loads(STATE_FILE.read_text()) if STATE_FILE.exists() else {}
    failed = 0
    for url in feeds:
        s = state.setdefault(url, {})
        if s.get("gone"):
            continue
        try:
            failed += not check(url, s)
            s["fails"] = 0
        except (requests.RequestException, RuntimeError) as exc:
            failed += 1
            s["fails"] = s.get("fails", 0) + 1
            print(f"{url}: error {s['fails']} in a row: {exc}", file=sys.stderr)
            if s["fails"] == FAIL_ALERT or s.get("gone"):
                send(f"⚠️ Feed failing: <{url}>\n{escape(str(exc))[:300]}")
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2))
    tmp.replace(STATE_FILE)  # atomic, so a crash never leaves half a state file
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
