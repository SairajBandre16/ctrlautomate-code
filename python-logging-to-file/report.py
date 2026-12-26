import logging
from pathlib import Path

LOG_FILE = Path(__file__).with_name("report.log")

logging.basicConfig(
    filename=LOG_FILE,
    encoding="utf-8",
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

log = logging.getLogger("report")
log.info("Report started")
log.warning("Line %d: skipped, amount %r is not a number", 3, "n/a")
