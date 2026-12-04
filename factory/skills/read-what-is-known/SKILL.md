---
name: read-what-is-known
description: "Before any work on a question: read both libraries, find what is published and the knowledge that bears on it, read it, and say what it rules in, rules out and warns about, with a link for each published work and who signed each page; in a study, write each work relied on into the study's library through the tool. Use at the start of an exploratory study, a plan, a review or a draft."
---

# Read what is known

Work starts from what is already known, pitfalls included: first what is published, then the factory's own wiki. This skill carries no facts about any dataset: every fact is read from the knowledge at the time, so yesterday's page is found today.

## The libraries first

Two libraries hold what is already known to this scientist ([the library](../../../docs/LIBRARY.md)): theirs, in their own folder on this machine, and the study's, `studies/STUDY-n/library.yaml`. Read both before you search:

```
uv run tools/sf.py library list --study <the study directory>
```

(without `--study` before a study exists, which lists theirs). `uv run tools/sf.py library show <id> --study <the study directory>` gives one work in full, with its passages and its role. A work there is one the scientist already uses: read it again where it bears on the question, and say so.

## Published work first

A scientist starts from the literature: the papers that answered this question or one like it, the assessments that report this record each year, the method papers for the record itself. Search for them before anything else, with web search where the session has it (a search tool, or a fetch of a library or a publisher's page). Before the unblinding, search for and open nothing that reports the held-out period itself (an annual assessment, a bulletin, the provider's page for those months): a search result's own lines can show the values. Read it after the unblinding. For each work that bears on the question, read what you can of it (the abstract at least, the methods where they bear on yours) and note who and when, a link to the work itself (`https://doi.org/...` or the publisher's page), and what it says that bears on the question. Cite only what you found and read in this session: never write a citation from memory, never make one up, and never give a link you did not open. If the search finds nothing that bears on it, say what was searched; if no search is to hand, say so plainly. The preliminary result carries this as `published` (a list of `{cite, link, says}`, or `{none_found: what was searched}`, or `{no_search: that no search was to hand}`); a preliminary result without it is recorded with a warning.

**In a study, every work goes through the study's library, and only through the tool.** For each work the plan relies on or must answer to, add it, with the passages you rely on and the role you propose (method, data, comparison, context, contradicts or background; [the six roles](../../../docs/LIBRARY.md#the-six-roles)):

```
uv run tools/sf.py library add <the DOI, or a PDF or text of unpublished work> --study <the study directory> --by <you> --model <your model> --role <the role you propose> --passage-at "<the page or section>" --passage "<the words, as the work has them>"
```

It reads the DOI's record where there is network, and refuses where it cannot read it until you give `--title`, `--authors "Family, Given; Family, Given"` and `--year` as the work itself gives them (then it records that the DOI could not be read). A PDF of a published work takes `--doi`; the scientist's own unpublished work takes `--unpublished`; a file inside the study's repository is refused (full texts stay in the scientist's library). Keep passages short: at most 60 words each and 300 for one work. It refuses a work already in the library, a retracted work, and a passage longer than a short quotation or not in the work's text where the scientist's library holds it. Never write `library.yaml` by hand: every change goes through the tool into the study log, and a change the log does not hold is refused. Tell the scientist plainly when a work's retraction status could not be checked, and when it was last checked. A work the scientist names is added with `--told-by "<their name, as they gave it>" --in-words "<what they said>"`. Propose each role; the scientist confirms or changes it, and you record their word with `uv run tools/sf.py library role <id> <role> --study <the study directory> --by <you> --model <your model> --told-by "<their name>" --in-words "<what they said>"` (standing `told the agent`). Then the plan's `published` names each work by its entry: a list of `{library: <id>, says: what it says that bears on the question}`, or `{none_found: ...}`, or `{no_search: ...}`. A citation that names no entry, or names a retracted one, is refused by the plan check; the registration request says when a plan cites nothing.

The knowledge base is a wiki in the Open Knowledge Format v0.2: Markdown pages with small front matter (`type`, and where present `generated`, `sources`, `verified`, `status`, `stale_after`), an `index.md`, a `log.md` and a `quickstart.md`. Here it is `openwiki/`; any other in that form is read the same way, by naming its directory. Two ways to read it give the same pages:

- **When the tools `openwiki_search` and `openwiki_read` are available, use them.** Search with the question, then read every page the search returns. They are read-only.
- **Otherwise read the files**: start at `<wiki>/quickstart.md`, and use the command in step 1, which lists the pages that bear on a question.

Before an exploratory study starts, use `knowledge.py about` (step 1): it reads pages, never data, and is the only reading before data is held out. Once it has started, run `explore.py known` either way: it writes the list into the log.

## Steps

1. **Ask the tool, not your memory.** From the repository root:

   ```
   uv run tools/knowledge.py about --question "<the question, in the scientist's words>" \
     --wiki <the wiki directory, such as openwiki> [--wiki <another>] \
     [--drafts <the queue of drafted pages>]
   ```

   Inside a started exploratory study use `uv run tools/explore.py known --exploration <dir> --by <you> --model <your model> --wiki ... [--drafts ...]`: it lists the same pages and writes what was listed into the exploratory study log. The first analysis is refused until this has run and a page is recorded as read.

   Add `--tag` for a product, quantity or place the question implies and does not say. Run it again with other words if the list analyses thin. An empty list is a result: say so.

2. **Read every page listed**, whole, those that came in only by a link included, and the pages they point at that bear on the question: the search matches shared words, so it lists some that do not bear on it and can miss one a listed page leans on. A page that plainly came in on a stray word may be skimmed, and you say so.

3. **Say what each page is before you lean on it.** The list says, for each page, its status and who signed it.
   - **Signed** (the page's own sign-off lines name a person: a `verified` event by a person in its front matter, or a `Signed-by: human:...` line): established for this organization. Follow it. If the work would contradict it, stop and raise a note; do not quietly do otherwise.
   - **Not signed**, in the wiki: working memory, written down and not yet read by a responsible scientist. Use it, and say it is unsigned.
   - **A draft in the queue**: a colleague's note from earlier work. Use it to avoid rediscovering what was already seen, check it against your own data before relying on it, and say every time that it is a draft.

4. **Write down what each page changes**, in three kinds:
   - what it **rules in**: a method, a product version, a way of comparing that is the accepted one;
   - what it **rules out**: something the question as asked would have you do that the page refuses;
   - what it **warns about**: a pitfall that makes a wrong answer look right.

   Inside an exploratory study record each with `uv run tools/explore.py read --exploration <dir> --by <you> --model <your model> --concept <the path as the list printed it, or the file> --takes "<what it changes here>"`, adding `--depth skimmed` for a page not read whole (`whole` is the default). A page the list did not print is recorded by its file, and the preliminary result says the search did not list it. The preliminary result lists what was read, skimmed, and listed but not read.

5. **Say what is missing.** If the question needs something the knowledge does not have, that is a note (`explore.py note --kind missing`, or `sf.py note`), not something to fill in from memory.

6. **When nothing known applies**, because the list is empty or holds only stray-word pages (an example's record, for a question about another): `known` logs the list anyway; record each listed page as read, skimmed (`--takes "bears on nothing here"`); raise a `missing` note for the page that should exist. Then no page gives the held-out data's boundary: take it from the metadata, start without `--boundary-from`, and say in `--why` that no page gave it.

## What comes out

First what is published: each work with who and when, its link and what it says that bears on the question (in a study, its id in the study's library and the role you propose); or what was searched and found nothing; or that no search was to hand. Then a short list, page by page: the path, signed by whom or not signed, and what it rules in, rules out or warns about for this question. Then what is missing. Cite each page by its path, and each published work by its link, whenever you use it later.

## What this skill refuses

- A fact about a dataset stated from memory when a page could have been read.
- A citation not found and read in this session: one from memory, one made up, or a link not opened.
- In a study, a work cited that is not in the study's library, or written into `library.yaml` by hand.
- A draft or an unsigned page presented as established.
- Skipping a page because its title looked unrelated.
