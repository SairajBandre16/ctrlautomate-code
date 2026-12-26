"""Send Discord webhook alerts from Python scripts. Needs requests.

Set DISCORD_WEBHOOK_URL in the environment (or a .env file). Without it,
messages are printed to stderr instead, so scripts still run on a laptop.
"""
import json
import os
import sys
import time
import traceback
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import requests

MAX_CONTENT = 2000
COLORS = {"info": 0x3498DB, "ok": 0x2ECC71, "warn": 0xF1C40F, "error": 0xE74C3C}
SUPPRESS_NOTIFICATIONS = 1 << 12
NO_PINGS = {"parse": []}  # never ping @everyone, roles or users by accident


class DiscordError(Exception):
    pass


def _url() -> str:
    return os.getenv("DISCORD_WEBHOOK_URL", "")


def _request(method: str, url: str, payload: dict | None = None, files: list[Path] | None = None,
             params: dict | None = None, retries: int = 3) -> requests.Response:
    for attempt in range(retries + 1):
        try:
            if files:  # multipart: JSON goes in payload_json, files in files[0], files[1], ...
                handles = [p.open("rb") for p in files]
                try:
                    parts = {f"files[{i}]": (p.name, h) for i, (p, h) in enumerate(zip(files, handles))}
                    r = requests.request(method, url, params=params, timeout=(5, 30),
                                         data={"payload_json": json.dumps(payload)}, files=parts)
                finally:
                    for h in handles:
                        h.close()
            else:
                r = requests.request(method, url, params=params, json=payload, timeout=(5, 30))
        except requests.ConnectionError as exc:  # never reached Discord, safe to retry
            if attempt == retries:
                raise DiscordError(f"cannot reach Discord: {type(exc).__name__}") from None
            time.sleep(2 ** attempt)
            continue
        except requests.RequestException as exc:  # read timeout: Discord may have posted it already
            raise DiscordError(f"no answer from Discord: {type(exc).__name__}") from None
        if r.status_code == 429 and attempt < retries:
            try:
                wait = float(r.json()["retry_after"])  # the body has decimals, the header rounds up
            except (ValueError, KeyError):
                wait = float(r.headers.get("Retry-After", 5))
            if wait > 60:
                raise DiscordError(f"rate limited for {wait:.0f} s, giving up")
            time.sleep(wait)
            continue
        if r.status_code >= 500 and attempt < retries:
            time.sleep(2 ** attempt)
            continue
        if r.status_code >= 400:
            # Build the error ourselves: requests' own messages contain the URL, and the URL is the secret
            try:
                body = r.json()
            except ValueError:
                body = {}
            details = json.dumps(body["errors"])[:300] if "errors" in body else ""
            raise DiscordError(f"{r.status_code} {body.get('code', '')} {body.get('message', r.reason)} {details}".strip())
        return r
    raise AssertionError("unreachable")


def split_content(text: str, limit: int = MAX_CONTENT) -> list[str]:
    """Split text into chunks of at most `limit` characters, at line breaks where possible."""
    chunks = []
    while len(text) > limit:
        cut = text.rfind("\n", 0, limit)
        if cut <= 0:
            cut = limit
        chunks.append(text[:cut])
        text = text[cut:].lstrip("\n")
    return chunks + [text] if text else chunks


def _clip(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1] + "…"


def embed(title: str, description: str = "", level: str = "info", fields: dict | None = None,
          link: str | None = None, footer: str | None = None) -> dict:
    """An embed dict that stays inside Discord's limits."""
    e = {"title": _clip(title, 256), "color": COLORS.get(level, COLORS["info"]),
         "timestamp": datetime.now(timezone.utc).isoformat()}
    if description:
        e["description"] = _clip(description, 4096)
    if fields:
        e["fields"] = [{"name": _clip(str(k), 256), "value": _clip(str(v), 1024), "inline": len(str(v)) < 40}
                       for k, v in list(fields.items())[:25]]
    if link:
        e["url"] = link
    if footer:
        e["footer"] = {"text": _clip(footer, 2048)}
    return e


def send(content: str = "", embeds: list[dict] | None = None, files: list[str | Path] | None = None,
         username: str | None = None, silent: bool = False, wait: bool = True) -> dict | None:
    """Post a message. Returns the message (with its id) when wait=True and a URL is set."""
    url = _url()
    if not url:
        print(f"[discord] {content} {json.dumps(embeds) if embeds else ''}".rstrip(), file=sys.stderr)
        return None
    chunks = split_content(content) or [""]
    message = None
    for i, chunk in enumerate(chunks):
        last = i == len(chunks) - 1
        payload = {"content": chunk, "allowed_mentions": NO_PINGS}
        if last and embeds:
            payload["embeds"] = embeds[:10]
        if username:
            payload["username"] = username
        if silent:
            payload["flags"] = SUPPRESS_NOTIFICATIONS
        r = _request("POST", url, payload, [Path(f) for f in files or []] if last else None,
                     params={"wait": "true"} if wait else None)
        message = r.json() if wait else None
    return message


def edit(message_id: str, content: str | None = None, embeds: list[dict] | None = None) -> dict | None:
    url = _url()
    if not url:
        return None
    payload = {"allowed_mentions": NO_PINGS}
    if content is not None:
        payload["content"] = _clip(content, MAX_CONTENT)
    if embeds is not None:
        payload["embeds"] = embeds[:10]
    return _request("PATCH", f"{url}/messages/{message_id}", payload).json()


def delete(message_id: str) -> None:
    if _url():
        _request("DELETE", f"{_url()}/messages/{message_id}")


@contextmanager
def alert_on_failure(job: str):
    """Send an error embed if the block raises, then re-raise the original exception."""
    started = time.monotonic()
    try:
        yield
    except Exception as exc:
        tb = "".join(traceback.format_exception(exc))[-3500:]
        fields = {"Error": f"{type(exc).__name__}: {exc}", "Ran for": f"{time.monotonic() - started:.1f} s"}
        try:
            send(embeds=[embed(f"❌ {job} failed", f"```\n{tb}\n```", "error", fields)])
        except DiscordError as send_error:
            print(f"[discord] alert not sent: {send_error}", file=sys.stderr)
        raise
