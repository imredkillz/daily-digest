import html
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

# ======================= IMPOSTAZIONI =======================
NUM_HN = 10          # notizie di Hacker News nel digest del mattino
NUM_HN_SERA = 5      # notizie di Hacker News nell'aggiornamento serale
CANDIDATI_HN = 60    # quante notizie controllare prima di filtrare
KEYWORDS = []        # (solo Hacker News) tieni solo notizie con queste parole, es. ["rust", "python", "ai"]; vuoto = tutte
MIN_SCORE = 0        # scarta le notizie con meno punti di questi

CITTA = "Milano"     # nome mostrato nel messaggio
LAT, LON = 45.4642, 9.1900   # coordinate per il meteo

# Feed RSS o Atom: coppie (nome, indirizzo). Aggiungi o togli righe a piacere.
# Esempi che funzionano allo stesso modo:
#   un canale YouTube:  ("Nome", "https://www.youtube.com/feeds/videos.xml?channel_id=ID_CANALE")
#   un subreddit:       ("Nome", "https://www.reddit.com/r/NOME/.rss")
RSS_FEEDS = [
    ("ANSA", "https://www.ansa.it/sito/ansait_rss.xml"),
    ("Il Post", "https://www.ilpost.it/feed/"),
]
NUM_RSS = 3          # notizie per ogni feed nel digest del mattino
NUM_RSS_SERA = 2     # notizie per ogni feed nell'aggiornamento serale

# Notizie sull'intelligenza artificiale: un'unica sezione "AI" che mescola questi feed
AI_FEEDS = [
    ("OpenAI", "https://openai.com/news/rss.xml"),
    ("Google DeepMind", "https://deepmind.google/blog/rss.xml"),
    ("Hugging Face", "https://huggingface.co/blog/feed.xml"),
    ("TechCrunch", "https://techcrunch.com/category/artificial-intelligence/feed/"),
    ("The Verge", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"),
    ("MIT Technology Review", "https://www.technologyreview.com/topic/artificial-intelligence/feed"),
]
NUM_AI = 6           # notizie AI nel digest del mattino
NUM_AI_SERA = 3      # notizie AI nell'aggiornamento serale
NUM_AI_PER_FEED = 2  # quante notizie prendere al massimo da ogni feed

# Progetti GitHub di cui vuoi sapere le nuove versioni, nella forma "utente/repository"
# Esempio: RELEASE_REPOS = ["microsoft/vscode", "rust-lang/rust"]
RELEASE_REPOS = []
NUM_RELEASE = 2      # ultime versioni mostrate per ogni progetto

NUM_SETTIMANA = 10   # notizie nel riepilogo settimanale (le più commentate)

TRADUCI_TITOLI = True   # traduce in italiano i titoli di Hacker News; serve il secret DEEPL_API_KEY
TENTATIVI = 3        # quante volte riprovare se una fonte non risponde

SEEN_FILE = Path("seen.json")   # memoria delle notizie già inviate
MAX_CHARS = 3900     # lunghezza massima di un messaggio (Telegram accetta 4096)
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


def get(url, tentativi=None, **kw):
    """GET con nuovi tentativi in caso di errore."""
    tentativi = tentativi or TENTATIVI
    kw.setdefault("headers", HEADERS)
    kw.setdefault("timeout", 10)
    ultimo = None
    for n in range(tentativi):
        try:
            r = requests.get(url, **kw)
            r.raise_for_status()
            return r
        except Exception as e:
            ultimo = e
            if n < tentativi - 1:
                time.sleep(2 * (n + 1))
    raise ultimo


def carica_seen():
    try:
        return json.loads(SEEN_FILE.read_text(encoding="utf-8"))["seen"]
    except Exception:
        return []


def salva_seen(seen):
    SEEN_FILE.write_text(json.dumps({"seen": seen[-1000:]}, indent=1), encoding="utf-8")


def n_commenti(n):
    return f"{n} commento" if n == 1 else f"{n} commenti"


def linea(v):
    return (
        f'<a href="{html.escape(v["url"], quote=True)}">{html.escape(v["titolo"])}</a>'
        f'{v.get("extra", "")}'
    )


# ----------------------------- fonti -----------------------------

def meteo():
    r = get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": LAT,
            "longitude": LON,
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
            "timezone": "Europe/Rome",
            "forecast_days": 1,
        },
    )
    d = r.json()["daily"]
    tmin = round(d["temperature_2m_min"][0])
    tmax = round(d["temperature_2m_max"][0])
    pioggia = d["precipitation_probability_max"][0]
    desc = CODICI_METEO.get(d["weather_code"][0], "variabile")
    return f"{CITTA}: {desc}, {tmin}°–{tmax}°, probabilità di pioggia {pioggia}%"


def _item_hn(i):
    try:
        return get(f"{HN}/item/{i}.json", tentativi=2).json()
    except Exception:
        return None


def notizie_hn(seen, quante):
    ids = get(f"{HN}/topstories.json").json()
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
        voci.append({
            "key": key,
            "titolo": titolo,
            "url": it.get("url", discussione),
            "extra": f'\n   {it.get("score", 0)} punti · '
                     f'<a href="{discussione}">{n_commenti(it.get("descendants", 0))}</a>',
            "en": True,
        })
        if len(voci) == quante:
            break
    return voci


def notizie_settimana():
    """Le notizie di Hacker News più commentate negli ultimi 7 giorni."""
    da = int(time.time()) - 7 * 24 * 3600
    r = get(
        "https://hn.algolia.com/api/v1/search",
        params={"tags": "story", "numericFilters": f"created_at_i>{da}", "hitsPerPage": 100},
    )
    hits = sorted(r.json()["hits"], key=lambda h: h.get("num_comments") or 0, reverse=True)
    voci = []
    for h in hits:
        if not h.get("title"):
            continue
        discussione = f"https://news.ycombinator.com/item?id={h['objectID']}"
        voci.append({
            "titolo": h["title"],
            "url": h.get("url") or discussione,
            "extra": f'\n   {h.get("points") or 0} punti · '
                     f'<a href="{discussione}">{n_commenti(h.get("num_comments") or 0)}</a>',
            "en": True,
        })
        if len(voci) == NUM_SETTIMANA:
            break
    return voci


def notizie_rss(url, seen, quante, prefisso="", extra="", en=False):
    root = ET.fromstring(get(url).content)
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
        voci.append({"key": f"rss:{link}", "titolo": prefisso + titolo, "url": link, "extra": extra, "en": en})
        if len(voci) == quante:
            break
    return voci


# --------------------------- traduzione ---------------------------

def traduci(titoli):
    """Traduce in italiano con DeepL, solo se è presente il secret DEEPL_API_KEY."""
    chiave = os.environ.get("DEEPL_API_KEY")
    if not (TRADUCI_TITOLI and chiave and titoli):
        return titoli
    host = "api-free.deepl.com" if chiave.endswith(":fx") else "api.deepl.com"
    try:
        r = requests.post(
            f"https://{host}/v2/translate",
            headers={"Authorization": f"DeepL-Auth-Key {chiave}"},
            json={"text": titoli, "source_lang": "EN", "target_lang": "IT"},
            timeout=15,
        )
        r.raise_for_status()
        tradotti = [t["text"] for t in r.json()["translations"]]
        return tradotti if len(tradotti) == len(titoli) else titoli
    except Exception as e:
        log(f"traduzione non disponibile: {type(e).__name__}")
        return titoli


# ------------------- composizione e invio messaggi -------------------

def chunk_sezione(titolo, righe):
    """Divide una sezione in più blocchi se supera la lunghezza massima."""
    blocchi, corrente = [], []
    testata = f"<b>{html.escape(titolo)}</b>"
    lung = len(testata)
    for r in righe:
        if corrente and lung + len(r) + 2 > MAX_CHARS:
            blocchi.append(testata + "\n" + "\n\n".join(corrente))
            corrente = []
            testata = f"<b>{html.escape(titolo)} (segue)</b>"
            lung = len(testata)
        corrente.append(r)
        lung += len(r) + 2
    if corrente:
        blocchi.append(testata + "\n" + "\n\n".join(corrente))
    return blocchi


def impacchetta(iniziali, blocchi):
    """Raggruppa i blocchi in messaggi che non superano la lunghezza massima."""
    messaggi, corrente = [], list(iniziali)
    for b in blocchi:
        if corrente and len("\n\n".join(corrente + [b])) > MAX_CHARS:
            messaggi.append("\n\n".join(corrente))
            corrente = [b]
        else:
            corrente.append(b)
    if corrente:
        messaggi.append("\n\n".join(corrente))
    return messaggi


def invia(messaggi):
    token = os.environ.get("TELEGRAM_TOKEN")
    chat = os.environ.get("TELEGRAM_CHAT_ID")
    if not (token and chat):
        if os.environ.get("GITHUB_ACTIONS"):
            raise RuntimeError("Mancano i secret TELEGRAM_TOKEN e TELEGRAM_CHAT_ID")
        for m in messaggi:  # prova in locale: stampa invece di inviare
            print(m + "\n" + "-" * 40)
        return
    for n, testo in enumerate(messaggi):
        if n:
            time.sleep(1)
        try:
            r = requests.post(
                f"https://api.telegram.org/bot{token}/sendMessage",
                data={
                    "chat_id": chat,
                    "text": testo,
                    "parse_mode": "HTML",
                    "link_preview_options": json.dumps({"is_disabled": True}),
                },
                timeout=15,
            )
        except requests.RequestException:
            raise RuntimeError("Impossibile contattare Telegram") from None
        if not r.ok:
            raise RuntimeError(f"Telegram ha risposto {r.status_code}: {r.text}")


# ------------------------------ main ------------------------------

def main():
    modo = os.environ.get("DIGEST_MODE") or "mattina"
    if modo not in ("mattina", "sera", "settimanale"):
        raise SystemExit(f"Modo non valido: {modo}")
    sera = modo == "sera"
    seen = carica_seen()
    avvisi = []

    def prova(nome, f):
        try:
            return f()
        except Exception as e:
            log(f"{nome} non disponibile: {type(e).__name__}: {e}")
            avvisi.append(nome)
            return []

    oggi = datetime.now(ZoneInfo("Europe/Rome")).strftime("%d/%m/%Y")
    riga_meteo = None

    if modo == "settimanale":
        intestazione = f"<b>Riepilogo della settimana ({oggi})</b>"
        sezioni = [("Più commentate della settimana", prova("Hacker News", notizie_settimana))]
    else:
        intestazione = f"<b>Aggiornamento serale ({oggi})</b>" if sera else f"<b>Digest del {oggi}</b>"
        if not sera:
            try:
                riga_meteo = meteo()
            except Exception as e:
                log(f"meteo non disponibile: {type(e).__name__}: {e}")
                avvisi.append("meteo")
        versioni = []
        for repo in RELEASE_REPOS:
            versioni += prova(
                repo,
                lambda r=repo: notizie_rss(
                    f"https://github.com/{r}/releases.atom", seen, NUM_RELEASE, prefisso=f"{r.split('/')[-1]}: "
                ),
            )
        per_feed = [
            prova(
                nome,
                lambda u=url, n=nome: notizie_rss(
                    u, seen, NUM_AI_PER_FEED, extra=f"\n   {html.escape(n)}", en=True
                ),
            )
            for nome, url in AI_FEEDS
        ]
        ai = [lista[i] for i in range(NUM_AI_PER_FEED) for lista in per_feed if i < len(lista)]
        ai = ai[: NUM_AI_SERA if sera else NUM_AI]
        sezioni = [
            ("Nuove versioni", versioni),
            ("AI", ai),
            ("Hacker News", prova("Hacker News", lambda: notizie_hn(seen, NUM_HN_SERA if sera else NUM_HN))),
        ]
        for nome, url in RSS_FEEDS:
            sezioni.append(
                (nome, prova(nome, lambda u=url: notizie_rss(u, seen, NUM_RSS_SERA if sera else NUM_RSS)))
            )

    tutte = [v for _, voci in sezioni for v in voci]

    # traduzione dei soli titoli inglesi di Hacker News
    inglesi = [v for v in tutte if v.get("en")]
    if inglesi:
        for v, t in zip(inglesi, traduci([v["titolo"] for v in inglesi])):
            v["titolo"] = t

    if not tutte and modo != "mattina":
        log("Nessuna novità: niente da inviare.")
        return

    iniziali = [intestazione] + ([html.escape(riga_meteo)] if riga_meteo else [])
    blocchi = []
    for titolo, voci in sezioni:
        if voci:
            righe = [f"{n}. {linea(v)}" for n, v in enumerate(voci, 1)]
            blocchi += chunk_sezione(titolo, righe)
    if not tutte:
        blocchi.append("Nessuna nuova notizia oggi.")
    if avvisi:
        blocchi.append("⚠️ Non disponibile: " + ", ".join(avvisi))

    invia(impacchetta(iniziali, blocchi))

    if modo != "settimanale":  # il riepilogo settimanale non segna nulla come già visto
        salva_seen(seen + [v["key"] for v in tutte])


if __name__ == "__main__":
    main()
