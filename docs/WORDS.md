# The words

The factory speaks two vocabularies. What a scientist reads (the requests, refusals, status, the waiting list, the report and hub pages, the finding's tool-written parts, the fit note, the skills' and agents' words to you) uses the standard word of science on the left. The factory's own name on the right stays the name of a command, a file, a log kind, a field and the record, so nothing that reads the record changes. A tool's `--json` output keeps the right-hand names. The third column says what a paper says (definition 0.50.0): a paper draft's prose uses those words, and `sf.py paper-draft` refuses the factory's and the scientist's words a journal does not use (`PAPER_WORDS` in `tools/common.py`), outside Open Research and the supplement, where the record's names belong. One line each, in groups; what a word used to mean is in git history.

## The study and its acts

| What a scientist reads | The factory's name, in the record and the commands | In a paper |
|---|---|---|
| **register the plan**, **registration** (pre-registration): people approve the plan, its code and the hold-out data together, before any of it is seen | the **lock**: `sf.py request-lock`, `sf.py approve` (local mode), `lock.recorded`, `lock-request/` | **preregistered**, **preregistration**: the plan, its code and the data, on a date |
| **request to register the plan**, **request to sign off**, **request to retry a failed unblinding**: an evidence summary in plain words, and a manifest of checksums | lock request, signature request, void request: `sf.py request-lock`, `request-signature`, `request-void`; `EVIDENCE.md` and `manifest.json` | (not in a paper) |
| **hold-out data**, **held out**: data nobody working on the question has looked at, kept to check the idea | **fresh data**; **held-out data** in a plan (`data.held_out`); **set aside** in an exploration (`set_aside`, `set-aside.json`) | **the later data**, **out-of-sample data**, or what they are (the release of 1 November 2026) |
| **unblinding**, the first look at the hold-out data: the one run of the registered analysis on it | the **opening**: `sf.py open-held-out`, `opening.started`, `opening.finished` | **analysed for the first time**; **analysed once** |
| **retry of a failed unblinding**: a fetch that failed and read nothing, tried once more on the record | the **void**: `sf.py retry-opening` (local mode), `request-void`, `void-unread`, `opening.voided` | (not in a paper; Open Research, if it happened) |
| **sign-off**: the decision of the scientist who signs off on the finding, or not to | the **signature**: `sf.py sign` (local mode), `sf.py signature`, `signature.recorded`, `signature-request/` | (not in a paper) |
| **the scientist who signs off** (the responsible scientist) | the **steward** (`stewards` in `hub.yaml`) | (not in a paper; perhaps the corresponding author) |
| **scientist**: who asks, approves the plan and the hold-out data at registration, and receives the result first | scientist | **the authors** |
| **Approve**, **Sign off**, **Ask for changes**, **Not now**: the answers of a request in local mode (**Go on** in the report of what came out of an unblinding, where nothing is approved) | `--recommend merge`, `change`, `close` | (not in a paper) |
| **the top of a request**: what you are deciding, what the agent recommends and why (its view, never the decision), what each answer leads to, what being wrong would cost | **the thirty seconds** (`common.layered_summary`) | (not in a paper) |
| **unblindings allowed**: one | `openings_allowed` | **analysed once** |
| **inconclusive**: a result, and final for that data | `inconclusive` | **inconclusive** |
| **refuted**: a difference that matters is ruled out | `refuted` | **ruled out** at the smallest effect size of interest |
| **estimate registered in advance**: the estimate and its interval, fixed before the unblinding, with no verdict | `study_kind: estimate`; outcome `estimated` | **a preregistered estimate** with its interval, and no decision rule |

## Simulation and the rule

| What a scientist reads | The factory's name, in the record and the commands | In a paper |
|---|---|---|
| **simulation check** (power analysis): synthetic data with the truth put in, including cases where the idea is false | **known-answer tests**: `sf.py test known-answers`, the known-answers receipt | **a simulation study**, **Monte Carlo simulations** with the true value known |
| **power**: how often the rule rules out the idea when it is false; reported as "power 0.04 (needs 0.80)" | `power_to_refute_when_false` | **power** |
| **false-positive rate** (type I error): how often the rule supports the idea when the truth sits at the difference that matters | `false_confirm_at_edge_max` | **false-positive rate** |
| **false-negative rate**: how often the rule rules out the idea when the truth sits at the difference that matters | `false_refute_at_edge_max` | **false-negative rate** at the boundary |
| **interval coverage**: how often the interval covers the value put in | `coverage_when_true` | **coverage** |
| **the factory's usual values**: false-positive and false-negative rates at most 0.05, power at least 0.80, coverage at least 0.90 | `USUAL_CRITERIA` | **conventional thresholds** |
| **criterion**: a threshold on one of those rates, fixed when the simulation check first runs; changed afterwards only as a recorded change, shown beside the usual value | `criteria`, `sf.py criteria-change`, `criteria.changed` | **a criterion fixed before the simulations** |
| **seed**: drawn once at the first simulation run and given to every run, so a re-run gives the same rates | `seed.drawn`, `{seed}` | (Open Research only: the random seed) |
| **hard case**: a simulated case where something else is also going on | hard case | **a scenario** (a warm end, a step) |
| **dry run**: a run of what the unblinding depends on, on working data, before registration | **rehearsal**: `sf.py rehearse`, `rehearsals` | (not in a paper; Open Research, if anywhere) |
| **decision rule**: what supports the idea, what rules it out; anything else is inconclusive | `rules`, `supported_if`, `refuted_if` | **decision rule** |
| **the difference that matters**: the smallest difference that would change what you do | `difference_that_matters` | **the smallest effect size of interest** |
| **interval allowing for autocorrelation (AR(1))** | the first order interval, persistence, memory (a look's or a method's words) | **an interval corrected for autocorrelation (AR(1))** |
| **ordinary least squares** | fits as if independent | **ordinary least squares** |
| **output record** (provenance): what a run writes, with its code and inputs by checksum and every number it produced | **receipt** (`receipt` in a plan, `receipt_sha` in the log) | **the archived output** (Open Research, by checksum) |
| **headline**: the estimate and its interval in the plan's units, before the verdict | `headline` in a plan, `estimate` in a lead | **the estimate** and its interval |

## Exploring

| What a scientist reads | The factory's name, in the record and the commands | In a paper |
|---|---|---|
| **exploring**: looking at data to find out what is there; it ends in a preliminary result, a note, a method or a stop | exploring (`tools/explore.py`) | **exploratory analysis** |
| **confirming**: testing one claim, stated in advance, once, on hold-out data | confirming | **confirmatory analysis** |
| **preliminary result**: what an exploration found that looks true and is worth testing; never a finding | **lead**: `explore.py lead`, `lead.md`, `lead.json`, `lead.recorded` | **an exploratory result** |
| **is it worth testing?**: your answer to a reviewed preliminary result, told to the agent; no agent chooses it. Answers: worth testing, try something else first, not worth testing, needs an expert | the **so what**: `worth-confirming`, `try-instead`, `not-interesting`, `needs-an-expert`; `so-what.recorded` | (not in a paper; the motivation goes in the Introduction) |
| **not worth testing, noted**: how an exploration ends when you say its preliminary result is not interesting; not a failure | lead noted (`lead-noted`) | (not in a paper) |
| **finding**: the signed-off result of a confirming study, and nothing else | finding (`finding/`, `finding.attached`) | **the result** |
| **the wall**: data used to explore is never used to confirm what the exploring found | the wall | **data used to develop the method were not used to test it** |
| **look**: one script or notebook run through the exploring tool, logged with its inputs and output | look (`explore.py look`, `look.run`) | **an exploratory analysis** (Supporting Information) |
| **choice**: a decision recorded with its alternatives and what it rests on | choice | **an analysis choice** |
| **judgement call**: a method choice that decides the answer, put to you in plain words with its options and their effect | `explore.py ask-the-scientist` | **an analysis choice** made by the authors |
| **changes the conclusion / tidies**: the two kinds of point a review raises; only the first sends a preliminary result back, and you can end the rounds | `changes-the-conclusion`, `tidies` | (not in a paper; a referee's major and minor points) |
| **what is published**: the literature that bears on the question, cited with links; never from memory | `published` | **the literature**, cited |
| **what the model may already know**: one sentence, in every fit note and plan, on what the model may know of the data from training | `model_may_already_know` | (the Use of AI statement) |
| **the fence**: what keeps hold-out data out of a look: the scratch folder, the reading of what goes in and out, the kernel's guard | fence (`tools/fence.py`); kernel fence: Landlock on Linux, Seatbelt on macOS | (not in a paper) |
| **hand-over**: what an ended exploration gives a confirming study: the request, a plan stub, the proposal of the hold-out data, the figures | hand-over (`explore.py hand-over`, `hand-over/`) | (not in a paper) |
| **proposal of the hold-out data**: the kind, exactly what, why, what would make it unfair, the test size, from metadata only | `tools/fresh_data.py propose`, `fresh-data.yaml` | **the choice of the later data**, made from metadata |
| **random hold-out**: drawn by the tool at the unblinding, so nobody chooses the members | random set aside | **a random sample withheld** |
| **metadata**: what may be read before registration because it cannot move the answer: dates, places, versions, counts, flags | metadata | **metadata** |
| **working data**: anything you or your group have already looked at | working data | **the data the method was developed on**, or what they are (the release of 21 January 2017) |
| **used up**: data once unblinded; working data for every later question | spent | **already analysed** |
| **promoted method**: a look made a method, its runs becoming simulation cases | `explore.py promote` | (not in a paper) |

## People, agents and how an act stands

| What a scientist reads | The factory's name, in the record and the commands | In a paper |
|---|---|---|
| **agent**: an AI agent; four are defined: coordinating, analysis, review, curating | agent (`factory/agents/`), `agent:<name>` in the log | **an AI agent** (the Use of AI statement) |
| **fit note**: the coordinating agent's advice at intake, with a plain verdict: Good fit for agents, Fits agents with you steering, Poor fit for agents; it blocks nothing | fit note: `sf.py fit`, `verdict: good-fit`, `fit-with-a-person-steering`, `poor-fit` | (not in a paper) |
| **approved by you**: for one scientist, an act that checks out | a standing of `verified` or `confirmed on this machine` | (not in a paper) |
| **how an act stands**: one of five, shown wherever the act is | **standing**: `practice`, `told the agent`, `merge found, people not verified`, `verified`, `confirmed on this machine` | (not in a paper) |
| **this machine's record of approvals**: chained by hash; the agent's sandbox may read it and never write it | the **acts ledger**: `acts/ledger.jsonl` | (not in a paper) |
| **the agent's sandbox**: the kernel's guard on the agent's whole session on your own machine | `factory/harnesses/local/sandboxed.py`; Landlock, Seatbelt | (not in a paper) |
| **the steers**: your answer to "is it worth testing?" and your acceptance of drafted pages; the agent records your words, and nothing is unblinded or signed on one | the steers; standing `told the agent` | (not in a paper) |
| **maintainer**: who reviews and merges changes to the methods and the definition | maintainer | (not in a paper) |
| **code owners**: the GitHub accounts a repository's `CODEOWNERS` file asks to review a change | code owners | (not in a paper) |

## The record

| What a scientist reads | The factory's name, in the record and the commands | In a paper |
|---|---|---|
| **study**: one question from request to signed-off finding or a recorded no; one folder | study (`studies/STUDY-*/`) | **the study** |
| **request**: what you ask, in your own words | `request.md`, `factory/templates/request.md` | (not in a paper; the question goes in the Introduction) |
| **analysis plan** | `analysis-plan.yaml` | **the preregistered analysis plan** (Supporting Information) |
| **study log**: only ever added to, each event chained to the one before by hash | `study-log.jsonl`, `exploration-log.jsonl` | (Open Research only: the log, by its head) |
| **log fingerprint**: an event's number and hash, posted outside the workspace; a person sees one only where it must be posted | `sf.py fingerprint`, `--anchor` | (Open Research only) |
| **record of what has been unblinded**: a later study of the same subject and window is exploratory | `studies/openings.jsonl` | (not in a paper) |
| **note**: something missing or wrong, raised with evidence; never deleted | note (`note.raised`, `note.resolved`) | (not in a paper) |
| **who did what**: each kind of work and who did it, from the logs | contribution statement (`sf.py contribution`) | **author contributions**; **the Use of AI statement** |
| **the result, on one screen**: a study's estimate with its interval, how it stands and the caveats that change the conclusion, the numbers from the output record; the top of a preliminary result too | the result page: `RESULT.md`, `sf.py result`, `result.written`; settings `outputs.result_page` | (not in a paper; its caveats feed the Discussion) |
| **notebook**, **paper draft**, **what was tried**: on request, outside the record; none changes the finding | `sf.py notebook` (`notebooks/`), `sf.py paper-draft` (`paper-drafts/`), `explore.py trail` | **sensitivity analyses, not preregistered**; the draft itself |
| **system trial**: a study of the factory itself, on a sealed blind case | system trial | (not in a paper) |

## Modes, the definition and measuring

| What a scientist reads | The factory's name, in the record and the commands | In a paper |
|---|---|---|
| **on your own machine**: no platform; you approve in a terminal of your own | local mode (`harness: local`, `route: local`) | (not in a paper) |
| **on GitHub**: each act is a pull request you approve | GitHub mode (`harness: github`); the agent's route, auto-merge, `request-check` | (not in a paper) |
| **settings check**: says what of the set-up is missing and where to fix it | `tools/doctor.py` | (not in a paper) |
| **definition**: the factory's own files; every change has a recorded prediction and what it did | `factory/`, `factory.yaml`, `change-log.jsonl`, `tools/check_factory.py` (the validator) | (Open Research: the version) |
| **procedure**, **stage**: ask, plan, test, register, unblind, review, sign off, learn, close | `procedure.stages`: ask, plan, test, lock, check once on fresh data, review, signature, learn, close | (not in a paper) |
| **skill**: a procedure an agent follows | `factory/skills/`, `factory/agents/*/skills/` | (not in a paper) |
| **factory pin**: where a study repository's factory came from | `factory-pin.yaml`, `tools/factory_update.py` | (not in a paper) |
| **scorecard**: the nine checks for one study | `sf.py scorecard`, `scorers/` | (not in a paper) |
| **overclaiming check**: suggests plainer wording for what claims more than the work shows; blocks only a claim beyond the output record | overclaiming check | (not in a paper; the words it flags have no place in one either) |
| **report**: what a workspace's studies and explorations did; it ranks nothing by findings supported | `tools/report.py` | (not in a paper) |
| **waiting on you**: everything that wants a person, or is stuck, with its next step | `tools/waiting.py`; the factory server's `briefing` | (not in a paper) |
| **hub**, **member**: a group's shared factory and its study repositories | `hub.yaml`, `tools/hub.py`, branch `factory-status` | (not in a paper) |
| **wiki**, **page**, **pitfall**, **queue of drafts**, **checker** | `openwiki/`, the Open Knowledge Format, `knowledge-queue/`, `factory/checkers.yaml` | (not in a paper) |
| **self-test**: a tool's test of itself | `selftest`, `--selftest` | (not in a paper) |
