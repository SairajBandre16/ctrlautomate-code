"""Follow a log file like `tail -F`, survive rotation, and remember the position between runs.

    for line in LogTail("app.log", state="app.pos").follow():    # runs until stopped
    for line in LogTail("app.log", state="app.pos").read_new():  # lines added since the last run (cron)

Relies on inode numbers (tested on Linux only). Standard library only, Python 3.10+.
"""
import json
import os
import time
from pathlib import Path

CHUNK = 64 * 1024
MARK = 64  # bytes before the saved offset used to check that it is still the same file


def text(raw):
    return raw.rstrip(b"\r").decode("utf-8", errors="replace")  # bad bytes become \ufffd, never a crash


class LogTail:
    def __init__(self, path, state=None, from_start=False, poll=0.5, quiet=1.0, max_line=1_000_000):
        self.path = Path(path)
        self.rotated = self.path.with_name(self.path.name + ".1")  # where logrotate puts the old file
        self.state = Path(state) if state else None
        self.from_start = from_start  # first run without state: read the whole file, not only new lines
        self.poll = poll              # seconds between checks when nothing new arrived
        self.quiet = quiet            # after a rename, keep reading the old file until it is idle this long
        self.max_line = max_line      # a "line" with no newline this long is passed on anyway
        self.f = self.ino = None
        self.offset = 0               # bytes of complete lines handed out from the current file
        self.buf = b""                # an unfinished line
        self.mark = b""               # the MARK bytes just before self.offset
        self.old = []                 # renamed files still watched for late writes: [file, buf, until]

    def save(self):
        if self.state and self.ino is not None:
            data = {"ino": self.ino, "offset": self.offset, "mark": self.mark.hex()}
            tmp = self.state.with_name(self.state.name + ".tmp")
            tmp.write_text(json.dumps(data))
            os.replace(tmp, self.state)  # atomic: a crash leaves the old position, not half a file

    def _load(self):
        try:
            data = json.loads(self.state.read_text())
            return data["ino"], data["offset"], bytes.fromhex(data["mark"])
        except (AttributeError, OSError, ValueError, KeyError):
            return None

    @staticmethod
    def _has_mark(path, offset, mark):
        """True if `path` still holds `mark` right before `offset`, so it is the file we were reading."""
        try:
            with open(path, "rb") as f:
                f.seek(offset - len(mark))
                return f.read(len(mark)) == mark
        except (OSError, ValueError):
            return False

    def _open(self, offset=0):
        if self.f:
            self.f.close()
        self.f = open(self.path, "rb")  # bytes: exact offsets, and bad UTF-8 can't crash the reader
        self.ino = os.fstat(self.f.fileno()).st_ino
        self.f.seek(max(0, offset - MARK))
        self.mark = self.f.read(offset - self.f.tell())
        self.offset, self.buf = offset, b""

    def _lines(self, f):
        """Yield the complete lines that are in f right now."""
        while chunk := f.read(CHUNK):
            *complete, self.buf = (self.buf + chunk).split(b"\n")
            ends = [b"\n"] * len(complete)
            if len(self.buf) > self.max_line:  # runaway line without a newline
                complete.append(self.buf)
                ends.append(b"")
                self.buf = b""
            for raw, end in zip(complete, ends, strict=True):
                if f is self.f:
                    self.offset += len(raw) + len(end)
                    self.mark = (self.mark + raw + end)[-MARK:]
                yield text(raw)

    def _finish_old(self, path, offset):
        """Yield the rest of a rotated file, including a last line without a newline."""
        with open(path, "rb") as old:
            old.seek(offset)
            self.buf = b""
            yield from self._lines(old)
            if self.buf:
                yield text(self.buf)
                self.buf = b""

    def _resume(self):
        """Open the file at the saved position, after reading lines a rotation moved elsewhere."""
        try:
            st = self.path.stat()
        except FileNotFoundError:
            return False
        saved = self._load()
        if saved is None:
            self._open(0 if self.from_start else st.st_size)  # first run
            return True
        ino, offset, mark = saved
        if st.st_ino == ino and self._has_mark(self.path, offset, mark):
            self._open(offset)  # same file, same content up to our position
            return True
        newer = self._rotated_since(ino)  # renamed (logrotate "create") since the last run
        if newer:
            yield from self._finish_old(newer[0], offset)
            for path in newer[1:]:
                yield from self._finish_old(path, 0)
        elif self._has_mark(self.rotated, offset, mark):  # copied, then truncated ("copytruncate")
            yield from self._finish_old(self.rotated, offset)
        self._open(0)
        return True

    def _rotated_since(self, ino):
        """The renamed file with this inode and the ones rotated after it (app.log.3, .2, .1), oldest first."""
        found = []
        for n in range(1, 10):
            path = self.path.with_name(f"{self.path.name}.{n}")
            try:
                st = path.stat()
            except FileNotFoundError:
                break
            found.insert(0, path)
            if st.st_ino == ino:
                return found
        return []

    def read_new(self):
        """Yield lines added since the last run (for cron). Call save() once you have handled them."""
        if (yield from self._resume()):
            yield from self._lines(self.f)  # an unfinished last line stays in the file for next time

    def follow(self, heartbeat=False):
        """Yield lines forever, like `tail -F`. With heartbeat=True, yield None when idle (for timers)."""
        while not (yield from self._resume()):
            time.sleep(self.poll)  # the file does not exist yet
        try:
            while True:
                got = False
                for line in self._lines(self.f):
                    got = True
                    yield line
                for line in self._late_lines():
                    got = True
                    yield line
                if got:
                    self.save()
                elif not (yield from self._check_rotation()):
                    if heartbeat:
                        yield None
                    time.sleep(self.poll)
        finally:
            self.save()

    def _check_rotation(self):
        try:
            st = self.path.stat()
        except FileNotFoundError:
            return False  # renamed, new file not there yet: keep reading the old one
        if st.st_ino != self.ino:  # renamed (logrotate "create", RotatingFileHandler)
            yield from self._lines(self.f)
            self.old.append([self.f, self.buf, time.monotonic() + self.quiet])
            self.f = None
            for path in self._rotated_since(self.ino)[1:]:  # rotated more than once since we last looked
                yield from self._finish_old(path, 0)
            self._open(0)
            return True
        if st.st_size < self.offset or not self._has_mark(self.path, self.offset, self.mark):
            if self._has_mark(self.rotated, self.offset, self.mark):  # copytruncate: unread lines are in the copy
                yield from self._finish_old(self.rotated, self.offset)
            self._open(0)
            return True
        return False

    def _late_lines(self):
        """Lines the app still writes to renamed files. One goes quiet when the app reopens its log."""
        for entry in list(self.old):
            f, buf, until = entry
            if data := f.read():
                entry[2] = time.monotonic() + self.quiet
                *complete, entry[1] = (buf + data).split(b"\n")
                for raw in complete:
                    yield text(raw)
            elif time.monotonic() >= until:  # quiet long enough: nobody writes here any more
                if buf:
                    yield text(buf)
                f.close()
                self.old.remove(entry)
