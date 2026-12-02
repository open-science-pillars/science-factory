# {{NAME}}: the hub

This repository is the hub of a group of scientists who share one science factory and work in several study repositories. It keeps no studies. It holds what the group shares:

- `hub.yaml`: the group, the factory it shares and its version, the member study repositories (public or private) and the people who work in each, by GitHub login.
- `knowledge/`: the group's knowledge base, a wiki every member's agents read. A page is signed only by a responsible scientist's own `verified` line, added by a pull request here.
- `.github/workflows/hub.yml`: rebuilds one page from every member's report and waiting list, on a schedule, and publishes it to GitHub Pages.
- `.github/workflows/hub-check.yml`: on every pull request, checks `hub.yaml` and every member's pin.
- `tools/` and `factory/`: the science factory's tools and the factory itself, which the workflows run. Pin them with `tools/factory_update.py pin`.

What waits on you, across every member: `uv run tools/hub.py waiting --hub . --person YOUR-LOGIN` after `uv run tools/hub.py gather --hub .`.

Who can read the page. `hub.yaml` says `page: public` or `page: private`. On a public page a private member is read and listed, and nothing it holds is shown. A public page shows each public member's studies, their stages and, once held-out data was unblinded, the outcome. Members share no record of unblindings: a window one member unblinded is not refused in another, so the group agrees in words who unblinds what.
