"""Client-side rate limiting for requests: thread-safe, per host, obeys 429 and Retry-After.

    from rate_limiter import RateLimitedSession
    s = RateLimitedSession(rate=5, per=1.0)   # at most 5 requests per second per host
    r = s.get("https://api.example.com/items/1", timeout=10)

Python 3.10+, needs requests.
"""
import email.utils
import logging
import threading
import time
from urllib.parse import urlsplit

import requests

log = logging.getLogger("rate_limiter")


class RateLimiter:
    """At most `rate` calls per `per` seconds, spaced evenly, safe to share between threads.

    burst=1 spaces every call; a bigger burst lets that many go at once after a quiet spell
    (a token bucket). Keep burst=1 unless you know the server allows bursts.
    """

    def __init__(self, rate: float, per: float = 1.0, burst: int = 1):
        if rate <= 0 or per <= 0 or burst < 1:
            raise ValueError("rate and per must be > 0, burst >= 1")
        self.interval = per / rate
        self.slack = (burst - 1) * self.interval  # how far ahead of schedule a burst may run
        self._next = time.monotonic()  # earliest start time of the next call
        self._paused_until = 0.0
        self._pauses = 0  # bumped by pause() so sleeping callers queue again
        self._lock = threading.Lock()

    def acquire(self) -> float:
        """Block until this call may start. Returns the seconds waited."""
        start = time.monotonic()
        while True:
            with self._lock:  # reserve a slot under the lock, sleep outside it
                now = time.monotonic()
                slot = max(now, self._next - self.slack, self._paused_until)
                self._next = max(self._next, slot) + self.interval
                pauses = self._pauses
            time.sleep(max(0.0, slot - time.monotonic()))
            if self._pauses == pauses:
                return time.monotonic() - start
            # a 429 paused everyone while we slept: queue again, or all sleepers fire at once

    def pause(self, seconds: float) -> None:
        """Stop every caller for `seconds`, e.g. after a 429."""
        with self._lock:
            until = time.monotonic() + seconds
            if until > self._paused_until:
                self._paused_until = until
                self._next = until  # sleepers re-queue after the pause, one interval apart
                self._pauses += 1


def retry_after_seconds(value: str | None) -> float | None:
    """Retry-After is either seconds ("120") or an HTTP date. None if missing or unparseable."""
    if not value:
        return None
    if value.strip().isdigit():
        return float(value)
    try:
        when = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    return max(0.0, when.timestamp() - time.time())


class RateLimitedSession(requests.Session):
    """A requests.Session with one RateLimiter per host and automatic waits on 429/503."""

    def __init__(self, rate: float, per: float = 1.0, burst: int = 1, max_retries: int = 5,
                 max_wait: float = 300.0, statuses: tuple[int, ...] = (429, 503)):
        super().__init__()
        self.rate, self.per, self.burst = rate, per, burst
        self.max_retries, self.max_wait, self.statuses = max_retries, max_wait, statuses
        self._limiters: dict[str, RateLimiter] = {}
        self._guard = threading.Lock()

    def limiter_for(self, url: str) -> RateLimiter:
        host = urlsplit(url).netloc.lower()
        with self._guard:
            if host not in self._limiters:
                self._limiters[host] = RateLimiter(self.rate, self.per, self.burst)
            return self._limiters[host]

    def send(self, request, **kwargs):  # every request, redirect and retry goes through here
        limiter = self.limiter_for(request.url)
        for attempt in range(self.max_retries + 1):
            limiter.acquire()
            r = super().send(request, **kwargs)
            self._slow_down_if_exhausted(limiter, r)
            if r.status_code not in self.statuses or attempt == self.max_retries:
                return r
            wait = retry_after_seconds(r.headers.get("Retry-After"))
            if wait is None:
                wait = min(2 ** attempt, 60)  # no hint: back off 1, 2, 4... seconds
            if wait > self.max_wait:
                log.error("%s asks us to wait %.0fs, more than max_wait", request.url, wait)
                return r
            log.warning("HTTP %s from %s, all threads pause %.1fs (attempt %d)",
                        r.status_code, urlsplit(request.url).netloc, wait, attempt + 1)
            limiter.pause(wait)
            r.close()  # free the connection before retrying
        return r

    def _slow_down_if_exhausted(self, limiter: RateLimiter, r: requests.Response) -> None:
        """Many APIs send X-RateLimit-Remaining/Reset. Remaining 0 means wait for the reset."""
        remaining = r.headers.get("X-RateLimit-Remaining")
        reset = r.headers.get("X-RateLimit-Reset")
        if remaining != "0" or not reset or not reset.isdigit() or r.status_code in self.statuses:
            return
        reset_s = float(reset)
        wait = reset_s - time.time() if reset_s > 1e9 else reset_s  # epoch time or seconds
        if 0 < wait <= self.max_wait:
            log.info("rate limit budget used up, waiting %.1fs for the reset", wait)
            limiter.pause(wait)
