# /// script
# requires-python = ">=3.14"
# dependencies = [
#     "requests>=2.34.2",
#     "rich>=15.0.0",
# ]
# ///
import requests
from rich import print

data = requests.get("https://api.github.com/repos/astral-sh/uv", timeout=10).json()
print(f"[bold]uv[/bold] has [green]{data['stargazers_count']:,}[/green] GitHub stars")
