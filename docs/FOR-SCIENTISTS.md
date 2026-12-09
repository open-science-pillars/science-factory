# For scientists: what you do

You ask Claude a question about your data. Claude and the agents it starts do the work: they explore, propose the held-out data that will check the idea, build the method and run its simulation study, review, and write up. You do three things: you answer Claude's questions, you tell it what you think of what it found, and you make the few decisions that cannot be undone. To see a whole study first, read [one study, as a conversation](WALKTHROUGH.md).

The commands, files and rules are for the agents and maintainers ([FIRST-EXPLORATION.md](FIRST-EXPLORATION.md), [FIRST-STUDY.md](FIRST-STUDY.md), [WHAT-IS-ENFORCED.md](WHAT-IS-ENFORCED.md)); you do not need them. They use the words you read here: you register the plan with `sf.py register`, the unblinding is `sf.py unblind`, a preliminary result is `preliminary-result.md`; [the words](WORDS.md) list each word and what a paper says.

## Your first hour

1. **Choose where you will make your decisions**: on your own machine, or on GitHub (the table below).
2. **Set it up**: [on your machine](#setting-up-on-your-machine) or [on GitHub](#setting-up-on-github). Claude does the copying; you do the few steps only a person can.
3. **Start Claude in the repository where your science lives** (on your machine, through the launcher) and ask your question in your own words.
4. **Answer what it asks**, and read each request it prepares for you ([what a request asks you](#what-a-request-asks-you)).

## Two ways to work

Only the place where you make your decisions differs.

![The same factory run two ways: on your own machine the agent works inside a kernel sandbox and you approve in your own terminal, into a record of approvals the sandbox cannot write; on GitHub the agent's App opens a pull request, you approve it, auto-merge merges it, and GitHub's answer verifies it.](diagrams/two-modes.svg)

| | On your own machine (local mode) | On GitHub |
|---|---|---|
| Suits | one scientist working alone, offline if need be | a study others will rely on, or a group |
| Runs on | a Mac, or Linux | any machine, with the repository on GitHub |
| How you register a plan or sign off | you run one command in a terminal of your own | you press **Approve** on the pull request the agent opened |
| What keeps the agent from doing it | the agent's session runs in a sandbox the kernel keeps (Seatbelt on a Mac, Landlock on Linux): it can read your record of approvals and never write it | GitHub never counts the author's own approval, and the agent is the author |
| How it stands | `approved on this machine` | `approved and checked`, once GitHub is asked |
| What it does not show | that anyone else checked | that the approvers are the right people |

You can start on your machine and move to GitHub later: approvals made locally keep their standing, and new ones follow GitHub's route.

## What you decide

Your decisions come in two kinds, by what they cost if wrong.

- **You tell the agent.** Your answer to a judgement call (a method choice that decides the answer, such as the model of the errors), that the review rounds have gone on long enough, whether a preliminary result is worth testing (or what to try first instead, or that it needs an expert, or is not worth testing), and which drafted pages join the wiki. The agent records your answer in your words, with your name, as "told the agent". Nothing is unblinded, used up or signed on it.
- **You approve.** Registering the plan (the plan and its code, before the held-out data is unblinded), the retry of an unblinding whose fetch failed, and the sign-off on a finding. The agent prepares each as a request; only you can approve it.

## Talking to Claude

Claude first asks the factory what waits on you and walks you through each item. Early on it asks plain questions only you can answer, one at a time:

- What difference would matter to you, and where does that number come from?
- Which data could you supply that nobody working on this has looked at?
- For a preliminary result: which part of the record do you trust least?
- Before you register the plan: is the held-out data the agent proposed fair to the question?
- At the sign-off: is there anything in the finding you would not put your name to?

If you do not know, say so. Your answers reach the record in your words: an answer that decides a method choice as a judgement call, and the rest under "What you told the agent" in the request that follows (the request to register the plan, or to sign off). An exploratory study has no place of its own for the early answers yet, so ask Claude to carry them into the next request.

**Before it explores, Claude reads what is published**, with a web search where the session has one, and cites what bears on your question with links ("What is published"); it never cites from memory, and says so when it found nothing or had no search. It also says what the model may already know about your data from its training: a test on a public record is unseen by this work, not by the model. Where there is a choice, it prefers held-out data that does not exist yet, such as the next release.

**Judgement calls come to you early.** When a method choice decides the answer (which readings to trust, how the errors hang together), Claude puts it to you in plain words, with each option and what it does to the answer, before the first review. The preliminary result and the plan show your answer.

**You can end the reviews.** Each review sorts its points, as a referee does, into major ones, which could change the conclusion, and minor ones, which only put a number or a word in order. Only a major point sends a preliminary result back for another round. When you think the rounds have gone on long enough, tell Claude: the preliminary result then comes to you with the open points listed, for you to weigh.

**The estimate comes first.** Every preliminary result, finding and request leads with the estimate and its interval in the plan's units, such as 0.26 C per decade (95 percent interval -0.13 to 0.64), and only then the verdict. Wording the factory finds loose comes with a plainer suggestion; only a claim beyond what the output record shows (such as "confirms" when the rule did not give supported) is refused.

## What a request asks you

Every request begins the same way, readable at a glance: **what you are deciding**; **what the agent recommends, and why** (its view, never the decision); **what each answer leads to**; **what being wrong would cost**.

![The top of a request to register the plan, as the tool writes it.](screenshots/registration-request-summary.png)

Then what you told the agent, a five-minute version (the figures, what the reviewer said, what was tried, what it depends on), and the full record. Look at each figure yourself, not only its caption.

| The request | What it asks you | Who decides |
|---|---|---|
| **Register the plan** | Register this plan and code, so the held-out data is unblinded once and judged by these rules? | the scientist and the responsible scientist, who signs off |
| **Retry a failed unblinding** | An unblinding's fetch failed and read nothing: may it be tried once more? | the scientist and the responsible scientist |
| **Sign off** | Sign off this finding, or decline? | the responsible scientist |
| **Factory update** (GitHub) | Bring the factory and tools to a newer version? | the responsible scientist |

**On your machine,** Claude tells you a request is ready. If the decision is yours, run one short command in a terminal of your own, in the repository, not in Claude's session:

```
uv run tools/sf.py register            # register the plan
uv run tools/sf.py sign-off            # sign off (or decline, if that is what the request asks)
uv run tools/sf.py retry-unblinding    # try a failed unblinding once more
```

There is nothing to look up or copy. The command finds the request that waits, shows you its top, says which name it records you under (from git's own settings), and asks `Approve? [y/N]` or `Sign off? [y/N]`. Only a yes records anything; it then prints the one checksum worth posting somewhere that keeps dates. It refuses where there is no terminal and inside the agent's sandbox, so an approval in the record was made by you, outside it. Then let the agent commit: the held-out data is unblinded only on a registration that is in a commit. To ask for changes, say so to Claude; to say no, answer no. [The local harness](../factory/harnesses/local/README.md) says more.

**On GitHub,** use GitHub's own **Approve** in the review. That is the decision: GitHub merges once the required checks pass (auto-merge). Until you approve, the check `request-check` says "Waiting on your approval: nothing is wrong"; if it fails, it says why in plain words, and you do not approve. To ask for changes, comment on the pull request; to say no, close it.

![The required check before you approve: Waiting on your approval, nothing is wrong.](screenshots/waiting-on-your-approval.png)

**What the simulation fixes before it runs.** Before a plan is registered, its method is run on simulated data where the answer is known (the simulation study of power, false-positive rate and interval coverage, each reported as "power 0.04 (needs 0.80)"). The pass marks and one seed are fixed the first time it runs, so a re-run gives the same rates. A pass mark you change afterwards is recorded with your reason, and the request to register the plan and the finding show it first, beside the factory's usual value.

**The rivals.** The plan may name the other explanations still in play, each in a sentence and, where it predicts a number, the range it predicts for the estimate, taken from a published work where there is one (a range tied to a published number is harder to caricature). Before you register, the request says which two predict the same thing as written and, from the simulation study (which must report it), how often this design would rule each out if another were true: for the walkthrough's warming study it would have said that nine years cannot tell no change from the published speed-up. After the unblinding the result page gives each rival one line, "ruled out by this record at the 95 percent level" or "still standing", and no more. A plan that names none says so when you are asked to register it.

**The study's design.** Some kinds of study ask for more than the usual plan, and the plan names its design to say so (factory version 0.61.0). The factory ships two: `validation`, a product or a method set against an independent reference, and `forecast` (below). Before any match-up is made the plan states the product and its version, the reference and each term of its own uncertainty (the reference is not the truth), the match-up rule and what it screens out, one primary metric with the others beside it, the conditions reported separately, whether the product was tuned on or already checked against any reference site; its simulation study puts in a known error, the reference's own error and a representativeness mismatch. With a requirement and where it comes from, the page reads "meets the requirement", "does not meet it" or "cannot tell"; with none, it is an estimate with no verdict, and says so. Your group can add designs of its own ([tailoring](TAILORING.md#your-studys-design)).

**A forecast.** The other design the factory ships, `forecast`: you write the forecast down, and registering the plan issues it, bound by its checksum, so it cannot be revised in place (a revised forecast is a new study that cites the old one). Data that already exist cannot be forecast; that is a test on a later period. The study then waits on the calendar, not on you, until its scoring date, and nothing is scored before it. One forecast cannot show skill, and its result page says so; a set of forecasts scored against a baseline such as persistence can.

**When the test cannot decide.** If the simulation shows the plan's rule could not tell a true idea from a false one on the data there will be, the simulation study says so when it runs, registering is refused, and Claude offers three ways on: register an estimate instead (what will be estimated, how, and how it is reported, fixed in advance, with no supported or refuted verdict), wait for more data, or stop. It never offers to move the pass marks to what the simulation happened to measure. An estimate registered in advance is unblinded once, written up and signed off like any plan, and its finding says plainly what it is.

After registration you wait. The held-out data is unblinded once, when it has arrived; you are told what came out; the finding is written, reviewed by an agent that did none of the work, and comes to you as a request to sign off.

## What you get at the end

**The result, on one screen**: `RESULT.md` in the study's folder, first in the request to sign off. The estimate with its interval, the verdict (none for an estimate registered in advance), what it is of, how it stands, a figure (the unblinding's or the finding's, or a line saying there is none), a line for each rival the plan named, and the caveats that would change the conclusion, in about 250 words of the agent's. The tool fills every number from the output record; the agent writes only the plain words, which the review checks. A preliminary result opens with the same screen. `uv run tools/sf.py sign-off` shows the page first, then the request's top.

**On request**, none of which changes the finding: a marimo notebook beside your studies whose first cell, "Reproduce the registered result", runs the registered analysis on the same inputs and stops if the number differs, then leaves a section headed "not registered" for your variations (`marimo export ipynb` for Jupyter); a table of what the exploring tried (log a variation with `registered.log_variation` and the paper draft lists it as not preregistered); built again (`sf.py notebook`), it keeps the cells you added, each where it stood, and its header as you left it, and says which cells it kept; where you changed a cell of its own, that cell is written afresh and your notebook as it stood is kept beside it, named in what the build says. The notebook names the study and the files a variation read by their paths from the notebook, so a study repository copied or cloned elsewhere runs its notebook and its variations again there; an older notebook is repaired by building it again; and a paper draft in Markdown and LaTeX. For the draft the tool writes a fact sheet from the record and the whole outline of a short letter (title, key points, abstract, data, methods with the simulation study, results with figures, conclusions, Open Research, the use of AI, contributions, references, a supplement); the writer writes the prose from the fact sheet in your field's words, and the tool refuses a number the record lacks or a word a journal would not print. The Introduction and the Discussion are yours, with the evidence for each listed. A referee pass by the review agent in a fresh context flags lines that sound machine-written and claims the record does not support.

Tailor these with your settings (below, under `outputs`): lengths, sections of your own, `paper_draft.after_sign_off: true` for a draft at the sign-off, `paper_draft.venue` (plain, agu or erl: the LaTeX class, the word limits, whether a plain-language summary is needed), `paper_draft.genre` (trend-detection-letter: its usual figures, sections and lengths) and `paper_draft.writing_sample` (a sample of your own writing for the draft's voice). No setting drops the number, the caveat or the standing.

## Your paper

When you want the paper, ask for it after the finding. An agent, the writer, drafts it outside the record and never touches the finding; you decide three things, each in a sentence or two. First the literature: it lists every work in the study's library with the role it proposes (method, data, comparison, context, contradicts, background) and what the work concludes, quoted from a passage, and you confirm them all at once or change a line. Then the figures: three or four, each with the one sentence a reader should take from it and the output record it is drawn from. Approve or change the plan; a figure that needs a number no record holds waits until the analyst has run the analysis that gives it. Then the draft: Results has a paragraph for each figure, Methods only what a reader needs to judge them, the process in the Supporting Information, the abstract last. The writer checks each sentence that credits a paper against the passages it relies on and what the paper concludes, and the referee reads them again.

The Introduction and the Discussion are yours. Where the works were read one at a time (factory version 0.59.0), the writer drafts both from its reading notes, each marked in the draft and its PDF as a draft for you to rewrite and flagged until you edit it or tell the writer it stands; `outputs.paper_draft.draft_from_readings: false` leaves both to you. Edit anything else in `draft.md` too, and commit each round in git, as your co-authors will (an edit you have not committed stops the writer, because git is what says who made it). The writer's next draft is merged around your text: what you wrote, changed or deleted stands, in its place, unless you tell it otherwise; edits in `draft.tex` are refused, not kept, so make them in `draft.md`. The draft's statement on the use of AI is computed from those versions. Set `outputs.paper_draft.genre: trend-detection-letter` for a letter on whether a trend has changed. [The writer](WRITER.md) has the steps, the origins and what is not held.

## Your settings

Once you have run a study, [tailoring the factory](TAILORING.md) gathers your settings, your library, your paper and your own methods in one short guide, with worked examples. Most people use two files. **Yours**, `~/.science-factory/settings.yaml`, holds what you want in every study: your usual venue, a sample of your writing, sections you always add. **The study's**, `factory/settings.yaml` in the study repository, is committed and holds what the study's scientists agree on; a key set there wins over yours. For example:

```yaml
outputs:
  paper_draft:
    venue: agu
  result_page:
    sections: [What we do next]
```

`uv run tools/sf.py settings` prints every setting in force and the layer (the file) that set it; `uv run tools/sf.py settings --why outputs.paper_draft.venue` explains one. A misspelled key is refused with the key it most likely meant. Settings that touch the science (the usual pass marks of the simulation study and your method's own settings) are frozen into the study's record when you register the plan, so changing a file later never moves a registered study; the writing settings apply whenever the page or the draft is written. A group, a file for you alone in one study, and `--set` on one command are further layers, and the factory's floors sit above all of them: [the settings](SETTINGS.md) has the table.

## Your library

The papers a study stands on are kept in a library, in two places. **Yours** is `~/.science-factory/library/`, on your machine: the works you use often and your own, with their full texts, which never leave it. **The study's** is `library.yaml` in the study's folder: for each work its DOI (or another stable id for unpublished work), its title, authors and year, where it came from (found by Claude, or added by you), the passages relied on with where they are, its role in the paper, and whether it has been retracted, with the date that was checked. It holds short passages, never a full text.

Every work enters one way: `uv run tools/sf.py library add <a DOI or a file>`, which you or Claude run; it reads the DOI's record where there is network and says so where there is none. Claude proposes each work's role (method, data, comparison, context, contradicts or background); tell it when you agree or want another, and it records your words. Claude cannot move a work out of contradicts, or out of a role the analysis relied on, without your word. The plan's list of what is published and the paper draft's citations name these entries, and nothing else: a citation with no entry, or of a work retracted as last checked, is refused. Each work's retraction is asked again before you register the plan and before a paper draft, and when it cannot be asked (no network, or your own unpublished work), the request and the draft say so with the date of its last check. A work the analysis relied on must appear in the paper, and a work that contradicts the result must be discussed in your Discussion, not only cited; `uv run tools/sf.py paper-draft --check` holds your draft to that. [The library](LIBRARY.md) has the six roles, the commands and the checks.

**Seeding with your own work.** Give Claude a paper, a draft or notes of your own and it seeds it into your library (`sf.py library seed`), reads it, and shows you its claims, methods and datasets one by one, each with the passage it comes from; you confirm each, and nothing is used before you do. Every dataset you confirm becomes data you have already analysed, which the held-out data must avoid, in every repository; you can take a confirmation back. A claim you confirm can start a question ("Does the 2019 result hold in the newer data?"), and that study says throughout that it tests your own claim, and asks the reviewer to write a line on confirmation bias in their own words. [Seeding with your own work](LIBRARY.md#seeding-with-your-own-work) has the details.

## How your decisions stand

Working alone (the setting `audience: one-scientist`, or a CODEOWNERS file naming only you), you read "approved by you" and "you told the agent", and Claude names no standing unless something does not check out. The record, a group's views and public findings keep how each decision stands, one of five:

- **told the agent**: your words, as the agent recorded them; nobody checks who spoke. It steers, and never unblinds or signs off.
- **approved on this machine**: approved in your own terminal and held in this machine's record of approvals. It unblinds and signs off, marked local everywhere, and claims nothing about anyone else checking it.
- **approved on GitHub, not checked**: git shows the merge, which a copy could fake; GitHub has not been asked yet (normally minutes).
- **approved and checked**: GitHub, asked, said people other than the request's author approved it on the protected branch. On GitHub only this unblinds or signs off.
- **practice**: typed at a command line, to try the tools out. It counts for nothing.

## Setting up on your machine

You need `git` and [`uv`](https://docs.astral.sh/uv/).

1. **Clone this repository** beside the repository where your science lives (`git clone https://github.com/open-science-pillars/science-factory`).
2. **Ask Claude, started in your repository, to set the factory up in local mode from that clone.** It follows the five steps of [defining your own factory](CREATE-A-FACTORY.md#start-in-five-steps): it copies the factory in, sets the factory's platform to `harness: local` and the study's setting `audience: one-scientist` (in `factory/settings.yaml`), records the change, pins the copy so it can receive fixes, and renders the files Claude Code reads. Read what it changed, and let it commit.
3. **Quit Claude, and from now on start it through the launcher**, every time: `uv run factory/harnesses/local/sandboxed.py -- claude`. It puts the agent's whole session in the sandbox; a session started any other way is not kept out of your record of approvals.
4. **Run the settings check** yourself: `uv run tools/doctor.py --repo .`. It says whether the kernel sandbox is here, whether the record's folder is yours alone, and whether Claude Code's settings deny it.

![doctor.py on a repository in local mode: the kernel sandbox is here, the analyses are sandboxed, the folder of the record of approvals is not made yet, and the rendered settings deny the agent writes to it.](screenshots/terminal-doctor-local.png)

The same kernel sandbox (Seatbelt on a Mac, Landlock on Linux) keeps each of the agent's analyses of the data to its scratch folder. On Windows local approvals still work, and every standing says "the agent's sandbox is not enforced by the kernel here".

Two things to know. A local history can be rewritten: to show when you registered the plan, push the repository to any remote, or post the checksum the command prints somewhere that keeps dates. And a random hold-out is drawn from a random value your first registration makes and keeps in your record of approvals, where the agent cannot change it; registering again does not draw again.

## Setting up on GitHub

An agent copies the factory into your repository, fills in the factory and the workflows, and opens that as a pull request. What only you can do, in a browser:

1. **Create the repository** on GitHub, where your science lives.
2. **Make the repository's GitHub App**, so that agents open the requests and you can approve them. In Settings, Developer settings, GitHub Apps, New GitHub App: any name, webhook off, repository permissions Contents, Pull requests and Issues read and write. Install it on this repository only.
3. **Add the secrets**: in the repository's Settings, Secrets and variables, Actions, add `SF_AGENT_APP_ID` (the App's ID) and `SF_AGENT_APP_KEY` (its private key, the whole file); then delete the downloaded key.
4. **Set the rules** for the protected branch (`main`): require a pull request, the approvals the factory asks, review from code owners, stale approvals dismissed, the status check `request-check`; block force pushes; allow merge commits, switch squash and rebase merging off, and tick **Allow auto-merge**. Let `github-actions[bot]` bypass the pull request rule, and nobody else: it records your approvals.
5. **Turn on Pages** with the source GitHub Actions, for the report.

Then ask Claude to run the settings check, `uv run tools/doctor.py --repo .`, with a read token for that one command: one line for each thing missing and where to fix it, and, without a token, what it could not check.

## Where to look when something waits

- **Claude.** Ask "what waits on me?" at the start of any conversation.
- **The waiting list**: `uv run tools/waiting.py` lists everything that waits on a person, oldest first, each with what is wanted, since when, and the step to take (on your machine, the command to run). `uv run tools/sf.py status --study studies/STUDY-1` and `uv run tools/explore.py status --exploration explorations/EXPLORATION-1` say where one piece of work stands, in sentences.
- **On GitHub**: your review requests (GitHub asks the code owners of a request's folder when the App opens it), and the label `waiting-on-a-person` on each study's tracking issue.
- **The report**: `uv run tools/report.py --workspace . --html report.html`, or on GitHub the repository's Pages: what every study and exploratory study did.
