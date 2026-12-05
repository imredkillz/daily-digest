import requests

API = "https://hacker-news.firebaseio.com/v0"
ids = requests.get(f"{API}/topstories.json", timeout=10).json()[:5]

for i in ids:
    item = requests.get(f"{API}/item/{i}.json", timeout=10).json()
    url = item.get("url", f"https://news.ycombinator.com/item?id={i}")
    print(f"- [{item['title']}]({url})")
