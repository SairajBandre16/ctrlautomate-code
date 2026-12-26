"""timeout_call.py: run a function with a hard time limit.

The function runs in a child process. If it is not done in time, the child
and everything it started are killed, so nothing keeps running in the
background. Standard library only, Python 3.10+.
"""
from __future__ import annotations

import multiprocessing as mp
import os
import signal
import time
import traceback
from collections.abc import Callable
from typing import Any


class CallTimeout(TimeoutError):
    """The function did not finish in time and was killed."""


class WorkerDied(RuntimeError):
    """The child process ended without sending a result (crash, kill, os._exit)."""


def _child(conn, fn: Callable[..., Any], args: tuple, kwargs: dict) -> None:
    if hasattr(os, "setpgrp"):
        os.setpgrp()  # own process group, so a timeout can kill grandchildren too
    try:
        payload = (True, fn(*args, **kwargs))
    except BaseException as exc:  # sent back to the parent and raised there
        payload = (False, (exc, traceback.format_exc()))
    try:
        conn.send(payload)
    except Exception as exc:  # result or exception could not be pickled
        conn.send((False, (TypeError(f"cannot send result back: {exc}"), "")))
    finally:
        conn.close()


def _kill_tree(proc) -> None:
    if hasattr(os, "killpg"):
        try:
            os.killpg(proc.pid, signal.SIGKILL)  # the child and its whole group
        except (ProcessLookupError, PermissionError):
            pass  # group not created yet, or already gone
    if proc.is_alive():
        proc.kill()


def call_with_timeout(
    fn: Callable[..., Any],
    *args: Any,
    timeout: float,
    start_method: str | None = None,
    **kwargs: Any,
) -> Any:
    """Return fn(*args, **kwargs), or raise CallTimeout after `timeout` seconds.

    fn, its arguments and its result must be picklable, and fn must be
    defined at the top level of a module (no lambdas or nested functions).
    """
    ctx = mp.get_context(start_method)
    recv, send = ctx.Pipe(duplex=False)
    proc = ctx.Process(target=_child, args=(send, fn, args, kwargs), daemon=True)
    started = time.monotonic()
    proc.start()
    send.close()  # only the child writes; EOF now means the child is gone
    try:
        # Read before join(): a result bigger than the pipe buffer (64 KiB on
        # Linux) blocks the child until someone reads it
        if not recv.poll(timeout):
            raise CallTimeout(f"{fn.__name__}() did not finish in {timeout:g}s")
        try:
            ok, payload = recv.recv()
        except EOFError:
            proc.join(5)
            raise WorkerDied(
                f"{fn.__name__}() exited with code {proc.exitcode} and no result"
            ) from None
    finally:
        _kill_tree(proc)
        proc.join()
        recv.close()
    if ok:
        return payload
    exc, child_tb = payload
    if child_tb and hasattr(exc, "add_note"):  # Python 3.11+
        exc.add_note(f"Traceback from the child process:\n{child_tb}")
    elapsed = time.monotonic() - started
    if hasattr(exc, "add_note"):
        exc.add_note(f"{fn.__name__}() failed after {elapsed:.2f}s in a child process")
    raise exc
