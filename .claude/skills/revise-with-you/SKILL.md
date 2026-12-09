---
name: revise-with-you
description: "Take the scientist's edits and their co-authors' rounds from git, work out the origin of every paragraph from the differences between versions (written by you, drafted from facts, from a work, edited by you from a draft), and write the next draft without rewriting any paragraph of theirs unless they say so. Use after the first draft in full, at every round."
---

# Revise with you

The draft becomes the scientist's paper by their edits. Their words carry provenance like anything taken from a paper, and nobody tags anything by hand: the tool reads each version.

## What stands

A unit is a block of `draft.md` as you edit it: the title, the authors line, a heading, a paragraph, a caption, an item of a list. Once a version of yours is in git, the tool merges the writer's next draft into your latest version unit by unit. Every unit you wrote or changed stands word for word in its place, the tool's own sections included (a line you add to the Author Contributions or Open Research stays); a unit you deleted is not put back; only the writer's own units that you left untouched take its changes. The skeleton is not written again over your text. The `.tex` is written from `draft.md`: an edit made in `draft.tex` is refused, never lost, so make it in `draft.md`.

To start a paper again, the scientist deletes its folder in git and commits that; the writer records their word before any other step (`sf.py manuscript start-again`, told the agent), and the versions before it are no longer read as theirs. A paragraph of the earlier paper carried into the new one keeps the origin it had there, and provenance.md and the notes for the authors name it.

## How the origins are worked out

The tool keeps each version the writer rendered (`paper-drafts/<STUDY>/versions/`) and finds each of yours in git, one per commit that changed `draft.md`, with its author, its committer and whether it is signed. Each counted unit (the title, paragraphs, key points, list items, captions; not the tool's sections) gets one origin:
- **drafted from facts**: the writer wrote it as it stands, with the places in the fact sheet that hold its numbers;
- **edited by you from a draft**: its sentences come mostly from the writer's (an edit within a sentence, a split, a merge, a move);
- **written by you**: most of its words are in sentences that are new.

Each sentence that credits a work also has the origin **from a work**: the library entry and the passages the citation check named. The paper's Use of AI statement is written from these counts at each draft, from the whole history.

## Steps

1. **Ask the scientist to commit their edits** in the repository, each round as its own commit, with their own name as git's author (co-authors with theirs): `git add paper-drafts/<STUDY>/draft.md`, then `git commit -m "my edits"`. An edit not committed stops the writer: the tool takes who made an edit and when from git alone. You never commit for them.
2. **Read the round**: `uv run tools/sf.py manuscript revise --study studies/<STUDY> --by agent:writer --model <your model>`. It records each version of theirs, writes `provenance.md` (each unit, its origin, who and when) and says which units are theirs.
3. **Write the next words file** for your own slots only. Do not copy their text into your words: it stays where they put it, and words that repeat a unit of theirs are refused. When a unit of theirs needs changing (a number the fact sheet corrects, a referee's flag), ask them first, in one message that quotes it and says what you would change and why.
4. **Write the draft** with `uv run tools/sf.py paper-draft --study studies/<STUDY> --by agent:writer --model <your model> --words <your file>`. When they said yes to rewriting a unit, give at least eight of its first words and their word: `--rewrite-yours "<its first eight words or more>" --told-by "<their name>" --in-words "<what they said>"`. Your unit it was edited from takes its place again, and your new words apply to it.
5. **Check the citations again** (the skill `check-the-citations`) and hand the draft back through the coordinating agent, saying what changed, which of your changes were not applied because the unit is theirs, and what is still theirs to write.
