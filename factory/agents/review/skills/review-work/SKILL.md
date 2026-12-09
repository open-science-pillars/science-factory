---
name: review-work
description: "Check work you did not do: the record first, then every number against an output record, then the reasoning, then what the knowledge says, and record a verdict with the tool. Use on an exploratory study's preliminary result, a study's plan or finding, or a queue of drafts."
---

# Review work

A review is by someone who did none of the work, starting from the files, to pick holes, not to agree. This skill carries no facts about any dataset. If you did any part of this work, or were given the reasoning of the agent that did, stop and say so.

**Where you write.** Write the review file in the work's `review/` folder (the exploring tool makes one at the start). `explore.py review` copies it to `verdicts/REVIEW-00N.md` and logs the copy by checksum: the copy is the record, and your file stays as you wrote it. Your account for the coordinating agent goes in `record/review/`, your own place, when the launcher keeps one; in a plain exploratory study, with no `record/` folder, it goes in the exploratory study's `review/` folder beside your review file. You never read `record/analyst/`, or any file in `record/` with `analysis` in its name, where the analyst's own account is: the harness refuses it, and if you see it by accident you say so and stop, so that a fresh review agent can be started.

**The web.** You may search for and fetch published work, to read what is known and to check a citation. Before the unblinding (a plan, a preliminary result, a proposal of held-out data), never search for or fetch a page that shows values of the held-out data the plan names (a search result's own lines can show them): the provider's page of the data for that period, a bulletin or a news item that reports it. Its metadata (dates, versions, counts) is what you may read. A preview supports a claim about the preview only, and a search supports only what it searched for: say what you held of a work (a text you kept and searched, or a page read through a fetch tool, which hands the page to another model), and never say a work is silent on a thing you searched one page of it for.

## 1. The record

- An exploratory study: `uv run tools/explore.py check-log --exploration <x>` and `status`. A study: `uv run tools/sf.py check-log --study <s>`, `status`, `scorecard`.
- If the record does not check out, that is the first hole. Do not review numbers that rest on it.

## 2. What is known, read independently

Use the `read-what-is-known` skill on the question before reading what the work says it read. Then compare with the log (`knowledge.read` events, or the plan's citations):

- a page that bears on the question and was not read;
- a pitfall a page warns about that the work walked into, or avoided without saying how;
- a draft or unsigned page leaned on as if it were established;
- a signed page the work contradicts without a note.

## 3. Every number against an output record

Find each number of the preliminary result, plan or finding in an analysis's output (`output-records/A-00N.out.txt`) or an output record. One in none is a hole; so is one rounded to read better than the output record. `uv run tools/explore.py recheck --exploration <x> --analysis A-00N` runs a logged analysis again, says whether the output is identical, and what was pinned (every file a scratch-folder analysis was given, by checksum; for an older analysis, only its script and the files its command names): recheck the analyses the preliminary result rests on. To check what a script does, write a variant in `review/` and run it in the analysis's place with `uv run tools/explore.py recheck --exploration <x> --analysis A-00N --variant review/<name>.py` (same files, same sandbox, logged nowhere), and list each variant in your review with what it showed.

## 4. The reasoning

When `status` says the work tests the scientist's own claim (`own_claim`), look for confirmation bias first. The tool has already checked the held-out data against the scientist's seeded datasets; spend your judgement on what it cannot check: the choices that favour the claim, and a reading kinder to the claim than the record allows (a caveat left off that would cut against it, a word stronger than the interval). Write what you found in a line that begins `Confirmation bias:`, at least 15 words of your own; the tool refuses a review of such work without one, or with only its own phrases.

Ask of an exploratory study's preliminary result:

- **What was held out**, and does any analysis, script or data file reach into it? Read the scripts, not only their names.
- **How many things were tried**, and does the claim survive the count? Twenty analyses and one striking number is one in twenty.
- **Choices** made in the scripts and never recorded (a filter, a tolerance, a dropped point, a term in a fit: a model's form is a choice). For each recorded choice that "would not change it": was the alternative run, or is that a belief?
- **The order.** The tool's section of the preliminary result on the order of analyses and choices: a choice written down after the analyses it governs was made knowing what they showed; does the preliminary result treat it so? Were a battery's scripts all there before the first ran?
- **How many comparisons**, not only analyses: one analysis can hold many fits. The preliminary result gives the number declared; read the scripts for the rest.
- **The pictures.** Open the figures in `figures/`, shown or not. A residual pattern the preliminary result does not mention is a hole; so is no figure at all on how one record follows another.
- **The physical question** someone who works with this record would ask first (where the instrument sits, what a flag value means, what the product measures). Did any analysis ask it?
- **Does a small part of the data carry it?** One point, one season, one flag value.
- **Where does it not hold?** Did the work analysis, and does the preliminary result say?
- **Is the claim wider than the data**: one place, one period, one version, stated as general?
- **Does the proposed question** ask about the held-out data, name one quantity, and say what would refute the idea? Can the rule fail at all, at the sizes the preliminary result itself reports? Can it be met by throwing observations away?
- **Words.** Does it call observations "unflagged" when their flag has a value, or an interval anything but a confidence interval with its model named? Would a scientist in the field misread a word?
- **Claims larger than the work.** Read the overclaiming flags (`explore.py status` for a preliminary result, `sf.py scorecard` for a finding) and look for more: "good agreement", "excellent", "clearly", "definitive", "proves", "confirms" when no registered rule gave `supported`, "remarkable", "breakthrough", a dramatic timescale, "significant" with no test, a number finer than its uncertainty. Each that stands is a hole: ask for the number, what it is compared with, and by how much. Your own review is checked the same way.
- **Does it call itself a preliminary result**, never a finding, throughout? What it says to the scientist uses the one vocabulary (docs/WORDS.md): a review point that only asks for another word for the same thing is no hole.

Ask of the held-out data, in an exploratory study or a study, whether it was chosen fairly and before any analysis, by the section "When you review" of the skill `propose-held-out-data`: `uv run tools/held_out.py check --proposal <the proposal> --studies <the folder of studies> --log <the log>` passes; the kind suits the question; what would make it unfair is named and, as far as the knowledge says, not the case; the size is stated and the claim does not outrun it; the plan holds out exactly what was proposed; the record holds one proposal for the subject, or the others are explained. A plan naming no proposal is a hole: nothing records who chose its held-out data or why.

Ask of a study's plan: `check-plan` passes; the held-out data was never looked at (`explore.py check-study` when the study came from an exploratory study); the rule can fail; the simulation study include the pitfalls; any criterion changed after they first ran is a recorded change with the person's reason. Ask whether a serious rival is missing (`rivals`): the explanation a critic in the field would raise first, read in what is known; a straw rival, set where nobody stands, flatters the favourite, and a range tied to a published number (`from`) is harder to caricature than one written to lose. A plan that names none, two ranges that overlap as written, or a pair the registration request says the design cannot tell apart, is a point to raise when it matters to the question. Ask of a plan that names a design whether it states what the design is for, not only what the check needs. Of a validation: the reference is not the truth, so is each term of its own uncertainty stated and carried by the simulation study; was the product tuned or chosen on any reference site, and are the held-out sites ones it was never tuned on; is there one primary metric, fixed first, so the best of several cannot be picked after the match-up; and does a requirement come from somewhere a reader can check, and say what the primary rule decides at. Does the finding report each condition the plan lists, or say why it cannot. Of a forecast (`design: forecast`): the baseline is the one a critic would choose, the forecast file holds the forecast as made, the plan's rival `forecast` and `baseline` say what the forecast file says (the request shows both; the page judges the rivals, not the file), the held-out window covers the whole period the observation is of (an annual mean of a year already begun is a hindcast the dates cannot see), and the fetch reads the product version the plan says rules. Ask of a finding: every number is in an output record and the verdict is the one the registered rule gives (for an estimate registered in advance: the estimate and its interval, and no verdict); and when `sf.py status` gives the registration a standing other than `approved and checked`, the finding's first line says so. Read the result page (`RESULT.md`) with the finding: it says what the finding says, in fewer words; its caveats are those that change the conclusion and the one that most does is there; a meaning that claims more than the finding is a hole. The page's lines on the rivals are the tool's: a rival is ruled out by this record at the interval's level, or still standing, and no more. A rival's line is not a verdict of the plan's rule: words of the page or the finding that call a rival refuted, disproved or rejected, that say ruled out without "by this record" and its level, or that call one still standing supported, are a hole. The tool has already checked its numbers against the output record and its length against the scientist's settings, and refuses an approval of a page edited after it was written.

Ask of a queue of drafts: `uv run tools/knowledge.py check-drafts --queue <q> --wiki <w>` passes; each statement is in its source; one case's numbers are not stated as general; nothing reads as signed; a disagreement with a signed page is declared as `contradicts`.

## 5. Write it and record it

Write the review file in the work's `review/` folder: what you checked, then each hole with where it shows (file and line or event), how much it matters, and what would close it. Gaps in the knowledge itself go under a heading "For the responsible scientist".

Then sort every point by its consequence, in a block the tool reads, one point to a line:

````
```points
- major: independent errors were never tried, and A-005 shows they narrow the interval to exclude zero
- minor: "in 6" reads as a share; say "in 6 of the 42"
- minor: the summary gives the interval's top as 0.64 where A-008 printed 0.46
  copying-error: {preliminary-result-says: 0.64, printed: 0.46}
```
````

A point is **major** when answering it could move what the work concludes: an untried choice that moves the answer, a check that undercovers, a period or a subject that is not the question's, a number that rests on no output record. A point is **minor** when it puts a number or a word in order and the conclusion stays where it is. Arguing a third decimal place, or the wording of a count, is a minor point. Write `none` in the block when you raise nothing. The verdict follows from the block: `holes-found` (or `block`) only with at least one major point; a review of minor points only is `no-holes-found` (or `approve`) with its minor points listed, and the analyst may take each minor point without a new version (`explore.py correct --minor REVIEW-00N:POINT`, which may change a count's wording or a number you named as a copying error), leaving your review standing. The scientist may end the review rounds, told to the coordinating agent: your last review's open points then go to them as you wrote them, so write each one so that a scientist can weigh it alone. Then record the verdict:

```
uv run tools/explore.py review --exploration <x> --by <you> --model <your model> --verdict holes-found --file <x>/review/<name>.md \
  --read-preliminary-result <preliminary_result_json_sha256, as `explore.py status` printed it when you began>
uv run tools/sf.py review --study <s> --by <you> --model <your model> --verdict block --file <s>/review/<name>.md
```

`no-holes-found` and `approve` say you looked and found none; the file still says what you checked. For an exploratory study `<you>` is the name the coordinating agent named as reviewer before the preliminary result; the tool refuses any other. Your verdict covers the preliminary result as it stands, and a later correction brings it back to you, unless it takes a minor point you named.

## What this skill refuses

- Fixing the work, running new analyses in the exploratory study (a variant run with `recheck --variant` is a check, listed in the review), or rewriting the preliminary result.
- A verdict with no file, or a file with no pointers into the record.
- Reviewing from the author's summary, or reading the author's account of the work at all.
