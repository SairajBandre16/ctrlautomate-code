import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from graceful import GracefulShutdown


def work(i):
    time.sleep(1)  # one API call, one file...
    return i


with GracefulShutdown() as stop, ThreadPoolExecutor(max_workers=4) as pool:
    futures = [pool.submit(work, i) for i in range(100)]
    for f in as_completed(futures):
        if stop.requested:
            break
    pool.shutdown(cancel_futures=True)  # drop queued tasks, let running ones finish
    results = [f.result() for f in futures if f.done() and not f.cancelled()]
    print(f"{len(results)} finished, {sum(f.cancelled() for f in futures)} cancelled", flush=True)
sys.exit(stop.exit_code)
