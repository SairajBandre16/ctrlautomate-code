"""Embed every chunk once and save the vectors next to their metadata."""
import json
import time

import numpy as np
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

from chunks import load_chunks

embed = DefaultEmbeddingFunction()  # all-MiniLM-L6-v2 (ONNX), runs on the CPU, no API key

chunks = load_chunks("posts")
start = time.perf_counter()
vectors = np.array(embed([c["text"] for c in chunks]), dtype=np.float32)
print(f"Embedded {len(chunks)} chunks in {time.perf_counter() - start:.1f} s -> {vectors.shape}")

np.save("vectors.npy", vectors)
with open("chunks.json", "w", encoding="utf-8") as f:
    json.dump(chunks, f)
print(f"vectors.npy: {vectors.nbytes / 1024:.0f} KiB")
