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

The first gives a published paper by its DOI; the second a PDF of a published paper you hold, whose full text stays in your library; the third your own unpublished work. Where the DOI's record cannot be read (no network), give `--title`, `--authors "Family, Given; Family, Given"` and `--year` as the work itself gives them; the entry says the record could not be read and why. Add each passage you rely on with `--passage-at "<page or section>" --passage "<the words, as the work has them>"`. An agent also gives `--model`; a work you asked it for, it adds with `--told-by` and `--in-words`, your words.

## An entry

Each work in the study's library holds:

- **its id**, which is also its citation key in a paper draft (`foster2011`: the first author's family name and the year, a letter added on a clash; two works cited the same way take 2011a and 2011b);
- **the DOI**, or for unpublished work another stable id (`--stable-id`: a handle, an arXiv id, a URL that will not move; for a file, its checksum by default);
- **the title, authors and year**, and the journal, volume and pages, read from the DOI's record (Crossref's) or given, and which;
- **its origin**: found by the agent, added by you (your own command, or your word told to the agent), or seeded from your own work (`library seed`, below), which the study's entry of one of your own works keeps;
- **the passages relied on**, each with its location, its words (at most 60 words and 400 characters) and the checksum of those words; all of one work's passages add up to at most 300 words, a fair quotation;
- **its role**, one of the six below, with who proposed it and whether you confirmed it (your word, told to the agent, standing `told the agent`), and the history of every proposal and confirmation;
- **its retraction status** (not retracted, retracted, or not checked), always with the date of its last check.

Every change to a study's library goes through the tool and into the study log (`library.written`: who, what changed, the checksum of the entries). The file carries that checksum too, so a slip is caught where the library is read: an edit by hand, and an edit with its checksum worked out again, which the log does not hold. The request to register the plan binds the library as it stands; after the registration it may change, through the tool, and the request to sign off lists each change the log holds.

## The commands

```
uv run tools/sf.py library add <a DOI, or a file with --doi or --unpublished> [--study <dir>] --by <who> [--model <model>] [--role <role>] [--passage-at "<where>" --passage "<words>"]
uv run tools/sf.py library list [--study <dir>]
uv run tools/sf.py library show <id> [--study <dir>]
uv run tools/sf.py library role <id> <role> --study <dir> --by <agent> --model <model> [--told-by "<your name>" --in-words "<what you said>"]
uv run tools/sf.py library passage <id> [--study <dir>] --by <who> [--model <model>] --at "<where>" --text "<words>"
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

- A plan's `published` names entries of the study's library (`{library: <id>, says: ...}`, `says` at most 60 words and citing nothing the library lacks), or says nothing was found or no search was to hand; the plan check refuses anything else, and a retracted work. Before the request to register, each cited work's retraction is asked again; the request shows each one's status with its date, or that it could not be checked; at the registration it is asked again, and a work retracted since is refused.
- A paper draft's citations are the study's library. Before a draft is written each DOI is asked again; the writer's words may cite only the library's works (by key, or by an author and year that match an entry), must cite every work the analysis relied on (method, data, comparison), and a draft is refused while one of those is retracted, as last checked.
- `sf.py paper-draft --check` holds the draft as it stands, after you write the Introduction and the Discussion, in each form the tool wrote: `draft.md`, `draft.tex` and `references.bib`. Every citation names an entry (a key, `\cite` and its kin, an author and year in a sentence, in parentheses, with a page or two years, a reference-list item, a DOI, an arXiv id), the References hold only the items the tool wrote from the library, the works relied on appear in its paragraphs, a work marked contradicts is discussed in a paragraph of the Discussion (a sentence that cites it and says at least eight words more; a list, a bare key or a passing mention is not a discussion), and nothing cited is retracted. Each cited DOI is asked again; one that could not be is named with the date of its last check.

## Seeding with your own work

Your own papers, drafts and notes tell the factory what you have already claimed, how you worked and which data you have already analysed. You seed them one at a time, into your library only, where their full texts stay on your machine:

```
uv run tools/sf.py library seed ~/papers/my-2019.pdf --doi 10.xxxx/... --by <who>
uv run tools/sf.py library seed ~/drafts/notes.md --unpublished --title "..." --authors "Family, Given" --year 2026 --by <who>
```

A seeded work is marked as your own; an agent seeds only on your word that it is yours (`--told-by`, `--in-words`). Unpublished work is welcome: it takes a stable id (`--stable-id`, or its file's checksum). The analyst then reads it, following the skill `seed-from-your-work`, and records what it holds as **candidates**, each linked to the passage it is read from (checked against the text kept in your library):

```
uv run tools/sf.py library candidate <entry> --kind claim|method|dataset --says "..." --at "<page or section>" --text "<the words>" --by agent:analyst --model <model>
    a dataset also gives --product, --version, --from, --until and --region; a method may give --code
uv run tools/sf.py library confirm <entry> <candidate> --by agent:analyst --model <model> --told-by "<your name>" --in-words "<what you said>" [--studies studies]
```

Nothing from a candidate is used until you confirm it, your word told to the agent (standing `told the agent`). Then:

- **A dataset becomes working data, already analysed.** Everything the work used (its product, version or release, period and region) goes on the record beside the studies that the held-out tool reads (`studies/held-out-proposals.jsonl`). `held_out.py propose` refuses held-out data that overlaps it, and says in words what would not overlap: a later release, a later period, another region, another record. A proposal written before the work was seeded is refused by its check once the work's data is on the record. If a paper of yours used GISTEMP version 4 from 1970 to 2016, the GISTEMP months from 2017 on are the only GISTEMP you can hold out.
- **A claim can start a question.** `explore.py start` and `sf.py start` take `--from-own-claim <entry>:<claim>` ("Does the 2019 result hold in the newer data?"). The tool adds a paragraph to the request naming the work, the claim and its passage, and the start records them.
- **A method's code can become a method.** Run it as an analysis; `explore.py promote ... --from-library <entry>:<method>` records where it came from, in `method.json` and its README, and it gets the same simulation study as any other method.
- **The wiki.** The curating agent may draft knowledge pages from your seeded works (`drafted_from: {library: <entry>}`, a paragraph that begins **From your own work.**), as drafts for you to sign, as any other.

**Testing your own claim invites confirmation bias**, so a study started from one says so on its result page, at the top of the requests to register the plan and to sign off, in `status`, and in the referee's task. The review agent and the referee are told the claim is yours and asked to look for it: `sf.py review`, `explore.py review` and `sf.py referee` refuse a verdict or a report of such work that does not speak to confirmation bias. **A model may already know your published work**: the fit note's line on what the model may already know names every work seeded in your library, whether or not the agent mentions it.

Onboarding from the whole of a scientist's work (found by ORCID, with its data and code) is a later design; this is one work at a time.

## What is checked of a retraction, and what is not

The tool asks Crossref twice for a DOI: the work's own record, where a notice that takes it back may stand under `updated-by`, and the records that update it (`updates:<doi>`), where a retraction notice names it under `update-to`, the place Crossref's documentation gives for retractions, including those from Retraction Watch. A retraction, withdrawal or removal in either, or a title that says it is retracted, makes it retracted. When the second answer cannot be read, the status is not checked, never not retracted. Not checked: a retraction that Crossref does not hold, a work with no DOI (your own unpublished work, which has none to ask), and anything after the date shown. The network that built this refused Crossref, so the answers the self-test uses are written in Crossref's documented shape, not captured from it.

What else the checks do not hold, and which rows hold the rest, is in [what is enforced](WHAT-IS-ENFORCED.md), rows 1.97 to 1.100, and seeding in rows 1.108 to 1.111.
