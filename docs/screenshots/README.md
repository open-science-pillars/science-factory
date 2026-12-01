# Screenshots

Real output of the tools at definition 0.43.0, made on Linux (Landlock) in scratch folders outside the repository on 2026-11-30; the two local-mode pictures (`terminal-doctor-local.png`, `terminal-sf-status.png`) were made again at 0.44.0 the same day, and `lock-request-summary.png` and `terminal-explore-status.png` at 0.48 on 2026-12-01 (the others still show 0.43 or 0.44 wording in places, such as "lock" or a hyphenated fit verdict). Every person in them is `human:throwaway-placeholder` or an agent, and every repository one of the examples' made-up ones.

| Image | What it is, and how it was made |
|---|---|
| `lock-request-summary.png` | The top of a request to register the plan as `sf.py request-lock` writes it: `studies/TRIAL-1/lock-request/EVIDENCE.md` from following [FIRST-STUDY.md](../FIRST-STUDY.md) to block 1 in GitHub mode at 0.48.0, cut at "The five-minute version" |
| `waiting-on-your-approval.png` | The required check's words before anyone approves: `verify_request.py` run by hand on that study's pushed branch, with a pull request event written in GitHub's shape (the App's bot as author) and no reviews; it exited 3 and wrote the check run `request-check`, `action_required`. The summary is cut before the request's own thirty seconds |
| `terminal-doctor-local.png` | `doctor.py --repo .` in a copy of this repository set to local mode and rendered, before the first act, at 0.44.0: nothing missing |
| `terminal-sf-status.png` | `sf.py status` of the local system trial right after `sf.py lock --local` by the placeholder person, at 0.44.0, the long `definition` and `models` blocks replaced by a marked note. Its `standings` line names the five standings |
| `report-page.png` | `report.html` from the stand-alone example's scratch folder (`uv run examples/stand-alone/run.py`), cut after "Waiting on a person" |
| `hub-page.png` | `site/index.html` from the hub example's scratch folder (`uv run examples/hub/run.py`), cut after "What there is, by stage" |
| `terminal-check-factory.png` | `check_factory.py` in a copy of this repository |
| `terminal-explore-status.png` | `explore.py status` at a terminal, at 0.48.1, of an exploration made by following [FIRST-EXPLORATION.md](../FIRST-EXPLORATION.md) to its hand-over, the answer to "is it worth testing?" told to the agent |

Markdown was turned into HTML with the Python package `markdown` and plain GitHub-like styling (16 px text); terminal output was set as printed in a 15 px monospace block. The 0.48 pictures were made the same way by a script in a scratch folder (Markdown by the package `markdown`, cropping and the 64 colours by Pillow). Each page was taken with headless Chrome (`google-chrome --headless=new --no-sandbox --hide-scrollbars --window-size=960,H --force-device-scale-factor=1 --screenshot`; the hub page at 1100 wide, so its table fits), the white below the content cropped, and the image reduced to 64 colours with Pillow and saved optimised; each is under 300 KB.

**Not made.** An exported marimo page of a look: `explore.py look --export html` keeps the page, but it loads marimo's frontend from the web to draw itself, so with no network it shows nothing.
