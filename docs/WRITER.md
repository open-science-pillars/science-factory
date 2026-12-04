# The writer: from a finding to a paper

An agent, the writer (`factory/agents/writer/`), drafts the paper a study supports, after the finding and outside the record. It never edits the finding. The analyst hands it the fact sheet the tool draws from the record, the figures with the output records they come from, your decisions and judgement calls in your words, and the study's library.

## What you do

| Step | What the writer does | What you do |
|---|---|---|
| 0, finding the literature | searches for the works a paper of this kind cites and the library lacks (a data citation for every product used, the main prior results for and against, the sources of the method, a review, preregistration), reads each, and proposes it with its kind, how much of it was read and its passages | confirm the list, or say which you do not want; say which data products the study used when the list has them wrong |
| 1, the literature | proposes a role for every work of the library, and what each work concludes, one line from a passage | confirm it all at once, or change a line |
| 2, the figures | proposes three or four, each with the one sentence a reader should take from it and the output records it is drawn from; for a value taken from a work, what it measures | approve or change the plan |
| 3, the draft | writes Results a paragraph per figure, Methods with only what a reader needs to judge them, the process in the Supporting Information, the abstract last | nothing yet |
| 4, the citations | reads each sentence that credits a work against the passages it relies on and what the work concludes | nothing; the referee reads them again |
| 5, your rounds | drafts again after each round, around your text | write the Introduction and the Discussion from `notes-for-the-authors.md`, edit anything in `draft.md`, and commit each round in git |

A figure that needs a number no output record holds waits until the analyst has run the analysis that gives it; the tool runs that analysis's code again itself before its numbers go into a figure. The tool draws each figure itself, from the plan, with a few kinds of mark (points, lines, intervals, reference lines, labelled rows), every value taken from the records by name. A figure drawn by the writer's own code instead says so in its caption: "drawn by free code, values not checked". In the PDF each figure sits right after the Results paragraph that names it, never in another section, with a caption of at most 60 words that stands on its own. The last lines of that paragraph and the figure share a page: a paragraph may begin on the page before. A figure is set no taller than 0.55 of the page, and one much taller than wide is flagged. A Results paragraph puts its finding first and names its figure in that sentence, "(Figure 1)"; one that begins "Figure 1 shows" is flagged.

A figure that sets your value beside a published one draws each with its interval, where your output record or the work's passage holds one, and says what the published value measures (which series, adjusted or as measured, which years); you approve that wording with the plan. Where no output record holds an interval for your value, the tool says so when the plan is recorded, with what analysis would record it, and the caption must say none is shown. Set `outputs.paper_draft.genre: trend-detection-letter` for a letter on whether a trend has changed: it asks for the figure plan first, keeps Methods to four paragraphs with the preregistration in one, and puts the process in the Supporting Information.

## What the draft holds, and what it leaves out

The draft is a paper, not the record in paragraphs. The Introduction and the Discussion each show one marked line until you write them; the evidence the record holds for them (your question and reasons, each work with its passage, the caveats, the sensitivity analyses, what would settle it) is in `notes-for-the-authors.md`, beside the draft and never in its PDF. That file also lists what the checks of the literature flag, for you to answer, and the works whose retraction could not be asked. The writer's words and the tool's own text print no name of a field the record holds, no message of a tool and no error in the forms the tool knows: it refuses them, in the LaTeX too. In your own text the same is a flag, never a refusal. A sentence that repeats words in a row of a library passage outside quotation marks is read by its ordinary words, since a name or an acronym is no copy: in the writer's words eight or more are refused and six or seven are a flag, and in yours any such run is a flag. A name or a standard phrase of the field may stand: tell the writer once, with your reason (`library find --answer copied`), and the flags end for the paper. Open Research names the data, the code and the plan in prose, each with one DOI or link, or a marked place for the link you give; the seed, the checksums and the identifiers are one table at the end of the Supporting Information, where the plan's own sentences are put into a paper's words.

**Preregistered** is a word for a plan whose approval is public and time-stamped (standing `approved and checked`). Where it is not, the tool's sentences say that the plan was fixed and checksummed before the later data were read and has not been deposited where a reader can check, and the word preregistered in your title, key points or abstract is a flag: deposit the plan and tell the writer where (`library find --answer preregistered`), or use the other words. Your answer ends the flag and changes what the tool says: the fact sheet carries it, and the sentence for Methods and Open Research say that the plan is deposited where a reader can check that date, as the authors state, in place of saying that it is not. The tool does not check the deposit, and the link is still yours to give, at the marked place in Open Research. The fact sheet lists each figure and analysis that was not part of the plan, so that Methods says it once. Every number is rounded by one rule, half up on the number as recorded, and a unit the record writes as C is printed °C.

A letter cites more than the three or four works an analysis relied on. The genre says which kinds of work it expects and roughly how many (a trend-detection letter, 15 to 30). The writer finds them ([finding the literature](LIBRARY.md#finding-the-literature)) and says how much of each it read; the range is what is usual, never a number to reach. A product the study used without a data citation refuses the draft, with the way out named when the list of products is wrong, and a kind that is missing is a flag you answer.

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

The Use of AI statement in the draft is a few plain sentences computed from these origins: what the agents did, which parts you wrote or edited as your committed versions show, who checked the sentences that credit a work and how much of each cited work was read, and that model names and authorship are as declared, not verified. The citation check writes it again with its count only while the paragraph is the tool's own: once you have changed it, it stands, at the citation check and in every later draft, and each tells you the count the tool's own statement would now give. `sf.py manuscript revise` lists every part with its origin, and the counts, in `provenance.md`.

## What is not held

- That git's author is who wrote an edit: it is what git was told. The writer is told never to commit or set git's author; nothing stops it, and an agent's commit under your name would count its words as yours. The manuscript log keeps each commit's author and committer, and whether it is signed, for you to read.
- That a passage supports the sentence that cites it, beyond the numbers it gives, the words the two share and the direction of what the work concludes: the writer judges it, and the referee reads it again. A sentence that turns a work's conclusion around without a word of increase, decrease or no change is left to the referee too.
- That the line a work concludes is a fair reading of it: the scientist confirms it, from the passage it rests on.
- What a figure drawn by free code shows: it is marked so in the image itself, at the end of its caption, in the manuscript log and in the referee's task, and the referee checks it. A figure the tool drew shows only its records' values, with two gaps: a sign or a number written into a category's label, and a notebook variation whose code writes or derives a constant (it reproduces, so it is drawn). Both are deliberate acts; the factory's protections stop honest mistakes and an agent's slips, not forgery, and the referee reads for these.
- That a work the writer found says what its passage says, and was read as much as the list says: you confirm the list, from the address, how much was read and the passages it gives for each, and the referee reads them again. A DOI that is another paper's, or that nobody registered, is refused; a work with no DOI is checked against nothing.
- That what a published value is said to measure in a comparison is what it measures: you approve the wording, and the referee reads the work.
- That a plan you say is deposited is: your answer is recorded as you gave it.
- What each page of the PDF shows under a journal's own class: the tool sets each figure after its paragraph, one self-test compiles the plain class where TeX is installed, and the writer is told to view every page.

[What is enforced](WHAT-IS-ENFORCED.md), rows 1.101 to 1.107 and 1.113 to 1.119, says what each command holds, the manuscript log and the sandbox included.
