"""Nightly job: update the code, build the report, archive it. Stops at the first failed step."""
import logging
import sys
from pathlib import Path

from run_cmd import CommandError, run

APP = Path(__file__).resolve().parent / "app"
STEPS = [  # (name, command, timeout in seconds)
    ("update code", ["git", "pull", "--ff-only"], 120),
    ("build report", [sys.executable, "report.py"], 600),
    ("archive", ["tar", "-czf", "reports.tgz", "out"], 300),
]
log = logging.getLogger("nightly")


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    for name, cmd, timeout in STEPS:
        log.info("step: %s", name)
        try:
            r = run(cmd, timeout=timeout, cwd=APP, env={"GIT_TERMINAL_PROMPT": "0"})
        except CommandError as e:
            log.error("step %r failed: %s", name, e)
            return 1  # cron, systemd or a wrapper can alert on this
        log.info("step %r done in %.2fs", name, r.seconds)
    return 0


if __name__ == "__main__":
    sys.exit(main())
