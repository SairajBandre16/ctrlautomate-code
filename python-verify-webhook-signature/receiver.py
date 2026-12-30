"""receiver.py: a GitHub webhook endpoint that verifies, de-duplicates and queues.

Run: WEBHOOK_SECRET=... flask --app receiver run --port 8000
The slow work happens later in process_inbox.py, so GitHub gets its 2xx fast.
"""
import os
import sqlite3
import time

from flask import Flask, request

from webhook_verify import BadSignature, verify_github

SECRET = os.environ["WEBHOOK_SECRET"]  # fail at start-up, not on the first request
DB = os.environ.get("INBOX_DB", "inbox.db")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024  # GitHub caps payloads at 25 MB


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB, timeout=10)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS inbox (delivery TEXT PRIMARY KEY, event TEXT,"
        " body BLOB, received REAL, done INTEGER DEFAULT 0)"
    )
    return conn


@app.post("/webhooks/github")
def github_webhook():
    body = request.get_data()  # raw bytes: read before touching .json or .form
    try:
        verify_github(body, request.headers.get("X-Hub-Signature-256"), SECRET)
    except BadSignature as exc:
        app.logger.warning("rejected webhook: %s", exc)
        return {"ok": False, "error": "bad signature"}, 401

    delivery = request.headers.get("X-GitHub-Delivery")
    event = request.headers.get("X-GitHub-Event", "")
    if not delivery:
        return {"ok": False, "error": "no X-GitHub-Delivery header"}, 400
    if event == "ping":  # sent once when the webhook is created
        return {"ok": True, "pong": True}

    conn = db()
    try:
        with conn:  # commits on success
            cur = conn.execute(
                "INSERT OR IGNORE INTO inbox (delivery, event, body, received)"
                " VALUES (?, ?, ?, ?)",
                (delivery, event, body, time.time()),
            )
    finally:
        conn.close()
    duplicate = cur.rowcount == 0  # same X-GitHub-Delivery seen before
    return {"ok": True, "duplicate": duplicate}, 200 if duplicate else 202
