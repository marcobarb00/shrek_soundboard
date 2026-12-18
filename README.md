# La Palude Sonora

Soundboard di Shrek in italiano, pubblicata con GitHub Pages.

## Aggiungere una battuta

1. Metti il file mp3 nella cartella `audio/`.
2. Aggiungi un blocco in `quotes.js` con testo, personaggio, film e nome del file.

## Pubblicare

Su GitHub: **Settings → Pages → Build and deployment → Deploy from a branch**,
scegli il branch e la cartella `/ (root)`. Il sito sarà su
`https://<utente>.github.io/shrek_soundboard/`.

## Provarlo in locale

```bash
python3 -m http.server 8000
```

e apri http://localhost:8000.
