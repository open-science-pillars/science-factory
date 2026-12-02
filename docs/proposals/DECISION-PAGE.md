# Proposal: a decision page for the scientist

*Proposed; nothing here is built. Build it after one study has gone through a registration, an unblinding and a sign-off.*

The scientist's interface is likely a web app. Today a person learns what waits from Claude's briefing, GitHub's review requests and `tools/waiting.py`, and acts on GitHub (or, in local mode, by one command in a terminal of their own). This proposal puts what waits on one page, and keeps the act where the model cannot make it.

## What it would be

A web page, one per repository, that lists what waits on the person, oldest first: each request's summary, then its five-minute version with the figures inline, then the record as links. Claude and the factory server (the MCP `briefing`, `status`, `preliminary-result`, `figure`) prepare and explain it: they answer the person's questions about the request beside it, in words. The page shows the steers too (a decision, a draft to accept), which the person answers by telling the agent, as now.

## Where the decision is made

On a surface the model cannot press:

- **GitHub's own review.** The page links each request to its pull request, and the person approves there. Nothing changes in the record or the verification: the approval is the decision, auto-merge merges, and GitHub's answer makes the act verified.
- **A passkey prompt per decision.** The page asks the browser for a passkey (WebAuthn) bound to that one request's checksum; the signed answer is the person's approval, verified as an approval is now. This needs a server that holds the public keys, and it is the larger build.
- **Local mode, first version.** A page served on this machine by a process outside the agent's sandbox, so its click writes the acts ledger, as `sf.py record-registration --local` does; the agent's session can read the page and never write the ledger. The standing stays `approved on this machine`.

## What it does not change

The record and the verification: the request files, the manifests, the logs, the ledger and every standing stay as they are, and the tools that read them do not depend on the page. A page that is down leaves every route working.

## Why after one study

What a person needs on the page is what the first real registration, unblinding and sign-off show they need. Built before, it would guess.
