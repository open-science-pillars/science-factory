# Tailoring the factory

*For you, once you have run one study and want the factory to fit how you and your group work. Each part points to the page with the detail. It uses the one vocabulary of [the words](WORDS.md).*

## What you can tailor, and what you can't

You can shape how the factory works and writes: the usual criteria (the pass marks of the simulation study), your method's settings, the result page, the paper, the works your studies stand on, and your own past papers. You cannot shape whether its guarantees hold:

- **The floors.** The plan is registered before its held-out data is unblinded; each test is unblinded once; the result page always shows the number with its interval, its standing and the caveat that changes the conclusion; the usual criteria are never looser than the factory's. A stricter value counts; a looser one is refused.
- **The acts.** Registering the plan, the retry of a failed unblinding and the sign-off are made by a person; the agent cannot make them.
- **The record.** Every step is in the study's log, and nothing you tailor rewrites it.

Why: if a file in someone's home folder could loosen them, no reader could trust a result without reading that file.

## Your settings and your group's

Settings come in layers, highest first:

| Layer | File | For |
|---|---|---|
| Floors | the factory itself | what nothing changes |
| Group | `group-settings.yaml` at the study repository's top, or the `settings` of a group's `hub.yaml` there | the group's venue and stricter criteria; `fixed` stops every layer below from setting a key |
| Command line | `--set KEY=VALUE` | one command |
| Study, personal | `factory/settings.local.yaml`, ignored by git | you, in this study |
| Study | `factory/settings.yaml`, committed | the study's scientists |
| You | `~/.science-factory/settings.yaml` | you, in every study |

Most people touch only the last two. A single value comes from the highest layer that sets it, and a list merges. A key set in the study's or the group's file wins over yours for everyone in that study, so keep your habits in your own file. `uv run tools/sf.py settings` lists what is in force; `--why KEY` says which layer set a key and what it overrides. `audience` (one-scientist or group) sets whose words the tools speak in.

**Your method's settings** are `method.NAME`: a number, a word, or true or false that a plan's command reads as `{method.NAME}`; for example `method: {block_years: 5}`, read as `--block {method.block_years}`. Changing one before the registration means running the tests again.

The settings that touch the science (the usual criteria and `method.*`) are frozen into the record, with their layers, when you register the plan, so no later change moves a registered study. The writing settings apply whenever the page or the draft is written. **A group across several repositories**: each member repository holds its own copy of the group's file, and nothing compares it with the hub's; use `group-settings.yaml` or `hub.yaml`'s `settings`, not both ([a hub for a group](A-GROUP.md)). [The settings](SETTINGS.md) has every key.

## Your result page

`outputs.result_page` sets the page's length in words, its figures, its caveats and sections of your own, which merge across layers:

```yaml
outputs:
  result_page:
    words: 180
    caveats: 2
    sections: [What this means for the regional budget]
```

Below the floors (fewer than 120 words, or no caveat) it is refused. The tool's own lines (the scientist's own claim, a changed criterion, a line for each rival the plan names) are not counted against the words.

## Your library

Your library (`~/.science-factory/library/`) holds the works you use often and your own, with full texts that never leave your machine; each study's `library.yaml` holds metadata and short passages. Every work enters through the tool: `sf.py library add` (without `--study` into your library, with it into the study's), or `sf.py library seed` for your own work, whose claims, methods and datasets Claude reads out as **candidates** for you to confirm. [The library](LIBRARY.md) has the commands and the checks.

## Your paper

```yaml
outputs:
  paper_draft:
    venue: erl                      # plain, agu or erl: the class and the lengths
    genre: trend-detection-letter   # a letter on whether a trend has changed
    writing_sample: drafts/my-letter.md
```

`writing_sample` names a file from the study repository's top, whose voice the draft and the referee follow: set it in the study's file or your personal one, and commit the file only if your co-authors may read it. For each paper Claude proposes every work's **role** (method, data, comparison, context, contradicts, background) and **what it concludes**, and you confirm them in one pass; then a **figure plan**, which you approve. You write the Introduction and the Discussion; [the writer](WRITER.md) has the rounds and how each paragraph's **origin** is worked out.

Three skills carry how the paper is read and refereed (factory version 0.58.0): the writer **reads the works** that carry a claim before placing them (`read-the-works`, notes beside the draft), the referee adds two **outside checks** (each work that carries a claim checked on its publisher's or a repository's page and marked in a table of works; the headline numbers recomputed with its own code), and the writer **answers the referee** finding by finding in `response-to-referee.md` (`answer-the-referee`). Each is written so that its method stands without the factory's commands, which are in its last section: a scientist with a search tool, a fetch tool and a shell can follow it. The writer and the review roles are given the web by one line of their role files, `web: true`; a group that wants them without it takes the line out, by a reviewed pull request, and the agents then read only what is given them.

Two parts of 0.59.0 serve the paper. **Reading the works one reader each** is a routine of the factory, `factory/routines/read-the-works.yaml`: the tool holds the run, the coordinating agent starts one writer for each work, and each returns a reading note that says what text was held; the routine's bounds (at most 60 readers, six at once) and its pointed questions are data in that file, and your group may change them, or add a routine of its own beside it, by a reviewed pull request, as it would a skill. **The Introduction and the Discussion drafted from the readings**, each marked as a draft for you to rewrite, is a setting of the writing:

```yaml
outputs:
  paper_draft:
    draft_from_readings: false      # leave both sections to me, as before (default true)
```

A group that wants every member to write their own Introduction and Discussion fixes it (`fixed: [outputs.paper_draft.draft_from_readings]` in `group-settings.yaml`).

## Your study's design

A plan may name its **design** (`design: <name>`, factory version 0.61.0): a kind of study whose plan must state more than the usual, such as a validation of a product against a reference. A design is data, not code: a file of the factory, `factory/designs/<name>.yaml`, or an item of `designs` in your group's settings or the study's (`group-settings.yaml`, or `factory/settings.yaml`; not yours, the study's personal layer or `--set`, since the machine that checks a request to register must read the same design). `study_kind` stays what it is: how the result is reported, a test or an estimate. A plan that names no design is checked as before.

```yaml
designs:                          # in group-settings.yaml; in factory/designs/<name>.yaml the same keys, without `name`
  - name: gauge-check             # lower case words joined by hyphens; not the name of one of the factory's designs
    description: "A product checked against tide gauges it was never tuned on."
    study_kinds: [confirmatory, estimate]   # optional: the kinds of plan it is for
    parts:                        # what the plan states beyond the usual, under `design_parts: {product: ..., ...}`
      - {id: product, asks: "the product and its version", missing: refused}           # refused: the plan check refuses a plan without it
      - {id: conditions, asks: "the conditions reported separately", form: list, missing: flagged}  # flagged: the request asks the person
    cases:                        # the cases the simulation study holds, by the names its output record gives in `computed_over`
      - {id: reference error, asks: "a known error in the gauges put in", missing: refused}   # refused: the request to register is refused without it
    words:
      name: "a gauge check"       # the design in a phrase
      request: "A gauge check sets the product beside gauges whose own error is known."   # a paragraph of the request to register
      result_page: {supported: "meets the requirement", refuted: "does not meet it", inconclusive: "cannot tell",
                    estimate: "an estimate against the gauges, with no verdict"}   # optional; words with no digit
```

A part's `form` is `text` (the default), `list` or `date`; its `missing` is `refused`, `flagged`, or, for a factory design whose own code decides, `either` (the validation's requirement: stated by a plan that decides, by no estimate). A case is found when the primary rule's or estimate's block names it in `computed_over`, exactly, case and spaces aside, and a run of the simulation study that misses a `refused` one fails before its cases are fixed. The plan check refuses an unknown design (and lists the known ones, with where each comes from), a part the design does not have or of the wrong form, a `refused` part left out, a kind the design is not for, and a design whose form is wrong; `check-plan` notes each `flagged` part left out and the cases the design expects. The request to register has a section on the design, with each part stated or not and each case found or not, and is refused when a `refused` case is missing. The registration freezes the design with the plan, so a later change to it in any layer moves no registered study; the result page gives the verdict in the design's words, and the fact sheet carries them for the writer. The factory ships two designs. One is `validation` (`factory/designs/validation.yaml`): a product or a method set against an independent reference, whose plan states the product, the reference and each term of its uncertainty, the match-up rule, one primary metric, the conditions and whether the product was tuned on or already checked against the reference, and whose simulation study holds a known error, the reference's error and representativeness; a plan that decides names its requirement and where it comes from, and one with none is an estimate with no verdict ([for scientists](FOR-SCIENTISTS.md)). The other is `forecast` (`factory/designs/forecast.yaml`, [below](#the-forecast-design)): a forecast issued at its registration and scored once its observations exist. With reference sites held out (not a later period), the held-out window is the whole period, and a test is given no file outside the study that holds a date inside it: keep the matched sites' files inside the study folder, where the registration binds them, and let the held-out test's fetch bring the held-out sites' files at the unblinding, never before. A group adds a design of its own in its settings, or to the factory by a reviewed pull request; a check beyond a part's presence and form (as the validation's requirement) is code, in a part of the study tool. What is enforced is rows 1.130 to 1.134 of [WHAT-IS-ENFORCED.md](WHAT-IS-ENFORCED.md), and 1.135 to 1.139 for the forecast.

### The forecast design

`design: forecast` (factory version 0.62.0, `factory/designs/forecast.yaml`) is for a forecast registered now and scored when the data exist, in one of two shapes: **one prediction** with its interval, in the manner of the 1992 forecast of cooling after Pinatubo, read as whether the observation fell inside the forecast's interval and inside a named baseline's; or **a set** of forecasts scored by a skill score against a named baseline (persistence, climatology). The plan states, under `design_parts`, the shape, the forecast file, what will be observed and from which product, which version of the product rules if a new one comes out before the scoring, the scoring date (a day, in UTC), the score and the baseline (the template shows each). The forecast file is a file in the study, named in `code`, so the registration binds it by checksum. One prediction is a plan of `study_kind: estimate` (one forecast cannot show skill, so no rule's verdict says it beats its baseline) and names the rivals `forecast` and `baseline`, each with its interval, so the simulation study says whether this design can tell them apart; the request shows the forecast file beside them, and the page judges the rivals, so check that they say the same. A set may be an estimate of the skill score or a rule on it.

The registration is the moment of issue, and the request says by when to make it. A held-out window that has begun by then is a hindcast, refused, with the way on named: a later-period test, without the design; a request its window has overtaken fails its check. After the registration the study waits on the calendar, not on a person: `sf.py status` and `tools/waiting.py` say until when (the list counts no person for it, and its tracking issue carries no `waiting-on-a-person` label), and the unblinding, which scores the forecast, is refused before the scoring date with nothing used up; from that day the list hands it to the coordinating agent. A forecast file changed or removed after its issue is refused as a revision, and so is registering a revised forecast again in the same study: a revised forecast is a new study, whose plan cites this one, and the first forecast's scoring does not make the new study exploratory, since its plan and forecast were bound before. The result page says the day the forecast was issued and the day it was scored, against what, how the observation fell, and, for one prediction, that one forecast cannot show skill. A study may wait for years: the registration binds the plan, the code (the forecast file and the study tool among it), the tools and the factory, and freezes the science settings and the design; the unblinding refuses the plan, the code, the tools or the factory changed, so scoring runs what was registered; a factory updated in the meantime records the commit to score from (`factory_update.py`, the waiting list's step). What uv resolves for a script's inline dependencies, the study tool's own included, is not bound: pin them, or give a fetch or scoring script's block `[tool.uv] exclude-newer` (check-plan says so). Rows 1.135 to 1.139 of [WHAT-IS-ENFORCED.md](WHAT-IS-ENFORCED.md).

## Your own skills and methods

**A skill** lives only in the factory itself (`factory/skills/` or an agent's own `skills/`); there is no skill layer for you, a study or a group. It comes in by a reviewed pull request ([defining your own factory](CREATE-A-FACTORY.md#adding-skills-knowledge-tools-and-methods)). A skill kept elsewhere can reach Claude Code as a plugin, but the registration does not bind it.

**A method** comes from an analysis that proved useful. From your own paper: (1) seed it and confirm its method, with its code (`library candidate ... --code`); (2) start an exploratory study (`explore.py start`); (3) run the code as an analysis (`explore.py run`); (4) `explore.py promote --analysis A-NNN --from-library <entry>:method-1`, which records its source, its runs becoming the cases of its simulation study; (5) `sf.py log-change`, without which the validator (`tools/check_factory.py`) refuses it. It must pass the same simulation study as any method.

## Three worked examples

Run in a scratch copy at factory version 0.55.1, output trimmed; `<repo>` is the study repository, `<sf-home>` the factory's folder `~/.science-factory`.

**A group that requires power 0.90.** The group's maintainers commit `group-settings.yaml` with `criteria: {power_to_refute_when_false: 0.90}`. A scientist sets 0.85 in `factory/settings.local.yaml`, and `uv run tools/sf.py settings --why criteria.power_to_refute_when_false` answers:

```
REFUSED: the settings break a rule, so none is in force: the study, personal layer, <repo>/factory/settings.local.yaml: `criteria.power_to_refute_when_false` is at least 0.9, your group's value (<repo>/group-settings.yaml), which a layer below may make stricter, never looser; 0.85 is not
```

Until that value is fixed, every command that reads a setting in that study is refused, not only this key. At 0.95 it counts:

```
criteria.power_to_refute_when_false = 0.95
  set by: study, personal (<repo>/factory/settings.local.yaml)
  also set by group (<repo>/group-settings.yaml) to 0.9, the group's bound, which the value in force keeps (a layer below may make it stricter, never looser)
```

To stop anyone making it stricter too, the group adds `fixed: [criteria.power_to_refute_when_false]`.

**A scientist who writes for ERL**, with `venue: erl` in `<sf-home>/settings.yaml`, joins a study whose `factory/settings.yaml` says `venue: agu`:

```
$ uv run tools/sf.py settings --why outputs.paper_draft.venue
outputs.paper_draft.venue = agu
  set by: study (<repo>/factory/settings.yaml)
  also set by you (<sf-home>/settings.yaml) to erl, which the layer above overrides
```

Where neither the study nor the group sets a venue, theirs holds: the `iopart` class, at most 4,000 words, no key points, no plain-language summary.

**A scientist who seeds three of their own papers** tells Claude "these three are mine". Claude seeds each (here offline, with `--no-lookup`):

```
$ uv run tools/sf.py library seed ~/papers/okafor-2019.txt --doi 10.5555/okafor-2019 --no-lookup --title "..." --authors "Okafor, Ana" --year 2019 --by agent:analyst --model <model> --told-by "Ana Okafor" --in-words "these three are mine"
added to your library (<sf-home>/library/library.yaml): okafor2019, Okafor (2019), ... its full text is kept in your library, on this machine
```

Claude records each candidate with its passage (`library candidate`) and shows them one by one. The scientist says "yes, that is right", and Claude records it (a `studies/` folder must exist):

```
$ uv run tools/sf.py library confirm okafor2019 dataset-1 --by agent:analyst --model <model> --told-by "Ana Okafor" --in-words "yes, that is right"
dataset-1 of okafor2019 confirmed, as Ana Okafor told the agent (standing: told the agent): ... It is working data now, already analysed (GISTEMP 4, 1970-01-01 to 2016-12-31, global), on the record studies/held-out-proposals.jsonl: a hold-out that overlaps it is refused
```

So too a claim, the 2021 paper's Argo dataset and the 2023 method. Held-out data, proposed from the data's STAC description ([how it works](HOW-IT-WORKS.md#held-out-data-and-who-chooses-it)), must now avoid those years:

```
$ uv run tools/held_out.py propose --metadata warming/collection.json --kind later-period --from 2010-01-01 --what ... --why ... --unfair ... --by agent:analyst --model <model> --out p1.yaml
REFUSED: this hold-out overlaps working data already analysed: the held-out data would hold GISTEMP from 2010-01-01 to 2016-12-31, which your own work Okafor (2019) ... already analysed ... Hold out ... the data from 2017-01-01 on ...
$ uv run tools/held_out.py propose ... --from 2017-01-01 ... --out p2.yaml
**Working data your own work already analysed.** The tool checked the held-out data against Okafor (2019) ... it overlaps none of it.
proposal written: p2.yaml. ...
```

The confirmed claim can start a question with `explore.py start --from-own-claim okafor2019:claim-1`; that study says throughout that it tests the scientist's own claim, and the reviewer and the referee each write a line on confirmation bias.

## What is not yet possible

- **A voice made from your papers.** The writer follows one sample you name (`writing_sample`), not a voice built from your papers.
- **A group library.** Your library stays on your machine; no library is shared by a group.
- **Onboarding from your body of work.** Seeding takes one work at a time; finding all of your work (by ORCID or name, with its data, code and drafts) and driving studies from it is under design, not built.
- **Rivals with rules of their own.** A rival predicts a range of one registered estimate, or is kept as words; a rival with its own rule over several quantities, and a plan that must show it can separate them (strong inference), needs rules over several quantities at once, which the tool does not have.
- **A venue beyond plain, agu and erl, or a genre beyond `trend-detection-letter`**, is a change to the tools, not a setting.
