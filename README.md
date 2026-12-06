# Daily Digest

Un bot che ogni mattina ti manda su **Telegram** un riepilogo con meteo e notizie, senza server e senza costi. Gira interamente su **GitHub Actions**.

## Cosa fa?

Ogni giorno alle 8:00 (ora italiana) ricevi un messaggio con:

- **Meteo** della tua città (temperatura minima e massima, condizioni, probabilità di pioggia)
- **Le notizie principali di Hacker News**, con punteggio e link alla discussione
- **Le ultime notizie dei feed RSS** che scegli (di default ANSA e Il Post)

Funzioni in più:

- **Nessun doppione:** ogni notizia viene inviata una volta sola.
- **Filtri:** puoi tenere solo le notizie di Hacker News che contengono certe parole o che hanno un punteggio minimo.
- **Avviso di errore:** se qualcosa non funziona, ti arriva un messaggio su Telegram con il link all'esecuzione fallita.
- **Orario fisso:** l'invio avviene alle 8:00 italiane tutto l'anno, anche con il cambio tra ora legale e ora solare.

## Come funziona?

```
GitHub Actions (ogni giorno)
        │
        ▼
   digest.py ──► Open-Meteo (meteo)
        │   ├──► Hacker News (notizie)
        │   └──► Feed RSS (notizie)
        ▼
   Messaggio HTML ──► Telegram Bot API ──► la tua chat
        │
        ▼
   seen.json (notizie già inviate, salvato nel repository)
```

## File del progetto

| File | A cosa serve |
|------|--------------|
| `digest.py` | Raccoglie meteo e notizie e prepara il messaggio. Qui si cambiano le impostazioni. |
| `.github/workflows/digest.yml` | Dice a GitHub quando eseguire lo script e invia il messaggio su Telegram. |
| `seen.json` | Elenco delle notizie già inviate. Viene creato e aggiornato in automatico. |

## Installazione

### 1. Crea il bot Telegram

1. In Telegram cerca **@BotFather** e scrivigli `/newbot`.
2. Scegli un nome e un username che finisca con `bot`.
3. BotFather ti darà un **token**: è una password, non condividerlo con nessuno.

### 2. Trova il tuo chat ID

1. Apri la chat con il tuo bot e premi **Avvia**, poi scrivigli un messaggio qualsiasi.
2. Apri nel browser questo indirizzo, sostituendo `IL_TUO_TOKEN`:
   ```
   https://api.telegram.org/botIL_TUO_TOKEN/getUpdates
   ```
3. Cerca `"chat":{"id":` e copia il numero che segue: è il tuo chat ID.

### 3. Aggiungi i secret su GitHub

Nel repository vai in **Settings → Secrets and variables → Actions → New repository secret** e crea:

| Nome | Valore |
|------|--------|
| `TELEGRAM_TOKEN` | il token di BotFather |
| `TELEGRAM_CHAT_ID` | il tuo chat ID |

> Non scrivere mai il token nel codice o in un file del repository: usa solo i secret.

### 4. Carica i file

Metti `digest.py` nella radice del repository e `digest.yml` in `.github/workflows/`.

### 5. Provalo

Vai in **Actions → Daily digest → Run workflow**. Dopo circa un minuto il messaggio arriva su Telegram. Se il workflow diventa rosso, apri l'esecuzione e leggi l'errore nel passaggio che ha fallito.

## Personalizzazione

Tutte le impostazioni sono all'inizio di `digest.py`.

| Impostazione | Cosa fa | Esempio |
|--------------|---------|---------|
| `NUM_HN` | Quante notizie di Hacker News ricevere | `10` |
| `KEYWORDS` | Tieni solo le notizie di Hacker News con queste parole (vuoto = tutte) | `["rust", "python"]` |
| `MIN_SCORE` | Scarta le notizie con meno punti | `50` |
| `CITTA`, `LAT`, `LON` | Città e coordinate per il meteo | `"Roma"`, `41.9028`, `12.4964` |
| `RSS_FEEDS` | Feed RSS da leggere, come coppie (nome, indirizzo) | `("Nome", "https://sito.it/feed")` |
| `NUM_RSS` | Notizie per ogni feed RSS | `3` |

### Cambiare l'orario

L'orario si imposta in `digest.yml`. GitHub usa l'ora UTC, quindi ci sono due `cron`: uno per l'ora legale e uno per l'ora solare. Un controllo iniziale lascia partire solo quello che cade all'ora giusta in Italia.

Per spostare l'invio, per esempio alle 7:00, modifica i due `cron` (togli un'ora: `0 5` e `0 6`) e cambia `"08"` in `"07"` nel controllo dell'orario.

## Cose da sapere

- **Puntualità.** GitHub non garantisce l'orario esatto dei workflow programmati: di solito il ritardo è di pochi minuti, ma può essere maggiore. Se l'esecuzione parte dopo le 9:00 italiane, il controllo la salta e quel giorno non ricevi il digest.
- **Repository inattivi.** GitHub può disattivare i workflow programmati dopo 60 giorni senza attività nel repository. Se succede, riattivali dalla scheda Actions.
- **Limite di Telegram.** Un messaggio può contenere al massimo 4096 caratteri: lo script taglia le notizie in eccesso per rispettarlo.
- **Fonti esterne.** Se una fonte (un feed, il meteo, Hacker News) non risponde, il digest parte comunque e in fondo trovi l'avviso "Non disponibile".
- **Prova manuale.** Anche le esecuzioni lanciate a mano segnano le notizie come già inviate, quindi il digest del giorno dopo potrebbe essere più corto.

## Risoluzione dei problemi

| Problema | Possibile causa |
|----------|-----------------|
| Errore `chat not found` | Chat ID sbagliato, oppure non hai mai scritto al bot |
| Errore `Unauthorized` | Token sbagliato o revocato |
| `"result": []` in `getUpdates` | Scrivi prima un messaggio al bot e ricarica la pagina |
| Errore nel passaggio "Salva le notizie già inviate" | In **Settings → Actions → General → Workflow permissions** abilita "Read and write permissions" |
| Nessun messaggio alle 8:00 | Ritardo di GitHub oltre le 9:00, oppure workflow disattivato per inattività |

## Fonti dei dati

- [Hacker News API](https://github.com/HackerNews/API)
- [Open-Meteo](https://open-meteo.com/) per il meteo
- Feed RSS pubblicati dalle testate scelte
- [Telegram Bot API](https://core.telegram.org/bots/api) per l'invio

Progetto personale, non affiliato a nessuna delle fonti citate.
