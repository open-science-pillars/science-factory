# The words

The factory speaks one vocabulary, the scientist's (factory version 0.51.0). The word you read on a screen, in a request, a refusal, the status, the waiting list, the report and the hub's page, is the word in the command you type, the file it writes, the log kind and the field: a scientist who reads "request to register the plan" runs `sf.py request-registration`, and the tool writes `registration-request/`. Two older names stay in the record: an exploratory study's folder, ID and option say `exploration` (`explorations/`, `EXPLORATION-1`, `--exploration`), and the record's `definition_version` is the factory version. The left column gives each word, what it means, and where it stands in the commands and the record. The right column says what a paper says (factory version 0.50.0): a paper draft's prose uses those words, and `sf.py paper-draft` refuses the factory's words a journal does not use (`PAPER_WORDS` in `tools/common.py`), outside Open Research and the supplement. There the tool itself puts the plan's sentences into a paper's words (`IN_A_PAPER`, factory version 0.57.0: held-out as later, the working release as the earlier release, the unblinding as the first analysis of the later data), and only the table of identifiers keeps the record's own names.

One map holds every word, every old spelling it replaced and what the validator refuses: `tools/vocabulary.yaml`. Its words rule (`tools/check_words.py`, run by `tools/check_factory.py`) refuses an old name of a command, a log kind, a field or a file in every file it reads, your group's wiki and methods too, and an old word as English only in the files the factory ships: the tools, the factory, the agents, the skills, the docs, the examples and the workflows. Your group's own pages, methods and docs are yours to write in your field's English. What a word used to be is in that map, in the change log's earlier records and in git history.

## The study and its acts

| The one word | In a paper |
|---|---|
| **registration**, **register the plan**: people approve the plan, its code and the held-out data together, before any of it is seen. `sf.py request-registration` writes the request; the person runs `sf.py register` (local mode), or approves the pull request on GitHub; `registration.recorded`, `registration-request/` | **preregistered**, **preregistration**: the plan, its code and the data, on a date, where the approval is public and time-stamped (standing `approved and checked`, or a deposit the authors name); otherwise **fixed and checksummed before the later data were read**, and not deposited where a reader can check |
| **request to register the plan**, **request to sign off**, **request to retry a failed unblinding**: an evidence summary in plain words, and a manifest of checksums (`sf.py request-registration`, `request-sign-off`, `request-retry`; `EVIDENCE.md` and `manifest.json`) | (not in a paper) |
| **held-out data**: data nobody working on the question has looked at, kept to check the idea. In a plan `data.held_out`; in an exploratory study `held_out` (and its proposal, `held_out_data`) and `held-out-data.json`; proposed by `tools/held_out.py` | **the later data**, **out-of-sample data**, or what they are (the release of 1 November 2026) |
| **unblinding**: the first look at the held-out data, the one run of the registered analysis on it (`sf.py unblind`, `unblinding.started`, `unblinding.finished`) | **analysed for the first time**; **analysed once** |
| **retry** of a failed unblinding: a fetch that failed and read nothing, tried once more on the record (`sf.py request-retry`, then `sf.py retry-unblinding` in local mode or the merged pull request; `retry.recorded`) | (not in a paper; Open Research, if it happened) |
| **sign-off**: the decision of the responsible scientist on the finding, to sign it off or not (`sf.py request-sign-off`, then `sf.py sign-off` in local mode or the merged pull request; `sign-off.recorded`, `sign-off-request/`) | (not in a paper) |
| **responsible scientist**: the scientist who signs off (`responsible_scientists` in `hub.yaml`) | (not in a paper; perhaps the corresponding author) |
| **scientist**: who asks, approves the plan and the held-out data at registration, and receives the result first | **the authors** |
| **Approve**, **Sign off**, **Ask for changes**, **Not now**: the answers of a request in local mode (**Go on** in the report of what came out of an unblinding, where nothing is approved); `--recommend merge`, `change`, `close` | (not in a paper) |
| **summary**: the top of a request: what you are deciding, what the agent recommends and why (its view, never the decision), what each answer leads to, what being wrong would cost (`common.layered_summary`) | (not in a paper) |
| **unblindings allowed**: one (`unblindings_allowed`) | **analysed once** |
| **inconclusive**: a result, and final for that data | **inconclusive** |
| **refuted**: a difference that matters is ruled out | **ruled out** at the smallest effect size of interest |
| **estimate registered in advance**: the estimate and its interval, fixed before the unblinding, with no verdict (`study_kind: estimate`; outcome `estimated`) | **a preregistered estimate** with its interval, and no decision rule |

## Simulation and the rule

| The one word | In a paper |
|---|---|
| **simulation study** (power analysis): synthetic data with the truth put in, including cases where the idea is false (`sf.py test simulation-study`, its output record) | **a simulation study**, **Monte Carlo simulations** with the true value known |
| **power**: how often the rule rules out the idea when it is false; reported as "power 0.04 (needs 0.80)" (`power_to_refute_when_false`) | **power** |
| **false-positive rate** (type I error): how often the rule supports the idea when the truth sits at the difference that matters (`false_confirm_at_edge_max`) | **false-positive rate** |
| **false-negative rate**: how often the rule rules out the idea when the truth sits at the difference that matters (`false_refute_at_edge_max`) | **false-negative rate** at the boundary |
| **interval coverage**: how often the interval covers the value put in (`coverage_when_true`) | **coverage** |
| **the factory's usual values**: false-positive and false-negative rates at most 0.05, power at least 0.80, coverage at least 0.90 (`USUAL_CRITERIA`); a group, a study or you may make them stricter, never looser, and each is then named by whose it is (**your group's value**; [the settings](SETTINGS.md)) | **conventional thresholds** |
| **criterion**: a threshold on one of those rates, fixed when the simulation study first runs, with the simulated cases it is computed over; changed afterwards only as a recorded change, shown beside the usual value (`criteria`, `sf.py criteria-change`, `criteria.changed`) | **a criterion fixed before the simulations** |
| **seed**: drawn once at the first simulation run and given to every run, so a rerun gives the same rates (`seed.drawn`, `{seed}`) | **the random seed**, in Open Research and the Supporting Information only |
| **hard case**: a simulated case where something else is also going on | **a scenario** (a warm end, a step) |
| **the edge**: a simulated case with the truth put in exactly at the difference that matters, where a rule is most likely to be wrong either way | **the boundary case**, at the smallest effect size of interest |
| **dry run**: a run of what the unblinding depends on, on working data, before registration (`sf.py dry-run`, `dry_runs` in a plan) | (not in a paper; Open Research, if anywhere) |
| **decision rule**: what supports the idea, what rules it out; anything else is inconclusive (`rules`, `supported_if`, `refuted_if`) | **decision rule** |
| **the difference that matters**: the smallest difference that would change what you do (`difference_that_matters`) | **the smallest effect size of interest** (never "the smallest change of interest", in the text or a figure's label) |
| **interval allowing for autocorrelation (AR(1))** | **an interval corrected for autocorrelation (AR(1))** |
| **ordinary least squares** | **ordinary least squares** |
| **output record** (provenance): what a run writes, with its code and inputs by checksum and every number it produced (`output_record` in a plan, `output_record_sha` in the log, `output-records/`) | **the archived output** (Open Research, by checksum) |
| **headline**: the estimate and its interval in the plan's units, before the verdict (`headline` in a plan, `estimate` in a preliminary result) | **the estimate** and its interval |

## Exploratory and confirmatory studies

| The one word | In a paper |
|---|---|
| **exploratory study**: looking at data to find out what is there; it ends in a preliminary result, a note, a method or a stop (`tools/explore.py`; its folder in `explorations/`, its log `exploration-log.jsonl`) | **exploratory analysis** |
| **confirmatory study**: testing one claim, stated in advance, once, on held-out data (`tools/sf.py`, `studies/`) | **confirmatory analysis** |
| **preliminary result**: what an exploratory study found that seems true and is worth testing; never a finding (`explore.py preliminary-result`, `preliminary-result.md`, `preliminary-result.json`, `preliminary-result.recorded`) | **an exploratory result** |
| **decision**, your decision on whether it is worth testing: your answer to "is it worth testing?" on a reviewed preliminary result, told to the agent; no agent chooses it. The answers: worth testing, try something else first, not worth testing, needs an expert (`worth-testing`, `try-something-else`, `not-worth-testing`, `needs-an-expert`; `decision.recorded`) | (not in a paper; the motivation goes in the Introduction) |
| **not worth testing, noted**: how an exploratory study ends when you say its preliminary result is not worth testing; not a failure (`preliminary-result-noted`) | (not in a paper) |
| **finding**: the signed-off result of a confirmatory study, and nothing else (`finding/`, `finding.attached`) | **the result** |
| **the wall**: exploratory and confirmatory data kept apart: data used to explore is never used to confirm what the exploring found | **data used to develop the method were not used to test it** |
| **analysis**: one script or notebook run through the exploring tool, logged with its inputs and output, IDs A-001 and on (`explore.py run`, `analysis.run`) | **an exploratory analysis** (Supporting Information) |
| **analyst**: the agent that asks the four questions, explores, plans, builds the method and writes the finding (`factory/agents/analyst/`, `agent:analyst`) | **an AI agent** (the Use of AI statement) |
| **choice**: a decision recorded with its alternatives and what it rests on | **an analysis choice** |
| **early answer**: what you tell the agent before any choice is written down, such as the difference that matters, recorded in your words (`told-the-agent --about early-answer`, `EARLY-001`) | (not in a paper; the difference that matters goes in the Methods) |
| **dead end**: an analysis that was refused or failed; the trail lists it, and nothing rests on it | (not in a paper) |
| **judgement call**: a method choice that decides the answer, put to you in plain words with its options and their effect (`explore.py ask-the-scientist`) | **an analysis choice** made by the authors |
| **major** and **minor** points: the two kinds of point a review raises; only a major one sends a preliminary result back, and you can end the rounds (`major`, `minor`) | (not in a paper; a referee's major and minor points) |
| **what is published**: the literature that bears on the question, cited with links; never from memory (`published`) | **the literature**, cited |
| **rival**: an explanation still in play that the plan names before the held-out data is read, with the range it predicts for a registered estimate, or kept as words; after the unblinding, ruled out by this record at the interval's level, or still standing (`rivals`) | **a competing explanation**, ruled out by these data at the interval's level, or not |
| **forecast**, **issue**, **scoring date**, **hindcast**: a plan of `design: forecast`; registering it is the forecast's issue, which binds the forecast file; its unblinding is the scoring, refused before the scoring date (`design_parts.scoring_date`, a day in UTC); a window already begun at the registration is a hindcast, refused there and tested as a later period | **the forecast, issued on** (the day of its registration) **and scored on** (the day of its unblinding); **a hindcast**; of one prediction, never **skill** |
| **what the model may already know**: one sentence, in every fit note and plan, on what the model may know of the data from training (`model_may_already_know`) | (the Use of AI statement) |
| **sandbox**: where an analysis or a plan's step runs: a scratch folder, an environment the tool builds, and the kernel's guard (Landlock on Linux, Seatbelt on macOS) (`tools/sandbox.py`) | (not in a paper) |
| **hold-out guard**: what keeps held-out data out of an analysis: the reading of what goes in and comes out for held-out names and dates, Parquet read by the tool first, files named by checksum | (not in a paper) |
| **hand-over**: what an ended exploratory study gives a confirmatory study: the request, a plan stub, the proposal of the held-out data, the figures (`explore.py hand-over`, `hand-over/`) | (not in a paper) |
| **proposal of the held-out data**: the kind, exactly what, why, what would make it unfair, the test size, from metadata only (`tools/held_out.py propose`, `held-out-data.yaml`, `held-out-proposals.jsonl`) | **the choice of the later data**, made from metadata |
| **random hold-out**: drawn by the tool at the unblinding, so nobody chooses the members | **a random sample withheld** |
| **metadata**: what may be read before registration because it cannot move the answer: dates, places, versions, counts, flags | **metadata** |
| **working data**: anything you or your group have already looked at | **the data the method was developed on**, or what they are (the release of 21 January 2017) |
| **already analysed**: data once unblinded; working data for every later question | **already analysed** |
| **used up**: held-out data once its unblinding has run: already analysed, so it can test nothing again ("nothing is used up" means none of it was analysed) | **already analysed** |
| **promoted method**: an analysis made a method, its runs becoming simulation cases (`explore.py promote`) | (not in a paper) |

## People, agents and how an act stands

| The one word | In a paper |
|---|---|
| **agent**: an AI agent; five are defined: coordinating, analyst, review, curating and writer (`factory/agents/`, `agent:<name>` in the log) | **an AI agent** (the Use of AI statement) |
| **fit note**: the coordinating agent's advice at intake, with a plain verdict: Good fit for agents, Fits agents with you steering, Poor fit for agents; it blocks nothing (`sf.py fit`, `verdict: good-fit`, `fit-with-a-person-steering`, `poor-fit`) | (not in a paper) |
| **approved by you**: for one scientist, an act that checks out (standing `approved and checked`, or `approved on this machine`) | (not in a paper) |
| **standing**: how an act stands, one of five, shown wherever the act is: `practice`; `told the agent`; `approved on GitHub, not checked`; `approved and checked`; `approved on this machine` | (not in a paper) |
| **this machine's record of approvals**: chained by hash; the agent's sandbox may read it and never write it (the acts ledger, `acts/ledger.jsonl`) | (not in a paper) |
| **the agent's sandbox**: the kernel's guard on the agent's whole session on your own machine (`factory/harnesses/local/sandboxed.py`; Landlock, Seatbelt) | (not in a paper) |
| **what you tell the agent**: your decision on whether a preliminary result is worth testing, and your acceptance of drafted pages; the agent records your words, and nothing is unblinded or signed on one (standing `told the agent`) | (not in a paper) |
| **maintainer**: who reviews and merges changes to the methods and the factory | (not in a paper) |
| **code owners**: the GitHub accounts a repository's `CODEOWNERS` file asks to review a change | (not in a paper) |

## The record

| The one word | In a paper |
|---|---|
| **study**: one question from request to signed-off finding or a recorded no; one folder (`studies/STUDY-*/`) | **the study** |
| **request**: what you ask, in your own words (`request.md`, `factory/templates/request.md`) | (not in a paper; the question goes in the Introduction) |
| **analysis plan** (`analysis-plan.yaml`) | **the preregistered analysis plan** (Supporting Information) |
| **study log**: only ever added to, each event chained to the one before by hash (`study-log.jsonl`, `exploration-log.jsonl`) | (Open Research only: the log, by its head) |
| **log fingerprint**: an event's number and hash, posted outside the workspace; a person sees one only where it must be posted (`sf.py fingerprint`, `--anchor`) | (Open Research only) |
| **record of unblindings**: what has been unblinded; a later study of the same subject and window is exploratory (`studies/unblindings.jsonl`) | (not in a paper) |
| **note**: something missing or wrong, raised with evidence; never deleted (`note.raised`, `note.resolved`) | (not in a paper) |
| **who did what**: each kind of work and who did it, from the logs (`sf.py contribution`) | **author contributions**; **the Use of AI statement** |
| **result page**: the result on one screen: a study's estimate with its interval, how it stands and the caveats that change the conclusion, the numbers from the output record; the top of a preliminary result too (`RESULT.md`, `sf.py result`, `result.written`; settings `outputs.result_page`) | (not in a paper; its caveats feed the Discussion) |
| **notebook**, **paper draft**, **what was tried**: on request, outside the record; none changes the finding (`sf.py notebook`, `notebooks/`; `sf.py paper-draft`, `paper-drafts/`; `explore.py trail`) | **sensitivity analyses, not preregistered**; the draft itself |
| **system trial**: a study of the factory itself, on a sealed blind case | (not in a paper) |

## The library

| The one word | In a paper |
|---|---|
| **library**: the works a study stands on, kept with their source, passages and roles; every work enters through `sf.py library add`, and a plan's `published` and a paper draft's citations name its entries ([the library](LIBRARY.md); `tools/parts/sf/library.py`) | **the references**, **the literature** |
| **your library**: yours, on your machine, with the full texts (`~/.science-factory/library/`, `library.yaml`, `texts/`) | (not in a paper) |
| **the study's library**: the works one study uses, metadata and short located passages only (`studies/STUDY-n/library.yaml`) | **the references** |
| **entry**: one work in a library, its id also its citation key (`foster2011`) | **a reference**, cited by author and year |
| **origin**: found by the agent (with the scientist's confirmation beside it, `origin.confirmed`, when they confirmed a list it found), added by the scientist, or seeded from the scientist's own work (`origin.kind`: `found`, `added`, `seeded`) | (not in a paper) |
| **passage**: the words relied on, short, with where they are (a page or a section) and their checksum (`passages`, `--passage`, `--passage-at`, `sf.py library passage`) | **a quotation**, or what the work shows, cited |
| **role**: where a work goes in the paper and what must be said of it, one of six: **method**, **data**, **comparison**, **context**, **contradicts**, **background** ([the six roles](LIBRARY.md#the-six-roles); `role.is`, `proposed`, `confirmed`, `sf.py library role`) | (not in a paper; the role is where the citation sits) |
| **relied on**: a work of role method, data or comparison; it must appear in the paper | (it is cited where its role puts it) |
| **retraction status**: not retracted, retracted or not checked, with the date checked; a retracted work is refused (`retraction`, `sf.py library check`) | (not in a paper; a retracted work is not cited) |
| **seeding**, **your own work**: one of your works (published or not) put into your library, marked as yours, its full text kept there ([seeding with your own work](LIBRARY.md#seeding-with-your-own-work); `sf.py library seed`, `own`) | **our earlier work**, cited as any other |
| **candidate**: a claim, a method or a dataset read from your own work, linked to its passage, unused until you confirm it, told to the agent, and taken back the same way (`candidates`, `claim-1`, `dataset-1`, `method-1`; `sf.py library candidate`, `library confirm`, `--withdraw`) | (not in a paper) |
| **already analysed**: working data a work of yours used (its product, version, period and region), on the record the held-out tool reads; held-out data may not overlap it (`working-data.already-analysed`, `studies/held-out-proposals.jsonl`) | **the data used in our earlier study** |
| **your own claim**: a confirmed claim of your own work that a question starts from; the request, the result page, the requests and the reviews say so (`--from-own-claim`, `own_claim`) | **the result of our earlier study** |
| **confirmation bias**: the risk of reading a test of your own claim too kindly; a review or a referee's report of such work must speak to it | **confirmation bias** |

## The writer and the paper

| The one word | In a paper |
|---|---|
| **writer**: the agent that drafts the paper after the finding, outside the record, from the analyst's hand-off; it never edits the finding ([the writer](WRITER.md); `factory/agents/writer/`, `agent:writer`) | **an AI agent** (the Use of AI statement) |
| **the analyst's hand-off**: the fact sheet, the figures with their output records, the decisions and judgement calls in your words, and the study's library with its roles (`facts.yaml`, `decisions_and_judgement_calls`) | (not in a paper) |
| **manuscript log**: the writer's steps and every version of the draft, chained by hash (`paper-drafts/STUDY-n/manuscript-log.jsonl`, `sf.py manuscript check-log`) | (not in a paper; the Use of AI statement is computed from it) |
| **finding the literature**: the works a paper of its genre cites, searched for, read and proposed by the writer, each with its **kind** (data, prior, method, review, out-of-sample), a role, the address read, **how much was read** (full text, abstract, excerpt, the dataset's page; `found.read`) and its passages, and confirmed by you ([finding the literature](LIBRARY.md#finding-the-literature); `sf.py library find`, `found`, `literature.found`) | (not in a paper; the references are its result) |
| **data citation**: a work with role data that names a product the study used, with its DOI or link; a draft is refused without one for each product the study used, which you can state or correct (`--product`, `products_used`, `library find --products`) | **a data citation**, in Data and in Open Research |
| **notes for the authors**: the evidence the record holds for the Introduction and the Discussion, the flags of the literature and the works whose retraction could not be asked; beside the draft, never in it (`notes-for-the-authors.md`) | (not in a paper) |
| **placing the literature**: a role and **what it concludes** (one line from a passage, its direction) proposed for every work of the study's library, confirmed by you in one pass with its passages (`sf.py manuscript place`, `concludes`, `literature.proposed`, `literature.confirmed`) | (not in a paper; the role is where the citation sits) |
| **figure plan**: three or four figures, each a one-sentence **message** and the output records it is drawn from; approved by you (`figure-plan.yaml`, `sf.py manuscript figures`, `figures.planned`, `figures.approved`) | **the figures** |
| **waits on an analysis**: a figure that needs a number no output record holds; the plan says what analysis would produce it (`needs_analysis`) | (not in a paper) |
| **genre**: the usual figures, sections and lengths of a kind of paper, such as `trend-detection-letter` (setting `outputs.paper_draft.genre`) | **a letter** |
| **origin** of a part of the draft (the title, a paragraph, a key point, a list item, a caption): **drafted from facts**, **drafted from readings** (a paragraph of the Introduction or the Discussion the writer drafted from its reading notes, a draft for you to rewrite), **edited by you from a draft**, **written by you**; of a sentence that credits a work, **from a work** (`origins`, `provenance.md`, `sf.py manuscript revise`; `sf.py manuscript stands` records your word that a drafted section stands) | **the Use of AI statement**, computed from them |
| **citation check**: each sentence that credits a work, read against the passage it relies on (`sf.py manuscript check-citations`, `citations.checked`) | (not in a paper) |
| **reading the works**: each work that carries a claim read in an open full text, with pointed questions, before it is placed, one reader for each work in a context of its own; then **how the published results divide**, written from the notes alone (the skill `read-the-works`, the routine `read-the-works`, `reading-notes/`, `how-the-results-divide.yaml`, `reading-notes.md`, `readings`; your word on them, `sf.py manuscript readings`) | (not in a paper; the Use of AI statement counts how much was read and what was held) |
| **reading note**: one work's reading, typed: what it concludes and its second half, each number with what it is a number of, at most two quotations, how the paper may and may not use it, and its **evidence header**: what text was **held** (a text saved in your library, or a page read through a fetch tool, which hands it to another model), what was **searched** across it and how, and which passages were **seen** | (not in a paper) |
| **routine**: a small file of the factory (`factory/routines/`) of the steps agents take between two of your acts: steps in order, one of which runs once for each item of a list, a last one that may be your word, and its **bounds** (how many items, how many at once, and that on a failure the run waits for you); no guards, loops, votes or deeper levels. The tool holds a **run** of it in a journal beside the draft (`sf.py routine start`, `next`, `done`, `status`; `routine-<name>.jsonl`); a step's output is **accepted** or **refused** against its **contract**, and an item refused twice is **failed** and waits for you. A routine records no word of yours and never says what stage a study is in. Not "machine", which in these pages is the computer | (not in a paper) |
| **referee's report**: the review agent's reading of the draft in a fresh context, its flags, its **table of works** with a **mark** for each (confirmed, exists but miscited, could not verify, not found, not checked) and what it recomputed (`sf.py referee`, `referee-report.md`, `refereed`) | (not in a paper; a referee's report) |
| **response to the referee**: the writer's answer, finding by finding, answered, partly, not, or not needed (the referee mistaken), beside the draft (the skill `answer-the-referee`, `response-to-referee.md`, `sf.py manuscript respond`, `responded`) | **the response to the reviewers** |
| **the web**: WebSearch and WebFetch, given to a role whose file says `web: true` (the writer and the review roles) | (not in a paper) |

## Modes, the factory and measuring

| The one word | In a paper |
|---|---|
| **on your own machine** (local mode): no platform; you approve in a terminal of your own (`harness: local`, `route: local`) | (not in a paper) |
| **on GitHub**: each act is a pull request you approve (`harness: github`; the agent's route, auto-merge, `request-check`) | (not in a paper) |
| **settings check**: says what of the set-up is missing and where to fix it (`tools/doctor.py`) | (not in a paper) |
| **settings**, **layer**: what a study, a group or you set, in layers, highest first: the floors, the group, the command line, the study for you alone, the study, you ([the settings](SETTINGS.md); `tools/settings.py`, `sf.py settings`, `--set`, `factory/settings.yaml`, `factory/settings.local.yaml`, `group-settings.yaml`, `~/.science-factory/settings.yaml`) | (not in a paper) |
| **floor**: a rule of the factory's own that no setting moves; a stricter value counts, a looser one is refused | (not in a paper) |
| **fixed by the group**: a key the group sets for every layer below it (`fixed` in the group's settings) | (not in a paper) |
| **frozen at the registration**: a setting that touches the science (the usual criteria, the method's settings), written into the record with its layer when the plan is registered (`settings` in `registration.recorded`) | (Open Research: the method's settings, the thresholds) |
| **factory version**: the factory's own files, at a version; every change has a recorded prediction and what it did (`factory/`, `factory.yaml`, `change-log.jsonl`, the validator `tools/check_factory.py`; `definition_version` in the record) | (Open Research: the version) |
| **stage**: ask, plan, test, register, unblind, review, sign off, learn, close (`procedure.stages`; the stage ids `register`, `unblind` and `sign-off` match the commands) | (not in a paper) |
| **skill**: a procedure an agent follows (`factory/skills/`, `factory/agents/*/skills/`) | (not in a paper) |
| **factory pin**: where a study repository's factory came from (`factory-pin.yaml`, `tools/factory_update.py`) | (not in a paper) |
| **scorecard**: the nine checks for one study (`sf.py scorecard`, `scorers/`) | (not in a paper) |
| **overclaiming check**: suggests plainer wording for what claims more than the work shows; blocks only a claim beyond the output record | (not in a paper; the words it flags have no place in one either) |
| **report**: what a workspace's studies and exploratory studies did; it ranks nothing by findings supported (`tools/report.py`) | (not in a paper) |
| **waiting on you**: everything that wants a person, or is stuck, with its next step (`tools/waiting.py`; the factory server's `briefing`) | (not in a paper) |
| **hub**, **member**: a group's shared factory and its study repositories (`hub.yaml`, `tools/hub.py`, branch `factory-status`) | (not in a paper) |
| **wiki**, **page**, **pitfall**, **queue of drafts**, **checker** (`openwiki/`, the Open Knowledge Format, `knowledge-queue/`, `factory/checkers.yaml`) | (not in a paper) |
| **self-test**: a tool's test of itself (`selftest`, `--selftest`) | (not in a paper) |
