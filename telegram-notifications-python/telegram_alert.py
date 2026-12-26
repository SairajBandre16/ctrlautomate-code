import html
import os
import sys
import time
import traceback
from contextlib import contextmanager
from pathlib import Path

import requests

API_URL = f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}"
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
MAX_LENGTH = 4096  # Telegram's limit for one message


def _call(method: str, retries: int = 3, **kwargs) -> dict:
    for attempt in range(retries):
        response = requests.post(f"{API_URL}/{method}", timeout=30, **kwargs)
        data = response.json()
        if data.get("ok"):
            return data["result"]
        retry_after = data.get("parameters", {}).get("retry_after")
        if response.status_code == 429 and retry_after and attempt < retries - 1:
            time.sleep(retry_after)
            continue
        raise RuntimeError(f"Telegram {method} failed: {data.get('description')}")
    raise RuntimeError(f"Telegram {method} failed after {retries} attempts")


def send_message(text: str, silent: bool = False) -> dict:
    """Send an HTML-formatted message. Escape any untrusted text with html.escape()."""
    if len(text) > MAX_LENGTH:
        text = text[: MAX_LENGTH - 20] + "\n...(truncated)"
    return _call(
        "sendMessage",
        json={
            "chat_id": CHAT_ID,
            "text": text,
            "parse_mode": "HTML",
            "disable_notification": silent,
            "link_preview_options": {"is_disabled": True},
        },
    )


def send_file(path: str | Path, caption: str = "") -> dict:
    """Upload a file (up to 50 MB) as a document."""
    path = Path(path)
    with path.open("rb") as f:
        return _call(
            "sendDocument",
            data={"chat_id": CHAT_ID, "caption": caption},
            files={"document": (path.name, f)},
        )


@contextmanager
def alert_on_failure(job_name: str):
    """Send a Telegram message with the traceback if the block raises."""
    try:
        yield
    except Exception:
        tb = html.escape(traceback.format_exc()[-3000:])
        send_message(f"❌ <b>{html.escape(job_name)} failed</b>\n<pre>{tb}</pre>")
        raise


if __name__ == "__main__":
    message = " ".join(sys.argv[1:]) or "Hello from Python 👋"
    send_message(html.escape(message))
    print("Sent.")
