# Running a hub for a group

*A reference for agents and maintainers. It uses the factory's names, as the commands and the record do (the lock, fresh data, the opening, a lead, the so what, a receipt, the steward); what a scientist reads says register the plan, hold-out data, unblinding, preliminary result, is it worth testing?, output record and the scientist who signs off, and [the words](WORDS.md) set the two side by side. The hub's page says stages and outcomes in the scientist's words.*

A **hub** is a repository kept by a group of scientists who share one factory and work in several study repositories, its **members**. It keeps no studies. It holds `hub.yaml` (the group, the factory it shares and its version, each member as public or private, and the people who work in each by GitHub login), the group's knowledge base, and two workflows: one gathers every member's report and waiting list into one page on GitHub Pages, the other checks each pull request. `tools/hub.py` does all of it; what it enforces is rows 1.39 and 1.40 of [WHAT-IS-ENFORCED.md](WHAT-IS-ENFORCED.md).

## When to have one

When two or more repositories share a factory and their people want one page of what each is doing and what waits on whom, and one knowledge base. One repository needs none: a few scientists can also share one study repository, with CODEOWNERS naming them all. A hub is for study repositories on GitHub, whose workflows publish what the hub reads; a scientist working alone in local mode needs none (`hub.py gather --member-clone owner/name=DIR` reads a clone, as the example does).

The hub shares no record of openings. A window of fresh data one member opened is not refused in another member, so the group agrees in words who opens what; each study's own log and `studies/openings.jsonl` still say what it opened. Findings stay in each member's studies.

## Set one up in three steps

**1. Make the hub.** Clone a new, empty repository, and from a clone of this one:

```
uv run tools/hub.py init --hub ../our-hub --name "Our group" --steward A-STEWARD \
  --member OWNER/STUDY-A=public:SCIENTIST-A,A-STEWARD --member OWNER/STUDY-B=private:SCIENTIST-B,A-STEWARD
```

It writes `hub.yaml`, a README, `.github/` (both workflows, and a CODEOWNERS naming the stewards for `hub.yaml`, the knowledge base and what the workflows run), `knowledge/` (OpenWiki layout), and a copy of `tools/` and `factory/`. Commit it, pin the copy (`tools/factory_update.py pin`), protect the branch with code owners' review and the `hub-check` check required, and turn Pages on. For private members add a secret `SF_HUB_TOKEN`: a fine-grained token or a GitHub App installation token for those repositories only, with read access to Contents (Pull requests read may stand beside it; the hub does not use it). It is written nowhere and never sent for a public member, which is read with no token.

**2. Join each member.** Copy from `factory/harnesses/github/` the report and waiting workflows. They also put `report.json` and `waiting.json` on a branch `factory-status` nobody merges, so the hub reads files, not logs, and nothing bypasses the protected branch. Each member's CODEOWNERS names two accounts or more on each act's line, as [FIRST-STUDY.md](FIRST-STUDY.md) says under "The second person". Agents read the group's knowledge with `--wiki` pointed at the hub's `knowledge/`, or through the factory server started with `--hub`. Drafts are accepted into the hub's base on a steward's word to the agent, as in a study repository; a page is signed only by a steward's own `Signed-by:` line or `verified` event, added in a pull request to the hub.

**3. Check and read it.** `uv run tools/hub.py check --hub .` validates `hub.yaml` (unknown keys refused), reads every member's pin and lists the versions side by side, naming a member behind the shared version and one that names only one person; a member it cannot read makes it `not validated`, never a pass. `hub.py gather --hub .` writes the combined lists into `view/`; `hub.py waiting --hub . --person YOUR-LOGIN` gives you yours. Each item says whom it waits on: the member's CODEOWNERS for a lock, a signature or a draft; else the tracking issue's assignees; else the member's people in `hub.yaml`.

## Who can read the page

`hub.yaml` says `page: public` or `page: private`. A public page shows anyone every public member's studies and explorations, their stages, the time each waited on a person and, once fresh data was opened, the outcome; a private member is listed and nothing it holds is shown. With `page: private` everything is shown, so publish it only where every reader may see every member, or not at all. The page's JSON goes with it. The knowledge base is as public as the hub.

![The top of a public hub page from the hub example: two members read, the public one shown and the private one listed as read and not shown, then what there is by stage, by outcome, and the time waiting on a person.](screenshots/hub-page.png)

## What has never run

Nothing here has run on GitHub: the hub's workflows, the members' steps that write `factory-status` (run only with bash against local bare repositories), Pages, a GitHub App token, and any read of GitHub's raw files or contents API (only a stand-in on the loopback address). Claude has not called the server's hub tools. `examples/hub/run.py` shows the rest.
