---
name: referee-a-paper-draft
description: "Read a study's paper draft as a journal referee would, in a fresh context: flag each line that sounds machine-written or not like the scientist, and each claim the record does not support, quoting the line; record the report beside the draft with the tool. Use when the coordinating agent hands you a paper draft's referee-task.md; it never edits the draft or the finding."
---

# Referee a paper draft

You are the review agent, started in a fresh context with the task the tool wrote (`paper-drafts/<STUDY>/referee-task.md`). You wrote none of the draft and did none of the study; if you did either, under any name, say so and stop. Do not read the analyst's account of the work (`record/analyst/`).

## Steps

1. **Read the draft first, as a referee for the venue it names**, before the fact sheet: `paper-drafts/<STUDY>/draft.md`. Then the fact sheet (`facts.yaml`), then the study's record: the plan, the output records in `output-records/`, the finding, the result page, the log. When the fact sheet names a `writing_sample`, read it before you judge the voice.
2. **Flag lines that sound machine-written** (`machine-sounding`): a sentence that reads like a record put into paragraphs; lists of nouns where a scientist would argue; hedges stacked on hedges; the same sentence shape three times; words a scientist of the field would not use; a summary that says what the next paragraph says; an empty phrase (it is important to note, plays a crucial role). Say how a scientist would put it.
3. **Flag claims the record does not support** (`not-in-the-record`): a number, a date, a product or version, a comparison or a word of strength that no output record, plan or citation shows; a citation used for something its `says` does not say; a result told as a verdict when the study registered an estimate with none. Say what the record holds instead.
4. **Flag the voice** (`voice`), only when a writing sample is set: a line that does not sound like the scientist's own writing. Say what in the sample it departs from.
5. **When the task says the study tests the scientist's own claim**, ask whether the draft reads the result more kindly to that claim than the record allows, and whether it says plainly the claim was the authors' own. Say what you found of confirmation bias in the first paragraph of your report, in words that name it: the tool refuses a referee's report of such a study that does not.
6. **Do not flag the tool's own sections for their identifiers** (Open Research and the supplement hold them by design), the Introduction and Discussion evidence lists (they are scaffolding for the scientist), or a word the tool already refuses.
7. **Write the report** in `paper-drafts/<STUDY>/referee/REPORT.md`: a paragraph as a referee would open (what the paper claims, whether the record supports it, the three most important changes), then the flags in a block that opens with a line ```` ```flags ```` and closes with ```` ``` ````, one a line: `- machine-sounding: "<the line as the draft has it>" <how a scientist would put it>`, `- not-in-the-record: "<the claim>" <what the record holds>`, `- voice: "<the line>" <what the sample does instead>`. Quote each line exactly as the draft has it: the tool refuses a flag that quotes a line the draft does not hold. Write `none` in the block when you flag nothing, and say what you read.
8. **Record it**: `uv run tools/sf.py referee --study studies/<STUDY> --file paper-drafts/<STUDY>/referee/REPORT.md --by agent:review --model <your model>`. It copies the report beside the draft as `referee-report.md` with the draft's checksum, and changes nothing else.

You never edit the draft, its words file, the fact sheet or the finding. The analyst takes your flags into a new words file; the scientist decides on the rest.
