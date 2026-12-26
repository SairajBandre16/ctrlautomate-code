import subprocess
import time

t0 = time.monotonic()
try:
    subprocess.run("sleep 30; echo finished > marker", shell=True, timeout=2, capture_output=True)
except subprocess.TimeoutExpired:
    print(f"TimeoutExpired after {time.monotonic() - t0:.2f}s")
