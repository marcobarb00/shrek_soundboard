// Elenco delle battute.
// Per aggiungerne una: copia un blocco, cambia i campi e metti il file audio
// nella cartella audio/ con lo stesso nome scritto in "file".
//   film:      1 = Shrek, 2 = Shrek 2, 3 = Shrek terzo, 4 = Shrek e vissero felici e contenti
//   musica:    true per le canzoni (il pulsante ha un altro colore)

const FILM = {
  1: "Shrek",
  2: "Shrek 2",
  3: "Shrek terzo",
  4: "Shrek e vissero felici e contenti",
};

const QUOTES = [
  {
    testo: "Le cipolle hanno gli strati. Gli orchi hanno gli strati. Le cipolle hanno gli strati. Capito?",
    chi: "Shrek",
    film: 1,
    file: "cipolle.mp3",
  },
  {
    testo: "Oh, santo piripillo!",
    chi: "Shrek",
    film: 1,
    file: "santo-piripillo.mp3",
  },
  {
    testo: "Io mi oppongo!",
    chi: "Shrek",
    film: 1,
    file: "io-mi-oppongo.mp3",
  },
  {
    testo: "L'orco si è innamorato della principessa, oh buon Dio!",
    chi: "Ciuchino",
    film: 1,
    file: "orco-innamorato.mp3",
  },
  {
    testo: "Benvenuti a Duloc",
    chi: "La musichetta di Duloc",
    film: 1,
    file: "duloc.mp3",
    musica: true,
  },
];
