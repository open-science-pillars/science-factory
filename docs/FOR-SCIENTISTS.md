# For scientists: what you do

You ask Claude a question about your data. Claude and the agents it starts do the work: they explore, propose the fresh data that will check the idea, build and test the method, review, and write up. You do three things: you answer Claude's questions, you read what it prepares, and you approve and merge its pull requests on GitHub. Every act that is yours is one of those merges. Nothing else you do, and nothing an agent does, counts as your decision.

The commands, the files and the rules the tools hold are for the agents and maintainers: [FIRST-EXPLORATION.md](FIRST-EXPLORATION.md), [FIRST-STUDY.md](FIRST-STUDY.md), [WHAT-IS-ENFORCED.md](WHAT-IS-ENFORCED.md). You do not need them.

## Talking to Claude

Start a conversation in the repository where your science lives. Claude first asks the factory what waits on you and walks you through each item.

Early on, Claude asks you plain questions only you can answer, one at a time:

- What difference would matter to you, and where does that number come from?
- Which data could you supply that nobody working on this has looked at?
- For a lead: which part of the record do you trust least?
- At the lock: is the fresh data the agent proposed fair to the question?
- At the signature: is there anything in the finding you would not put your name to?

Your answers go into the request it writes, under "What you told the agent", in your words. If you do not know, say so: that is recorded too.

## What a pull request asks you

Each request an agent opens begins the same way, readable on a phone in about thirty seconds:

1. **What you are deciding.**
2. **What the agent recommends, and why.** Its view, never the decision. It may say merge, ask for changes, or close.
3. **What each answer leads to**: approve and merge, ask for changes, or close without merging.
4. **What being wrong would cost.**

Then what you told the agent, then a five-minute version (the figures that carry the claim, inline with their captions; what the reviewer said; what was tried; what it depends on), then the full record as links. Look at each figure yourself, not only its caption.

To decide, use GitHub's own buttons: **Approve** in the review, then **Merge**. To ask for changes, comment on the pull request; the agent writes it again. To say no, close it.

| The pull request | What it asks you | Who approves |
|---|---|---|
| **So what** on a lead | Is this lead worth confirming? Your answer (worth confirming, try instead, not interesting, needs an expert) and your words, as the agent took them down | the scientist |
| **Lock** | Lock this plan and code, so the fresh data is opened once and judged by these rules? | the scientist and the steward |
| **Void** | An opening's fetch failed and read nothing: may it be tried once more? | the scientist and the steward |
| **Signature** | Sign this finding as the steward, or record that you decline? | the steward |
| **Knowledge acceptance** | Accept these drafted pages into the wiki, signed by you? | the steward |
| **Factory update** | Bring the factory's definition and tools to a newer version? | the steward |

After the lock, you do nothing until something comes back. A workflow opens the fresh data once, when it has arrived, and opens an issue that tells you what came out, in the same shape. The finding is then written, reviewed by an agent that did none of the work, and comes to the steward as a signature request.

## The three standings

Every act of yours has a standing, shown wherever the act is:

- **practice**: typed at a command line, for trying the tools out. It counts for nothing, and a practice study never closes as a signed finding.
- **merge found, people not verified**: git shows the merge, which a copy of the repository could fake. Nobody has asked GitHub yet who approved.
- **verified**: GitHub, asked, said the merge was a pull request into the protected branch, approved by enough people other than its author. Only this counts.

The job that follows your merge records it and asks GitHub at once, so a merge normally becomes verified within minutes. If it stays at the middle standing, something in the set-up is wrong: run the settings check (below).

## What you set up once

An agent does the set-up: it copies the factory into your repository, fills in the definition and the workflows, and opens that as a pull request. What only you can do, in a browser:

1. **Create the repository** on GitHub, where your science lives.
2. **Make the repository's GitHub App**, so that agents open the requests and you can approve them (GitHub never counts the author's own approval). In your account's or organization's Settings, Developer settings, GitHub Apps, New GitHub App: any name, webhook off, repository permissions Contents, Pull requests and Issues read and write. Install it on this repository only.
3. **Add the secrets**: in the repository's Settings, Secrets and variables, Actions, add `SF_AGENT_APP_ID` (the App's ID) and `SF_AGENT_APP_KEY` (its private key, the whole file); then delete the downloaded key.
4. **Set the rules** for the protected branch (`main`): require a pull request, the approvals the definition asks, review from code owners, stale approvals dismissed, the status check `request-check`; block force pushes; allow merge commits and switch squash and rebase merging off. Let `github-actions[bot]` bypass the pull request rule, and nobody else: it records your acts.
5. **Turn on Pages** with the source GitHub Actions, for the report.

Then ask Claude to run the settings check: `uv run tools/doctor.py --repo .`, with a read token for that one command. It reads the branch rules or rulesets, Pages, whether the App opens requests, CODEOWNERS (who is asked to review each request, two accounts where the App is not set up, every login a real account), the required check, the merge methods and the secrets' names, and says exactly what is missing and where to fix it in a browser, one line each. Run it again after you change a setting. Without a token it says what it could not check; it never says all is well when it could not look.

## Where to look when something waits

- **GitHub's review requests.** When the App opens a request, GitHub asks the code owners of its folder to review it, so it appears in your notifications and under Pull requests, Review requests.
- **Claude.** Ask "what waits on me?" at the start of any conversation.
- **The tracking issue** of each study or exploration: a workflow keeps its stage label and the label `waiting-on-a-person` in step.
- **The waiting list**: `uv run tools/waiting.py` lists everything that waits on a person, oldest first, each with what is wanted, since when, and the page to open.
- **The report** on the repository's Pages: what every study and exploration did.

If a pull request's check fails, it says why in plain words: do not approve it, and ask Claude what it means.
