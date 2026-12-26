"""Vector search with NumPy: one matrix product, then the top k rows."""
import json
import sys

import numpy as np
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

embed = DefaultEmbeddingFunction()
vectors = np.load("vectors.npy")
with open("chunks.json", encoding="utf-8") as f:
    chunks = json.load(f)

# Normalise once, so a dot product is the cosine similarity
vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)


def search(query: str, k: int = 3) -> list[tuple[float, dict]]:
    q = np.asarray(embed([query])[0], dtype=np.float32)
    q /= np.linalg.norm(q)
    scores = vectors @ q                            # cosine similarity with every chunk
    top = np.argpartition(-scores, k - 1)[:k]       # k best, unordered, O(n)
    top = top[np.argsort(-scores[top])]             # order just those k
    return [(float(scores[i]), chunks[i]) for i in top]


if __name__ == "__main__":
    query = " ".join(sys.argv[1:])
    for score, c in search(query):
        print(f"{score:.3f}  {c['slug']}  >  {c['heading']}")
