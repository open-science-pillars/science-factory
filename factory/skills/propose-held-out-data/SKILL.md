---
name: propose-held-out-data
description: "Propose the held-out data that will check an idea, from metadata only: the next release, a later period, a period of contrasting conditions, another site or region, another instrument or record, forecasts scored later, or a random hold-out, with the reasons in words and the size of test it allows. Use before an exploratory study starts or a study is planned; use when reviewing, to judge whether the choice is fair."
---

# Propose the held-out data

Held-out data is data nobody working on the question has looked at: what can check an idea found on other data (the tools say held-out data). Scientists rarely arrive with any and need not: you propose it with reasons, and the scientist approves it when the plan is registered.

You propose from metadata only: what data exists (identifiers, sites or regions, dates, releases, versions, positions, observation counts), never a measured value. You do not open a data file to choose, not even to see its layout, because whatever you see there you have seen.

## 1. Read what is known, and what the scientist has already seen

Use `read-what-is-known` first. What the request says the scientist has looked at is working data and cannot be held out. A page may say where a record changes (a new sensor, reprocessing, a dam), which decides where a later period can begin. Read the product's versions too: a source's README, change notes and processing scripts, and their history, are metadata, and a change of product or version between the working data and the held-out data (two releases built from different versions of one product, say) goes in `--unfair` and in the registration request, where the scientist sees it before registering.

Everything a work of the scientist's own used, seeded and confirmed in their library (the skill `seed-from-your-work`), is working data, already analysed, on the record beside the studies: `held_out.py propose` refuses a hold-out that overlaps it (the same product, an overlapping period, a region that meets it) and says what would not. A question that tests their own claim takes its held-out data from what that work did not see: a later release, a later period, another region or another record.

## 2. Get the description, as STAC

The proposing tool reads one kind of description, STAC: a Collection and its Items (static JSON files on this machine, NDJSON for many Items), each Item with its time and each file by its File Info checksum and size. Take it from where the data is catalogued, or have the coordinating agent write one at intake: `uv run tools/held_out.py describe --csv <file> --date-column <dates> --series-column <series> --period year --subject <key=value> --what "<what>" --stac <a new folder>` (positions with `--lat-column` and `--lon-column`, else `--place global` or `--place none`; `--files A B` for one Item for each file). `propose --metadata <its collection.json>` refuses a property it does not read, since a value may hide there, unless you name it in `--drop-properties`; narrows by place with `--bbox`; and binds the held-out Items by ID and checksum, or the query when none is published.

What it reads, and nothing else: of the Collection, `sf:subject` (what the data is about: the keys a later plan's `pair` carries) and `sf:releases` (releases that are announced and not out, each a `name` with at most `date`, `cadence` (daily, weekly, monthly, quarterly, yearly), `after` (the last date of the data it follows), `per_period`, `expected_items`, `expected_count` and `note`); of each Item, its ID, its time (`start_datetime` and `end_datetime`, or `datetime`), its place (`bbox`), each asset's checksum, and the properties `sf:site`, `sf:region`, `sf:series`, `sf:release` and `sf:count` (a whole number of observations). Anything else that is not plain STAC is refused unless named in `--drop-properties`, and a list of items in JSON or YAML that is not STAC is refused. If the only description is inside the data files, stop and ask the coordinating agent to describe them with `describe`, which keeps only their dates, series and positions, or for a description made by a person.

**One long file, such as a monthly record that grows each month.** One Item for the whole file makes every later period keep nothing. The coordinating agent describes it at intake with `uv run tools/held_out.py describe --csv <the file> --date-column <its dates> --series-column <the column naming each series> --period year --subject <key=value> --what "<what it holds>" --release <the update's name> --cadence monthly --place global --stac <a new folder>`: one Item for each series and year (or month) with its count, the file by its checksum, and the release with its cadence. It keeps no other column. For example, a made-up file of two series, A from 1980 and B from 1990, both monthly to May 2006, gives Items `A-1980` (series A, 1980-01-01 to 1980-12-31, count 12) and so on to `A-2006` (2006-01-01 to 2006-05-31, count 5), and on the Collection `sf:releases: [{name: next-monthly-update, cadence: monthly, after: 2006-05-31}]`. From it, `--kind later-period --from 2001-01-01` keeps 2001 onward, if nobody has seen those years; `--kind next-release --release next-monthly-update --periods 24` keeps the 24 months after May 2006.

## 3. Choose the kind, and say why

**First ask whether any existing data is unseen.** When the whole record is public and has been seen (by the scientist, in published work, or by you in training), none of it is unseen, and holding old data out is a convenience, not a check. The honest answer is data not yet published: the next release, with `--periods N` future periods to wait for. The tool counts their observations from the cadence and says it cannot use the record's variability, a measured value. Say how long the wait is.

| Kind | `--kind` | Suits | Unfair when |
|---|---|---|---|
| The next release | `next-release` | a question about a product, when a release is coming and can be waited for | the release reprocesses the working data too |
| A later period | `later-period` | a question about how something behaves over time, at the same places | something else changed between the periods: a sensor, processing, a regime shift |
| A period of contrasting conditions | `contrasting-conditions` (`--from`, `--until`) | whether the idea holds in a drought, a flood season, a cold year | the conditions were judged from the values, not from the metadata or knowledge |
| Another site or region | `another-site` | a question about whether a method or a relation travels | the site differs in a way the idea does not cover |
| Another instrument or record | `another-record` (`--records NAME`) | whether a relation is the world's and not one instrument's | the two are not put on one scale, or share a processing step |
| Forecasts scored later | `forecasts-scored-later` (`--from`, a date the metadata has no data for yet) | predictions, scored when the period has passed; the plan names `design: forecast` | what is scored changes after the forecast is issued |
| A random hold-out | `random` | many similar items, none special, and no later data to wait for | items are close in time or space to the working data, so they are not independent |

Prefer what a later study would want: whether a method travels wants other sites, not only a later period. A random hold-out is the weakest, because neighbouring sites and times share errors; say so when you choose it.

**Prefer data that does not exist yet, when there is a choice, and say why.** Data that exists already may be in the model's training, however carefully this work kept it unopened: the test is then out of sample for this work and not for what the model knows. Data that does not exist yet (the next release, a later period that has not begun, forecasts scored later) cannot be. When you choose existing data all the same (no release is coming, the wait is too long, the question is about places, not time), say so in `--why` and say what the model may know of it. The registration request shows, for every proposal, whether its data exists yet.

## 4. Propose it with the tool

```
uv run tools/held_out.py propose --metadata <its collection.json> --kind later-period --from <YYYY-MM-DD> \
  --what "<exactly what data is kept for the check>" --why "<why it suits the question>" \
  --unfair "<what would make it unfair as a check>" --by <you> --model <your model> \
  --out <the exploration>/held-out-data.yaml --studies <the folder of studies>
```

Other kinds take `--release <name>` (declared in the Collection's `sf:releases`; `--periods N` for its size), `--sites <a,b>` or `--regions <r>`, or `--fraction <share>` for a random hold-out. A release binds the data as it stands: the proposal fixes the cut-off (the metadata's last date) and the files' checksums, the start binds the working data, and an analysis at a file changed since, or holding a date past the cut-off, is refused, because new rows of the same file carry no mark of the release. The tool counts the test's size from the metadata (items and observations, fresh and working), adds a caution for the kind, says what it does not compute, and prints how to start the exploratory study on it. A random hold-out draws nothing when proposed: its members are drawn at the unblinding of a confirmatory study, from the merge commit GitHub creates when a person merges the registration request, so nobody can choose them, you included; an exploratory study cannot start on one, since its members are not drawn yet. Every proposal is recorded beside the studies and the registration shows how many the subject has, so run the tool once and keep what it gives.

The tool does not compute the power of the plan's rules at that size. Say in `--why` whether the size is enough as far as the knowledge tells you, and leave the measuring to the plan's simulation study (for the built-in gain method, `methods/gain/simulation_study.py --passes <N>`).

## 5. Hold it out, and say it in the scientist's words

Start the exploratory study with `--held-out-data <the proposal>`: `explore.py start` holds out the proposal, all of it, and nothing typed beside it, and refuses a random one. A study without an exploratory study names the proposal in the plan as `data.held_out.held_out_data`; a next-release proposal is written before it starts and given to `sf.py start --held-out-data` with the working data as it stands (`--working-data`), binding the cut-off and the files' checksums at the start; a study from an exploratory study takes them from its start. Tell the scientist, through the coordinating agent and in their words (held-out data, held out, the unblinding: docs/WORDS.md), which data is kept for the check, why, what would make it unfair, and how large a test it allows. A change they make is a new proposal. They approve it when they register the plan (the registration), whose request shows the proposal in words and, for a random hold-out, says the members are drawn at the unblinding from the registration's merge commit, which the unblinding records so anybody can draw again.

## When you review

Ask of every proposal, and write each failure as a hole:

- `uv run tools/held_out.py check --proposal <the proposal> --studies <the folder of studies> --log <the exploration or study log>` passes: it is on the record byte for byte, its words are written, a random hold-out is still to be drawn, and it was written before the work it serves started.
- Nothing in the proposal was in what the scientist says they have seen, or in the working data.
- The reason holds for this question: the kind suits it (step 3), and what would make it unfair is named and is not the case, as far as the knowledge says. A later period across a known change, or a site chosen because it looked good, is a hole that would change the result.
- The size is stated, and the preliminary result or plan does not claim more than that size can show.
- Data that exists already was chosen over data that does not exist yet only for a reason the proposal gives, and the plan's `model_may_already_know` says what the model may know of it.
- The plan's held-out block is the proposal (the same period, sites or release).
- The record holds one proposal for this subject, or the extra ones are explained.
