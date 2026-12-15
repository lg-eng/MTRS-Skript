# Plan: make MTRS-Skript fit for contributors

Status: **open**, written 2026-12-15. HWE-Skript is already migrated and is the worked example — see its
commits `60bd178` (vendor the helper, root-relative includes) and `ef8bf06` (tidy, pins, CI gate).
This is a working note, not book content. Delete it once the work is done.

## Why this is needed

Every chapter pulls the helper in with a path that leaves the repository:

```
{{< include ../../../../Common/QuartoBookHelpers/QuartoBookHelpers.qmd >}}
```

`02_Scripts/Common/QuartoBookHelpers/` belongs to no git repository, so a clone of this book cannot be
rendered by anyone but you. On top of that the `../` depth differs per chapter, so moving a chapter
breaks the render silently.

Quarto resolves a **leading slash** against the project root (verified on 1.10.19 with a nested test
project), so the depth stops mattering. The fix is therefore: one copy of the helper inside the repo,
every include rewritten to `/Common/QuartoBookHelpers.qmd`.

## Current state (measured 2026-12-15)

- **15 include lines in 15 chapters**, all four levels deep. Check with
  `git grep -n QuartoBookHelpers -- '*.qmd'`, after the change expect
  `git grep -n "include /Common/QuartoBookHelpers.qmd"`.
- Repo: `main` == `origin/main` at `afb65ff`, remote `lg-eng/MTRS-Skript`.
- Environment: `pyproject.toml` with `requires-python >=3.12,<3.13` (jupyter, matplotlib, numpy,
  paho-mqtt, pandas, plotly, quantiphy, requests, scipy, sympy) and a `uv.lock` that is **gitignored**.
  So contributors get no pins at all — the opposite problem to HWE, which now pins 16 packages.
- `.gitignore` already ignores `.ipynb_checkpoints/` at any depth. Nothing to fix.
- Missing for contributors: `LICENSE`, `CONTRIBUTING.md`, `.github/`.
- `_quarto.yml`: `license: "CC BY"`, `repo-actions: [issue]` (no *Edit this page* link).
- The repo has its own `AGENTS.md` with content and style rules. It says nothing about the helper, so
  the migration below does not conflict with it.

## Steps

1. **Vendor the helper**, byte-identical to the copy HWE now ships:

   ```bash
   cd "/c/Users/leo/OneDrive - HTL Anichstrasse/02_Scripts/MTRS/Quarto/MTRS-Skript"
   mkdir -p Common
   cp "../../../HWE/Quarto/HWE-Skript/Common/QuartoBookHelpers.qmd" Common/QuartoBookHelpers.qmd
   cmp "../../../HWE/Quarto/HWE-Skript/Common/QuartoBookHelpers.qmd" Common/QuartoBookHelpers.qmd
   ```

   `Common/QuartoBookHelpers.qmd` is not in the chapter list, so it is not rendered as a page.

2. **Rewrite the includes** (one line per chapter, all 15 files):

   ```bash
   files=$(git grep -l "QuartoBookHelpers/QuartoBookHelpers.qmd" -- '*.qmd')
   sed -i -E 's#\{\{< include (\.\./)+Common/QuartoBookHelpers/QuartoBookHelpers\.qmd >\}\}#{{< include /Common/QuartoBookHelpers.qmd >}}#g' $files
   git grep -n "include /Common/QuartoBookHelpers.qmd" -- '*.qmd'   # expect 15
   ```

3. **Share the environment.** `uv.lock` is ignored, which is backwards for a lockfile: commit it (drop
   `uv.lock` from `.gitignore`) and document `uv sync` in the contributing guide. Do not add a
   `requirements.txt` alongside it — HWE uses one only because it has no `pyproject.toml`.

4. **`LICENSE`** matching `license: "CC BY"`:

   ```bash
   curl -sSL -o LICENSE https://creativecommons.org/licenses/by/4.0/legalcode.txt
   ```

   Then set `license: "CC BY 4.0"` in `_quarto.yml` so the config and the file agree.

5. **`CONTRIBUTING.md`** — take HWE's as the template, swap `pip install -r requirements.txt` for
   `uv sync` and the paths for this book's structure.

6. **`repo-actions: [edit, issue]`** in `_quarto.yml`, so every page offers *Edit this page*.

7. **CI gate** — copy `.github/scripts/check_includes.py` and `.github/workflows/checks.yml` from
   HWE-Skript unchanged. `check_includes.py` derives the project root from its own path, so it needs no
   editing; it walks `git ls-files '*.qmd'` and fails when an include target is missing.

## Verify before you push

1. Old state fails: `git archive HEAD | tar -x -C /tmp/mtrs-before` then render there — expect
   `Include directive failed ... could not find file`.
2. New state renders with nothing outside the repo: copy the working tree to `/tmp` **without** `.git`
   and `.venv`, render with `QUARTO_PYTHON` pointing at `.venv`, expect exit 0 and one page per chapter.
3. Output unchanged: compare equation label ids, `<img>` counts and plotly div counts per page against
   the existing `_book/`. HWE came out identical on all three measures.

## Needs explicit go-ahead

- Committing and pushing the migration.
- Committing `uv.lock`, which changes the repo's ignore rules.
- Publishing: `gh-pages` exists and is written by hand.

## Open question

`symbols.py` and `tools.py` sit in the repo root next to the helper's role. Worth deciding whether they
belong in `Common/` as well, or stay where they are. Left alone here.
