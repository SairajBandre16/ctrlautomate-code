"""A cached requests session for scripts that call the same APIs again and again.

requests-cache 1.3+, Python 3.10+. Responses live in one SQLite file in your user
cache folder, so cron and the terminal share it no matter the working directory.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from datetime import timedelta, timezone
from email.utils import parsedate_to_datetime

from requests.adapters import HTTPAdapter
from requests_cache import CachedSession
from requests_cache.policy.settings import DEFAULT_IGNORED_PARAMS
from urllib3.util import Retry

# requests-cache logs a full traceback when it serves a stale response; describe() is enough
logging.getLogger("requests_cache").setLevel(logging.ERROR)


class SafeHeadersAdapter(HTTPAdapter):
    """Drop Expires headers that requests-cache 1.3.3 cannot parse (it would raise)."""

    def build_response(self, req, resp):
        response = super().build_response(req, resp)
        expires = response.headers.get("Expires")
        if expires:
            try:
                parsedate_to_datetime(expires).astimezone(timezone.utc)
            except (TypeError, ValueError, OverflowError):
                del response.headers["Expires"]  # "garbage", year 9999 with a minus offset
        return response


def make_session(
    name: str = "api_cache",
    *,
    expire_after: timedelta | int = timedelta(hours=1),
    urls_expire_after: dict[str, timedelta | int] | None = None,
    secret_params: Iterable[str] = (),
    stale_if_error: timedelta | bool = timedelta(days=1),
    retries: int = 3,
    keep_for: timedelta = timedelta(days=7),
) -> CachedSession:
    """Return a CachedSession with sane defaults.

    expire_after: how long a response is fresh when the server sends no Cache-Control
    urls_expire_after: per-URL overrides, for example {"api.example.com/rates": 300}
    secret_params: extra header or query names that hold tokens, kept out of the file
    stale_if_error: how old a cached response may be when the API is down
    keep_for: delete cached responses older than this when the session is created
    """
    session = CachedSession(
        name,
        use_cache_dir=True,  # ~/.cache/<name>.sqlite on Linux
        expire_after=expire_after,
        urls_expire_after=urls_expire_after or {},
        cache_control=True,  # respect max-age, no-store and ETags sent by the server
        stale_if_error=stale_if_error,
        ignored_parameters=[*DEFAULT_IGNORED_PARAMS, *secret_params],
        allowable_codes=(200,),
        allowable_methods=("GET", "HEAD"),
    )
    retry = Retry(
        total=retries,
        backoff_factor=1,
        status_forcelist=(429, 500, 502, 503, 504),
        raise_on_status=False,  # give the response back, stale_if_error decides
    )
    adapter = SafeHeadersAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    # Expired rows stay for revalidation and stale_if_error; drop the really old ones
    session.cache.delete(older_than=keep_for)
    return session


def describe(response) -> str:
    """Short label for logs: where did this response come from?"""
    if not getattr(response, "from_cache", False):
        return "network"
    if response.is_expired:
        return "stale cache (API failed)"
    if getattr(response, "revalidated", False):
        return "cache, revalidated (304)"
    return "cache"
