(() => {
  const board = document.getElementById("board");
  const filters = document.getElementById("filters");
  const empty = document.getElementById("empty");
  const stopAll = document.getElementById("stop");

  let current = null; // { audio, button }

  function stop() {
    if (!current) return;
    current.audio.pause();
    current.audio.currentTime = 0;
    current.button.setAttribute("aria-pressed", "false");
    current.button.style.setProperty("--progress", "0");
    current = null;
  }

  function play(quote, button) {
    const wasThis = current && current.button === button;
    stop();
    if (wasThis) return; // secondo clic sullo stesso pulsante = ferma

    const audio = new Audio("audio/" + quote.file);
    current = { audio, button };
    button.setAttribute("aria-pressed", "true");

    audio.addEventListener("timeupdate", () => {
      if (audio.duration) {
        button.style.setProperty("--progress", String(audio.currentTime / audio.duration));
      }
    });
    audio.addEventListener("ended", () => {
      if (current && current.audio === audio) stop();
    });
    audio.addEventListener("error", () => {
      if (current && current.audio === audio) stop();
      markMissing(button);
    });
    audio.play().catch(() => {});
  }

  function markMissing(button) {
    button.classList.add("missing");
    button.querySelector(".note").textContent = "Audio non ancora aggiunto";
  }

  function render(selected) {
    stop();
    board.replaceChildren();
    const list = QUOTES.filter((q) => selected === "tutti" || String(q.film) === selected);
    empty.hidden = list.length > 0;

    for (const quote of list) {
      const li = document.createElement("li");
      const button = document.createElement("button");
      button.type = "button";
      button.className = "quote" + (quote.musica ? " music" : "");
      button.setAttribute("aria-pressed", "false");

      const text = document.createElement("span");
      text.className = "text";
      text.textContent = quote.musica ? "♪ " + quote.testo : "«" + quote.testo + "»";

      const who = document.createElement("span");
      who.className = "who";
      who.textContent = quote.chi;

      const film = document.createElement("span");
      film.className = "film";
      film.textContent = FILM[quote.film];

      const note = document.createElement("span");
      note.className = "note";

      button.append(text, who, film, note);
      button.addEventListener("click", () => play(quote, button));
      li.append(button);
      board.append(li);
    }
  }

  function buildFilters() {
    const films = [...new Set(QUOTES.map((q) => q.film))].sort();
    const options = [["tutti", "Tutti"], ...films.map((f) => [String(f), FILM[f]])];
    if (options.length <= 2) return; // un solo film: i filtri non servono

    for (const [value, label] of options) {
      const li = document.createElement("li");
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = label;
      button.setAttribute("aria-pressed", value === "tutti" ? "true" : "false");
      button.addEventListener("click", () => {
        for (const b of filters.querySelectorAll("button")) b.setAttribute("aria-pressed", "false");
        button.setAttribute("aria-pressed", "true");
        render(value);
      });
      li.append(button);
      filters.append(li);
    }
  }

  stopAll.addEventListener("click", stop);
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") stop();
  });

  buildFilters();
  render("tutti");
})();
