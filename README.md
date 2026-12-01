# Science Factory

A science factory tests a scientific claim the honest way: the plan is locked before anyone opens the fresh data that will check it, and the data is opened once. Agents do the labor (exploring, building the method, reviewing, drafting what was learned). A tool with no language model in it keeps the order of events. A person makes the few decisions that cannot be undone: the lock, the void of a failed opening, the signature. On GitHub each is an approval of a pull request an agent opened; on your own machine (a Mac, or Linux) it is a command you run outside the agent's sandbox. What a person says of a lead, the agent records in their words.

It is for an Earth scientist who wants a result that holds up, and for whoever must decide whether to trust it. It runs end to end on a synthetic record whose answer is known. No real study has been locked or signed with it yet.

## See it work

You need `git` and [`uv`](https://docs.astral.sh/uv/). From a fresh clone:

```
uv run tools/check_factory.py
uv run tools/sf.py selftest
uv run examples/stand-alone/run.py
```

The first says the definition is valid (a second). The second has the study tool test itself and ends `selftest: PASS` (about a minute). The third explores a small record, proposes the fresh data from a description of it, drafts what it learned, and takes a study to its lock; it ends `stand-alone example: PASS` (about five minutes) and prints the scratch folder holding what it made. Nothing is left in the repository.

![Exploring on the left, confirming on the right, and the wall between them: a lead and the data kept unopened are all that cross.](docs/diagrams/two-ways-of-working.svg)

## Where to go next

**A scientist starts with [For scientists](docs/FOR-SCIENTISTS.md)**: the two ways to work, what each request asks you, how your decisions stand, and what you set up once. To see a whole study first, read [one study, as a conversation](docs/WALKTHROUGH.md).

The rest is reference, for agents and maintainers: [how it works](docs/HOW-IT-WORKS.md), [defining your own factory](docs/CREATE-A-FACTORY.md), [the first exploration](docs/FIRST-EXPLORATION.md) and [the first confirming study](docs/FIRST-STUDY.md) command by command, [using it from Claude](docs/USING-IT-FROM-CLAUDE.md), and [a hub for a group](docs/A-GROUP.md). To decide whether to trust it: [what is enforced](docs/WHAT-IS-ENFORCED.md), and by what, and [the review and attack register](docs/reviews/README.md). Also: [the words](docs/WORDS.md), [proposals](docs/proposals/), [screenshots](docs/screenshots/README.md).

## The layout

| Folder | What is in it |
|---|---|
| `factory/` | the definition: `factory.yaml`, the agents, skills, harnesses (`claude-code`, `github`, `local`), the runner, checks, templates and change log |
| `tools/` | the programs: `check_factory.py` (the validator), `sf.py` (a study), `explore.py` (an exploration), `fresh_data.py`, `stac.py`, `knowledge.py`, `waiting.py`, `doctor.py` (the settings check), `factory_update.py`, `report.py`, `factory_server.py` (the factory from Claude), `hub.py`, `fence.py` (the kernel fence), and what they share |
| `methods/` | the built-in method the trials and examples use |
| `openwiki/` | this repository's knowledge base |
| `examples/` | inputs and recipes that make their runs fresh |
| `docs/` | the pages linked above |

The repository keeps no runs. Your own studies live in the repository where your science lives.

A personal open-source project; Apache License 2.0.
