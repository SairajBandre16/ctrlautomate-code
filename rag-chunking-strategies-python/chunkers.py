"""Five ways to cut a document into chunks for RAG. Standard library only (semantic needs an embed function)."""
import re
from collections.abc import Callable

import numpy as np

SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])")


def fixed(text: str, size: int = 800, overlap: int = 0) -> list[str]:
    """Every `size` characters, no matter where words or sentences end."""
    step = size - overlap
    return [text[i:i + size] for i in range(0, max(len(text) - overlap, 1), step)]


def recursive(text: str, size: int = 800, overlap: int = 0,
              seps: tuple[str, ...] = ("\n\n", "\n", ". ", " ")) -> list[str]:
    """Split on the biggest separator that works (paragraph, line, sentence, word), then pack pieces up to `size`."""
    pieces = _split(text, size, seps)
    chunks, current = [], ""
    for piece in pieces:
        if current and len(current) + len(piece) > size:
            chunks.append(current.strip())
            current = current[-overlap:] if overlap else ""  # carry the tail into the next chunk
        current += piece
    if current.strip():
        chunks.append(current.strip())
    return chunks


def _split(text: str, size: int, seps: tuple[str, ...]) -> list[str]:
    if len(text) <= size or not seps:
        return [text]
    sep, rest = seps[0], seps[1:]
    parts = text.split(sep)
    out = []
    for i, part in enumerate(parts):
        part += sep if i < len(parts) - 1 else ""  # keep the separator so packing can rejoin
        out.extend(_split(part, size, rest) if len(part) > size else [part])
    return out


def sentences(text: str, max_words: int = 150) -> list[str]:
    """Whole sentences, packed until the next one would pass `max_words`."""
    chunks, current, words = [], [], 0
    for s in SENTENCE_END.split(" ".join(text.split())):
        n = len(s.split())
        if current and words + n > max_words:
            chunks.append(" ".join(current))
            current, words = [], 0
        current.append(s)
        words += n
    if current:
        chunks.append(" ".join(current))
    return chunks


def by_heading(text: str, title: str, max_words: int = 150) -> list[str]:
    """One section per H2/H3, long sections cut by sentences; every chunk starts with 'Title > Heading:'."""
    chunks = []
    for section in re.split(r"^(?=#{2,3} )", text, flags=re.M):
        heading, _, body = section.partition("\n")
        if not heading.startswith("#"):  # text before the first heading
            heading, body = "Introduction", section
        prefix = f"{title} > {heading.lstrip('# ').strip()}: "
        chunks += [prefix + c for c in sentences(body, max_words) if c.strip()]
    return chunks


def semantic(text: str, embed: Callable[[list[str]], list], percentile: float = 80,
             max_words: int = 250) -> list[str]:
    """Cut where the next sentence is least similar to the one before (the biggest topic jumps)."""
    sents = SENTENCE_END.split(" ".join(text.split()))
    if len(sents) < 3:
        return [" ".join(sents)]
    vecs = np.array(embed(sents))
    distance = 1 - np.sum(vecs[:-1] * vecs[1:], axis=1)  # vectors are unit length: dot = cosine
    cut_after = set(np.flatnonzero(distance > np.percentile(distance, percentile)))
    chunks, current = [], []
    for i, s in enumerate(sents):
        current.append(s)
        if i in cut_after or sum(len(x.split()) for x in current) >= max_words:
            chunks.append(" ".join(current))
            current = []
    if current:
        chunks.append(" ".join(current))
    return chunks
