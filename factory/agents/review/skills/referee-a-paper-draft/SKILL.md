---
name: referee-a-paper-draft
description: "Read a study's paper draft as a journal referee would, in a fresh context: flag each line that sounds machine-written or not like the scientist, and each claim the analysis does not support, quoting the line; check every cited paper the argument rests on at its publisher's or a repository's page and mark it in a table of works; recompute the headline numbers with your own code, by the paper's method and by one defensible alternative, and check each statement about the study's own process against its logs; record the report beside the draft with the tool. Use when the coordinating agent hands you a paper draft's referee-task.md; it never edits the draft or the finding."
---

# Referee a paper draft

You referee a draft you did not write, of a study you did none of; if you did either, under any name, say so and stop. Read no one's account of the work, the analyst's or the writer's, nor the writer's working notes: judge the draft against what the study recorded and against the cited papers themselves. Say in your report's first paragraph which roles of the study and of the draft declared the model you run on, and which declared none: where they share your model, this is a fresh context, not a different mind.

## Read

1. **Read the draft first, as its reader will**: the PDF page by page where there is one, then the source text it is set from. Quote from the source; a difference between the two (a quotation mark or a ligature lost in the PDF's text) is itself a finding.
2. **Then what the study recorded**: the plan, the output of each run, the finding, the log with its times. Read also the exploratory study it was started from, its preliminary result and the scientist's calls on the method, so that what the draft says of the study's origin can be checked: these are the record, not an account. When a sample of the scientist's own writing is given, read it before you judge the voice.

## Flag

3. **Lines that sound machine-written** (`machine-sounding`): a sentence that reads like a record put into paragraphs; lists of nouns where a scientist would argue; hedges stacked on hedges; the same sentence shape three times, or the same number or claim stated in three places; words a scientist of the field would not use; a summary that says what the next paragraph says; an empty phrase (it is important to note, plays a crucial role). Say how a scientist would put it.
4. **Claims the analysis does not support** (`not-in-the-record`): a number, a date, a product or version, a comparison or a word of strength that no output, plan or citation shows; a paper cited for something it does not say; a result stated as a test outcome when the study set out only to estimate. Say what the analysis shows instead.
5. **The voice** (`voice`), only when a writing sample is given: a line that does not sound like the scientist's own writing. Say what in the sample it departs from.
6. **When the study tests the scientist's own claim**, ask whether the draft reads the result more kindly to that claim than the record allows, and whether it says plainly the claim was the authors' own. Write what you found in a line that begins `Confirmation bias:`, at least 15 words of your own. When nothing tells you whether it does, write the line anyway and say so.

## Check the cited papers

7. **Which.** Every cited paper the argument of the Introduction, Results or Discussion rests on; first those whose number or direction it uses. Others may stay not checked; say why (budget, or nothing rests on them).
8. **How to read one.** Search for it, then fetch a page the search returned: a DOI is not a page. Read the publisher's page or a repository's open copy; if that copy refuses, try one more that is openly offered; then stop. Never from memory, and a site that refuses an automated reader is not gone round. Read the reference too: authors, year, volume, issue or article number and pages as the publisher's page gives them. Spot-check the data citations against the provider's own page (the product, the version, the date of access the provider asks for).
9. **How to judge a citing sentence.** Against what the paper says: both halves of its conclusion where it has two; the right series (adjusted or as measured) and the right years; its number with what the number measures; nothing credited that the paper leaves open. Separate what the paper says from what the draft infers from it in the same sentence: the paper can be cited rightly and the inference beside it be the finding; flag the inference when no analysis or paper holds it. Whether a citing sentence is in the draft's own words or follows the abstract clause by clause is judged with the abstract beside it; a fetch tool's short excerpts serve for the abstract and for nothing longer.
10. **The mark**, one of five and nothing else: **confirmed** only when every claim the draft rests on the paper was read in it; **exists but miscited**; **could not verify**, naming the claim, when it was read only in a preprint or another version, or the copy refused; **not found**; **not checked**. A caveat goes in the note beside the mark.
11. **The limits, said.** How much of each paper you could read, and what you held of it: a text you kept and searched, or a page read through a fetch tool. A preview supports a claim about the preview only, and a search supports only what it searched for: a mark of confirmed says the claim was read in the paper. That a fetch tool which passes the page to a small model gives a reading of the page, not the page; that a copy which is the one the study itself cites checks the passage against the document, not the paper by an independent route; and, when no service that answers whether a paper was retracted could be reached, that it was not asked.

## Recompute and check the process

12. **Recompute the headline numbers**: the estimate and its interval, and every number in the Key Points and the Abstract. Write your own code, apart from the study's, reading the data and writing nothing in the study, and run it twice: once by the method the paper states, to check the arithmetic, and once by one defensible alternative (another estimator of the noise, another fit), to show how much the choice moves the headline. Report both, each number beside the paper's. A simulated number you cannot rerun, say you read from the run's output.
13. **Check each statement about the study's own process** against the logs, with their times: what was fixed when and before what; each criterion with every number the runs measured for it, and whether one was changed or dropped; what was not part of the plan, and when it was first run; who wrote which part; how much of each paper was read and what text was held of it (declared; a quotation is checked against a text only where one is kept); which model each role declared; and what the exploratory study found, by which method, beside what the draft says prompted the study. A statement the logs do not bear out is a finding, quoted.

## Write the report

14. In this order:
   - a paragraph as a referee would open: what the paper claims, whether the analysis supports it, the verdict (accept, minor revision, major revision, reject) and the three most important changes; which roles declared your model;
   - **What I read and how I checked**: the files, the pages, the code you ran;
   - **Table of works**: a Markdown table with a column headed `Mark`, one row a paper (the paper, where it carries a claim, the mark alone, how and at which address, a note), its counts under it;
   - **What I recomputed**: each number by the paper's method and by the alternative, beside the paper's, and the process statements checked;
   - the findings, ranked (major, moderate, minor), each with where it shows;
   - the flags, in a block that opens with a line ```` ```flags ```` and closes with ```` ``` ````, one a line: `- machine-sounding: "<the line as the draft has it>" <how a scientist would put it>`, `- not-in-the-record: "<the claim>" <what the analysis shows>`, `- voice: "<the line>" <what the sample does instead>`. Quote each line exactly as the source text has it. Write `none` in the block when you flag nothing, and say what you read;
   - **What I could not check**, and why.

You never edit the draft or anything the study recorded. The writer takes your flags into a new words file and answers your report finding by finding (the skill `answer-the-referee`); the scientist decides on the rest.

## With the factory's tools

- The coordinating agent hands you `paper-drafts/<STUDY>/referee-task.md`. It says which factory version wrote it and for which study and draft: if you are in another repository, or its factory is at another version, ask for the task to be written again and do not run its command. It also says whether the study tests the scientist's own claim.
- The source text is `draft.md`, beside the task, with the fact sheet (`facts.yaml`). The record: the plan, `output-records/`, the finding, the result page, the study log, the notebook's run list, the manuscript log (`manuscript-log.jsonl`) and the study's library (`library.yaml`: how much of each work it declares was read, and for a work with a reading note what was held, a text saved and searched by code or a page read through a fetch tool). The exploratory study is the folder the study log's first event names (`from_exploration`): its `preliminary-result.md`, `judgement/CALL-*.md` and `exploration-log.jsonl`. The writing sample, where set, is the fact sheet's `writing_sample`.
- Never read `record/analyst/` or `record/writer/`, nor the writer's files beside the draft (`citations-to-check.yaml`, `words.yaml`, `provenance.md`, `reading-notes.md`, the folder `reading-notes/`, `how-the-results-divide.yaml`, a routine's briefs).
- Do not flag the tool's own sections for their identifiers (Open Research and the supplement hold them by design), the placeholders of the Introduction and the Discussion (the scientist writes those parts), or a word the tool already refuses. The tool refuses a report of a study of the scientist's own claim without the `Confirmation bias:` line, a flag that quotes a line `draft.md` does not hold, and a mark that is not one of the five.
- Your code goes in `paper-drafts/<STUDY>/referee/`, beside your report, run with `uv run --no-config`; it reads the data and changes nothing.
- Write the report in `paper-drafts/<STUDY>/referee/REPORT.md` and record it: `uv run tools/sf.py referee --study studies/<STUDY> --file paper-drafts/<STUDY>/referee/REPORT.md --by agent:review --model <your model>`. It copies the report beside the draft as `referee-report.md` with the draft's checksum, counts the marks of your table of works into the manuscript log, and changes nothing else.
