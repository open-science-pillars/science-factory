# The writer: from a finding to a paper

The writer is the fifth agent (`factory/agents/writer/`, `agent:writer`), added at factory version 0.54.0. It writes the paper a study supports, after the finding and outside the record, and it never edits the finding. It is a separate agent because a paper is revised for weeks after the sign-off, by people other than the analyst, and needs a memory and a log of its own: the manuscript log.

What it is handed, by the analyst through the coordinating agent:
- the **fact sheet** the tool draws from the record (`facts.yaml`): every number at the page's digits, the dates in words, the data's products and versions, who did what;
- the **figures** with the output records they come from, and the variations the notebook logged, each with its own output record;
- the **decisions and judgement calls**, in your words, from the exploratory study the study came from;
- the **study's library**, each work with the role the analyst proposed ([the library](LIBRARY.md)).

## The flow

Five skills, in order. Each step is a command of `sf.py manuscript` (or `sf.py paper-draft`), and each is recorded in the manuscript log.

| Step | The skill | What you do | The command |
|---|---|---|---|
| 1 | `place-the-literature` | read the list of roles it proposes, one line a work, and confirm them all or change a line | `manuscript place --file`, then `--confirm` with your words |
| 2 | `plan-the-figures` | read three or four figures, each a one-sentence message and the records it is drawn from, and approve or change the plan | `manuscript figures --file`, then `--approve` with your words; `manuscript draw` |
| 3 | `draft-from-facts` | nothing yet: the writer drafts | `paper-draft --words` |
| 4 | `check-the-citations` | nothing: each sentence that credits a work is read against its passage | `manuscript check-citations --list`, then `--file` |
| 5 | `revise-with-you` | write the Introduction and the Discussion, edit anything, and commit each round in git; co-authors the same | `manuscript revise`, then `paper-draft --words` again |

Refereeing stays with the review agent, in a fresh context (`sf.py referee`, the skill `referee-a-paper-draft`).

**The figures are drawn only from output records.** A figure's sources are an output record of the study (checked against the study log's checksum), a variation the notebook logged with its own output record (said in the caption to be not preregistered), or a passage of a work in the library for a published number (the number must be in the passage as the work gives it). The tool writes each figure's data from exactly the values the plan names, and runs the writer's script in the sandbox with that file and nothing else. A figure that needs a number no output record holds is refused: the plan says what analysis would produce it, and the analyst runs it in the notebook before the plan is approved.

**The draft around its figures.** With an approved plan, Results is one paragraph per figure, in the plan's order, each beginning with what its figure shows; the tool refuses a paragraph whose first sentence does not name its figure. The genre `trend-detection-letter` (the setting `outputs.paper_draft.genre`) also asks for the plan before any prose, keeps Methods to what a reader needs to judge the figures (at most four paragraphs, the preregistration in exactly one), and puts the process in the Supporting Information: the simulation study in full, how a test became an estimate, and the sensitivity analyses that were not preregistered. Seeds, checksums and identifiers stay in Open Research, as before. The abstract and the key points are written last, from Results.

**Repetition.** A phrase of six words or more used three times in the writer's words is refused. A sentence of the abstract, the plain-language summary, a key point or the conclusions that is mostly a Results sentence is flagged and recorded with the draft.

## Where each paragraph came from

The manuscript log records an origin for each paragraph, and for each sentence that cites something. Nobody tags anything by hand: the origins come from the differences between versions of `draft.md`. The writer's versions are kept by the tool (`paper-drafts/<STUDY>/versions/`); yours are found in git, one for each commit that changed the draft, with git's author and time. An edit you have not committed is refused, because only git says who made it and when.

| Origin | What it means | What is recorded |
|---|---|---|
| **drafted from facts** | first seen in a version the writer wrote | the writer, its model as declared, the time, and the places in the fact sheet that hold the paragraph's numbers |
| **edited by you from a draft** | first seen in a version of yours, close to a paragraph the writer drafted | git's author and time, and the draft it was edited from with its facts |
| **written by you** | first seen in a version of yours, close to nothing before it | git's author and time |
| **from a work** | a sentence that credits a work of the library (beside its paragraph's origin) | the library entry, and the passage the citation check named |

The writer never rewrites a paragraph of yours (written by you, or edited by you from a draft) without asking: its next draft is refused unless each of your paragraphs stands word for word, or you said it may change, which it records with your words (`--rewrite-yours` with `--told-by` and `--in-words`). What you write in the Introduction and the Discussion is carried into every later version.

The **AI-use statement** is computed from these origins at each draft: how many paragraphs were drafted from facts by the writer (with its model, as declared), how many you edited from a draft, how many you wrote, and how many sentences that credit published work were checked against their passages. `sf.py manuscript revise` writes the table of origins to `provenance.md` beside the draft.

## The manuscript log

`paper-drafts/<STUDY>/manuscript-log.jsonl`, chained by hash like the study log; `sf.py manuscript check-log` checks it, and every command that reads it refuses a line changed, taken out or put in. Its events: `literature.proposed`, `literature.confirmed`, `figures.planned`, `figures.approved`, `figure.drawn`, `skeleton`, `written`, `version.yours`, `citations.checked`, `provenance`, `refereed`. Like the paper draft, it is outside the study and its record: nothing in it changes the finding, and a study repository decides for itself whether to commit `paper-drafts/`.

## What is not held

That a paragraph's origin is right when a person pastes the writer's words into a commit of their own (it reads as written by you), or edits outside `draft.md`: the `.tex` is written from the Markdown at each draft, so an edit made only in the `.tex` is neither read for origins nor kept; edit `draft.md`. That the writer's judgement that a passage supports a sentence is true: the tool checks the passage's checksum, the numbers and that the two share words, and the referee reads the rest. That a figure's script draws its data faithfully: it sees only that data, and the reader sees the figure. [What is enforced](WHAT-IS-ENFORCED.md), rows 1.101 to 1.107, is the statement.
