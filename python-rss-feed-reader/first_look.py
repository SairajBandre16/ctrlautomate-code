import feedparser

d = feedparser.parse("https://pypi.org/rss/project/requests/releases.xml")
print(d.version, d.status, d.bozo, d.feed.title)
for e in d.entries[:3]:
    print(e.title, e.link, e.get("id"), e.published)
