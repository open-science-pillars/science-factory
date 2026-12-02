# The stand-alone example

**Runs from a bare clone, with nothing beside it, and makes its run fresh every time.**

```
uv run examples/stand-alone/run.py
```

It ends with `stand-alone example: PASS (N of N steps)` in about five minutes and prints the path of a scratch folder outside the repository holding what it made; nothing is written into the repository. Analysis, then delete it, or run with `--remove`.

| In the scratch folder | What it is |
|---|---|
| `explorations/EXPLORATION-A/` | the exploratory study: `held-out-data.yaml` (the proposal of the held-out data), `exploration-log.jsonl`, `held-out-data.json`, `analyses/` and `output-records/`, `figures/`, `notes/`, `preliminary-result.md`, `review/` and `verdicts/`, `decision/` (the question put to a person), `contribution.md` (who did what), and `hand-over/` (the request, a plan stub, a copy of the proposal, the figures) |
| `studies/STUDY-A/` | a study started from that hand-over, at the plan stage, holding the exploratory study's figures |
| `studies/STUDY-B/` | a system trial taken through its tests: its plan, log, output records, a dry run figure, `registration-request/` (what a person would approve, the figure among it), a practice registration and `contribution.md` |
| `factory-copy/` | a scratch copy of the factory, with `methods/gain-with-intercept/` promoted from an analysis and recorded in its change log |
| `studies/unblindings.jsonl`, `studies/held-out.jsonl`, `studies/held-out-proposals.jsonl` | the records beside the studies: what was held out and unblinded, every held-out block a study declared, every proposal of held-out data |
| `explorations/EXPLORATION-G/` | an exploratory study held out from a STAC description: a DuckDB analysis, and a notebook analysis |
| `knowledge-queue/` | one drafted page waiting for a person, with the queue's index |
| `waiting.md` | what waited on a person before the practice registration, from `tools/waiting.py` |
| `report.md`, `report.html` | what the workspace did, counted by stage, outcome and time, from `tools/report.py` |
| `update-pair/` | a throwaway science factory and a study repository copied from it and pinned, then updated on a branch by `tools/factory_update.py`; `PULL_REQUEST.md` is the description it wrote |
| `data/`, `request.md`, `review.md` | the record, the request the exploratory study began with, and the review of its preliminary result |

**What it has.** `record-2024.json`, a synthetic two-sensor record, a row a week, made by `make_record.py` from a fixed seed with a gain of 1.03 put in; `stac/`, a STAC Collection of what it and 2025 hold, month by month, as metadata only (each 2024 Item names `record-2024.json` by checksum; 2025 has no file yet); `analyses/gain.py`; `system-trial/analysis-plan.yaml`; and `run.py`. It reads the wiki `openwiki/`.

**What the run does, in order.**

1. Checks that the factory is valid, and that an agent that names no model is refused.
2. Reads the wiki, and only the wiki.
3. Proposes the held-out data from the metadata (the record's own data file, offered instead, is refused), starts the exploratory study holding out exactly that, the year 2025, and writes a fit note.
4. Analyses, and is refused each analysis that reaches for the held-out year, by any of the routes the sandbox closes; draws a figure; records a choice and a note.
5. Writes the preliminary result, and is refused a preliminary result before a reviewer is named, a number no analysis printed, and words that mislead; corrects one phrase; is refused a review by the agent that explored, or under a name nobody named; a review that says "clearly" is flagged by the overclaiming check.
6. Asks a person decision: an agent drafts the question and is refused the answer; a practice decision says try instead, then worth testing. `tools/waiting.py` lists the decision as waiting on a person, then the direction as waiting for an agent.
7. Hands over (the proposal and the figures go with it), starts a study, and checks that the study holds out what the exploratory study held out.
8. Promotes `analyses/gain.py` to a method in a scratch copy of the factory: its tests reproduce both analyses, and the validator refuses it until the change log records it.
9. Writes who did what, and drafts a page into a queue for the wiki carrying it.
10. Takes a system trial through its tests (with a figure) to a registration request that shows the fit note and the figure, lists the request and the draft as waiting on a person, shows the standings an act can have, and records a practice registration.

11. Updates a study repository's copy of the factory in a throwaway pair of git repositories: upstream changes an agent's file, the update keeps the repository's name, gives a local version, moves the pin and writes the pull request's description.

12. Describes a gauge record as STAC, holds 2025 out from it and runs an analysis with DuckDB over Parquet inside the sandbox; then one through a marimo notebook (`analyses/gauge_nb.py`).

13. Writes a report of the workspace (`tools/report.py`), in Markdown and as one HTML page.

Each step prints its refusals. **Practice at the end**, because a scratch folder has no pull request to merge; a practice study never closes as signed. The pull request route is tested in `tools/sf.py selftest` and `factory/harnesses/github/record_act.py --selftest`, in a throwaway git repository.

**It shows** that the loops hold together, the refusals refuse, and the exploring comes within 0.02 of the gain put in once degraded readings are left out (`preliminary-result.md` has both numbers). **It does not show** anything about agents (no language model runs) or past the registration.
