import signal

from work import sleepy as job


def on_alarm(signum, frame):
    raise TimeoutError


signal.signal(signal.SIGALRM, on_alarm)
signal.setitimer(signal.ITIMER_REAL, 2)  # fire SIGALRM in 2 s
try:
    result = job()
finally:
    signal.setitimer(signal.ITIMER_REAL, 0)  # always cancel the timer
