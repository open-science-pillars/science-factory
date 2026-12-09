#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml", "duckdb"]
# ///
"""waiting: everything in a workspace that waits on a person, with the next step.

A workspace is the folder where the science lives: `studies/`, `explorations/`
and `knowledge-queue/`, as the tools make them. This tool reads them and writes
nothing. It runs no language model. For each study and exploratory study it asks the
study tool and the exploring tool where the work stands (`sf.py status`,
`explore.py status`, the same functions), and lists what wants a person, or
what is stuck, grouped by study or exploratory study, oldest first, each with what
is wanted, since when, who acts next and the exact next step:

  decision-wanted               a reviewed preliminary result with no person's decision
  expert-wanted                a preliminary result a person said needs an expert, waiting for one
  try-something-else-not-picked-up    a person said try instead, and no agent has looked since
  registration-request-not-merged      a registration request written, and no registration recorded after it
  registration-merged-not-checked     a registration merged on GitHub, its people not verified
  sign-off-request-not-merged a sign-off request written, and no sign-off after it
  sign-off-merged-not-checked a sign-off merged, its people not verified
  retry-request-not-merged      a retry of a failed unblinding an agent wrote, its pull request not merged
  waiting-on-a-data-release    a registered study whose release cannot be out yet: the
                               cut-off, the periods the plan needs and how many have
                               not ended, from the metadata's cadence
  waiting-on-the-calendar      a registered forecast whose scoring date has not come: it
                               waits on the calendar, not on a person, until that day
  scoring-date-come            a registered forecast whose scoring date has come and that is
                               not scored yet: the coordinating agent unblinds it once
  unblinding-refused              the last unblinding asked GitHub and was refused
  unblinding-blocked              the factory, the tools, the plan or the code is not
                               what the registration bound, so the unblinding is refused
  unblinding-fetch-failed         an unblinding whose fetch failed: retryable by a pull request
                               a person merges, or used up
  a-test-failed                the last run of a test or a dry run did not pass
  exploration-spoiled          held-out data reached an exploratory study
  draft-awaiting-the-responsible-scientist   a drafted page in the queue, for a responsible scientist

An item leaves the list when what it waits for is done: the decision given,
the request merged and recorded, the act verified, the release out, the
draft accepted or removed.

Standings of the acts are as the tools compute them now: asked of GitHub
when a token is in the environment (GH_TOKEN, GITHUB_TOKEN or
SF_PLATFORM_TOKEN), and otherwise `approved on GitHub, not checked`, with
what the log says GitHub answered when last asked marked "not re-checked
now".

Tracking issues. A file `tracking-issues.yaml` at the top of a workspace may
map a study or exploratory study (its path from the workspace) to the number of
its tracking issue on GitHub, such as `studies/STUDY-1: 12`. Each group then
names its issue, and the JSON lists every issue with whether it waits, for
the workflow that keeps the label `waiting-on-a-person` in step
(factory/harnesses/github/waiting.workflow.yml).

Usage:
  waiting.py [--workspace DIR ...] [--factory DIR] [--json]

An item that waits on a person to merge a request carries `details.summary`: the
summary of its EVIDENCE.md (what they decide, the agent's
recommendation, what each answer leads to, what being wrong would cost).
  waiting.py --selftest

The JSON (`--json`), schema `science-factory/waiting/v1`:
  {"schema", "asked_at", "standings": {"asked_now": bool, "words"},
   "workspaces": [path], "repository": "owner/name" or null,
   "groups": [{"workspace", "kind": "study"|"exploration"|"queue", "id", "path",
               "stage", "tracking_issue": {"number", "url"} or null,
               "items": [{"what", "wanted", "since", "who", "next_step":
                          {"command"?, "open"?, "do"}, "standing"?, "details"}]}],
   "tracking_issues": [{"workspace", "path", "number", "url", "waiting": bool, "kind", "stage"}],
   "counts": {"groups", "items", "by_what": {what: n}},
   "says"}
Groups hold at least one item and come oldest first, as do their items; an
item whose time is unknown goes last.
"""
import sys

sys.dont_write_bytecode = True
# The clean start, the uv configuration guard and the source-only loader, held once in tools/_start.py and run from its
# source text before anything is imported (docs/WHAT-IS-ENFORCED.md, rows 1.19 and 1.34).
_start = __file__.replace("\\", "/").rpartition("/")[0] + "/_start.py"
exec(compile(open(_start, encoding="utf-8").read(), _start, "exec", dont_inherit=True), globals())

import argparse  # noqa: E402
import contextlib  # noqa: E402
import datetime as dt  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import shutil  # noqa: E402
import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

import yaml  # noqa: E402
import importlib.util  # noqa: E402


HERE = Path(__file__).resolve().parent


explore = neighbour("explore")  # it loads sf.py beside it and keeps it as explore.sf
sf = explore.sf
sys.modules.setdefault("sf", sf)
Refused = sf.Refused
SCHEMA = "science-factory/waiting/v1"
LABEL = "waiting-on-a-person"
TRACKING = "tracking-issues.yaml"
QUEUE = "knowledge-queue"
NOT_RECHECKED = "not re-checked now"
# the acts as a person reads them (factory version 0.48.0); the items' `what` keep the factory's names, which scripts read
ACT_WORDS = {"registration": "registering the plan", "sign-off": "the sign-off", "retry": "the retry of a failed unblinding"}
EXPLORATION_STAGE_WORDS = {"decision": "waiting for your answer: is it worth testing?", "explore": "exploring", "review": "the review of the "
                           "preliminary result", "revise-or-end": "revising the preliminary result, or ending the reviews", "ended": "ended",
                           "spoiled": "spoiled: held-out data reached it"}
WHO_WORDS = {"people": "you (a person)", "agent:coordinating": "the coordinating agent", "agent:analyst": "the analyst",
             "agent:curating": "the curating agent", "a data release": "nobody yet: the data's provider",
             "the calendar": "nobody: the calendar, until the scoring date"}
SAYS = ("Read from the workspace's own files and logs; nothing here is written or decided. A standing is GitHub's answer only "
        "when it was asked now, with a token; otherwise it is what git here shows, and an earlier answer in the log is " + NOT_RECHECKED + ".")
LOCAL_SAYS = ("Read from the workspace's own files and logs; nothing here is written or decided. On this machine, how each approval "
              "stands is read from this machine's record of approvals.")


def token_present() -> bool:
    return any(str(os.environ.get(n) or "").strip() for n in ("SF_PLATFORM_TOKEN", "GH_TOKEN", "GITHUB_TOKEN"))


def at_key(t) -> tuple:
    """Oldest first, an unknown time last."""
    return (t is None, str(t or ""))


# ---------------------------------------------------------------- the workspace
def workspace_parts(ws: Path) -> tuple:
    """(study folders, exploratory study folders, queue folders) of a workspace: each a folder with its own log."""
    studies = sorted(p.parent for p in (ws / "studies").glob("*/study-log.jsonl")) if (ws / "studies").is_dir() else []
    xs = sorted(p.parent for p in (ws / "explorations").glob("*/exploration-log.jsonl")) if (ws / "explorations").is_dir() else []
    queues = [ws / QUEUE] if (ws / QUEUE).is_dir() else []
    return studies, xs, queues


def tracking_issues(ws: Path) -> dict:
    """{path from the workspace: issue number} from tracking-issues.yaml, or nothing."""
    f = ws / TRACKING
    if not f.is_file():
        return {}
    try:
        got = yaml.safe_load(f.read_text()) or {}
    except yaml.YAMLError as e:
        raise Refused(f"{f} is not YAML ({e}); it maps a study or exploratory study (studies/NAME) to its issue number")
    if not isinstance(got, dict) or any(not isinstance(v, int) or isinstance(v, bool) or v < 1 for v in got.values()):
        raise Refused(f"{f} maps each study or exploratory study (studies/NAME, explorations/NAME) to its issue number, a whole number")
    return {str(k).strip("/"): v for k, v in got.items()}


def repository_of(factory: Path) -> str | None:
    try:
        return str((sf.acts_declared(factory).get("registration") or {}).get("repository") or "") or None
    except Refused:
        return None


def pin_of(ws: Path) -> dict:
    """The factory pin of a study repository (tools/factory_update.py writes it), or nothing."""
    f = ws / "factory-pin.yaml"
    try:
        got = yaml.safe_load(f.read_text()) if f.is_file() else {}
    except yaml.YAMLError:
        got = {}
    return got if isinstance(got, dict) else {}


class Ctx:
    """What every item of one workspace needs to say its next step."""

    def __init__(self, ws: Path, factory: Path):
        self.ws, self.factory = ws, factory
        self.repo = repository_of(factory)
        self.tools = "tools" if (ws / "tools" / "sf.py").is_file() else str(HERE)
        self.issues = tracking_issues(ws)
        self.pin = pin_of(ws)
        self.decision_route = (explore.decision_declared(factory) or {}).get("route")
        try:
            acts = sf.acts_declared(factory)
        except Refused:
            acts = {}
        self.routes = {k: (v or {}).get("route") for k, v in acts.items()}
        self.branch = (acts.get("registration") or {}).get("protected_branch") or "main"
        self.local = sf.local_declared(factory)  # local mode: the acts are short commands the person runs on this machine
        self.token = "" if self.local else "GH_TOKEN=YOUR-READ-TOKEN "  # local mode asks no platform, so no token

    def rel(self, p: Path) -> str:
        try:
            return p.resolve().relative_to(self.ws.resolve()).as_posix()
        except ValueError:
            return str(p)

    def tool(self, name: str) -> str:
        return f"uv run {self.tools}/{name}"

    def pulls(self, words: str) -> str | None:
        return f"https://github.com/{self.repo}/pulls?q=is%3Apr+{words}" if self.repo else None

    def issue(self, path: str) -> dict | None:
        n = self.issues.get(path)
        return {"number": n, "url": f"https://github.com/{self.repo}/issues/{n}" if self.repo else None} if n else None


def request_summary(folder: Path) -> str | None:
    """The summary of a request's EVIDENCE.md (common.summary_part), for a person to read first; None without one."""
    with contextlib.suppress(OSError):
        return sf.common.summary_part((Path(folder) / "EVIDENCE.md").read_text()) or None
    return None


def item(what: str, wanted: str, since, who: str, do: str, command: str | None = None, open_: str | None = None, **details) -> dict:
    step = {"do": do}
    if command:
        step["command"] = command
    if open_:
        step["open"] = open_
    out = {"what": what, "wanted": wanted, "since": since, "who": who, "next_step": step}
    standing = details.pop("standing", None)
    if standing is not None:
        out["standing"] = standing
    out["details"] = details
    return out


# ---------------------------------------------------------------- a study
def act_standing_words(st: dict, act: str) -> str:
    a = (st.get("acts") or {}).get(act)
    if not isinstance(a, dict):
        return str(a)
    words = a.get("standing") or ""
    if a.get("standing") != sf.APPROVED_CHECKED:
        asked = a.get("asked_now")
        if not isinstance(asked, dict) or asked.get("result") == sf.NOT_CHECKED:
            words += f"; {a['last_checked']}" if a.get("last_checked") else f"; {NOT_RECHECKED}"
    return words


def study_items(c: Ctx, d: Path) -> tuple:
    study = sf.Study(d)
    ev = study.events()
    rel = c.rel(d)
    S = f"--study {rel}"
    try:
        st = sf.stage_of(study, c.factory)
    except Refused as r:
        return {"stage": f"cannot be read: {r}"}, []
    out = []
    last = lambda kind: next((e for e in reversed(ev) if e["kind"] == kind), None)  # noqa: E731
    registration, sig = last("registration.recorded"), last("sign-off.recorded")
    closed = last("study.closed")
    started = sf.standing_unblindings(ev)
    try:
        plan = sf.checked_plan(study)
    except Refused:
        plan = None

    # the two acts: a request written and not merged; merged and not verified
    for act, kind, made in (("registration", "registration.requested", registration), ("sign-off", "sign-off.requested", sig)):
        asked = last(kind)
        if asked and not (made and made["seq"] > asked["seq"]) and not closed:
            if c.routes.get(act) == sf.PRACTICE:
                out.append(item(f"{act}-request-not-merged", f"{ACT_WORDS[act]}: this factory's {act} is typed (practice)", asked["at"], "people",
                                f"read {rel}/{act}-request/EVIDENCE.md and look at each figure; it is then typed, and stays practice",
                                command=f"{c.tool('sf.py')} record-{act} {S} --by human:YOUR-ID --evidence https://... --local-practice"))
                continue
            stale = []
            with contextlib.suppress(Refused, OSError, ValueError, KeyError, TypeError):
                stale = sf.request_problems(study, act, c.factory)
            if stale:
                out.append(item(f"{act}-request-not-merged", f"the request for {ACT_WORDS[act]}, written again: it no longer matches the files", asked["at"],
                                "agent:coordinating", f"nobody approves this request as it stands ({'; '.join(stale[:2])}); the coordinating "
                                f"agent writes it again, then people approve and merge the new one",
                                command=f"{c.tool('sf.py')} request-{act} {S} --by agent:coordinating --model MODEL --recommend merge --why \"WHY\""
                                        + (" --decision signed" if act == "sign-off" else ""), stale=stale[:4]))
                continue
            who = "the scientist and the scientist who signs off" if act == "registration" else "the scientist who signs off"
            if c.routes.get(act) == sf.LOCAL:
                out.append(item(f"{act}-request-not-merged", f"{ACT_WORDS[act]}: {who} read the request and, if it is theirs, approve it on this "
                                "machine, in a terminal of their own", asked["at"], "people",
                                f"read {rel}/{act}-request/EVIDENCE.md and look at each figure yourself; then run the command in your own "
                                "terminal, outside the agent's session (it refuses inside the agent's sandbox, which cannot write the record of approvals)",
                                command=f"{c.tool('sf.py')} {'register' if act == 'registration' else 'sign-off'}",
                                summary=request_summary(study.d / f"{act}-request")))
                continue
            out.append(item(f"{act}-request-not-merged", f"{ACT_WORDS[act]}: {who} read the request, approve and merge its pull request into "
                            f"`{c.branch}`", asked["at"], "people",
                            f"read {rel}/{act}-request/EVIDENCE.md (the pull request shows it) and look at each figure yourself; approve and "
                            "merge. If no pull request carries it yet, commit the study on a branch and open one", open_=c.pulls(f"{d.name}+{act}-request"),
                            summary=request_summary(study.d / f"{act}-request")))
        if made and sf.route_of(made) == sf.PULL_REQUEST and (st.get("acts") or {}).get(act, {}).get("standing") == sf.MERGE_FOUND:
            words = act_standing_words(st, act)
            m = made["data"].get("merge") or {}
            out.append(item(f"{act}-merged-not-checked", f"{ACT_WORDS[act]} was merged; GitHub has not confirmed the people who approved it",
                            made["at"], "people", "ask GitHub, with a read token for this repository (Contents and Pull requests, read), "
                            "and record its answer; the act is verified only on GitHub's answer",
                            command=f"GH_TOKEN=YOUR-READ-TOKEN {c.tool('sf.py')} verify-acts {S} --by human:YOUR-ID",
                            open_=m.get("url") or m.get("pull_request") if str(m.get("url") or "").startswith("https://") else None,
                            standing=words, merge_commit=m.get("commit")))

    if registration and not started and not closed:
        # a release that cannot be out yet
        rel_ = sf.release_of(ev)
        spec = ((plan or {}).get("tests") or {}).get("held-out") or {}
        window = sf.window_for(plan, spec) if plan else None
        said = sf.release_waiting(rel_, window) if rel_ and window else None
        if said:
            n, first, end = sf.periods_needed(rel_, window)
            today = sf._today()
            left = None
            if n:
                fd = sf.held_out_tool()
                left = sum(1 for i in range(1, n + 1) if fd.add_period(first, rel_["cadence"], i) - dt.timedelta(days=1) >= today)
            due = max([end] + ([dt.date.fromisoformat(rel_["expected_on"])] if rel_.get("expected_on") else []))
            out.append(item("waiting-on-a-data-release", f"the release after {rel_['cut_off']}: "
                            + (f"{left} of {n} {rel_['cadence']} period(s) the plan needs have not ended" if n else
                               f"the plan needs data to {end}, and the release declares no cadence"),
                            registration["at"], "a data release", f"nothing until {due + dt.timedelta(days=1)} at the earliest; then the coordinating "
                            "agent unblinds the held-out data once" + ("" if c.local else ", with a read token"),
                            command=f"{c.token}{c.tool('sf.py')} unblind {S} --by agent:coordinating --model MODEL",
                            cut_off=rel_["cut_off"], cadence=rel_.get("cadence"), periods_needed=n, periods_not_ended=left,
                            first_day=str(first), last_day=str(end), expected_on=rel_.get("expected_on"), status=said))
        # a forecast before its scoring date (factory version 0.62.0): it waits on the calendar, not on a person
        fc = sf.forecast_status(study)
        if fc.get("waits_until"):
            out.append(item("waiting-on-the-calendar", f"the forecast is scored on or after {fc['waits_until']}: it waits on the calendar, not on a person",
                            registration["at"], "the calendar", f"nothing until {fc['waits_until']}; then the coordinating agent unblinds the held-out "
                            "data once, which scores the forecast" + ("" if c.local else ", with a read token"),
                            command=f"{c.token}{c.tool('sf.py')} unblind {S} --by agent:coordinating --model MODEL",
                            issued=fc["forecast"].get("issued"), scoring_date=fc["waits_until"], status=fc["waiting"]))
        elif fc.get("scoring_due") and not fc.get("forecast_changed"):  # from the scoring date on, until it is scored
            out.append(item("scoring-date-come", f"the forecast issued on {fc['forecast'].get('issued')}: {fc['scoring_due']}", registration["at"],
                            "agent:coordinating", "the coordinating agent unblinds the held-out data once, which scores the forecast"
                            + ("" if c.local else ", with a read token"),
                            command=f"{c.token}{c.tool('sf.py')} unblind {S} --by agent:coordinating --model MODEL",
                            issued=fc["forecast"].get("issued"), scoring_date=fc["forecast"].get("scoring_date")))
        # what the registration bound is no longer what is here
        blocked = []
        if fc.get("forecast_changed"):
            blocked.append(fc["forecast_changed"])
        if plan and registration["data"].get("plan_sha") != study.plan_sha():
            blocked.append("the analysis plan changed after it was registered")
        elif plan and not sf.same_code(registration["data"].get("code"), study.code_hashes(plan)):
            blocked.append("the code changed after the plan was registered: " + "; ".join(sf.code_difference(registration["data"]["code"], study.code_hashes(plan))[:3]))
        stamp = st.get("definition") or {}
        if stamp.get("same_as_registered") is False:
            blocked += [r for r in stamp.get("remarks") or [] if "registration recorded" in r][:3] or ["the factory is not the one the registration recorded"]
        if blocked:
            carried = next((x for x in c.pin.get("carried_on_old_version") or [] if isinstance(x, dict) and str(x.get("study")).strip("/") == rel), None)
            do = ("this study was carried on its old factory version when the factory was updated: open it from a checkout of commit "
                  f"{carried.get('commit_before_update')}, where the factory it was registered to stands" if carried and carried.get("commit_before_update") else
                  "the unblinding is refused until what the registration bound is back: check out the commit it was made on and unblind from "
                  "there, or write a new request to register the plan, which " + ("the person approves again on this machine" if c.local else "people approve as a new pull request"))
            out.append(item("unblinding-blocked", "the held-out data cannot be unblinded: what the registration bound is not what is here", registration["at"], "people",
                            do, command=(f"git worktree add ../{d.name}-as-registered {carried['commit_before_update']}" if carried and carried.get("commit_before_update")
                                         else f"{c.tool('sf.py')} request-registration {S} --by agent:coordinating --model MODEL --recommend merge --why \"WHY\""), reasons=blocked))
        # the last unblinding attempt asked GitHub and was refused
        tried = [e for e in ev if e["kind"] == "act.verification" and e["data"].get("asked_at") == "the unblinding" and e["seq"] > registration["seq"]]
        if tried and tried[-1]["data"].get("result") != sf.VERIFIED:
            t = tried[-1]
            refuted = t["data"].get("result") == sf.REFUTED
            out.append(item("unblinding-refused", "the unblinding was refused: GitHub " + ("does not bear the registration out" if refuted else "could not be asked about the registration"),
                            t["at"], "people", ("read what GitHub said; this is not waived, and a new registration is a new pull request" if refuted else
                                                "give the unblinding a read token and a network, and the coordinating agent tries again; nothing was used up"),
                            command=None if refuted else f"GH_TOKEN=YOUR-READ-TOKEN {c.tool('sf.py')} unblind {S} --by agent:coordinating --model MODEL",
                            result=t["data"].get("result"), problems=(t["data"].get("problems") or [])[:3]))

    # an unblinding whose fetch failed
    retries = {(e["data"]["test"], e["data"]["n"]) for e in ev if e["kind"] == "retry.recorded"}
    for o in started:
        if (o["data"]["test"], o["data"]["n"]) in retries:
            continue
        fin = next((e for e in ev if e["kind"] == "unblinding.finished" and e["data"]["test"] == o["data"]["test"] and e["data"].get("n") == o["data"]["n"]), None)
        if fin is None:
            out.append(item("unblinding-fetch-failed", f"unblinding {o['data']['n']} of {o['data']['test']} started and never finished: it is used up",
                            o["at"], "people", "the scientist who signs off decides what the study records: the tool cannot say what the unblinding read, so it cannot be retried"))
            continue
        fd_ = fin["data"]
        if isinstance(fd_.get("fetch_exit"), int) and fd_["fetch_exit"] != 0:
            retryable = not fd_.get("data_sha") and fd_.get("exit") is None and fd_.get("fetch_wrote") == []
            asked_retry = last("retry.requested")
            if retryable and asked_retry and asked_retry["seq"] > fin["seq"] and c.local:
                out.append(item("retry-request-not-merged", f"the retry of unblinding {fd_['n']} ({fd_['test']}), whose fetch failed: a person reads the request and, if "
                                "it is theirs, approves it on this machine, in a terminal of their own", asked_retry["at"], "people",
                                f"read {rel}/retry-request/EVIDENCE.md, then run the command in your own terminal, outside the agent's session",
                                command=f"{c.tool('sf.py')} retry-unblinding", summary=request_summary(study.d / "retry-request")))
                continue
            if retryable and asked_retry and asked_retry["seq"] > fin["seq"]:
                out.append(item("retry-request-not-merged", f"the retry of unblinding {fd_['n']} ({fd_['test']}), whose fetch failed: a person reads the request, approves "
                                f"and merges its pull request into `{c.branch}`", asked_retry["at"], "people",
                                f"read {rel}/retry-request/EVIDENCE.md (the pull request shows it); approve and merge", open_=c.pulls(f"{d.name}+retry-request"),
                                summary=request_summary(study.d / "retry-request")))
                continue
            out.append(item("unblinding-fetch-failed", f"the fetch of unblinding {fd_['n']} ({fd_['test']}) failed (exit {fd_['fetch_exit']})", fin["at"],
                            "agent:coordinating" if retryable else "people",
                            ("the coordinating agent writes a request to retry it, and a person " + ("approves it on this machine (`sf.py retry-unblinding`)"
                                                                                             if c.local else "approves and merges its pull request")
                             + "; then the unblinding is tried once more" if retryable else
                             "it wrote files during the fetch, so it is used up and cannot be retried; the scientist who signs off decides what the study records"),
                            command=(f"{c.tool('sf.py')} request-retry {S} --test {fd_['test']} --by agent:coordinating --model MODEL --reason \"WHAT FAILED\" "
                                     "--recommend merge --why \"WHY\"" if retryable else None), retryable=retryable))
        elif (fd_.get("release") or {}).get("refused"):
            out.append(item("unblinding-fetch-failed", "the release fetched is not the one the plan needs, and the unblinding is used up", fin["at"], "people",
                            "the scientist who signs off decides what the study records; the next chance is the next data held out", problems=fd_["release"]["refused"][:3]))

    # a test or a dry run whose last run did not pass, before the registration
    if not registration and not closed and plan:
        names = [("test.run", {"test": t}) for t in sf.FREE_TESTS] + [("dry-run.run", {"id": r.get("id")}) for r in plan.get("dry_runs") or [] if isinstance(r, dict)]
        for kind, match in names:
            e = study.last(kind, **match)
            if e and e["data"].get("exit") not in (0, None):
                what = sf.TEST_NAMES.get(match.get("test")) or f"dry run {match.get('id')}"
                cmd = (f"{c.tool('sf.py')} test {match['test']} {S} --by agent:analyst --model MODEL" if "test" in match else
                       f"{c.tool('sf.py')} dry-run {S} --id {match['id']} --by agent:analyst --model MODEL")
                out.append(item("a-test-failed", f"{what}: the last run did not pass (exit {e['data']['exit']})", e["at"], "agent:analyst",
                                "the analyst reads the output record, changes the method or its tests, and runs it again; nothing is "
                                "registered until every test passes", command=cmd))
    return {"stage": st.get("stage"), "outcome": st.get("outcome")}, out


# ---------------------------------------------------------------- an exploratory study
def exploration_items(c: Ctx, d: Path) -> tuple:
    x = explore.Exploration(d)
    rel = c.rel(d)
    try:
        xs = explore.stage_of(x)
    except Refused as r:
        return {"stage": f"cannot be read: {r}"}, []
    ev = x.events()
    out = []
    on = explore.preliminary_result_on_file(ev)
    stage = xs.get("stage")
    if stage == "decision" and xs.get("who") == "people":
        said = explore.decision_now(ev)
        sha = (on or {}).get("data", {}).get("json_sha") or ""
        verdicts = [e for e in ev if e["kind"] == "review.verdict" and on and e["seq"] > on["seq"]]
        asked = [e for e in ev if e["kind"] == "decision.asked" and on and e["seq"] > on["seq"]]
        question = asked[-1]["data"]["file"] if asked else None
        expert = said is not None and said["data"].get("answer") == "needs-an-expert"
        if c.decision_route == sf.PRACTICE:
            step = dict(command=f"{c.tool('explore.py')} decision --exploration {rel} --by human:YOUR-ID --answer ANSWER --read-preliminary-result {sha} --local-practice")
            do = "a person who knows the field reads the preliminary result and answers; this factory's decision is typed (practice)"
        else:
            step = dict(command=f"{c.tool('explore.py')} told-the-agent --exploration {rel} --by agent:coordinating --model MODEL "
                                f"--told-by \"THE PERSON'S NAME\" --answer ANSWER --in-words \"WHAT THE PERSON SAID\" --read-preliminary-result {sha}",
                        open_=(c.issue(rel) or {}).get("url"))
            do = ("a person who knows the field reads the preliminary result and its figures and tells the coordinating agent their answer in "
                  "their own words (worth testing; try something else first, with a direction; not worth testing, with a reason; needs an expert, "
                  "with the expertise); "
                  "the agent records their words with this command, standing `told the agent`. Nothing else is asked of the person")
        out.append(item("expert-wanted" if expert else "decision-wanted",
                        (f"an answer to \"is it worth testing?\" from a person with this expertise: {said['data'].get('expertise')}" if expert else
                         "your answer on the reviewed preliminary result: is it worth testing?"),
                        (said["at"] if expert else (verdicts[-1]["at"] if verdicts else None)), "people", do, **step,
                        question=question, preliminary_result=f"{rel}/preliminary-result.md", preliminary_result_sha256=sha,
                        standing=(explore.decision_in_words(ev, said) if said else None)))
    if stage == "explore" and xs.get("next_question"):
        said = explore.decision_now(ev) or explore.last(ev, "decision.recorded")
        picked = [e for e in ev if said and e["seq"] > said["seq"] and str(e["actor"]).startswith("agent:")
                  and e["kind"] in ("analysis.run", "analysis.refused", "choice.recorded", "note.raised", "preliminary-result.recorded", "knowledge.read")]
        if said and not picked:
            out.append(item("try-something-else-not-picked-up", f"a person asked to try something else first: {xs['next_question']}", said["at"], "agent:analyst",
                            "the coordinating agent starts the analyst on that direction; it analyses, records choices, and writes up a "
                            "new version of the preliminary result, which is reviewed and answered again",
                            command=f"{c.tool('explore.py')} analysis --exploration {rel} --by agent:analyst --model MODEL --why \"{xs['next_question'][:60]}\" -- uv run SCRIPT DATA",
                            direction=xs["next_question"], standing=explore.decision_in_words(ev, said)))
    if stage == "spoiled":
        br = explore.breached(ev)
        out.append(item("exploration-spoiled", "held-out data reached the exploratory study: no preliminary result and no hand-over can come from it",
                        br[0]["at"] if br else None, "agent:analyst", "the analyst ends it as a stop and says so; a person decides "
                        "whether a new exploratory study, with something else held out, is worth starting",
                        command=f"{c.tool('explore.py')} end --exploration {rel} --by agent:analyst --model MODEL --outcome stop --summary \"spoiled: WHY\""))
    return {"stage": stage, "outcome": xs.get("outcome")}, out


# ---------------------------------------------------------------- the queue of drafts


def draft_items(c: Ctx, q: Path) -> list:
    """[(group path, item)] for every page at status draft in a queue, grouped by the study or exploratory study it was drafted from."""
    knowledge = neighbour("knowledge")
    out = []
    for p in sorted(q.rglob("*.md")):
        if p.name == "index.md":
            continue
        fm, _body = knowledge.front_matter(p)
        if not isinstance(fm, dict) or fm.get("status") != "draft":
            continue
        frm = fm.get("drafted_from") if isinstance(fm.get("drafted_from"), dict) else {}
        group = (f"explorations/{frm['exploration']}" if frm.get("exploration") else f"studies/{frm['study']}" if frm.get("study") else c.rel(q))
        gen = fm.get("generated") if isinstance(fm.get("generated"), dict) else {}
        since = str(gen.get("at")) if gen.get("at") else None
        cmd = (f"{c.tool('knowledge.py')} told-the-agent --queue {c.rel(q)} --wiki WIKI --page {p.relative_to(q).as_posix()} --by agent:coordinating "
               "--model MODEL --told-by \"THE RESPONSIBLE SCIENTIST'S NAME\" --in-words \"WHAT THEY SAID\"")
        out.append((group, item("draft-awaiting-the-responsible-scientist", f"a drafted page for the wiki: {fm.get('title') or p.stem}", since, "people",
                                "the scientist who signs off reads it and its sources and tells the coordinating agent whether to accept it; "
                                + "the agent records their word with this command, and the page enters the wiki accepted, not signed"
                                + ". A page declined stays out, with the reason", command=cmd, open_=None, page=c.rel(p), drafted_by=frm.get("by"))))
    return out


# ---------------------------------------------------------------- all of it
def waiting(workspaces: list, factory: Path) -> dict:
    asked_now = token_present()
    local = sf.local_declared(factory)
    groups, issues = [], []
    repo = None
    for ws in workspaces:
        ws = Path(ws).resolve()
        if not ws.is_dir():
            raise Refused(f"{ws} is not a folder")
        c = Ctx(ws, factory)
        repo = repo or c.repo
        studies, xs, queues = workspace_parts(ws)
        found = {}
        for d in xs:
            info, items = exploration_items(c, d)
            found[c.rel(d)] = {"kind": "exploration", "id": d.name, **info, "items": items}
        for d in studies:
            info, items = study_items(c, d)
            found[c.rel(d)] = {"kind": "study", "id": d.name, **info, "items": items}
        for q in queues:
            for group, it in draft_items(c, q):
                found.setdefault(group, {"kind": "queue" if group == c.rel(q) else group.split("/")[0].rstrip("s").replace("studie", "study"),
                                         "id": Path(group).name, "stage": None, "items": []})["items"].append(it)
        for path, g in found.items():
            g["items"].sort(key=lambda i: at_key(i["since"]))
            g.update(workspace=str(ws), path=path, tracking_issue=c.issue(path))
            if g["items"]:
                groups.append(g)
        for path, n in sorted(c.issues.items()):
            issues.append({"workspace": str(ws), "path": path, "number": n, "url": f"https://github.com/{c.repo}/issues/{n}" if c.repo else None,
                           "waiting": any(i["who"] == "people" for i in (found.get(path) or {}).get("items") or []), "kind": (found.get(path) or {}).get("kind"),
                           "stage": (found.get(path) or {}).get("stage")})
    groups.sort(key=lambda g: at_key(g["items"][0]["since"]))
    by = {}
    for g in groups:
        for i in g["items"]:
            by[i["what"]] = by.get(i["what"], 0) + 1
    order = ("workspace", "kind", "id", "path", "stage", "outcome", "tracking_issue", "items")
    return {"schema": SCHEMA, "asked_at": sf.now(),
            "standings": {"asked_now": asked_now and not local, "words": (
                "read now from this machine's record of approvals (local mode asks no platform)" if local else
                "asked of GitHub now, with the token in the environment" if asked_now else
                                                            "not re-checked now: no token in the environment (GH_TOKEN, GITHUB_TOKEN or "
                                                            "SF_PLATFORM_TOKEN), so a merged act stands at what git here shows")},
            "workspaces": [str(Path(w).resolve()) for w in workspaces], "repository": repo,
            "groups": [{k: g.get(k) for k in order} for g in groups], "tracking_issues": issues,
            "counts": {"groups": len(groups), "items": sum(by.values()), "by_what": dict(sorted(by.items()))}, "says": LOCAL_SAYS if local else SAYS}


def in_words(w: dict) -> str:
    """The list in plain words, as Markdown: what the workflow writes to its job summary."""
    n = w["counts"]["items"]
    on_people = sum(1 for g in w["groups"] for i in g["items"] if i["who"] == "people")
    lines = [f"# What waits, and on whom: {n} item(s), {on_people} on a person, in {w['counts']['groups']} group(s)", "",
             f"Asked at {w['asked_at']}. Standings: {w['standings']['words']}.", ""]
    if not n:
        lines += ["Nothing waits.", ""]
    for g in w["groups"]:
        iss = g.get("tracking_issue")
        stage = (sf.STAGE_WORDS.get(g["stage"], str(g["stage"]).replace("-", " ")) if g["kind"] == "study" else
                 EXPLORATION_STAGE_WORDS.get(g["stage"], str(g["stage"]).replace("-", " "))) if g.get("stage") else None
        lines += [f"## {g['path']} ({g['kind']}" + (f", now {stage}" if stage else "") + ")"
                  + (f", tracking issue #{iss['number']}" if iss else ""), ""]
        for i in g["items"]:
            s = i["next_step"]
            lines.append(f"- **{i['wanted'][0].upper() + i['wanted'][1:]}**, since {i['since'] or 'a time the files do not say'}; who acts: "
                         + WHO_WORDS.get(i["who"], i["who"]) + ".")
            lines.append(f"  {s['do'][0].upper() + s['do'][1:]}.")
            if s.get("command"):
                lines.append(f"  `{s['command']}`")
            if s.get("open"):
                lines.append(f"  Open {s['open']}")
            if i.get("standing"):
                lines.append(f"  How it stands: {sf.status_in_words(i['standing'])}.")
        lines.append("")
    lines.append(w.get("says") or SAYS)
    return "\n".join(lines) + "\n"


def selftest(*args, **kwargs) -> int:
    """The tool tests itself: tools/selftests/waiting.py, run from its source text in this tool's own globals."""
    return _selftests()["selftest"](*args, **kwargs)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    ap.add_argument("--workspace", action="append", type=Path, default=None, help="a workspace (studies/, explorations/, knowledge-queue/); repeatable (default: .)")
    ap.add_argument("--factory", type=Path, default=sf.FACTORY, help="the factory (default: factory/ beside tools/)")
    ap.add_argument("--json", action="store_true", help="print the JSON this docstring documents")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    try:
        sf.refuse_dirty_environment()
        sf.refuse_inside_an_analysis()
        if a.selftest:
            return selftest()
        sf.LIVE = {}  # each act is asked about once in this command
        w = waiting(a.workspace or [Path(".")], a.factory)
    except Refused as r:
        print(f"REFUSED: {r}", file=sys.stderr)
        return 2
    print(json.dumps(w, indent=1) if a.json else in_words(w), end="" if not a.json else "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
