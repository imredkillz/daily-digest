import requests

NUM = 10  # quante notizie vuoi ricevere (consigliato: fino a 20)

API = "https://hacker-news.firebaseio.com/v0"
ids = requests.get(f"{API}/topstories.json", timeout=10).json()[:NUM]

righe = []
for n, i in enumerate(ids, 1):
    item = requests.get(f"{API}/item/{i}.json", timeout=10).json()
    if not item or "title" not in item:
        continue
    url = item.get("url", f"https://news.ycombinator.com/item?id={i}")
    righe.append(f"{n}. {item['title']}\n{url}")

testo = f"Top {NUM} di oggi\n\n" + "\n\n".join(righe)
print(testo[:4000])  # Telegram accetta messaggi fino a 4096 caratteri
