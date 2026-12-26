import requests

s = requests.Session()
print(s.head("http://127.0.0.1:8800/old").status_code)             # 301
print(s.request("HEAD", "http://127.0.0.1:8800/old").status_code)  # 200
print(requests.get("http://127.0.0.1:8800/old").status_code)       # 200
