# Screenshots

Real output of the tools at definition 0.38.0, made in scratch folders outside the repository on 2026-11-29. Every person in them is `human:throwaway-placeholder` or an agent, and every repository one of the examples' made-up ones.

**The pages.** `report-page.png` is `report.html` from the stand-alone example's scratch folder (`uv run examples/stand-alone/run.py`). `hub-page.png` is `site/index.html` from the hub example's (`uv run examples/hub/run.py`). `lock-request-evidence.png` is that study's `studies/STUDY-B/lock-request/EVIDENCE.md`, turned into HTML with the Python package `markdown` and plain GitHub-like styling, since GitHub draws it on the pull request. Each was taken with headless Chrome: `google-chrome --headless=new --no-sandbox --hide-scrollbars --window-size=640,H --force-device-scale-factor=1.5 --screenshot` (the hub page at 1000 wide and scale 1, so its table fits). The bottom was cropped at a section's end.

**The terminal images.** Each command's output, as printed, set in a monospace block in an HTML page (13 px at scale 1.5) and taken the same way: `check_factory.py` in a clone; `explore.py status` of an exploration made by following [FIRST-EXPLORATION.md](../FIRST-EXPLORATION.md) to its hand-over; `openings.py timeline` of the stand-alone example's gauge record, with its studies and registry; `sf.py status` of the stand-alone example's study at its practice lock, with the long `definition` and `models` blocks replaced by a marked note.

Every image was reduced to 64 colours with Pillow and saved optimised; each is under 300 KB.

**Not made.** An exported marimo page of a look: `explore.py look --export html` works offline and keeps the page, but the page loads marimo's frontend from a CDN to draw itself, so with no network it shows nothing.
