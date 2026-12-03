# The writer: from a finding to a paper

An agent, the writer (`factory/agents/writer/`), drafts the paper a study supports, after the finding and outside the record. It never edits the finding. The analyst hands it the fact sheet the tool draws from the record, the figures with the output records they come from, your decisions and judgement calls in your words, and the study's library.

## What you do

| Step | What the writer does | What you do |
|---|---|---|
| 1, the literature | proposes a role for every work of the library, and what each work concludes, one line from a passage | confirm it all at once, or change a line |
| 2, the figures | proposes three or four, each with the one sentence a reader should take from it and the output records it is drawn from | approve or change the plan |
| 3, the draft | writes Results a paragraph per figure, Methods with only what a reader needs to judge them, the process in the Supporting Information, the abstract last | nothing yet |
| 4, the citations | reads each sentence that credits a work against the passages it relies on and what the work concludes | nothing; the referee reads them again |
| 5, your rounds | drafts again after each round, around your text | write the Introduction and the Discussion, edit anything in `draft.md`, and commit each round in git |

A figure that needs a number no output record holds waits until the analyst has run the analysis that gives it; the tool runs that analysis's code again itself before its numbers go into a figure. The tool draws each figure itself, from the plan, with a few kinds of mark (points, lines, intervals, reference lines, labelled rows), every value taken from the records by name. A figure drawn by the writer's own code instead says so in its caption: "drawn by free code, values not checked". Set `outputs.paper_draft.genre: trend-detection-letter` for a letter on whether a trend has changed: it asks for the figure plan first, keeps Methods to four paragraphs with the preregistration in one, and puts the process in the Supporting Information.

## Your text

Edit `draft.md` and commit it (`git add paper-drafts/<STUDY>/draft.md`, then `git commit -m "my edits"`). Until you commit, the writer stops: git is what says who made an edit and when. Once you have committed a round, the writer's next draft is merged into yours, block by block: the title, the authors line, each paragraph, caption and list item you wrote or changed stands word for word in its place, the tool's own sections included, and a paragraph you deleted is not put back, moved or merged into another; a sentence of yours the writer copies into its own paragraph still counts as yours. The writer changes a block of yours only when you say so, which it records with your words. Do not edit `draft.tex`: the tool writes it from `draft.md`, and refuses to go on while it differs, so that an edit there is not lost.

## Where each part came from

Nobody tags anything by hand: the origins come from the differences between all versions of the draft, the writer's and yours.

| Origin | What it means |
|---|---|
| **drafted from facts** | the writer wrote it as it stands, from the fact sheet |
| **edited by you from a draft** | its sentences come mostly from the writer's: you changed words, split, merged or moved them |
| **written by you** | most of its words are in sentences that are new |
| **from a work** | a sentence that credits a work of the library, with the passages it relies on |

The Use of AI statement in the draft is computed from these counts, over the title, paragraphs, key points, list items and captions, and says that the writer checked its own citations and which figures the tool drew. `sf.py manuscript revise` lists every part with its origin in `provenance.md`.

## What is not held

- That git's author is who wrote an edit: it is what git was told. The writer is told never to commit or set git's author; nothing stops it, and an agent's commit under your name would count its words as yours. The manuscript log keeps each commit's author and committer, and whether it is signed, for you to read.
- That a passage supports the sentence that cites it, beyond the numbers it gives, the words the two share and the direction of what the work concludes: the writer judges it, and the referee reads it again. A sentence that turns a work's conclusion around without a word of increase, decrease or no change is left to the referee too.
- That the line a work concludes is a fair reading of it: the scientist confirms it, from the passage it rests on.
- What a figure drawn by free code shows: it is marked so in the image itself, at the end of its caption, in the manuscript log and in the referee's task, and the referee checks it. A figure the tool drew shows only its records' values, with two gaps: a sign or a number written into a category's label, and a notebook variation whose code writes or derives a constant (it reproduces, so it is drawn). Both are deliberate acts; the factory's protections stop honest mistakes and an agent's slips, not forgery, and the referee reads for these.

[What is enforced](WHAT-IS-ENFORCED.md), rows 1.101 to 1.107, says what each command holds, the manuscript log and the sandbox included.
