# The first confirmatory study: a reference for agents and maintainers

*A reference for agents and maintainers: the commands an agent runs, and what each prints. A scientist reads [FOR-SCIENTISTS.md](FOR-SCIENTISTS.md) instead. It uses the one vocabulary of [the words](WORDS.md), which the commands and the record use too. The page follows GitHub mode; [the last section but one](#in-local-mode) says what changes on one machine.*

A confirmatory study tests one claim, stated in advance, once, on held-out data. Make your first the **system trial**: every stage, both acts as real GitHub pull requests, on a blind test case the tool seals at the unblinding, so nobody knows the answer until the responsible scientist has decided. It tests the factory, not the world, and needs no data of your own; the last section says what changes in a study of your own.

**What has been run** (in scratch repositories): the set-up and block 1 at 0.48.0, with a local bare repository standing in for GitHub (and, at 0.43.0, the required check run by hand on the pushed branch with GitHub's shapes written by hand, which said "Waiting on your approval: nothing is wrong"); the local variant at 0.48.0 on Linux, from the set-up to `system-trial-accepted`. Everything on GitHub after the push has never run: this page is that first run.

## What you need

- **Your own GitHub repository**, where the science lives (here `my-science`), cloned beside this one. It holds its own copy of `tools/`, `factory/`, `methods/` and the trial's plan ([CREATE-A-FACTORY.md](CREATE-A-FACTORY.md) says why).
- **The checklist done once** ([factory/harnesses/github/README.md](../factory/harnesses/github/README.md)): workflows, code owners, the repository's GitHub App (so that agents open the requests and you approve them), protected branch, `request-check` required.
- **A tracking issue** there, for the two log fingerprints.
- **A read token**: fine-grained, this repository only, read access to Contents and Pull requests, given as `GH_TOKEN` only to the commands below that carry it.
- `git`, `uv`, and bash or zsh.
- **A second person**, below.

## The second person

GitHub never counts a pull request's author. When the App opens each request, its bot is the author and your approval counts; without it, somebody else must approve, and a repository with one person can register nothing for real on GitHub (practice works, and so does local mode). The group's rule may still ask for a second reader: name two accounts or more on each act's line of `.github/CODEOWNERS` (the template shows three for the registration): for the registration someone who did not write the request or do the exploratory study, for the sign-off a responsible scientist who is not the scientist who asked. In a group with a hub ([A-GROUP.md](A-GROUP.md)), `uv run tools/hub.py check` warns of a member that names only one person.

## Set up, once

```
git clone https://github.com/open-science-pillars/science-factory
git clone https://github.com/OWNER/REPO my-science
cp -r science-factory/tools science-factory/factory science-factory/methods my-science/
mkdir -p my-science/examples/stand-alone
cp -r science-factory/examples/stand-alone/system-trial my-science/examples/stand-alone/
cd my-science
sed -e 's|example-org/example-studies|OWNER/REPO|' -e 's|^version: \([0-9.]*\) |version: \1+local.1 |' \
  factory/factory.yaml > factory.yaml.new
mv factory.yaml.new factory/factory.yaml
uv run tools/sf.py log-change --study studies/SETUP --by human:YOUR-ID --log factory/change-log.jsonl \
  --problem "the factory names the example repository" \
  --change "repository: the platform the acts share (procedure.platform) names OWNER/REPO, under a +local.1 version" \
  --rationale "the acts are verified on the repository where the studies live" \
  --predicted "check_factory.py says VALID"
uv run tools/sf.py log-change --study studies/SETUP --by human:YOUR-ID --log factory/change-log.jsonl \
  --problem "the factory has not run end to end with a person's registration and sign-off" \
  --change "The system trial: TRIAL-1 through every stage." \
  --rationale "No run has gone past the registration." \
  --predicted "A firm outcome that the sealed answer confirms, and every check passing."
uv run tools/check_factory.py
uv run tools/factory_update.py pin --repo . --source ../science-factory
```

Put your repository's owner/name for `OWNER/REPO` in all three places, and your id for `YOUR-ID`. The second `log-change` is the trial's prediction: it writes `factory/change-log.jsonl`, and a pull request that carries a request may change nothing under `factory/`, `tools/` or `.github/`, so it goes in now. The trial's plan is copied because the system trial runs it. Naming the repository changes the acts by people, so the validator wants a new version and a change-log record that names the acts; `log-change` writes it. Expect `check-factory: VALID`. The pin (`factory-pin.yaml`) names the commit you copied, so the copy can be updated later. Commit these, `studies/SETUP/` and the pin included, by a pull request before the first study, and merge it.

In every shell you use for the study:

```
sf() { uv run tools/sf.py "$@"; }
st() { uv run methods/gain/system_trial.py "$@"; }
T=examples/stand-alone/system-trial
W=studies/TRIAL-1
C=factory/change-log.jsonl
D=$(mktemp -d)
ME=human:YOUR-ID
M=THE-MODEL
```

`ME` is your id, typed only at the reveal in block 4. `M` is the agents' model, carried by an agent's commands only. With no agent at hand a person may type the agent's lines under its name; the log records that.

## 1. Agent: the tests, on a branch

```
git switch -c agent/registration-TRIAL-1
mkdir -p $W
sed -e 's/^study: .*/study: TRIAL-1/' -e 's|\.\./\.\./\.\./methods|../../methods|' \
  $T/analysis-plan.yaml > $W/analysis-plan.yaml
sf start --study $W --id TRIAL-1 --by agent:coordinating --model $M \
  --question "In the blind test case, is the gain that was put in within five percent of one?"
sf fit --study $W --by agent:coordinating --model $M --file fit.yaml
sf check-plan --study $W
sf test simulation-study --study $W --by agent:analyst --model $M
sf test working-data --study $W --by agent:analyst --model $M
sf dry-run --study $W --id unblinding-path --by agent:analyst --model $M
sf note --study $W --by agent:analyst --model $M --kind method \
  --about "the system trial: the notes path" \
  --text "Raised on purpose, so that the trial takes one note from raising to resolution."
sf curation-list --study $W
sf request-registration --study $W --by agent:coordinating --model $M --recommend merge \
  --why "The tests and the dry run passed on this plan and code." \
  --asked "What difference would matter to you?=The sealed answer, exactly: this is a system trial."
git add -- $W
git commit -m "Request to register the plan: TRIAL-1" -m "Request-Body: $W/registration-request/EVIDENCE.md"
git push -u origin agent/registration-TRIAL-1
```

`fit.yaml` is the coordinating agent's fit note, from `factory/agents/coordinating/skills/note-the-fit/fit-template.yaml` (`good-fit`: the answer is exact). Expect `started TRIAL-1`, `fit note recorded`, `plan check: the analysis plan is complete`, `simulation study: pass (exit 0)` after a minute or two (that first run fixes the plan's criteria and draws the study's seed, which the plan passes as `--seed {seed}`; when the rates miss the criteria it says so instead of `pass`, and the registration request is refused), `working data: pass (exit 0)`, `dry-run unblinding-path: pass (exit 0)`, `note NOTE-001 recorded`, `curation list: 1 open note(s) across 1 subject(s)` and `registration request written`, and the agent's route: the branch, commit and push above, as the tool prints them. The `Request-Body:` line makes the evidence summary the pull request's description. The App opens the pull request from `agent/registration-TRIAL-1` into `main` and turns auto-merge on; without the App, open it yourself. Until a person approves, the check `request-check` stands `action_required`, "Waiting on your approval: nothing is wrong".

## 2. You: read and approve. That is the registration.

Read the evidence summary the check posts (also `$W/registration-request/EVIDENCE.md`): the question, each rule with its criteria, the factory's usual values and the measured rates, the seed, the held-out data (here a blind case made at the unblinding), what is held out and every change to it, every figure with its caption, the code by checksum, the factory and its models, the open notes. Look at each figure yourself: a table can agree with a claim a picture shows is wrong. Approve; auto-merge merges once the checks pass, and nothing is typed.

![The summary of TRIAL-1's registration request, as the tool writes them: what you are deciding, the agent's recommendation as its view, what each answer leads to, what being wrong would cost, and what you told the agent.](screenshots/registration-request-summary.png)

![The required check before anyone approves: Waiting on your approval, nothing is wrong; four checks passed and the approval waiting, by people other than the App's bot.](screenshots/waiting-on-your-approval.png)

The workflow's `record` job writes the registration into the log on `main`, asks GitHub, and prints a fingerprint `SEQ:HASH`: post it on the tracking issue. `GH_TOKEN=YOUR-READ-TOKEN sf status --study $W` asks GitHub for the registration's standing (without the token it can say no more than `approved on GitHub, not checked`); it must be `approved and checked` before the unblinding.

## 3. Agent: the unblinding, the write-up, the review

```
git switch main
git pull
git switch -c agent/sign-off-TRIAL-1
REGISTRATION=REGSEQ:HASH
GH_TOKEN=YOUR-READ-TOKEN uv run tools/sf.py unblind --study $W --by agent:coordinating --model $M
UNBLINDING=UNBLINDSEQ:HASH
git add -A -- . ':(exclude)studies/*/sealed/*'
git commit -m "TRIAL-1: the unblinding"
```

For `REGSEQ:HASH` put the fingerprint from the tracking issue; for `UNBLINDSEQ:HASH` the one the unblinding prints (post it too). The unblinding asks GitHub whether people approved the registration's merge, and refuses, using nothing up, without a token or network. It prints `Unblinded: the held-out data (test held-out) was unblinded once (unblinding 1). Outcome under the registered rules: ...`, with `supported`, `refuted` or `inconclusive`.

The analyst writes `$D/writeup.md` from `$W/output-records/held-out.json` only; a fresh review agent that did none of this writes `$D/verdict.md`:

```
sf attach --study $W --by agent:analyst --model $M --file $D/writeup.md
sf review --study $W --by agent:review --model $M --verdict approve --file $D/verdict.md
sf check-log --study $W --anchor $REGISTRATION --anchor $UNBLINDING --change-log $C
sf request-sign-off --study $W --by agent:coordinating --model $M --decision signed \
  --anchor $REGISTRATION --anchor $UNBLINDING --recommend merge --why "The review approved, and every number in the write-up is in the output record."
git add -A -- . ':(exclude)studies/*/sealed/*'
git commit -m "Sign-off request: TRIAL-1" -m "Request-Body: $W/sign-off-request/EVIDENCE.md"
git push -u origin agent/sign-off-TRIAL-1
```

A system trial has no result page. A study whose plan has a headline gets one right after `attach`, before the review: `sf result --study $W --by agent:analyst --model $M --file $D/result-words.yaml` (the skill `write-the-result-page`), and the request to sign off refuses without it and shows it first. After the unblinding, on request: `sf notebook --study $W --by agent:analyst --model $M` and `sf paper-draft --study $W --by agent:analyst --model $M` write beside the studies (`notebooks/` and `paper-drafts/`, which the local launcher makes), never into the study.

Expect `sign-off request written`; the App opens a second pull request. The sealed answer stays in `$W/sealed/`, out of both commits; only this instruction stops anyone in the workspace reading it.

## 4. You: decide, then reveal the answer

Read the outcome, the unblinding's figures, the write-up and the review. Here signed means "I accept this trial if the sealed answer shows the factory was right". Approving is the sign-off; auto-merge merges it, and the workflow records and verifies it. Then:

```
git switch main
git pull
git switch -c trial-1-close
st verdict --study $W --by $ME --anchor $REGISTRATION --anchor $UNBLINDING
```

It prints the gain put in, what the factory said, and `right`, `not wrong (inconclusive)` or `WRONG`, into the log.

## 5. Agents: learn and close

```
sf resolve --study $W --by agent:curating --model $M --note NOTE-001 --disposition declined \
  --comment "raised on purpose; nothing to route"
GH_TOKEN=YOUR-READ-TOKEN sf scorecard --study $W --anchor $REGISTRATION --anchor $UNBLINDING
sf log-change --study $W --by agent:coordinating --model $M --log $C \
  --problem "the factory has not run end to end with a person's registration and sign-off" \
  --change "The system trial: TRIAL-1 through every stage." \
  --rationale "No run has gone past the registration." \
  --predicted "A firm outcome that the sealed answer confirms, and every check passing." \
  --observed "The verdict was right and every check passed."
GH_TOKEN=YOUR-READ-TOKEN sf close --study $W --by agent:coordinating --model $M --outcome system-trial-accepted \
  --anchor $REGISTRATION --anchor $UNBLINDING
git add -A
git commit -m "TRIAL-1: the verdict and the close"
git push -u origin trial-1-close
```

Done when `sf status --study $W` says `closed` (the close asked GitHub about both acts, with the token), the verdict is `right`, and a third pull request with this commit is merged. `sf contribution --study $W` writes who did each step as a paragraph for a paper; the finding already carries it. If something else happened, write `--observed` in your words.

**When the verdict is not `right`.** About one trial in eight is inconclusive. Close the second pull request unmerged, have the agent request again with `--decision declined`, merge that, close with `--outcome system-trial-declined`, and run `TRIAL-2` beside it with new branch names. `WRONG` is a defect in the factory: raise a note before the close.

## In local mode

On one machine there is no App, CODEOWNERS, token, second person or posted fingerprint: the tools find the log's fingerprints themselves, so no command below takes `--anchor`. What changes, as run on Linux at 0.48.0:

- **Set-up.** In `procedure.platform` keep only `harness: local`; in `acts_by_people` set each `route: local` and the registration's `unblinding_needs: approved-on-this-machine`; give the version a `+local.1` and record it with `log-change` ([the local harness](../factory/harnesses/local/README.md)). Render the Claude Code files, start every agent session with `uv run factory/harnesses/local/sandboxed.py -- claude`, and run `uv run tools/doctor.py --repo .`: with the files rendered it says the settings deny the agent writes to the ledger's folder.
- **The requests.** The same commands, `--why` and all. The summary may take 150 words; over that the request is refused with the words it takes and how many `--why` may have. The tool prints the command for the person instead of a branch and a push.
- **The registration.** The person, in a terminal of their own and outside the sandbox, in the repository: `uv run tools/sf.py register`. It shows the summary, says the name it records (from git's settings) and asks `Approve? [y/N]`; a yes prints the act's checksum and `approved on this machine`. Inside the sandbox it refuses before anything is recorded. Then commit the study and the ledger (`git add -A && git commit`): the unblinding refuses a registration that is not in a commit, and says so.
- **The unblinding** needs no token: `sf unblind --study $W --by agent:coordinating --model $M`.
- **The finding's first line** must be, word for word, `LOCAL: this study's approvals were made on one machine, outside the agent's sandbox, and kept in its record of approvals; nobody else has verified them.`
- **The sign-off**, by the person: `uv run tools/sf.py sign-off`, which asks `Sign off? [y/N]`; then the verdict, `st verdict --study $W --by $ME`.
- **The close.** A study of your own closes as `finding-signed`, marked local. The trial, with the verdict `right`: `sf close --study $W --by agent:coordinating --model $M --outcome system-trial-accepted`, which needs no token and is marked local too.

## A study of your own: the held-out data proposed

A real study differs in its plan, written from `factory/templates/analysis-plan.yaml` with your method, and in its held-out data. The analyst proposes it from a STAC description of the data before the first test (skill `propose-held-out-data`; `held_out.py describe --stac DIR` writes one from a file's date column):

```
uv run tools/held_out.py propose --metadata YOUR-STAC/collection.json --kind later-period --from 2025-01-01 \
  --what "WHICH DATA" --why "WHY IT SUITS THE QUESTION" --unfair "WHAT WOULD MAKE IT UNFAIR" \
  --by agent:analyst --model $M --out studies/STUDY-1-held-out-data.yaml --studies studies
```

The plan names it under `data.held_out` as `held_out_data: ../STUDY-1-held-out-data.yaml`. A study from an exploratory study names the hand-over's copy ([FIRST-EXPLORATION.md](FIRST-EXPLORATION.md)), and needs the person's `worth-testing` at the registration request, the registration and the unblinding. Other kinds: `--kind next-release --release NAME`, `--kind another-site --sites A,B`, `--kind random --fraction 0.2` (nothing is drawn yet: the unblinding draws the members from the registration's merge commit; in local mode from a random value the study's first local registration made outside the agent's sandbox and kept in the ledger, so a second registration does not draw again).

A next release is proposed before the start, and given to it with the data as it stands: `sf start ... --held-out-data studies/STUDY-1-held-out-data.yaml --working-data <the file>` binds the cut-off and the file's checksum from the first event (a hand-over brings both from the exploratory study's start). The unblinding then refuses a working file changed since the registration. Until the release can be out it says `waiting`, with the cut-off and the periods the plan needs. It does not analyse data dated on or before the cut-off, and an unblinding refused for an old date is used up, so try the fetch in a dry run to keep only the release's own rows.

The evidence summary shows the proposal under "The held-out data that will check the idea, and why it was chosen" (a random draw is said to be made at the unblinding). The review agent checks it is fair first, and the registration approves it.

**Rivals.** A plan may name the explanations still in play under `rivals` (the template shows the shape): each an `id`, `says` in one sentence, and `predicts: {of: headline, or the id of one of its estimates, between: [low, high]}`, or no `predicts` when it is about a pattern rather than a number (kept as words); `from` names the work of the study's library the range is taken from. At most five. `sf check-plan` warns of two ranges that overlap as written. When a rival predicts a range, the simulation study's output record carries `rivals: {tested_rivals, put_in, ruled_out}`, how often the design rules each rival out with another put in as true, and the request to register is refused without it (give the block, or keep the rival as words); the request shows it as a table and names each pair the design cannot tell apart, in the direction that falls short, and `sf test simulation-study` prints the pairs. After the unblinding the result page gives each rival one line: ruled out by this record at the interval's level, or still standing. A plan with none says so in the request.
