# /// script
# requires-python = ">=3.15"
# dependencies = ["pandas>=3", "openpyxl", "requests"]
# ///
"""report_tool.py: a small automation CLI that uses Python 3.15 features.

check   show the config and the CSV files it would read (fast, no pandas)
excel   combine the CSV files into one Excel summary (pandas + openpyxl)
ping    check that the URLs in [health] answer (requests)
"""
import argparse
import sys
import tomllib
from pathlib import Path

lazy import pandas as pd  # loaded on first use, so `check` and `--help` stay fast
lazy import requests

CONFIG = Path(__file__).with_name("report_tool.toml")
MISSING = sentinel("MISSING")  # "no default given", unlike None, which can be a real value


def freeze(value):
    """Turn parsed TOML into frozendicts and tuples, so no command can change the config."""
    if isinstance(value, dict):
        return frozendict({key: freeze(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(freeze(item) for item in value)
    return value


def load_config(path: Path = CONFIG) -> frozendict:
    with open(path, "rb") as f:
        return freeze(tomllib.load(f))


def setting(cfg: frozendict, dotted: str, default=MISSING):
    """setting(cfg, "report.output") or exit with a clear message when it's missing."""
    node = cfg
    for part in dotted.split("."):
        node = node.get(part, MISSING) if isinstance(node, frozendict) else MISSING
        if node is MISSING:
            if default is MISSING:
                sys.exit(f"Missing setting {dotted!r} in {CONFIG.name}")
            return default
    return node


def find_csvs(cfg: frozendict) -> list[Path]:
    folders = [CONFIG.parent / folder for folder in setting(cfg, "report.folders")]
    for folder in folders:
        if not folder.is_dir():
            print(f"warning: {folder} does not exist, skipped", file=sys.stderr)
    return sorted([*folder.glob("*.csv") for folder in folders if folder.is_dir()])


def cmd_check(cfg: frozendict, args) -> int:
    files = find_csvs(cfg)
    print(f"{len(files)} CSV files, output {setting(cfg, 'report.output')}")
    for name, url in setting(cfg, "health.urls", frozendict()).items():
        print(f"health check {name}: {url}")
    return 0


def cmd_excel(cfg: frozendict, args) -> int:
    files = find_csvs(cfg)
    if not files:
        print("No CSV files found", file=sys.stderr)
        return 1
    df = pd.concat((pd.read_csv(f).assign(shop=f.parent.name) for f in files), ignore_index=True)
    df["revenue"] = df["qty"] * df["price"]
    summary = df.pivot_table(index="product", columns="shop", values="revenue", aggfunc="sum").round(2)
    output = CONFIG.parent / (args.output or setting(cfg, "report.output"))
    summary.to_excel(output, sheet_name="Revenue")
    print(f"{len(df):,} rows from {len(files)} files -> {output.name}")
    print(summary.to_string())
    return 0


def cmd_ping(cfg: frozendict, args) -> int:
    timeout = setting(cfg, "health.timeout", 10)
    failed = 0
    for name, url in setting(cfg, "health.urls").items():
        try:
            r = requests.get(url, timeout=timeout)
            print(f"{name}: {r.status_code} in {r.elapsed.total_seconds():.2f} s")
            failed += r.status_code >= 400
        except requests.RequestException as exc:
            print(f"{name}: FAILED ({type(exc).__name__})")
            failed += 1
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Weekly sales report. Settings live in `report_tool.toml`.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check", help="show what `excel` and `ping` would do")
    excel = sub.add_parser("excel", help="write the Excel summary")
    excel.add_argument("-o", "--output", help="file name, default from `report.output`")
    sub.add_parser("ping", help="check the URLs in `[health]`")
    args = parser.parse_args()
    commands = {"check": cmd_check, "excel": cmd_excel, "ping": cmd_ping}
    return commands[args.command](load_config(), args)


if __name__ == "__main__":
    sys.exit(main())
