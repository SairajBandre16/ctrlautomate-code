"""Compare two CSV files by key: added, removed and changed rows, plus added or removed columns.

    python csv_compare.py old.csv new.csv --key sku
    python csv_compare.py old.csv new.csv --key sku --strip --numbers --ignore updated_at
    python csv_compare.py old.csv new.csv --key order_id --key line --out changes.csv --json diff.json

Exit code: 0 no differences, 1 differences found, 2 error (like diff). Standard library only.
"""
import argparse
import csv
import gc
import json
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path


class CsvError(Exception):
    pass


def normalise(value: str, strip: bool, numbers: bool, decimal: str = ".") -> str:
    if strip:
        value = " ".join(value.split())  # trim ends, collapse inner runs of spaces
    if numbers and value.strip():
        thousands = "," if decimal == "." else "."
        text = value.strip().replace(thousands, "").replace(decimal, ".")
        try:
            num = Decimal(text)
        except InvalidOperation:
            return value  # not a number: compare as text
        if num.is_finite():
            value = format(num.normalize(), "f")  # "19.90", "19.9" -> "19.9"; "1,200" -> "1200"
    return value


def read_rows(path: Path, keys: list[str], delimiter: str):
    """Yield the header, then (key, row, line) for every data row.

    Raises CsvError on problems a diff would otherwise hide.
    """
    with open(path, newline="", encoding="utf-8-sig") as f:  # utf-8-sig drops an Excel BOM
        reader = csv.reader(f, delimiter=delimiter)
        header = next(reader, [])
        if not header:
            raise CsvError(f"{path}: file is empty")
        missing = [k for k in keys if k not in header]
        if missing:
            raise CsvError(f"{path}: key column(s) {missing} not in header {header}")
        if len(set(header)) != len(header):
            raise CsvError(f"{path}: duplicate column names in header {header}")
        yield header
        key_idx = [header.index(k) for k in keys]
        width = len(header)
        for row in reader:
            if len(row) != width:
                if not row:
                    continue  # blank line
                raise CsvError(f"{path} line {reader.line_num}: {len(row)} fields, header has {width}")
            yield tuple(row[i].strip() for i in key_idx), row, reader.line_num


def compare(old_path: Path, new_path: Path, keys: list[str], ignore: set[str] = frozenset(),
            strip: bool = False, numbers: bool = False, decimal: str = ".", delimiter: str = ",") -> dict:
    old_rows = read_rows(old_path, keys, delimiter)
    old_header = next(old_rows)
    old: dict[tuple, tuple[list, int]] = {}
    for key, row, line in old_rows:
        if key in old:
            raise CsvError(f"{old_path} line {line}: duplicate key {'/'.join(key)}, first seen on line {old[key][1]}")
        old[key] = (row, line)

    new_rows = read_rows(new_path, keys, delimiter)
    new_header = next(new_rows)
    # (name, index in old, index in new) for every column both files share
    compared = [(c, old_header.index(c), new_header.index(c)) for c in old_header
                if c in new_header and c not in ignore and c not in keys]
    loose = strip or numbers
    result = {
        "columns_added": [c for c in new_header if c not in old_header],
        "columns_removed": [c for c in old_header if c not in new_header],
        "added": [], "removed": [], "changed": [], "unchanged": 0,
    }
    seen: set[tuple] = set()
    for key, row, line in new_rows:
        if key in seen:
            raise CsvError(f"{new_path} line {line}: duplicate key {'/'.join(key)}, already seen above")
        seen.add(key)
        before = old.pop(key, None)  # whatever is left in `old` at the end was removed
        if before is None:
            result["added"].append({"key": list(key), "row": dict(zip(new_header, row, strict=True))})
            continue
        diffs = {}
        for col, i, j in compared:
            a, b = before[0][i], row[j]
            if a != b and (not loose or normalise(a, strip, numbers, decimal) != normalise(b, strip, numbers, decimal)):
                diffs[col] = [a, b]
        if diffs:
            result["changed"].append({"key": list(key), "changes": diffs})
        else:
            result["unchanged"] += 1
    for key, (row, _line) in old.items():
        result["removed"].append({"key": list(key), "row": dict(zip(old_header, row, strict=True))})
    return result


def has_differences(result: dict) -> bool:
    return any(result[k] for k in ("added", "removed", "changed", "columns_added", "columns_removed"))


def summary(result: dict, keys: list[str], limit: int = 20) -> str:
    def name(key: list[str]) -> str:
        return ", ".join(f"{k}={v}" for k, v in zip(keys, key, strict=True))

    lines = [f"{len(result['added'])} added, {len(result['removed'])} removed, "
             f"{len(result['changed'])} changed, {result['unchanged']} unchanged"]
    for label in ("columns_added", "columns_removed"):
        if result[label]:
            lines.append(f"{label.replace('_', ' ')}: {', '.join(result[label])}")
    for label, sign in (("added", "+"), ("removed", "-")):
        for item in result[label][:limit]:
            lines.append(f"{sign} {name(item['key'])}")
    for item in result["changed"][:limit]:
        parts = [f"{col}: {a!r} -> {b!r}" for col, (a, b) in item["changes"].items()]
        lines.append(f"~ {name(item['key'])}  " + "; ".join(parts))
    hidden = sum(max(0, len(result[k]) - limit) for k in ("added", "removed", "changed"))
    if hidden:
        lines.append(f"... and {hidden} more (use --out or --json for everything)")
    return "\n".join(lines)


def write_changes_csv(result: dict, keys: list[str], path: Path) -> None:
    """One line per change, easy to open in Excel or load into a database."""
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([*keys, "change", "column", "old", "new"])
        for item in result["added"]:
            w.writerow([*item["key"], "added", "", "", ""])
        for item in result["removed"]:
            w.writerow([*item["key"], "removed", "", "", ""])
        for item in result["changed"]:
            for col, (a, b) in item["changes"].items():
                w.writerow([*item["key"], "changed", col, a, b])


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Compare two CSV files by key column(s).")
    p.add_argument("old", type=Path)
    p.add_argument("new", type=Path)
    p.add_argument("--key", action="append", required=True, help="key column (repeat for a composite key)")
    p.add_argument("--ignore", action="append", default=[], help="column to leave out of the comparison")
    p.add_argument("--strip", action="store_true", help="ignore leading, trailing and repeated spaces")
    p.add_argument("--numbers", action="store_true", help="compare numbers by value: 19.90 equals 19.9")
    p.add_argument("--decimal-comma", action="store_true", help="with --numbers: 9,90 is nine point nine")
    p.add_argument("--delimiter", default=",", help="field separator, e.g. ';' or tab ('\\t')")
    p.add_argument("--out", type=Path, help="write every change to this CSV file")
    p.add_argument("--json", type=Path, help="write the full result to this JSON file")
    args = p.parse_args(argv)
    delimiter = "\t" if args.delimiter in ("\\t", "tab") else args.delimiter
    decimal = "," if args.decimal_comma else "."

    gc.disable()  # a million small lists and no reference cycles: the cycle collector only costs time
    try:
        result = compare(args.old, args.new, args.key, set(args.ignore), args.strip, args.numbers, decimal, delimiter)
    except (CsvError, OSError, UnicodeDecodeError, csv.Error) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(summary(result, args.key))
    if args.out:
        write_changes_csv(result, args.key, args.out)
    if args.json:
        args.json.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return 1 if has_differences(result) else 0


if __name__ == "__main__":
    sys.exit(main())
