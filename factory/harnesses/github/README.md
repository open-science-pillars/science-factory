# The GitHub harness: every act by a person is a pull request

The lock, the steward's signature and a person's so what on a lead are the acts no agent makes. On one machine, where agents and people share one account, a name typed after `--by` cannot settle who acted. So each is one gesture on GitHub: an agent opens a pull request in the repository where the work lives, and a person approves and merges it on a protected branch. The agent is the author (the repository's GitHub App, below), the person is the approver, and GitHub decides who a person is. A clone cannot prove that people acted, so every act has one of three standings, and only GitHub's own answer, asked by `sf.py verify-acts` or `explore.py verify-so-what`, makes one `verified` (`docs/WHAT-IS-ENFORCED.md` has the table).

![An act by people: a tool writes the request, people approve and merge the pull request, it is recorded as a merge found, and only GitHub's answer makes it verified.](../../../docs/diagrams/acts-and-standings.svg)

**What has run on GitHub** is the first study repository's set-up: the request check, the report workflow, the agent's route opening a pull request as the App's bot, and the so-what job on a comment. What those runs showed, and what became of each, is section G of `docs/reviews/README.md`. No act has yet been verified there: `verify_acts.py`'s questions and the shapes of their answers are written from GitHub's documentation, and the scripts are tested as programs, on a throwaway repository and on answers written by hand in GitHub's shapes (`fixtures/`).

## What is in this folder

| File | What it is |
|---|---|
| `acts.workflow.yml` | the workflow, as a template: copy it to `.github/workflows/acts.yml` of the repository where the studies live |
| `agent-requests.workflow.yml` | on a push to a branch `agent/...`, opens the pull request with the repository's GitHub App, so its bot is the author; copy it to `.github/workflows/agent-requests.yml` |
| `waiting.workflow.yml` | keeps the label `waiting-on-a-person` in step on each tracking issue, from `tools/waiting.py`; for a hub it also puts `waiting.json`, with each tracking issue's assignees, on the branch `factory-status` |
| `update.workflow.yml` | weekly, opens a pull request that updates the factory when its source has moved (`tools/factory_update.py`) |
| `report.workflow.yml` | weekly and on push, publishes the report (`tools/report.py --html`) as one page on GitHub Pages; on a public repository the page is public, outcomes included. For a hub it also puts `report.json` on the branch `factory-status` |
| `openings.workflow.yml` | after a verified opening, writes it into the shared registry of openings (in the group's hub) as a STAC Item and opens a pull request there (`tools/openings.py record`); never run on GitHub |
| `findings.workflow.yml` | for a member of a hub: after the acts workflow, writes each signed finding whose lock and signature GitHub confirms now into the hub's catalog of findings as a STAC Item, and opens a pull request there (`tools/hub.py add-finding`); never run on GitHub |
| `hub/` | the templates `tools/hub.py init` writes into a group's hub: its page workflow (every member's report and waiting list, gathered onto Pages), its check on pull requests, its CODEOWNERS and its README; never run on GitHub |
| `factory-check.workflow.yml` | on a pull request touching `factory/`, validates it and posts the summary of the change; fails on invalid and on not validated |
| `verify_request.py` | the required check on a pull request that touches a study's `lock-request/` or `signature-request/`, or an exploration's `so-what-request/` |
| `record_act.py` | the job after the merge: writes the act into the study log (the so what into the exploration's) as a merge found, then has GitHub asked |
| `verify_acts.py` | what `sf.py verify-acts` and `explore.py verify-so-what` run: asks GitHub about the pull request, its reviews and the branch (or, for the fallback, the comment and its author's permission); holds the one function that calls GitHub |
| `CODEOWNERS.template` | who must approve a pull request that touches a request, the queue of drafts, the tools, the definition or the workflows |
| `fixtures/` | answers in GitHub's shapes, with placeholder logins, for the self-tests |
| `harness.yaml` | what this harness holds, and the address and token variables of the verification |

## How an act goes

1. The agent writes the request: `sf.py request-lock --study studies/<study>`, `sf.py request-signature --decision signed`, or, for a so what, `explore.py request-so-what --exploration explorations/<x> --answer <answer> --in-words "<what the person said>" --read-lead <sha>` after the person has told it their answer in plain words. Each makes the checks of the act, writes `EVIDENCE.md` (what a person is asked to approve, in plain words: for a so what, their answer and their words first, then the lead, its figures and the review) and `manifest.json` (the checksums of everything the act binds), and records nothing as done.
2. The agent pushes it by the commands the tool prints: a branch `agent/<act>-<name>`, a commit whose `Request-Body:` line names the evidence summary, a push. `agent-requests.yml` opens the pull request against the protected branch with the App's token, so the App's bot is its author.
3. The check `request-check` runs `verify_request.py` with the scripts, tools and definition of the protected branch, never those of the pull request. It passes when the manifest matches the files, the pull request targets the protected branch and changes nothing in `tools/`, `factory/` or `.github/`, enough people other than its author approve it, and no commit after an approval changed what it covered. It puts the evidence summary on the pull request with its figures shown (`--image-base`). On the pull request that sets the factory up, whose base has no factory yet, it passes with a note, and fails if that pull request also carries a request.
4. The people the definition names read it, approve, and merge. The merge is the act.
5. The job `record` runs `record_act.py`: the tool writes the act into the log under `platform:github`, standing `merge found, people not verified`; then `sf.py verify-acts` (`explore.py verify-so-what` for a so what) asks GitHub and records the answer, after which it stands `verified`. The job commits the log.
6. The opening of the fresh data (`sf.py open-held-out`) and the hand-over of a lead (`explore.py hand-over`) ask GitHub again for themselves, with a read token in `GH_TOKEN`. Without GitHub's answer they are refused. `--people-not-verified "REASON"` is refused unless the definition says `opening_without_verification: allowed-with-a-reason`.
7. Anybody can verify again, at any time: `GH_TOKEN=... uv run tools/sf.py verify-acts --study studies/<study> --by <name>` (`--report-only` writes nothing), or `explore.py verify-so-what --exploration explorations/<x>`.

**The so what's fallback**, where the pull request cannot be used (`fallback: comment` in factory.yaml): a comment on the tracking issue that begins `so-what: <answer>`, with lines `exploration: explorations/<name>` and `lead: <the first 16 characters of the lead's sha256>` (`ask-so-what` writes them into the question). The job `so-what` records it with `explore.py so-what --record-comment`, then asks GitHub about it. Whether its author belongs to the repository is GitHub's collaborator permission (`admin`, `maintain` or `write`, from `repos/{owner}/{repo}/collaborators/{login}/permission`), never the comment's `author_association`, which GitHub shows a job's token with less in it (an owner whose membership of the organization is private is shown as a contributor).

## The checklist, done once for a repository

1. Put copies of `tools/`, `factory/` and, for the built-in method, `methods/` and `examples/stand-alone/system-trial/` in the repository where the studies live, by a pull request (`docs/CREATE-A-FACTORY.md`, "Start in five steps").
2. Copy `acts.workflow.yml` to `.github/workflows/acts.yml`. If the protected branch is not `main`, change `branches:` in the workflow and `protected_branch:` in `factory/factory.yaml` (its `procedure.platform` block) to the same name. Put the repository's owner/name in `repository:` of that block, the one place the lock, the signature and the so what read it.
3. Copy `CODEOWNERS.template` to `.github/CODEOWNERS` with real logins or teams. GitHub never counts the pull request's author: with the App opening the requests (step 4), one person can approve, and without it name two accounts or more on each act's line (in a group, the second reader comes from the hub's people; `docs/FIRST-STUDY.md`).
4. Make the repository's GitHub App, once, in a browser: the Settings of the organization that owns the repository (or of your own account), Developer settings, GitHub Apps, New GitHub App. Any name and homepage; switch the webhook off; repository permissions Contents, Pull requests and Issues, each read and write; only this account may install it. Create it, note its App ID, generate a private key (a `.pem` file), and install the App on this one repository. In the repository's Settings, Secrets and variables, Actions, add `SF_AGENT_APP_ID` (the App ID) and `SF_AGENT_APP_KEY` (the whole `.pem`), then delete the downloaded key. Copy `agent-requests.workflow.yml` to `.github/workflows/agent-requests.yml`. Why: a session that acts through the person's own account makes the person the pull request's author, and GitHub never counts an author's approval, so the person could not approve their own lock or so what. The limit: the App is the author of the pull request, not of its commits, which are pushed through whatever account the agent's session uses.
5. Protect the branch: require a pull request before merging; require at least as many approvals as `approvals:` says; require review from code owners; dismiss stale approvals on new commits; require the status check `request-check`; require branches to be up to date; do not let administrators bypass; restrict who can push; no force pushes. Allow merge commits, and switch squash and rebase merging off (a squash merge is taken only if `merge_methods` lists `squash`; a rebase merge never).
6. Let the workflow's own identity push the one commit that records an act: allow `github-actions[bot]` to bypass the pull request rule, and nobody else. If that is not acceptable, have the `record` job open a pull request with the log instead.
7. The token for the verification, with the least it needs. In the workflow it is the job's own token. For a person who opens fresh data or verifies from a clone: a fine-grained token for this one repository, with read access to Contents and Pull requests, given as `GH_TOKEN` (or `SF_PLATFORM_TOKEN`) for that one command, never written into a file. With read access to Administration too, the verification also sees the branch protection in full.
8. For the report on Pages: Settings, Pages, Build and deployment, Source: GitHub Actions. Until then the report workflow says so and publishes nothing.
9. Take one pull request through, and see the summary appear, the act recorded, and its standing go from `merge found, people not verified` to `verified`. Then verify from a fresh clone with a token of your own. Nobody has done this step yet: what it shows wrong in `verify_acts.py` is fixed before a real study relies on it.

## Tracking studies on GitHub, set up once

**Labels.** The stage labels and the others are listed, with colours and descriptions, in `.github/labels.yml`. Make them, or bring them level, with one command that can be run again at any time (it needs `gh`, logged in to the repository):

```
uv run --with pyyaml python3 -c 'import subprocess, yaml
for l in yaml.safe_load(open(".github/labels.yml")):
    subprocess.run(["gh", "label", "create", l["name"], "--color", l["color"], "--description", l["description"], "--force"], check=True)'
```

**The request form.** `.github/ISSUE_TEMPLATE/request.yml` is the request as an issue form, labelled `stage: ask`. The issue is the study's tracking issue: save its text as the study's `request.md` and start the study with `sf.py start --request`, which binds it by checksum. Post the log fingerprints there.

**Milestones.** One milestone for the system trial and one for the first real study, each holding the issues it needs: the request, the holes a review raises (`hole`), what is owed (`owed`), and the decisions for the steward (`decision`, closed by the comment that decides).

**A Project board.** One board for the repository, with one item for each study's tracking issue, and three fields:

| Field | Kind | Values |
|---|---|---|
| Stage | single select | ask, plan, test, lock, open, review, signature, learn, closed |
| Kind of study | single select | exploring, confirming, system trial |
| Waiting on a person | single select | yes, no |

Save a view "Waiting on a person", filtered to that field, so the lock and signature requests and the drafts to accept are in one place. Keep the Stage field and the `stage:` label in step by hand; nothing sets them yet.

**What waits on a person.** `uv run tools/waiting.py` lists it for the repository, grouped by study and exploration, oldest first, each with its next step: a so what, a request to approve, an act to verify, a release to wait for, a blocked or failed opening, a draft for the steward (`--json` for the shape its docstring gives). Copy `waiting.workflow.yml` to `.github/workflows/waiting.yml` and list each tracking issue in `tracking-issues.yaml` (`studies/STUDY-1: 12`); on a schedule and on push the workflow writes the list to its job summary and keeps the label `waiting-on-a-person` on each issue in step. It has never run on GitHub.

## Practice

`sf.py lock --local-practice --by human:<id> --evidence <an https link>` records a lock from the command line, and `sf.py signature --local-practice` the same, for trying the tools out, for the examples and for the self-tests. Such a study says so in `status`, on its scorecard and in its finding, opens its fresh data only with `open-held-out --local-practice`, and never closes as a signed finding. Its standing is `practice`.
