import sys
import time


def follow(path):
    with open(path) as f:
        f.seek(0, 2)  # start at the end, like tail -f
        while True:
            line = f.readline()
            if not line:
                time.sleep(0.5)
                continue
            yield line


for line in follow(sys.argv[1]):
    if "ERROR" in line:
        print("ALERT:", line.rstrip(), flush=True)
