"""Convert nested JSON or JSON Lines to CSV, plus a second CSV for one list field.

python json2csv.py orders.json orders.csv
python json2csv.py orders.jsonl orders.csv --explode items --id id
Needs Python 3.10+, standard library only.
"""
import argparse
import csv
import json
import sys
from collections.abc import Iterator
from pathlib import Path

RISKY_START = ("=", "+", "-", "@", "\t", "\r")


class FlattenError(ValueError):
    pass


def flatten(obj: dict, sep: str = ".", prefix: str = "", out: dict | None = None) -> dict:
    """Nested dicts become prefixed columns. Lists stay whole (encoded later)."""
    out = {} if out is None else out
    for key, value in obj.items():
        name = f"{prefix}{sep}{key}" if prefix else str(key)
        if isinstance(value, dict) and value:
            flatten(value, sep, name, out)
        elif name in out:
            raise FlattenError(f"two fields flatten to {name!r}; pick another --sep")
        else:
            out[name] = value
    return out


def cell(value, excel_safe: bool) -> str:
    """One CSV cell: JSON style for lists, empty dicts, bools and null."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if isinstance(value, str):
        if excel_safe and value.startswith(RISKY_START):
            return "'" + value
        return value
    return str(value)  # int stays exact, float uses repr


def read_records(path: Path, root: str | None) -> Iterator[dict]:
    """Yield dicts from a JSON array, a JSON object (with --root) or JSON Lines."""
    if path.suffix in (".jsonl", ".ndjson"):
        with path.open(encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                if not line.strip():
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError as e:
                    raise FlattenError(f"line {n}: {e.msg}") from None
                if not isinstance(rec, dict):
                    raise FlattenError(f"line {n} is not a JSON object")
                yield rec
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    for part in root.split(".") if root else []:
        data = data[part]
    if isinstance(data, dict):
        data = [data]
    for n, rec in enumerate(data, 1):
        if not isinstance(rec, dict):
            raise FlattenError(f"record {n} is not a JSON object")
        yield rec


def split(rec: dict, args) -> tuple[dict, list[dict]]:
    """Flatten one record. With --explode, pull that list out as child rows."""
    children = []
    if args.explode:
        items = rec.get(args.explode) or []
        if not isinstance(items, list):
            raise FlattenError(f"{args.explode!r} is not a list in record {rec.get(args.id)!r}")
        rec = {k: v for k, v in rec.items() if k != args.explode}
        rec[f"{args.explode}_count"] = len(items)
        parent = rec.get(args.id)
        for pos, item in enumerate(items):
            row = {f"parent_{args.id}": parent, "position": pos}
            row.update(flatten(item if isinstance(item, dict) else {"value": item}, args.sep))
            children.append(row)
    return flatten(rec, args.sep), children


def write_csv(path: Path, header: list[str], rows: Iterator[dict], args) -> int:
    count = 0
    enc = "utf-8-sig" if args.bom else "utf-8"
    with path.open("w", newline="", encoding=enc) as f:
        writer = csv.writer(f)
        writer.writerow(header)
        for row in rows:
            writer.writerow([cell(row.get(col), args.excel_safe) for col in header])
            count += 1
    return count


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("source", type=Path)
    p.add_argument("target", type=Path)
    p.add_argument("--root", help="dotted path to the list, e.g. data.orders")
    p.add_argument("--sep", default=".", help="joins nested keys (default '.')")
    p.add_argument("--explode", help="list field to write as a second CSV")
    p.add_argument("--id", default="id", help="parent key copied into child rows")
    p.add_argument("--excel-safe", action="store_true", help="prefix ' to = + - @ text")
    p.add_argument("--bom", action="store_true", help="UTF-8 with BOM for Excel")
    args = p.parse_args()

    # Pass 1: collect every column name, in first-seen order. Only names are kept.
    head: dict[str, None] = {}
    child_head: dict[str, None] = {}
    try:
        for rec in read_records(args.source, args.root):
            row, children = split(rec, args)
            head.update(dict.fromkeys(row))
            for c in children:
                child_head.update(dict.fromkeys(c))

        # Pass 2: read again and write. Memory stays flat for JSON Lines input.
        def rows():
            for rec in read_records(args.source, args.root):
                yield split(rec, args)[0]

        n = write_csv(args.target, list(head), rows(), args)
        print(f"{args.target}: {n} rows, {len(head)} columns")
        if args.explode:
            child_path = args.target.with_name(f"{args.target.stem}_{args.explode}.csv")

            def child_rows():
                for rec in read_records(args.source, args.root):
                    yield from split(rec, args)[1]

            m = write_csv(child_path, list(child_head), child_rows(), args)
            print(f"{child_path}: {m} rows, {len(child_head)} columns")
    except (FlattenError, json.JSONDecodeError, KeyError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
