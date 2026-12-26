import re
import time


def py_loop(seconds=20):
    end = time.monotonic() + seconds
    n = 0
    while time.monotonic() < end:
        n += 1
    return n


def sleepy(seconds=20):
    time.sleep(seconds)
    return "woke up"


def bad_regex(n=29):
    return re.match(r"(a+)+$", "a" * n + "b")  # about 19 s of backtracking


def c_loop(n=25 * 10**8):
    return sum(range(n))  # about 29 s inside one C function
