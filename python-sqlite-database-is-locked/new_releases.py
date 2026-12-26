"""Print only the lines of a file that this script has not printed before."""
import sys

from state_db import mark_seen, open_db, set_state, utcnow, write

lines = [line.strip() for line in open(sys.argv[1], encoding="utf-8") if line.strip()]

with open_db("state.db") as con:
    with write(con):
        new = mark_seen(con, "releases", lines)
        set_state(con, "last_run", {"at": utcnow(), "checked": len(lines), "new": len(new)})

for item in new:
    print("NEW:", item)
print(f"{len(new)} new of {len(lines)}")
