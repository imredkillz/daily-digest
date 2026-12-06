import html
import json
import re
import sys
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

# ======================= IMPOSTAZIONI =======================
NUM_HN = 10          # quante notizie di Hacker News vuoi ricevere
CANDIDATI_HN = 60    # quante notizie controllare prima di filtrare
KEYWORDS = []        # (solo per Hacker News) tieni solo notizie con queste parole, es. ["rust", "python", "ai"]; vuoto = tutte
MIN_SCORE = 0        # scarta le notizie con meno punti di questi

CITTA = "Milano"     # nome mostrato nel messaggio
LAT, LON = 45.4642, 9.1900   # coordinate per il meteo

RSS_FEEDS = [        # (nome, indirizzo del feed); aggiungi o togli righe a piacere
    ("ANSA", "https://www.ansa.it/sito/ansait_rss.xml"),
    ("Il Post", "https://www.ilpost.it/feed/"),
]
NUM_RSS = 3          # notizie per ogni feed RSS

SEEN_FILE = Path("seen.json")   # memoria delle notizie già inviate
MAX_CHARS = 3900     # Telegram accetta al massimo 4096 caratteri
# ============================================================

HN = "https://hacker-news.firebaseio.com/v0"
HEADERS = {"User-Agent": "daily-digest/1.0"}

CODICI_METEO = {
    0: "sereno", 1: "prevalentemente sereno", 2: "parzialmente nuvoloso", 3: "nuvoloso",
    45: "nebbia", 48: "nebbia", 51: "pioggerella", 53: "pioggerella", 55: "pioggerella",
    56: "pioggerella gelata", 57: "pioggerella gelata", 61: "pioggia debole",
    63: "pioggia", 65: "pioggia forte", 66: "pioggia gelata", 67: "pioggia gelata",
    71: "neve debole", 73: "neve", 75: "neve forte", 77: "granelli di neve",
    80: "rovesci", 81: "rovesci", 82: "rovesci forti", 85: "rovesci di neve",
    86: "rovesci di neve", 95: "temporale", 96: "temporale con grandine",
    99: "temporale con grandine",
}


def log(msg):
    print(msg, file=sys.stderr)


def carica_seen():
    try:
        return json.loads(SEEN_FILE.read_text(encoding="utf-8"))["seen"]
    except Exception:
        return []


def salva_seen(seen):
    SEEN_FILE.write_text(json.dumps({"seen": seen[-1000:]}, indent=1), encoding="utf-8")


def meteo():
    r = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": LAT,
            "longitude": LON,
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
            "timezone": "Europe/Rome",
            "forecast_days": 1,
        },
        headers=HEADERS,
        timeout=10,
    )
    r.raise_for_status()
    d = r.json()["daily"]
    tmin = round(d["temperature_2m_min"][0])
    tmax = round(d["temperature_2m_max"][0])
    pioggia = d["precipitation_probability_max"][0]
    desc = CODICI_METEO.get(d["weather_code"][0], "variabile")
    return f"{CITTA}: {desc}, {tmin}°–{tmax}°, probabilità di pioggia {pioggia}%"


def _item_hn(i):
    try:
        return requests.get(f"{HN}/item/{i}.json", headers=HEADERS, timeout=10).json()
    except Exception:
        return None


def notizie_hn(seen):
    ids = requests.get(f"{HN}/topstories.json", headers=HEADERS, timeout=10).json()
    with ThreadPoolExecutor(10) as ex:
        items = list(ex.map(_item_hn, ids[:CANDIDATI_HN]))
    voci = []
    for it in items:
        if not it or "title" not in it or it.get("dead") or it.get("deleted"):
            continue
        key = f"hn:{it['id']}"
        titolo = it["title"]
        if key in seen or it.get("score", 0) < MIN_SCORE:
            continue
        if KEYWORDS and not any(
            re.search(rf"\b{re.escape(k)}\b", titolo, re.I) for k in KEYWORDS
        ):
            continue
        discussione = f"https://news.ycombinator.com/item?id={it['id']}"
        url = it.get("url", discussione)
        n_com = it.get("descendants", 0)
        commenti = f"{n_com} commento" if n_com == 1 else f"{n_com} commenti"
        riga = (
            f'<a href="{html.escape(url, quote=True)}">{html.escape(titolo)}</a>\n'
            f'   {it.get("score", 0)} punti · <a href="{discussione}">{commenti}</a>'
        )
        voci.append((key, riga))
        if len(voci) == NUM_HN:
            break
    return voci


def notizie_rss(url, seen):
    r = requests.get(url, headers=HEADERS, timeout=10)
    r.raise_for_status()
    root = ET.fromstring(r.content)
    trovate = []
    for item in root.iter("item"):  # formato RSS
        trovate.append(((item.findtext("title") or "").strip(), (item.findtext("link") or "").strip()))
    if not trovate:  # formato Atom
        ns = "{http://www.w3.org/2005/Atom}"
        for e in root.iter(ns + "entry"):
            link = e.find(ns + "link")
            trovate.append(
                ((e.findtext(ns + "title") or "").strip(), link.get("href", "") if link is not None else "")
            )
    voci = []
    for titolo, link in trovate:
        if not titolo or not link or f"rss:{link}" in seen:
            continue
        riga = f'<a href="{html.escape(link, quote=True)}">{html.escape(titolo)}</a>'
        voci.append((f"rss:{link}", riga))
        if len(voci) == NUM_RSS:
            break
    return voci


def main():
    seen = carica_seen()
    avvisi = []

    try:
        riga_meteo = meteo()
    except Exception as e:
        log(f"meteo non disponibile: {e}")
        riga_meteo = None
        avvisi.append("meteo")

    sezioni = []
    try:
        sezioni.append(("Hacker News", notizie_hn(seen)))
    except Exception as e:
        log(f"Hacker News non disponibile: {e}")
        avvisi.append("Hacker News")
    for nome, url in RSS_FEEDS:
        try:
            sezioni.append((nome, notizie_rss(url, seen)))
        except Exception as e:
            log(f"{nome} non disponibile: {e}")
            avvisi.append(nome)

    oggi = datetime.now(ZoneInfo("Europe/Rome")).strftime("%d/%m/%Y")
    parti = [f"<b>Digest del {oggi}</b>"]
    if riga_meteo:
        parti.append(html.escape(riga_meteo))
    lunghezza = sum(len(p) + 2 for p in parti)

    inviati = []
    for titolo, voci in sezioni:
        righe = []
        for key, riga in voci:
            testo_riga = f"{len(righe) + 1}. {riga}"
            if lunghezza + len(testo_riga) + 2 > MAX_CHARS:
                break
            righe.append(testo_riga)
            inviati.append(key)
            lunghezza += len(testo_riga) + 2
        if righe:
            parti.append(f"<b>{html.escape(titolo)}</b>\n" + "\n\n".join(righe))

    if not inviati:
        parti.append("Nessuna nuova notizia oggi.")
    if avvisi:
        parti.append("⚠️ Non disponibile: " + ", ".join(avvisi))

    salva_seen(seen + inviati)
    print("\n\n".join(parti))


if __name__ == "__main__":
    main()
