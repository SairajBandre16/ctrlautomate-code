import chunkers

doc = """## Install

Run pip install requests. It needs Python 3.10 or newer.

## Retries

A 429 means slow down. Wait for the number of seconds in Retry-After, then try again. Give up after five attempts."""

for name, chunks in {
    "fixed(60)": chunkers.fixed(doc, 60),
    "recursive(60)": chunkers.recursive(doc, 60),
    "sentences(12)": chunkers.sentences(doc, 12),
    "by_heading(12)": chunkers.by_heading(doc, "Requests guide", 12),
}.items():
    print(name)
    for c in chunks:
        print("   ", repr(c))
