import logging
from paginate import by_cursor, by_offset, by_page_number, make_session, unique_items

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
API = "http://127.0.0.1:8765"
s = make_session()

# Page numbers: per_page=500 is capped to 100 by the server, the loop still gets everything
items = list(unique_items(by_page_number(s, f"{API}/v1/page", {"per_page": 500})))
print("page numbers:", len(items), "items, first id", items[0]["id"], "last id", items[-1]["id"])

# Cursor in a nested field: tell the function where to find it
cursor_items = [i for page in by_cursor(s, f"{API}/v1/cursor", {"limit": 100},
                next_cursor=lambda d: d["next_cursor"] if d["has_more"] else None) for i in page]
print("cursor:", len(cursor_items), "items")

# Offset: stops on an empty page, steps by what actually came back
print("offset:", sum(len(p) for p in by_offset(s, f"{API}/v1/offset", {"limit": 250})), "items")
