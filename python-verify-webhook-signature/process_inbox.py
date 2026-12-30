"""process_inbox.py: handle queued webhooks. Run it from cron or a loop."""
import json
import os
import sqlite3

DB = os.environ.get("INBOX_DB", "inbox.db")


def handle(event: str, payload: dict) -> None:
    if event == "push":
        commits = payload.get("commits", [])
        print(f"push to {payload['ref']}: {len(commits)} commit(s) by {payload['pusher']['name']}")
    else:
        print(f"{event}: ignored")


def main() -> None:
    conn = sqlite3.connect(DB, timeout=10)
    rows = conn.execute(
        "SELECT delivery, event, body FROM inbox WHERE done = 0 ORDER BY received"
    ).fetchall()
    for delivery, event, body in rows:
        try:
            handle(event, json.loads(body))
        except Exception as exc:  # keep the row for the next run
            print(f"{delivery}: failed, will retry: {exc!r}")
            continue
        with conn:
            conn.execute("UPDATE inbox SET done = 1 WHERE delivery = ?", (delivery,))
    conn.close()


if __name__ == "__main__":
    main()
