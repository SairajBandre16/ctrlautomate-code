"""Run external commands from automation scripts: live output, a timeout that kills
the whole process tree, no hidden prompts, and errors that say what went wrong.

Usage as a module:  from run_cmd import run, CommandError
Usage from a shell: python run_cmd.py --timeout 60 -- git pull --ff-only
POSIX only (Linux, macOS): it uses process groups. Python 3.11+.
"""
import logging
import os
import signal
import subprocess
import sys
import threading
import time
from collections import deque
from dataclasses import dataclass

log = logging.getLogger("run_cmd")


@dataclass
class Result:
    cmd: list[str]
    returncode: int | None  # None: killed after a timeout; negative: killed by that signal
    output: str  # last `tail` lines of stdout and stderr, merged
    seconds: float
    timed_out: bool = False

    @property
    def ok(self) -> bool:
        return self.returncode == 0 and not self.timed_out


class CommandError(Exception):
    def __init__(self, result: Result, reason: str):
        self.result = result
        last = "\n".join(result.output.splitlines()[-10:])
        super().__init__(f"{reason}: {' '.join(result.cmd)}" + (f"\n--- last output ---\n{last}" if last else ""))


def _kill_group(proc: subprocess.Popen, grace: float) -> None:
    """SIGTERM the child and everything it started, then SIGKILL whatever is left."""
    for sig, wait in ((signal.SIGTERM, grace), (signal.SIGKILL, 5)):
        try:
            os.killpg(proc.pid, sig)  # pgid == pid because of process_group=0
        except ProcessLookupError:
            break  # group already gone
        deadline = time.monotonic() + wait
        while time.monotonic() < deadline:
            if proc.poll() is not None and not _group_alive(proc.pid):
                return
            time.sleep(0.1)
    proc.wait()


def _group_alive(pgid: int) -> bool:
    try:
        os.killpg(pgid, 0)  # signal 0: only checks that the group exists
        return True
    except ProcessLookupError:
        return False


def run(cmd: list[str], *, timeout: float = 600, cwd: str | None = None, env: dict | None = None,
        check: bool = True, tail: int = 200, grace: float = 5, echo: bool = True) -> Result:
    if isinstance(cmd, str):
        raise TypeError("pass a list like ['git', 'pull'], not a string (no shell here)")
    cmd = [str(c) for c in cmd]
    full_env = {**os.environ, **(env or {})}  # env= on its own would replace PATH and HOME
    full_env.setdefault("PYTHONUNBUFFERED", "1")  # child Python scripts print lines as they happen
    lines: deque[str] = deque(maxlen=tail)
    start = time.monotonic()
    try:
        proc = subprocess.Popen(
            cmd, cwd=cwd, env=full_env,
            stdin=subprocess.DEVNULL,  # a password prompt fails at once instead of waiting forever
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,  # one stream, in order; no pipe deadlock
            encoding="utf-8", errors="replace",  # bad bytes become U+FFFD, no UnicodeDecodeError
            process_group=0,  # own process group, so the timeout can kill grandchildren too
        )
    except OSError as e:  # command not found, not executable, bad cwd
        raise CommandError(Result(cmd, None, "", 0.0), f"cannot start ({e.strerror}: {e.filename})") from e

    def reader() -> None:
        for line in proc.stdout:
            line = line.rstrip("\n")
            lines.append(line)
            if echo:
                log.info("  | %s", line)

    t = threading.Thread(target=reader, daemon=True)
    t.start()
    timed_out = False
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        log.warning("timeout after %ss, stopping %s and its children", timeout, cmd[0])
        _kill_group(proc, grace)
    except BaseException:  # Ctrl+C or an error in our script: don't leave the job running
        _kill_group(proc, 0)
        raise
    t.join(timeout=1)
    if t.is_alive():  # a background child ("server &") still holds the output pipe
        log.warning("%s left processes running; stopping them", cmd[0])
        _kill_group(proc, grace)
        t.join(timeout=5)
    proc.stdout.close()

    result = Result(cmd, None if timed_out else proc.returncode, "\n".join(lines),
                    round(time.monotonic() - start, 2), timed_out)
    if check and timed_out:
        raise CommandError(result, f"timed out after {timeout}s")
    if check and result.returncode != 0:
        code = result.returncode
        why = f"killed by {signal.Signals(-code).name}" if code < 0 else f"exit code {code}"
        raise CommandError(result, why)
    return result


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Run a command with a hard timeout.")
    ap.add_argument("--timeout", type=float, default=600)
    ap.add_argument("cmd", nargs=argparse.REMAINDER, help="command after --")
    a = ap.parse_args()
    cmd = a.cmd[1:] if a.cmd[:1] == ["--"] else a.cmd
    if not cmd:
        ap.error("give a command after --")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        r = run(cmd, timeout=a.timeout)
        log.info("ok in %.2fs", r.seconds)
    except CommandError as e:
        log.error("%s", e)
        sys.exit(1)
