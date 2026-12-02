# Screenshots

Real output of the tools at factory version 0.51.0, made on Linux (Landlock) in scratch folders outside the repository on 2026-12-02, in the one vocabulary of [the words](../WORDS.md). Every person in them is `human:throwaway-placeholder` or an agent, and every repository one of the examples' made-up ones.

| Image | What it is, and how it was made |
|---|---|
| `registration-request-summary.png` | The top of a request to register the plan as `sf.py request-registration` writes it: `studies/TRIAL-1/registration-request/EVIDENCE.md` from following [FIRST-STUDY.md](../FIRST-STUDY.md) to block 1 in GitHub mode, cut at "The five-minute version" |
| `waiting-on-your-approval.png` | The required check's words before anyone approves: `verify_request.py` run by hand on that study's branch, committed, with a pull request event written in GitHub's shape (the App's bot as author) and no reviews; it exited 3 and wrote the check run `request-check`, `action_required`. The summary is cut before the request's own summary |
| `terminal-doctor-local.png` | `doctor.py --repo .` in a copy of this repository set to local mode and rendered, before the first act: nothing missing |
| `terminal-sf-status.png` | `sf.py status` of the system trial in local mode right after `sf.py register` by the placeholder person, the long `definition` and `models` blocks and the ledger's full path replaced by marked notes. Its `standings` line names the five standings |
| `report-page.png` | `report.html` from the stand-alone example's scratch folder (`uv run examples/stand-alone/run.py`), cut after "Waiting on a person" |
| `hub-page.png` | `site/index.html` from the hub example's scratch folder (`uv run examples/hub/run.py`), cut after "Waiting on a person, in all" |
| `terminal-check-factory.png` | `check_factory.py` in a copy of this repository |
| `terminal-explore-status.png` | `explore.py status` at a terminal, of an exploratory study made by following [FIRST-EXPLORATION.md](../FIRST-EXPLORATION.md) to its hand-over, the answer to "is it worth testing?" told to the agent |

Markdown was turned into HTML with the Python package `markdown` and plain GitHub-like styling (16 px text); terminal output was set as printed in a 15 px monospace block under a one-line caption. Each page was taken with headless Chrome (`google-chrome --headless=new --no-sandbox --hide-scrollbars --window-size=960,H --force-device-scale-factor=1 --screenshot`; the hub page at 1100 wide, so its table fits), the white below the content cropped, and the image reduced to 64 colours with Pillow and saved optimised; each is under 300 KB.

**The walkthrough's pictures** (`docs/walkthrough/`), from the warming study of [the walkthrough](../WALKTHROUGH.md), played in local mode at factory version 0.51.0 on 2026-12-02. `break-scan.png` is the figure the exploratory study's analysis A-004 drew, and `simulation-study.png` the one the plan's simulation study drew, each as the analysis wrote it. `notebook-variation.png` is the notebook `sf.py notebook` wrote, with the scientist's variation cell added, served by `uv run --no-config --with marimo==0.26.0 --with numpy --with pyyaml --with matplotlib marimo run <notebook> --headless -p 2719` and taken with Playwright's Chromium at 1100 by 1400 after 25 seconds (a page view, not the full page). The column was cropped (marimo's menu button left out), the white trimmed, and the image reduced to 64 colours with Pillow's octree quantizer (the median cut loses the red of the held-out months) and saved optimised. `marimo export html` loads marimo's frontend from the web and renders blank offline, so `marimo run` was used.

**Not made.** An exported marimo page of an analysis: `explore.py run --export html` keeps the page, but it loads marimo's frontend from the web to draw itself, so with no network it shows nothing.
