---
name: revise-with-you
description: "Take the scientist's edits and their co-authors' rounds from git, work out the origin of every paragraph from the differences between versions (written by you, drafted from facts, from a work, edited by you from a draft), and write the next draft without rewriting any paragraph of theirs unless they say so. Use after the first draft in full, at every round."
---

# Revise with you

The draft becomes the scientist's paper by their edits. Their words carry provenance like anything taken from a paper, and nobody tags anything by hand: the tool reads each version.

## How the origins are worked out

The tool keeps each version you wrote (`paper-drafts/<STUDY>/versions/`) and finds each of theirs in git, one per commit that changed `draft.md`, with its author and time. Comparing versions, it gives each paragraph one origin:
- **drafted from facts**: first written in a version of yours, with the places in the fact sheet that hold its numbers;
- **edited by you from a draft**: first seen in a version of theirs, close to a paragraph you drafted;
- **written by you**: first seen in a version of theirs, close to nothing that came before.

Each sentence that credits a work also has the origin **from a work**: the library entry and the passage the citation check named. The paper's AI-use statement is written from these counts, at each draft, and from nothing else.

## Steps

1. **Ask the scientist to commit their edits** in the repository, each round as its own commit, with their own name as git's author (co-authors with theirs). An edit not committed is refused: the tool takes who made an edit and when from git alone.
2. **Read the round**: `uv run tools/sf.py manuscript revise --study studies/<STUDY> --by agent:writer --model <your model>`. It records each version of theirs, writes `provenance.md` (each paragraph, its origin, who and when) and says which paragraphs are theirs.
3. **Write the next words file.** Every paragraph of theirs stays word for word: copy it into your slot as it stands. What they wrote in the Introduction and the Discussion is carried over by the tool. When a paragraph of theirs needs changing (a number the fact sheet corrects, a referee's flag), ask them first, in one message that quotes it and says what you would change and why.
4. **Write the draft** with `uv run tools/sf.py paper-draft --study studies/<STUDY> --by agent:writer --model <your model> --words <your file>`. When they said yes to rewriting a paragraph, give its first words and their word: `--rewrite-yours "<its first words>" --told-by "<their name>" --in-words "<what they said>"`. Without it, a change to a paragraph of theirs is refused.
5. **Check the citations again** (the skill `check-the-citations`) and hand the draft back through the coordinating agent, saying what changed and what is still theirs to write.
