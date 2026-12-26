"""Compare chunking strategies: same posts, same questions, same embedding model, only the chunker changes."""
import hashlib
import pickle
import re
from pathlib import Path

import numpy as np
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

import chunkers
from corpus import load_posts
from questions import QUESTIONS

embed_fn = DefaultEmbeddingFunction()  # all-MiniLM-L6-v2, runs locally on the CPU
CACHE = Path("embed_cache.pkl")         # re-runs only embed chunks they haven't seen
cache = pickle.loads(CACHE.read_bytes()) if CACHE.exists() else {}


def embed(texts: list[str]) -> np.ndarray:
    keys = [hashlib.sha1(t.encode()).hexdigest() for t in texts]
    todo = list({k: t for k, t in zip(keys, texts) if k not in cache}.items())
    for i in range(0, len(todo), 64):
        batch = todo[i:i + 64]
        for (k, _), vec in zip(batch, embed_fn([t for _, t in batch])):
            cache[k] = np.asarray(vec, dtype=np.float32)
    return np.array([cache[k] for k in keys])


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).lower()


STRATEGIES = {
    "fixed 1000": lambda p: chunkers.fixed(p["text"], 1000),
    "fixed 1000 + 200 overlap": lambda p: chunkers.fixed(p["text"], 1000, 200),
    "recursive 1000": lambda p: chunkers.recursive(p["text"], 1000),
    "sentences 150 words": lambda p: chunkers.sentences(p["text"], 150),
    "headings 150 words": lambda p: chunkers.by_heading(p["text"], p["title"], 150),
    "semantic p80": lambda p: chunkers.semantic(p["text"], embed, 80),
}


def evaluate(make_chunks, k: int = 5) -> dict:
    chunks = [c for post in load_posts() for c in make_chunks(post) if c.strip()]
    scores = embed([q for q, _ in QUESTIONS]) @ embed(chunks).T  # cosine: vectors are unit length
    found = hit1 = hitk = rr = 0
    context = []
    for (_, evidence), row in zip(QUESTIONS, scores):
        good = {i for i, c in enumerate(chunks) if norm(evidence) in norm(c)}
        found += bool(good)  # False when a boundary cut the evidence in two
        top = np.argsort(-row)[:10]
        rank = next((r for r, i in enumerate(top, 1) if i in good), None)
        if rank:
            rr += 1 / rank
            hit1 += rank == 1
            hitk += rank <= k
        context.append(sum(len(chunks[i].split()) for i in top[:k]))  # what the LLM would read
    n = len(QUESTIONS)
    return {"chunks": len(chunks), "found": found / n, "hit@1": hit1 / n, "hit@k": hitk / n,
            "mrr": rr / n, "context_words": np.mean(context)}


if __name__ == "__main__":
    print(f"{'strategy':26} {'chunks':>6} {'found':>6} {'hit@1':>6} {'hit@5':>6} {'MRR':>5} {'words@5':>7}")
    for name, make_chunks in STRATEGIES.items():
        r = evaluate(make_chunks)
        print(f"{name:26} {r['chunks']:6} {r['found']:6.0%} {r['hit@1']:6.0%} {r['hit@k']:6.0%} "
              f"{r['mrr']:5.2f} {r['context_words']:7.0f}")
    CACHE.write_bytes(pickle.dumps(cache))
