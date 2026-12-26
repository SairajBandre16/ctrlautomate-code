"""Keep a Chroma collection in sync with a folder of posts, then search it."""
import hashlib
import sys

import chromadb

from chunks import load_chunks

client = chromadb.PersistentClient(path="chroma_db")  # a folder on disk, no server to run
posts = client.get_or_create_collection(
    name="posts",
    configuration={"hnsw": {"space": "cosine"}},  # the default is l2, and it can't be changed later
)


def sync(folder: str = "posts") -> None:
    chunks = {c["id"]: c for c in load_chunks(folder)}
    for c in chunks.values():
        c["hash"] = hashlib.sha256(c["text"].encode()).hexdigest()[:16]

    stored = posts.get(include=["metadatas"])  # ids and metadata only, no vectors
    old = {i: m["hash"] for i, m in zip(stored["ids"], stored["metadatas"])}

    changed = [c for i, c in chunks.items() if old.get(i) != c["hash"]]
    gone = [i for i in old if i not in chunks]

    if changed:  # only these get embedded again
        posts.upsert(
            ids=[c["id"] for c in changed],
            documents=[c["text"] for c in changed],
            metadatas=[{k: c[k] for k in ("slug", "category", "heading", "hash")} for c in changed],
        )
    if gone:  # chunks of deleted or shortened posts
        posts.delete(ids=gone)
    print(f"{len(changed)} embedded, {len(gone)} deleted, {posts.count()} in the collection")


def ask(query: str, category: str | None = None, k: int = 3) -> None:
    result = posts.query(
        query_texts=[query],
        n_results=k,
        where={"category": category} if category else None,
    )
    for meta, dist in zip(result["metadatas"][0], result["distances"][0]):
        print(f"{1 - dist:.3f}  {meta['slug']}  >  {meta['heading']}")  # cosine distance -> similarity


if __name__ == "__main__":
    if sys.argv[1] == "sync":
        sync()
    else:
        ask(sys.argv[2], category=sys.argv[3] if len(sys.argv) > 3 else None)
