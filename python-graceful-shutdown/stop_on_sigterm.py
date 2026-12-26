import signal
import sys


def on_sigterm(signum, frame):
    sys.exit(128 + signum)  # raise SystemExit: finally, with and atexit now run


signal.signal(signal.SIGTERM, on_sigterm)
