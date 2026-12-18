# La Palude Sonora

Soundboard di Shrek in italiano, pubblicata con GitHub Pages.

## Aggiungere una battuta

1. Aggiungi un blocco in `quotes.js` con testo, personaggio, film e nome del file.
2. Metti il file mp3 nella cartella `audio/`, oppure lascia che lo ritagli lo script qui sotto.

## Ritagliare le battute dal film in automatico

`strumenti/taglia_battute.py` prende il file del film, capisce cosa dicono i
personaggi, trova le battute di `quotes.js` e le salva già tagliate in `audio/`.
Non serve riguardare il film.

Serve una volta sola:

- Python 3 e [ffmpeg](https://ffmpeg.org/download.html)
- `pip install faster-whisper`

Poi, dalla cartella del progetto:

```bash
python3 strumenti/taglia_battute.py percorso/del/film.mkv --film 1
```

- `--film 1` cerca solo le battute del primo film (2, 3, 4 per gli altri).
- La prima volta trascrive tutto l'audio: su un computer normale può volerci
  anche mezz'ora. La trascrizione viene salvata accanto al film, quindi le
  volte dopo è istantaneo (utile quando aggiungi nuove battute).
- Se il file ha più lingue, sceglie da solo la traccia italiana.
- Per ogni battuta stampa i 3 punti più simili e ritaglia il primo.
- `--solo-elenco` mostra solo i tempi, senza ritagliare.
- Le canzoni (come Duloc) vanno ritagliate a mano.

Se un ritaglio è sbagliato o una battuta non viene trovata, rifallo a mano
con i tempi giusti (vale anche per le canzoni):

```bash
python3 strumenti/taglia_battute.py film.mkv --manuale duloc.mp3=0:05:12-0:05:40
```

Se hai un file di sottotitoli italiani `.srt` puoi usarlo al posto della
trascrizione con `--sottotitoli film.srt` (è immediato), ma i sottotitoli
normali spesso non sono uguali al doppiaggio: Whisper è più affidabile.

## Pubblicare

Su GitHub: **Settings → Pages → Build and deployment → Deploy from a branch**,
scegli il branch e la cartella `/ (root)`. Il sito sarà su
`https://<utente>.github.io/shrek_soundboard/`.

## Provarlo in locale

```bash
python3 -m http.server 8000
```

e apri http://localhost:8000.
