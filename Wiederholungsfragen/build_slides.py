#!/usr/bin/env python3
"""Erzeugt aus jeder Woche-*.md eine eigenstaendige Praesentations-HTML.

    uv run --frozen python Wiederholungsfragen/build_slides.py [Datei.md ...]

Ohne Argumente werden alle Woche-*.md im Ordner gebaut. Reines Python-Standardlib:
kein Quarto, kein CDN, die HTML laeuft offline per Doppelklick im Browser.
Formatregen und Bedienung siehe AGENTS.md im selben Ordner.

Die Seite funktioniert auch ohne JavaScript: dann stehen alle Fragen
untereinander, und der Loesungsteil laesst sich ueber das native
<details>-Element aufklappen.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
SOURCE_GLOB = "Woche-*.md"
REQUIRED_META = ("woche", "datum", "jahrgang", "thema", "skript")
EXPECTED_QUESTIONS = 5
# Basis-URL des veroeffentlichten Skriptums; die Links im Loesungsteil zeigen
# auf <SITE_URL><Kapitel>.html#<Anker>.
SITE_URL = "https://lg-eng.github.io/MTRS-Skript/"

FM_RE = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*\n", re.S)
QUESTION_RE = re.compile(r"^##[ \t]+Frage[ \t]+(\d+)[ \t]*[\u2014\u2013-][ \t]*(.+?)[ \t]*$", re.M)
BRACKET_UNIT_RE = re.compile(r"\w\s*\[(?:[mkM]?V|[mk]?A|[mk]?W|Ω|[kM]?Hz|m?s|µs)\]")


def inline(text: str) -> str:
    """Minimales Inline-Markdown: **fett**, `code`; HTML-Tags bleiben erhalten."""
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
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
      <p class="meta">{total} Fragen · Skript: <code>{meta["skript"]}</code></p>
      <p class="keys">→ nächste Frage &nbsp;·&nbsp; A oder Klick auf „Lösung anzeigen" &nbsp;·&nbsp; F Vollbild &nbsp;·&nbsp; Strg+P druckt alles mit Lösungen</p>
      <p class="keys">Jede Lösung verlinkt die zugehörige Stelle im Skriptum.</p>
    </section>"""


def question_slide(meta: dict[str, str], total: int, q: dict[str, str]) -> str:
    reference = inline(q["reference"])
    url = script_url(q["reference"])
    if url:
        reference = f'<a href="{url}" target="_blank" rel="noopener">{reference}</a>'
    return f"""<section class="slide" id="frage-{q["number"]}">
      <div class="bar"><span class="kicker">Frage {q["number"]} / {total} · {q["kind"]}</span><span>{meta["thema"]}</span></div>
      <div class="frage">{md_to_html(q["text"])}</div>
      <details class="answer">
        <summary><span class="summary-label">Lösung anzeigen</span></summary>
        <div class="answer-body">
          <p class="answer-head">Lösung</p>{md_to_html(q["answer"])}
          <p class="bezug">Im Skriptum nachlesen: {reference}</p>
        </div>
      </details>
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
  /* Grundzustand ohne JavaScript: alle Fragen untereinander, scrollbar. */
  #deck { min-height: 100vh; }
  .slide {
    display: flex; flex-direction: column; justify-content: center;
    gap: clamp(0.8rem, 2vw, 1.6rem); min-height: 100vh;
    padding: clamp(1.5rem, 5vw, 4rem) clamp(1.5rem, 6vw, 6rem);
  }
  /* Mit JavaScript: Folienmodus, eine Frage pro Bildschirm. */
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
  .frage p, .answer-body p { margin: 0 0 0.6em; }
  .frage ul, .answer-body ul { margin: 0 0 0.6em; padding-left: 1.2em; }
  details.answer {
    background: var(--answer-bg); border-left: 5px solid var(--accent);
    border-radius: 0 6px 6px 0; font-size: clamp(1rem, 1.7vw, 1.5rem);
  }
  details.answer > summary {
    cursor: pointer; padding: 0.6em 1em; list-style: none;
    font-size: clamp(0.9rem, 1.4vw, 1.15rem); font-weight: 600;
    letter-spacing: 0.04em; color: var(--accent);
  }
  details.answer > summary::-webkit-details-marker { display: none; }
  details.answer > summary::before { content: "▸ "; }
  details.answer[open] > summary::before { content: "▾ "; }
  details.answer[open] > summary { border-bottom: 1px solid var(--line); }
  .summary-label { text-transform: none; }
  .answer-body { padding: 0.9em 1em 1em; color: #14202b; }
  .answer-head {
    margin: 0 0 0.35em; font-size: 0.68em; font-weight: 700;
    letter-spacing: 0.12em; text-transform: uppercase; color: var(--accent);
  }
  .bezug { margin: 0.9em 0 0; font-size: 0.8em; color: var(--muted); }
  .bezug a {
    color: var(--accent); text-decoration: none; font-weight: 600;
    border-bottom: 1px solid currentColor;
  }
  .bezug a:hover { color: #2f6cb5; }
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
  @media print {
    #ctrl { display: none !important; }
    #deck, html.js #deck { height: auto; min-height: 0; }
    .slide, html.js .slide {
      display: flex !important; height: auto; min-height: 0; padding: 1.5cm 1.2cm;
      page-break-after: always; break-after: page;
    }
    details.answer { display: block; }
    details.answer::details-content { content-visibility: visible !important; }
    details.answer > .answer-body { display: block !important; }
    .bezug a { border-bottom: none; }
    .bezug a::after { content: " (" attr(href) ")"; word-break: break-all; font-weight: 400; }
    body { background: #fff; }
  }
</style>
</head>
<body>
  <main id="deck">
    __SLIDES__
  </main>
  <nav id="ctrl">
    <button id="btn-prev" type="button" title="zurück (Pfeil links)">‹ Zurück</button>
    <button id="btn-answer" type="button" title="Lösung ein-/ausblenden (A)">Lösung</button>
    <button id="btn-next" type="button" title="weiter (Pfeil rechts)">Weiter ›</button>
    <span id="counter"></span>
    <button id="btn-full" type="button" title="Vollbild (F)">Vollbild</button>
  </nav>
  <script>
  (function () {
    var slides = Array.prototype.slice.call(document.querySelectorAll('.slide'));
    var counter = document.getElementById('counter');
    var btnAnswer = document.getElementById('btn-answer');
    var index = 0;

    function answerOf(slide) { return slide.querySelector('details.answer'); }

    function render() {
      slides.forEach(function (s, k) {
        s.classList.toggle('active', k === index);
        var a = answerOf(s);
        if (a && a.open && k !== index) a.open = false;
      });
      counter.textContent = (index + 1) + ' / ' + slides.length;
      btnAnswer.disabled = !answerOf(slides[index]);
    }
    function go(step) {
      index = Math.max(0, Math.min(slides.length - 1, index + step));
      render();
    }
    function toggleAnswer() {
      var a = answerOf(slides[index]);
      if (a) a.open = !a.open;
    }
    function toggleFullscreen() {
      if (document.fullscreenElement) { document.exitFullscreen(); }
      else if (document.documentElement.requestFullscreen) { document.documentElement.requestFullscreen(); }
    }
    function openAll() {
      Array.prototype.forEach.call(document.querySelectorAll('details.answer'), function (d) {
        d.open = true;
      });
    }

    document.addEventListener('keydown', function (e) {
      var onSummary = e.target && e.target.tagName === 'SUMMARY';
      if (onSummary && (e.key === 'Enter' || e.key === ' ')) return;
      switch (e.key) {
        case 'ArrowRight': case 'ArrowDown': case 'PageDown': case ' ': case 'n':
          e.preventDefault(); go(1); break;
        case 'ArrowLeft': case 'ArrowUp': case 'PageUp': case 'p':
          e.preventDefault(); go(-1); break;
        case 'Home': index = 0; render(); break;
        case 'End': index = slides.length - 1; render(); break;
        case 'a': case 'A': case 'Enter': e.preventDefault(); toggleAnswer(); break;
        case 'f': case 'F': toggleFullscreen(); break;
      }
    });
    document.getElementById('btn-prev').addEventListener('click', function () { go(-1); });
    document.getElementById('btn-next').addEventListener('click', function () { go(1); });
    btnAnswer.addEventListener('click', toggleAnswer);
    document.getElementById('btn-full').addEventListener('click', toggleFullscreen);
    window.addEventListener('beforeprint', openAll);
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
    slides += [question_slide(meta, len(questions), q) for q in questions]
    document = (
        TEMPLATE.replace("__WOCHE__", meta["woche"])
        .replace("__THEMA__", meta["thema"])
        .replace("__SLIDES__", "\n    ".join(slides))
    )
    target = path.with_suffix(".html")
    target.write_text(document, encoding="utf-8")
    print(f"  {path.name} -> {target.name} ({len(questions)} Fragen)")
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
