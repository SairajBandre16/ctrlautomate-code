"""send_test.py: send signed (and badly signed) GitHub-style webhooks to the receiver."""
import hashlib
import hmac
import json
import os
import sys
import uuid

import requests

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000/webhooks/github"
SECRET = os.environ["WEBHOOK_SECRET"]

payload = {"ref": "refs/heads/main", "pusher": {"name": "octocat"},
           "commits": [{"id": "a1b2c3", "message": "Fix café menu"}]}
body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode()


def sign(data: bytes, secret: str = SECRET) -> str:
    return "sha256=" + hmac.new(secret.encode(), data, hashlib.sha256).hexdigest()


def send(name: str, data: bytes, signature: str | None, delivery: str) -> None:
    headers = {"Content-Type": "application/json", "X-GitHub-Event": "push",
               "X-GitHub-Delivery": delivery}
    if signature is not None:
        headers["X-Hub-Signature-256"] = signature
    r = requests.post(URL, data=data, headers=headers, timeout=(5, 10))
    print(f"{name:22} {r.status_code} {r.text.strip()[:60]}")


first = str(uuid.uuid4())
send("good", body, sign(body), first)
send("same delivery again", body, sign(body), first)
send("no signature", body, None, str(uuid.uuid4()))
send("wrong secret", body, sign(body, "not-the-secret"), str(uuid.uuid4()))
send("body changed", body.replace(b"main", b"prod"), sign(body), str(uuid.uuid4()))
send("SHA-1 style header", body, "sha1=" + hmac.new(SECRET.encode(), body, "sha1").hexdigest(),
     str(uuid.uuid4()))
send("uppercase hex", body, sign(body).upper().replace("SHA256=", "sha256="), str(uuid.uuid4()))
send("non-ASCII signature", body, "sha256=caf\xe9", str(uuid.uuid4()))
