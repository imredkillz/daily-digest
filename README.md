# Daily Digest

Un bot che ti manda su **Telegram** meteo e notizie, senza server e senza costi. Gira interamente su **GitHub Actions**.

## Cosa fa

Ricevi tre tipi di messaggio:

| Messaggio | Quando | Contenuto |
|-----------|--------|-----------|
| **Digest del mattino** | ogni giorno alle 8:00 | meteo, notizie sull'AI, notizie di Hacker News e dei feed RSS, più le nuove versioni dei progetti GitHub che scegli di seguire |
| **Aggiornamento serale** | ogni giorno alle 20:00 | solo le notizie nuove dal mattino; se non c'è niente, non arriva nulla |
| **Riepilogo della settimana** | domenica alle 10:00 | le notizie di Hacker News più commentate degli ultimi 7 giorni |

Tutti gli orari sono italiani e restano uguali anche con il cambio tra ora legale e ora solare.

Funzioni in più:

- **Nessun doppione:** ogni notizia viene inviata una volta sola.
- **Messaggi lunghi divisi:** se il digest supera il limite di Telegram, viene spezzato in più messaggi invece di tagliare le notizie.
- **Filtri:** puoi tenere solo le notizie di Hacker News che contengono certe parole o che hanno un punteggio minimo.
- **Nuovi tentativi:** se una fonte non risponde, il bot riprova prima di segnalarla come non disponibile.
- **Avviso di errore:** se qualcosa si rompe, ti arriva un messaggio su Telegram con il link all'esecuzione fallita.
- **Traduzione in italiano** dei titoli di Hacker News, opzionale (serve una chiave gratuita di DeepL).

## Esempi

I messaggi che ricevi su Telegram (con dati di esempio).

**Digest del mattino**

> **Digest del 07/12/2026**
>
> Milano: nuvoloso, 4°–10°, probabilità di pioggia 20%
>
> **AI**
> 1. [Titolo di esempio su un nuovo modello](https://huggingface.co/blog)
> Hugging Face
>
> 2. [Titolo di esempio su una ricerca](https://deepmind.google/blog)
> Google DeepMind
>
> 3. [Titolo di esempio su un prodotto](https://www.theverge.com)
> The Verge
>
> **Hacker News**
> 1. [Mostra HN: un piccolo editor di testo scritto in Rust](https://news.ycombinator.com)
> 412 punti · [186 commenti](https://news.ycombinator.com)
>
> 2. [Come funziona davvero un database a colonne](https://news.ycombinator.com)
> 298 punti · [74 commenti](https://news.ycombinator.com)
>
> 3. [Dieci anni di manutenzione di un progetto open source](https://news.ycombinator.com)
> 187 punti · [1 commento](https://news.ycombinator.com)
>
> **ANSA**
> 1. [Titolo di esempio dal feed ANSA](https://www.ansa.it)
> 2. [Un altro titolo di esempio](https://www.ansa.it)

**Riepilogo della settimana**

> **Riepilogo della settimana (13/12/2026)**
>
> **Più commentate della settimana**
> 1. [Perché i programmatori amano (e odiano) i fogli di calcolo](https://news.ycombinator.com)
> 903 punti · [612 commenti](https://news.ycombinator.com)
>
> 2. [Mostra HN: ho costruito un sistema operativo in un weekend](https://news.ycombinator.com)
> 745 punti · [398 commenti](https://news.ycombinator.com)
>
> 3. [Guida completa alle espressioni regolari](https://news.ycombinator.com)
> 560 punti · [241 commenti](https://news.ycombinator.com)

**Avviso di errore**

> ⚠️ Il digest non è stato inviato. Dettagli: https://github.com/utente/daily-digest/actions/runs/1234567890

## Come funziona

```
GitHub Actions (mattina, sera, domenica)
        │
        ▼
   digest.py ──► Open-Meteo (meteo)
        │   ├──► Hacker News e Algolia (notizie)
        │   ├──► Feed RSS e release GitHub
        │   └──► DeepL (traduzione, facoltativa)
        ▼
   Messaggi HTML ──► Telegram Bot API ──► la tua chat
        │
        ▼
   seen.json (notizie già inviate, salvato nel repository)
```

## File del progetto

| File | A cosa serve |
|------|--------------|
| `digest.py` | Raccoglie i dati, prepara i messaggi e li invia. Qui si cambiano le impostazioni. |
| `.github/workflows/digest.yml` | Dice a GitHub quando eseguire lo script. |
| `.github/dependabot.yml` | Ti avvisa quando le azioni usate nel workflow hanno un aggiornamento. |
| `seen.json` | Elenco delle notizie già inviate. Viene creato e aggiornato in automatico. |
| `LICENSE` | Licenza MIT. |

## Installazione

### 1. Crea il bot Telegram

1. In Telegram cerca **@BotFather** e scrivigli `/newbot`.
2. Scegli un nome e un username che finisca con `bot`.
3. BotFather ti darà un **token**: è una password, non condividerlo con nessuno.

### 2. Trova il tuo chat ID

1. Apri la chat con il tuo bot, premi **Avvia** e scrivigli un messaggio qualsiasi.
2. Apri nel browser questo indirizzo, sostituendo `IL_TUO_TOKEN`:
   ```
   https://api.telegram.org/botIL_TUO_TOKEN/getUpdates
   ```
3. Cerca `"chat":{"id":` e copia il numero che segue: è il tuo chat ID.

### 3. Aggiungi i secret su GitHub

Nel repository vai in **Settings → Secrets and variables → Actions → New repository secret** e crea:

| Nome | Valore | Obbligatorio |
|------|--------|--------------|
| `TELEGRAM_TOKEN` | il token di BotFather | sì |
| `TELEGRAM_CHAT_ID` | il tuo chat ID | sì |
| `DEEPL_API_KEY` | la chiave dell'API gratuita di DeepL | no, solo per la traduzione |

> Non scrivere mai token o chiavi nel codice o in un file del repository: usa solo i secret.

### 4. Controlla i permessi del workflow

In **Settings → Actions → General → Workflow permissions** scegli **Read and write permissions**. Serve per salvare `seen.json`.

### 5. Carica i file

Metti `digest.py`, `LICENSE` e `README.md` nella radice del repository, `digest.yml` in `.github/workflows/` e `dependabot.yml` in `.github/`.

### 6. Provalo

Vai in **Actions → Daily digest → Run workflow**, scegli il tipo di digest (mattina, sera o settimanale) e avvialo. Dopo circa un minuto il messaggio arriva su Telegram. Se il workflow diventa rosso, apri l'esecuzione e leggi l'errore nel passaggio che ha fallito.

## Personalizzazione

Tutte le impostazioni sono all'inizio di `digest.py`.

| Impostazione | Cosa fa | Esempio |
|--------------|---------|---------|
| `NUM_HN`, `NUM_HN_SERA` | Notizie di Hacker News al mattino e alla sera | `10`, `5` |
| `KEYWORDS` | Tieni solo le notizie di Hacker News con queste parole (vuoto = tutte) | `["rust", "python"]` |
| `MIN_SCORE` | Scarta le notizie con meno punti | `50` |
| `CITTA`, `LAT`, `LON` | Città e coordinate per il meteo | `"Roma"`, `41.9028`, `12.4964` |
| `RSS_FEEDS` | Feed RSS o Atom, come coppie (nome, indirizzo). Vanno bene anche canali YouTube e subreddit | `("Nome", "https://sito.it/feed")` |
| `NUM_RSS`, `NUM_RSS_SERA` | Notizie per ogni feed al mattino e alla sera | `3`, `2` |
| `AI_FEEDS` | Feed delle notizie sull'AI, mescolati in un'unica sezione. Di default: OpenAI, Google DeepMind, Hugging Face, TechCrunch, The Verge, MIT Technology Review | `("Nome", "https://sito.it/feed")` |
| `NUM_AI`, `NUM_AI_SERA`, `NUM_AI_PER_FEED` | Notizie AI al mattino, alla sera e al massimo per ogni feed | `6`, `3`, `2` |
| `RELEASE_REPOS` | Progetti GitHub di cui ricevere le nuove versioni (vuota di default) | `["utente/progetto"]` |
| `NUM_SETTIMANA` | Notizie nel riepilogo della domenica | `10` |
| `TRADUCI_TITOLI` | Traduzione dei titoli (richiede `DEEPL_API_KEY`) | `True` |
| `TENTATIVI` | Quante volte riprovare se una fonte non risponde | `3` |

### Cambiare gli orari

Gli orari si impostano in `digest.yml`. GitHub usa l'ora UTC, quindi per ogni invio ci sono due `cron`: uno per l'ora legale e uno per l'ora solare. Un controllo iniziale lascia partire solo quello che cade all'ora giusta in Italia.

Per spostare un invio, per esempio il mattino alle 7:00, modifica i due `cron` (togli un'ora: `0 5` e `0 6`) e cambia `"08"` in `"07"` nel controllo dell'orario. Lo stesso vale per la sera (`"20"`) e per la domenica (`"10"`).

## Cose da sapere

- **Puntualità.** GitHub non garantisce l'orario esatto dei workflow programmati: di solito il ritardo è di pochi minuti, ma può essere maggiore. Se l'esecuzione parte nell'ora successiva a quella prevista, il controllo la salta e quel messaggio non arriva.
- **Repository inattivi.** GitHub può disattivare i workflow programmati dopo 60 giorni senza attività nel repository. Se succede, riattivali dalla scheda Actions.
- **Limite di Telegram.** Un messaggio può contenere al massimo 4096 caratteri: lo script divide il digest in più messaggi quando serve.
- **Fonti esterne.** Se una fonte non risponde, il digest parte comunque e in fondo trovi l'avviso "Non disponibile".
- **Prove manuali.** Le esecuzioni lanciate a mano segnano le notizie come già inviate (tranne il riepilogo settimanale), quindi il messaggio successivo potrebbe essere più corto.
- **Traduzione.** Il piano gratuito di DeepL ha un limite mensile di caratteri: se lo supera, i titoli restano in inglese.

## Risoluzione dei problemi

| Problema | Possibile causa |
|----------|-----------------|
| Errore `chat not found` | Chat ID sbagliato, oppure non hai mai scritto al bot |
| Errore `Unauthorized` | Token sbagliato o revocato |
| `"result": []` in `getUpdates` | Scrivi prima un messaggio al bot e ricarica la pagina |
| Errore "Mancano i secret" | `TELEGRAM_TOKEN` o `TELEGRAM_CHAT_ID` non esistono o hanno un nome diverso |
| Errore nel passaggio "Salva le notizie già inviate" | Abilita "Read and write permissions" nelle impostazioni di Actions |
| Una fonte compare sempre tra le "Non disponibili" | L'indirizzo del feed è cambiato o sbagliato: controllalo nel browser |
| Nessun messaggio all'ora prevista | Ritardo di GitHub oltre l'ora, oppure workflow disattivato per inattività |

## Fonti dei dati

- [Hacker News API](https://github.com/HackerNews/API) e [Algolia HN Search](https://hn.algolia.com/api)
- [Open-Meteo](https://open-meteo.com/) per il meteo
- Feed RSS di OpenAI, Google DeepMind, Hugging Face, TechCrunch, The Verge, MIT Technology Review e delle altre testate scelte, più le release pubblicate su GitHub
- [DeepL API](https://www.deepl.com/pro-api) per la traduzione (facoltativa)
- [Telegram Bot API](https://core.telegram.org/bots/api) per l'invio

Progetto personale, non affiliato a nessuna delle fonti citate. Distribuito con licenza MIT.
