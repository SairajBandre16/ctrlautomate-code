"""Load settings once, check them, and fail with one clear message."""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Look next to this file, not in the current folder, so cron and Task Scheduler find it too
load_dotenv(Path(__file__).with_name(".env"))

TRUE_VALUES = {"1", "true", "yes", "on"}
_missing: list[str] = []


def required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        _missing.append(name)
    return value


def optional(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def as_int(name: str, default: int) -> int:
    raw = optional(name, str(default))
    try:
        return int(raw)
    except ValueError:
        sys.exit(f"{name} must be a whole number, got {raw!r}")


def as_bool(name: str, default: bool = False) -> bool:
    raw = optional(name)
    return raw.lower() in TRUE_VALUES if raw else default


TELEGRAM_BOT_TOKEN = required("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = required("TELEGRAM_CHAT_ID")
SMTP_PASSWORD = required("SMTP_PASSWORD")
TIMEOUT = as_int("TIMEOUT", 30)
DEBUG = as_bool("DEBUG")

if _missing:
    sys.exit(
        "Missing settings: " + ", ".join(_missing)
        + "\nAdd them to .env (see .env.example) or set them in your environment."
    )
