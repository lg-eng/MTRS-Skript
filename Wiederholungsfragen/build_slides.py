#!/usr/bin/env python3
"""Erzeugt aus jeder Woche-*.md eine eigenstaendige Praesentations-HTML.

    uv run --frozen python Wiederholungsfragen/build_slides.py [Datei.md ...]

Ohne Argumente werden alle Woche-*.md im Ordner gebaut. Reines Python-Standardlib:
kein Quarto, kein CDN, die HTML laeuft offline per Doppelklick im Browser.

Ablauf pro Frage: erst die Frage, dann die Loesung mit Link ins Skriptum
(Frage 1, Loesung 1, Frage 2, Loesung 2, ...). Alles ist immer sichtbar, die
Seite funktioniert auch ohne JavaScript (dann stehen alle Folien untereinander).
Formatregen siehe AGENTS.md im selben Ordner.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
SOURCE_GLOB = "Woche-*.md"
REQUIRED_META = ("woche", "datum", "jahrgang", "thema", "skript")
EXPECTED_QUESTIONS = 5
# Bedenkzeit-Countdown je Folie (Sekunden); mit T oder dem Button startbar.
TIMER_SECONDS = 30
# Basis-URL des veroeffentlichten Skriptums; die Links im Loesungsteil zeigen
# auf <SITE_URL><Kapitel>.html#<Anker>.
SITE_URL = "https://lg-eng.github.io/MTRS-Skript/"

FM_RE = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*\n", re.S)
QUESTION_RE = re.compile(r"^##[ \t]+Frage[ \t]+(\d+)[ \t]*[\u2014\u2013-][ \t]*(.+?)[ \t]*$", re.M)
BRACKET_UNIT_RE = re.compile(r"\w\s*\[(?:[mkM]?V|[mk]?A|[mk]?W|Ω|[kM]?Hz|m?s|µs)\]")
# Groessensymbole laut ISO 80000-1 kursiv; Einheiten (V, A, Hz, s) bleiben aufrecht.
QUANTITY_SYMBOLS = "UIRPnftuTk"
SUB_NOT_ITALIC_RE = re.compile(r"(?<![*>])([A-Za-zÄÖÜäöüßΔ])<sub>")
BARE_SYMBOL_RE = re.compile(r"(?<![*\w<>])([" + QUANTITY_SYMBOLS + r"])(?![*\w<])")


def inline(text: str) -> str:
    """Minimales Inline-Markdown: **fett**, *kursiv*, `code`; HTML-Tags bleiben.

    *kursiv* traegt die Groessensymbole (ISO 80000-1): *f*<sub>g</sub>.
    """
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<i>\1</i>", text)
    text = re.sub(r"`(.+?)`", r"<code>\1</code>", text)
    return text


def md_to_html(text: str) -> str:
    """Absaetze und '-'/'- ' Listen; eine Zeile = ein Absatz."""
    out: list[str] = []
    in_list = False
    for line in text.strip().split("\n"):
        line = line.rstrip()
        if not line.strip():
            if in_list:
                out.append("</ul>")
                in_list = False
            continue
        if line.lstrip().startswith(("- ", "* ")):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{inline(line.lstrip()[2:])}</li>")
            continue
        if in_list:
            out.append("</ul>")
            in_list = False
        out.append(f"<p>{inline(line)}</p>")
    if in_list:
        out.append("</ul>")
    return "\n    ".join(out)


def parse_week(path: Path) -> tuple[dict[str, str], list[dict[str, str]]]:
    raw = path.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")

    head = FM_RE.match(raw)
    if not head:
        raise SystemExit(f"{path.name}: Frontmatter (---) fehlt")
    meta: dict[str, str] = {}
    for line in head.group(1).splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip().strip('"').strip("'")
    missing = [k for k in REQUIRED_META if not meta.get(k)]
    if missing:
        raise SystemExit(f"{path.name}: Frontmatter ohne {', '.join(missing)}")

    parts = QUESTION_RE.split(raw[head.end():])
    if len(parts) < 4:
        raise SystemExit(f"{path.name}: keine Frage gefunden (Format '## Frage 1 - Typ')")

    questions: list[dict[str, str]] = []
    for index in range(1, len(parts), 3):
        number, kind, block = parts[index], parts[index + 1], parts[index + 2]
        for marker in ("**Antwort:**", "**Bezug:**"):
            if marker not in block:
                raise SystemExit(f"{path.name}: Frage {number} ohne '{marker}'")
        text, rest = block.split("**Antwort:**", 1)
        answer, reference = rest.split("**Bezug:**", 1)
        if not text.strip():
            raise SystemExit(f"{path.name}: Frage {number} ohne Fragentext")
        questions.append(
            {
                "number": number,
                "kind": kind,
                "text": text.strip(),
                "answer": answer.strip(),
                "reference": reference.strip(),
            }
        )

    if len(questions) != EXPECTED_QUESTIONS:
        print(
            f"  Warnung: {path.name} enthaelt {len(questions)} statt "
            f"{EXPECTED_QUESTIONS} Fragen",
            file=sys.stderr,
        )
    return meta, questions


def lint(question: dict[str, str]) -> list[str]:
    """Prueft die Typografie-Regeln aus AGENTS.md (Indizes, Potenzen, Einheiten)."""
    problems: list[str] = []
    number = question["number"]
    for field, label in (("text", "Fragentext"), ("answer", "Antwort")):
        value = question[field]
        if "_" in value:
            problems.append(
                f"Frage {number}: Unterstrich im {label} — Index als <sub>…</sub> schreiben"
            )
        if "^" in value:
            problems.append(
                f"Frage {number}: '^' im {label} — Potenz als <sup>…</sup> schreiben"
            )
        if "$" in value:
            problems.append(
                f"Frage {number}: '$' im {label} — kein LaTeX, Unicode oder <sub>/<sup> verwenden"
            )
        bracket = BRACKET_UNIT_RE.search(value)
        if bracket:
            problems.append(
                f"Frage {number}: '{bracket.group(0)}' im {label} — 'U in V' bzw. 'U = 10 V' schreiben"
            )
        for match in SUB_NOT_ITALIC_RE.finditer(value):
            problems.append(
                f"Frage {number}: '{match.group(1)}<sub>' im {label} — Größensymbol kursiv, also *{match.group(1)}*<sub>…</sub> schreiben"
            )
        for match in BARE_SYMBOL_RE.finditer(value):
            problems.append(
                f"Frage {number}: '{match.group(1)}' im {label} steht aufrecht — Größensymbol als *{match.group(1)}* schreiben"
            )
    return problems


def script_url(reference: str) -> str | None:
    """Baut aus '`Pfad.qmd` · @anker' die URL im veroeffentlichten Skriptum."""
    path = re.search(r"`([^`]+\.qmd)`", reference)
    if not path:
        return None
    anchor = re.search(r"@([\w.\-]+)", reference)
    target = path.group(1)[: -len(".qmd")] + ".html"
    url = SITE_URL + target
    if anchor:
        url += "#" + anchor.group(1)
    return url


def title_slide(meta: dict[str, str], total: int) -> str:
    return f"""<section class="slide title active">
      <div class="bar"><span class="kicker">Wiederholung · Woche {meta["woche"]}</span><span>{meta["jahrgang"]}. Jahrgang · {meta["datum"]}</span></div>
      <h1>{inline(meta["thema"])}</h1>
      <p class="meta">{total} Fragen, jede mit eigener Lösungsfolie · Skript: <code>{meta["skript"]}</code></p>
      <p class="keys">→ weiter &nbsp;·&nbsp; ← zurück &nbsp;·&nbsp; T startet {TIMER_SECONDS} s Bedenkzeit mit Alarm &nbsp;·&nbsp; F Vollbild &nbsp;·&nbsp; Strg+P druckt alles mit Lösungen</p>
      <p class="keys">Jede Lösungsfolie verlinkt die zugehörige Stelle im Skriptum.</p>
    </section>"""


def question_slide(meta: dict[str, str], total: int, q: dict[str, str]) -> str:
    return f"""<section class="slide" id="frage-{q["number"]}">
      <div class="bar"><span class="kicker">Frage {q["number"]} / {total} · {q["kind"]}</span><span>{meta["thema"]}</span></div>
      <div class="frage">{md_to_html(q["text"])}</div>
      <p class="next-hint">→ Lösung</p>
    </section>"""


def answer_slide(meta: dict[str, str], total: int, q: dict[str, str]) -> str:
    reference = inline(q["reference"])
    url = script_url(q["reference"])
    if url:
        reference = f'<a href="{url}" target="_blank" rel="noopener">{reference}</a>'
    return f"""<section class="slide" id="loesung-{q["number"]}">
      <div class="bar"><span class="kicker">Lösung {q["number"]} / {total} · {q["kind"]}</span><span>{meta["thema"]}</span></div>
      <div class="recap">{md_to_html(q["text"])}</div>
      <div class="loesung">
        <p class="answer-head">Lösung</p>{md_to_html(q["answer"])}
      </div>
      <p class="bezug">Im Skriptum nachlesen: {reference}</p>
    </section>"""


TEMPLATE = """<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Wiederholungsfragen Woche __WOCHE__ — __THEMA__</title>
<script>document.documentElement.classList.add('js');</script>
<style>
  :root {
    --bg: #f5f7fa; --fg: #1b2733; --muted: #5d6b7a; --accent: #5a8fd6;
    --card: #ffffff; --line: #d9e0e8; --answer-bg: #eaf2fc;
  }
  * { box-sizing: border-box; }
  html, body { margin: 0; }
  body {
    background: var(--bg); color: var(--fg);
    font-family: "Segoe UI", system-ui, -apple-system, "Helvetica Neue", sans-serif;
    line-height: 1.35;
  }
  /* Grundzustand ohne JavaScript: alle Folien untereinander, scrollbar. */
  #deck { min-height: 100vh; }
  .slide {
    display: flex; flex-direction: column; justify-content: center;
    gap: clamp(0.7rem, 1.7vw, 1.3rem); min-height: 100vh;
    padding: clamp(1.5rem, 5vw, 4rem) clamp(1.5rem, 6vw, 6rem);
  }
  /* Mit JavaScript: Folienmodus, eine Folie pro Bildschirm. */
  html.js #deck { height: 100vh; min-height: 0; }
  html.js .slide { display: none; height: 100%; min-height: 0; padding-bottom: 5rem; }
  html.js .slide.active { display: flex; }
  html:not(.js) #ctrl { display: none; }
  .bar {
    display: flex; justify-content: space-between; gap: 2rem; flex-wrap: wrap;
    font-size: clamp(0.75rem, 1.1vw, 0.9rem); color: var(--muted);
    letter-spacing: 0.06em; text-transform: uppercase;
  }
  .kicker { color: var(--accent); font-weight: 600; }
  .title h1 { font-size: clamp(1.9rem, 4.4vw, 3.6rem); margin: 0; line-height: 1.15; }
  .title .meta, .title .keys { margin: 0; color: var(--muted); font-size: clamp(0.95rem, 1.6vw, 1.2rem); }
  .title .keys { margin-top: 0.8rem; }
  .frage { font-size: clamp(1.5rem, 3.4vw, 2.8rem); font-weight: 500; }
  .frage p, .recap p, .loesung p { margin: 0 0 0.6em; }
  .frage ul, .loesung ul { margin: 0 0 0.6em; padding-left: 1.2em; }
  .next-hint {
    margin: 0; align-self: flex-end; color: var(--muted);
    font-size: clamp(0.8rem, 1.2vw, 1rem);
  }
  .recap {
    color: var(--muted); font-size: clamp(0.9rem, 1.5vw, 1.15rem);
    border-left: 3px solid var(--line); padding-left: 0.8em;
  }
  .loesung {
    background: var(--answer-bg); border-left: 5px solid var(--accent);
    border-radius: 0 6px 6px 0; padding: clamp(0.9rem, 1.8vw, 1.5rem) clamp(1rem, 2vw, 1.8rem);
    font-size: clamp(1.1rem, 2vw, 1.7rem); color: #14202b;
  }
  .loesung .answer-head { margin: 0 0 0.35em; }
  .answer-head {
    font-size: 0.62em; font-weight: 700; letter-spacing: 0.12em;
    text-transform: uppercase; color: var(--accent);
  }
  .bezug { margin: 0; font-size: clamp(0.85rem, 1.3vw, 1.05rem); color: var(--muted); }
  .bezug a {
    display: inline-block; padding: 0.4em 0.9em; border-radius: 6px;
    background: var(--card); border: 1px solid var(--line);
    color: var(--accent); font-weight: 600; text-decoration: none;
  }
  .bezug a:hover { border-color: var(--accent); }
  code {
    background: rgba(90, 143, 214, 0.14); border-radius: 4px;
    padding: 0.05em 0.35em; font-family: "Cascadia Mono", Consolas, monospace;
    font-size: 0.92em;
  }
  sub, sup { font-size: 0.72em; line-height: 0; position: relative; vertical-align: baseline; }
  sup { top: -0.45em; }
  sub { bottom: -0.25em; }
  #ctrl {
    position: fixed; bottom: 0; left: 0; right: 0;
    display: flex; gap: 0.5rem; align-items: center; justify-content: center;
    padding: 0.6rem 1rem; background: var(--card); border-top: 1px solid var(--line);
  }
  #ctrl button {
    font: inherit; font-size: 0.9rem; padding: 0.35rem 0.9rem; cursor: pointer;
    color: var(--fg); background: var(--card); border: 1px solid var(--line);
    border-radius: 6px;
  }
  #ctrl button:hover { border-color: var(--accent); color: var(--accent); }
  #counter { font-size: 0.85rem; color: var(--muted); min-width: 4.5em; text-align: center; }
  #btn-timer { font-variant-numeric: tabular-nums; min-width: 4.2em; }
  #btn-timer.laeuft { border-color: var(--accent); color: var(--accent); }
  #btn-timer.knapp { border-color: #c0392b; color: #c0392b; }
  #btn-timer.zeit { background: #fdecea; border-color: #c0392b; color: #c0392b; font-weight: 700; }
  @keyframes timer-alarm {
    0%, 100% { box-shadow: 0 0 0 0 rgba(192, 57, 43, 0.45); }
    50% { box-shadow: 0 0 0 10px rgba(192, 57, 43, 0); }
  }
  #btn-timer.alarm { animation: timer-alarm 0.7s ease-out 4; }
  /* Bildschirmblitz bei 0: halbtransparentes Rot plus kraeftiger Rand,
     fuenfmal pulsierend — auch auf dem Beamer deutlich sichtbar. */
  #flash {
    position: fixed; inset: 0; pointer-events: none; opacity: 0; z-index: 30;
    background: rgba(192, 57, 43, 0.3);
    box-shadow: inset 0 0 0 14px rgba(192, 57, 43, 0.65);
  }
  #flash.an { animation: screen-flash 0.65s ease-in-out 5; }
  @keyframes screen-flash {
    0%, 100% { opacity: 0; }
    50% { opacity: 1; }
  }
  @media (prefers-reduced-motion: reduce) {
    #flash.an { animation: none; }
    #btn-timer.alarm { animation: none; }
  }
  @media print {
    #ctrl { display: none !important; }
    #deck, html.js #deck { height: auto; min-height: 0; }
    .slide, html.js .slide {
      display: flex !important; height: auto; min-height: 0; padding: 1.5cm 1.2cm;
      page-break-after: always; break-after: page;
    }
    .next-hint { display: none; }
    #flash { display: none !important; }
    .bezug a { border: none; padding: 0; background: none; }
    .bezug a::after { content: " (" attr(href) ")"; word-break: break-all; font-weight: 400; }
    body { background: #fff; }
  }
</style>
</head>
<body>
  <div id="flash" aria-hidden="true"></div>
  <main id="deck">
    __SLIDES__
  </main>
  <nav id="ctrl">
    <button id="btn-prev" type="button" title="zurück (Pfeil links)">‹ Zurück</button>
    <button id="btn-next" type="button" title="weiter (Pfeil rechts)">Weiter ›</button>
    <span id="counter"></span>
    <button id="btn-timer" type="button" title="__TIMER__-Sekunden-Countdown (T), Alarm bei 0">__TIMER__ s</button>
    <button id="btn-full" type="button" title="Vollbild (F)">Vollbild</button>
  </nav>
  <script>
  (function () {
    var slides = Array.prototype.slice.call(document.querySelectorAll('.slide'));
    var counter = document.getElementById('counter');
    var btnTimer = document.getElementById('btn-timer');
    var flashEl = document.getElementById('flash');
    var TIMER_SECONDS = __TIMER__;
    var index = 0;
    var remaining = TIMER_SECONDS;
    var tick = null;

    function render() {
      slides.forEach(function (s, k) { s.classList.toggle('active', k === index); });
      counter.textContent = (index + 1) + ' / ' + slides.length;
      resetTimer();
    }
    function go(step) {
      index = Math.max(0, Math.min(slides.length - 1, index + step));
      render();
    }
    function toggleFullscreen() {
      if (document.fullscreenElement) { document.exitFullscreen(); }
      else if (document.documentElement.requestFullscreen) { document.documentElement.requestFullscreen(); }
    }

    /* Alarm ohne Audiodatei: fuenf Toene per Web Audio API, rund 2,8 s lang.
       Der Kontext wird beim Start des Countdowns angelegt (Nutzeraktion), sonst
       blockieren die Browser die Wiedergabe. */
    var ALARM_BEEPS = 5;  /* Anzahl der Toene */
    var BEEP_ON = 0.4;    /* Tonlaenge in s */
    var BEEP_GAP = 0.55;  /* Abstand zwischen den Toenen in s */
    var audioCtx = null;
    function ensureAudio() {
      try {
        var Ctx = window.AudioContext || window.webkitAudioContext;
        if (!Ctx) return null;
        if (!audioCtx) audioCtx = new Ctx();
        if (audioCtx.state === 'suspended') audioCtx.resume();
        return audioCtx;
      } catch (err) {
        return null;
      }
    }
    function beep() {
      var ctx = ensureAudio();
      if (!ctx) return;
      var now = ctx.currentTime;
      for (var i = 0; i < ALARM_BEEPS; i += 1) {
        var start = now + i * BEEP_GAP;
        var osc = ctx.createOscillator();
        var gain = ctx.createGain();
        osc.type = 'sine';
        osc.frequency.value = 880;
        gain.gain.setValueAtTime(0.0001, start);
        gain.gain.exponentialRampToValueAtTime(0.3, start + 0.02);
        gain.gain.setValueAtTime(0.3, start + BEEP_ON - 0.08);
        gain.gain.exponentialRampToValueAtTime(0.0001, start + BEEP_ON);
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start(start);
        osc.stop(start + BEEP_ON + 0.02);
      }
    }
    function alarm() {
      beep();
      [[btnTimer, 'alarm'], [flashEl, 'an']].forEach(function (pair) {
        pair[0].classList.remove(pair[1]);
        void pair[0].offsetWidth; /* Animation neu anwerfen */
        pair[0].classList.add(pair[1]);
      });
    }

    function paintTimer() {
      btnTimer.textContent = remaining > 0 ? remaining + ' s' : 'Zeit';
      btnTimer.classList.toggle('laeuft', remaining > 0 && tick !== null);
      btnTimer.classList.toggle('knapp', remaining > 0 && remaining <= 10);
      btnTimer.classList.toggle('zeit', remaining <= 0);
    }
    function resetTimer() {
      if (tick !== null) { clearInterval(tick); tick = null; }
      remaining = TIMER_SECONDS;
      btnTimer.classList.remove('alarm');
      flashEl.classList.remove('an');
      paintTimer();
    }
    function toggleTimer() {
      if (tick !== null) { resetTimer(); return; }
      ensureAudio();
      remaining = TIMER_SECONDS;
      tick = setInterval(function () {
        remaining -= 1;
        if (remaining <= 0) {
          clearInterval(tick);
          tick = null;
          remaining = 0;
          alarm();
        }
        paintTimer();
      }, 1000);
      paintTimer();
    }

    document.addEventListener('keydown', function (e) {
      switch (e.key) {
        case 'ArrowRight': case 'ArrowDown': case 'PageDown': case ' ': case 'n':
          e.preventDefault(); go(1); break;
        case 'ArrowLeft': case 'ArrowUp': case 'PageUp': case 'p':
          e.preventDefault(); go(-1); break;
        case 'Home': index = 0; render(); break;
        case 'End': index = slides.length - 1; render(); break;
        case 't': case 'T': e.preventDefault(); toggleTimer(); break;
        case 'f': case 'F': toggleFullscreen(); break;
      }
    });
    document.getElementById('btn-prev').addEventListener('click', function () { go(-1); });
    document.getElementById('btn-next').addEventListener('click', function () { go(1); });
    btnTimer.addEventListener('click', toggleTimer);
    document.getElementById('btn-full').addEventListener('click', toggleFullscreen);
    render();
  })();
  </script>
</body>
</html>
"""


def build(path: Path) -> Path:
    meta, questions = parse_week(path)
    for question in questions:
        for problem in lint(question):
            print(f"  Warnung: {path.name}: {problem}", file=sys.stderr)
    slides = [title_slide(meta, len(questions))]
    for question in questions:
        slides.append(question_slide(meta, len(questions), question))
        slides.append(answer_slide(meta, len(questions), question))
    document = (
        TEMPLATE.replace("__WOCHE__", meta["woche"])
        .replace("__THEMA__", meta["thema"])
        .replace("__TIMER__", str(TIMER_SECONDS))
        .replace("__SLIDES__", "\n    ".join(slides))
    )
    target = path.with_suffix(".html")
    target.write_text(document, encoding="utf-8")
    print(f"  {path.name} -> {target.name} ({len(questions)} Fragen, {len(slides)} Folien)")
    return target


def main(argv: list[str]) -> int:
    if argv:
        sources = [Path(a) if Path(a).is_absolute() else BASE / a for a in argv]
    else:
        sources = sorted(BASE.glob(SOURCE_GLOB))
    if not sources:
        print(f"Keine {SOURCE_GLOB} in {BASE} gefunden", file=sys.stderr)
        return 1
    for source in sources:
        if not source.is_file():
            print(f"{source} existiert nicht", file=sys.stderr)
            return 1
        build(source)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
