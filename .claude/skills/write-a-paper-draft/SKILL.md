---
name: write-a-paper-draft
description: "Write a draft of a study's methods and results paragraphs as Markdown and LaTeX (.tex and .bib) from its record, with citations only from what the work read, every page stamped as a draft with its standing. Use on demand after the unblinding; it never edits the finding."
---

# Write a paper draft

A draft of the two sections a paper needs from a study: what was done (the question as registered, the hold-out data, the decision rule, the simulation check and its criteria, the seed) and what came out (the estimate with its interval, the verdict or none, the result page's words and caveats). The tool writes it from the record, so every number is an output record's and every citation one the plan's record of what is published holds (`published` in the plan, from the skill `read-what-is-known`). It is a draft for the scientist to edit into their paper, never a finding.

## Steps

1. **After the unblinding**, and best after the result page is written and reviewed, run `uv run tools/sf.py paper-draft --study studies/<STUDY> --by agent:analysis --model <your model>`. It writes `paper-drafts/<STUDY>/draft.md`, `draft.tex` and `references.bib` beside the studies, never inside the study, and leaves the finding as it is. Every page carries a draft stamp with how the study stands. It checks the `.tex` is well formed, and compiles it only where `tectonic` or `pdflatex` is installed.
2. **Do not add a citation.** A work the plan's `published` does not hold is not cited, from memory or otherwise. When the draft says nothing is cited, say so to the scientist; a citation they want goes into a new plan's `published` after it is read.
3. **Tell the scientist where it is**, in their words, and that it is a draft: the sign-off is on the finding, not on this text.

When the scientist's setting `outputs.paper_draft.after_sign_off` is true, the tool writes the draft itself once a finding is signed off; nothing else changes.
