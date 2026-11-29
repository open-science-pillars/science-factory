# Running a hub for a group

A **hub** is a repository kept by a group of scientists who share one factory and work in several study repositories, its **members**. It keeps no studies. It holds `hub.yaml` (the group, the factory it shares and its version, each member as public or private, and the people who work in each by GitHub login), the group's knowledge base, the registry of openings, the **catalog of findings**, and two workflows: one gathers every member's report and waiting list into one page on GitHub Pages, the other checks each pull request. `tools/hub.py` does all of it; what it enforces is rows 1.39 to 1.41 of [WHAT-IS-ENFORCED.md](WHAT-IS-ENFORCED.md).

![A group: each scientist works through Claude on their own machine, where the working data stays, out of git, and each look gets a copy the tool writes; on GitHub each study repository pins one source definition, every act by a person is a pull request, merge or comment, and the hub reads each member and keeps the registry of openings and a catalog of verified findings; fresh data stays at its source until the opening.](diagrams/a-group.svg)

## When to have one

When two or more repositories share a factory and their people want one view of what waits on whom, one knowledge base, one registry so that no window of fresh data is opened twice, and one place to share signed findings. One repository needs none.

## Set one up in three steps

**1. Make the hub.** Clone a new, empty repository, and from a clone of this one:

```
uv run tools/hub.py init --hub ../our-hub --name "Our group" --steward A-STEWARD \
  --member OWNER/STUDY-A=public:SCIENTIST-A,A-STEWARD --member OWNER/STUDY-B=private:SCIENTIST-B,A-STEWARD
```

It writes `hub.yaml`, a README, `.github/` (both workflows, and a CODEOWNERS naming the stewards for every shared folder), `knowledge/` (OpenWiki layout), `openings/` and `findings/` (static STAC catalogs), and a copy of `tools/` and `factory/`. Commit it, pin the copy (`tools/factory_update.py pin`), protect the branch with code owners' review and the `hub-check` check required, and turn Pages on. For private members add a secret `SF_HUB_TOKEN`: a fine-grained token or a GitHub App installation token for those repositories only, with read access to Contents (Pull requests read may stand beside it; the hub does not use it). It is written nowhere and never sent for a public member, which is read with no token.

**2. Join each member.** Copy from `factory/harnesses/github/` the report and waiting workflows, and the openings and findings workflows with `HUB:` set to the hub, plus a secret `HUB_TOKEN` that may write the hub's contents and pull requests and nothing else. The report and waiting workflows also put `report.json` and `waiting.json` on a branch `factory-status` nobody merges, so the hub reads files, not logs, and nothing bypasses the protected branch. Each member's CODEOWNERS names two accounts or more on each act's line, as [FIRST-STUDY.md](FIRST-STUDY.md) says under "The second person". Agents read the group's knowledge with `--wiki` pointed at the hub's `knowledge/`, or through the factory server started with `--hub`. A lock request and an opening ask the hub's registry with `--registry "$(uv run tools/hub.py where --hub ../our-hub --what openings)"`. A page is signed only by a steward's own `verified` line, added in a pull request to the hub that a steward approves.

**3. Check and read it.** `uv run tools/hub.py check --hub .` validates `hub.yaml` (unknown keys refused), reads every member's pin and lists the versions side by side, naming a member behind the shared version and one that names only one person; a member it cannot read makes it `not validated`, never a pass. `hub.py gather --hub .` writes the combined lists into `view/`; `hub.py waiting --hub . --person YOUR-LOGIN` gives you yours. Each item says whom it waits on: the member's CODEOWNERS for a lock, a signature or a draft; else the tracking issue's assignees; else the member's people in `hub.yaml`.

## Findings shared

After a member's signature is recorded, its findings workflow runs `hub.py add-finding`. It asks GitHub now about both acts, and writes the finding into a branch of the hub, as a STAC Item with its provenance and the finding by checksum, only when both are verified and, for fresh data described as STAC, the opening is in the hub's registry. A practice finding never enters. `hub.py findings list` searches by data, period, verdict and member; `findings check` fails on an edited finding.

## Who can read the page

`hub.yaml` says `page: public` or `page: private`. A public page shows anyone every public member's studies and explorations, their stages, the time each waited on a person and, once fresh data was opened, the outcome; a private member is listed and nothing it holds is shown. With `page: private` everything is shown, so publish it only where every reader may see every member, or not at all. The page's JSON goes with it. The catalog, the registry and the knowledge base are as public as the hub.

![The top of a public hub page from the hub example: two members read, the public one shown and the private one listed as read and not shown, then what there is by stage, by outcome, and the time waiting on a person.](screenshots/hub-page.png)

The page also has, for each dataset in the hub's registry, its timeline: each Item an opening names, and which study of which factory opened it, practice or not, as the registry records it. `tools/openings.py timeline` gives the same view for one workspace, every period of the dataset from its STAC description. It is a view, never the record.

## What has never run

Nothing here has run on GitHub: the hub's workflows, the members' steps that write `factory-status` (run only with bash against local bare repositories), the findings workflow, the openings workflow into a hub, Pages, a GitHub App token, and any read of GitHub's raw files or contents API (only a stand-in on the loopback address). No finding has been verified by GitHub: the verified form has run only on a stand-in's answers inside a test's own process, which the command line refuses. Claude has not called the server's hub tools. `examples/hub/run.py` shows the rest.
