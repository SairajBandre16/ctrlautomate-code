"""Watch a log file and send new errors to a Discord webhook, grouped and rate limited.

    python log_alert.py /var/log/myapp/app.log              # follow forever (systemd, Docker)
    python log_alert.py /var/log/myapp/app.log --once       # new lines since the last run (cron)

Set DISCORD_WEBHOOK_URL, or the alerts are printed. Standard library only, Python 3.10+.
"""
import argparse
import json
import os
import re
import signal
import sys
import time
import urllib.request

from logtail import LogTail

RECORD_START = r"^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}"  # "2026-11-25 10:00:01": a new log record starts


def send(text):
    url = os.environ.get("DISCORD_WEBHOOK_URL")
    if not url:
        print(text, flush=True)
        return True
    body = json.dumps({"content": text[:1990], "allowed_mentions": {"parse": []}}).encode()
    req = urllib.request.Request(url, body, {"Content-Type": "application/json", "User-Agent": "log_alert/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=10):
            return True
    except OSError as e:  # URLError, HTTPError and timeouts; the message never contains the URL's token
        print(f"alert not sent: {getattr(e, 'code', '')} {getattr(e, 'reason', e)}", file=sys.stderr)
        return False


class Alerter:
    def __init__(self, name, pattern, window, max_records):
        self.name, self.pattern = name, re.compile(pattern)
        self.window, self.max_records = window, max_records
        self.record = []      # lines of the log record being read (a traceback has many)
        self.matches = []     # matching records waiting to be sent
        self.total = 0        # matching records in this batch, including the ones not kept
        self.first = None     # when the batch started
        self.last_sent = 0.0

    def line(self, text):
        if self.record and re.match(RECORD_START, text):
            self.end_record()
        self.record.append(text)

    def end_record(self):
        if self.record and self.pattern.search("\n".join(self.record)):
            self.total += 1
            if len(self.matches) < self.max_records:
                self.matches.append("\n".join(self.record)[:600])
            self.first = self.first or time.monotonic()
        self.record = []

    def due(self):
        now = time.monotonic()
        return self.first is not None and now - self.first >= self.window and now - self.last_sent >= self.window

    def flush(self):
        if not self.total:
            return True
        more = f"\n... and {self.total - len(self.matches)} more" if self.total > len(self.matches) else ""
        text = f"**{self.total} error(s) in {self.name}**\n```\n" + "\n".join(self.matches)[:1700] + f"\n```{more}"
        if not send(text):
            return False  # keep the batch, try again on the next check
        self.matches, self.total, self.first, self.last_sent = [], 0, None, time.monotonic()
        return True


def main():
    p = argparse.ArgumentParser(description="Send new errors from a log file to Discord.")
    p.add_argument("log")
    p.add_argument("--pattern", default=r"\b(ERROR|CRITICAL|FATAL)\b|^Traceback", help="regex for a bad record")
    p.add_argument("--state", help="position file (default: <log name>.pos next to this script)")
    p.add_argument("--once", action="store_true", help="read new lines, alert, exit (for cron)")
    p.add_argument("--window", type=float, default=60, help="seconds to collect errors into one alert")
    p.add_argument("--max-records", type=int, default=5, help="records quoted per alert")
    args = p.parse_args()
    state = args.state or os.path.join(os.path.dirname(os.path.abspath(__file__)), os.path.basename(args.log) + ".pos")
    tail = LogTail(args.log, state=state)
    alert = Alerter(os.path.basename(args.log), args.pattern, args.window, args.max_records)

    if args.once:
        for text in tail.read_new():
            alert.line(text)
        alert.end_record()
        if not alert.flush():
            return 1  # position not saved: the next run sees the same lines and tries again
        tail.save()
        return 0

    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))  # so the finally blocks run on `kill` and systemd stop
    try:
        for text in tail.follow(heartbeat=True):
            if text is None:  # idle: the record in progress is complete, send if the window is over
                alert.end_record()
                if alert.due():
                    alert.flush()
            else:
                alert.line(text)
                if alert.due():  # a busy log is never idle: check here too
                    alert.flush()
    except KeyboardInterrupt:
        pass
    finally:
        alert.end_record()
        alert.flush()  # don't lose a batch on shutdown
    return 0


if __name__ == "__main__":
    sys.exit(main())
