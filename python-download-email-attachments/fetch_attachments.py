"""Download email attachments over IMAP: each one once, with safe file names.

Python 3.10+, standard library only. Settings come from environment variables:
IMAP_HOST, IMAP_USER, IMAP_PASSWORD, optional IMAP_PORT (993) and IMAP_CAFILE.
"""

from __future__ import annotations

import argparse
import hashlib
import imaplib
import json
import mimetypes
import os
import re
import ssl
import sys
from datetime import date, timedelta
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
from pathlib import Path

UNSAFE = re.compile(r'[\x00-\x1f<>:"/\\|?*]')
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def quote(text: str) -> str:
    """Quote a folder name or search value for IMAP (imaplib does not)."""
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def safe_name(name: str | None, fallback: str) -> str:
    """Keep only the last path part, drop characters Windows or shells dislike."""
    name = (name or "").replace("\\", "/").rsplit("/", 1)[-1]
    name = UNSAFE.sub("_", name).strip(" .")
    if not name:
        return fallback
    if len(name.encode()) > 200:  # most file systems stop at 255 bytes
        stem, ext = os.path.splitext(name)
        ext = ext[:20]
        stem = stem.encode()[: 200 - len(ext.encode())].decode(errors="ignore")
        name = stem + ext
    return name


def attachments(msg: EmailMessage):
    """Yield (filename, content type, bytes), including files in forwarded emails."""
    for part in msg.iter_attachments():
        if part.get_content_type() == "message/rfc822":
            yield from attachments(part.get_content())  # the forwarded email
        elif part.is_multipart():
            yield from attachments(part)
        else:
            data = part.get_payload(decode=True)
            if data:
                yield part.get_filename(), part.get_content_type(), data


def save(folder: Path, name: str, data: bytes) -> tuple[Path, bool]:
    """Write a temp file, then link it under a free name: never overwrites."""
    tmp = folder / ".download.part"
    tmp.write_bytes(data)
    stem, ext = os.path.splitext(name)
    n = 1
    while True:
        target = folder / (name if n == 1 else f"{stem} ({n}){ext}")
        try:
            os.link(tmp, target)  # fails if the name is taken
            tmp.unlink()
            return target, True
        except FileExistsError:
            if target.read_bytes() == data:  # saved by a run that was killed
                tmp.unlink()
                return target, False
            n += 1


def load_state(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def save_state(path: Path, state: dict) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=1))
    os.replace(tmp, path)  # atomic: a crash never leaves half a state file


def connect() -> imaplib.IMAP4_SSL:
    ctx = ssl.create_default_context(cafile=os.environ.get("IMAP_CAFILE"))
    imap = imaplib.IMAP4_SSL(
        os.environ["IMAP_HOST"], int(os.environ.get("IMAP_PORT", 993)), ssl_context=ctx, timeout=60
    )
    imap.login(os.environ["IMAP_USER"], os.environ["IMAP_PASSWORD"])
    return imap


def move(imap: imaplib.IMAP4_SSL, caps: set[str], uid: bytes, folder: str) -> None:
    if "MOVE" in caps:
        typ, data = imap.uid("MOVE", uid, quote(folder))
    else:
        typ, data = imap.uid("COPY", uid, quote(folder))
        if typ == "OK":
            imap.uid("STORE", uid, "+FLAGS.SILENT", r"(\Deleted)")
            if "UIDPLUS" in caps:
                imap.uid("EXPUNGE", uid)
            else:
                imap.expunge()  # also removes other messages already marked deleted
    if typ != "OK":
        print(f"uid {uid.decode()}: not moved: {data[0].decode()}", file=sys.stderr)


def run(args: argparse.Namespace) -> int:
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    state = load_state(args.state)
    # one bookmark per folder and filter, so a filtered run never hides other mail
    user, host = os.environ["IMAP_USER"], os.environ["IMAP_HOST"]
    key = f"{user}@{host}/{args.folder} {args.sender} {args.ext}"
    st = state.setdefault(key, {"uidvalidity": 0, "last_uid": 0, "hashes": []})
    hashes = set(st["hashes"])
    exts = {e.strip(".").lower() for e in args.ext.split(",")} if args.ext else set()
    saved = dupes = failed = 0

    with connect() as imap:
        caps = set(imap.capability()[1][0].decode().upper().split())  # list after login
        typ, data = imap.select(quote(args.folder), readonly=not (args.move_to or args.mark_seen))
        if typ != "OK":
            sys.exit(f"Cannot open folder {args.folder!r}: {data[0].decode()}")
        uidvalidity = int(imap.response("UIDVALIDITY")[1][0])
        if uidvalidity != st["uidvalidity"]:  # UIDs were renumbered: start again
            if st["uidvalidity"]:
                print("UIDVALIDITY changed, checking the whole folder again")
            st.update(uidvalidity=uidvalidity, last_uid=0)

        criteria = ["UID", f"{st['last_uid'] + 1}:*"]
        if args.since:
            day = date.today() - timedelta(days=args.since)
            criteria += ["SINCE", f"{day.day}-{MONTHS[day.month - 1]}-{day.year}"]
        if args.sender:
            criteria += ["FROM", quote(args.sender)]
        typ, data = imap.uid("SEARCH", None, *criteria)
        # "n:*" always matches the newest message, even when its UID is below n
        uids = [u for u in data[0].split() if int(u) > st["last_uid"]]

        for uid in uids:
            typ, data = imap.uid("FETCH", uid, "(BODY.PEEK[])")  # PEEK: stays unread
            raw = next((item[1] for item in data if isinstance(item, tuple)), None)
            if raw is None:
                continue  # deleted by another client in the meantime
            try:
                msg = BytesParser(policy=policy.default).parsebytes(raw)
                found = list(attachments(msg))
            except Exception as exc:  # a broken message must not stop the run
                print(f"uid {uid.decode()}: cannot parse ({exc})", file=sys.stderr)
                failed += 1
                found = []
            kept = 0
            for i, (filename, ctype, payload) in enumerate(found, 1):
                fallback = f"uid{uid.decode()}-{i}{mimetypes.guess_extension(ctype) or '.bin'}"
                name = safe_name(filename, fallback)
                if exts and Path(name).suffix.lstrip(".").lower() not in exts:
                    continue
                kept += 1
                digest = hashlib.sha256(payload).hexdigest()
                if digest in hashes:
                    dupes += 1
                    print(f"uid {uid.decode()}: {name} already saved, skipped")
                    continue
                hashes.add(digest)
                if args.dry_run:
                    print(f"uid {uid.decode()}: would save {name} ({len(payload)} bytes)")
                    continue
                path, new = save(out, name, payload)
                saved += new
                print(f"uid {uid.decode()}: {'saved' if new else 'already on disk:'} {path}")
            if args.dry_run:
                continue
            if args.mark_seen and kept:
                imap.uid("STORE", uid, "+FLAGS.SILENT", r"(\Seen)")
            if args.move_to and kept:
                move(imap, caps, uid, args.move_to)
            st.update(last_uid=int(uid), hashes=sorted(hashes))
            save_state(args.state, state)  # after every message: safe to kill

    print(f"{len(uids)} new messages, {saved} saved, {dupes} duplicates, {failed} failed")
    return 1 if failed else 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--folder", default="INBOX")
    p.add_argument("--out", default="attachments")
    p.add_argument("--state", type=Path, default=Path("imap_state.json"))
    p.add_argument("--since", type=int, metavar="DAYS", help="only mail from the last DAYS days")
    p.add_argument("--sender", help="only mail whose From contains this text")
    p.add_argument("--ext", help="only these extensions, for example pdf,csv")
    p.add_argument("--move-to", metavar="FOLDER", help="move processed mail with attachments here")
    p.add_argument("--mark-seen", action="store_true", help="mark mail with attachments as read")
    p.add_argument("--dry-run", action="store_true", help="list, save nothing, change nothing")
    return p.parse_args(argv)


if __name__ == "__main__":
    sys.exit(run(parse_args()))
