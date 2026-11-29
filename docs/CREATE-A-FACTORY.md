# Define your own factory

A factory is defined as code: `factory/`, rooted at `factory.yaml`, says which agents exist, the stages a study passes and what ends each, what starts an agent, how the factory is measured, and what may never feed a change to it. A change is a pull request to that folder, which a tool validates. Five steps to start, then the reference; what a tool enforces is in [WHAT-IS-ENFORCED.md](WHAT-IS-ENFORCED.md).

## Start in five steps

**The repository where your science lives holds its own copy of `tools/`, `factory/` and, with the built-in method, `methods/` and `examples/stand-alone/system-trial/`** (the shipped benchmarks name that plan; drop both if you drop it). The workflow runs the tools from there, the lock binds them there, and the verification reads the repository name there.

1. **Get the tools.** Clone this repository, run the README's three commands, and note the commit.
2. **Copy and name the definition.** Copy those four folders into your repository. In `factory/factory.yaml` set `name`, `alias`, a new `version`, the `home` block, and `repository:` in `procedure.platform` (the one block the lock, the signature and the so what share) to your owner/name on GitHub. Until the name, alias and repository are your own, no opening in a shared registry counts as your study's own (row 1.37). Naming the repository changes the acts by people, so record it with `sf.py log-change`, which names them by checksum ([FIRST-STUDY.md](FIRST-STUDY.md) shows the commands). Then pin the copy (`tools/factory_update.py pin`), so it can receive fixes (below).
3. **Validate it**, from your repository: `uv run tools/check_factory.py`. Where your repository, or a folder above it, holds a `uv.toml`, a `pyproject.toml` with `[tool.uv]` or a `.python-version` that is not a plain version (a uv project often does), start every tool as `uv run --no-config tools/<tool>.py`. A tool uv started without it refuses, in capitals, because that file would choose the tool's own packages and interpreter; every tool also refuses a uv setting in the environment that does the same (row 1.34). Copy `factory/harnesses/github/factory-check.workflow.yml` to `.github/workflows/`: on every pull request touching `factory/` it validates and posts the summary of the change, failing on invalid and on not validated.
4. **Protect the branch** and install the two acts, once, by the checklist in [factory/harnesses/github/README.md](../factory/harnesses/github/README.md), which also makes the labels and the Project board.
5. **Run the system trial** ([FIRST-STUDY.md](FIRST-STUDY.md)). One right verdict on a kind case is a first sign, not proof; the blind test (below) is the wider measure.

## The definition tree

![The definition tree: factory.yaml at the root, and beside it the agents with their own skills, the shared skills, harnesses, runners, scorers, benchmarks, automations, templates, the pinned checkers and the change log.](diagrams/definition-tree.svg)

The path is the name: an agent is called what its folder is called, a runner what its file is called.

| Path | What it is | Read by |
|---|---|---|
| `factory.yaml` | the root: schema version, identity, agent defaults, the stages and who does each, the two acts, the runner contract | `sf.py` (stages, acts); `check_factory.py` (all); people (blocks marked for people) |
| `agents/<name>/agent.md` | one agent: harness, model, runner and permissions in front matter; instructions in the body | a harness; the validator; the lock (declared models) |
| `agents/<name>/skills/<skill>/` | a skill that agent alone uses | that agent; the lock, by checksum |
| `skills/<skill>/SKILL.md` | a skill several agents use (`read-what-is-known`, `propose-fresh-data`) | those agents; the lock, by checksum |
| `harnesses/<name>/` | what starts an agent (`claude-code`, `by-hand`), or carries the acts as pull requests (`github`) | you or a workflow; the validator |
| `runners/<name>.yaml` | where a job computes, and how it keeps the job contract; `local` is built | people; the validator |
| `scorers/<name>/scorer.md` | one check (worked out by a tool) or judge (a rubric for a model); an overclaiming check names its `phrases.yaml` | `sf.py scorecard`; `explore.py`; `scorers.py` |
| `benchmarks/<suite>/` | a blind test suite | `benchmark.py` |
| `automations/<name>/automation.md` | what would start work without a person; declared, not wired | the validator |
| `templates/` | the request, a commented analysis plan, the kinds of question, the checklist for bringing a pipeline in | you copy them |
| `checkers.yaml` | the checkers `knowledge.py check-drafts` runs, pinned by checksum | `knowledge.py` |
| `change-log.jsonl` | every change, with its prediction and what it did | people; `sf.py log-change` writes it |

The work (`studies/`, `explorations/`, `record/`, `knowledge-queue/`) lives in your repository, made by the tools; the data does not, and the validator refuses a data file there (row 1.20). The definition is one folder so it can be copied, reviewed and bound by one checksum.

## `factory.yaml`, key by key

**Read by the study tool**, so changing them changes what it does:

| Key | Meaning |
|---|---|
| `schemaVersion` | the form of the files; today `science-factory/v1alpha1` |
| `version` | this definition's content; bump it with every change and record it with `sf.py log-change` |
| `procedure.stages[].id`, `done_by`, `done_when`, `does` | each stage's name; who does it (agents, or `people`); the checks that end it; one sentence shown at it |
| `procedure.acts_by_people.lock.opening_without_verification` | `refused` (default) or `allowed-with-a-reason`: may a person open fresh data on a lock GitHub could not be asked about; changing it needs a change-log record under a new version |
| `scripts.python`, `scripts.package_index` | the Python every script the tools run starts with (a version such as 3.13, found by uv among its own installs or the system's, never a path) and the https index its inline dependencies come from; a script's header asking for another is refused, and the explore tool reads them too |

The checks a stage may name: `started`, `plan-complete`, `tests-pass`, `rehearsals-pass`, `locked`, `openings-complete`, `finding-attached`, `reviewed`, `steward-decided`, `notes-resolved`, `closed`.

**Read by the validator:**

| Key | Meaning |
|---|---|
| `agentDefaults` | the harness, model and runner an agent gets when its file names none |
| `procedure.coordinator` | the agent that follows `sf.py status` and starts the others |
| `procedure.agents` | what each agent does, in a sentence its file quotes word for word |
| `procedure.platform` | where the acts are carried and asked about, written once: the `harness`, the `repository` (owner/name), the `protected_branch`, the `merge_methods` (`merge`, `squash`; never a rebase) and the `approvals`. Acts that are pull requests read all five; a so what that is a comment reads the harness and the repository; none names these fields itself. The acts' checksum in the change log covers them |
| `procedure.acts_by_people` | the lock and the signature: `who`, the `command` no agent may call, the `route` (`pull-request` or `practice`), and for a pull request `opening_needs` and `shows` |
| `procedure.so_what` | a person's answer to a reviewed lead: `who`, the `command` no agent may call, the `route` (`comment`, on the platform, or `practice`) and the four `answers` |
| `where_it_runs`, `runner_contract.keys` | runner files, and the twelve keys every runner fills in |

The acts must be exactly the stages `done_by: people`, both declared the same way. A factory whose acts are `practice` is valid, and every study under it is practice.

**Read by people**, stating the design and what holds it: `product`, `home`, `procedure.study_kinds`, `procedure.request` (with `fit_note`), `procedure.people`, `procedure.separations`, `procedure.rules_for_people`, `measure`. Unknown and repeated keys are refused everywhere.

## Agents, skills and harnesses

**An agent file** is front matter, then instructions. `description` is one sentence; `harness`, `model` and `runner` fall back to `agentDefaults`; the model is a concrete name the harness lists, never `auto`. The permissions: `may_call` (`tools/<tool>.py <command>`, `skill:<name>`, agents it may start as `role:<name>`), `must_never_see` (in words, and as `path:<pattern>` where a harness can refuse it), `reads`, `writes` (patterns; every agent that writes has `record/<name>/*.md`) and `hands_on`.

**What holds an agent to its file.** The validator holds the files to each other (commands exist, no agent calls an act, the review agent does no work, shared paragraphs match, every command shown parses); a harness holds the agent while it works; without one the file is instruction.

**Skills** are procedures, with any script beside them, and no facts about a dataset. Methods for a kind of data belong where that science lives; the factory ships one built-in method to exercise its stages.

**Promoted methods.** `explore.py promote` turns a look's script into `methods/<name>/` with the exploration's runs as known-answer cases, a README (what it computes, on what inputs, known limits), a generated `known_answer_tests.py` and `method.json` with every checksum. The validator refuses it until a change-log record names `methods/<name>` with a prediction. A plan binding it runs `known_answer_tests.py` as a rehearsal before its tests and lock.

**Harnesses.** In `claude-code/`, `render.py` writes the files Claude Code reads and fails on drift (`--check`), `allow.py` is the per-call check, and `run_role.py` starts one agent in a fresh context, keeping its task and answer in `record/<role>/`. `by-hand/as_role.py` asks the same check for one command. `github/` carries the two acts. None has run under its platform. **The model is declared, not proven:** an agent's event without `--model` is refused, and the lock records the declared models and those the log recorded.

## Runners

A runner is where a job computes (this machine, a cluster, a cloud batch service, a platform beside the data): a file in `runners/` with a status, a `contract` table of the twelve keys, and open questions. Only `local` is built; the study tool runs every command where it is called. The contract and its proof: [compute/README.md](../compute/README.md), `compute/adapter.py`.

## Checks, judges, and the outcome firewall

A scorer is one file in `scorers/`. A **check** is worked out by a tool from the log (`sf.py scorecard`), `pending` until it can be. Nine ship for studies (`chain-of-custody`, `plan-adherence`, `opening-discipline`, `no-failed-opening`, `lock-committed`, `independent-review`, `acts-by-people`, `notes-curated`, `overclaiming-in-findings`) and one for explorations (`overclaiming-in-leads`). The overclaiming checks read `scorers/overclaiming-in-leads/phrases.yaml` (a pattern, why, optionally `when: not-supported` or `unless`) and only warn. A **judge** is a rubric for a model, with `labels`, `passingScore`, `samplingRate`, `model` and the `agents` it scores; three ship (`exploration-owns-its-count`, `review-finds-holes`, `plan-is-clear`). In a first trial agents judged six packets by hand, twice each, matched the key on five and found a fault in the sixth case; the Claude Code path (`scorers.py judge`) has not run. `JUDGE.md` asks for `verdict.yaml`; `scorers.py record` writes the verdict beside the packet and moves the answer out.

Every scorer declares what it `reads`, from a list split at the first opening:

| Written before any opening | Written from the first opening on |
|---|---|
| `request`, `plan`, `known-answer-tests`, `code`, `pre-lock-log`, `exploration-log`, `lead`, `review-before-opening`, `transcript-before-opening` | `opening-outcome`, `finding`, `post-opening-log`, `review-after-opening`, `transcript-after-opening` |

**The firewall.** What an opening showed must never reach what changes how the next opening runs, or the factory would drift toward agreeing with its claims. The validator refuses a judge reading the right-hand column, `selfImprovement: true` on any scorer that does, and a benchmark case that is real fresh data. Outcomes may still be counted, shown to people and fed to the knowledge loop.

**The report.** `uv run tools/report.py --workspace .` counts a workspace's studies and explorations by stage and by outcome, the time at each stage and waiting on a person, the models the logs record beside those declared, any token or cost figures agents' events declare (`--cost`, optional), the checks' results, and each dataset's timeline. `--html FILE` writes one page for GitHub Pages; `factory/harnesses/github/report.workflow.yml` rebuilds and publishes it weekly and on push (never run on GitHub; on a public repository the page is public, outcomes included). It ranks no factory by findings supported, and says why first.

![The top of the report page from the stand-alone example: why it ranks nothing, the definition it was made under, then the workspace's studies and explorations by stage, by outcome, and the time at each stage.](screenshots/report-page.png)

![Measure and improve: what is written before any opening feeds the judges and may feed a proposal; what an opening produced is counted and shown to people, behind a wall.](diagrams/measure-and-improve.svg)

## Benchmarks: the blind test, as suites

A suite (`benchmarks/<suite>/suite.yaml`) has sealed planted-truth cases (never real fresh data), configurations (definitions by path or git ref), repetitions, and a comparison stated first. `uv run tools/benchmark.py run --suite factory/benchmarks/built-in-gain` runs six cases twice under two configurations (the definition against itself) and should say `NO DIFFERENCE BEYOND NOISE`; only paired runs that differ count, by an exact sign test. The **design set** keeps its cases as files. The **acceptance set** makes them at run time from `SF_ACCEPTANCE_SEED` and refuses without it; on GitHub the seed is an environment secret with a required reviewer. `methods/gain/system_trial.py blind-test` is the same driver on one definition.

## Automations

An automation says what would start work without a person: `triggers`, the `stage` (one agents do before the lock), instructions. Two are declared (a new data release, a signed page past its date), neither wired; on GitHub each would be an Actions trigger opening a request from the issue form.

## Validate a definition

```
uv run tools/check_factory.py
uv run tools/check_factory.py --summary git:HEAD^:factory factory
uv run tools/check_factory.py --checksum
uv run tools/check_factory.py --selftest
```

`valid` (exit 0), `invalid` (exit 1, each broken rule by name: form, references, roles, acts, mcp, skills, extensions, firewall, acceptance, automations, methods, data) or `not validated` (exit 2, never a pass). `--summary OLD NEW` says in plain words what a change does, acts and permissions first. Every result first lists what the validator cannot check:

![check_factory.py on this repository: what it cannot check, whatever the result (who really merged or signed, which model answered, what an outside MCP server does, whether the branch is protected, and more), then VALID with the number of files and the definition's checksum.](screenshots/terminal-check-factory.png)

## What the lock binds

The plan, the code, the request, the test receipts, the fresh-data proposal, and the definition: the checksum of the whole tree (but the change log), its version, the checksum of `tools/`, each agent's declared model and harness, each skill by checksum, each reference's pin (its vendored copy is in the tree), and every knowledge base by commit and checksum. A definition changed between lock and opening blocks the opening; the remedy is a new lock.

## What a file can change, and how a change is made

Editing `factory.yaml` can add, remove or reorder stages built from the checks above, change who does a stage, and allow or refuse an opening without verification (under a new version with a change-log record; the lock request then says so in capitals). Scorers choose the checks and add judges. An agent's file changes what it may do, which the summary makes hard to miss. A new kind of check, study, decision rule or material needs code, with a self-test that fails without it. A change is a pull request: `sf.py log-change` records the problem, the change and its prediction before it is tried, and what it did after. Nothing is adopted automatically; the intended rule, which no tool enforces yet, is a pass on the acceptance set. Tag and release each definition version beside the change log.

## Receiving fixes: the pin and the update

`factory-pin.yaml`, at the top of your repository, names the source, the version and commit your copy came from, and the checksums of its definition and tools. `uv run tools/factory_update.py status --repo . --source ../science-factory` says whether the source has moved and what an update would do. `update` writes it on a branch. Your own edits are kept (the repository's name, your settings); a field or lines changed on both sides are refused by name. `tools/` is taken from upstream, the version becomes `<upstream>+local.<n>`, the pin moves and a change-log record is added. With `--body-out` it writes the pull request's description: the summary of the change and upstream's change-log records between the two versions.

A copy made before definition 0.34.0, whose acts and so what each named the repository, has its own values written once in `procedure.platform`, and is refused where they differ. The update refuses while a study is locked and not closed, because a locked study is bound to its definition, unless you carry it on its old version (`--carry-on-old-version studies/NAME`; it is then opened from a checkout of the commit before the update). `update.workflow.yml` does this weekly and opens the pull request; it has never run on GitHub. `methods/` and `examples/` are not touched.

## Adding skills, knowledge bases, tools and methods

Anything another repository keeps is taken by reference: a small YAML file naming the source, a full commit (a branch or a tag is refused) and what to take. `factory/skills/<ref>.yaml` gives skills to the agents that name them (`skill:<name>` in `may_call`, two or more, as for a shared skill); `factory/agents/<agent>/skills/<ref>.yaml` to that agent alone; `factory/knowledge/<base>.yaml` a knowledge base in the Open Knowledge Format, read-only; `factory/methods/<ref>.yaml` methods, each with its known-answer tests. The source is `repository: https://github.com/OWNER/NAME`, `this-repository: true` (with `path:`), or `marketplace: https://github.com/OWNER/NAME` with `plugin: NAME`:

```
source: {repository: https://github.com/OWNER/NAME}
path: skills
commit: "0123456789abcdef0123456789abcdef01234567"
include: [tidy-a-table]
```

```
uv run tools/extensions.py fetch
uv run tools/check_factory.py
uv run tools/extensions.py list
uv run tools/extensions.py verify
uv run tools/extensions.py bump knowledge/group-base.yaml --to COMMIT --body-out pr.md
```

`fetch` writes each reference's vendored copy under `factory/vendor/`, every file by checksum, with git and no credentials. Commit the copy with the reference: the lock binds the bytes a reader can see, and an opening needs no network and no trust that the source still serves that commit. `verify` fetches each reference again at its commit and compares it with the copy, file by file. The validator does the same, so a copy edited by hand, its record with it, is invalid, and one whose source cannot be reached leaves the definition not validated.

A skill's `name` in its front matter is its folder's. A skill whose name a local one has is refused unless the reference says `replaces: [NAME]`, which the summary of the change names. Skills give instructions, not access: a referenced skill meets every check a local one does. A study uses a referenced method only once its known-answer tests pass there as a rehearsal, as for a promoted one. `factory.yaml` names this repository's own base (`knowledge: {own: openwiki}`): a folder of Markdown pages and their figures, never the repository's top or a folder holding studies, records or acceptance cases. `knowledge.py about --factory factory` and the wiki server read every base, each page with its base, its commit and who signed it there.

An MCP server is declared once under `mcp_servers` in `factory.yaml`: a `command`, or a `url`; a package its launcher fetches names an exact version under `package`; `env` lists the names of the variables holding its credentials, never their values; `tools` may list the only tools an agent may call. An agent's file names the servers it may call (`mcp_servers: [openwiki]`). Render the harness again; each agent then sees its own servers only, and the per-call check refuses any other. The factory checks the declaration and cannot check what an outside server does.

An update of the factory never moves a reference; `bump` moves one in a pull request of its own, refused while a study is locked and not closed unless you carry that study on its old version, as for an update.

The layout follows [Warp Factories](https://docs.warp.dev/factories/) where the meaning is the same; it is our own schema, differing where science differs from software ([WARP-COMPARISON.md](WARP-COMPARISON.md)).
