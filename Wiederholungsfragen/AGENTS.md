# AGENTS.md — Wiederholungsfragen

Wiederholungsfragen für den Einstieg in die Doppelstunde (Raster „5–10
Wiederholungsfragen, ca. 5 Minuten", siehe `Anhang/xx_Jahresplanung.qmd`).

**Dieser Ordner ist versioniert, aber nicht Teil des Quarto-Books:** keine Datei
steht in `_quarto.yml`, und alle Quellen sind `.md` (nie `.qmd`), damit
`quarto render` sie nicht anfasst. Nichts in `_quarto.yml`, `chapters:` oder
`resources:` eintragen — die Fragen sind Unterrichtsmaterial, kein Buchinhalt.

## 1. Auftrag

- Pro Unterrichtswoche **genau 5 Fragen** zum Stoff der **Vorwoche(n)**. Nie
  neuer Stoff, nie das Tagesthema derselben Einheit.
- Das Thema gibt der Owner von Woche zu Woche vor. Vorlage für die Auswahl ist
  die Lehrstoffverteilung (`Anhang/xx_Jahresplanung.qmd`, Abschnitt 4) plus das
  tatsächlich vorhandene Skript-Kapitel.
- Jede Woche eine neue Datei; alte Dateien bleiben unverändert (Archiv, wird
  nicht nachträglich „aufgeräumt").

## 2. Dateiname und Ablage

`Woche-NN_<Jg>Jg_<Thema>.md`, z. B. `Woche-13_3Jg_ADW_DAW.md`.
Mehrere Jahrgänge in derselben Woche → je Jahrgang eine eigene Datei.
Die Präsentations-HTML heißt gleich wie die Quelle (`.html` statt `.md`).

`NN` und `datum` bezeichnen die Schulwoche, in der der **Stoff behandelt
wurde** (Datum = Montag dieser Woche) — die Fragen laufen in der Folgewoche.
Schulwoche = ISO-Kalenderwoche − 37 im Schuljahr 2026/27 (KW 38/2026 = W1),
Ferienwochen unberücksichtigt.

## 3. Aufbau der Datei

```markdown
---
woche: 13
datum: 2026-12-07
jahrgang: 2
thema: Elektrische Kennwerte periodischer Signale
skript: Messtechnik/01.04_Kennwerte.qmd
---

## Frage 1 — Reproduktion

Fragentext, ein Absatz, maximal zwei Sätze, endet mit Fragezeichen.

**Antwort:** Erwartungshorizont, ein bis drei Sätze.

**Bezug:** `Messtechnik/01.04_Kennwerte.qmd` · @sec-mt-kennwerte
```

- Frontmatter-Schlüssel fix: `woche`, `datum`, `jahrgang`, `thema`, `skript`.
- Jede Frage beginnt mit `## Frage <n> — <Typ>`; Nummerierung 1–5.
- Genau ein `**Antwort:**`- und ein `**Bezug:**`-Block pro Frage. Fehlt einer,
  bricht `build_slides.py` mit Fehler ab — das ist Absicht (Linter).
- `**Bezug:**` nennt Skriptpfad in Backticks und den Anker `@sec-…`, damit jede
  Frage im Skript nachprüfbar ist. `build_slides.py` macht daraus beim Bauen
  einen Link ins veröffentlichte Skriptum, z. B.
  `Messtechnik/01.06_ADW_DAW.qmd` + `@eq-lsb` →
  `https://lg-eng.github.io/MTRS-Skript/Messtechnik/01.06_ADW_DAW.html#eq-lsb`.
  Die Basis-URL steht als `SITE_URL` im Skript. Der Anker muss im gerenderten
  Kapitel existieren — vor dem Commit in `_book/<Pfad>.html` nach `id="…"`
  suchen; ein toter Link ist ein Formatfehler.
- Der Lösungsteil ist im HTML automatisch mit „Lösung" überschrieben und
  enthält immer die Kurzantwort plus den Skript-Link. Erscheint erst mit `A`,
  im PDF (`Strg+P`) steht er immer mit, samt ausgeschriebener URL.

## 4. Regeln für die Fragen

- **Progression über die 5 Fragen:** 1 Reproduktion, 2–3 Verständnis (eine
  davon als Fehlvorstellung/Kollege-behauptet-Format), 4 Rechnung, 5 Transfer
  (Messpraxis, Gerät, Auswertung).
- **Keine Multiple-Choice** — mündlich beantwortbar, eine Frage pro Block.
- **Kurz:** Fragentext maximal zwei Sätze; die Antwort als Fließtext maximal
  drei Sätze (bei Rechnungen Ergebnis plus Rechenweg). Verlangt die Frage eine
  Aufzählung, wird die Antwort als Liste mit `- ` geschrieben.
- **Rechnung im Kopf rechenbar:** ein bis zwei Schritte, glatte Zahlen,
  Ergebnisse mit Einheit und sinnvoller Stellenzahl.
- **Sprache:** Deutsch, Sie-Form, sachlich, keine Füllwörter, keine
  Einleitungen („Nun überlegen Sie…").
- **Symbole und Einheiten:** nach ISO 80000-1 und genau in der Schreibweise des
  Skript-Kapitels. Schreibweise „U [V]" ist unzulässig — Begründung in
  `Messtechnik/01.01_Einfuehrung.qmd`, Abschnitt „Warum »U [V]« falsch ist und
  wie es richtig geht" (@sec-mt-klammern): im Fließtext „U = 230 V", in
  Tabellen und Achsen „U in V". Vorsatz so wählen, dass der Zahlenwert
  zwischen 1 und 999 liegt.
- **Indizes und Potenzen immer typografisch**, nie ASCII: `*f*<sub>a</sub>`,
  `*T*<sub>a</sub>`, `*U*<sub>ms</sub>`, `*U*<sub>Ref</sub>`, `*k*<sub>f</sub>`,
  `*u*<sub>ss</sub>`, `2<sup>*n*</sup>`, `*U*<sup>2</sup>`. Also **nicht**
  `f_a`, `U_ms` oder `2^n` — das prüft `build_slides.py` und warnt.
- **Größensymbole kursiv** (ISO 80000-1): `*U*`, `*I*`, `*R*`, `*P*`, `*n*`,
  `*f*`, `*t*`, `*û*`, `*ū*`, `Δ*U*`, `*u*(*t*)`. Aufrecht bleiben Einheiten
  (`V`, `mV`, `kHz`, `s`), beschreibende Indizes (`g`, `a`, `ms`, `Ref`) und
  Abkürzungen (`RMS`, `LSB`). `*…*` wird beim Bauen zu `<i>…</i>`; ein
  aufrecht gesetztes Größensymbol erzeugt die Warnung „steht aufrecht".
- **Zahlen:** Dezimalkomma (9,8 mV); Tausendertrennung erst ab fünf Ziffern mit
  schmalem Leerzeichen (10 000); Leerzeichen zwischen Zahlenwert und Einheit
  (230 V); Rechenzeichen mit Leerzeichen (U = R · I), Malpunkt als `·`.
- **Messunsicherheit nach GUM:** Schätzwert plus Messunsicherheit; Abweichungen
  heißen **Messabweichung**, nicht „Fehler"; keine „wahrer Wert + Messfehler"-
  Sprechweise.
- **Kein LaTeX in den Fragen** (kein `$…$`): die Präsentations-HTML läuft ohne
  MathJax/CDN, damit sie offline funktioniert. Erlaubt sind Unicode-Symbole und
  die Inline-Tags `<sub>`, `<sup>`, `<b>`, `<code>`, `<br>`. Vergleichszeichen
  als `&gt;`/`&lt;` schreiben, nicht roh als `<`/`>`.
- Tabellen vermeiden (rendert die Präsentation nicht); Aufzählungen mit `- `
  sind erlaubt und werden als Liste gesetzt.

## 5. Präsentieren

- Bauen: `uv run --frozen python Wiederholungsfragen/build_slides.py`
  (ohne Argument: alle `Woche-*.md`; mit Argument: nur diese Dateien).
  Reines Python-Standardlib, kein Quarto, kein Netz.
- Die erzeugte `Woche-….html` **mitcommitten** — dann ist die Präsentation auch
  ohne Python lauffähig (Beamer-Rechner, Tablet). Nach jeder Textänderung neu
  bauen, sonst zeigt die HTML den alten Stand.
- Aufbau: **immer Frage → Lösung**, also zwei Folien je Frage (Frage 1,
  Lösung 1, Frage 2, …). Die Lösung ist eine eigene, immer sichtbare Folie mit
  Kurzantwort (als „Lösung" ausgewiesen), einer kleinen Wiederholung des
  Fragentexts und dem Skript-Link als Button. Nichts wird aufgeklappt.
- Bedienung: `→`/`Leertaste` weiter, `←` zurück, `F` Vollbild, `Pos1`/`Ende`
  Anfang/Ende; dieselben Aktionen als Buttons unten. `Strg+P` druckt alle
  Folien — Frage und Lösung getrennt, mit ausgeschriebener URL.
- Bedenkzeit: `T` oder der Button `30 s` startet den Countdown, ab 10 s rot;
  bei 0 steht „Zeit", der ganze Bildschirm blitzt fünfmal rot (Halbtransparent
  plus kräftiger Rand) und es ertönen fünf Signalstöße, rund 2,8 s lang. Der Ton
  wird per Web Audio API erzeugt — bewusst **keine Audiodatei**, damit die HTML
  eigenständig bleibt. Der Audio-Kontext entsteht beim Start des Countdowns,
  weil Browser Wiedergabe ohne Nutzeraktion blockieren. `prefers-reduced-motion`
  schaltet Blitz und Button-Puls ab, im Druck ist der Blitz ausgeblendet. Beim
  Blättern wird zurückgesetzt. Dauer: `TIMER_SECONDS`, Tonfolge: `ALARM_BEEPS`,
  `BEEP_ON`, `BEEP_GAP` — alle in `build_slides.py`.
- **Der Inhalt darf nicht an JavaScript hängen.** Fällt das Skript aus, zeigt
  die Seite alle Folien untereinander als Handout (`html:not(.js)`-Regeln im
  Template). Diesen Fallback beim Umbau erhalten — in Ansichten ohne
  JavaScript-Ausführung (Editor-Preview, Vorschaufenster) ist sonst nichts
  sichtbar.

## 6. Vor dem Commit prüfen

1. `build_slides.py` läuft ohne Fehler und ohne Warnungen durch.
2. Fünf Fragen, Typen in der Reihenfolge aus Abschnitt 4.
3. Zahlen nachgerechnet (Rechnung notfalls im Chunk/Interpreter gegenprüfen).
4. Skript-Links geprüft: Kapitel-HTML und Anker existieren im gebauten Buch.
5. `git status` zeigt keine Änderung an `_quarto.yml` und keine Änderung in
   bereits committeten Wochen.
