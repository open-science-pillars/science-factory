# The library

The works a study stands on, kept with their source, the passages relied on and the place each takes in the paper. Every work enters one way, `sf.py library add`, and a plan's `published` list and a paper draft's citations name its entries, never a work from memory.

## Two scopes

| | Where | What it holds |
|---|---|---|
| **Your library** | `~/.science-factory/library/` (or `library/` in the folder `SCIENCE_FACTORY_HOME` names), on your machine and outside any repository | `library.yaml`, the works you use often and your own; their full texts in `texts/` beside it. A full text never leaves your machine |
| **The study's library** | `studies/STUDY-n/library.yaml`, in the study's repository | the works this study uses: metadata and short located passages, never a full text |

`uv run tools/sf.py library list --study studies/STUDY-n` reads both, yours first. Without `--study` it lists yours.

## Adding a work

The three common cases:

```
uv run tools/sf.py library add 10.1088/1748-9326/6/4/044022 --study studies/STUDY-1 --by <who> --role method
uv run tools/sf.py library add ~/papers/foster-2011.pdf --doi 10.1088/1748-9326/6/4/044022 --study studies/STUDY-1 --by <who> --role method
uv run tools/sf.py library add ~/drafts/my-notes.md --unpublished --title "Notes on the second sensor" --authors "Okafor, Ana" --year 2026 --study studies/STUDY-1 --by <who> --role context
```

The first gives a published paper by its DOI; the second a PDF of a published paper you hold, whose full text stays in your library; the third your own unpublished work. A published work with no DOI, such as a dataset's own page, is added by its address (`sf.py library add https://data.example.org/the-record ...`), which becomes its stable id. Where the DOI's record cannot be read (no network), give `--title`, `--authors "Family, Given; Family, Given"` and `--year` as the work itself gives them; the entry says the record could not be read and why. Where it can be read and names another first author or year than you gave, the work is refused and both are named: check the DOI. A DOI that Crossref does not hold is asked of doi.org: one nobody registered is refused, and one registered elsewhere (a dataset's, usually) is added as given, and the entry says so. Add each passage you rely on with `--passage-at "<page or section>" --passage "<the words, as the work has them>"`. An agent also gives `--model`; a work you asked it for, it adds with `--told-by` and `--in-words`, your words.

## Finding the literature

A paper cites more than the works an analysis relied on. Before the literature is placed, the writer finds what a paper of the study's genre cites and the library lacks (the skill `find-the-literature`), by kind. You are shown the kind of each work when it is found, and its role when the literature is placed:

| Kind | What it is | Its usual role |
|---|---|---|
| **data** | a data citation for every product used, as its provider asks, and the paper that describes it | data |
| **prior** | the main prior results on the question, for and against | comparison, context or contradicts |
| **method** | the sources of the method | method |
| **review** | an assessment or review of the question | context or background |
| **out-of-sample** | preregistration, and testing on data not seen when the method was fixed | method or context |

```
uv run tools/sf.py library find --study studies/STUDY-1 --by agent:writer --model <model> --list
uv run tools/sf.py library find --study studies/STUDY-1 --by agent:writer --model <model> --file <works>
uv run tools/sf.py library find --study studies/STUDY-1 --by agent:writer --model <model> --confirm --works <how many the list held> --told-by "<your name>" --in-words "<what you said>"
uv run tools/sf.py library find --study studies/STUDY-1 --by agent:writer --model <model> --products "<a product>" --told-by "<your name>" --in-words "<what you said>"
```

`--list` says what the genre expects, kind by kind, beside what the library holds, and how many works a paper of the genre usually cites: what is usual, never a number to reach. The writer searches, reads each work it finds, and proposes it (`--file`) with its kind, the address it was read at, **how much of it was read** (the full text, the abstract, an excerpt a search showed, or the dataset's page), why a paper of this kind cites it, and one or more passages in the work's own words with their place: enough of an abstract to hold both halves of what the work concludes. It also says which data products the study used. You confirm the list of so many works (`--works`), or name the works you do not want (`--leave-out`); each work then enters through `library add`, recorded as found by the agent with your confirmation beside it, as given when the network refuses its DOI. One work that fails is listed; the others are added. The writer is told never to add a work from memory, and a work it adds itself must give the address read and a passage.

A draft is refused while a product the study used has no data citation: the products of every list you confirmed, with those the plan names. When that list is wrong, say which products the study used (`--products`, each one; `--no-products` for a study on its own measurements or synthetic values), and your list replaces it. A product whose citation you left out is asked about, not kept. With a genre that expects literature, the draft in full waits until you have confirmed a list or said which products were used.

Then the writer reads the works that will carry a claim (the skill `read-the-works`): each in an open full text where one exists, questioned one point at a time (which series, adjusted or as measured, which years, what the plus or minus is), with notes beside the draft. Each reading is recorded on the work's entry (`library read`: how much was read, and where), and how much of each work was read is then the most that how it was found and its readings declare, as declared: nothing checks a reading.

A kind that is missing, prior results that all point one way, and more works than the genre usually cites are flags in `notes-for-the-authors.md`: have the writer find the work, or tell it why the paper does without (`library find --answer <name>`, in your words), and the flag is not raised again. The notes also count how much of each work was read; so do the referee's task and the paper's Use of AI statement. A passage from an abstract or an excerpt was checked against nothing else.

## An entry

Each work in the study's library holds:

- **its id**, which is also its citation key in a paper draft (`foster2011`: the first author's family name and the year, a letter added on a clash; two works cited the same way take 2011a and 2011b);
- **the DOI**, or for unpublished work another stable id (`--stable-id`: a handle, an arXiv id, a URL that will not move; for a file, its checksum by default);
- **the title, authors and year**, and the journal, volume, number and pages, read from the DOI's record (Crossref's) or given, and which; an author written without a comma is a team or an agency, cited whole (`GISTEMP Team`), and a team whose name holds a comma is written in braces (`{National Academies of Sciences, Engineering, and Medicine}`); `others` after the authors a page showed is et al.;
- **how it was found**, for a work the writer found: its kind, the address it was read at and how much of it was read (`found`);
- **its readings**, each a later reading of the work: how much was read, the address, who read it and when (`readings`, `sf.py library read`);
- **its origin**: found by the agent (with your confirmation beside it, when you confirmed a list it found), added by you (your own command, or your word told to the agent), or seeded from your own work (`library seed`, below), which the study's entry of one of your own works keeps;
- **the passages relied on**, each with its location, its words (at most 60 words and 400 characters) and the checksum of those words; all of one work's passages add up to at most 300 words, a fair quotation;
- **its role**, one of the six below, with who proposed it and whether you confirmed it (your word, told to the agent, standing `told the agent`), and the history of every proposal and confirmation;
- **its retraction status** (not retracted, retracted, or not checked), always with the date of its last check.

Every change to a study's library goes through the tool and into the study log (`library.written`: who, what changed, the checksum of the entries). The file carries that checksum too, so a slip is caught where the library is read: an edit by hand, and an edit with its checksum worked out again, which the log does not hold. The request to register the plan binds the library as it stands; after the registration it may change, through the tool, and the request to sign off lists each change the log holds.

## The commands

```
uv run tools/sf.py library add <a DOI, an https address, or a file with --doi or --unpublished> [--study <dir>] --by <who> [--model <model>] [--role <role>] [--kind <kind> --found-at <address> --read <how much>] [--passage-at "<where>" --passage "<words>"]
uv run tools/sf.py library find --study <dir> --by <agent> --model <model> (--list | --file <works> | --confirm --works <count> ... | --products <product> ... | --no-products ... | --answer <name> ...)
uv run tools/sf.py library list [--study <dir>]
uv run tools/sf.py library show <id> [--study <dir>]
uv run tools/sf.py library role <id> <role> --study <dir> --by <agent> --model <model> [--told-by "<your name>" --in-words "<what you said>"]
uv run tools/sf.py library passage <id> [--study <dir>] --by <who> [--model <model>] --at "<where>" --text "<words>"
uv run tools/sf.py library read <id> --study <dir> --by <who> [--model <model>] --read <full text|abstract|excerpt|the dataset's page> --found-at <address>
uv run tools/sf.py library check [--study <dir>] --by <who> [--model <model>] [--no-lookup]
```

`add` refuses a work already there (by DOI, stable id, file, or the same first author, year and title), a retracted work, a file inside the study's repository (move it out first: your library keeps it), your library inside the study's repository, and a passage too long or not in the work's text where your library holds it. In a study it needs the role proposed. `role` without `--told-by` is the agent's proposal; with it, your confirmation. The agent cannot move a work out of contradicts, or out of a role the analysis relied on, without your word, and no role you confirmed without it. `check` asks each DOI again and records what Crossref says with the date; when it cannot ask, it says which works could not be checked and when each was last checked, and ends with status 1, never that all is well.

## The six roles

The role says where a work goes in a paper and what must be said of it. The agent proposes one for each work; you confirm or change it.

| Role | Where it goes | What must be said |
|---|---|---|
| **method** | Methods | what was taken, and what this study changed |
| **data** | Data, and a data citation with its DOI | the product, its version and its release date |
| **comparison** | a Results figure and the Discussion | their number with its uncertainty beside ours, and why they might differ |
| **context** | the Introduction | the question and the debate |
| **contradicts** | the Discussion, required | why the results differ; never left out |
| **background** | the Introduction, briefly, or not cited | nothing required |

## What the checks hold

- A plan's rival may name the work its range is taken from (`from`, an entry of the study's library); the plan check refuses an id the library lacks, and a retracted work.
- A plan's `published` names entries of the study's library (`{library: <id>, says: ...}`, `says` at most 60 words and citing nothing the library lacks), or says nothing was found or no search was to hand; the plan check refuses anything else, and a retracted work. Before the request to register, each cited work's retraction is asked again; the request shows each one's status with its date, or that it could not be checked; at the registration it is asked again, and a work retracted since is refused.
- A paper draft's citations are the study's library. Before a draft is written each DOI is asked again; the writer's words may cite only the library's works (by key, or by an author and year that match an entry), must cite every work the analysis relied on (method, data, comparison), and a draft is refused while one of those is retracted, as last checked.
- `sf.py paper-draft --check` holds the draft as it stands, after you write or rewrite the Introduction and the Discussion, in each form the tool wrote: `draft.md`, `draft.tex` and `references.bib`. Every citation names an entry (a key, `\cite` and its kin, an author and year in a sentence, in parentheses, with a page or two years, a reference-list item, a DOI, an arXiv id), the References hold only the items the tool wrote from the library, the works relied on appear in its paragraphs, a work marked contradicts is discussed in a paragraph of the Discussion (a sentence that cites it and says at least eight words more; a list, a bare key or a passing mention is not a discussion), and nothing cited is retracted. Each cited DOI is asked again; one that could not be is named with the date of its last check. A product the study used has a data citation, and nothing in the writer's words or the tool's own text is a field's name, a tool's message or an error (in your own text these are flags).

## Seeding with your own work

Your own papers, drafts and notes tell the factory what you have claimed, how you worked and which data you have already analysed. Give Claude one at a time. It goes into your library only, marked as yours, and its full text stays on your machine (a file inside a git repository is refused: move it out first). Unpublished work is welcome.

```
uv run tools/sf.py library seed ~/papers/my-2019.pdf --doi 10.xxxx/... --by <who>
uv run tools/sf.py library seed ~/drafts/notes.md --unpublished --title "..." --authors "Family, Given" --year 2026 --by <who>
```

Claude then reads it (the skill `seed-from-your-work`) and shows you its **candidates** one by one: each claim, method and dataset, with the passage it comes from. Nothing is used until you confirm it, and you can take a confirmation back later (`library confirm ... --withdraw`, with your words); a corrected dataset is a new candidate.

**A dataset you confirm is data you have already analysed.** Its product, version, period and region go on the record of the repository you name (`--studies`), and the held-out tool also reads them from your library, so a second repository is checked too. A hold-out of the same product (any version: a reprocessing of the same years is still those years, fit for a robustness check, never for held-out data), an overlapping period and a region that meets it (global meets every region) is refused, with what would do instead. What the names cannot decide (a near name, regions the tool cannot compare, another record of the same years) is not refused but put to you at the registration. For example, a paper of yours that used global GISTEMP version 4 from 1970 to 2016:

```
held_out.py propose --kind later-period --from 2010-01-01 ...   refused: GISTEMP 2010 to 2016 is data your 2019 work already analysed
held_out.py propose --kind next-release ...                       accepted: the months after 2016, checked against your work's data
```

So the GISTEMP months from 2017 on are the only global GISTEMP you can hold out.

**A claim you confirm can start a question** ("Does the 2019 result hold in the newer data?"): `explore.py start` or `sf.py start` with `--from-own-claim <entry>:<claim>`. The request then names the work, the claim and its passage, and a copy of that request cannot start a study without it. **A method's code** can become a method with its source recorded (`explore.py promote --from-library`), under the same simulation study as any other. **The curating agent** may draft wiki pages from your seeded works, as drafts for you to sign.

**Testing your own claim invites confirmation bias.** Such a study says so on its result page, at the top of the requests to register and to sign off, and to the reviewer and the referee, who must each write a line that begins `Confirmation bias:` in their own words on what the tool cannot check: the choices that favour the claim, and a reading kinder to it than the record allows. **A model may already know your published work**, so the fit note names your published seeded works (the unpublished ones only as a count).

Onboarding from the whole of a scientist's work is a later design; this is one work at a time.

## What is checked of a retraction, and what is not

The tool asks Crossref twice for a DOI: the work's own record, where a notice that takes it back may stand under `updated-by`, and the records that update it (`updates:<doi>`), where a retraction notice names it under `update-to`, the place Crossref's documentation gives for retractions, including those from Retraction Watch. A retraction, withdrawal or removal in either, or a title that says it is retracted, makes it retracted. When the second answer cannot be read, the status is not checked, never not retracted. Not checked: a retraction that Crossref does not hold, a work with no DOI (your own unpublished work, which has none to ask), and anything after the date shown. The network that built this refused Crossref, so the answers the self-test uses are written in Crossref's documented shape, not captured from it.

A reading note (factory version 0.59.0, [the writer](WRITER.md#reading-the-works-one-reader-each)) is the typed form of a reading: when the routine `read-the-works` accepts one, the reading goes on the work's entry beside how it was found (`readings`: how much, the address or your library's file, what text was held, and the note by its checksum), and the note's quotations become passages of the study's library, each said in the note's record to be checked against a text your library keeps or not. A reader who can save an open copy of a work keeps it in your library first (`sf.py library add <the file> --doi <its DOI>`, with no `--study`), so that the tool can check the note against it; a PDF there is read both with its layout and in reading order, so that a passage that runs over a line end in one column of two is found. What else the checks do not hold, and which rows hold the rest, is in [what is enforced](WHAT-IS-ENFORCED.md), rows 1.97 to 1.100, 1.122 and 1.123, seeding in rows 1.108 to 1.111, finding the literature in row 1.115, what a paper says of the works it cites in row 1.117, and a later reading of a work in row 1.121.
