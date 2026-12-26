import requests

url = "https://example.com/export.csv"
with requests.get(url, stream=True, timeout=(10, 30)) as r:
    r.raise_for_status()  # without this, a 404 page is saved as export.csv
    with open("export.csv", "wb") as f:
        for chunk in r.iter_content(chunk_size=1024 * 1024):  # 1 MiB
            f.write(chunk)
