"""Load Markdown/MDX posts as plain text: headings and paragraphs kept, code and MDX removed."""
import re
from pathlib import Path


def clean(body: str) -> str:
    body = re.sub(r"```.*?```", "", body, flags=re.S)           # code blocks
    body = re.sub(r"<[A-Z][^>]*?/>", "", body, flags=re.S)       # <Figure ... />
    body = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", body)        # [text](url) -> text
    body = re.sub(r"^\|[-| ]+\|$", "", body, flags=re.M)        # table separator rows
    body = body.replace("|", " ").replace("**", "").replace("`", "")
    body = re.sub(r"^> ", "", body, flags=re.M)
    body = re.sub(r"[ \t]+", " ", body)
    return re.sub(r"\n{3,}", "\n\n", body).strip()


def load_posts(folder: str = "posts") -> list[dict]:
    posts = []
    for path in sorted(Path(folder).glob("*.mdx")):
        _, front, body = path.read_text(encoding="utf-8").split("---", 2)
        title = re.search(r'^title:\s*"(.+)"', front, re.M).group(1)
        posts.append({"slug": path.stem, "title": title, "text": clean(body)})
    return posts
