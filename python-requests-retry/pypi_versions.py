from http_session import make_session

session = make_session()

for package in ["requests", "urllib3", "tenacity"]:
    response = session.get(f"https://pypi.org/pypi/{package}/json")
    response.raise_for_status()
    info = response.json()["info"]
    print(f"{package:10} {info['version']:8} needs Python {info['requires_python']}")
