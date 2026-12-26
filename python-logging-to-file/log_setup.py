"""One function that sets up logging for an automation script."""
import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

import requests

LOG_DIR = Path(__file__).resolve().parent / "logs"
FILE_FORMAT = "%(asctime)s %(levelname)-8s %(name)s: %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
TELEGRAM_API = "https://api.telegram.org"


class TelegramHandler(logging.Handler):
    """Send log records (ERROR and above by default) to a Telegram chat."""

    def __init__(self, token: str, chat_id: str, level: int = logging.ERROR):
        super().__init__(level)
        self.url = f"{TELEGRAM_API}/bot{token}/sendMessage"
        self.chat_id = chat_id

    def emit(self, record: logging.LogRecord) -> None:
        try:
            text = self.format(record)[-4000:]  # Telegram allows 4096 characters
            response = requests.post(self.url, json={"chat_id": self.chat_id, "text": text}, timeout=10)
            response.raise_for_status()
        except Exception as exc:
            # Not self.handleError(): its traceback would print the URL, which contains the token
            sys.stderr.write(f"TelegramHandler: could not send log record ({type(exc).__name__})\n")


def setup_logging(name: str, level: str | None = None) -> logging.Logger:
    """Log to logs/<name>.log (rotated), the console, and Telegram for errors."""
    level = (level or os.getenv("LOG_LEVEL", "INFO")).upper()
    LOG_DIR.mkdir(exist_ok=True)

    file_handler = RotatingFileHandler(
        LOG_DIR / f"{name}.log", maxBytes=1_000_000, backupCount=5, encoding="utf-8"
    )
    file_handler.setFormatter(logging.Formatter(FILE_FORMAT, DATE_FORMAT))

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(logging.Formatter("%(levelname)-8s %(message)s"))

    handlers: list[logging.Handler] = [file_handler, console_handler]

    token, chat_id = os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if token and chat_id:
        telegram_handler = TelegramHandler(token, chat_id)
        telegram_handler.setFormatter(logging.Formatter(f"{name}: %(levelname)s\n%(message)s"))
        handlers.append(telegram_handler)

    logging.basicConfig(level=level, handlers=handlers, force=True)
    logging.getLogger("urllib3").setLevel(logging.WARNING)  # hide connection chatter at DEBUG

    log = logging.getLogger(name)

    def log_uncaught(exc_type, exc, tb):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc, tb)
            return
        log.critical("Script stopped by an uncaught exception", exc_info=(exc_type, exc, tb))

    sys.excepthook = log_uncaught
    return log
