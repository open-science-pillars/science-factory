---
name: plan-the-figures
description: "Propose three or four figures for the paper, each with a one-sentence message and the output records it is drawn from; the scientist approves or changes the plan, as their word told to the agent; a figure that needs a number no output record holds is refused, and the plan says what analysis would produce it. Then draw each from its records alone. Use after the literature is placed and before any prose."
---

# Plan the figures

A paper in this field argues from its figures: the reader looks at three or four pictures, and the text says what each shows. So the figures come before the prose, and each is planned around one sentence, its message: what a reader takes from it at a glance.

## What a figure may show

Only what an output record holds. A figure's sources are:
- `record:` an output record of the study, by its path (`output-records/held-out.json`), with the `fields` it draws (dotted paths such as `excess.ci_low`; where a key holds a dot, the keys as a list, `[cases, "the edge, 0.05", excess_put_in]`); the tool checks the record against the study log's checksum;
- `notebook:` a variation the notebook beside the studies logged, by its label, with `fields` inside its own output record (`record.years`): the analyst logs it with `registered.log_variation(..., record=...)`, which names the record and the code by checksum and chains the line to the one before it; a line typed by hand is refused. It is not preregistered, and its caption says so;
- `work:` a passage of a work in the study's library, with `passage` (its place) and `numbers` (each as the passage gives it, sign and all; an uncertainty in brackets is not a number of its own): a published number for comparison, from a passage the scientist confirmed or one your library holds the text of.

A figure that needs a value none of these holds is refused. Do not compute the value yourself: say in `needs_analysis` what analysis would produce it (which data, which method, which output), and the coordinating agent asks the analyst, who runs it in the notebook as a variation with its own output record. Plan it again when the record exists.

## Steps

1. **Read the fact sheet's figures and results, the output records and the notebook's variations**, and the genre the settings name (`outputs.paper_draft.genre`): `trend-detection-letter` asks for the result, where it sits beside the smallest effect of interest and the published estimates, and when the question will be decided.
2. **Write the plan** (`paper-drafts/<STUDY>/figure-plan.yaml` is where the tool keeps it; write yours anywhere outside the study):

   ```yaml
   figures:
     - id: where-it-sits
       message: "The interval includes both no change and the acceleration Foster and Rahmstorf report."
       sources:
         - record: output-records/held-out.json
           fields: [excess.estimate, excess.ci_low, excess.ci_high]
         - work: foster2026
           passage: "abstract"
           numbers: {after_2015: 0.42}
       script: figure-scripts/where-it-sits.py
   ```

   Three or four figures. The message is one sentence of at most 40 words, a claim the figure shows, never a description of its axes; a number in it is one its sources hold.
3. **Record it**: `uv run tools/sf.py manuscript figures --study studies/<STUDY> --by agent:writer --model <your model> --file <your plan>`. It writes each figure's data (`figure-data/<id>.json`, exactly the values named) and says which figures wait on an analysis.
4. **Put the plan to the scientist**: each figure's message and what it is drawn from. They approve it or change it; a change means a new plan, recorded again. Record their approval as they gave it: `uv run tools/sf.py manuscript figures --study studies/<STUDY> --by agent:writer --model <your model> --approve --told-by "<their name>" --in-words "<what they said>"`. A plan with a figure waiting on an analysis cannot be approved.
5. **Write each figure's script** in `paper-drafts/<STUDY>/figure-scripts/`: a Python file with its own inline dependencies (`# /// script`, matplotlib), which reads `sys.argv[1]` (the figure's data, nothing else) and writes the figure to `sys.argv[2]` as PNG. It has no other input: the tool runs it in the sandbox, in a scratch folder holding only the script and its data. Write no number into a plotting call (`plot`, `errorbar`, `axhline` and their kin take values from the data; 0 and 1 stand for indexing), and leave the figure open at the end: the tool reads every text the figure shows, its axes' tick labels apart, and refuses a number its data does not hold (a year, a day of a month and the 95 of a 95 percent interval stand).
6. **Draw them**: `uv run tools/sf.py manuscript draw --study studies/<STUDY> --by agent:writer --model <your model>`. Each figure is recorded by checksum with its script and data.

## How a figure reads

One message, one panel where one will do. Label the axes with the quantity and its units. Mark the smallest effect size of interest and the published numbers as lines or points with their names beside them, not in a legend far away. Show each interval as an error bar, never as a band joining intervals that overlap. Keep the colours few and the same across figures.
