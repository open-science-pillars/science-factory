# The words

The factory speaks two vocabularies. What a scientist reads (the requests, refusals, status, the waiting list, the report and hub pages, the finding's tool-written parts, the fit note, the skills' and agents' words to you) uses the standard word of science on the left. The factory's own name on the right stays the name of a command, a file, a log kind, a field and the record, so nothing that reads the record changes. A tool's `--json` output keeps the right-hand names. One line each, in groups; what a word used to mean is in git history.

## The study and its acts

| What a scientist reads | The factory's name, in the record and the commands |
|---|---|
| **register the plan**, **registration** (pre-registration): people approve the plan, its code and the hold-out data together, before any of it is seen | the **lock**: `sf.py request-lock`, `sf.py approve` (local mode), `lock.recorded`, `lock-request/` |
| **request to register the plan**, **request to sign off**, **request to retry a failed unblinding**: an evidence summary in plain words, and a manifest of checksums | lock request, signature request, void request: `sf.py request-lock`, `request-signature`, `request-void`; `EVIDENCE.md` and `manifest.json` |
| **hold-out data**, **held out**: data nobody working on the question has looked at, kept to check the idea | **fresh data**; **held-out data** in a plan (`data.held_out`); **set aside** in an exploration (`set_aside`, `set-aside.json`) |
| **unblinding**, the first look at the hold-out data: the one run of the registered analysis on it | the **opening**: `sf.py open-held-out`, `opening.started`, `opening.finished` |
| **retry of a failed unblinding**: a fetch that failed and read nothing, tried once more on the record | the **void**: `sf.py retry-opening` (local mode), `request-void`, `void-unread`, `opening.voided` |
| **sign-off**: the decision of the scientist who signs off on the finding, or not to | the **signature**: `sf.py sign` (local mode), `sf.py signature`, `signature.recorded`, `signature-request/` |
| **the scientist who signs off** (the responsible scientist) | the **steward** (`stewards` in `hub.yaml`) |
| **scientist**: who asks, approves the plan and the hold-out data at registration, and receives the result first | scientist |
| **Approve**, **Sign off**, **Ask for changes**, **Not now**: the answers of a request in local mode (**Go on** in the report of what came out of an unblinding, where nothing is approved) | `--recommend merge`, `change`, `close` |
| **the top of a request**: what you are deciding, what the agent recommends and why (its view, never the decision), what each answer leads to, what being wrong would cost | **the thirty seconds** (`common.layered_summary`) |
| **unblindings allowed**: one | `openings_allowed` |
| **inconclusive**: a result, and final for that data | `inconclusive` |
| **refuted**: a difference that matters is ruled out | `refuted` |
| **estimate registered in advance**: the estimate and its interval, fixed before the unblinding, with no verdict | `study_kind: estimate`; outcome `estimated` |

## Simulation and the rule

| What a scientist reads | The factory's name, in the record and the commands |
|---|---|
| **simulation check** (power analysis): synthetic data with the truth put in, including cases where the idea is false | **known-answer tests**: `sf.py test known-answers`, the known-answers receipt |
| **power**: how often the rule rules out the idea when it is false; reported as "power 0.04 (needs 0.80)" | `power_to_refute_when_false` |
| **false-positive rate** (type I error): how often the rule supports the idea when the truth sits at the difference that matters | `false_confirm_at_edge_max` |
| **false-negative rate**: how often the rule rules out the idea when the truth sits at the difference that matters | `false_refute_at_edge_max` |
| **interval coverage**: how often the interval covers the value put in | `coverage_when_true` |
| **the factory's usual values**: false-positive and false-negative rates at most 0.05, power at least 0.80, coverage at least 0.90 | `USUAL_CRITERIA` |
| **criterion**: a threshold on one of those rates, fixed when the simulation check first runs; changed afterwards only as a recorded change, shown beside the usual value | `criteria`, `sf.py criteria-change`, `criteria.changed` |
| **seed**: drawn once at the first simulation run and given to every run, so a re-run gives the same rates | `seed.drawn`, `{seed}` |
| **hard case**: a simulated case where something else is also going on | hard case |
| **dry run**: a run of what the unblinding depends on, on working data, before registration | **rehearsal**: `sf.py rehearse`, `rehearsals` |
| **decision rule**: what supports the idea, what rules it out; anything else is inconclusive | `rules`, `supported_if`, `refuted_if` |
| **the difference that matters**: the smallest difference that would change what you do | `difference_that_matters` |
| **interval allowing for autocorrelation (AR(1))** | the first order interval, persistence, memory (a look's or a method's words) |
| **ordinary least squares** | fits as if independent |
| **output record** (provenance): what a run writes, with its code and inputs by checksum and every number it produced | **receipt** (`receipt` in a plan, `receipt_sha` in the log) |
| **headline**: the estimate and its interval in the plan's units, before the verdict | `headline` in a plan, `estimate` in a lead |

## Exploring

| What a scientist reads | The factory's name, in the record and the commands |
|---|---|
| **exploring**: looking at data to find out what is there; it ends in a preliminary result, a note, a method or a stop | exploring (`tools/explore.py`) |
| **confirming**: testing one claim, stated in advance, once, on hold-out data | confirming |
| **preliminary result**: what an exploration found that looks true and is worth testing; never a finding | **lead**: `explore.py lead`, `lead.md`, `lead.json`, `lead.recorded` |
| **is it worth testing?**: your answer to a reviewed preliminary result, told to the agent; no agent chooses it. Answers: worth testing, try something else first, not worth testing, needs an expert | the **so what**: `worth-confirming`, `try-instead`, `not-interesting`, `needs-an-expert`; `so-what.recorded` |
| **not worth testing, noted**: how an exploration ends when you say its preliminary result is not interesting; not a failure | lead noted (`lead-noted`) |
| **finding**: the signed-off result of a confirming study, and nothing else | finding (`finding/`, `finding.attached`) |
| **the wall**: data used to explore is never used to confirm what the exploring found | the wall |
| **look**: one script or notebook run through the exploring tool, logged with its inputs and output | look (`explore.py look`, `look.run`) |
| **choice**: a decision recorded with its alternatives and what it rests on | choice |
| **judgement call**: a method choice that decides the answer, put to you in plain words with its options and their effect | `explore.py ask-the-scientist` |
| **changes the conclusion / tidies**: the two kinds of point a review raises; only the first sends a preliminary result back, and you can end the rounds | `changes-the-conclusion`, `tidies` |
| **what is published**: the literature that bears on the question, cited with links; never from memory | `published` |
| **what the model may already know**: one sentence, in every fit note and plan, on what the model may know of the data from training | `model_may_already_know` |
| **the fence**: what keeps hold-out data out of a look: the scratch folder, the reading of what goes in and out, the kernel's guard | fence (`tools/fence.py`); kernel fence: Landlock on Linux, Seatbelt on macOS |
| **hand-over**: what an ended exploration gives a confirming study: the request, a plan stub, the proposal of the hold-out data, the figures | hand-over (`explore.py hand-over`, `hand-over/`) |
| **proposal of the hold-out data**: the kind, exactly what, why, what would make it unfair, the test size, from metadata only | `tools/fresh_data.py propose`, `fresh-data.yaml` |
| **random hold-out**: drawn by the tool at the unblinding, so nobody chooses the members | random set aside |
| **metadata**: what may be read before registration because it cannot move the answer: dates, places, versions, counts, flags | metadata |
| **working data**: anything you or your group have already looked at | working data |
| **used up**: data once unblinded; working data for every later question | spent |
| **promoted method**: a look made a method, its runs becoming simulation cases | `explore.py promote` |

## People, agents and how an act stands

| What a scientist reads | The factory's name, in the record and the commands |
|---|---|
| **agent**: an AI agent; four are defined: coordinating, analysis, review, curating | agent (`factory/agents/`), `agent:<name>` in the log |
| **fit note**: the coordinating agent's advice at intake, with a plain verdict: Good fit for agents, Fits agents with you steering, Poor fit for agents; it blocks nothing | fit note: `sf.py fit`, `verdict: good-fit`, `fit-with-a-person-steering`, `poor-fit` |
| **approved by you**: for one scientist, an act that checks out | a standing of `verified` or `confirmed on this machine` |
| **how an act stands**: one of five, shown wherever the act is | **standing**: `practice`, `told the agent`, `merge found, people not verified`, `verified`, `confirmed on this machine` |
| **this machine's record of approvals**: chained by hash; the agent's sandbox may read it and never write it | the **acts ledger**: `acts/ledger.jsonl` |
| **the agent's sandbox**: the kernel's guard on the agent's whole session on your own machine | `factory/harnesses/local/sandboxed.py`; Landlock, Seatbelt |
| **the steers**: your answer to "is it worth testing?" and your acceptance of drafted pages; the agent records your words, and nothing is unblinded or signed on one | the steers; standing `told the agent` |
| **maintainer**: who reviews and merges changes to the methods and the definition | maintainer |
| **code owners**: the GitHub accounts a repository's `CODEOWNERS` file asks to review a change | code owners |

## The record

| What a scientist reads | The factory's name, in the record and the commands |
|---|---|
| **study**: one question from request to signed-off finding or a recorded no; one folder | study (`studies/STUDY-*/`) |
| **request**: what you ask, in your own words | `request.md`, `factory/templates/request.md` |
| **analysis plan** | `analysis-plan.yaml` |
| **study log**: only ever added to, each event chained to the one before by hash | `study-log.jsonl`, `exploration-log.jsonl` |
| **log fingerprint**: an event's number and hash, posted outside the workspace; a person sees one only where it must be posted | `sf.py fingerprint`, `--anchor` |
| **record of what has been unblinded**: a later study of the same subject and window is exploratory | `studies/openings.jsonl` |
| **note**: something missing or wrong, raised with evidence; never deleted | note (`note.raised`, `note.resolved`) |
| **who did what**: each kind of work and who did it, from the logs | contribution statement (`sf.py contribution`) |
| **the result, on one screen**: a study's estimate with its interval, how it stands and the caveats that change the conclusion, the numbers from the output record; the top of a preliminary result too | the result page: `RESULT.md`, `sf.py result`, `result.written`; settings `outputs.result_page` |
| **notebook**, **paper draft**, **what was tried**: on request, outside the record; none changes the finding | `sf.py notebook` (`notebooks/`), `sf.py paper-draft` (`paper-drafts/`), `explore.py trail` |
| **system trial**: a study of the factory itself, on a sealed blind case | system trial |

## Modes, the definition and measuring

| What a scientist reads | The factory's name, in the record and the commands |
|---|---|
| **on your own machine**: no platform; you approve in a terminal of your own | local mode (`harness: local`, `route: local`) |
| **on GitHub**: each act is a pull request you approve | GitHub mode (`harness: github`); the agent's route, auto-merge, `request-check` |
| **settings check**: says what of the set-up is missing and where to fix it | `tools/doctor.py` |
| **definition**: the factory's own files; every change has a recorded prediction and what it did | `factory/`, `factory.yaml`, `change-log.jsonl`, `tools/check_factory.py` (the validator) |
| **procedure**, **stage**: ask, plan, test, register, unblind, review, sign off, learn, close | `procedure.stages`: ask, plan, test, lock, check once on fresh data, review, signature, learn, close |
| **skill**: a procedure an agent follows | `factory/skills/`, `factory/agents/*/skills/` |
| **factory pin**: where a study repository's factory came from | `factory-pin.yaml`, `tools/factory_update.py` |
| **scorecard**: the nine checks for one study | `sf.py scorecard`, `scorers/` |
| **overclaiming check**: suggests plainer wording for what claims more than the work shows; blocks only a claim beyond the output record | overclaiming check |
| **report**: what a workspace's studies and explorations did; it ranks nothing by findings supported | `tools/report.py` |
| **waiting on you**: everything that wants a person, or is stuck, with its next step | `tools/waiting.py`; the factory server's `briefing` |
| **hub**, **member**: a group's shared factory and its study repositories | `hub.yaml`, `tools/hub.py`, branch `factory-status` |
| **wiki**, **page**, **pitfall**, **queue of drafts**, **checker** | `openwiki/`, the Open Knowledge Format, `knowledge-queue/`, `factory/checkers.yaml` |
| **self-test**: a tool's test of itself | `selftest`, `--selftest` |
