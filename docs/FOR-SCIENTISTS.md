# For scientists: what you do

You ask Claude a question about your data. Claude and the agents it starts do the work: they explore, propose the fresh data that will check the idea, build and test the method, review, and write up. You do three things: you answer Claude's questions, you tell it what you think of what it found, and you approve the few pull requests that cannot be undone.

Your decisions come in two kinds, by what they cost if wrong:

- **You tell the agent.** Whether a lead is worth confirming (or what to try instead, or that it needs an expert, or is not interesting), and which drafted pages go into the wiki. The agent records your answer in your words, with your name, as "told the agent". Nothing is opened, spent or signed on it.
- **You approve on GitHub.** The lock (the plan and the code, before the fresh data is opened), the void of a failed opening, and the steward's signature on a finding. Each is a pull request an agent opened; your approval is the decision, and GitHub merges it once the checks pass.

The commands, the files and the rules the tools hold are for the agents and maintainers: [FIRST-EXPLORATION.md](FIRST-EXPLORATION.md), [FIRST-STUDY.md](FIRST-STUDY.md), [WHAT-IS-ENFORCED.md](WHAT-IS-ENFORCED.md). You do not need them.

## Talking to Claude

Start a conversation in the repository where your science lives, wherever you use Claude. Claude first asks the factory what waits on you and walks you through each item.

Early on, Claude asks you plain questions only you can answer, one at a time:

- What difference would matter to you, and where does that number come from?
- Which data could you supply that nobody working on this has looked at?
- For a lead: which part of the record do you trust least?
- At the lock: is the fresh data the agent proposed fair to the question?
- At the signature: is there anything in the finding you would not put your name to?

Your answers go into the request it writes, under "What you told the agent", in your words. If you do not know, say so: that is recorded too.

## What a pull request asks you

Each request an agent opens begins the same way, readable in about thirty seconds:

1. **What you are deciding.**
2. **What the agent recommends, and why.** Its view, never the decision. It may say merge, ask for changes, or close.
3. **What each answer leads to**: approve and merge, ask for changes, or close without merging.
4. **What being wrong would cost.**

Then what you told the agent, then a five-minute version (the figures that carry the claim, inline with their captions; what the reviewer said; what was tried; what it depends on), then the full record as links. Look at each figure yourself, not only its caption.

To decide, use GitHub's own **Approve** in the review: that is the decision, and GitHub merges once the required checks pass (auto-merge). Until you approve, the check `request-check` says "Waiting on your approval: nothing is wrong". To ask for changes, comment on the pull request; the agent writes it again. To say no, close it.

| The pull request | What it asks you | Who approves |
|---|---|---|
| **Lock** | Lock this plan and code, so the fresh data is opened once and judged by these rules? | the scientist and the steward |
| **Void** | An opening's fetch failed and read nothing: may it be tried once more? | the scientist and the steward |
| **Signature** | Sign this finding as the steward, or record that you decline? | the steward |
| **Factory update** | Bring the factory's definition and tools to a newer version? | the steward |

A group that wants the so what and the knowledge acceptance as pull requests too can say so in the definition; then they appear here, and the steward's approval of an acceptance signs the pages.

After the lock, you do nothing until something comes back. A workflow opens the fresh data once, when it has arrived, and opens an issue that tells you what came out, in the same shape. The finding is then written, reviewed by an agent that did none of the work, and comes to the steward as a signature request.

## How your decisions stand

Working alone, you see "approved by you" for what you approved, and "you told the agent" for what you said; Claude names no standing unless something does not check out. The record, a group's views and public findings keep the full standing:

- **verified**: GitHub, asked, said the merge was a pull request into the protected branch, approved by enough people other than its author. Only this opens fresh data or signs a finding.
- **merge found, people not verified**: git shows the merge, which a copy of the repository could fake; GitHub has not been asked yet. The job that follows the merge asks at once, so this normally lasts minutes; if it stays, run the settings check (below).
- **told the agent**: what you told the agent, in your words, as it recorded them. It says exactly that: nobody checks who spoke. It steers the work and starts a confirming study's plan, never its lock.
- **confirmed on this machine**: local mode (below). You made the act in your own terminal, and this machine's ledger holds it. It opens fresh data and signs a local finding, labelled local everywhere, and claims nothing about anyone else verifying it.
- **practice**: typed at a command line, for trying the tools out. It counts for nothing, and a practice study never closes as a signed finding.

## Working on one machine, with no platform (local mode)

If you work alone and want no GitHub, the factory can run on your machine alone ([the local harness](../factory/harnesses/local/README.md)). The agent's session runs in a sandbox that may read the acts ledger and never write it. When a request is ready, Claude tells you; you read it (the thirty seconds first) and, if it is yours, run the one command it names in a terminal of your own, such as `uv run tools/sf.py lock --study studies/<study> --by human:<you> --local`. The command refuses inside the agent's sandbox, so an act in the ledger was made outside it.

A Mac is supported. The guard is the kernel: Landlock on Linux, and on a Mac Seatbelt, macOS's own sandbox, which the launcher puts on with `sandbox-exec` (the same sandbox also fences each look, and keeps it off the network). Elsewhere local acts still work, and every standing says "the agent's sandbox is not enforced by the kernel here". A local history can be rewritten: to show when you locked, push the repository to any remote, or post the checksum the command prints somewhere that keeps dates (a lock registered at OSF, for one). Moving to GitHub later keeps every local act's standing; new acts follow GitHub's route.

## What you set up once

An agent does the set-up: it copies the factory into your repository, fills in the definition and the workflows, and opens that as a pull request. What only you can do, in a browser:

1. **Create the repository** on GitHub, where your science lives.
2. **Make the repository's GitHub App**, so that agents open the requests and you can approve them (GitHub never counts the author's own approval). In your account's or organization's Settings, Developer settings, GitHub Apps, New GitHub App: any name, webhook off, repository permissions Contents, Pull requests and Issues read and write. Install it on this repository only.
3. **Add the secrets**: in the repository's Settings, Secrets and variables, Actions, add `SF_AGENT_APP_ID` (the App's ID) and `SF_AGENT_APP_KEY` (its private key, the whole file); then delete the downloaded key.
4. **Set the rules** for the protected branch (`main`): require a pull request, the approvals the definition asks, review from code owners, stale approvals dismissed, the status check `request-check`; block force pushes; allow merge commits, switch squash and rebase merging off, and tick **Allow auto-merge**. Let `github-actions[bot]` bypass the pull request rule, and nobody else: it records your acts.
5. **Turn on Pages** with the source GitHub Actions, for the report.

Then ask Claude to run the settings check: `uv run tools/doctor.py --repo .`, with a read token for that one command. It reads the branch rules or rulesets, auto-merge, Pages, whether the App opens requests, CODEOWNERS (who is asked to review each request, two accounts where the App is not set up, every login a real account), the required check, the merge methods and the secrets' names, and says exactly what is missing and where to fix it in a browser, one line each. Run it again after you change a setting. Without a token it says what it could not check; it never says all is well when it could not look.

## Where to look when something waits

- **GitHub's review requests.** When the App opens a request, GitHub asks the code owners of its folder to review it, so it appears in your notifications and under Pull requests, Review requests.
- **Claude.** Ask "what waits on me?" at the start of any conversation.
- **The tracking issue** of each study or exploration: a workflow keeps its stage label and the label `waiting-on-a-person` in step.
- **The waiting list**: `uv run tools/waiting.py` lists everything that waits on a person, oldest first, each with what is wanted, since when, and the page to open.
- **The report** on the repository's Pages: what every study and exploration did.

If a pull request's check fails, it says why in plain words: do not approve it, and ask Claude what it means.
