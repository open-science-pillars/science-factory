# The first exploration: a reference for agents and maintainers

*A reference for agents and maintainers: the commands an agent runs, and what each prints. A scientist reads [FOR-SCIENTISTS.md](FOR-SCIENTISTS.md) instead. It uses the factory's names, as the commands and the record do; [the words](WORDS.md) give the scientist's word for each. Nothing here differs between local mode and GitHub: an exploration makes no act that opens or signs, and the person's one step, the so what, is told to the agent.*

An exploration by hand, in about ten minutes, on the synthetic record shipped here (`examples/stand-alone/record-2024.json`: two sensors on one river, one year). An agent runs the same commands under its own name, following `factory/agents/analysis/skills/`; [HOW-IT-WORKS.md](HOW-IT-WORKS.md) says why. Three actors take part, since whoever explores may not name the reviewer, hand over or review: you, and the coordinating and review agents (or colleagues).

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

## 3. Propose the fresh data, and set it aside

Before you look, choose the data that will check what you find, from a description of it, never the data:

```
uv run tools/fresh_data.py propose --metadata examples/stand-alone/stac/collection.json \
  --kind later-period --from 2025-01-01 --until 2025-12-31 \
  --what "the whole of 2025, both sensors" \
  --why "only 2024 has been looked at, and the same two sensors keep running" \
  --unfair "a change of either sensor or its processing at the new year" \
  --by $ME --out $X/fresh-data.yaml --studies $W/studies
```

The description is a STAC Collection with one Item for each month, metadata only: each 2024 Item names the record's file by checksum, and 2025 has no file yet. The tool reads STAC and nothing else; `uv run tools/fresh_data.py describe --csv <file> --date-column <dates> --stac <a new folder>` writes one for data of your own (the skill `propose-fresh-data` says more). It prints the proposal in words, with the test size the metadata allows (12 items, 52 observations). Start, setting aside exactly that; the start takes the window, the subject and the reason from the proposal, and nothing else names what is set aside:

```
uv run tools/explore.py start --exploration $X --id EXPLORATION-1 --by $ME \
  --question "How closely does the second sensor follow the reference?" \
  --request $W/request.md --fresh-data $X/fresh-data.yaml \
  --boundary-from openwiki/the-two-sensor-record.md \
  --working "the 2024 record" --working-window 2024-01-01:2024-12-31 \
  --working-data $W/data
```

From here on the tool refuses a look that names 2025. Before the start the coordinator wrote `intake/fit.yaml` (in local mode nothing new can be made at the top of the clone inside the agent's sandbox, so the intake files go in `intake/`, which the launcher makes) from `factory/agents/coordinating/skills/note-the-fit/fit-template.yaml`: a verdict (`good-fit`, `fit-with-a-person-steering`, `poor-fit`) and what the work needs from a person. It is advice, blocks nothing, and is recorded before the first look:

```
uv run tools/explore.py fit --exploration $X --by $COORDINATOR --model "$M" --file intake/fit.yaml
```

## 4. Record what you read

```
uv run tools/explore.py known --exploration $X --by $ME --wiki openwiki
uv run tools/explore.py read --exploration $X --by $ME \
  --concept compare-changes-not-levels.md --takes "fit with an intercept: the mounting offset is not surveyed"
```

The first look is refused until a page is recorded as read, unless `known` listed none; add `--depth skimmed` for one only skimmed.

## 5. Look, as often as you like

Each look is a script run through the tool, with a reason:

```
uv run tools/explore.py look --exploration $X --by $ME --why "the gain of the second sensor on the reference" \
  -- uv run $PWD/examples/stand-alone/looks/gain.py $W/data/record-2024.json
uv run tools/explore.py look --exploration $X --by $ME --why "the same, without the degraded readings" \
  -- uv run $PWD/examples/stand-alone/looks/gain.py $W/data/record-2024.json --exclude-flag-at-or-above 2
```

Each prints the gain and is logged by checksum. A look sees only itself and the files its command names; your own scripts go in `$X/looks/`.

A look given Parquet working data gets a copy the tool writes from the file's declared columns, after the fence has read every row for dates; nothing set aside or undated gets in ([WHAT-IS-ENFORCED.md](WHAT-IS-ENFORCED.md), row 1.36). A look may use DuckDB on it. Inside the fence DuckDB loads or installs no extension and reads no file outside the look's folder, so give it the path as the look sees it (`examples/stand-alone/looks/duck_slope.py` in full):

```
import duckdb, os, sys
con = duckdb.connect()
print(con.execute(f"SELECT regr_slope(stage, epoch(day) / 86400) FROM read_parquet('{os.path.abspath(sys.argv[1])}')").fetchone())
```

## Working in a notebook

A marimo notebook (a plain `.py` file whose `# /// script` header names marimo) is a look like any script, run top to bottom in the order its cells depend on each other: `explore.py look ... -- uv run looks/NOTEBOOK.py FILE`. Only what it prints is the look's output, so print each number you will quote. `--export html` keeps its page as a figure, which the so-what question and the lock request link; marimo runs an export's cells in a child process, where DuckDB cannot start inside the fence, and the page draws itself with marimo's frontend from the web, so it shows nothing offline. The stand-alone example runs one, `examples/stand-alone/looks/gauge_nb.py`, on Parquet. A Jupyter notebook becomes a look after `marimo convert`, with its imports added to the header.

## 6. Record the choice you made

```
uv run tools/explore.py choice --exploration $X --by $ME --choice "leave out readings flagged 2 or above" \
  --alternative "keep every reading" --rests-on "the wiki page on flagged readings" --look LOOK-002
```

The tool notes it was written after two looks, and the lead says so. When you can, record a choice before the look it governs.

## 7. Write up the lead, and have it reviewed

The coordinator names the reviewer first; the lead is refused until then:

```
uv run tools/explore.py reviewer --exploration $X --by $COORDINATOR --model "$M" --reviewer $REVIEWER
```

The choice would change the answer, so it is the scientist's call, put to them before the lead is recorded: the coordinator writes it in plain words, with each option and what it does to the answer, and records their answer as they said it (the lead is refused until then):

```
cat > call.yaml <<'CALL'
choices: [CHOICE-001]
question: "Should the readings flagged 2 or above be left out of the gain?"
why_it_decides: "the gain moves when the degraded readings are kept, as LOOK-001 against LOOK-002 shows"
options:
  - {option: "leave them out", effect_on_the_answer: "the gain is the one LOOK-002 printed"}
  - {option: "keep every reading", effect_on_the_answer: "the gain is the one LOOK-001 printed, further from one"}
CALL
uv run tools/explore.py ask-the-scientist --exploration $X --by $COORDINATOR --model "$M" --file call.yaml
uv run tools/explore.py told-the-agent --exploration $X --by $COORDINATOR --model "$M" --about judgement-call --call CALL-001 \
  --told-by "YOUR NAME" --in-words "Leave them out; that flag means the sensor was fouled."
```

An answer you give before any choice is written down, such as the difference that would matter, is recorded the same way with the question as it was put: `--about early-answer --question "What difference would matter to you?"` in place of `--about judgement-call --call CALL-001`.

Write the lead from `factory/agents/analysis/skills/write-up-a-lead/lead-template.yaml`, quoting numbers exactly as the looks printed them. It leads with the estimate and its interval (`estimate`); this look prints no interval, so the lead says so:

```
cat > $X/lead.yaml <<'LEAD'
estimate: {none: "the look fits the gain by least squares and prints no interval for it"}
published: {no_search: "no web search was to hand in this session, so no published work was read"}
summary:
  looks_true: "Over 2024 the second sensor looks to follow the reference with a gain of 1.0281, degraded readings left out."
  how_strong: "Two looks at one year of one pair of sensors; the flag screen was chosen after the first."
  cannot_settle: "Whether the gain holds in 2025, which was set aside, or for another pair of sensors."
what_looks_true: >
  Over 2024 the second sensor looks to follow the reference with a gain of 1.0281
  once the readings flagged 2 or above are left out (50 of 52 readings kept).
how_it_was_found: >
  A least-squares line with an intercept, first on every reading, then without the degraded ones.
evidence: [LOOK-001, LOOK-002]
choices_that_would_change_it:
  - {choice: CHOICE-001, how: "keeping every reading moves the gain; LOOK-001 shows it"}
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
LEAD
uv run tools/explore.py lead --exploration $X --by $ME --model "$M" --file $X/lead.yaml
```

A lead quoting a number no look printed is refused. The tool writes `lead.md`: its first line says it is a lead, not a finding, and on top sits one phone screen for whoever says so what (the estimate, how it stands, the summary, then what it cannot settle and the choices that would change it as caveats), refused when it is longer than the scientist's settings allow. `uv run tools/explore.py trail --exploration $X` prints, from the log only, a table of what was tried at a terminal (JSON to an agent): looks, figures, choices, the judgement calls with your answers, early answers, notes and dead ends. The reviewer reads the lead, the log and the looks, writes the holes, and records a verdict on the lead as it stands:

```
SHA=$(uv run tools/explore.py status --exploration $X | uv run python -c "import json,sys; print(json.load(sys.stdin)['lead_json_sha256'])")
mkdir -p $X/review
printf '# Review\n\nChecked every number against LOOK-001 and LOOK-002.\n\n```points\n- changes-the-conclusion: one year only, so the gain may not hold in another\n- tidies: say the choice was written down after the looks\n```\n' > $X/review/review.md
uv run tools/explore.py review --exploration $X --by $REVIEWER --model "$M" --verdict holes-found --file $X/review/review.md --read-lead $SHA
```

The review sorts its points: one that changes the conclusion sends the lead back (status says `revise-or-end`), and a tidy is taken without a new version (`explore.py correct ... --tidy REVIEW-001:2`). Answer each point by looking again and revising, or by writing it in as a limit; a revised lead is reviewed again. When the scientist says the rounds have gone on long enough, the coordinator records it in their words, and the lead goes to the so what with the open points shown:

```
uv run tools/explore.py told-the-agent --exploration $X --by $COORDINATOR --model "$M" --about end-reviews --told-by "YOUR NAME" \
  --in-words "One year is what we have; I will weigh that myself." --read-lead $SHA
```

## 8. The so what: is it worth testing?

A reviewed lead is often right and unremarkable, so a person who knows the field says so what. It steers the work and spends nothing: the person tells the agent. The coordinator writes the question from `factory/agents/analysis/skills/write-up-a-lead/so-what-question.yaml`, the person reads the lead and its figures and answers in plain words, and the coordinator records it as they said it, with the name they gave:

```
uv run tools/explore.py ask-so-what --exploration $X --by $COORDINATOR --model "$M" --file question.yaml --read-lead $SHA
uv run tools/explore.py told-the-agent --exploration $X --by $COORDINATOR --model "$M" --told-by "YOUR NAME" --answer worth-confirming \
  --in-words "Yes, that is worth a proper test on next year's data." --read-lead $SHA
```

Its standing is `told the agent`: exactly that, checked by nothing. It starts the confirming study's plan; that study's lock is still the person's own act (an approval on GitHub, or a command in their own terminal in local mode). The tool's message after `ask-so-what` says the same: the person tells the agent, which records their words with `told-the-agent`. The answers: `worth-confirming`, `try-instead --direction "..."` (explore that way, review, ask again), `not-interesting --reason "..."` (it ends as a lead noted), `needs-an-expert --expertise "..."`. To try the tools out, the person types it, and it is practice:

```
uv run tools/explore.py so-what --exploration $X --by $ME --answer worth-confirming --read-lead $SHA --local-practice
```

## 9. End, and hand over

```
uv run tools/explore.py end --exploration $X --by $ME --model "$M" --outcome lead --summary "the gain looks close to one with degraded readings left out"
uv run tools/explore.py hand-over --exploration $X --by $COORDINATOR --model "$M" --study-id STUDY-1
```

Both are refused until a person said `worth-confirming` on the lead as it stands; after a so what told to the agent, run them without `--local-practice`, which is only for one that was typed. The hand-over writes into `$X/hand-over/` the request for a confirming study, a plan stub and a copy of the fresh-data proposal, and prints the `sf.py start` command; [FIRST-STUDY.md](FIRST-STUDY.md) goes on from there. An exploration may also end, honestly, as a note, a method, a stop or a lead noted. A look worth keeping becomes a method with `explore.py promote` ([CREATE-A-FACTORY.md](CREATE-A-FACTORY.md)); the stand-alone example promotes `looks/gain.py`.

`explore.py status` says where it stands: in sentences at a terminal, as below, and as JSON to a script or an agent (`--json` at a terminal), which step 7 reads:

![The status of EXPLORATION-1 after the hand-over, at a terminal: ended as a preliminary result handed over to STUDY-1, 2025 held out as a later period, two looks, one choice, one judgement call answered, worth testing as told the agent, the fit note, no open notes.](screenshots/terminal-explore-status.png)
