"""Export every item from a cursor-paginated API to JSON Lines, resumable.

python export_all.py http://127.0.0.1:8765/v1/cursor items.jsonl
Run it again after a crash: it continues from the last saved cursor.
"""
import argparse
import json
import os
import sys
from pathlib import Path

from paginate import PaginationError, by_cursor, make_session


def save_state(path: Path, state: dict) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state), encoding="utf-8")
    os.replace(tmp, path)  # atomic: the old or the new file, never half of one


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("out", type=Path)
    ap.add_argument("--limit", type=int, default=100)
    ap.add_argument("--crash-after", type=int, default=0, help="testing: fail after N pages")
    args = ap.parse_args()

    state_file = args.out.with_suffix(".state.json")
    state = json.loads(state_file.read_text()) if state_file.exists() else {}
    if state.get("done"):
        print(f"{args.out} is complete; delete {state_file} to export again")
        return 0

    seen = set()
    if args.out.exists() and state:  # resume: ids already written
        with args.out.open(encoding="utf-8") as f:
            seen = {json.loads(line)["id"] for line in f if line.strip()}
    elif args.out.exists():
        args.out.unlink()  # no state: old output from a finished or foreign run

    cursor = state.get("cursor")
    print(f"start: {len(seen)} items on disk, cursor={'yes' if cursor else 'none'}")

    def remember(data: dict):
        nonlocal cursor
        cursor = data.get("next_cursor")
        return cursor

    session = make_session(os.environ.get("API_TOKEN"))
    pages = 0
    try:
        with args.out.open("a", encoding="utf-8") as f:
            for page in by_cursor(session, args.url, {"limit": args.limit},
                                  next_cursor=remember, cursor=cursor):
                new = [item for item in page if item["id"] not in seen]
                for item in new:
                    f.write(json.dumps(item, ensure_ascii=False) + "\n")
                    seen.add(item["id"])
                f.flush()
                os.fsync(f.fileno())  # items on disk before the cursor moves on
                save_state(state_file, {"cursor": cursor, "done": cursor is None})
                pages += 1
                if args.crash_after and pages == args.crash_after:
                    raise RuntimeError("simulated crash")
    except (PaginationError, RuntimeError, OSError) as e:
        print(f"stopped after {pages} pages: {e}", file=sys.stderr)
        print(f"run the same command again to resume ({len(seen)} items saved)", file=sys.stderr)
        return 1
    print(f"done: {len(seen)} items in {args.out} ({pages} pages this run)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
