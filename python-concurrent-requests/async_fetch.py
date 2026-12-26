import asyncio
import time

import httpx

LIMIT = 50


async def fetch(client: httpx.AsyncClient, sem: asyncio.Semaphore, url: str) -> int | str:
    async with sem:  # at most LIMIT requests waiting inside httpx at any time
        try:
            resp = await client.get(url)
            return resp.status_code
        except httpx.HTTPError as exc:
            return type(exc).__name__


async def main(urls: list[str]) -> list[int | str]:
    sem = asyncio.Semaphore(LIMIT)
    limits = httpx.Limits(max_connections=LIMIT, max_keepalive_connections=LIMIT)
    async with httpx.AsyncClient(timeout=httpx.Timeout(30, connect=5), limits=limits) as client:
        return await asyncio.gather(*(fetch(client, sem, u) for u in urls))


if __name__ == "__main__":
    urls = [f"http://127.0.0.1:8001/item/{i}" for i in range(1000)]
    start = time.perf_counter()
    results = asyncio.run(main(urls))
    print(f"{results.count(200)} OK of {len(results)} in {time.perf_counter() - start:.2f}s")
