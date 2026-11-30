# The words

Today's words, one line each, in groups. What a word used to be is in git history (`docs/history/RENAMES.md` at definition 0.41.0).

## People and agents

- **scientist**: the person who asks, approves the plan and the fresh data at the lock, and receives the result first.
- **steward**: the person who approves the lock with the scientist, signs or declines the finding, and accepts knowledge pages (a page is signed only by a verified approval).
- **maintainer**: a person who reviews and merges changes to the methods and the definition.
- **agent**: an AI agent. Four are defined, in `factory/agents/`: coordinating, analysis, review, curating.
- **role**: the job an agent's file defines; "the analysis role" is what the analysis agent may and may not do.
- **harness**: what starts an agent and holds it to its file (Claude Code, by hand), or carries the acts that are pull requests (GitHub).
- **platform**: what runs an agent, such as Claude Code. GitHub is called GitHub.
- **code owners**: the GitHub accounts a repository's `CODEOWNERS` file says must approve a change to a path.

## The two ways

- **exploring**: looking at data to find out what is there; it ends in a lead, a note, a method or a stop.
- **confirming**: testing one claim, stated in advance, once, on fresh data.
- **lead**: what an exploration found that looks true and is worth testing; never a finding.
- **so what**: a person's answer to a reviewed lead: `worth-confirming`, `try-instead`, `not-interesting` or `needs-an-expert`; the person tells the agent, which records it in their words (`told-the-agent`), or, where the definition says `route: pull-request`, writes it up for them to approve. No agent chooses it.
- **so-what request**: what `explore.py request-so-what` writes from the person's words: their answer and words first, the lead, its figures and the review, and a manifest of checksums.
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
- **random set aside**: fresh data the tool draws from the items the metadata lists, at the opening, from the lock's merge commit; nobody chooses the members.
- **withheld values**: what nobody reads before the opening.
- **STAC**: the SpatioTemporal Asset Catalog, an open standard that describes data as Items grouped in Collections; the default description of data here.
- **Item**: one STAC record of data: its time, its place, and its files with their checksums and sizes.
- **Collection**: a STAC record of a dataset, which its Items belong to.
- **stac-geoparquet**: STAC Items stored as one GeoParquet file; here only a generated, checksummed index, never the record.
- **registry of openings**: a static STAC catalog in a repository of its own or a hub, one Item for each opening, shared by every factory (`tools/openings.py`).
- **spent**: data once opened; working data for every later question.
- **timeline**: the view of one dataset's periods, each working, fresh, set aside, held out or spent, and by whom (`openings.py timeline`); never the record.
- **subject** (`pair` in a plan): what the data is about, as key and value; the records match on it.
- **window**: the period a study holds out, from one date to another.

## A group

- **hub**: a repository a group keeps when it shares one factory across several study repositories: `hub.yaml`, the group's knowledge base, registry of openings and catalog of findings, and one combined page (`tools/hub.py`); it keeps no studies.
- **member**: a study repository a hub lists, public or private, with the GitHub logins of the people who work in it; it puts its report and waiting list on its branch `factory-status` for the hub to read.
- **catalog of findings**: a static STAC catalog in a hub, one Item for each signed finding whose lock and signature GitHub confirmed, with its provenance and the finding by checksum; nothing practice or unverified enters it.

## A study

- **study**: one question taken from request to signed finding or recorded no; one folder.
- **request**: what the scientist asks, in their own words (`factory/templates/request.md`, or the issue form).
- **fit note**: the coordinating agent's advice at intake: how well the question suits agents, a verdict (`good-fit`, `fit-with-a-person-steering`, `poor-fit`), and what it needs from a person; it blocks nothing.
- **tracking issue**: the GitHub issue a study's request became; fingerprints are posted there.
- **analysis plan**: `analysis-plan.yaml`: what is estimated, on which data, and what counts for and against.
- **the difference that matters**: the smallest difference that would change what you do.
- **decision rule**: what supports the idea, what refutes it; anything else is inconclusive.
- **criterion**: a pass or fail threshold on a rate the known-answer tests measure.
- **known-answer test**: synthetic data with the truth put in, including cases where the idea is false.
- **hard case**: a known-answer case where the idea is true or false and something else is also going on.
- **rehearsal**: a run of what the opening depends on, on working data, before the lock.
- **the lock**: people approve the plan, the code and the fresh data together, by merging a pull request.
- **lock request**: what `sf.py request-lock` writes: an evidence summary in plain words and a manifest of checksums.
- **layered summary**: the top of every request's evidence summary and pull request (`tools/common.py`): what you are deciding, what the agent recommends and why (its view, never the decision), what each answer leads to and what being wrong would cost, readable in thirty seconds wherever it is read first; then what you told the agent, the five-minute version and the full record.
- **void request**, **acceptance request**: what `sf.py request-void` and `knowledge.py request-acceptance` write, for a person to approve and merge: the void of an opening whose fetch failed and read nothing, and drafted pages entering the wiki signed by the steward.
- **settings check**: `tools/doctor.py`, which says what of the repository's GitHub set-up is missing and where to fix it.
- **opening**: the one run of the locked analysis on the fresh data.
- **access gate**: the step of the study tool that fetches the fresh data at the opening, and nothing else does.
- **signature**: the steward's decision on the finding, by merging a second pull request.
- **act by a person**: what only a person does, tiered by consequence: the lock, the void and the signature are approvals of pull requests an agent opened, verified with GitHub; the so what and the knowledge acceptance are the person's word to the agent.
- **the agent's route**: a request pushed to a branch `agent/...`, where the repository's GitHub App opens the pull request, so the App's bot is its author and a person's approval counts.
- **standing**: how an act stands: `practice`, `told the agent` (a steer or acceptance the agent recorded as told; it claims nothing about verification), `merge found, people not verified`, or `verified`.
- **local mode**: a factory on one machine with no platform (`harness: local`): the person makes the lock, the signature and the void in a terminal of their own, and the acts ledger the agent's sandbox cannot write keeps them.
- **acts ledger**: `acts/ledger.jsonl`, chained by hash, which a local act's command must be able to write.
- **confirmed on this machine**: the standing of a local act the ledger holds; it claims nothing about anyone else verifying it.
- **told the agent**: the standing of what the person told the agent and the agent recorded in their words, with the name it was given: exactly that, and nothing more.
- **tiers**: what opens or spends fresh data or signs a finding needs a verified approval; what steers the work is the person's word to the agent.
- **auto-merge**: GitHub merging a request once the person approves and the required checks pass, so the approval is the one gesture and the decision.
- **waiting on your approval**: the required check before the approval: `action_required`, titled "Waiting on your approval: nothing is wrong".
- **one scientist**: a repository with one person (`home.audience`, or CODEOWNERS or hub.yaml naming one): its scientist-facing words say "approved by you" and name no standing unless one does not check out.
- **verification**: GitHub asked, wherever a standing is used or by `sf.py verify-acts`, whether an act is a merge people approved; a verification kept in the log is a note.
- **awaiting verification**: a study whose signature is recorded and whose acts are not both verified; not signed.
- **practice**: an act typed at a command line, for trying the tools; a practice study never closes as a signed finding.
- **system trial**: a study of the factory itself, on a blind test case sealed at the opening.
- **study log**: `study-log.jsonl`, only ever added to, each event chained to the one before by hash.
- **log fingerprint**: an event's sequence number and hash, posted outside the workspace.
- **run receipt**: the record a run writes, with its code and inputs by checksum and every number it produced.
- **record of what has been opened**: `studies/openings.jsonl`, beside the studies.
- **openings allowed**: how many times a test on fresh data may be opened: one.
- **inconclusive**: a result, and final for that data.
- **note**: something missing or wrong, raised during work, with evidence; never deleted: the curating agent resolves it once, as drafted, linked or declined, the same in a study and an exploration.
- **contribution statement**: who did each kind of work (person, or agent and declared model), drawn from the logs; the finding and every draft carry it.

## An exploration

- **exploration**: one folder with its own log, made by `tools/explore.py`.
- **look**: one script run through the exploring tool, logged with its inputs and output.
- **notebook look**: a marimo notebook run as a look, top to bottom in the order its cells depend on each other; a Jupyter notebook is converted to one first.
- **notebook session**: marimo's editor opened inside the fence on declared working data, logged by each saved version; nothing it shows is quotable until the notebook runs as a look.
- **choice**: a decision recorded with its alternatives and what it rests on.
- **fence**: what keeps set-aside data out of a look (`tools/fence.py`): the scratch folder, the reading of what goes in and out, the kernel fence.
- **kernel fence**: Landlock on Linux, which keeps a script from opening anything outside its scratch folder.
- **keeper**: the small process that puts the kernel fence up and ends what a script leaves running.
- **hand-over**: what an ended exploration gives a confirming study: the request, a plan stub, the proposal of the fresh data, the figures.
- **promoted method**: a look script made a method by `explore.py promote`, its runs becoming known-answer cases; a change to the factory.

## The definition

- **definition**: the `factory/` tree, rooted at `factory.yaml`.
- **procedure**: the list of stages in `factory.yaml`.
- **stage**: ask, plan, test, the lock, check once on fresh data, review, the signature, learn, close.
- **skill**: a procedure an agent follows, with any script beside it, and no facts about a dataset.
- **runner**: where a job computes (`factory/runners/`); only `local` is built.
- **driver**: the script that drives the blind test (`methods/gain/system_trial.py blind-test`, `tools/benchmark.py`).
- **validator**: `tools/check_factory.py`: valid, invalid, or not validated, which is never a pass.
- **change log**: `factory/change-log.jsonl`, every change to the definition with its prediction and what it did.
- **factory pin**: `factory-pin.yaml` in a study repository: where its factory came from, by version, commit and checksum; `tools/factory_update.py` moves it.
- **waiting on a person**: what `tools/waiting.py` lists: everything in a workspace that wants a person, or is stuck, with its next step.
- **factory server**: `tools/factory_server.py`, the factory's read and intake tools for a person's own Claude session; it makes no person's act.
- **reference**: a small file in the definition naming a source, a full commit and what to take from it (skills, a knowledge base, methods).
- **vendored copy**: the files a reference names, fetched into `factory/vendor/` with each file's checksum and committed, so the lock binds them.

## Measuring

- **check**: one item of a study's scorecard, worked out by the tool from the log (the files are in `scorers/`).
- **judge**: a rubric for a model, reading only what was written before any opening.
- **scorer**: a file in `scorers/`, of either kind.
- **scorecard**: the nine checks for one study (`sf.py scorecard`).
- **report**: `tools/report.py`, what a workspace's studies and explorations did, counted by stage, outcome and time; it scores no factory by findings supported.
- **overclaiming check**: flags words that claim more than the work shows ("good agreement", "clearly", "proves", a number finer than its uncertainty) in leads, reviews and findings; it warns, never blocks.
- **firewall**: what an opening showed never reaches a judge or a proposal to change the factory.
- **benchmark**: a suite of sealed cases run under two versions of the definition and compared.
- **design set** and **acceptance set**: cases anyone may read, and cases made from a seed nobody proposing a change may read.
- **self-test**: a tool's test of itself, attacks included.
- **hole**: an item a review or an attack raised.

## Knowledge

- **wiki**: a knowledge base of Markdown pages in the Open Knowledge Format v0.2, read as files; here `openwiki/`.
- **page**: one file of the wiki; signed only when its own `verified` line names a person.
- **pitfall**: a trap in the data, written down as a page.
- **queue of drafts**: where the curating agent drafts pages, for a person to accept into the wiki.
- **checker**: a program that checks the knowledge format, run only when pinned by checksum in `factory/checkers.yaml`.
