# {{NAME}}: the hub

This repository is the hub of a group of scientists who share one science factory and work in several study repositories. It keeps no studies. It holds what the group shares:

- `hub.yaml`: the group, the factory it shares and its version, the member study repositories (public or private) and the people who work in each, by GitHub login.
- `knowledge/`: the group's knowledge base, a wiki every member's agents read. A page is signed only by a steward's own `verified` line, added by a pull request here.
- `openings/`: the registry of openings, a static STAC catalog: one Item for each opening of fresh data in any member, so that no window is opened twice.
- `findings/`: the catalog of findings, a static STAC catalog: one Item for each signed finding whose lock and signature GitHub confirmed, with the finding beside it by checksum.
- `.github/workflows/hub.yml`: rebuilds one page from every member's report and waiting list, on a schedule, and publishes it to GitHub Pages.
- `.github/workflows/hub-check.yml`: on every pull request, checks `hub.yaml`, every member's pin and the catalog of findings.
- `tools/` and `factory/`: the science factory's tools and definition, which the workflows run. Pin them with `tools/factory_update.py pin`.

What waits on you, across every member: `uv run tools/hub.py waiting --hub . --person YOUR-LOGIN` after `uv run tools/hub.py gather --hub .`.

Who can read the page. `hub.yaml` says `page: public` or `page: private`. On a public page a private member is read and listed, and nothing it holds is shown. A public page shows each public member's studies, their stages and, once fresh data was opened, the outcome. The science factory's `docs/A-GROUP.md` says how to run a hub.
