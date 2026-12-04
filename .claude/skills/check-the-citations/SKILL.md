---
name: check-the-citations
description: "Check every sentence of the draft that credits a work against the passage of the study's library it relies on: name the passage, judge whether it supports the sentence, and have the tool hold the answer to the library (the passage holds, a number credited to the work is in it). Use after each draft in full, and before the scientist reads it."
---

# Check the citations

A sentence that credits a work says the work said something. The check is that it did: each such sentence is read against the passage of the work it relies on, a short located passage the study's library keeps with its checksum.

## Steps

1. **List the sentences**: `uv run tools/sf.py manuscript check-citations --study studies/<STUDY> --by agent:writer --model <your model> --list`. It writes `paper-drafts/<STUDY>/citations-to-check.yaml`: each sentence of the draft that credits a work (the scientist's included), the works it cites, the passages each holds and what each concludes, as the scientist confirmed it.
2. **Read each sentence against the passages and the conclusions.** For each work it cites, name the places of the passages it relies on (`relies_on: {<id>: [<place>, ...]}`), say whether they support what the sentence says (`supports: yes` or `no`), and why in a few words. A work cited for something none of its passages says needs a passage: add the one the sentence relies on with `sf.py library passage` (at most 60 words, as the work has them), have the scientist confirm it with the roles, or change the sentence.
3. **Check them**: `uv run tools/sf.py manuscript check-citations --study studies/<STUDY> --by agent:writer --model <your model> --file <the filled file>`. The tool refuses a sentence left out; a passage that is not the work's, no longer matches its checksum, or is unverified; a number in the sentence that none of the named passages gives (this study's own numbers go in a sentence of their own, never beside a citation); a sentence that shares neither a word nor a number with its passages; a sentence whose direction (an increase, a decrease, no change) reverses what the work concludes; and every `no`. It flags a sentence that sets two works against each other when what they conclude agrees, or together when it differs. Rewrite a sentence you judged `no`; never mark it `yes` to pass.
4. **Read each sentence once more as a reader would.** It says what the work found in your own words, with its number and what the number is for (which series, adjusted or as measured, which years), and it credits the work with no more than the passage says: when the passage is half of a conclusion, the sentence says that half and no more, or the library takes the other half first. A sentence that repeats six words in a row of a passage outside quotation marks is flagged here and refused in your next words.
5. A sentence the scientist wrote that does not hold is theirs to change: tell them which and why, and do not rewrite it yourself.

You check your own sentences here, and the draft's Use of AI statement says so; the referee, in a fresh context, is asked whether each passage says what the sentence credits to it, and whether the draft sets works against each other, or together, in a way their passages do not support. `sf.py paper-draft --check` refuses, in this flow, any sentence that credits a work and has no check.
