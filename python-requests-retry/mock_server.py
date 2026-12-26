"""Local test server that fails on purpose. Run: python mock_server.py"""
import time
from collections import Counter
from email.utils import formatdate
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

hits = Counter()
START = time.monotonic()


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body=b"{\"ok\": true}", headers=None):
        self.send_response(status)
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def handle_any(self):
        url = urlparse(self.path)
        query = parse_qs(url.query)
        hits[self.path] += 1
        n = hits[self.path]
        print(f"{time.monotonic() - START:6.2f}s {self.command} {self.path} (hit {n})", flush=True)

        if url.path == "/flaky":  # fail the first N requests, then succeed
            fails = int(query.get("fail", ["2"])[0])
            return self.reply(503 if n <= fails else 200)
        if url.path == "/down":
            return self.reply(500)
        if url.path == "/rate":   # 429 once, with a Retry-After header
            seconds = query.get("after", ["2"])[0]
            return self.reply(429, headers={"Retry-After": seconds}) if n == 1 else self.reply(200)
        if url.path == "/rate-date":
            when = formatdate(time.time() + 3, usegmt=True)
            return self.reply(429, headers={"Retry-After": when}) if n == 1 else self.reply(200)
        if url.path == "/rate-noheader":
            return self.reply(429) if n == 1 else self.reply(200)
        if url.path == "/slow":
            time.sleep(float(query.get("s", ["5"])[0]))
            return self.reply(200)
        return self.reply(404)

    do_GET = do_POST = handle_any

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
