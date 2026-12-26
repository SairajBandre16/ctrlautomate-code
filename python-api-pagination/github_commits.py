import time
from paginate import by_link_header, make_session, unique_items

s = make_session()                      # add token=os.environ["GITHUB_TOKEN"] for 5,000/hour
s.headers["Accept"] = "application/vnd.github+json"
url = "https://api.github.com/repos/OWNER/REPO/commits"
t = time.perf_counter()
commits = list(unique_items(by_link_header(s, url, {"per_page": 100}), key="sha"))
print(f"{len(commits)} commits, {time.perf_counter() - t:.2f} s")
print("newest:", commits[0]["sha"][:7], commits[0]["commit"]["message"].splitlines()[0][:50])
