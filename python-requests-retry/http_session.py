"""A requests session that retries failed requests with backoff."""
import requests
from requests.adapters import HTTPAdapter
from urllib3.util import Retry

DEFAULT_TIMEOUT = (5, 30)  # seconds to connect, seconds to wait for data


class TimeoutHTTPAdapter(HTTPAdapter):
    """HTTPAdapter that uses a default timeout when the caller doesn't pass one."""

    def __init__(self, *args, timeout=DEFAULT_TIMEOUT, **kwargs):
        self.timeout = timeout
        super().__init__(*args, **kwargs)

    def send(self, request, **kwargs):
        if kwargs.get("timeout") is None:
            kwargs["timeout"] = self.timeout
        return super().send(request, **kwargs)


def make_session(
    retries: int = 5,
    backoff_factor: float = 1.0,
    status_forcelist: tuple[int, ...] = (429, 500, 502, 503, 504),
    allowed_methods: frozenset[str] | None = Retry.DEFAULT_ALLOWED_METHODS,
    timeout: float | tuple[float, float] = DEFAULT_TIMEOUT,
    max_wait: int = 60,
) -> requests.Session:
    """Return a Session that retries connection errors and the given status codes."""
    retry = Retry(
        total=retries,
        backoff_factor=backoff_factor,
        backoff_jitter=0.5,           # spread out clients that failed at the same moment
        backoff_max=max_wait,
        status_forcelist=status_forcelist,
        allowed_methods=allowed_methods,
        respect_retry_after_header=True,
        retry_after_max=max_wait,     # never sleep longer than this, whatever the server says
        raise_on_status=False,        # return the last response instead of raising RetryError
    )
    adapter = TimeoutHTTPAdapter(max_retries=retry, timeout=timeout)
    session = requests.Session()
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers["User-Agent"] = "ctrl-automate-example/1.0"
    return session
