# Define your own factory

*A reference for agents and maintainers. A scientist starts with [FOR-SCIENTISTS.md](FOR-SCIENTISTS.md), where an agent does this set-up. It uses the one vocabulary of [the words](WORDS.md), which the commands and the record use too.*

A factory is defined as code: `factory/`, rooted at `factory.yaml`, says which agents exist, the stages a study passes and what ends each, what starts an agent, where the acts are made, and how the factory is measured. A change is a pull request (or, in local mode, a commit) to that folder, which a tool validates. Five steps to start, then the reference; what a tool enforces is in [WHAT-IS-ENFORCED.md](WHAT-IS-ENFORCED.md).

## Start in five steps

**Your science's repository holds its own copy of `tools/`, `factory/` and, with the built-in method, `methods/` and `examples/stand-alone/system-trial/`** (the system trial runs that plan; drop both if you drop it). The workflow runs the tools from there, the registration binds them, and the verification reads the repository's name there.

1. **Get the tools.** Clone this repository, run the README's three commands, and note the commit.
2. **Copy and name the factory.** Copy those four folders into your repository. In `factory/factory.yaml` set `name`, `alias`, a new `version`, the `home` block, and the platform: on GitHub `repository:` in `procedure.platform` (the one block the acts share) to your owner/name; in local mode that block holds only `harness: local`, and each act `route: local` ([the local harness](../factory/harnesses/local/README.md)). Either changes the acts by people, so record it with `sf.py log-change`, which names them by checksum ([FIRST-STUDY.md](FIRST-STUDY.md) shows the commands). Then pin the copy (`tools/factory_update.py pin`), so it can receive fixes (below).
3. **Validate it**, from your repository: `uv run tools/check_factory.py`. Where your repository, or a folder above it, holds a `uv.toml`, a `pyproject.toml` with `[tool.uv]` or a `.python-version` that is not a plain version (a uv project often does), start every tool as `uv run --no-config tools/<tool>.py`. Without it a tool refuses, in capitals, because that file would choose its packages and interpreter; a uv setting in the environment that does the same is refused too (row 1.34). Copy `factory/harnesses/github/factory-check.workflow.yml` to `.github/workflows/`: on every pull request touching `factory/` it validates and posts the summary of the change, failing on invalid and on not validated.
4. **Set up where the acts are made**, once: on GitHub by the checklist in [factory/harnesses/github/README.md](../factory/harnesses/github/README.md) (the branch, the App, auto-merge, the labels); in local mode by rendering the Claude Code files and starting every session with `factory/harnesses/local/sandboxed.py`. `tools/doctor.py` checks either.
5. **Run the system trial** ([FIRST-STUDY.md](FIRST-STUDY.md)). One right verdict on a kind case is a first sign, not proof; the blind test (below) is the wider measure.

## The factory tree

![The factory tree: factory.yaml at the root, and beneath it the agents with their own skills, the shared skills, the three harnesses (claude-code, github, and local with its launcher and ledger), the local runner, the scorers, templates, the pinned checkers and the change log.](diagrams/definition-tree.svg)

The path is the name: an agent is called what its folder is called, a runner what its file is called.

| Path | What it is | Read by |
|---|---|---|
| `factory.yaml` | the root: schema version, identity, agent defaults, the stages and who does each, the two acts | `sf.py` (stages, acts); `check_factory.py` (all); people (blocks marked for people) |
| `agents/<name>/agent.md` | one agent: harness, model, runner and permissions in front matter; instructions in the body | a harness; the validator; the registration (declared models) |
| `agents/<name>/skills/<skill>/` | a skill that agent alone uses | that agent; the registration, by checksum |
| `skills/<skill>/SKILL.md` | a skill several agents use (`read-what-is-known`, `propose-held-out-data`) | those agents; the registration, by checksum |
| `harnesses/<name>/` | what starts an agent (`claude-code`), or carries the acts that unblind or sign: as pull requests an agent opens (`github`), or into a ledger the agent's sandbox cannot write (`local`) | you or a workflow; the validator |
| `runners/<name>.yaml` | where a job computes; `local`, this machine, is the one built | people; the validator |
| `routines/<name>.yaml` | the steps agents take between two acts of people, as data: one ships, `read-the-works` (factory version 0.59.0) | `sf.py routine`; the validator |
| `designs/<name>.yaml` | a study's design, as data: the parts a plan of it states, the cases its simulation study holds and its words ([tailoring](TAILORING.md#your-studys-design); factory version 0.61.0) | the plan check, the request to register, the result page; the validator |
| `scorers/<name>/scorer.md` | one check, worked out by a tool; an overclaiming check names its `phrases.yaml` | `sf.py scorecard`; `explore.py` |
| `templates/` | the request, a commented analysis plan, the kinds of question, the checklist for bringing a pipeline in | you copy them |
| `checkers.yaml` | the checkers `knowledge.py check-drafts` runs, pinned by checksum | `knowledge.py` |
| `change-log.jsonl` | every change, with its prediction and what it did | people; `sf.py log-change` writes it |
| `settings.yaml`, `settings.local.yaml` | the study's settings, committed, and yours in this study, which git ignores; not bound with the tree | every tool, through `tools/settings.py` |

The work (`studies/`, `explorations/`, `record/`, `knowledge-queue/`, and in local mode `acts/`) lives in your repository, made by the tools; the data does not, and the validator refuses a data file there (row 1.20). The factory is one folder so it can be copied, reviewed and bound by one checksum.

## `factory.yaml`, key by key

**Read by the study tool**, so changing them changes what it does:

| Key | Meaning |
|---|---|
| `schemaVersion` | the form of the files; today `science-factory/v1alpha1` |
| `version` | the factory version: this folder's content; bump it with every change and record it with `sf.py log-change` |
| `procedure.stages[].id`, `done_by`, `done_when`, `does` | each stage's name; who does it (agents, or `people`); the checks that end it; one sentence shown at it |
| `scripts.python`, `scripts.package_index` | the Python every script the tools run starts with (a version such as 3.13, found by uv among its own installs or the system's, never a path) and the https index its inline dependencies come from; a script's header asking for another is refused, and the explore tool reads them too |
| (settings) | not in `factory.yaml` since 0.52.0: the result page (`outputs.result_page`), the paper draft (`outputs.paper_draft`), `audience`, the usual criteria and the method's settings are in `factory/settings.yaml` and the other layers of [the settings](SETTINGS.md); the validator refuses `outputs` or `home.audience` here |

The checks a stage may name: `started`, `plan-complete`, `tests-pass`, `dry-runs-pass`, `registered`, `unblindings-complete`, `finding-attached`, `reviewed`, `responsible-scientist-decided`, `notes-resolved`, `closed`.

**Read by the validator:**

| Key | Meaning |
|---|---|
| `agentDefaults` | the harness, model and runner an agent gets when its file names none |
| `procedure.coordinator` | the agent that follows `sf.py status` and starts the others |
| `procedure.agents` | what each agent does, in a sentence its file quotes word for word |
| `procedure.platform` | where the acts are carried and asked about, written once: on GitHub the `harness`, the `repository` (owner/name), the `protected_branch`, the `merge_methods` (`merge`, `squash`; never a rebase) and the `approvals`; in local mode `harness: local` alone. The acts' checksum in the change log covers them |
| `procedure.acts_by_people` | the registration and the sign-off: `who`, the `command` no agent may call, the `route` (`pull-request`, `local` or `practice`), `unblinding_needs` (`approved-and-checked`, or `approved-on-this-machine`) and `shows` |
| `procedure.decision` | a person's answer to a reviewed preliminary result: `who`, the typed `command`, the `route` (`told-the-agent`, the default, which the agent records with `explore.py told-the-agent`, or `practice`), and the four `answers` |
| `procedure.knowledge_acceptance` | the responsible scientist's acceptance of drafts into the wiki: `who` and the `route`, as for the decision (`knowledge.py told-the-agent`, or `practice`) |
| `where_it_runs` | runner files |

The acts must be exactly the stages `done_by: people`, both declared the same way. A factory whose acts are `practice` is valid, and every study under it is practice.

**Read by people**, stating the design and what holds it: `product`, `home`, `procedure.study_kinds`, `procedure.request` (with `fit_note`), `procedure.people`, `procedure.separations`, `procedure.rules_for_people`, `measure`. Unknown and repeated keys are refused everywhere.

## Agents, skills and harnesses

**An agent file** is front matter, then instructions. `description` is one sentence; `harness`, `model` and `runner` fall back to `agentDefaults`; the model is a concrete name the harness lists, never `auto`. The permissions: `may_call` (`tools/<tool>.py <command>`, `skill:<name>`, agents it may start as `role:<name>`), `must_never_see` (in words, and as `path:<pattern>` where a harness can refuse it), `reads`, `writes` (patterns; every agent that writes has `record/<name>/*.md`) and `hands_on`.

**What holds an agent to its file.** The validator holds the files to each other (commands exist, no agent calls an act, the review agent does no work, shared paragraphs match, every command shown parses); a harness holds the agent while it works; without one the file is instruction (list 4).

**Skills** are procedures, with any script beside them, and no facts about a dataset. Methods for a kind of data belong where that science lives; the factory ships one built-in method to exercise its stages.

**Promoted methods.** `explore.py promote` turns an analysis's script into `methods/<name>/` with the exploratory study's runs as simulation cases, a README (what it computes, on what inputs, known limits), a generated `simulation_study.py` and `method.json` with every checksum. The validator refuses it until a change-log record names `methods/<name>` with a prediction. A plan binding it runs `simulation_study.py` as a dry run before its tests and registration.

**Harnesses.** In `claude-code/`, `render.py` writes the files Claude Code reads and fails on drift (`--check`), each rendered agent carries the deny rules its file implies (`disallowedTools`), and `run_role.py` starts one agent in a fresh context, keeping its task and answer in `record/<role>/`. `github/` carries the acts as pull requests; `local/` keeps them in the ledger and starts the agent's session in the kernel sandbox (`sandboxed.py`). Neither the Claude Code harness nor an act on GitHub has run for real; the local harness has run as programs, on Linux and in the macOS job. **The model is declared, not proven:** an agent's event without `--model` is refused, and the registration records the declared models and those the log recorded.

## Runners

A runner is where a job computes: a file in `runners/` with a status and what it is for. Only `local` is built; the study tool runs every command where it is called. 

## Routines

A routine is one file in `routines/`: steps in the order written, each a role with a skill and what it returns (`returns`, a contract the study tool checks); one step that runs once for each item of a list the tool draws (`for_each`), with the pointed questions its brief carries (`asks`); the step after it, which joins what the items returned; a last step that may be a person's word (`person`); and its `bounds` (`items`, `at_once`, `on_failure: wait-for-the-person`). It has no guards, loops, votes or deeper levels: the validator and the study tool refuse a file that asks for one, a role that is no agent of the factory and a skill its role may not call, and the validator's summary names an added routine and a change of its bounds. A group adds its own beside `read-the-works` by a reviewed pull request; a new list or contract is a change to the tools. [The writer](WRITER.md#reading-the-works-one-reader-each) has the commands, and [what is enforced](WHAT-IS-ENFORCED.md) rows 1.122 and 1.123 what they hold.

## Checks and the report

A scorer is one file in `scorers/`. A **check** is worked out by a tool from the log (`sf.py scorecard`), `pending` until it can be. Nine ship for studies (`chain-of-custody`, `plan-adherence`, `unblinding-discipline`, `no-failed-unblinding`, `registration-committed`, `independent-review`, `acts-by-people`, `notes-curated`, `overclaiming-in-findings`) and one for exploratory studies (`overclaiming-in-preliminary-results`). The overclaiming checks read `scorers/overclaiming-in-preliminary-results/phrases.yaml` (a pattern, why, optionally `when: not-supported` or `unless`) and only warn.

**The report.** `uv run tools/report.py --workspace .` counts a workspace's studies and exploratory studies by stage and by outcome, the time at each stage and waiting on a person, the models the logs record beside those declared, any token or cost figures agents' events declare (`--cost`, optional) and the checks' results. `--html FILE` writes one page for GitHub Pages; `factory/harnesses/github/report.workflow.yml` rebuilds and publishes it weekly and on push (never run on GitHub; on a public repository the page is public, outcomes included). It ranks no factory by findings supported, and says why first.

![The top of the report page from the stand-alone example: why it ranks nothing, the factory it was made under, then the workspace's studies and exploratory studies by stage, by outcome, and the time at each stage.](screenshots/report-page.png)

The blind test is `methods/gain/system_trial.py blind-test`: sealed cases through every stage, counting wrong verdicts.

## Validate a factory

```
uv run tools/check_factory.py
uv run tools/check_factory.py --summary git:HEAD^:factory factory
uv run tools/check_factory.py --checksum
uv run tools/check_factory.py --selftest
```

`valid` (exit 0), `invalid` (exit 1, each broken rule by name: form, references, roles, acts, mcp, skills, knowledge, methods, data) or `not validated` (exit 2, never a pass). `--summary OLD NEW` says in plain words what a change does, acts and permissions first. Every result first lists what the validator cannot check:

![check_factory.py on this repository: what it cannot check, whatever the result (who really merged or signed, which model answered, what an outside MCP server does, whether the branch is protected, and more), then VALID with the number of files and the factory's checksum.](screenshots/terminal-check-factory.png)

## What the registration binds

The plan, the code, the request, the test output records, the proposal of the held-out data, and the factory: the checksum of the whole tree (but the change log), its version, the checksum of `tools/`, each agent's declared model and harness, each skill by checksum; the knowledge base is recorded by commit and checksum, and a later change to it is named, not blocking (row 1.43). A factory changed between registration and unblinding blocks the unblinding; the remedy is a new registration.

## What a file can change, and how a change is made

Editing `factory.yaml` can add, remove or reorder stages built from the checks above, and change who does a stage. Scorers choose the checks. An agent's file changes what it may do, which the summary puts first. A new kind of check, study, decision rule or material needs code, with a self-test that fails without it. Whatever a round adds to what a request binds, or lets change after the registration, is taken through one registration on a real route and its unblinding (`_local_unblinding` in the study tool's self-test, one line), not only through the typed practice one, where the unblinding never holds the request to the files. A change is a pull request: `sf.py log-change` records the problem, the change and its prediction before it is tried, and what it did after. Nothing is adopted automatically. Tag and release each definition version beside the change log.

## Receiving fixes: the pin and the update

`factory-pin.yaml`, at the top of your repository, names the source, the version and commit your copy came from, and the checksums of its factory and tools. `uv run tools/factory_update.py status --repo . --source ../science-factory` says whether the source has moved and what an update would do. `update` writes it on a branch: your own edits kept, `tools/` taken from upstream, the version `<upstream>+local.<n>`, the pin moved, a change-log record added, and with `--body-out` the pull request's description (the summary of the change and upstream's change-log records between the two versions). What it refuses is row 1.32: a field or lines changed on both sides, and any update while a study is registered and not closed, unless you carry it on its old version (`--carry-on-old-version studies/NAME`; it is then opened from a checkout of the commit before the update). `update.workflow.yml` does this weekly and opens the pull request; it has never run on GitHub. `methods/` and `examples/` are not touched.

## Adding skills, knowledge, tools and methods

A skill, a method or knowledge pages from another repository come in by a reviewed pull request that copies them: a skill into `factory/skills/<name>/` (or an agent's own `factory/agents/<agent>/skills/<name>/`), a method into `methods/<name>/` with its simulation study, pages into the wiki. The copy is then this repository's own, bound by the registration like any other file. For skills kept elsewhere, Claude Code's own plugins are the other way. `factory.yaml` names this repository's own knowledge base (`knowledge: {own: openwiki}`), a folder of Markdown pages and their figures (row 1.43); `knowledge.py about --factory factory` and the wiki server read it, each page with its commit and who signed it.

An MCP server is declared once under `mcp_servers` in `factory.yaml` (a `command` or a `url`, an exact `package` version, the names of its credentials' variables under `env`, optionally the only `tools` an agent may call), and an agent's file names the servers it may call (`mcp_servers: [openwiki]`). Render the harness again; each agent then sees its own servers only. What is checked is row 1.44.
