# The library

The works a study stands on, kept with their source, the passages relied on and the place each takes in the paper (factory version 0.53.0, the owner's decision 29). Every work enters one way, `sf.py library add`, and a plan's `published` list and a paper draft's citations name its entries, never a work from memory.

## Two scopes

| | Where | What it holds |
|---|---|---|
| **Your library** | `~/.science-factory/library/` (or `library/` in the folder `SCIENCE_FACTORY_HOME` names), on your machine | `library.yaml`, the works you use often and your own; their full texts in `texts/` beside it. A full text never leaves your machine |
| **The study's library** | `studies/STUDY-n/library.yaml`, in the study's repository | the works this study uses: metadata and short located passages, never a full text |

`uv run tools/sf.py library list --study studies/STUDY-n` reads both, yours first. Without `--study` it lists yours.

## An entry

Each work in the study's library holds:

- **its id**, which is also its citation key in a paper draft (`foster2011`: the first author's family name and the year, a letter added on a clash);
- **the DOI**, or for unpublished work another stable id (`--stable-id`: a handle, an arXiv id, a URL that will not move; for a file, its checksum by default);
- **the title, authors and year**, and where it appeared, read from the DOI's record where there is network (Crossref's), or given (`--title`, `--authors "Family, Given; Family, Given"`, `--year`) where there is none, and the entry says which, with why the DOI could not be read;
- **its origin**: found by the agent, added by the scientist (a person's own command, or their word told to the agent with `--told-by` and `--in-words`), or seeded from the scientist's own work (left for `library seed`, a later round);
- **the passages relied on**, each with its location (a page or a section), its words (at most 60) and the checksum of those words;
- **its role**, one of the six below, with who proposed it and whether the scientist confirmed it (their word, told to the agent, standing `told the agent`);
- **its retraction status** (not retracted, retracted, or not checked) and the date it was checked.

The file also carries the checksum the tool wrote: a library edited by hand is refused wherever it is read.

## The commands

```
uv run tools/sf.py library add <a DOI, or a PDF or text file> [--study <dir>] --by <who> [--model <model>] [--role <role>] [--passage-at "<page or section>" --passage "<words>"]
uv run tools/sf.py library list [--study <dir>]
uv run tools/sf.py library show <id> [--study <dir>]
uv run tools/sf.py library role <id> <role> --study <dir> --by <agent> --model <model> [--told-by "<the scientist's name>" --in-words "<what they said>"]
uv run tools/sf.py library passage <id> [--study <dir>] --by <who> [--model <model>] --at "<page or section>" --text "<words>"
uv run tools/sf.py library check [--study <dir>] [--no-lookup]
```

`add` refuses a work already there (by DOI, stable id or file), a retracted work, a passage longer than 60 words, and, where your library holds the work's text, a passage that is not in it. In a study it needs the role proposed. A file's full text is copied into your library, never into the study. `role` without `--told-by` is the agent's proposal; with it, the scientist's confirmation in their words. `check` asks each DOI again for its retraction status, records it with the date, and checks every passage.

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

- A plan's `published` list names entries of the study's library (`{library: <id>, says: ...}`), or says nothing was found or no search was to hand; a citation naming no entry, or a retracted one, is refused by the plan check.
- A paper draft's citations are the study's library: the analyst cites only its ids, and every work the analysis relied on (method, data, comparison) is cited, or the words are refused.
- `sf.py paper-draft --check` holds the draft as it stands, after you write the Introduction and the Discussion, to the library: every citation (a key, an author and year, a DOI) names an entry; every work relied on appears in a paragraph; a work marked contradicts is discussed in a paragraph of the Discussion, not only in a list; nothing cited is retracted; every passage matches its checksum, and the work's text in your library where it is there.
- A paper draft is refused while a work relied on is retracted, or a passage no longer matches its checksum.

What the checks do not hold, and which rows hold the rest, is in [what is enforced](WHAT-IS-ENFORCED.md), rows 1.97 to 1.100.
