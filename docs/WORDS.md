# The words

Today's words, one line each, in groups, used the same way on every page. What a word used to mean is in git history.

## People and agents

- **scientist**: the person who asks, approves the plan and the fresh data at the lock, and receives the result first.
- **steward**: the person who locks with the scientist, signs or declines the finding, and accepts drafted pages into the wiki.
- **maintainer**: a person who reviews and merges changes to the methods and the definition.
- **agent**: an AI agent. Four are defined, in `factory/agents/`: coordinating, analysis, review, curating.
- **role**: the job an agent's file defines; "the analysis role" is what the analysis agent may and may not do.
- **harness**: a folder of `factory/harnesses/`: what starts an agent and holds it to its file (`claude-code`), or what carries the acts (`github`, `local`).
- **code owners**: the GitHub accounts a repository's `CODEOWNERS` file asks to review a change to a path.

## The two ways

- **exploring**: looking at data to find out what is there; it ends in a lead, a note, a method or a stop.
- **confirming**: testing one claim, stated in advance, once, on fresh data.
- **lead**: what an exploration found that looks true and is worth testing; never a finding.
- **so what**: a person's answer to a reviewed lead (`worth-confirming`, `try-instead`, `not-interesting`, `needs-an-expert`), told to the agent; no agent chooses it.
- **lead noted**: how an exploration ends when a person says its lead is not interesting; not a failure.
- **finding**: the signed result of a confirming study, and nothing else.
- **the wall**: data used to explore is never used to confirm what the exploring found.

## Data

- **fresh data**: data nobody working on the question has looked at; what checks the idea.
- **held-out data**: the tools' name for fresh data in a study; nobody opens it before the lock.
- **set aside**: the exploring tool's word for the same, while exploring.
- **working data**: anything you or your group have already looked at.
- **metadata**: what may be read before the lock because it cannot move the answer: dates, places, versions, counts, flags.
- **proposal of the fresh data**: what `tools/fresh_data.py propose` writes: the kind, exactly what, why, what would make it unfair, the test size.
- **random set aside**: fresh data drawn by the tool at the opening from the items the metadata lists; on GitHub from the lock's merge commit, in local mode from a random value the first local lock kept in the ledger, so nobody chooses the members.
- **STAC**: the SpatioTemporal Asset Catalog, an open standard that describes data as Items grouped in Collections; here, static JSON files read on this machine.
- **spent**: data once opened; working data for every later question.
- **subject** (`pair` in a plan): what the data is about, as key and value; the records match on it.
- **window**: the period a study holds out, from one date to another.
- **record of what has been opened**: `studies/openings.jsonl`, beside the studies; a later study of the same subject and window is exploratory.

## Acts, tiers and standings

- **act by a person**: what only a person does. Two tiers, by what being wrong would cost.
- **the acts that open or sign**: the lock, the void of a failed opening, and the signature. On GitHub each is a person's approval of a pull request an agent opened; in local mode, a command the person runs in a terminal of their own.
- **the steers**: the so what and the acceptance of drafts into the wiki; the person tells the agent, which records their words. Nothing is opened, spent or signed on a steer.
- **standing**: how an act stands, one of five, shown wherever the act is:
  - **practice**: typed at a command line to try the tools out (`--local-practice`); it counts for nothing, and a practice study never closes as signed.
  - **told the agent**: a steer as the agent recorded it, in the person's words, with the name it was given; it claims nothing more.
  - **merge found, people not verified**: git shows the merge of the request on the protected branch's name, which a clone can make alone.
  - **verified**: GitHub, asked where the standing is used, said people other than the author approved the request as merged.
  - **confirmed on this machine**: a local act the acts ledger holds; it claims nothing about anyone else verifying it.
- **verification**: asking GitHub whether an act is an approved merge (at each use, or `sf.py verify-acts`); a verification kept in the log is a note.
- **awaiting verification**: a study whose signature is recorded and whose acts are not both verified; not signed.
- **quiet standings**: for one scientist (`home.audience: one-scientist`, or a CODEOWNERS or `hub.yaml` naming one person) the words a person reads say "approved by you" and name no standing unless one does not check out; the record keeps every standing in full.

## Two modes

- **GitHub mode**: the study repository is on GitHub (`harness: github`); the acts that open or sign are pull requests.
- **the agent's route**: a request pushed to a branch `agent/...`, where the repository's GitHub App opens the pull request, so the App's bot is its author and a person's approval counts.
- **auto-merge**: GitHub merging a request once a person approves and the required checks pass, so the approval is the one gesture.
- **waiting on your approval**: the required check `request-check` before the approval: `action_required`, titled "Waiting on your approval: nothing is wrong".
- **local mode**: the factory on one machine with no platform (`harness: local`, the acts `route: local`); the person makes the acts that open or sign in a terminal of their own.
- **acts ledger**: `acts/ledger.jsonl`, chained by hash; a local act's command refuses unless it can write it, and the agent's sandbox cannot.
- **the agent's sandbox**: the kernel's guard on the agent's whole session in local mode, started by `factory/harnesses/local/sandboxed.py`: Landlock on Linux, Seatbelt on macOS; it may read the ledger and never write it.
- **settings check**: `tools/doctor.py`, which says what of the set-up is missing and where to fix it, in either mode.

## A study

- **study**: one question taken from request to signed finding or recorded no; one folder.
- **request**: what the scientist asks, in their own words (`factory/templates/request.md`, or the issue form).
- **fit note**: the coordinating agent's advice at intake: how well the question suits agents, a verdict (`good-fit`, `fit-with-a-person-steering`, `poor-fit`), and what it needs from a person; it blocks nothing.
- **tracking issue**: the GitHub issue a study's request became; fingerprints are posted there.
- **analysis plan**: `analysis-plan.yaml`: what is estimated, on which data, and what counts for and against.
- **the difference that matters**: the smallest difference that would change what you do.
- **decision rule**: what supports the idea, what refutes it; anything else is inconclusive.
- **estimate registered in advance**: a plan of `study_kind: estimate`: what will be estimated on the fresh data, how, and how it is reported (the estimate and its interval, at a stated level), fixed before the opening, with no supported or refuted verdict; its outcome is `estimated`.
- **headline**: the estimate and its interval in the plan's units, which lead the lead, the finding and every request, before the verdict (`headline` in the plan, `estimate` in a lead).
- **judgement call**: a method choice that decides the answer, put to the scientist in plain words with its options and their effect (`explore.py ask-the-scientist`), answered in their words.
- **changes the conclusion / tidies**: the two kinds of point a review raises; only the first sends a lead back for another round, and the scientist can end the rounds.
- **what is published**: the literature that bears on the question, cited with links (`published`); never from memory.
- **what the model may already know**: one plain sentence, in every fit note and plan, on what the model may know of the data and the question from training.
- **criterion**: a pass or fail threshold on a rate the known-answer tests measure; fixed at their first run, and changed afterwards only as a recorded change (`sf.py criteria-change`), shown beside the factory's usual value.
- **the factory's usual values**: false confirmations and false refutations at the edge at most 0.05, power to refute when false at least 0.80, coverage at least 0.90.
- **known-answer test**: synthetic data with the truth put in, including cases where the idea is false: a simulation check.
- **seed**: the number the tool draws once for a study at the first run of its known-answer tests, records, and gives to every run as `{seed}`, so a re-run gives the same rates.
- **hard case**: a known-answer case where something else is also going on.
- **rehearsal**: a run of what the opening depends on, on working data, before the lock.
- **the lock**: people approve the plan, the code and the fresh data together.
- **lock request**, **signature request**, **void request**: what `sf.py request-lock`, `request-signature` and `request-void` write: an evidence summary in plain words and a manifest of checksums.
- **the thirty seconds**: the top of every request (`common.layered_summary`): what you are deciding, what the agent recommends and why (its view, never the decision), what each answer leads to, what being wrong would cost; then what you told the agent, the five-minute version and the full record.
- **opening**: the one run of the locked analysis on the fresh data.
- **access gate**: the step of the study tool that fetches the fresh data at the opening; nothing else does.
- **signature**: the steward's decision on the finding.
- **system trial**: a study of the factory itself, on a blind test case sealed at the opening.
- **study log**: `study-log.jsonl`, only ever added to, each event chained to the one before by hash.
- **log fingerprint**: an event's sequence number and hash, posted outside the workspace.
- **run receipt**: the record a run writes, with its code and inputs by checksum and every number it produced.
- **openings allowed**: how many times a test on fresh data may be opened: one.
- **inconclusive**: a result, and final for that data.
- **note**: something missing or wrong, raised during work, with evidence; never deleted; the curating agent resolves it once, as drafted, linked or declined.
- **contribution statement**: who did each kind of work (person, or agent and declared model), drawn from the logs.

## An exploration

- **exploration**: one folder with its own log, made by `tools/explore.py`.
- **look**: one script or marimo notebook run through the exploring tool, logged with its inputs and output.
- **choice**: a decision recorded with its alternatives and what it rests on.
- **fence**: what keeps set-aside data out of a look (`tools/fence.py`): the scratch folder, the reading of what goes in and out, the kernel fence.
- **kernel fence**: Landlock on Linux, Seatbelt on macOS, which keeps a look from opening anything outside its scratch folder (Seatbelt also from the network).
- **hand-over**: what an ended exploration gives a confirming study: the request, a plan stub, the proposal of the fresh data, the figures.
- **promoted method**: a look script made a method by `explore.py promote`, its runs becoming known-answer cases.

## The definition

- **definition**: the `factory/` tree, rooted at `factory.yaml`.
- **procedure**: the list of stages in `factory.yaml`.
- **stage**: ask, plan, test, the lock, check once on fresh data, review, the signature, learn, close.
- **skill**: a procedure an agent follows, with any script beside it, and no facts about a dataset.
- **runner**: where a job computes (`factory/runners/`); only `local` exists.
- **validator**: `tools/check_factory.py`: valid, invalid, or not validated, which is never a pass.
- **change log**: `factory/change-log.jsonl`, every change to the definition with its prediction and what it did.
- **factory pin**: `factory-pin.yaml` in a study repository: where its factory came from; `tools/factory_update.py` moves it.

## Measuring and finding your way

- **check**: one item of a study's scorecard, worked out by the tool from the log (the files are in `scorers/`).
- **scorecard**: the nine checks for one study (`sf.py scorecard`).
- **overclaiming check**: flags words that claim more than the work shows ("good agreement", "proves", a number finer than its uncertainty); it warns, never blocks.
- **blind test**: `methods/gain/system_trial.py blind-test`: sealed cases through every stage, counting wrong verdicts.
- **report**: `tools/report.py`, what a workspace's studies and explorations did; it ranks nothing by findings supported.
- **waiting on a person**: what `tools/waiting.py` lists: everything that wants a person, or is stuck, with its next step.
- **factory server**: `tools/factory_server.py`, the factory's read and intake tools for a person's own Claude session; it makes no act.
- **self-test**: a tool's test of itself.
- **hole**: an item a review or an attack raised.

## A group

- **hub**: a repository a group keeps when it shares one factory across several study repositories: `hub.yaml`, the group's knowledge base, and one page of what each member is doing and what waits on whom (`tools/hub.py`).
- **member**: a study repository a hub lists, with the logins of its people; it puts its report and waiting list on its branch `factory-status`.

## Knowledge

- **wiki**: a knowledge base of Markdown pages in the Open Knowledge Format; here `openwiki/`.
- **page**: one file of the wiki. **Accepted**: taken in on the steward's word to the agent. **Signed**: its own `Signed-by:` line or `verified` event names a person.
- **pitfall**: a trap in the data, written down as a page.
- **queue of drafts**: where the curating agent drafts pages, for the steward to accept.
- **checker**: a program that checks the knowledge format, run only when pinned by checksum in `factory/checkers.yaml`.
