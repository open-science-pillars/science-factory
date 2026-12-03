---
name: place-the-literature
description: "Propose a role for every work of the study's library (method, data, comparison, context, contradicts, background), with a reason the scientist can judge, and record their confirmation of all of them in one pass, as their word told to the agent. Use first, before the figures and the draft; it never edits the finding."
---

# Place the literature

Each work a study used takes one role, and the role decides where it goes in the paper and what must be said of it ([the library](../../../../../docs/LIBRARY.md)): **method** (Methods: what was taken, and what this study changed), **data** (Data, with a data citation: the product, its version and release date), **comparison** (a Results figure and the Discussion: their number with its uncertainty beside ours), **context** (the Introduction: the question and the debate), **contradicts** (the Discussion, required: why the results differ) and **background** (the Introduction, briefly, or not cited). A work the analysis relied on (method, data, comparison) must appear in the paper, and a contradicting one must be discussed, not only cited. The tool holds both.

## Steps

1. **List the library**: `uv run tools/sf.py library list --study studies/<STUDY>`. A work the study needs and the library lacks enters through `sf.py library add` first, never from memory. When the network refuses a DOI, give its title, authors and year as the work gives them.
2. **Read each work's passages** and the roles the analyst proposed. Propose a role for every work, in one file:

   ```yaml
   works:
     foster2026:
       role: comparison
       why: "Its adjusted rate after 2015 is the published estimate our interval is set beside in Figure 2."
   ```

   `why` is one sentence the scientist can judge without reading the paper. Propose `contradicts` when a work's result differs from ours, even when that is awkward: the scientist decides.
3. **Record the proposal**: `uv run tools/sf.py manuscript place --study studies/<STUDY> --by agent:writer --model <your model> --file <roles>`. It writes each role into the study's library (and the study log), records the proposal in the manuscript log, and prints the list.
4. **Put the list to the scientist in one message**, a line a work: the work, its role, where it goes, why. Ask them to confirm all of it or change any line. A change is theirs; write it into the roles file and record the proposal again.
5. **Record their confirmation as they gave it**: `uv run tools/sf.py manuscript place --study studies/<STUDY> --by agent:writer --model <your model> --confirm --told-by "<their name>" --in-words "<what they said>"`. Its standing is `told the agent`. Never confirm for them, and never choose their words.
