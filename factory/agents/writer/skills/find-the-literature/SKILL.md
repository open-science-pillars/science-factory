---
name: find-the-literature
description: "Find the works a paper of the study's genre cites and the study's library lacks: a data citation for every product used, the main prior results for and against, the sources of the method, the main reviews, and preregistration or testing out of sample. Search for each, read it, and propose it with its kind, a role, the address it was read at and a passage quoted from what was read; the scientist confirms the list as their word told to the agent, and each work then enters the study's library. Use first, before place-the-literature; it never edits the finding and never cites from memory."
---

# Find the literature

A referee reads the reference list first. A paper that cites three works reads as a record put into paragraphs; a letter on whether a trend has changed cites the data it analysed, the results for and against, where its method comes from, a review, and why it was tested the way it was. The study's library usually holds only what the analysis relied on. This skill finds the rest, before the literature is placed ([the library](../../../../../docs/LIBRARY.md)).

## What a paper of the genre cites

The genre the settings name (`outputs.paper_draft.genre`) says which kinds of work it expects and roughly how many works in all (a trend-detection letter: 15 to 30). The kinds:

- **data**: a data citation for every product the study used, as its provider asks to be cited (often the dataset's own page, with the date read, and the paper that describes its uncertainty), and the other records the result is set beside. Role data.
- **prior**: the main prior results on the question, those that find a change and those that do not. A referee notices when only one side is cited. Role comparison, context or contradicts.
- **method**: where the method comes from: the estimator and its interval, the correction it applies, how its simulation study was planned. Role method.
- **review**: an assessment or review of the question. Role context or background.
- **out-of-sample**: preregistration, and testing on data that did not exist when the method was fixed. Role method or context.
- **other**: anything else the argument needs.

## Steps

1. **List what is expected and what the library holds**: `uv run tools/sf.py library find --study studies/<STUDY> --by agent:writer --model <your model> --list`. It writes `paper-drafts/<STUDY>/literature-to-find.yaml`: each kind with the least a referee expects and the works held, the products the plan names, and the form of a work proposed. It prints a flag for each kind the library lacks.
2. **Search for each work that is missing, and read it.** Use the search and fetch tools you have. A work counts as found only when a page you fetched shows it exists: its authors, year, title and where it appeared, with its DOI where it has one. Never propose a work from memory, and never fill a field you did not read: when a page shows only the first authors, give those and `others`; when it shows no volume, leave it out. A team or an agency is an author written whole, without a comma (`GISTEMP Team`).
3. **Take one passage from what you read**, in the work's own words, with its place (`abstract`, a section, a page, `the dataset's page`). When you could read only the abstract, the passage is from the abstract and its place says so. A passage is at most 60 words; a short exact phrase is better than a long one you are less sure of. Never write a passage from memory or from a summary of the work.
4. **Propose the works in one file**, and say which products the study used:

   ```yaml
   products_used: [GISTEMP]
   works:
     - name: gistemp-dataset
       kind: data
       role: data
       product: GISTEMP
       title: "GISS Surface Temperature Analysis (GISTEMP), version 4"
       authors: "GISTEMP Team"
       year: 2026
       where: "NASA Goddard Institute for Space Studies"
       url: "https://data.giss.nasa.gov/gistemp/"
       why: "It is the provider's own citation for the product analysed, with the address of the data."
       passage: {at: "the dataset's page", text: "the words as the page has them"}
     - name: nosek-2018
       kind: out-of-sample
       role: method
       title: "The preregistration revolution"
       authors: "Nosek, Brian A.; Ebersole, Charles R.; DeHaven, Alexander C.; Mellor, David T."
       year: 2018
       where: "Proceedings of the National Academy of Sciences 115(11), 2600-2606"
       doi: "10.1073/pnas.1708274114"
       url: "the address you read it at"
       why: "It is the usual reference for fixing the analysis before the outcome is seen, which the study did."
       passage: {at: "abstract", text: "the words as the abstract has them"}
   ```

   `uv run tools/sf.py library find --study studies/<STUDY> --by agent:writer --model <your model> --file <works>`. The tool refuses a work without its address, a passage or a reason, a data citation that names no product, a product used that nothing proposed or held cites, and a work the library holds already. It writes the list to `paper-drafts/<STUDY>/literature-found.md` and prints it.
5. **Put the list to the scientist in one message**, a line a work: how it is cited, its kind and role, why a paper of this kind cites it, where you read it and the passage. Say plainly which passages are from an abstract alone. Ask them to confirm, or to name the works they do not want.
6. **Record their answer as they gave it**: `uv run tools/sf.py library find --study studies/<STUDY> --by agent:writer --model <your model> --confirm --told-by "<their name>" --in-words "<what they said>"`, with `--leave-out <name>` for each work they do not want. Each confirmed work enters through `sf.py library add`, by its DOI, as given when the network refuses the DOI, or by its address when it has none; its retraction is then not checked, and the notes for the authors and the referee's task say so. Never confirm for them.
7. **A work the search missed** is added by hand the same way in: `uv run tools/sf.py library add <DOI or https address> --study studies/<STUDY> --by agent:writer --model <your model> --role <role> --kind <kind> --found-at <the address read> --title "..." --authors "Family, Given; Family, Given" --year 2019 --passage-at "<where>" --passage "<the words>"` (and `--product` for a data citation).
8. **A kind you could not find** stays a flag. Tell the scientist which and what you searched for. When they say the paper does without it, record their answer: `uv run tools/sf.py library find --study studies/<STUDY> --by agent:writer --model <your model> --answer <the flag's name> --told-by "<their name>" --in-words "<what they said>"`. The flag's name is in brackets in the flag (data, prior, method, review, out-of-sample, both-sides, count).

Then place the literature (the skill `place-the-literature`): every work, the new ones included, takes its role and what it concludes, and the scientist confirms the passages with them.

## What the draft holds to

`sf.py paper-draft --words` and `--check` refuse a draft while a product the study used has no data citation in the study's library. A kind of work the genre expects and the library lacks, prior results that all point one way, and a count of works outside the genre's range are flags, printed with the draft and listed in `notes-for-the-authors.md`: the scientist answers each, and the tool stops raising one they answered. Nothing checks that a work you found exists or that a passage is the work's own words when your library holds no text of it: the scientist confirms them, and the referee reads them again.
