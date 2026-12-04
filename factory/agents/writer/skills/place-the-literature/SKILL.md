---
name: place-the-literature
description: "Propose a role for every work of the study's library (method, data, comparison, context, contradicts, background) and what each work concludes, each from a passage, with a reason the scientist can judge, and record their confirmation of all of it, passages included, in one pass, as their word told to the agent. Use after find-the-literature, before the figures and the draft; it never edits the finding."
---

# Place the literature

Each work a study used takes one role, and the role decides where it goes in the paper and what must be said of it ([the library](../../../../../docs/LIBRARY.md)): **method** (Methods: what was taken, and what this study changed), **data** (Data, with a data citation: the product, its version and release date), **comparison** (a Results figure and the Discussion: their number with its uncertainty beside ours), **context** (the Introduction: the question and the debate), **contradicts** (the Discussion, required: why the results differ) and **background** (the Introduction, briefly, or not cited). A work the analysis relied on (method, data, comparison) must appear in the paper, and a contradicting one must be discussed, not only cited. The tool holds both.

## Steps

1. **List the library**: `uv run tools/sf.py library list --study studies/<STUDY>`. Find the works a paper of the genre cites first (the skill `find-the-literature`): a work the study needs and the library lacks enters through `sf.py library find` or `sf.py library add`, never from memory. When the network refuses a DOI, give its title, authors and year as the work gives them.
2. **Read each work's passages** and the roles the analyst proposed. Propose a role for every work, in one file:

   ```yaml
   works:
     foster2026:
       role: comparison
       why: "Its adjusted rate after 2015 is the published estimate our interval is set beside in Figure 2."
       concludes:
         - says: "With El Nino, volcanic and solar variation removed, warming has accelerated."
           passage: "abstract, p. 1"
           direction: increase
         - says: "On the unadjusted data, the acceleration does not reach 95 percent confidence."
           passage: "section 3, p. 4"
           direction: no-change
   ```

   `concludes` is what the work concludes, one line each (at most four), each resting on a passage of the work at the place named: its `direction` (increase, decrease, no-change, or none), and its `quantity` and `value` where it gives a number, the value as the passage gives it, sign and all. A work set beside the result (comparison, context, contradicts) says what it concludes, one line at least resting on its abstract, so that the main finding is there and not only a convenient line. State both halves of a conclusion: a work that finds no change on one series and a change on another concludes both, one line each, and a line that gives only the half that suits the paper is not what the work concludes. For a number, say which series it is for, adjusted or as measured, and which years, in `quantity`, as the passage says it; where the passage does not say, the number is not ready to be set beside ours, and the work needs the passage that does. Never credit a work with more than its passage says: a work read as an abstract or an excerpt (`sf.py library show <id>` says how much was read) concludes what those words say and nothing further. Read the conclusions together: two works that conclude the same on the same data are not two sides of a debate, and the draft must not set them as such. The citation check holds every sentence that cites a work to its conclusions.

   `why` is one sentence the scientist can judge without reading the paper. Propose `contradicts` when a work's result differs from ours, even when that is awkward: the scientist decides.
3. **Record the proposal**: `uv run tools/sf.py manuscript place --study studies/<STUDY> --by agent:writer --model <your model> --file <roles>`. It writes each role into the study's library (and the study log), records the proposal in the manuscript log, and prints the list.
4. **Put the list to the scientist in one message**, a line a work: the work, its role, where it goes, why, and what it concludes. Ask them to confirm all of it or change any line. A change is theirs; write it into the roles file and record the proposal again.
5. **Record their confirmation as they gave it**: `uv run tools/sf.py manuscript place --study studies/<STUDY> --by agent:writer --model <your model> --confirm --told-by "<their name>" --in-words "<what they said>"`. Its standing is `told the agent`. Their confirmation covers the roles, the conclusions and every passage the library holds then: a passage an agent added to a work whose text your library does not keep is relied on (in a figure or a citation) only once the scientist has confirmed it this way. A passage added later needs the proposal and the confirmation again. Never confirm for them, and never choose their words.
