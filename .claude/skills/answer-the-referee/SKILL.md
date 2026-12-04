---
name: answer-the-referee
description: "Revise a paper draft against a referee's report, finding by finding and flag by flag: answered (where), partly (what is left and why) or not (why); nothing claimed that the record does not show; the scientist's own paragraphs revised only with their word; the checks run again. Then write a response beside the draft that a scientist could send with the revision, its table first, ending with what a next referee should look at first. Use when a referee's report on the draft is handed back; it never edits the finding."
---

# Answer the referee

A response to a referee is read beside the revised paper, line by line. One "done" that the paper does not show costs more than an honest "not done, because". Answer every finding, and claim no more than the revision holds.

## Steps

1. **List what the report asks.** Read it whole, then number every finding as the report numbers it, and every flag by the line it quotes; a flag that repeats a finding is answered with it, listed under the finding, and only the flags that are flags alone get rows of their own. Mark where each falls: your words, the scientist's words, or the text the tools write; that split decides the revision. Sort each: what the record or the works can answer (a wording, a number, the missing half of a conclusion, a date, a statement about the study's process); what needs an analysis the record does not hold (say which; it is run outside the plan, by whoever runs analyses, and the paper says so); what is the scientist's to decide (the framing, the venue, whether a new study is the better answer); and what you will not do, with a reason a referee would accept.
2. **Check each finding before acting on it.** A referee can be wrong. Read the line it quotes, the record it names (the log entry, the output record, the run list with its times) and the work it cites, at the address it gives or in an open full text you read yourself. Where the referee is wrong, say so with the evidence. Where the referee could not reach a passage, read it at the address the study's library gives and quote it in the response, saying it is the same copy the paper used. A finding whose cause is the tools (a font, a table's place, a line the tools write) is answered "partly: the tools'", and goes to whoever maintains them; do not work round it in the text.
3. **Revise.** A process statement takes the log's times and words; a number comes only from an output record; a work is credited only for what you have read it to say, both halves. The paragraphs the scientist wrote or edited (the Introduction and the Discussion, usually) are theirs: for a finding that falls in one, put the referee's words and the change you would make to them in one message, and revise only with their word; until then the finding is answered in part, "put to the scientist".
4. **Run the checks again**: every citing sentence against the passage it rests on, the draft held to its works, the record of the draft's versions. Read the compiled paper page by page as images: each figure beside its paragraph, nothing struck through, no field name or tool message.
5. **Write the response**, beside the draft, for a scientist to send with the revision:
   - first a table, one row a finding: number, the finding in a few words, **answered**, **partly** or **not**, and where it is answered and what is left; the flags in a row or two of their own (how many were taken, and each one not taken with why);
   - under the table, a short paragraph for each finding the table cannot carry: what changed (the new words, where short), what is left and why, and where the referee was wrong, with the evidence;
   - last, **For the next referee**: what to read first (the changes most likely to have brought a new error, the claims resting on works read only as an abstract, what could not be verified and why).

   Say which model revised the draft, and whether it is the referee's. "Answered" only where the revised paper shows it; flags taken are not findings answered. Write in plain words, without thanks or flattery; the scientist adds their own voice before sending it.

## With the factory's tools

- The flags and the findings that fall in your words go into a new words file, then `uv run tools/sf.py paper-draft --study studies/<STUDY> --by agent:writer --model <your model> --words <your file>`. A paragraph of the scientist's is rewritten only with their word: `--rewrite-yours "<its first eight words or more>" --told-by "<their name>" --in-words "<what they said>"`.
- The citations again (the skill `check-the-citations`), then `uv run tools/sf.py paper-draft --study studies/<STUDY> --by agent:writer --model <your model> --check` and `uv run tools/sf.py manuscript check-log --study studies/<STUDY>`.
- A number the record lacks is asked of the analyst through the coordinating agent; a work the library lacks enters through the skill `find-the-literature`, a passage through `sf.py library passage`.
- The response is `paper-drafts/<STUDY>/response-to-referee.md` (for a second report, `response-to-referee-2.md`). Record it once the revised draft is written: `uv run tools/sf.py manuscript respond --study studies/<STUDY> --by agent:writer --model <your model>` (`--report referee-report-2.md` for another than the last). The manuscript log keeps it by its checksum with the report it answers and the draft as it stands; the tool judges none of it. Until then `paper-draft --check` flags the report as having no response.
