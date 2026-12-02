# Review and attack register

The reviews and attacks made of this factory: each round in one line, and one line per finding for the rounds that read it as scientists or ran it for real (G, WR, HY, SC). What the factory claims today is [WHAT-IS-ENFORCED.md](../WHAT-IS-ENFORCED.md); this page is what was tried against it. The finding-by-finding tables of the attacks and red teams (R1 to R7, P1 to P4, AG, SR, DR) are no longer here: they were written against an adversary the factory no longer expects (owner's decision 24), and git history holds them word for word (`docs/reviews/README.md` and `docs/history/reviews/` at factory version 0.41.0). Their labels stay on the tests and rows that cite them.

**How to read "fixed".** One author made every fix and wrote its self-test. A fix was checked by an attack only where the table of rounds says so. "Fixed" means the attack as shown, and the author's variations on it, no longer work; it does not mean it cannot be done.

**Labels.** A label is the round's prefix and the label the round gave (`P1-S1`, `R4-03`, `DR-1`); the attacks' run from `R1-01` to `R7-10`. A test named as a tool is its self-test, with the checks' names in quotes where they carry the attack's words; "none named" means the round named no test, and "none" that none applies.

Several parts these rounds attacked were removed in factory version 0.42.0 (the registry, extensions, judges, the comment and pull-request routes for the steers, the TLS stand-in, unblinding without verification): [WHAT-IS-ENFORCED.md](../WHAT-IS-ENFORCED.md), "What is no longer enforced, and why", says which and why.

## The rounds

| Prefix | Round | When | Independent? | Found | Detail | Fixes tested by |
|---|---|---|---|---|---|---|
| P1 | Red team, first pass: a statistician (S), a tester (R), a maintainer (M) | 2026-11-25 | yes, language models | 31 | git history | P2 |
| P2 | Red team, second pass: a cold verifier (V) | 2026-11-25 | yes | 15 | git history | the author |
| SC | Three scientists' reading: how they would ask, and where it loses them | 2026-11-25 | yes | 15 objections, in ten groups | below | not attacked |
| P3 | Red team, third round, after the renames: the study tool (A), compute (B), the documents followed by the letter (C) | 2026-11-25 | yes | 62 | git history | P4 |
| P4 | A verifier of the third round's fixes | 2026-11-25 | yes | 4 | git history | the author |
| SR | The builder's self-review of the exploring and knowledge tools | 2026-11-26 | no | 11 | git history | R1 |
| HY | A working hydrologist's review of a run and the tools | 2026-11-26 | yes, a person | 14 | below | R1 |
| AG | Six separate agents, each started from its file, on a real run | 2026-11-26 | separate contexts, one model | 30 | git history | R1 |
| R1 | First independent attack on the tools | 2026-11-26 | yes | 12: 2 blockers, 5 serious, 5 minor | git history | R2 |
| R2 | Second independent attack on the tools | 2026-11-26 | yes | 14: 2 blockers, 4 serious, 8 minor | git history | R3 |
| R3 | Third independent attack, the pull request route included | 2026-11-26 | yes | 5: 1 serious, 4 minor | git history | the author only |
| R4 | Fourth independent attack: the three standings, `verify-acts`, the random draw, the exception's gate, the hold-out guard on a release | 2026-11-27 | yes | 15: 2 blockers, 9 serious, 4 minor | git history | the author only |
| R5 | Fifth independent attack: what was added since R4 (the sandbox's prepared interpreter, Parquet and DuckDB, STAC and the registry, notebooks, the hub) | 2026-11-28 | yes | 11: 1 blocker, 3 serious, 7 minor | git history | R6, where it reached them |
| R6 | Sixth independent attack: factory version 0.24.0 (extensions by reference, the knowledge bases, the MCP servers, the hub) and R5's fixes | 2026-11-28 | yes | 22: 1 blocker, 10 serious, 11 minor | git history | R7, where it reached them |
| R7 | Seventh independent attack: factory version 0.36.0 (the simplification's parts, R6's fixes) and every blocker and serious finding of R1 to R6 again | 2026-11-29 | yes | 10: 1 blocker, 3 serious, 6 minor | git history | the author only |
| DR | Found while drawing the diagrams of the documents | 2026-11-29 | no | 4 | git history | the author only |
| WR | The first real run, on a public monthly global temperature record, by separate agents from the role files | 2026-11-26 | separate agents, two models | 19 | [the change log](../../factory/change-log.jsonl), factory version 0.14.0, parts 1 to 5 | the author only |
| G | The first runs on GitHub, in the first study repository | 2026-11-29 | no, the owner's runs | 8 | below | the author only |

A fresh reader's audit of every page (159 findings) was made on 2026-11-26 and applied to the documents as they then stood. It found no fault in the tools beyond R1 to R3 and its own list of false statements, which were corrected.

## What is owed now

- **An independent look at what factory version 0.42.0 removed** ([WHAT-IS-ENFORCED.md](../WHAT-IS-ENFORCED.md), "What is no longer enforced, and why"): that each removal is one the owner decided (items 19 to 24 of the owner's decisions), and that nothing the measure needs went with it: a plan registered before the held-out data, the data unblinded once, everything recorded and checkable, a person deciding what cannot be undone, and the agent kept from that decision by the sandbox and the deny rules `render.py` writes.
- **The deny rules on a real Claude Code run**: `render.py` writes `disallowedTools` for each agent and `.claude/settings.json`; nothing has yet watched Claude Code refuse the reviewer a read of the analyst's account.
- **A first act on GitHub**: a registration or a retry approved, merged, recorded and verified there, with `verify-acts` asking GitHub itself. The set-up has run (G, below); no act has. Step 10 of `factory/harnesses/github/README.md`'s checklist is that run.
- **A real model run** of the agents under the Claude Code harness (`factory/harnesses/claude-code/`).
- **A first study in local mode on a Mac**, under Claude Code started by `sandboxed.py`, from the request to a signed local finding.
- **Faults the documents pass at 0.43.0 found and left for the code**, each fixed in 0.44.0 with a self-test that failed before the fix, by the author only: `doctor.py` reported the rendered settings missing in local mode (fixed: `doctor.py`, "local mode: the settings as render.py writes them"); a system trial in local mode could not close as accepted (fixed: `sf.py`, "local mode: a system trial"); `sf.py status` described three standings (fixed: five, `sf.py`, "local mode: status names the five standings"); the local sign-off request's first line spoke of a pull request (fixed: `sf.py`, "local mode: the sign-off request's first line"); `ask-decision` said no agent records the answer (fixed: `explore.py`, "where the decision is told to the agent"); a random hold-out in local mode was drawn from the registration's own record and labelled practice (fixed: drawn from a value the first local registration keeps in the ledger, labelled `approved on this machine`, WHAT-IS-ENFORCED row 1.62; `sf.py`, `held_out.py`: "local mode:"); `sf.py --help` listed no `--local` forms (fixed: `sf.py`, "`sf.py --help` lists the person's acts in local mode"); FIRST-STUDY's own `--why` took the local summary over 150 words, and the refusal gave no counts (fixed: the local words are shorter and the refusal counts, `sf.py`, "local mode: a registration request over the summary' limit", "local mode: FIRST-STUDY's registration request"); README files under `factory/` were edited at 0.43.0 without a version change (covered by 0.44.0's bump).

Each is an issue on GitHub, labelled `owed`, once the repository's labels are made (`factory/harnesses/github/README.md`).

## G: the first runs on GitHub

What the first runs showed, in the first study repository's set-up (factory version 0.38.0); fixed in 0.39.0.

| Label | What was shown | What became of it | Test |
|---|---|---|---|
| G1 | The request check failed to start on the pull request that set the factory up: its base had no factory | Fixed: with no factory on the protected branch the step passes with a note, and fails saying the protected branch has no factory yet when the pull request carries a request (WHAT-IS-ENFORCED row 1.49) | `record_act.py`: "G1", on the workflow's own step |
| G2 | `actions/checkout@v4` and `astral-sh/setup-uv@v5` were forced onto Node 24 | Fixed: every template and the CI use `checkout@v5`, `setup-uv@v7`, `create-github-app-token@v2` | `record_act.py`: "G2" |
| G3 | A repository's visibility cannot be changed from a session | A person's setting; the checklist says what a person does in a browser | none (settings) |
| G4 | `ask-decision` wrote the exploratory study's absolute path, of the machine it ran on, into the question | Fixed: every path written for a person is from the top of the repository | `explore.py`: "G4" |
| G5 | The report's deploy failed with a bare Not Found while Pages was off | Fixed: the job says to turn on GitHub Pages with the source GitHub Actions and skips the publishing without failing; the hub's page the same | `record_act.py`: "G5" |
| G6 | Every pull request made from a session was the person's own, so the person could not approve it | The agent's route: the repository's GitHub App opens each request from a branch `agent/...` (`agent-requests.workflow.yml`), and the checklist says how a person makes the App. The commits are still pushed through the session's account | `record_act.py`: a request the App's bot authored passes the check |
| G7 | The decision job refused the owner's own comment: GitHub showed the job's token less membership than the session saw | Fixed in 0.39.0; the comment route itself was removed in 0.41.0 | none now |
| G8 | Typing `decision:` lines with a path and a checksum is plumbing a scientist should never see | Then: the decision as a pull request. Since 0.42.0 the person tells the agent, which records their words (row 1.24); neither the comment nor the pull request remains | `explore.py`, `waiting.py`: the decision checks |

## WR: the first real run

Separate agents from the role files, on a public monthly global temperature record. The change log records the findings in five parts, each with its prediction and what it did.

| Label | What it was | What became of it | Test |
|---|---|---|---|
| WR-F1 | The most serious: a release held out protected nothing in the file it would arrive in | Fixed: a next-release proposal fixes the cut-off; the start binds the working files and refuses a later date; an analysis past the cut-off is refused | `explore.py`, `held_out.py`: the release and cut-off checks |
| WR-F2 to F4, F17 | The metadata form could not describe one long series released monthly | Fixed: `held_out.py describe` writes it from the date column, with cadence and checksums; the skill has a worked example. Since 0.32.0 it writes STAC only, and STAC is the only description a proposal is made from | `held_out.py` |
| WR-F5 to F12 | Tool faults: a template its own tool refused, flags and refusals on fixed expressions, a question form too narrow, an empty uv setting that broke uv | Fixed, each; uv itself still refuses an empty setting when it is the first program started | `sf.py`, `explore.py`, `record_act.py`, `verify_request.py`; the stand-alone example with the setting set empty |
| WR-F13 to F16 | Role files and skills that disagreed with the work the run had to do | Fixed: who writes what at intake, the reviewer's place, `recheck --variant`, the fit note's timing, a search that lists nothing when nothing applies | `render.py`, `knowledge.py`, `explore.py` |
| WR-F18, F19 | A preliminary result too long to read before the decision; plan numbers whose checking was unsettled | Fixed: a summary of under 150 words, checked; a plan sentence that names an analysis quotes it | `explore.py` |
| WR-0.15 | Found after the run: a confirmatory study did not carry the release's cut-off | Fixed in factory version 0.15.0: the study binds it from the start, the registration says it, the unblinding refuses data on or before it (WHAT-IS-ENFORCED row 1.31) | `sf.py`, `explore.py`, `held_out.py`: the cut-off checks |

## HY: the hydrologist's review

The run reviewed is not rewritten; `examples/baton-rouge/README.md` says what it got wrong.

| Label | What it was | What became of it | Test |
|---|---|---|---|
| HY-H1 | The gain above one is probably geometry (surface slope), and nobody looked | The skill says to plot the residual against every field first; found independently by the second run's reviewer | none (instruction) |
| HY-H2 | The time term was an unrecorded choice | The skills say a model's form is a choice; the preliminary result shows when each was written down | none named |
| HY-H3 | "Unflagged" passes were all flagged suspect | A preliminary result saying "unflagged" is refused; `describe_record.py` counts flag values | `explore.py`, `describe_record.py` |
| HY-H4 | A regression gain with a five percent band is a weak test | The write-up skill asks whether a rule can fail or be met by discarding data; the error percentile is still open | none |
| HY-H5 | A drafted page credited the flag for one pass's effect | Left as drafted and unsigned; the fair yardstick is open, for the responsible scientist | none |
| HY-H6 | The sandbox let a site through under its agency-less number | Fixed: a site is matched in every form people write it | `explore.py`: eight checks |
| HY-H7 | Exploring had no pictures | Fixed: figures are logged by checksum; `plot_xy.py` ships | `explore.py`, `plot_xy.py` |
| HY-H8 | The record is a planned battery, not a mind changing | Partly: the order of analyses and choices is logged and shown; what a tool cannot see is instruction | none named |
| HY-H9 | What was held out was the second-best choice | Partly: `start` names any stretch in neither; a held-out is never narrowed | none named |
| HY-H10 | The proposed test is not the right test; the hand-over hid that the reviewer was the author | The hand-over names who reviewed and who explored; whether gauge stage may be read before a registration is open | none named |
| HY-H11 | The drafted pages would not be signed; `generated` stamps were round times | `check-drafts` refuses a stamp later than the clock; a round past time is instruction | none named |
| HY-H12 | From the documents alone, stuck at the data (seven parts) | Five fixed or partly (request template, reading enforced, people may drive, launcher warning); finding a reach is the capability's; the network is no fault | `explore.py`; the stand-alone example |
| HY-H13 | Words a hydrologist would misread | The two that mislead are refused; WORDS.md sets the words out | `explore.py` |
| HY-H14 | Smaller points (lag-1 by index, one year is one flood wave) | No change; for whoever writes the plan | none |

## SC: three scientists' reading

| Label | What it was | What became of it | Test |
|---|---|---|---|
| SC-1 | Exploratory study has no home | Scheduled then; built since as the exploring tool, which holds data out first | `explore.py` |
| SC-2 | "Read by nobody" is almost never true | The request declares exposure; built since as the proposal of the held-out data | `held_out.py` |
| SC-3 | One number against one threshold | Rule families and fields scheduled; not built | none |
| SC-4 | The difference that matters was sized to the sample | A line for it and its source in the request; the chance of inconclusive scheduled | none |
| SC-5 | Deadlines against one unblinding | "By when" in the request; a one-sitting path undecided | none |
| SC-6 | Inconclusive is useless without a consequence | An action per outcome in the request | none |
| SC-7 | Whose idea, whose sign-off | The plan carries its authors; what the sign-off attests is said | none |
| SC-8 | The language | The request and the result's first paragraph in the scientist's words | none |
| SC-9 | Simulation study written by the agent | The request asks for the scientist's own hard case | none |
| SC-10 | Scale: five limits in the study tool | Confirmed against the code; scheduled, not fixed | none |
