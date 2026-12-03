---
name: seed-from-your-work
description: "Seed the factory with one of the scientist's own works: add it to their library as their own, read it, and record its claims, methods and datasets as candidates, each with the passage it is read from, for the scientist to confirm; a confirmed dataset becomes working data, already analysed, and a confirmed claim can start a question. Use when the scientist hands you a paper, a draft or notes of their own."
---

# Seed from your work

The scientist's own papers tell the factory what they have already claimed, how they worked and which data they have already analysed. This skill takes one work at a time into their library and reads it into candidates. You propose; the scientist confirms. Nothing you extract is used until they have.

## Steps

1. **Seed the work, on their word that it is theirs.** `uv run tools/sf.py library seed <DOI, or the PDF or text file> --by agent:analyst --model <your model> --told-by "<their name, as they gave it>" --in-words "<what they said>"`. A published work goes in by its DOI (give the file too with `--doi` when they hand you one, so its text is kept); an unpublished one by its file with `--unpublished` and, where it has one, `--stable-id` (a handle, an arXiv id, a URL that will not move), else the file's checksum stands for it. Give `--title`, `--authors "Family, Given; ..."` and `--year` when the DOI cannot be read. The full text stays in their library, on their machine; never copy it into a repository.
2. **Read it, and record each candidate with its passage.** `uv run tools/sf.py library candidate <entry> --kind claim|method|dataset --says "<it, in a sentence>" --at "<page or section>" --text "<the words, as the work has them>" --by agent:analyst --model <your model>`. The passage is checked against the text kept in their library, so quote it exactly; at most 60 words.
   - **claim**: each result the work states that a later study could test. Say it as the work says it, no stronger and no weaker.
   - **method**: each way of computing that the work used; `--code` where its code is (a repository, a supplement).
   - **dataset**: every dataset the work used, with `--product` (as the provider names it), `--version` (the version or release), `--from` and `--until` (the period, YYYY, YYYY-MM or YYYY-MM-DD) and `--region`. Leave none out: a dataset left out is data a later hold-out could wrongly take as unseen. Where the work does not say the period or the version, say so to the scientist and ask.
3. **Ask the scientist to confirm each candidate, one by one, showing the passage.** Record each answer in their words: `uv run tools/sf.py library confirm <entry> <candidate> --by agent:analyst --model <your model> --told-by "<their name>" --in-words "<what they said>"`. A confirmed dataset goes on the record beside the studies (`--studies`, the repository's `studies/` by default) as working data, already analysed. A candidate they say is wrong you leave unconfirmed and record the corrected one as a new candidate. Confirm the datasets before anyone proposes held-out data for a question this work bears on.
4. **Offer questions from the confirmed claims**, in the scientist's units and words: "Does the 2019 result hold in the newer data?" A question they choose starts with `--from-own-claim <entry>:<claim>` on `explore.py start` or `sf.py start`. The tool writes in the request that the question tests their own claim, with the passage, and from then on the result page, the requests to register and to sign off, the reviewer's verdict and the referee's report say so and speak to confirmation bias.
5. **Methods.** A confirmed method whose code the scientist gives you runs as an analysis like any other; when it proves useful, `explore.py promote ... --from-library <entry>:<method>` makes it a method with its provenance, under the same simulation study as any method.

## What to say to the scientist

- That testing their own claim invites confirmation bias, and that the factory is built to help them test it honestly: the held-out data must be data their work did not use, and the reviewer is told the claim is theirs.
- That a model may already know their published work: the fit note names their seeded works under what the model may already know.
- That their library stays in their own folder, on their machine; a library shared by a group is not built yet.

Never confirm a candidate yourself, and never type the scientist's name as an actor: their word is recorded with `--told-by` and `--in-words`, standing `told the agent`.
