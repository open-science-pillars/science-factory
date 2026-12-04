---
name: plan-the-figures
description: "Propose three or four figures for the paper, each with a one-sentence message and the output records it is drawn from; the scientist approves or changes the plan, as their word told to the agent; a figure that needs a number no output record holds is refused, and the plan says what analysis would produce it. Then the tool draws each from its records alone, with a fixed set of marks. Use after the literature is placed and before any prose."
---

# Plan the figures

A paper in this field argues from its figures: the reader looks at three or four pictures, and the text says what each shows. So the figures come before the prose, and each is planned around one sentence, its message: what a reader takes from it at a glance.

## What a figure may show

Only what an output record holds. A figure's sources are:
- `record:` an output record of the study, by its path (`output-records/held-out.json`), with the `fields` it draws (dotted paths such as `excess.ci_low`; where a key holds a dot, the keys as a list, `[cases, "the edge, 0.05", excess_put_in]`); the tool checks the record against the study log's checksum;
- `notebook:` a variation the notebook beside the studies logged, by its label, with `fields` inside its own output record (`record.years`): the analyst logs it with `registered.log_variation(..., record=..., inputs=[...])`, which names the record, the code and the files the code read by checksum and chains the line to the one before it. Before its record feeds a figure, the tool runs that code again itself, in the sandbox on those inputs, and takes the values from its own run: a line typed by hand, a record its code does not write, or a variation that names no inputs is refused. It is not preregistered, and its caption says so;
- `work:` a passage of a work in the study's library, with `passage` (its place) and `numbers` (each as the passage gives it, sign and all; an uncertainty in brackets is not a number of its own): a published number for comparison, from a passage the scientist confirmed or one your library holds the text of. Say what the numbers measure in `measures` (which series, adjusted or as measured, which years), and give the uncertainty the passage gives beside a number in `plus_minus: {name: value}` (for digits in brackets, the value they stand for: 0.03 for 0.27(3), 0.13 for 1.52(13)), and, where the passage's is one standard error and the study's interval is a 95 percent one, the multiple to draw it at (`plus_minus_times: 2`, the item's label then saying "plus or minus two standard errors"; `plus_minus_times: 1` where the two are already of one kind): the tool then holds `name_low` and `name_high` for the figure to draw.

**A comparison is the figure a referee reads hardest.** Do not set unlike quantities side by side without saying what differs: a rate of a series with El Nino removed, fitted through 2024, is not the rate of the series as measured over nine years, and the label of each value says which it is. A comparison without intervals is not a result: in a panel that sets the study's own value beside a work's, the tool refuses a value drawn without the interval its output record or its passage holds (draw it as an `interval` mark, or as a category with `low` and `high`). Where no output record holds an interval for the study's own value, the tool says so when the plan is recorded, with what analysis would record it: tell the scientist, and either wait for that analysis or say in the caption that no interval is shown.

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
       draw:
         panels:
           - title: "The excess after 2015"
             x_label: "excess warming rate (K per decade)"
             marks:
               - {kind: interval, estimate: excess.estimate, low: excess.ci_low, high: excess.ci_high, label: "this study, 95 percent interval"}
               - {kind: reference, x: after_2015, color: red, style: dashed, label: "Foster and Rahmstorf, {after_2015}"}
               - {kind: reference, x: 0, color: grey}
   ```

   Three or four figures. The message is one sentence of at most 40 words, a claim the figure shows, never a description of its axes; a number in it is one its sources hold.

   `draw` is how the tool draws the figure: one to three `panels`, each with a `title`, `x_label`, `y_label`, `y_scale: log` where it helps, and its `marks`, each one of
   - `points` and `line` (`x`, `y`: fields, or lists of fields; a line may take `points: true`; points may be `style: diamond` or `small`),
   - `interval` (`estimate`, `low`, `high`: an error bar with its numbers beside it),
   - `reference` (`x` or `y`: a field, or 0; a vertical or horizontal line),
   - `categories` (`items`, each with `x` a field and its `label`, and `low` and `high` where the value has an interval, or `bound: lower` (or `upper`) where the source gives the value as at least (or at most) that, drawn as an arrow: one row per item, its value beside it),
   with `label`, `color` (dark, red, grey, green) and `style: dashed` where they help. Every value is a field of the figure's data, by its key; no number is written into a mark, 0 for a reference line apart. A text gives a value as `{field}` or `{field:.2f}`, never as digits. The plan is refused otherwise.
3. **Record it**: `uv run tools/sf.py manuscript figures --study studies/<STUDY> --by agent:writer --model <your model> --file <your plan>`. It writes each figure's data (`figure-data/<id>.json`, exactly the values named) and says which figures wait on an analysis.
4. **Put the plan to the scientist**: each figure's message and what it is drawn from. They approve it or change it; a change means a new plan, recorded again. Record their approval as they gave it: `uv run tools/sf.py manuscript figures --study studies/<STUDY> --by agent:writer --model <your model> --approve --told-by "<their name>" --in-words "<what they said>"`. A plan with a figure waiting on an analysis cannot be approved.
5. **Draw them**: `uv run tools/sf.py manuscript draw --study studies/<STUDY> --by agent:writer --model <your model>`. The tool draws each figure itself, in the sandbox from its data alone, holds every text it shows to that data, sign kept, and records it by checksum with its data.
6. **Only when no mark will do**, a figure may be drawn by free code: `script: figure-scripts/<id>.py` in place of `draw`, a Python file with its own inline dependencies (`# /// script`, matplotlib) that reads `sys.argv[1]` (the figure's data, nothing else) and writes the figure to `sys.argv[2]` as PNG, run in the sandbox. The tool does not check what it shows: the figure is marked "drawn by free code, values not checked" in the manuscript log, in its caption and in the referee's task. Tell the scientist why the marks would not do.

## How a figure reads

One message, one panel where one will do. Label the axes with the quantity and its units. Mark the smallest effect size of interest and the published numbers as lines or points with their names beside them, not in a legend far away. Show each interval as an error bar, never as a band joining intervals that overlap. Keep the colours few and the same across figures.
