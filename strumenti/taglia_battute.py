#!/usr/bin/env python3
"""Trova le battute di quotes.js dentro un film e le ritaglia in audio/.

Uso tipico:
    python3 strumenti/taglia_battute.py shrek.mkv --film 1

Come trova le battute:
  - con --sottotitoli file.srt usa i sottotitoli italiani (veloce);
  - altrimenti trascrive l'audio con Whisper (lento la prima volta, poi la
    trascrizione resta salvata accanto al film e le volte dopo è immediata).

Per ogni battuta stampa i 3 punti più simili e ritaglia il migliore.
Se ne sbaglia una, correggila a mano con --manuale:
    --manuale cipolle.mp3=0:24:10-0:24:17
"""

import argparse
import difflib
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
QUOTES_JS = RADICE / "quotes.js"
AUDIO = RADICE / "audio"

MARGINE = 0.25  # secondi aggiunti prima e dopo ogni ritaglio


# ---------- battute ----------

def leggi_battute():
    testo = QUOTES_JS.read_text(encoding="utf-8")
    inizio = testo.index("const QUOTES")
    battute = []
    for blocco in re.findall(r"\{(.*?)\}", testo[inizio:], re.S):
        campi = dict(re.findall(r'(\w+):\s*"((?:[^"\\]|\\.)*)"', blocco))
        film = re.search(r"film:\s*(\d+)", blocco)
        if "testo" in campi and "file" in campi:
            battute.append({
                "testo": campi["testo"],
                "file": campi["file"],
                "film": int(film.group(1)) if film else None,
                "musica": bool(re.search(r"musica:\s*true", blocco)),
            })
    return battute


# ---------- testo ----------

def normalizza(s):
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    return " ".join(s.split())


def tempo(t):
    """'1:02:03.5' o '24:10' o '1450' -> secondi."""
    secondi = 0.0
    for parte in t.strip().split(":"):
        secondi = secondi * 60 + float(parte.replace(",", "."))
    return secondi


def hms(s):
    s = max(0.0, s)
    return f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}"


# ---------- parole con tempi ----------

def parole_da_srt(percorso):
    """Ogni sottotitolo diventa una serie di parole con tempi stimati."""
    contenuto = Path(percorso).read_text(encoding="utf-8-sig", errors="replace")
    parole = []
    for blocco in re.split(r"\n\s*\n", contenuto.replace("\r", "")):
        righe = blocco.strip().split("\n")
        idx = next((i for i, r in enumerate(righe) if "-->" in r), None)
        if idx is None:
            continue
        a, b = [tempo(x.split()[0]) for x in righe[idx].split("-->")]
        testo = re.sub(r"<[^>]+>|\{[^}]+\}", "", " ".join(righe[idx + 1:]))
        ws = testo.split()
        if not ws:
            continue
        passo = (b - a) / len(ws)
        for i, w in enumerate(ws):
            parole.append((w, a + i * passo, a + (i + 1) * passo))
    return parole


def trova_traccia(video, scelta):
    """Restituisce il numero della traccia audio italiana (o quella scelta)."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a",
         "-show_entries", "stream_tags=language,title", "-of", "json", str(video)],
        capture_output=True, text=True, check=True)
    tracce = json.loads(out.stdout).get("streams", [])
    if not tracce:
        sys.exit("Il file non ha tracce audio.")
    if scelta is not None:
        return scelta
    if len(tracce) == 1:
        return 0
    print("Tracce audio nel file:")
    for i, t in enumerate(tracce):
        tag = t.get("tags", {})
        print(f"  {i}: {tag.get('language', '?')} {tag.get('title', '')}")
    for i, t in enumerate(tracce):
        if t.get("tags", {}).get("language", "").lower() in ("ita", "it", "italian", "italiano"):
            print(f"Uso la traccia {i} (italiano). Per cambiarla: --traccia-audio N\n")
            return i
    print("Nessuna traccia segnata come italiana: uso la 0. Per cambiarla: --traccia-audio N\n")
    return 0


def audio_16k(video, traccia):
    import numpy as np
    out = subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-i", str(video), "-map", f"0:a:{traccia}",
         "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
        capture_output=True, check=True)
    return np.frombuffer(out.stdout, dtype=np.float32)


def parole_da_whisper(video, modello, traccia):
    cache = Path(video).with_suffix(f".trascrizione-{modello}-traccia{traccia}.json")
    if cache.exists():
        print(f"Uso la trascrizione già salvata: {cache.name}")
        return [tuple(p) for p in json.loads(cache.read_text(encoding="utf-8"))]

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("Manca faster-whisper. Installalo con:\n  pip install faster-whisper")

    print(f"Trascrivo l'audio con Whisper ({modello}). Per un film intero ci vuole un po'...")
    m = WhisperModel(modello, device="auto", compute_type="int8")
    segmenti, info = m.transcribe(audio_16k(video, traccia), language="it",
                                  word_timestamps=True, vad_filter=True)
    parole = []
    for seg in segmenti:
        for w in seg.words or []:
            parole.append((w.word.strip(), w.start, w.end))
        print(f"\r  {hms(seg.end)} / {hms(info.duration)}", end="", flush=True)
    print()
    cache.write_text(json.dumps(parole, ensure_ascii=False), encoding="utf-8")
    print(f"Trascrizione salvata in {cache.name}")
    return parole


# ---------- ricerca ----------

def cerca(battuta, parole, quanti=3):
    """Trova le finestre di parole più simili al testo della battuta."""
    obiettivo = normalizza(battuta)
    n = len(obiettivo.split())
    norm = [normalizza(p[0]) for p in parole]
    lunghezze = sorted({max(1, round(n * f)) for f in (0.7, 0.85, 1.0, 1.15, 1.3)})

    durata_max = max(4.0, n * 0.9)  # secondi: evita ritagli che scavalcano lunghi silenzi

    candidati = []
    for i in range(len(parole)):
        for L in lunghezze:
            if i + L > len(parole):
                break
            if parole[i + L - 1][2] - parole[i][1] > durata_max:
                continue
            finestra = " ".join(x for x in norm[i:i + L] if x)
            if not finestra:
                continue
            sm = difflib.SequenceMatcher(None, obiettivo, finestra, autojunk=False)
            if sm.real_quick_ratio() < 0.5 or sm.quick_ratio() < 0.5:
                continue
            candidati.append((sm.ratio(), i, i + L))

    candidati.sort(reverse=True)
    scelti = []
    for punteggio, a, b in candidati:
        if punteggio < 0.5:
            break
        # niente doppioni dello stesso punto del film
        inizio, fine = parole[a][1], parole[b - 1][2]
        if all(fine < parole[x][1] - 2 or inizio > parole[y - 1][2] + 2 for _, x, y in scelti):
            scelti.append((punteggio, a, b))
        if len(scelti) == quanti:
            break
    return scelti


# ---------- ritaglio ----------

def ritaglia(video, traccia, inizio, fine, destinazione):
    destinazione.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        "ffmpeg", "-loglevel", "error", "-y",
        "-ss", f"{max(0.0, inizio):.3f}", "-to", f"{fine:.3f}", "-i", str(video),
        "-map", f"0:a:{traccia}", "-ac", "2", "-ar", "44100",
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,afade=t=in:d=0.05",
        "-codec:a", "libmp3lame", "-q:a", "3",
        str(destinazione),
    ], check=True)


def main():
    ap = argparse.ArgumentParser(description="Trova e ritaglia le battute di Shrek da un film.")
    ap.add_argument("video", help="file del film (mkv, mp4, avi, mp3...)")
    ap.add_argument("--film", type=int, help="cerca solo le battute di questo film (1-4)")
    ap.add_argument("--sottotitoli", help="file .srt italiano da usare al posto di Whisper")
    ap.add_argument("--traccia-audio", type=int, metavar="N",
                    help="traccia audio da usare (di solito si trova da solo quella italiana)")
    ap.add_argument("--modello", default="small",
                    help="modello Whisper: tiny, base, small, medium (default: small)")
    ap.add_argument("--solo-elenco", action="store_true",
                    help="mostra dove sono le battute senza ritagliare nulla")
    ap.add_argument("--sovrascrivi", action="store_true",
                    help="rifai anche i file già presenti in audio/")
    ap.add_argument("--manuale", action="append", default=[], metavar="FILE=INIZIO-FINE",
                    help="ritaglia a mano, es. cipolle.mp3=0:24:10-0:24:17")
    args = ap.parse_args()

    video = Path(args.video)
    if not video.exists():
        sys.exit(f"Non trovo il file {video}")

    traccia = trova_traccia(video, args.traccia_audio)

    if args.manuale:
        for voce in args.manuale:
            nome, intervallo = voce.split("=", 1)
            a, b = intervallo.split("-", 1)
            ritaglia(video, traccia, tempo(a), tempo(b), AUDIO / nome)
            print(f"Ritagliato {nome}: {a} → {b}")
        return

    battute = [b for b in leggi_battute() if args.film in (None, b["film"])]
    if not battute:
        sys.exit("Nessuna battuta da cercare (controlla --film).")

    if args.sottotitoli:
        parole = parole_da_srt(args.sottotitoli)
    else:
        parole = parole_da_whisper(video, args.modello, traccia)
    parole = [p for p in parole if normalizza(p[0])]  # via trattini e punteggiatura isolata
    testi = [p[0] for p in parole]

    print()
    for b in battute:
        dest = AUDIO / b["file"]
        print(f"■ {b['file']}  «{b['testo']}»")
        risultati = cerca(b["testo"], parole)
        if not risultati or risultati[0][0] < 0.55:
            print("    Non trovata. Usa --manuale per ritagliarla a mano.\n")
            continue

        for k, (punteggio, a, z) in enumerate(risultati):
            segno = "→" if k == 0 else " "
            frase = " ".join(testi[a:z])
            print(f"  {segno} {hms(parole[a][1])}  {punteggio:.0%}  “{frase}”")

        if b["musica"]:
            print("    È una canzone: ritagliala a mano con --manuale, partendo dal tempo sopra.\n")
            continue
        if args.solo_elenco:
            print()
            continue
        if dest.exists() and not args.sovrascrivi:
            print("    Il file esiste già, lo lascio (usa --sovrascrivi per rifarlo).\n")
            continue

        _, a, z = risultati[0]
        ritaglia(video, traccia, parole[a][1] - MARGINE, parole[z - 1][2] + MARGINE, dest)
        print(f"    Salvato in audio/{b['file']}\n")

    print("Fatto. Apri il sito e ascolta: se un ritaglio è sbagliato, rifallo con --manuale.")


if __name__ == "__main__":
    main()
