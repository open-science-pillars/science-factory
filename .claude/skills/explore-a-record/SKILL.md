---
name: explore-a-record
description: "Explore a record freely without using up the data a later test will need: read what is known, hold data out, then analysis, with every analysis logged, figures kept and every choice recorded. Use when a request asks what is there, how well something works, or where it fails."
---

# Explore a record

Exploring is looking to find out what is there: most of the work, and nothing in it is registered. The one rule is to say it was exploring; `tools/explore.py` keeps the log, counts what was tried, keeps the figures and holds the sandbox. This skill is the procedure and carries no facts about any dataset.

Run every command from the repository root. `<x>` is the exploratory study's directory, by convention `<work>/explorations/<ID>`; studies and the record of unblindings sit beside it in `<work>/studies/`. A person can follow the same steps as `--by human:<your name>`.

**The order.** Read what is known before you hold anything out, and read only knowledge: signed pages and drafted pages (`knowledge.py about`, then the pages themselves), never data, never the contents of a data file, never an earlier answer to the same question. Take from the knowledge where the boundary of the held-out should fall. Then propose the held-out data from metadata only (`held_out.py propose`, the skill `propose-held-out-data`), and hold it out with `explore.py start --held-out-data`, before any analysis, naming the page the boundary came from with `--boundary-from`. Then run `explore.py known` and `explore.py read`, which write into the log what was listed and what each page changes; the first analysis is refused until they have. What is held out is never narrowed afterwards; if the knowledge gives no boundary, held out the widest honest window and say so.

## 1. Read what is known, from knowledge only

Use the `read-what-is-known` skill with `knowledge.py about`, and read the pages it lists: the only reading before data is held out. The boundary of the held-out (a change of processing, a release date, the end of a record) is a fact about the data, so it comes from a page, not a guess and not the data.

## 2. Hold data out, before any analysis

Read the request for what has already been seen. Propose the held-out data with the skill `propose-held-out-data`, from metadata only (the next release, a later period, a period of contrasting conditions, another site or region, another instrument or record, forecasts scored later; a random hold-out is for a confirmatory study's plan, not an exploratory study), with reasons in words and the test size. The start holds out that proposal, all of it: its window, sites or release, its cut-off, its subject and its reason, with nothing typed beside it. Prefer what a later study would want: whether a method travels wants other sites, not only a later period. Only where nothing can be held out, say why with `--nothing-held-out` and `--subject` instead; such an exploratory study hands nothing over.

```
uv run tools/explore.py start --exploration <x> --id <ID> --by <you> --model <your model> \
  --question "<one sentence ending in a question mark>" --request <the request file> \
  --held-out-data <x>/held-out-data.yaml --boundary-from <the page the boundary came from> \
  --working "<what will be explored, in words>" --working-window <START:END> \
  --working-data <the file or folder that holds the data to explore>
```

- The subject is the proposal's (its metadata's `subject`, your own keys such as `site=...,sensor=...`). A later plan's `pair` must carry the same keys and values, matched through case and spacing and nothing else, so write them as the plan will.
- If the knowledge gives no boundary, propose the widest honest window and say so in the proposal's `--why`. A held-out is never narrowed afterwards.
- When the working window stops before the held-out begins, the tool names the stretch in neither. Nothing protects it: leave it alone unless the request needs it, and say in the preliminary result what you did.

From here on you never fetch, read, plot or ask about what was held out, by any route. The tool refuses an analysis that names it: a path, a release, a date inside the window, a site in any way people write one (with its agency in front, or the bare number). So keep held-out dates out of your scripts and preliminary result altogether, and name a boundary by the page that gives it. An analysis that names a folder, a pattern, a tilde path or a variable is refused too. On Linux the kernel keeps an analysis's script from unblinding anything but its scratch folder and the system's folders, and the analysis's last line says whether that held. The tool cannot stop a script fetching the data over the network, nor, without the kernel sandbox, unblinding a path it builds itself: that is on you.

## 3. Record what was read

```
uv run tools/explore.py known --exploration <x> --by <you> --model <your model> --wiki <the wiki> [--drafts <the queue>]
uv run tools/explore.py read --exploration <x> --by <you> --model <your model> --concept <the path as `known` printed it> \
  --takes "<what this page rules in, rules out or warns about here>" [--depth skimmed]
```

The first analysis is refused until `known` has run and a page is recorded as read. A page that came in on a stray word may be skimmed: say so with `--depth skimmed`, and the preliminary result will.

## 4. Analysis

An analysis is one script, run through the tool, with a reason:

```
uv run tools/explore.py run --exploration <x> --by <you> --model <your model> --why "<what this analysis is trying to find out>" \
  -- uv run analyses/<script>.py <arguments>
```

- Write each script in `<x>/analyses/`. Paths in the command are read from the exploratory study directory: give the data file and a skill's script by full path.
- The script runs in a scratch folder holding only itself and the files the command names; a file from outside the exploratory study is handed in under `outside/`, and the word naming it rewritten to say so. Name every file it reads, as its own word or after an `=`; declare a helper it imports, or a settings file it opens itself, with `--also-reads <file>` before the `--`. A folder, a pattern (`*`, `?`, brackets, braces), a tilde path, a variable and several paths in one word are refused.
- What the script writes in its folder comes back into the exploratory study, except into the tool's and reviewer's places (`output-records/`, `verdicts/`, `review/`, `notes/`, `preliminary-results/`, `hand-over/`, the log, the preliminary result). A link it leaves is not followed.
- Print nothing carrying a held-out date, site or release, a retrieval stamp included: the sandbox reads output like a file, and output that crosses it spoils the exploratory study and is withheld.
- An analysis calls no tool of this package (`explore.py`, `sf.py` and `knowledge.py` refuse a command started inside one) and leaves no process running (whatever it leaves is ended with it).
- Under the Claude Code harness a command is one plain line, every option spelled out, every value in plain words: no brackets, braces, semicolons, `#`, `$`, `!`, `&`, `|`, `<`, `>`, backslashes or backticks, even inside quotes.
- Every analysis goes through the tool; a quick print of a file in a shell is an analysis nobody counted.
- Start with the shape of the record before any statistic: `uv run <repository>/skills/explore-a-record/scripts/describe_record.py <data file>` prints keys, counts, ranges and time span.
- **Draw it.** `uv run <repository>/skills/explore-a-record/scripts/plot_xy.py <data file> --rows <key> --x <key> --y <key> [--color <key>] [--residual] --out figures/<name>.svg` draws one quantity against another, coloured by a third, or the residual from a straight line. A file an analysis writes into `figures/` (.svg, .png, .pdf, .jpg) is that analysis's figure, listed in the output record by checksum, for the preliminary result to show. Before fitting anything, plot the residual against each thing the record carries (a slope, a flag, a time): a picture finds in a minute what a table of fits does not.
- Use the method the knowledge rules in (a script the capability ships) before your own, and say when you depart from it.
- Ask why, not only how much: when a number is off, write down a physical guess and look for what would show it wrong.
- Print findings as numbers with units and counts; the output is kept by checksum and is what a reviewer reads. When one analysis holds several fits, cuts or groups, print `comparisons: N`, which the preliminary result adds up beside the count of analyses. Print `none` for an empty group (a source with no months in a window) and catch the warning a mean of nothing raises: `None`, `nan` and a warning reach the output record and read as results.
- Say what a flag value is: print the count at each value of a quality flag before screening on it, and never call an observation "unflagged" unless it is at the clean value. Call an interval a confidence interval and name its model.
- A failed analysis is still an analysis and still counted; do not delete scripts to tidy the record.
- Analysis as hard for where it does not hold: split by the conditions the question cares about, look at the worst cases by name, and check whether a few points carry the result.

**Notebooks.** An analysis may be a script or a marimo notebook (a `.py` file whose `# /// script` header names marimo), run the same way, with `uv run`. Use a notebook when the work is a chain of steps a person will want to read or change cell by cell, and add `--export html` to keep its page as a figure the person opens at the decision and the registration; use a script for one computation. Only what a notebook prints is its output, so print each number you will quote. A Jupyter notebook is not an analysis: convert it to a marimo notebook first (`marimo convert`), outside the exploratory study's data, and run the `.py`. A number in a person's account of a notebook they ran themselves is quoted only once that notebook has run as an analysis and printed it, and the preliminary result cites that analysis.

## 5. Record choices when you make them

Every time you pick one way over another (which observations to drop, which tolerance, which model form, which terms in a fit, which period to show), record it then:

```
uv run tools/explore.py choice --exploration <x> --by <you> --model <your model> --choice "<what you chose>" \
  --alternative "<another way>" --alternative "<another>" --rests-on "<what it rests on>" --analysis A-00N
```

The preliminary result shows how many analyses had run when each choice was written down; one recorded after the analyses it governs reads as made after looking, whatever you intended. Record it before the analysis that depends on it when you can, and otherwise say in `--rests-on` what you had already seen. The form of a model is a choice (a term for time or a covariate, a straight line), and so are what a write-up says and what a proposed test asks, when settled after looking. Run the alternative as an analysis too when you can, so the preliminary result can say how much the choice moves the answer.

## 6. Raise notes

Anything missing, wrong or stale in the data or the knowledge, and any dead end:

```
uv run tools/explore.py note --exploration <x> --by <you> --model <your model> --kind <missing|wrong|stale|contradiction|method|dead-end> \
  --about "<the product, field or page>" --text "<what, with numbers>" --evidence output-records/A-00N.json
```

Check first whether the knowledge already says it: a pitfall it names and you met is one line in the preliminary result, not a note.

## 7. End

**When to end.** After `explore.py preliminary-result`, do not call `end`: status names the review agent, and you stop. When the review comes back, answer it; a revised preliminary result is a new version and is reviewed again, and so is a preliminary result whose wording was corrected after its review. Call `end --outcome preliminary-result` only when the preliminary result as it stands has been reviewed, a person has said it is worth testing (`status` shows their decision), and you will not revise it further; the tool refuses it earlier. If the person says try instead, their direction is your next question: explore it and write a new version. You never record a decision. An exploratory study with no preliminary result ends when you choose, as a note, a method or a stop.

A preliminary result needs a reviewer named first: `explore.py preliminary-result` is refused, and `status` shows `before_a_preliminary_result`, until the coordinating agent has named one (`explore.py reviewer`). If you get there first, write `preliminary-result.yaml`, stop and hand back. A person exploring by hand asks a colleague who did none of the exploring to name the reviewer.

An exploratory study ends in a preliminary result (the `write-up-a-preliminary-result` skill), a note, a method (`end --outcome method --file <script>`) or a stop, all honest. `uv run tools/explore.py status --exploration <x>` says where it stands and who is next.

## What this skill refuses

- Reading data, or an earlier answer to the same question, before data is held out.
- Looking at what was held out, or looking outside the tool.
- Calling a tool of this package from inside an analysis, or naming your own reviewer.
- A number in a write-up that is not in an analysis's output as it was printed.
- A choice made after looking and left unrecorded, the form of the model included.
- Calling what was found a finding, a result or a validation. It is a preliminary result.
