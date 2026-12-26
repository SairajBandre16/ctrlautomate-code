import requests

session = requests.Session()
urls = [f"http://127.0.0.1:8001/item/{i}" for i in range(200)]
results = [session.get(url, timeout=10).status_code for url in urls]
