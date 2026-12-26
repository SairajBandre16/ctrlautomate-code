"""Graceful shutdown for scripts and workers: SIGTERM and Ctrl+C set a flag instead of killing you.

    from graceful import GracefulShutdown

    with GracefulShutdown(grace=20) as stop:
        while not stop.requested:
            do_one_item()           # never interrupted halfway
            stop.wait(30)           # sleeps, but returns at once on SIGTERM or Ctrl+C
    sys.exit(stop.exit_code)        # 0, or 128 + signal number (143 for SIGTERM)

A second signal stops at once (KeyboardInterrupt). Python 3.10+. Tested on Linux; written for Linux and macOS (POSIX signals).
"""
import os
import select
import signal
import socket
import sys


class GracefulShutdown:
    """Turn the first SIGINT/SIGTERM into a flag; the second one stops the program at once.

    grace: seconds allowed for cleanup after the first signal; when they run out the
    process exits with os._exit(), skipping anything that is still hanging.
    """

    def __init__(self, signals=(signal.SIGINT, signal.SIGTERM), grace: float | None = None):
        self.signals = tuple(signals)
        self.grace = grace
        self.signum: int | None = None
        self._old: dict[int, object] = {}
        # Self-pipe: the handler only writes one byte, no locks, so it can't deadlock.
        self._r, self._w = socket.socketpair()
        self._r.setblocking(False)
        self._w.setblocking(False)

    def __enter__(self):
        for sig in self.signals:  # must run in the main thread
            self._old[sig] = signal.signal(sig, self._handle)
        return self

    def __exit__(self, *exc):
        if self.grace:
            signal.setitimer(signal.ITIMER_REAL, 0)  # cleanup finished in time
        for sig, old in self._old.items():  # put the previous handlers back
            signal.signal(sig, old)
        self._r.close()
        self._w.close()
        return False

    @property
    def requested(self) -> bool:
        return self.signum is not None

    @property
    def exit_code(self) -> int:
        return 0 if self.signum is None else 128 + self.signum

    def wait(self, seconds: float) -> bool:
        """Sleep up to `seconds`. Returns True (early) once shutdown was requested.

        Safe to call from any thread: the pipe stays readable after the first signal.
        """
        if self.requested:
            return True
        select.select([self._r], [], [], seconds)
        return self.requested

    def _handle(self, signum, frame):
        name = signal.Signals(signum).name
        if self.signum is not None:  # second signal: the user really wants out
            _say(f"{name} again: stopping now\n")
            raise KeyboardInterrupt
        self.signum = signum
        try:
            self._w.send(b"\0")  # wakes every wait() at once
        except OSError:
            pass
        _say(f"{name} received: finishing current work (send again to stop now)\n")
        if self.grace:
            self._old.setdefault(signal.SIGALRM, signal.signal(signal.SIGALRM, self._out_of_time))
            signal.setitimer(signal.ITIMER_REAL, self.grace)

    def _out_of_time(self, signum, frame):
        _say(f"cleanup took longer than {self.grace}s: exiting\n")
        os._exit(self.exit_code)


def _say(text: str) -> None:
    """print() and logging take locks a signal handler must not wait on; os.write() doesn't."""
    try:
        os.write(sys.stderr.fileno(), text.encode())
    except (OSError, ValueError):
        pass
