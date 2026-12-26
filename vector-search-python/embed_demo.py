"""Turn sentences into vectors and compare them."""
import numpy as np
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

embed = DefaultEmbeddingFunction()  # downloads all-MiniLM-L6-v2 (79 MB) on first use

sentences = [
    "How do I stop a cron job from running twice?",
    "Use a lock file so only one copy of the script runs.",
    "Prevent overlapping executions of a scheduled task.",
    "The best way to bake sourdough bread at home.",
]
vectors = np.array(embed(sentences))
print(vectors.shape, vectors.dtype)              # one row of 384 numbers per sentence
print(np.linalg.norm(vectors, axis=1).round(3))  # already length 1

similarity = vectors @ vectors.T                 # dot product = cosine for unit vectors
for s, score in zip(sentences[1:], similarity[0, 1:]):
    print(f"{score:.3f}  {s}")
