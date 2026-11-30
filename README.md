# Science Factory

A science factory tests a scientific claim the honest way: the plan is written and locked before anyone opens the fresh data that will check it. Agents do the labor (exploring, building the method, reviewing, drafting what was learned). A tool with no language model in it keeps the order of events. Every act by a person is approving and merging a pull request an agent opened: locking the plan, signing the finding, and the few others.

It is for an Earth scientist who wants a result that holds up, and for whoever must decide whether to trust it. It runs end to end on a synthetic record whose answer is known. No real study has been locked or signed with it yet.

## See it work

You need `git` and [`uv`](https://docs.astral.sh/uv/). From a fresh clone:

```
uv run tools/check_factory.py
uv run tools/sf.py selftest
uv run examples/stand-alone/run.py
```

The first says the definition is valid (a second). The second has the study tool attack itself and ends `selftest: PASS` (about a minute). The third explores a small record, proposes the fresh data from a description of it, drafts what it learned, takes a study to its lock, and looks at a second record, described as STAC, with DuckDB and a marimo notebook inside the fence. It ends `stand-alone example: PASS` (about five minutes) and prints the scratch folder holding what it made; nothing is left in the repository.

## How it works, in one paragraph

You say what you want to know and what you have already looked at. An agent explores freely. Before it looks, it proposes the data that will check the idea, from descriptions of the data only (dates, places, versions): the next release, a later period, another site, or a random part the tool sets aside. You approve that choice when the plan is locked, by a pull request on GitHub. The tool then opens the fresh data once and runs the locked analysis. A second agent that did none of the work reviews it, and the steward signs the finding, or declines, by another pull request.

![Exploring on the left, confirming on the right, and the wall between them: a lead and the data kept unopened are all that cross.](docs/diagrams/two-ways-of-working.svg)

## Where to go next

**A scientist starts with [For scientists](docs/FOR-SCIENTISTS.md)**: you ask Claude, answer its questions, tell it what you think of what it found, and approve the few pull requests that cannot be undone; what each asks you; how your decisions stand; working on one machine; what you set up once; where to look when something waits.

For agents and maintainers, the reference, in this order:

1. [How it works](docs/HOW-IT-WORKS.md): the two ways of working, the stages, and why.
2. [Define your own factory](docs/CREATE-A-FACTORY.md): copy the definition, name it, validate it.
3. [The first exploration](docs/FIRST-EXPLORATION.md): the commands, by hand or as an agent runs them.
4. [The first confirming study](docs/FIRST-STUDY.md): the commands, with the fresh data proposed and a real lock.
5. [Using it from Claude](docs/USING-IT-FROM-CLAUDE.md): the factory server Claude asks.
6. [Running a hub for a group](docs/A-GROUP.md): one view, knowledge base, registry and catalog of findings across a group's study repositories.

To decide whether to trust it:

1. [What is enforced](docs/WHAT-IS-ENFORCED.md), and by what.
2. [The review and attack register](docs/reviews/README.md): every review and attack, what each found, and what is owed.

Reference: [the words](docs/WORDS.md), [compared with Warp Factories](docs/WARP-COMPARISON.md), [proposals](docs/proposals/), [the rename history](docs/history/RENAMES.md), [screenshots](docs/screenshots/README.md).

## The layout

| Folder | What is in it |
|---|---|
| `factory/` | the definition: `factory.yaml`, the agents, skills, harnesses, runners, checks, benchmarks, templates and change log |
| `tools/` | the programs you run: `check_factory.py` (the validator), `sf.py` (a study), `explore.py` (an exploration), `fresh_data.py`, `stac.py`, `openings.py` (the registry of openings), `knowledge.py`, `scorers.py`, `benchmark.py`, `check_roles.py`, `waiting.py`, `doctor.py` (the settings check), `factory_update.py`, `extensions.py` (references), `report.py`, `factory_server.py` (the factory from Claude), `hub.py`; beside them `_start.py` (how each starts), `common.py` (what they share), `parts/` and `selftests/` |
| `methods/` | the built-in method the trials and examples use |
| `compute/` | the contract any runner keeps, and its test |
| `openwiki/` | this repository's knowledge base, a wiki |
| `examples/` | inputs and recipes that make their runs fresh |
| `docs/` | the pages linked above |
| `.github/` | the checks, the request form and the labels |

The repository keeps no runs. Your own studies live in the repository where your science lives.

A personal open-source project; Apache License 2.0.
