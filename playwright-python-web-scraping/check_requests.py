import requests
from bs4 import BeautifulSoup

html = requests.get("https://quotes.toscrape.com/js/", timeout=10).text
soup = BeautifulSoup(html, "html.parser")
print(len(soup.select("div.quote")))   # 0
