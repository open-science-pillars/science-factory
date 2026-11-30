# The first exploration: a reference for agents and maintainers

*This page is the reference for agents and maintainers: the commands an agent runs, and what each prints. A scientist reads [FOR-SCIENTISTS.md](FOR-SCIENTISTS.md) instead: there, the agent runs these commands, does the set-up (the copy of the factory, the workflows, the definition, by a pull request), and the person approves and merges the pull requests it opens. Where a person appears below, it is to approve and merge a pull request, or to type an act in practice.*

An exploration by hand, in about ten minutes, on the synthetic record shipped here (`examples/stand-alone/record-2024.json`: two sensors on one river, one year). An agent runs the same commands under its own name, following `factory/agents/analysis/skills/`; [HOW-IT-WORKS.md](HOW-IT-WORKS.md) says why. Three people take part, since whoever explores may not name the reviewer, hand over or review: colleagues, or the coordinating and review agents.

## 1. A folder, the data, and your request

Run everything from the top of a clone. uv refuses a setting of its own that is set and empty (`UV_NATIVE_TLS=`), and the tools refuse a uv setting or file that would choose their packages ([CREATE-A-FACTORY.md](CREATE-A-FACTORY.md), step 3).

```
W=$(mktemp -d)
mkdir -p $W/data $W/explorations $W/studies
cp examples/stand-alone/record-2024.json $W/data/
printf '# Request\n\nHow closely does the second sensor follow the reference, and where does it not? Only 2024 has been looked at.\n' > $W/request.md
X=$W/explorations/EXPLORATION-1
ME=human:YOUR-ID
COORDINATOR=human:A-COLLEAGUE
REVIEWER=human:ANOTHER-COLLEAGUE
M=
```

Put your id in `ME` and your colleagues' in the other two. `M`, the model, stays empty for a person; agents give their names (`agent:coordinating`, `agent:review`) and a model.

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

The description is a STAC Collection with one Item for each month, metadata only: each 2024 Item names the record's file by checksum, and 2025 has no file yet. The tool reads STAC and nothing else; `uv run tools/fresh_data.py describe --csv <file> --date-column <dates> --stac <a new folder>` writes one for data of your own (the skill `propose-fresh-data` says more). It prints the proposal in words, with the test size the metadata allows (12 months, 52 passes). Start, setting aside exactly that; the start takes the window, the subject and the reason from the proposal, and nothing else names what is set aside:

```
uv run tools/explore.py start --exploration $X --id EXPLORATION-1 --by $ME \
  --question "How closely does the second sensor follow the reference?" \
  --request $W/request.md --fresh-data $X/fresh-data.yaml \
  --boundary-from openwiki/the-two-sensor-record.md \
  --working "the 2024 record" --working-window 2024-01-01:2024-12-31 \
  --working-data $W/data
```

From here on the tool refuses a look that names 2025. Before the start the coordinator wrote `fit.yaml` from `factory/agents/coordinating/skills/note-the-fit/fit-template.yaml`: a verdict (`good-fit`, `fit-with-a-person-steering`, `poor-fit`) and what the work needs from a person. It is advice, blocks nothing, and is recorded before the first look:

```
uv run tools/explore.py fit --exploration $X --by $COORDINATOR --model "$M" --file fit.yaml
```

## 4. Record what you read

```
uv run tools/explore.py known --exploration $X --by $ME --wiki openwiki
uv run tools/explore.py read --exploration $X --by $ME \
  --concept compare-changes-not-levels.md --takes "fit with an intercept: the mounting offset is not surveyed"
```

The first look is refused until a page is recorded as read; add `--depth skimmed` for one only skimmed.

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

A marimo notebook (a plain `.py` file whose `# /// script` header names marimo) is a look like any script, run top to bottom in the order its cells depend on each other. Only what it prints is the look's output, so print each number you will quote. `--export html` keeps its page as a figure, which the so-what question and the lock request link. marimo runs an export's cells, and a session's, in a child process, where DuckDB cannot start inside the fence; and the page draws itself with marimo's frontend from the web, so it shows nothing offline.

```
uv run tools/explore.py look --exploration $X --by $ME --why "the gain, in a notebook" --export html \
  -- uv run looks/gain_nb.py $W/data/record-2024.json
```

To work in it by hand, open a session: marimo's editor inside the fence, given only the working data you name, at an address only this machine can reach. Each save is kept as a version; a cell run is not logged. End it with Ctrl-C, then run the notebook once as a look: a number seen only in a session is never quotable.

```
uv run tools/explore.py session --exploration $X --by $ME --notebook looks/gain_nb.py --data $W/data/record-2024.json
```

A Jupyter notebook is given as `-- uv run looks/NAME.ipynb`: its outputs are stripped in place, it is converted beside itself to `looks/NAME.py`, and that runs. Add the packages its cells import to the new file's header and run it as a look from then on.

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

Write the lead from `factory/agents/analysis/skills/write-up-a-lead/lead-template.yaml`, quoting numbers exactly as the looks printed them:

```
cat > $X/lead.yaml <<'LEAD'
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

A lead quoting a number no look printed is refused. The tool writes `lead.md`: its first line says it is a lead, not a finding, and the summary sits on top for whoever says so what. The reviewer reads the lead, the log and the looks, writes the holes, and records a verdict on the lead as it stands:

```
SHA=$(uv run tools/explore.py status --exploration $X | python3 -c "import json,sys; print(json.load(sys.stdin)['lead_json_sha256'])")
printf '# Review\n\nChecked every number against LOOK-001 and LOOK-002.\nHoles: the choice was written down after the looks; one year only.\n' > $X/review/review.md
uv run tools/explore.py review --exploration $X --by $REVIEWER --model "$M" --verdict holes-found --file $X/review/review.md --read-lead $SHA
```

Answer each hole by looking again and revising, or by writing it in as a limit; a revised lead is reviewed again.

## 8. The so what: is it worth confirming?

A reviewed lead is often right and unremarkable, so a person who knows the field says so what. On GitHub that is two steps for the person: tell the agent, then approve its pull request. The coordinator drafts the question from `factory/agents/analysis/skills/write-up-a-lead/so-what-question.yaml`, the person reads the lead and its figures and says their answer in plain words, and the coordinator writes it up as they said it:

```
uv run tools/explore.py ask-so-what --exploration $X --by $COORDINATOR --model "$M" --file question.yaml --read-lead $SHA
uv run tools/explore.py request-so-what --exploration $X --by $COORDINATOR --model "$M" --answer worth-confirming \
  --in-words "Yes, that is worth a proper test on next year's data." --read-lead $SHA \
  --recommend merge --why "These are the person's words, and the review found no hole the answer depends on."
```

`request-so-what` writes `$X/so-what-request/` (the person's answer and words first, then the lead, its figures and the review) and prints the commands that push it to a branch `agent/so-what-...`, where the repository's GitHub App opens the pull request. The person approves and merges it; the merge is their so what, recorded after it as `merge found, people not verified` and `verified` on GitHub's answer, as the lock is. The answers: `worth-confirming`, `try-instead --direction "..."` (explore that way, review, ask again), `not-interesting --reason "..."` (it ends as a lead noted), `needs-an-expert --expertise "..."`. A comment on the tracking issue is the fallback the question describes. To try the tools out, the person types it, and it is practice:

```
uv run tools/explore.py so-what --exploration $X --by $ME --answer worth-confirming --read-lead $SHA --local-practice
```

## 9. End, and hand over

```
uv run tools/explore.py end --exploration $X --by $ME --model "$M" --outcome lead --summary "the gain looks close to one with degraded readings left out"
uv run tools/explore.py hand-over --exploration $X --by $COORDINATOR --model "$M" --study-id STUDY-1 --local-practice
```

Both are refused until a person said `worth-confirming` on the lead as it stands; `--local-practice` says the so what was typed (on GitHub the hand-over refuses a so what GitHub does not confirm). The hand-over writes into `$X/hand-over/` the request for a confirming study, a plan stub and a copy of the fresh-data proposal, and prints the `sf.py start` command; [FIRST-STUDY.md](FIRST-STUDY.md) goes on from there. An exploration may also end, honestly, as a note, a method, a stop or a lead noted. A look worth keeping becomes a method with `explore.py promote` ([CREATE-A-FACTORY.md](CREATE-A-FACTORY.md)); the stand-alone example promotes `looks/gain.py`.

`explore.py status` says where it stands, in the tool's words:

![The status of EXPLORATION-1 after the hand-over, as explore.py prints it: ended as a lead handed over to STUDY-1, two looks, one choice, the reviewer named, the so what worth-confirming with the standing practice, both looks under the kernel fence, the models as declared, and 2025 set aside as a later period.](screenshots/terminal-explore-status.png)
