---
name: find-the-literature
description: "Find the works a paper of the study's genre cites and the study's library lacks: a data citation for every product used, the main prior results for and against, the sources of the method, the main reviews, and preregistration or testing out of sample. Search for each, read it, and propose it with its kind, a role, the address it was read at and a passage quoted from what was read; the scientist confirms the list as their word told to the agent, and each work then enters the study's library. Use first, before place-the-literature; it never edits the finding and never cites from memory."
---

# Find the literature

A referee reads the reference list first. A paper that cites three works reads as a record put into paragraphs; a letter on whether a trend has changed cites the data it analysed, the results for and against, where its method comes from, a review, and why it was tested the way it was. The study's library usually holds only what the analysis relied on. This skill finds the rest, before the literature is placed ([the library](../../../../../docs/LIBRARY.md)).

## What a paper of the genre cites

The genre the settings name (`outputs.paper_draft.genre`) says which kinds of work it expects and how many works such a paper usually cites (a trend-detection letter: 15 to 30). Never add a work to reach a number: ten works read well serve a paper better than thirty read thinly, and the tool flags a library only when it holds more than the usual range. A work you could read only as an excerpt is proposed only if the paper needs it, and the list says so. The kinds:

- **data**: a data citation for every product the study used, as its provider asks to be cited (often the dataset's own page, with the date read, and the paper that describes its uncertainty), and the other records the result is set beside. Role data.
- **prior**: the main prior results on the question, those that find a change and those that do not. A referee notices when only one side is cited. Role comparison, context or contradicts.
- **method**: where the method comes from: the estimator and its interval, the correction it applies, how its simulation study was planned. Role method.
- **review**: an assessment or review of the question. Role context or background.
- **out-of-sample**: preregistration, and testing on data that did not exist when the method was fixed. Role method or context.
- **other**: anything else the argument needs.

## Steps

1. **List what is expected and what the library holds**: `uv run tools/sf.py library find --study studies/<STUDY> --by agent:writer --model <your model> --list`. It writes `paper-drafts/<STUDY>/literature-to-find.yaml`: each kind with the least a referee expects and the works held, the products the plan names, and the form of a work proposed. It prints a flag for each kind the library lacks.
2. **Search for each work that is missing, and read it.** Use the search and fetch tools you have. A work counts as found only when a page you fetched shows it exists: its authors, year, title and where it appeared, with its DOI where it has one. Never propose a work from memory, and never fill a field you did not read: when a page shows only the first authors, give those and `others`; when it shows no volume, leave it out. A team or an agency is an author written whole, without a comma (`GISTEMP Team`).
3. **Say how much of the work you read, and take its passages from that**, in the work's own words, each with its place (`abstract`, a section, a page, `the dataset's page`). `read` is one of `full text`, `abstract`, `excerpt` (a few words a search showed you, not the whole abstract) and `the dataset's page`: say what is true, because the scientist, the referee and the paper's Use of AI statement are told. Where the page gives the abstract, keep the sentences that state what the work concludes, both halves of it ("no change on the series as measured" and "a change once El Nino is removed" are one conclusion), in one passage or several (`passages`), each at most 60 words and 300 for the work. What a work concludes is not written from half a sentence: the tool flags a work set beside the result whose passages hold fewer than 25 words. When a passage gives a number, keep the words that say what it is a number of: which series, adjusted or as measured, and which years. Never write a passage from memory or from a summary of the work.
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
       read: "the dataset's page"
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
       read: abstract
       why: "It is the usual reference for fixing the analysis before the outcome is seen, which the study did."
       passages:
         - {at: "abstract, first sentence", text: "the words as the abstract has them"}
         - {at: "abstract, last sentence", text: "the other half of what it concludes, as the abstract has it"}
   ```

   `uv run tools/sf.py library find --study studies/<STUDY> --by agent:writer --model <your model> --file <works>`. The tool refuses a work without its address, how much of it was read, a passage or a reason, a data citation that names no product, a product used that nothing proposed or held cites, and a work the library holds already. It writes the list to `paper-drafts/<STUDY>/literature-found.md` and prints it, with how many works were read as an excerpt only.
5. **Put the list to the scientist in one message**, a line a work: how it is cited, its kind (the role each work takes in the paper is put to them when the literature is placed), why a paper of this kind cites it, how much of it you read, where, and its passages. Say plainly which works you read only as an abstract or an excerpt, and that nothing checked those passages. Ask them to confirm, or to name the works they do not want.
6. **Record their answer as they gave it**: `uv run tools/sf.py library find --study studies/<STUDY> --by agent:writer --model <your model> --confirm --works <how many works the list held> --told-by "<their name>" --in-words "<what they said>"`, with `--leave-out <name>` for each work they do not want. `--works` ties their yes to the list they saw: a proposal changed since is refused. Each confirmed work enters through `sf.py library add`, by its DOI, as given when the network refuses the DOI, or by its address when it has none; its retraction is then not checked, and the notes for the authors and the referee's task say so. It is recorded as found by the agent, with the scientist's confirmation beside it. A DOI whose record names another first author or year, or that nobody registered, is refused and named: check it against the work's page and propose the work again. Never confirm for them.
7. **A work the search missed** is added by hand the same way in: `uv run tools/sf.py library add <DOI or https address> --study studies/<STUDY> --by agent:writer --model <your model> --role <role> --kind <kind> --found-at <the address read> --read <full text|abstract|excerpt|the dataset's page> --title "..." --authors "Family, Given; Family, Given" --year 2019 --passage-at "<where>" --passage "<the words>"` (and `--product` for a data citation). The tool refuses a work you add yourself without the address read and a passage from it.
8. **When the products used are wrong, or there is nothing new to propose**, ask the scientist which data products the study used and record their word: `uv run tools/sf.py library find --study studies/<STUDY> --by agent:writer --model <your model> --products "<a product>" --products "<another>" --told-by "<their name>" --in-words "<what they said>"` (the whole list, in place of any earlier one; `--no-products` for a study that analysed only its own measurements or synthetic values). A product whose data citation they left out at the confirmation is not kept as used: the tool asks, and the draft waits until its citation is in the library or they have said which products were used. Never decide for them that a product was not used.
9. **A kind you could not find** stays a flag. Tell the scientist which and what you searched for. When they say the paper does without it, record their answer: `uv run tools/sf.py library find --study studies/<STUDY> --by agent:writer --model <your model> --answer <the flag's name> --told-by "<their name>" --in-words "<what they said>"`. The flag's name is in brackets in the flag (data, prior, method, review, out-of-sample, both-sides, count).

## What a passage may be made to say

Never credit a work with more than its passage says. A passage that is half of a conclusion supports half of it: when an abstract finds no change on one series and a change on another, both go into the library, and both are said wherever the work is cited. A number is the work's only with what it measures: the series, whether it is adjusted or as measured, and the years. A work read as an excerpt was not read: the next reader of the passage is the scientist, then the referee.

Then place the literature (the skill `place-the-literature`): every work, the new ones included, takes its role and what it concludes, and the scientist confirms the passages with them.

## What the draft holds to

With a genre that expects literature, `sf.py paper-draft --words` waits until the works found are confirmed or the scientist has said which data products the study used. It and `--check` refuse a draft while a product the study used has no data citation in the study's library: the products of every confirmed list, with those the plan names, until the scientist says which were used. A kind of work the genre expects and the library lacks, prior results that all point one way, and more works than the genre usually cites are flags, printed with the draft and listed in `notes-for-the-authors.md`: the scientist answers each, and the tool stops raising one they answered. Nothing checks that a work you found exists or that a passage is the work's own words when your library holds no text of it: the scientist confirms them, and the referee reads them again.
