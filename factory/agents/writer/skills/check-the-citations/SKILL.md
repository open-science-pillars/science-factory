---
name: check-the-citations
description: "Check every sentence of the draft that credits a work against the passage of the study's library it relies on: name the passage, judge whether it supports the sentence, and have the tool hold the answer to the library (the passage holds, a number credited to the work is in it). Use after each draft in full, and before the scientist reads it."
---

# Check the citations

A sentence that credits a work says the work said something. The check is that it did: each such sentence is read against the passage of the work it relies on, a short located passage the study's library keeps with its checksum.

## Steps

1. **List the sentences**: `uv run tools/sf.py manuscript check-citations --study studies/<STUDY> --by agent:writer --model <your model> --list`. It writes `paper-drafts/<STUDY>/citations-to-check.yaml`: each sentence of the draft that credits a work (the scientist's included), the works it cites and the passages each holds.
2. **Read each sentence against the passages.** For each work it cites, name the passage it relies on (`relies_on: {<id>: <the passage's place>}`), say whether the passage supports what the sentence says (`supports: yes` or `no`), and why in a few words. A work cited for something none of its passages says needs a passage: add the one the sentence relies on with `sf.py library passage` (at most 60 words, as the work has them), or change the sentence.
3. **Check them**: `uv run tools/sf.py manuscript check-citations --study studies/<STUDY> --by agent:writer --model <your model> --file <the filled file>`. The tool refuses a sentence left out, a passage that is not the work's or no longer matches its checksum, a number credited to the work that neither its passage nor the fact sheet holds, a sentence and passage with no word in common, and every `no`. Rewrite a sentence you judged `no`; never mark it `yes` to pass.
4. A sentence the scientist wrote that does not hold is theirs to change: tell them which and why, and do not rewrite it yourself.

`sf.py paper-draft --check` refuses, in this flow, any sentence that credits a work and has no check.
