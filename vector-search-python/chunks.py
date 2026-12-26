"""Split Markdown/MDX posts into small text chunks for embedding."""
import re
from pathlib import Path

MAX_WORDS = 150  # all-MiniLM-L6-v2 reads at most 256 tokens, roughly 180 English words


def clean(text: str) -> str:
    text = re.sub(r"```.*?```", " ", text, flags=re.S)     # code blocks
    text = re.sub(r"<[A-Z][^>]*?/>", " ", text, flags=re.S)  # MDX components like <Figure ... />
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)    # [link text](url) -> link text
    text = re.sub(r"[`*_>|#]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def split_words(text: str, max_words: int = MAX_WORDS) -> list[str]:
    """Split on sentence ends so no piece is longer than max_words."""
    pieces, current = [], []
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        words = sentence.split()
        if current and len(current) + len(words) > max_words:
            pieces.append(" ".join(current))
            current = []
        current.extend(words)
    if current:
        pieces.append(" ".join(current))
    return pieces


def chunk_post(path: Path) -> list[dict]:
    raw = path.read_text(encoding="utf-8")
    _, frontmatter, body = raw.split("---", 2)
    title = re.search(r'^title:\s*"(.+)"', frontmatter, re.M).group(1)
    category = re.search(r'^category:\s*"(.+)"', frontmatter, re.M).group(1)
    chunks = []
    # The intro has no heading, so call it "Introduction"
    for i, section in enumerate(re.split(r"^## ", body, flags=re.M)):
        heading, _, text = section.partition("\n") if i else ("Introduction", "", section)
        for n, piece in enumerate(split_words(clean(text))):
            chunks.append({
                "id": f"{path.stem}#{i}-{n}",
                "slug": path.stem,
                "category": category,
                "heading": heading.strip(),
                # Prefix the title and heading: a chunk on its own often doesn't say what it is about
                "text": f"{title}. {heading.strip()}. {piece}",
            })
    return chunks


def load_chunks(folder: str = "posts") -> list[dict]:
    return [c for p in sorted(Path(folder).glob("*.mdx")) for c in chunk_post(p)]
