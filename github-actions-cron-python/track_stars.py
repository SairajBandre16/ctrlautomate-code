import csv
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPOS = ["astral-sh/uv", "microsoft/playwright-python", "n8n-io/n8n"]
OUT_FILE = Path(__file__).parent / "data" / "stars.csv"


def fetch_stars(repo: str) -> int:
    request = urllib.request.Request(
        f"https://api.github.com/repos/{repo}",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "star-tracker"},
    )
    token = os.getenv("GITHUB_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)["stargazers_count"]


def main() -> int:
    OUT_FILE.parent.mkdir(exist_ok=True)
    new_file = not OUT_FILE.exists()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")

    with OUT_FILE.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["checked_at_utc", "repo", "stars"])
        for repo in REPOS:
            stars = fetch_stars(repo)
            writer.writerow([now, repo, stars])
            print(f"{repo}: {stars:,} stars")
    return 0


if __name__ == "__main__":
    sys.exit(main())
