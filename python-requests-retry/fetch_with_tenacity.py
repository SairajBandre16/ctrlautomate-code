import logging

import requests
from tenacity import (
    before_sleep_log,
    retry,
    retry_if_exception,
    stop_after_attempt,
    stop_after_delay,
    wait_exponential_jitter,
)

log = logging.getLogger("fetch")
RETRY_STATUSES = {429, 500, 502, 503, 504}
backoff = wait_exponential_jitter(multiplier=1, max=30, jitter=1)


def is_retryable(exc: BaseException) -> bool:
    """Retry network problems and temporary server errors, never 4xx mistakes."""
    if isinstance(exc, (requests.ConnectionError, requests.Timeout)):
        return True
    if isinstance(exc, requests.HTTPError) and exc.response is not None:
        return exc.response.status_code in RETRY_STATUSES
    return False


def wait_retry_after(retry_state) -> float:
    """Use the server's Retry-After (in seconds) when it sends one, else exponential backoff."""
    exc = retry_state.outcome.exception()
    if isinstance(exc, requests.HTTPError) and exc.response is not None:
        header = exc.response.headers.get("Retry-After", "")
        if header.strip().isdigit():
            return min(int(header), 60)
    return backoff(retry_state)


@retry(
    retry=retry_if_exception(is_retryable),
    wait=wait_retry_after,
    stop=stop_after_attempt(5) | stop_after_delay(120),
    before_sleep=before_sleep_log(log, logging.WARNING),
    reraise=True,
)
def get_json(url: str) -> dict:
    response = requests.get(url, timeout=(5, 30))
    response.raise_for_status()
    return response.json()
