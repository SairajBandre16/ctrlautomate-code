"""Fetch every page from a paginated JSON API with requests.

Four styles: page numbers, offset/limit, cursor tokens and Link headers.
Each function is a generator that yields one page (a list of items).
"""
from __future__ import annotations

import logging
from collections.abc import Callable, Iterable, Iterator
from typing import Any
from urllib.parse import urljoin

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

log = logging.getLogger("paginate")
Page = list[dict[str, Any]]


class PaginationError(RuntimeError):
    pass


def make_session(token: str | None = None) -> requests.Session:
    """Session that retries 429 and 5xx with backoff and honours Retry-After."""
    retry = Retry(
        total=5,
        backoff_factor=1,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
        respect_retry_after_header=True,
    )
    s = requests.Session()
    s.mount("https://", HTTPAdapter(max_retries=retry))
    s.mount("http://", HTTPAdapter(max_retries=retry))
    s.headers["User-Agent"] = "paginate-example/1.0"
    if token:
        s.headers["Authorization"] = f"Bearer {token}"
    return s


def _get(session: requests.Session, url: str, params: dict | None, timeout: float):
    r = session.get(url, params=params, timeout=timeout)
    r.raise_for_status()
    return r


def _items(data: Any, key: str | None) -> Page:
    items = data if key is None else data.get(key)
    if not isinstance(items, list):
        raise PaginationError(f"expected a list at {key!r}, got {type(items).__name__}")
    return items


def by_page_number(session, url, params=None, *, items_key="items", page_param="page",
                   id_key="id", start=1, max_pages=1000, timeout=30.0) -> Iterator[Page]:
    """?page=1, 2, 3 ... until a page comes back empty."""
    params = dict(params or {})
    prev_ids = set()
    for page in range(start, start + max_pages):
        data = _get(session, url, {**params, page_param: page}, timeout).json()
        items = _items(data, items_key)
        if not items:
            return
        ids = {repr(i.get(id_key)) for i in items if isinstance(i, dict)}
        if page > start and ids and ids == prev_ids:
            raise PaginationError(f"page {page} repeats page {page - 1}; does the API clamp pages?")
        prev_ids = ids
        yield items
    raise PaginationError(f"stopped after max_pages={max_pages}")


def by_offset(session, url, params=None, *, items_key="items", offset_param="offset",
              max_pages=1000, timeout=30.0) -> Iterator[Page]:
    """?offset=0, 100, 200 ... using the real page length, not the requested one."""
    params = dict(params or {})
    offset = 0
    for _ in range(max_pages):
        data = _get(session, url, {**params, offset_param: offset}, timeout).json()
        items = _items(data, items_key)
        if not items:
            return
        yield items
        offset += len(items)
    raise PaginationError(f"stopped after max_pages={max_pages}")


def by_cursor(session, url, params=None, *, items_key="items",
              next_cursor: Callable[[dict], str | None] = lambda d: d.get("next_cursor"),
              cursor_param="cursor", cursor=None, max_pages=1000, timeout=30.0) -> Iterator[Page]:
    """Send back the token from each response until there is none."""
    params = dict(params or {})
    seen: set[str] = set()
    for _ in range(max_pages):
        query = {**params, cursor_param: cursor} if cursor else params
        data = _get(session, url, query, timeout).json()
        items = _items(data, items_key)
        cursor = next_cursor(data)  # read it before yielding, so callers can save it
        yield items
        if not cursor:
            return
        if cursor in seen:
            raise PaginationError(f"cursor {cursor[:20]}... came back twice")
        seen.add(cursor)
    raise PaginationError(f"stopped after max_pages={max_pages}")


def by_link_header(session, url, params=None, *, items_key=None,
                   max_pages=1000, timeout=30.0) -> Iterator[Page]:
    """Follow rel="next" in the Link header (GitHub, GitLab and others)."""
    next_url: str | None = url
    query = dict(params or {})  # only for the first request: next URLs carry their own
    seen: set[str] = set()
    for _ in range(max_pages):
        r = _get(session, next_url, query, timeout)
        query = None
        yield _items(r.json(), items_key)
        link = r.links.get("next", {}).get("url")
        if not link:
            return
        next_url = urljoin(r.url, link)  # Link URLs may be relative
        if next_url in seen:
            raise PaginationError(f"next link repeats: {next_url}")
        seen.add(next_url)
    raise PaginationError(f"stopped after max_pages={max_pages}")


def unique_items(pages: Iterable[Page], key: str = "id") -> Iterator[dict]:
    """Flatten pages and drop items already seen (offset paging under writes)."""
    seen = set()
    for page in pages:
        for item in page:
            k = item.get(key)
            if k in seen:
                log.warning("duplicate %s=%r skipped", key, k)
                continue
            seen.add(k)
            yield item
