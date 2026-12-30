"""webhook_verify.py: check webhook signatures before you trust the body.

Three common schemes: GitHub (X-Hub-Signature-256), Stripe (Stripe-Signature)
and Standard Webhooks (webhook-id, webhook-timestamp, webhook-signature).
Standard library only, Python 3.10+. Always pass the raw body bytes.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import time


class BadSignature(Exception):
    """The request is not from the sender you think, or was changed."""


def _hmac_sha256(key: bytes, msg: bytes) -> bytes:
    return hmac.new(key, msg, hashlib.sha256).digest()


def _same(expected: str, received: str) -> bool:
    # compare_digest() raises TypeError on non-ASCII str, and a header can hold
    # any byte, so compare bytes instead (a bad header is then just a mismatch)
    return hmac.compare_digest(expected.encode(), received.encode("utf-8", "replace"))


def _check_age(timestamp: str, tolerance: int, now: float | None) -> int:
    try:
        ts = int(timestamp)
    except ValueError:
        raise BadSignature(f"timestamp is not an integer: {timestamp!r}") from None
    age = (time.time() if now is None else now) - ts
    if age > tolerance:
        raise BadSignature(f"timestamp is {age:.0f}s old, limit is {tolerance}s")
    if age < -tolerance:  # sender clock far ahead, or a forged far-future replay window
        raise BadSignature(f"timestamp is {-age:.0f}s in the future")
    return ts


def verify_github(body: bytes, header: str | None, secret: str) -> None:
    """X-Hub-Signature-256: 'sha256=' + hex HMAC-SHA256 of the body."""
    if not header or not header.startswith("sha256="):
        raise BadSignature("missing or malformed X-Hub-Signature-256 header")
    expected = _hmac_sha256(secret.encode(), body).hex()
    if not _same(expected, header.removeprefix("sha256=").lower()):
        raise BadSignature("signature does not match the body")


def verify_stripe(
    body: bytes, header: str | None, secret: str, tolerance: int = 300, now: float | None = None
) -> None:
    """Stripe-Signature: 't=<unix>,v1=<hex>[,v1=<hex>...]', signs '<t>.<body>'.

    The whole secret string, 'whsec_' included, is the HMAC key.
    """
    if not header:
        raise BadSignature("missing Stripe-Signature header")
    parts = [item.split("=", 1) for item in header.split(",")]
    stamps = [v for k, v in parts if k == "t"]
    sigs = [v for k, v in parts if k == "v1"]
    if len(stamps) != 1 or not sigs:
        raise BadSignature("Stripe-Signature needs one t= and at least one v1=")
    ts = _check_age(stamps[0], tolerance, now)
    expected = _hmac_sha256(secret.encode(), f"{ts}.".encode() + body).hex()
    if not any(_same(expected, s) for s in sigs):
        raise BadSignature("signature does not match the body")


def verify_standard(
    body: bytes,
    headers: dict[str, str],
    secret: str,
    tolerance: int = 300,
    now: float | None = None,
) -> str:
    """Standard Webhooks: signs '<id>.<timestamp>.<body>' with the base64 key after 'whsec_'.

    Returns the webhook-id, which you should use to drop duplicates.
    """
    h = {k.lower(): v for k, v in headers.items()}
    msg_id = h.get("webhook-id")
    stamp = h.get("webhook-timestamp")
    sig_header = h.get("webhook-signature")
    if not (msg_id and stamp and sig_header):
        raise BadSignature("missing webhook-id, webhook-timestamp or webhook-signature")
    ts = _check_age(stamp, tolerance, now)
    key = base64.b64decode(secret.removeprefix("whsec_"))
    mac = _hmac_sha256(key, f"{msg_id}.{ts}.".encode() + body)
    expected = "v1," + base64.b64encode(mac).decode()
    # Space separated list: during a secret rotation the sender signs with both keys
    if not any(_same(expected, s) for s in sig_header.split()):
        raise BadSignature("signature does not match the body")
    return msg_id
