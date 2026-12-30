"""Stream a CSV of any size and total columns per group, in constant memory.

Usage:
  python csv_totals.py orders.csv --group country --sum quantity --sum revenue=quantity*unit_price
"""
import argparse
import csv
import gzip
import sys
from collections import defaultdict
from decimal import Decimal, InvalidOperation

csv.field_size_limit(10 * 1024 * 1024)  # 10 MiB per field instead of the 128 KiB default


def open_text(path: str):
    opener = gzip.open if path.endswith(".gz") else open
    return opener(path, "rt", newline="", encoding="utf-8-sig")  # -sig drops an Excel BOM


def swallowed_rows(row: list[str], width: int) -> bool:
    """True if a quoted field holds lines that look like whole rows (an unclosed quote)."""
    return any("\n" in v and any(line.count(",") >= width - 1 for line in v.splitlines())
               for v in row)


def parse_sum(spec: str) -> tuple[str, list[str]]:
    """'quantity' -> ('quantity', ['quantity']); 'revenue=quantity*unit_price' -> product."""
    name, _, expr = spec.partition("=")
    return name, (expr or name).split("*")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("path")
    ap.add_argument("--group", required=True, help="column to group by")
    ap.add_argument("--sum", action="append", default=[], help="column, or name=col*col")
    ap.add_argument("--where", help="only rows where column=value")
    ap.add_argument("--max-bad", type=int, default=100, help="stop after this many bad rows")
    args = ap.parse_args()

    sums = [parse_sum(s) for s in args.sum]
    with open_text(args.path) as f:
        rows = csv.reader(f)
        header = next(rows)
        col = {name: i for i, name in enumerate(header)}
        wanted = {args.group} | {c for _, cols in sums for c in cols}
        if args.where:
            where_col, _, where_val = args.where.partition("=")
            wanted.add(where_col)
        missing = wanted - col.keys()
        if missing:
            sys.exit(f"unknown column(s): {', '.join(sorted(missing))}; header is {header}")

        g = col[args.group]
        plan = [(name, [col[c] for c in cols]) for name, cols in sums]
        w = col[where_col] if args.where else None
        counts: dict[str, int] = defaultdict(int)
        totals: dict[str, list[Decimal]] = defaultdict(lambda: [Decimal(0)] * len(plan))
        good = bad = 0

        for row in rows:
            if len(row) != len(header):
                bad += 1
                print(f"line {rows.line_num}: {len(row)} fields, expected {len(header)}",
                      file=sys.stderr)
                if bad >= args.max_bad:
                    sys.exit(f"stopped: {bad} bad rows")
                continue
            if swallowed_rows(row, len(header)):
                bad += 1
                print(f"line {rows.line_num}: a field holds whole rows (unclosed quote?)",
                      file=sys.stderr)
                continue
            if w is not None and row[w] != where_val:
                continue
            try:
                values = []
                for _, idx in plan:
                    v = Decimal(row[idx[0]])
                    for i in idx[1:]:
                        v *= Decimal(row[i])
                    values.append(v)
            except InvalidOperation:
                bad += 1
                print(f"line {rows.line_num}: not a number in {row}", file=sys.stderr)
                continue
            key = row[g]
            counts[key] += 1
            t = totals[key]
            for i, v in enumerate(values):
                t[i] += v
            good += 1

    out = csv.writer(sys.stdout)
    out.writerow([args.group, "rows", *(name for name, _ in plan)])
    for key in sorted(counts):
        out.writerow([key, counts[key], *totals[key]])
    print(f"{good} rows used, {bad} bad rows skipped", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
