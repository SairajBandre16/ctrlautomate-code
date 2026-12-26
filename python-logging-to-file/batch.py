import logging

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("batch")


def process(name):
    if name == "b.csv":
        raise ValueError(f"{name}: column 'amount' is missing")


for name in ["a.csv", "b.csv"]:
    try:
        process(name)
        log.info("Processed %s", name)
    except Exception:
        log.exception("Could not process %s", name)   # carries on with the next file
