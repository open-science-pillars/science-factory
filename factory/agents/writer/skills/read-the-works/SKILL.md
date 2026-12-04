---
name: read-the-works
description: "Read each work that will carry a claim in the paper in an open full text, with pointed questions one at a time, and write reading notes: what it concludes in your own words (both halves where it has two), what each number worth citing is a number of, at most two short exact quotations, how the paper may and may not use it, and how much was read, said honestly; then one paragraph on how the published results divide once read. Use after find-the-literature and before place-the-literature; never from memory."
---

# Read the works

A citing sentence built from an abstract can be accurate and still unfair: the rate it quotes belongs to an adjusted series, the test it reports fails on the series as measured, the data end two years before the sentence implies. A referee who reads the work finds this. Read each work that carries a claim the way that referee will, before any work is placed or any sentence drafted.

## Which works, and how far

The works that carry a claim come first: those the paper sets beside its result, the results for and against that its argument rests on, the source of its method, and a data paper whose uncertainty it quotes. Read these well, one at a time, before reading the rest thinly (background, a work cited only for a definition). Ten works read well serve a paper better than thirty read thinly; stop adding works before you stop reading them well, and say which works you read thinly or not at all.

## How to read one work

1. **Find an open full text**: the publisher's page where the work is open access; otherwise a repository's copy (an institution's accepted manuscript) or the preprint. Say which version you read: a preprint can lack a sentence the published paper has. A repository's record page often gives the issue, pages and dates a copy does not print.
2. **Never from memory.** What a work says comes from a text you read in this session, at an address you can give. A site that refuses an automated reader (a bot check, an error) is not gone round: no other reader name, no cached or archived copy of the same page. Read another copy that is openly offered, or say you could not.
3. **Ask the text pointed questions, one at a time**, never "summarise this". For each number you may cite: of which series (which record, which version); adjusted or as measured, and if adjusted, what was removed (El Niño, volcanic aerosol, the solar cycle); through which year, and the last month where it matters; what the plus or minus is (one standard error, a 95 percent interval, a 5 to 95 percent range, a spread of models). For each conclusion: does it have a second half (a change on one series and none on another; a result and the caution beside it)? What does the work leave open (a cause, a test it did not run)?
4. **Cross-check every answer that matters a second way**: ask again in other words, read the table as well as the text, or read a second copy, the record page or the authors' own release. Where two readings disagree, say so and which you trust.
5. **Know what your tools give you.** A fetch tool that passes the page to a small model returns that model's reading, not the page: its quotations can be cut short or joined from two places. Treat each answer as a reading to check, mark a quotation that may be a fragment, and say in your notes that the text was read this way. "Read in full" means the whole text was open to the reader and was questioned, not that every sentence passed before you; say how many questions you asked.

## What to write for each work

A short entry in your reading notes, in your own words:

- **Reference**, as the work's own page gives it (authors, year, title, journal, volume, issue or article number, pages, DOI). A field you did not see is left out and named.
- **Read**: how much (the full text, the abstract, an excerpt, the dataset's page), at which address, which version, how many questions; what you could not reach.
- **What it concludes**: two to five sentences, both halves where it has two, and what it leaves open.
- **The questions that matter for this paper**, each answered with where it stands (a table, a section) and how sure you are.
- **Numbers worth citing**, each with what exactly it is a number of: the series, adjusted or as measured, the years, the unit, what its plus or minus is. Arithmetic of your own is marked as yours.
- **At most two short quotations**, exact, each with where it stands, for the sentences a citing sentence will rest on.
- **Fair use**, one or two lines: what the paper may say of it, and what it may not.

## Then: how the results divide

One paragraph after all the works: how the published results divide once read, and what explains the division (whether natural variability was removed, whether the record includes the last years, what quantity was measured, a test against a forecast). Then where this study's design sits among them and what it can and cannot speak to. This paragraph, not the list of works, is what an Introduction is built on. Where a draft exists, add a short list of what should change in its credits.

## What the notes are not

They are not a citation: a sentence of the paper still says what the work found in the paper's own words, with the number and what it is for. A work you read only as an abstract concludes what the abstract says and nothing further. Two works that conclude the same on the same data are not two sides of a debate. The notes go to the scientist with the list of works; they are read by the scientist, not printed.

## With the factory's tools

- The notes go beside the draft, never in it: `paper-drafts/<STUDY>/reading-notes.md`.
- Each reading goes on the work's entry in the study's library, how much and where, as you read it: `uv run tools/sf.py library read <id> --study studies/<STUDY> --by agent:writer --model <your model> --read "full text" --found-at <the address read>` (`--read` is one of full text, abstract, excerpt, the dataset's page). How much of each work was read is then the most any reading declares, in the notes for the authors, the referee's task and the paper's Use of AI statement; nothing checks it, so declare what is true. A reading that found less than the entry says (a work marked full text that you could reach only as an abstract) does not lower how much the work counts as read: tell the scientist, who decides whether the entry or the paper changes.
- A quotation the paper will rest on enters the study's library as a passage, at most 60 words, and at most 300 for the work: `uv run tools/sf.py library passage <id> --study studies/<STUDY> --by agent:writer --model <your model> --at "<section or page>" --text "<the words, as the work has them>"`. A work the library lacks enters through the skill `find-the-literature`.
- What each work concludes, both halves, and its role are proposed next, from these notes, by the skill `place-the-literature`, and the scientist confirms them with the passages.
