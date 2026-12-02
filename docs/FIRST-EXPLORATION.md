# The first exploratory study: a reference for agents and maintainers

*A reference for agents and maintainers: the commands an agent runs, and what each prints. A scientist reads [FOR-SCIENTISTS.md](FOR-SCIENTISTS.md) instead. It uses the factory's names, as the commands and the record do; [the words](WORDS.md) give the scientist's word for each. Nothing here differs between local mode and GitHub: an exploratory study makes no act that opens or signs, and the person's one step, the decision, is told to the agent.*

An exploratory study by hand, in about ten minutes, on the synthetic record shipped here (`examples/stand-alone/record-2024.json`: two sensors on one river, one year). An agent runs the same commands under its own name, following `factory/agents/analyst/skills/`; [HOW-IT-WORKS.md](HOW-IT-WORKS.md) says why. Three actors take part, since whoever explores may not name the reviewer, hand over or review: you, and the coordinating and review agents (or colleagues).

## 1. A folder, the data, and your request

Run everything from the top of a clone. uv refuses a setting of its own that is set and empty (`UV_NATIVE_TLS=`), and the tools refuse a uv setting or file that would choose their packages ([CREATE-A-FACTORY.md](CREATE-A-FACTORY.md), step 3).

```
W=$(mktemp -d)
mkdir -p $W/data $W/explorations $W/studies
cp examples/stand-alone/record-2024.json $W/data/
printf '# Request\n\nHow closely does the second sensor follow the reference, and where does it not? Only 2024 has been looked at.\n' > $W/request.md
X=$W/explorations/EXPLORATION-1
ME=human:YOUR-ID
COORDINATOR=agent:coordinating
REVIEWER=agent:review
M=THE-MODEL
```

Put your id in `ME` and the agents' model in `M` (an agent's event without one is refused). Colleagues may stand in for the two agents under their own `human:` ids.

## 2. Read what is known

```
uv run tools/knowledge.py about --question "How closely does the second sensor follow the reference?" --wiki openwiki
```

Read the pages it lists first. Here all are drafts, signed by nobody.

## 3. Propose the held-out data, and hold it out

Before you look, choose the data that will check what you find, from a description of it, never the data:

```
uv run tools/held_out.py propose --metadata examples/stand-alone/stac/collection.json \
  --kind later-period --from 2025-01-01 --until 2025-12-31 \
  --what "the whole of 2025, both sensors" \
  --why "only 2024 has been looked at, and the same two sensors keep running" \
  --unfair "a change of either sensor or its processing at the new year" \
  --by $ME --out $X/held-out-data.yaml --studies $W/studies
```

The description is a STAC Collection with one Item for each month, metadata only: each 2024 Item names the record's file by checksum, and 2025 has no file yet. The tool reads STAC and nothing else; `uv run tools/held_out.py describe --csv <file> --date-column <dates> --stac <a new folder>` writes one for data of your own (the skill `propose-held-out-data` says more). It prints the proposal in words, with the test size the metadata allows (12 items, 52 observations). Start, holding out exactly that; the start takes the window, the subject and the reason from the proposal, and nothing else names what is held out:

```
uv run tools/explore.py start --exploration $X --id EXPLORATION-1 --by $ME \
  --question "How closely does the second sensor follow the reference?" \
  --request $W/request.md --held-out-data $X/held-out-data.yaml \
  --boundary-from openwiki/the-two-sensor-record.md \
  --working "the 2024 record" --working-window 2024-01-01:2024-12-31 \
  --working-data $W/data
```

From here on the tool refuses an analysis that names 2025. Before the start the coordinator wrote `intake/fit.yaml` (in local mode nothing new can be made at the top of the clone inside the agent's sandbox, so the intake files go in `intake/`, which the launcher makes) from `factory/agents/coordinating/skills/note-the-fit/fit-template.yaml`: a verdict (`good-fit`, `fit-with-a-person-steering`, `poor-fit`) and what the work needs from a person. It is advice, blocks nothing, and is recorded before the first analysis:

```
uv run tools/explore.py fit --exploration $X --by $COORDINATOR --model "$M" --file intake/fit.yaml
```

## 4. Record what you read

```
uv run tools/explore.py known --exploration $X --by $ME --wiki openwiki
uv run tools/explore.py read --exploration $X --by $ME \
  --concept compare-changes-not-levels.md --takes "fit with an intercept: the mounting offset is not surveyed"
```

The first analysis is refused until a page is recorded as read, unless `known` listed none; add `--depth skimmed` for one only skimmed.

## 5. Analysis, as often as you like

Each analysis is a script run through the tool, with a reason:

```
uv run tools/explore.py run --exploration $X --by $ME --why "the gain of the second sensor on the reference" \
  -- uv run $PWD/examples/stand-alone/analyses/gain.py $W/data/record-2024.json
uv run tools/explore.py run --exploration $X --by $ME --why "the same, without the degraded readings" \
  -- uv run $PWD/examples/stand-alone/analyses/gain.py $W/data/record-2024.json --exclude-flag-at-or-above 2
```

Each prints the gain and is logged by checksum. An analysis sees only itself and the files its command names; your own scripts go in `$X/analyses/`.

An analysis given Parquet working data gets a copy the tool writes from the file's declared columns, after the sandbox has read every row for dates; no held-out data or undated gets in ([WHAT-IS-ENFORCED.md](WHAT-IS-ENFORCED.md), row 1.36). An analysis may use DuckDB on it. Inside the sandbox DuckDB loads or installs no extension and reads no file outside the analysis's folder, so give it the path as the analysis sees it (`examples/stand-alone/analyses/duck_slope.py` in full):

```
import duckdb, os, sys
con = duckdb.connect()
print(con.execute(f"SELECT regr_slope(stage, epoch(day) / 86400) FROM read_parquet('{os.path.abspath(sys.argv[1])}')").fetchone())
```

## Working in a notebook

A marimo notebook (a plain `.py` file whose `# /// script` header names marimo) is an analysis like any script, run top to bottom in the order its cells depend on each other: `explore.py run ... -- uv run analyses/NOTEBOOK.py FILE`. Only what it prints is the analysis's output, so print each number you will quote. `--export html` keeps its page as a figure, which the decision question and the registration request link; marimo runs an export's cells in a child process, where DuckDB cannot start inside the sandbox, and the page draws itself with marimo's frontend from the web, so it shows nothing offline. The stand-alone example runs one, `examples/stand-alone/analyses/gauge_nb.py`, on Parquet. A Jupyter notebook becomes an analysis after `marimo convert`, with its imports added to the header.

## 6. Record the choice you made

```
uv run tools/explore.py choice --exploration $X --by $ME --choice "leave out readings flagged 2 or above" \
  --alternative "keep every reading" --rests-on "the wiki page on flagged readings" --analysis A-002
```

The tool notes it was written after two analyses, and the preliminary result says so. When you can, record a choice before the analysis it governs.

## 7. Write up the preliminary result, and have it reviewed

The coordinator names the reviewer first; the preliminary result is refused until then:

```
uv run tools/explore.py reviewer --exploration $X --by $COORDINATOR --model "$M" --reviewer $REVIEWER
```

The choice would change the answer, so it is the scientist's call, put to them before the preliminary result is recorded: the coordinator writes it in plain words, with each option and what it does to the answer, and records their answer as they said it (the preliminary result is refused until then):

```
cat > call.yaml <<'CALL'
choices: [CHOICE-001]
question: "Should the readings flagged 2 or above be left out of the gain?"
why_it_decides: "the gain moves when the degraded readings are kept, as A-001 against A-002 shows"
options:
  - {option: "leave them out", effect_on_the_answer: "the gain is the one A-002 printed"}
  - {option: "keep every reading", effect_on_the_answer: "the gain is the one A-001 printed, further from one"}
CALL
uv run tools/explore.py ask-the-scientist --exploration $X --by $COORDINATOR --model "$M" --file call.yaml
uv run tools/explore.py told-the-agent --exploration $X --by $COORDINATOR --model "$M" --about judgement-call --call CALL-001 \
  --told-by "YOUR NAME" --in-words "Leave them out; that flag means the sensor was fouled."
```

An answer you give before any choice is written down, such as the difference that would matter, is recorded the same way with the question as it was put: `--about early-answer --question "What difference would matter to you?"` in place of `--about judgement-call --call CALL-001`.

Write the preliminary result from `factory/agents/analyst/skills/write-up-a-preliminary-result/preliminary-result-template.yaml`, quoting numbers exactly as the analyses printed them. It leads with the estimate and its interval (`estimate`); this analysis prints no interval, so the preliminary result says so:

```
cat > $X/preliminary-result.yaml <<'PRELIMINARY-RESULT'
estimate: {none: "the analysis fits the gain by least squares and prints no interval for it"}
published: {no_search: "no web search was to hand in this session, so no published work was read"}
summary:
  seems_true: "Over 2024 the second sensor looks to follow the reference with a gain of 1.0281, degraded readings left out."
  how_strong: "Two analyses of one year of one pair of sensors; the flag screen was chosen after the first."
  cannot_settle: "Whether the gain holds in 2025, which was held out, or for another pair of sensors."
what_seems_true: >
  Over 2024 the second sensor looks to follow the reference with a gain of 1.0281
  once the readings flagged 2 or above are left out (50 of 52 readings kept).
how_it_was_found: >
  A least-squares line with an intercept, first on every reading, then without the degraded ones.
evidence: [A-001, A-002]
choices_that_would_change_it:
  - {choice: CHOICE-001, how: "keeping every reading moves the gain; A-001 shows it"}
choices_that_would_not: []
pitfalls:
  - "levels are not comparable, only changes: the wiki page on comparing changes"
proposed_plan:
  question: "In 2025, is the gain of the second sensor on the reference within five percent of one?"
  quantity_estimated: "the gain, by least squares with an intercept, after the flag screen"
  difference_that_matters: "nobody has stated one; five percent is proposed here, for the scientist to decide"
  rule_sketch: "supported if the interval lies inside 0.95 to 1.05, refuted if it lies outside; anything else is inconclusive"
  hard_cases: "degraded readings at low stage; an offset step inside the year"
  what_this_could_not_show: "anything about another pair of sensors"
PRELIMINARY RESULT
uv run tools/explore.py preliminary-result --exploration $X --by $ME --model "$M" --file $X/preliminary-result.yaml
```

A preliminary result quoting a number no analysis printed is refused. The tool writes `preliminary-result.md`: its first line says it is a preliminary result, not a finding, and on top sits one phone screen for whoever says whether it is worth testing (the estimate, how it stands, the summary, then what it cannot settle and the choices that would change it as caveats), refused when it is longer than the scientist's settings allow. `uv run tools/explore.py trail --exploration $X` prints, from the log only, a table of what was tried at a terminal (JSON to an agent): analyses, figures, choices, the judgement calls with your answers, early answers, notes and dead ends. The reviewer reads the preliminary result, the log and the analyses, writes the holes, and records a verdict on the preliminary result as it stands:

```
SHA=$(uv run tools/explore.py status --exploration $X | uv run python -c "import json,sys; print(json.load(sys.stdin)['preliminary_result_json_sha256'])")
mkdir -p $X/review
printf '# Review\n\nChecked every number against A-001 and A-002.\n\n```points\n- major: one year only, so the gain may not hold in another\n- minor points: say the choice was written down after the analyses\n```\n' > $X/review/review.md
uv run tools/explore.py review --exploration $X --by $REVIEWER --model "$M" --verdict holes-found --file $X/review/review.md --read-preliminary-result $SHA
```

The review sorts its points: one that changes the conclusion sends the preliminary result back (status says `revise-or-end`), and a minor point is taken without a new version (`explore.py correct ... --minor REVIEW-001:2`). Answer each point by looking again and revising, or by writing it in as a limit; a revised preliminary result is reviewed again. When the scientist says the rounds have gone on long enough, the coordinator records it in their words, and the preliminary result goes to the decision with the open points shown:

```
uv run tools/explore.py told-the-agent --exploration $X --by $COORDINATOR --model "$M" --about end-reviews --told-by "YOUR NAME" \
  --in-words "One year is what we have; I will weigh that myself." --read-preliminary-result $SHA
```

## 8. The decision: is it worth testing?

A reviewed preliminary result is often right and unremarkable, so a person who knows the field says whether it is worth testing. It steers the work and uses up nothing: the person tells the agent. The coordinator writes the question from `factory/agents/analyst/skills/write-up-a-preliminary-result/decision-question.yaml`, the person reads the preliminary result and its figures and answers in plain words, and the coordinator records it as they said it, with the name they gave:

```
uv run tools/explore.py ask-decision --exploration $X --by $COORDINATOR --model "$M" --file question.yaml --read-preliminary-result $SHA
uv run tools/explore.py told-the-agent --exploration $X --by $COORDINATOR --model "$M" --told-by "YOUR NAME" --answer worth-testing \
  --in-words "Yes, that is worth a proper test on next year's data." --read-preliminary-result $SHA
```

Its standing is `told the agent`: exactly that, checked by nothing. It starts the confirmatory study's plan; that study's registration is still the person's own act (an approval on GitHub, or a command in their own terminal in local mode). The tool's message after `ask-decision` says the same: the person tells the agent, which records their words with `told-the-agent`. The answers: `worth-testing`, `try-something-else --direction "..."` (explore that way, review, ask again), `not-worth-testing --reason "..."` (it ends as a preliminary result noted), `needs-an-expert --expertise "..."`. To try the tools out, the person types it, and it is practice:

```
uv run tools/explore.py decision --exploration $X --by $ME --answer worth-testing --read-preliminary-result $SHA --local-practice
```

## 9. End, and hand over

```
uv run tools/explore.py end --exploration $X --by $ME --model "$M" --outcome preliminary-result --summary "the gain looks close to one with degraded readings left out"
uv run tools/explore.py hand-over --exploration $X --by $COORDINATOR --model "$M" --study-id STUDY-1
```

Both are refused until a person said `worth-testing` on the preliminary result as it stands; after a decision told to the agent, run them without `--local-practice`, which is only for one that was typed. The hand-over writes into `$X/hand-over/` the request for a confirmatory study, a plan stub and a copy of the held-out-data proposal, and prints the `sf.py start` command; [FIRST-STUDY.md](FIRST-STUDY.md) goes on from there. An exploratory study may also end, honestly, as a note, a method, a stop or a preliminary result noted. An analysis worth keeping becomes a method with `explore.py promote` ([CREATE-A-FACTORY.md](CREATE-A-FACTORY.md)); the stand-alone example promotes `analyses/gain.py`.

`explore.py status` says where it stands: in sentences at a terminal, as below, and as JSON to a script or an agent (`--json` at a terminal), which step 7 reads:

![The status of EXPLORATION-1 after the hand-over, at a terminal: ended as a preliminary result handed over to STUDY-1, 2025 held out as a later period, two analyses, one choice, one judgement call answered, worth testing as told the agent, the fit note, no open notes.](screenshots/terminal-explore-status.png)
