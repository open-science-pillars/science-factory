# Rename history

*History: the words and names this factory used before, for anyone reading an older record, review or commit. Today's words are in [docs/WORDS.md](../WORDS.md).*

The factory changed its words three times on 2026-11-25 and 2026-11-26: once to plain words a scientist uses, once to put the names on disk in step with the words, and once to follow the layout of Warp Factories and the owner's vocabulary. The long review files, written in between, keep the words of their day; they are now in `docs/history/reviews/`. The full layered list that stood here is in the git history of `docs/WORDS.md`.

## The main renames

| Before | Now |
|---|---|
| work order | study |
| brief | request |
| registration | analysis plan |
| D0, D1 planted truth, D2 development data, D3 confirmatory data | plan check, known-answer test, working data, held-out data (and in the scientist's word, fresh data) |
| G1, freeze; G2 | the lock; the steward's signature |
| look (of held-out data) | opening |
| broker | access gate |
| ledger | study log |
| spine | study tool |
| blueprint, factory definition, then the procedure | the definition (the `factory/` tree); "procedure" now means only the list of stages |
| flag | note |
| foreman, framer, curator, reviewer, then assistants | the coordinating, analysis, curating and review agents |
| scorers, then deterministic scorers | checks (the files stay in `scorers/`) |
| hypothesis card | lead |
| an item a review raised: a finding | a hole ("finding" is only the signed result) |
| capability (one factory per capability) | the `home` block: the repository where the science lives |
| bundle, concept | wiki, page |
| place (where a job computes) | runner |
| runner (what starts an agent) | harness |
| harness (the script that drives the blind test) | driver |
| practice run | practice |

## Names on disk

| Before | Now |
|---|---|
| `mvp/` | `tools/`, `factory/`, `methods/`, `compute/` |
| `work-orders/WO-0000` | `studies/STUDY-0000` |
| `registration.yaml`, `ledger.jsonl`, `looks.jsonl` | `analysis-plan.yaml`, `study-log.jsonl`, `openings.jsonl` |
| `improvement-memory.jsonl` | `factory/change-log.jsonl` |
| `flags/FLAG-001.json` | `notes/NOTE-001.json` |
| `d1_experiments.py`, `worlds.py`, `acceptance.py` | `known_answer_tests.py`, `test_cases.py`, `system_trial.py` |
| `compute/targets.yaml`, then `compute/places.yaml` | `factory/runners/<name>.yaml` |
| `assistants/<name>.md` | `factory/agents/<name>/agent.md` |
| `factory/procedure.yaml` | `factory/factory.yaml` |
| `name: osp-science-factory`; the `capability` block | `name: science-factory`; the `home` block |
| `docs/DESIGN.md`, `docs/PLAN.md`, `docs/TWO-WAYS-OF-WORKING.md` | `docs/HOW-IT-WORKS.md`, `docs/CREATE-A-FACTORY.md`, `docs/FIRST-STUDY.md`, `compute/README.md`; the old pages are in git history only |
| `docs/reviews/ASSISTANTS-AND-EXPLORING.md`, then `docs/reviews/AGENTS-AND-EXPLORING.md` | `docs/history/reviews/AGENTS-AND-EXPLORING.md` |
| `docs/reviews/RED-TEAM.md`, `docs/reviews/SCIENTISTS.md` | `docs/history/reviews/`; the register stays at `docs/reviews/README.md` |
| `docs/roadmap-initiative.yaml` | removed: GitHub issues, milestones and a Project board take its place |

## Options and keys

| Before | Now |
|---|---|
| `--wo`, `--tier D1`, `look --tier D3` | `--study`, `test known-answers`, `open-held-out` |
| `--procedure`, `--place` | `--factory`, `--runner` |
| `flag --note`, `resolve --flag` | `note --text`, `resolve --note` |
| plan keys `estimand`, `data.development`, `data.confirmatory`, `outcome_fields`, `design_fields`, `look_budget` | `quantity_estimated`, `data.working`, `data.held_out`, `withheld_values`, `observation_metadata`, `openings_allowed` |
| plan key `claim_class` | removed |
| request line "What could be held out" | "Data I have not looked at" |

## Removed in the simplification (definitions 0.26.0 to 0.35.0)

Commands, options and words that the simplification of November 2026 took out, each with what to use now. Nothing a person or an agent needs went with them; a check that answered a finding stayed, or moved with the code it checks.

| Removed | At | Use now |
|---|---|---|
| `stac.py validate`, `stac.py search`, `stac.py index` | 0.27.0 | nothing called them: validation runs in `fresh_data.py describe` and `hub.py findings check`, a search in a proposal and the opening, and the indexes have `openings.py index` and `hub.py findings index`; `stac.py` keeps `selftest` |
| `knowledge.py import` (and R1-09's checks with it) | 0.27.0 | a knowledge base by reference (`factory/knowledge/<name>.yaml`, `tools/extensions.py`); R1-09 is recorded as removed with the command, not as fixed again |
| `sf.py show-finding` | 0.27.0 | `sf.py status --study DIR --finding` |
| `check_roles.py [--root DIR] [--use-workspace-code]` | 0.27.0 | `check_factory.py`, whose `roles` rule runs the same checks; `check_roles.py --selftest` stays |
| `fresh_data.py reveal --seed-file` | 0.27.0 | nothing: a seed is never handed in, and the command now has no option for one, so the parser refuses it |
| `explore.py start --how`, `--set-aside-window`, `--set-aside-sites`, `--set-aside-release`, `--release-cut-off`, `--why` | 0.29.0 | `explore.py start --fresh-data PROPOSAL`: the start takes all of them from the proposal (`fresh_data.py propose`); or `--nothing-set-aside REASON` with `--subject` |
| the three ways an exploration could only type (contrasting conditions, another instrument or record, forecasts scored later) | 0.29.0 | proposals of their own: `fresh_data.py propose --kind contrasting-conditions`, `another-record` (`--records`), `forecasts-scored-later` |
| a proposal's `set_aside_with` (the start's flags) | 0.29.0 | `set_aside_as`, the kind in the start's words; the start needs only `--fresh-data` |
| `home.not_yet_shared` in `factory.yaml` (stale: the registry of openings is that shared record) | 0.30.0 | `home.registry`, the registry the factory shares, which the lock request, the opening and a proposal then ask without `--registry` |
| `factory/runners/batch-scheduler.yaml`, `cloud-batch.yaml`, `maap.yaml` (written down, never built) | 0.31.0 | a proposal, `docs/proposals/runners-not-built.md`; the runner concept, its contract and the `local` runner stay |
| the factory server's `start_exploration` arguments `how`, `set_aside_window`, `set_aside_sites`, `set_aside_release`, `release_cut_off`, `why` | 0.29.0 | `fresh_data`, required |
| the factory's own metadata form as a file (`subject`, `items`, `files`, `releases` in JSON or YAML), read by `fresh_data.py propose --metadata` | 0.32.0 | a STAC description: a Collection with `sf:subject` and `sf:releases`, and Items with `sf:site`, `sf:region`, `sf:series`, `sf:release` and `sf:count` (the skill `propose-fresh-data`); the form stays only as the shape the tool reads STAC into |
| `fresh_data.py describe --out FILE.yaml` (and the factory server's `out` for the describe step) | 0.32.0 | `fresh_data.py describe --stac DIR`, now required |
| `examples/stand-alone/metadata.yaml` | 0.32.0 | `examples/stand-alone/stac/` (a Collection and its Items as NDJSON) |
| `harness`, `repository`, `protected_branch`, `merge_methods` and `approvals` under each act of `procedure.acts_by_people`, and `harness` and `repository` under `procedure.so_what`, in `factory.yaml` | 0.34.0 | `procedure.platform`, one block with those five fields that the acts (as pull requests) and the so what (as a comment) share; `tools/factory_update.py` moves a copy's own values there |
| `sf.py resolve --disposition accepted` (a study's word; an exploration said drafted) | 0.35.0 | `--disposition drafted`, in a study and an exploration alike: a note is drafted, linked or declined, once |

## The records that were here

Until November 2026 this repository kept the runs it had made: two practice runs, a blind test, and a demo on real data run twice. They were taken out when the repository became the factory only, because a record names the code it ran by checksum and stops matching tools that go on changing. They are at commit `ad0c459`, which is in the history of `main`, and at the branch `records-2026-11` where the repository is published on GitHub, with the tools as they stood then. A number the reviews cite from one of those records is historical.

![The architecture before the renames, kept for the old records: a single folder of tools and procedure, assistants as prompts, and knowledge as bundles.](architecture-before.svg)
