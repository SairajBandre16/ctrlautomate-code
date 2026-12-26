"""Crawl a website and report broken links, missing images and dead #anchors.

Usage: python link_checker.py https://example.com/ [--max-pages 500] [--no-external] [--json report.json]
Exit code: 0 when nothing is broken, 1 when something is (warnings don't count).
"""
import argparse
import json
import re
import sys
import threading
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import unquote, urldefrag, urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

USER_AGENT = "link-checker/1.0 (+https://example.com/contact)"  # say who you are
TIMEOUT = (5, 15)  # (connect, read) seconds
WARN_CODES = {401, 403, 429, 999}  # "I won't tell a bot", not "this page is gone"
SOURCES = [("a", "href"), ("img", "src"), ("script", "src"), ("source", "src"), ("iframe", "src")]
LINK_RELS = {"stylesheet", "icon", "apple-touch-icon", "manifest"}

session = requests.Session()
session.headers["User-Agent"] = USER_AGENT
host_limits = defaultdict(lambda: threading.Semaphore(2))  # at most 2 requests at once per host


def check_url(url: str) -> tuple[str, str]:
    """Return (verdict, detail) for one URL: verdict is ok, warn or broken."""
    with host_limits[urlsplit(url).netloc]:
        try:
            # session.head() does not follow redirects; request("HEAD") does
            r = session.request("HEAD", url, timeout=TIMEOUT, allow_redirects=True)
            if r.status_code >= 400 and r.status_code != 429:  # many servers answer HEAD with 404 or 405
                r = session.get(url, timeout=TIMEOUT, stream=True)  # stream: headers only, no body
                r.close()
        except requests.exceptions.Timeout:
            return "warn", "timeout"
        except requests.exceptions.ProxyError:
            return "warn", "proxy refused"  # your network said no, not the site
        except requests.RequestException as exc:
            return "broken", type(exc).__name__  # DNS failure, refused connection, TLS error
    if r.status_code < 400 and r.history:
        return "ok", f"{r.status_code} via redirect to {r.url}"
    return classify(r.status_code)


def classify(code: int) -> tuple[str, str]:
    if code < 400:
        return "ok", str(code)
    if code in WARN_CODES or code >= 500:
        return "warn", str(code)
    return "broken", str(code)


def parse_page(html: str, page_url: str) -> dict:
    """Links as (url, text) pairs, the ids #fragments can point to, the canonical URL and the title."""
    soup = BeautifulSoup(html, "html.parser")
    base_tag = soup.find("base", href=True)
    base = urljoin(page_url, base_tag["href"].strip()) if base_tag else page_url
    found = []
    for tag, attr in SOURCES:
        for el in soup.find_all(tag, attrs={attr: True}):
            found.append((el[attr], el.get_text(" ", strip=True)[:60] or el.get("alt", "") or f"<{tag}>"))
    canonical = None
    for el in soup.find_all("link", href=True):
        rels = set(el.get("rel", []))
        if LINK_RELS & rels:
            found.append((el["href"], f"<link rel={' '.join(el['rel'])}>"))
        if "canonical" in rels:
            canonical = urljoin(page_url, el["href"].strip())
    links = []
    for href, text in found:
        href = href.strip()
        url = urljoin(page_url if href.startswith("#") else base, href)
        if urlsplit(url).scheme in ("http", "https"):  # skips mailto:, tel:, javascript:, data:
            links.append((url, text))
    ids = {el["id"] for el in soup.find_all(id=True)} | {el["name"] for el in soup.find_all("a", attrs={"name": True})}
    title = soup.title.get_text(strip=True) if soup.title else ""
    return {"links": links, "ids": ids, "canonical": canonical, "title": title}


def crawl(start: str, max_pages: int, external: bool, workers: int) -> list[dict]:
    first = session.get(start, timeout=TIMEOUT)
    site = urlsplit(first.url).netloc  # after redirects, so http -> https or a www redirect still counts
    robots = RobotFileParser()
    rr = session.get(urljoin(first.url, "/robots.txt"), timeout=TIMEOUT)  # RobotFileParser.read() has no timeout
    robots.parse(rr.text.splitlines() if rr.status_code == 200 else [])

    queue, queued = deque([urldefrag(first.url).url]), {urldefrag(first.url).url}
    pages, results = {}, {}  # pages: url -> set of ids, results: url -> (verdict, detail)
    parsed = set()  # final or canonical URLs already read, so /about, /about/ and /about?utm=x count once
    links_from = defaultdict(list)  # target url -> [(page, text, fragment)]
    crawled = 0
    while queue and crawled < max_pages:
        page = queue.popleft()
        crawled += 1
        try:
            r = session.get(page, timeout=TIMEOUT, stream=True)  # read the body only if it is HTML
        except requests.RequestException as exc:
            results[page] = ("warn" if isinstance(exc, requests.exceptions.Timeout) else "broken", type(exc).__name__)
            continue
        results[page] = classify(r.status_code)
        final = urldefrag(r.url).url
        if r.status_code >= 400 or urlsplit(final).netloc != site or "html" not in r.headers.get("content-type", ""):
            r.close()
            continue
        info = parse_page(r.text, final)
        pages[page] = pages[final] = info["ids"]
        if re.search(r"\b(404|not found)\b", info["title"], re.IGNORECASE):
            results[page] = ("warn", f"soft 404: 200 with title {info['title']!r}")
        key = info["canonical"] or final
        if key in parsed:
            continue
        parsed.update({key, final})
        for url, text in info["links"]:
            target, fragment = urldefrag(url)
            links_from[target].append((final, text, unquote(fragment)))
            if urlsplit(target).netloc == site and target not in queued and robots.can_fetch(USER_AGENT, target):
                queued.add(target)
                queue.append(target)

    todo = [u for u in links_from if u not in results and (  # internal links skipped by max_pages land here too
        robots.can_fetch(USER_AGENT, u) if urlsplit(u).netloc == site else external)]
    with ThreadPoolExecutor(workers) as pool:
        results.update(zip(todo, pool.map(check_url, todo)))

    problems, seen = [], set()
    for target, sources in links_from.items():
        verdict, detail = results.get(target, ("skipped", "not checked"))
        for page, text, fragment in sources:
            if verdict == "ok" and fragment and target in pages and fragment not in pages[target]:
                verdict_here, detail_here = "broken", f"no id #{fragment}"
            elif verdict in ("broken", "warn"):
                verdict_here, detail_here = verdict, detail
            else:
                continue
            if (target, page, detail_here) not in seen:  # the same link twice on one page is one problem
                seen.add((target, page, detail_here))
                problems.append({"verdict": verdict_here, "detail": detail_here, "url": target, "page": page, "text": text})
    print(f"Crawled {crawled} URLs on the site, checked {len(results)} in total", file=sys.stderr)
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("start")
    ap.add_argument("--max-pages", type=int, default=500)
    ap.add_argument("--no-external", action="store_true", help="only check links on the same site")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--json", help="also write the problems to this file")
    args = ap.parse_args()
    problems = crawl(args.start, args.max_pages, not args.no_external, args.workers)
    for p in sorted(problems, key=lambda p: (p["verdict"], p["url"])):
        mark = "BROKEN" if p["verdict"] == "broken" else "warn  "
        print(f"{mark} {p['detail']:<14} {p['url']}\n       on {p['page']} ({p['text']})")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(problems, f, indent=2)
    broken = sum(p["verdict"] == "broken" for p in problems)
    print(f"{broken} broken, {len(problems) - broken} warnings", file=sys.stderr)
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
