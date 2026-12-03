# Tailoring the factory

*For you, once you have run one study and want the factory to fit how you and your group work. Each part points to the page with the detail. It uses the one vocabulary of [the words](WORDS.md).*

## What you can tailor, and what you can't

You can shape how the factory works and writes: the pass marks of the simulation study (stricter only), your method's settings, the result page, the paper's venue and genre, the works your studies stand on, and your own past papers. You cannot shape whether its guarantees hold. Three things are fixed:

- **The floors.** The plan is registered before its held-out data is unblinded; each test is unblinded once; the result page always shows the number with its interval, its standing and the caveat that changes the conclusion; the usual pass marks are never looser than the factory's. A stricter value from you counts; a looser one is refused.
- **The acts.** Registering the plan, the retry of a failed unblinding and the sign-off are made by a person, where the agent cannot make them.
- **The record.** Every step is in the study's log, and nothing you tailor rewrites it.

Why: these are what make a result worth trusting. If a file in someone's home folder could loosen them, no reader could trust a result without reading that file.

## Your settings and your group's

Settings come in layers, highest first:

| Layer | File | For |
|---|---|---|
| Floors | the factory itself | what nothing changes |
| Group | `group-settings.yaml` at the study repository's top, or `hub.yaml`'s `settings` | the group's venue and stricter pass marks; `fixed` keeps a key from every layer below |
| Command line | `--set KEY=VALUE` | one command |
| Study, personal | `factory/settings.local.yaml`, ignored by git | you, in this study |
| Study | `factory/settings.yaml`, committed | the study's scientists |
| You | `~/.science-factory/settings.yaml` | you, in every study |

Most people only touch the last two. A single value comes from the highest layer that sets it, and a list merges; a group's pass mark is a bound, so a layer below may only be stricter. `uv run tools/sf.py settings` lists what is in force; `--why KEY` says which layer set it and what it overrides. The settings that touch the science (the usual pass marks and `method.*`) are frozen into the record when you register the plan, with their layers, so a later change to any file never moves a registered study. The writing settings apply whenever the page or the draft is written. [The settings](SETTINGS.md) has every key.

## Your library

Your library (`~/.science-factory/library/`) holds the works you use often and your own, with full texts that never leave your machine; each study's `library.yaml` holds metadata and short passages. Every work enters by `sf.py library add <a DOI or a file>`. **Seeding** (`sf.py library seed`) puts one of your own works in, marked as yours, and Claude shows you its claims, methods and datasets, each with its passage, to confirm. For a paper, Claude proposes each work's **role** (method, data, comparison, context, contradicts, background) and **what it concludes**, from a passage, and you confirm them all in one pass. [The library](LIBRARY.md) has the roles, the commands and the checks.

## Your paper

Set `outputs.paper_draft.venue` (plain, agu or erl) for the class and the lengths, `genre: trend-detection-letter` for a letter on whether a trend has changed, and `writing_sample` for a sample of your own writing whose voice the draft follows. The writer proposes a **figure plan** (three or four figures, each with its one-sentence message), and you approve it. Then edit `draft.md` and commit each round in git: what you wrote stands, and the **provenance** of each paragraph (written by you, drafted from facts, edited by you from a draft, from a work) comes from the versions, with the Use of AI statement computed from them. [The writer](WRITER.md) has the steps.

## Your own skills and methods

**A skill** lives only in the factory's definition: `factory/skills/<name>/` for several agents, `factory/agents/<agent>/skills/<name>/` for one. There is no skill layer for you, a study or a group. A new skill comes in by a reviewed pull request with a new factory version and a change-log record, and the registration binds every skill by checksum ([defining your own factory](CREATE-A-FACTORY.md#adding-skills-knowledge-tools-and-methods)). A skill kept elsewhere can reach Claude Code as a plugin, but it is not part of the factory, and the registration does not bind it.

**A method** comes from an analysis that proved useful: `explore.py promote` turns it into `methods/<name>/`, its runs becoming simulation cases, and the validator refuses it until a change-log record names it. **A method from your own paper**: seed the paper, confirm its method, run the code as an analysis, then promote it with `--from-library <entry>:<method>`, which records where it came from. It takes the same simulation study as any method.

## Three worked examples

Each was run in a scratch copy at factory version 0.55.1; the output is trimmed, with the scratch paths shortened to `<repo>` and `<home>`.

**A group that requires power 0.90.** The group's maintainers commit `group-settings.yaml`:

```yaml
criteria:
  power_to_refute_when_false: 0.90
```

```
$ uv run tools/sf.py settings --why criteria.power_to_refute_when_false
criteria.power_to_refute_when_false = 0.9
  set by: group (<repo>/group-settings.yaml)
  touches the science: frozen into the study's record at the registration, with its layer
```

A scientist who sets 0.85 in `factory/settings.local.yaml` is refused, and 0.95 counts:

```
REFUSED: ... `criteria.power_to_refute_when_false` is at least 0.9, your group's value (<repo>/group-settings.yaml), which a layer below may make stricter, never looser; 0.85 is not

criteria.power_to_refute_when_false = 0.95
  set by: study, personal (<repo>/factory/settings.local.yaml)
  also set by group (<repo>/group-settings.yaml) to 0.9, the group's bound, which the value in force keeps (a layer below may make it stricter, never looser)
```

To stop anyone raising it too, the group adds `fixed: [criteria.power_to_refute_when_false]`. A plan whose own pass marks are looser than the group's is refused at its tests and when you register it.

**A scientist who writes for ERL.** In `~/.science-factory/settings.yaml`:

```yaml
outputs:
  paper_draft:
    venue: erl
```

```
$ uv run tools/sf.py settings --why outputs.paper_draft.venue --set outputs.paper_draft.venue=agu
outputs.paper_draft.venue = agu
  set by: command line (--set)
  also set by you (<home>/settings.yaml) to erl, which the layer above overrides
```

Without the `--set`, every draft is an Environmental Research Letters letter: the `iopart` class (the plain article class where that is not installed, which the tool says), at most 4,000 words, no key points, no plain-language summary.

**A scientist who seeds three of their own papers.** They tell Claude "these three are mine", and Claude seeds each (here offline, with `--no-lookup` and the metadata given):

```
$ uv run tools/sf.py library seed ~/papers/okafor-2019.txt --doi 10.5555/okafor-2019 --no-lookup \
    --title "Warming of the global mean surface since 1970" --authors "Okafor, Ana" --year 2019 \
    --by agent:analyst --model <model> --told-by "Ana Okafor" --in-words "these three are mine"
added to your library (<home>/library/library.yaml): okafor2019, Okafor (2019), ... its full text is kept in your library, on this machine
```

Claude records the candidates, and the scientist confirms four:

```
dataset-1 of okafor2019 confirmed, as Ana Okafor told the agent (standing: told the agent): ... It is working data now, already analysed (GISTEMP 4, 1970-01-01 to 2016-12-31, global), on the record studies/held-out-proposals.jsonl: a hold-out that overlaps it is refused
claim-1 of okafor2019 confirmed, ...: "The global mean surface warmed by 0.18 K per decade from 1970 to 2016"
dataset-1 of okafor2021 confirmed, ... It is working data now, already analysed (Argo 2020, 2005-01-01 to 2019-12-31, North Atlantic), ...
method-1 of okafor2023 confirmed, ...: "Ordinary least squares trend with a lag-one autoregressive correction to the interval"
```

Now held-out data from the 2019 paper's years is refused, and the years after are accepted:

```
$ uv run tools/held_out.py propose --kind later-period --from 2010-01-01 ...
REFUSED: this hold-out overlaps working data already analysed: the held-out data would hold GISTEMP from 2010-01-01 to 2016-12-31, which your own work Okafor (2019) ... already analysed ... Hold out what it did not use: for GISTEMP, the data from 2017-01-01 on ...
$ uv run tools/held_out.py propose --kind later-period --from 2017-01-01 ...
**Working data your own work already analysed.** The tool checked the held-out data against Okafor (2019): GISTEMP 4, 1970-01-01 to 2016-12-31, global; Okafor (2021): ... it overlaps none of it.
```

The 2019 claim can now start a question with `--from-own-claim okafor2019:claim-1`; that study says throughout that it tests their own claim, and the reviewer must write a line on confirmation bias.

## What is not yet possible

- **A voice made from your papers.** Today the writer follows one sample you name (`writing_sample`); a voice built from your published work is not built.
- **A group library.** Your library stays on your machine, and each study's library is its own; no library shared by a group exists.
- **Onboarding from your body of work.** Seeding takes one work at a time. Finding all of a scientist's work (by ORCID or name, with its data, code, drafts and talks) and driving studies from it is under design, not built.
