"""Download attachments as soon as mail arrives, using IMAP IDLE (Python 3.14+).

Takes the same options as fetch_attachments.py. On Python 3.13 and older,
or when the server has no IDLE, it checks every POLL_SECONDS instead.
"""

import imaplib
import sys
import time

import fetch_attachments as fa

IDLE_SECONDS = 29 * 60  # servers may drop a client that is idle for 30 minutes
POLL_SECONDS = 60


def wait_for_mail(imap: imaplib.IMAP4_SSL, can_idle: bool) -> None:
    """Return when the folder reports a new message, or after IDLE_SECONDS."""
    if not can_idle:
        time.sleep(POLL_SECONDS)
        return
    with imap.idle(duration=IDLE_SECONDS) as idler:
        for typ, _ in idler:
            if typ == "EXISTS":  # message count went up
                return


def main() -> None:
    args = fa.parse_args()
    delay = 5
    while True:
        try:
            with fa.connect() as imap:
                caps = imap.capability()[1][0].decode().upper().split()
                can_idle = hasattr(imap, "idle") and "IDLE" in caps
                # select first: mail that lands during run() still wakes up IDLE
                imap.select(fa.quote(args.folder), readonly=True)
                while True:
                    fa.run(args)
                    delay = 5
                    wait_for_mail(imap, can_idle)
        except (imaplib.IMAP4.error, OSError) as exc:  # includes lost connections
            print(f"Connection problem: {exc}. Retrying in {delay} s", file=sys.stderr)
            time.sleep(delay)
            delay = min(delay * 2, 300)


if __name__ == "__main__":
    main()
