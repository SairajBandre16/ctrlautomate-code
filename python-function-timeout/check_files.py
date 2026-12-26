"""Check text exports, but never let one file hang the whole run."""
import re
import sys
import time
from pathlib import Path

from timeout_call import CallTimeout, WorkerDied, call_with_timeout

# Lines must be words separated by single spaces. The nested quantifier
# backtracks badly on a long line that does not match.
LINE = re.compile(r"^(\w+\s?)*$")


def count_bad_lines(path: str) -> int:
    text = Path(path).read_text(encoding="utf-8")
    return sum(1 for line in text.splitlines() if not LINE.match(line))


if __name__ == "__main__":
    failed = 0
    for path in sorted(Path(sys.argv[1]).glob("*.txt")):
        t = time.monotonic()
        try:
            bad = call_with_timeout(count_bad_lines, str(path), timeout=5)
            print(f"{path.name}: {bad} bad lines ({time.monotonic() - t:.2f}s)")
        except (CallTimeout, WorkerDied) as exc:
            failed += 1
            print(f"{path.name}: SKIPPED, {exc}")
    sys.exit(1 if failed else 0)
