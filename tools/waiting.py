#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml", "duckdb"]
# ///
"""waiting: everything in a workspace that waits on a person, with the next step.

A workspace is the folder where the science lives: `studies/`, `explorations/`
and `knowledge-queue/`, as the tools make them. This tool reads them and writes
nothing. It runs no language model. For each study and exploration it asks the
study tool and the exploring tool where the work stands (`sf.py status`,
`explore.py status`, the same functions), and lists what wants a person, or
what is stuck, grouped by study or exploration, oldest first, each with what
is wanted, since when, who acts next and the exact next step:

  so-what-wanted               a reviewed lead with no person's so what
  so-what-request-not-merged   a so what an agent wrote up from a person's words, its
                               pull request not merged
  so-what-merged-not-verified  a so what merged on GitHub, its people not verified
  expert-wanted                a lead a person said needs an expert, waiting for one
  try-instead-not-picked-up    a person said try instead, and no agent has looked since
  lock-request-not-merged      a lock request written, and no lock recorded after it
  lock-merged-not-verified     a lock merged on GitHub, its people not verified
  signature-request-not-merged a signature request written, and no signature after it
  signature-merged-not-verified a signature merged, its people not verified
  void-request-not-merged      a void of a failed opening an agent wrote, its pull request not merged
  acceptance-request-not-merged drafts an agent asked to accept into the wiki, the pull request not merged
  waiting-on-a-data-release    a locked study whose release cannot be out yet: the
                               cut-off, the periods the plan needs and how many have
                               not ended, from the metadata's cadence
  opening-refused              the last opening asked GitHub and was refused
  opening-blocked              the definition, the tools, the plan or the code is not
                               what the lock bound, so the opening is refused
  opening-fetch-failed         an opening whose fetch failed: voidable by a pull request
                               a person merges, or used up
  a-test-failed                the last run of a test or a rehearsal did not pass
  exploration-spoiled          set-aside data reached an exploration
  draft-awaiting-the-steward   a drafted page in the queue, for a steward

An item leaves the list when what it waits for is done: the so what given,
the request merged and recorded, the act verified, the release out, the
draft accepted or removed.

Standings of the acts are as the tools compute them now: asked of GitHub
when a token is in the environment (GH_TOKEN, GITHUB_TOKEN or
SF_PLATFORM_TOKEN), and otherwise `merge found, people not verified`, with
what the log says GitHub answered when last asked marked "not re-checked
now".

Tracking issues. A file `tracking-issues.yaml` at the top of a workspace may
map a study or exploration (its path from the workspace) to the number of
its tracking issue on GitHub, such as `studies/STUDY-1: 12`. Each group then
names its issue, and the JSON lists every issue with whether it waits, for
the workflow that keeps the label `waiting-on-a-person` in step
(factory/harnesses/github/waiting.workflow.yml).

Usage:
  waiting.py [--workspace DIR ...] [--factory DIR] [--json | --label-plan .github/labels.yml]

An item that waits on a person to merge a request carries `details.summary`: the
thirty-second part of its EVIDENCE.md (what they decide, the agent's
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
SAYS = ("Read from the workspace's own files and logs; nothing here is written or decided. A standing is GitHub's answer only "
        "when it was asked now, with a token; otherwise it is what git here shows, and an earlier answer in the log is " + NOT_RECHECKED + ".")


def token_present() -> bool:
    return any(str(os.environ.get(n) or "").strip() for n in ("SF_PLATFORM_TOKEN", "GH_TOKEN", "GITHUB_TOKEN"))


def at_key(t) -> tuple:
    """Oldest first, an unknown time last."""
    return (t is None, str(t or ""))


# ---------------------------------------------------------------- the workspace
def workspace_parts(ws: Path) -> tuple:
    """(study folders, exploration folders, queue folders) of a workspace: each a folder with its own log."""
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
        raise Refused(f"{f} is not YAML ({e}); it maps a study or exploration (studies/NAME) to its issue number")
    if not isinstance(got, dict) or any(not isinstance(v, int) or isinstance(v, bool) or v < 1 for v in got.values()):
        raise Refused(f"{f} maps each study or exploration (studies/NAME, explorations/NAME) to its issue number, a whole number")
    return {str(k).strip("/"): v for k, v in got.items()}


def repository_of(factory: Path) -> str | None:
    try:
        return str((sf.acts_declared(factory).get("lock") or {}).get("repository") or "") or None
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
        self.so_what_route = (explore.so_what_declared(factory) or {}).get("route")
        try:
            self.acceptance_route = (sf.act_rules(Path(factory or sf.FACTORY), "acceptance") or {}).get("route")
        except (Refused, OSError, ValueError, KeyError, TypeError):
            self.acceptance_route = None
        try:
            acts = sf.acts_declared(factory)
        except Refused:
            acts = {}
        self.routes = {k: (v or {}).get("route") for k, v in acts.items()}
        self.branch = (acts.get("lock") or {}).get("protected_branch") or "main"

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
    """The thirty-second part of a request's EVIDENCE.md (common.thirty_seconds), for a person to read first; None without one."""
    with contextlib.suppress(OSError):
        return sf.common.thirty_seconds((Path(folder) / "EVIDENCE.md").read_text()) or None
    return None


# the label of each stage: a study's own stages, and an exploration's in four
EXPLORATION_LABELS = {"set-aside": "explore", "read-what-is-known": "explore", "explore": "explore", "review": "explore",
                      "revise-or-end": "explore", "so-what": "so what", "hand-over": "hand-over", "learn": "learn", "ended": "closed",
                      "spoiled": "closed"}


def stage_label(kind: str, stage) -> str | None:
    """The label `stage: ...` a tracking issue carries for a study's or an exploration's stage, or None for a stage with none."""
    st = str(stage or "")
    if kind == "exploration":
        st = EXPLORATION_LABELS.get(st, "")
    elif st in ("close", "closed"):
        st = "closed"
    return f"stage: {st}" if st and not st.startswith("cannot") else None


def label_plan(w: dict, labels: list) -> list:
    """For each tracking issue, the stage label it should carry and the other stage labels to take off: [{number, add, remove,
    waiting}]. `labels` are the names in .github/labels.yml; a stage with no label there adds nothing."""
    stages = [n for n in labels if str(n).startswith("stage: ")]
    out = []
    for t in w["tracking_issues"]:
        want = stage_label(t.get("kind") or "", t.get("stage"))
        want = want if want in stages else None
        out.append({"number": t["number"], "path": t["path"], "add": [want] if want else [], "remove": [n for n in stages if n != want],
                    "waiting": t["waiting"], "stage": t.get("stage")})
    return out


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
    if a.get("standing") != sf.VERIFIED:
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
    lock, sig = last("lock.recorded"), last("signature.recorded")
    closed = last("study.closed")
    started = sf.standing_openings(ev)
    try:
        plan = sf.checked_plan(study)
    except Refused:
        plan = None

    # the two acts: a request written and not merged; merged and not verified
    for act, kind, made in (("lock", "lock.requested", lock), ("signature", "signature.requested", sig)):
        asked = last(kind)
        if asked and not (made and made["seq"] > asked["seq"]) and not closed:
            if c.routes.get(act) == sf.PRACTICE:
                out.append(item(f"{act}-request-not-merged", f"the {act}: this factory's {act} is typed (practice)", asked["at"], "people",
                                f"read {rel}/{act}-request/EVIDENCE.md and look at each figure; the {act} is then typed, and stays practice",
                                command=f"{c.tool('sf.py')} {act} {S} --by human:YOUR-ID --evidence https://... --local-practice"))
                continue
            stale = []
            with contextlib.suppress(Refused, OSError, ValueError, KeyError, TypeError):
                stale = sf.request_problems(study, act, c.factory)
            if stale:
                out.append(item(f"{act}-request-not-merged", f"the {act} request, written again: it no longer matches the files", asked["at"],
                                "agent:coordinating", f"nobody approves this request as it stands ({'; '.join(stale[:2])}); the coordinating "
                                f"agent writes it again, then people approve and merge the new one",
                                command=f"{c.tool('sf.py')} request-{act} {S} --by agent:coordinating --model MODEL --recommend merge --why \"WHY\""
                                        + (" --decision signed" if act == "signature" else ""), stale=stale[:4]))
                continue
            who = "the scientist and the steward" if act == "lock" else "the steward"
            if c.routes.get(act) == sf.LOCAL:
                out.append(item(f"{act}-request-not-merged", f"the {act}: {who} read the request and, if it is theirs, make the {act} on this "
                                "machine, in a terminal of their own", asked["at"], "people",
                                f"read {rel}/{act}-request/EVIDENCE.md and look at each figure yourself; then run the command in your own "
                                "terminal, outside the agent's session (it refuses inside the agent's sandbox, which cannot write the ledger)",
                                command=f"{c.tool('sf.py')} {act} {S} --by human:YOUR-ID --local" + (" --decision signed" if act == "signature" else ""),
                                summary=request_summary(study.d / f"{act}-request")))
                continue
            out.append(item(f"{act}-request-not-merged", f"the {act}: {who} read the request, approve and merge its pull request into "
                            f"`{c.branch}`", asked["at"], "people",
                            f"read {rel}/{act}-request/EVIDENCE.md (the pull request shows it) and look at each figure yourself; approve and "
                            "merge. If no pull request carries it yet, commit the study on a branch and open one", open_=c.pulls(f"{d.name}+{act}-request"),
                            summary=request_summary(study.d / f"{act}-request")))
        if made and sf.route_of(made) == sf.PULL_REQUEST and (st.get("acts") or {}).get(act, {}).get("standing") == sf.MERGE_FOUND:
            words = act_standing_words(st, act)
            m = made["data"].get("merge") or {}
            out.append(item(f"{act}-merged-not-verified", f"the {act} was merged; GitHub has not confirmed the people who approved it",
                            made["at"], "people", "ask GitHub, with a read token for this repository (Contents and Pull requests, read), "
                            "and record its answer; the act is verified only on GitHub's answer",
                            command=f"GH_TOKEN=YOUR-READ-TOKEN {c.tool('sf.py')} verify-acts {S} --by human:YOUR-ID",
                            open_=m.get("url") or m.get("pull_request") if str(m.get("url") or "").startswith("https://") else None,
                            standing=words, merge_commit=m.get("commit")))

    if lock and not started and not closed:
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
                fd = sf.fresh_tool()
                left = sum(1 for i in range(1, n + 1) if fd.add_period(first, rel_["cadence"], i) - dt.timedelta(days=1) >= today)
            due = max([end] + ([dt.date.fromisoformat(rel_["expected_on"])] if rel_.get("expected_on") else []))
            out.append(item("waiting-on-a-data-release", f"the release after {rel_['cut_off']}: "
                            + (f"{left} of {n} {rel_['cadence']} period(s) the plan needs have not ended" if n else
                               f"the plan needs data to {end}, and the release declares no cadence"),
                            lock["at"], "a data release", f"nothing until {due + dt.timedelta(days=1)} at the earliest; then the coordinating "
                            "agent opens the fresh data once, with a read token",
                            command=f"GH_TOKEN=YOUR-READ-TOKEN {c.tool('sf.py')} open-held-out {S} --by agent:coordinating --model MODEL",
                            cut_off=rel_["cut_off"], cadence=rel_.get("cadence"), periods_needed=n, periods_not_ended=left,
                            first_day=str(first), last_day=str(end), expected_on=rel_.get("expected_on"), status=said))
        # what the lock bound is no longer what is here
        blocked = []
        if plan and lock["data"].get("plan_sha") != study.plan_sha():
            blocked.append("the analysis plan changed after the lock")
        elif plan and not sf.same_code(lock["data"].get("code"), study.code_hashes(plan)):
            blocked.append("the code changed after the lock: " + "; ".join(sf.code_difference(lock["data"]["code"], study.code_hashes(plan))[:3]))
        stamp = st.get("definition") or {}
        if stamp.get("same_as_locked") is False:
            blocked += [r for r in stamp.get("remarks") or [] if "lock recorded" in r][:3] or ["the definition is not the one the lock recorded"]
        if blocked:
            carried = next((x for x in c.pin.get("carried_on_old_version") or [] if isinstance(x, dict) and str(x.get("study")).strip("/") == rel), None)
            do = ("this study was carried on its old definition when the factory was updated: open it from a checkout of commit "
                  f"{carried.get('commit_before_update')}, where the definition it was locked to stands" if carried and carried.get("commit_before_update") else
                  "the opening is refused until what the lock bound is back: check out the commit the lock was made on and open from there, "
                  "or write a new lock request, which people approve as a new pull request")
            out.append(item("opening-blocked", "the fresh data cannot be opened: what the lock bound is not what is here", lock["at"], "people",
                            do, command=(f"git worktree add ../{d.name}-as-locked {carried['commit_before_update']}" if carried and carried.get("commit_before_update")
                                         else f"{c.tool('sf.py')} request-lock {S} --by agent:coordinating --model MODEL --recommend merge --why \"WHY\""), reasons=blocked))
        # the last opening attempt asked GitHub and was refused
        tried = [e for e in ev if e["kind"] == "act.verification" and e["data"].get("asked_at") == "the opening" and e["seq"] > lock["seq"]]
        if tried and tried[-1]["data"].get("result") != sf.VERIFIED:
            t = tried[-1]
            refuted = t["data"].get("result") == sf.REFUTED
            out.append(item("opening-refused", "the opening was refused: GitHub " + ("does not bear the lock out" if refuted else "could not be asked about the lock"),
                            t["at"], "people", ("read what GitHub said; this is not waived, and a new lock is a new pull request" if refuted else
                                                "give the opening a read token and a network, and the coordinating agent opens again; nothing was used up"),
                            command=None if refuted else f"GH_TOKEN=YOUR-READ-TOKEN {c.tool('sf.py')} open-held-out {S} --by agent:coordinating --model MODEL",
                            result=t["data"].get("result"), problems=(t["data"].get("problems") or [])[:3]))

    # an opening whose fetch failed
    voids = {(e["data"]["test"], e["data"]["n"]) for e in ev if e["kind"] == "opening.voided"}
    for o in started:
        if (o["data"]["test"], o["data"]["n"]) in voids:
            continue
        fin = next((e for e in ev if e["kind"] == "opening.finished" and e["data"]["test"] == o["data"]["test"] and e["data"].get("n") == o["data"]["n"]), None)
        if fin is None:
            out.append(item("opening-fetch-failed", f"opening {o['data']['n']} of {o['data']['test']} started and never finished: it is used up",
                            o["at"], "people", "the steward decides what the study records: the tool cannot say what the opening read, so it is not voided"))
            continue
        fd_ = fin["data"]
        if isinstance(fd_.get("fetch_exit"), int) and fd_["fetch_exit"] != 0:
            voidable = not fd_.get("data_sha") and fd_.get("exit") is None and fd_.get("fetch_wrote") == []
            asked_void = last("void.requested")
            if voidable and asked_void and asked_void["seq"] > fin["seq"]:
                out.append(item("void-request-not-merged", f"the void of opening {fd_['n']} ({fd_['test']}): a person reads the request, approves "
                                f"and merges its pull request into `{c.branch}`", asked_void["at"], "people",
                                f"read {rel}/void-request/EVIDENCE.md (the pull request shows it); approve and merge", open_=c.pulls(f"{d.name}+void-request"),
                                summary=request_summary(study.d / "void-request")))
                continue
            out.append(item("opening-fetch-failed", f"the fetch of opening {fd_['n']} ({fd_['test']}) failed (exit {fd_['fetch_exit']})", fin["at"],
                            "agent:coordinating" if voidable else "people",
                            ("the coordinating agent writes a void request, and a person approves and merges its pull request; then the opening is "
                             "tried once more" if voidable else
                             "it wrote files during the fetch, so it is used up and cannot be voided; the steward decides what the study records"),
                            command=(f"{c.tool('sf.py')} request-void {S} --test {fd_['test']} --by agent:coordinating --model MODEL --reason \"WHAT FAILED\" "
                                     "--recommend merge --why \"WHY\"" if voidable else None), voidable=voidable))
        elif (fd_.get("release") or {}).get("refused"):
            out.append(item("opening-fetch-failed", "the release fetched is not the one the plan needs, and the opening is used up", fin["at"], "people",
                            "the steward decides what the study records; the next chance is the next data held out", problems=fd_["release"]["refused"][:3]))

    # a test or a rehearsal whose last run did not pass, before the lock
    if not lock and not closed and plan:
        names = [("test.run", {"test": t}) for t in sf.FREE_TESTS] + [("rehearsal.run", {"id": r.get("id")}) for r in plan.get("rehearsals") or [] if isinstance(r, dict)]
        for kind, match in names:
            e = study.last(kind, **match)
            if e and e["data"].get("exit") not in (0, None):
                what = sf.TEST_NAMES.get(match.get("test")) or f"rehearsal {match.get('id')}"
                cmd = (f"{c.tool('sf.py')} test {match['test']} {S} --by agent:analysis --model MODEL" if "test" in match else
                       f"{c.tool('sf.py')} rehearse {S} --id {match['id']} --by agent:analysis --model MODEL")
                out.append(item("a-test-failed", f"{what}: the last run did not pass (exit {e['data']['exit']})", e["at"], "agent:analysis",
                                "the analysis agent reads the receipt, changes the method or its tests, and runs it again; nothing is locked "
                                "until every test passes", command=cmd))
    return {"stage": st.get("stage"), "outcome": st.get("outcome")}, out


# ---------------------------------------------------------------- an exploration
def exploration_items(c: Ctx, d: Path) -> tuple:
    x = explore.Exploration(d)
    rel = c.rel(d)
    try:
        xs = explore.stage_of(x)
    except Refused as r:
        return {"stage": f"cannot be read: {r}"}, []
    ev = x.events()
    out = []
    on = explore.lead_on_file(ev)
    stage = xs.get("stage")
    if stage == "so-what" and xs.get("who") == "people":
        said = explore.so_what_now(ev)
        sha = (on or {}).get("data", {}).get("json_sha") or ""
        verdicts = [e for e in ev if e["kind"] == "review.verdict" and on and e["seq"] > on["seq"]]
        asked = [e for e in ev if e["kind"] == "so-what.asked" and on and e["seq"] > on["seq"]]
        question = asked[-1]["data"]["file"] if asked else None
        expert = said is not None and said["data"].get("answer") == "needs-an-expert"
        pending = explore.so_what_request_waiting(ev) if c.so_what_route == explore.SO_WHAT_PR else None
        stale = []
        if pending:
            with contextlib.suppress(Refused, OSError, ValueError, KeyError, TypeError):
                stale = explore.so_what_request_problems(x)
        write_up = (f"{c.tool('explore.py')} request-so-what --exploration {rel} --by agent:coordinating --model MODEL --answer ANSWER "
                    f"--in-words \"WHAT THE PERSON SAID\" --read-lead {sha} --recommend merge --why \"WHY\"")
        if pending and stale:
            out.append(item("so-what-request-not-merged", "the so-what request, written again: it no longer matches the files", pending["at"],
                            "agent:coordinating", f"nobody approves this request as it stands ({'; '.join(stale[:2])}); the coordinating agent "
                            "writes it up again from the person's words, and the person approves and merges the new one",
                            command=write_up, stale=stale[:4]))
        elif pending:
            out.append(item("so-what-request-not-merged", f"the so what: the person reads what the agent wrote up from their words, approves and "
                            f"merges its pull request into `{c.branch}`", pending["at"], "people",
                            f"read {rel}/{explore.SO_WHAT_REQUEST}/EVIDENCE.md (the pull request shows it): your answer and your words first, "
                            "then the lead and its figures; approve and merge if it is yours. If no pull request carries it yet, the agent "
                            "pushes it by the route its command printed", open_=c.pulls(f"{d.name}+{explore.SO_WHAT_REQUEST}"),
                            answer=pending["data"].get("answer"), lead=f"{rel}/lead.md", lead_sha256=sha,
                            summary=request_summary(x.d / explore.SO_WHAT_REQUEST)))
        if c.so_what_route == explore.SO_WHAT_PR:
            step = dict(command=write_up, open_=(c.issue(rel) or {}).get("url"))
            do = ("a person who knows the field reads the lead and its figures and tells the coordinating agent their answer in their own "
                  "words (worth-confirming, try-instead with a direction, not-interesting with a reason, needs-an-expert with the expertise); "
                  "the agent writes it up with this command, and the person approves and merges its pull request")
        elif c.so_what_route == sf.PRACTICE:
            step = dict(command=f"{c.tool('explore.py')} so-what --exploration {rel} --by human:YOUR-ID --answer ANSWER --read-lead {sha} --local-practice")
            do = "a person who knows the field reads the lead and answers; this factory's so what is typed (practice)"
        else:
            step = dict(command=f"{c.tool('explore.py')} told-the-agent --exploration {rel} --by agent:coordinating --model MODEL "
                                f"--told-by \"THE PERSON'S NAME\" --answer ANSWER --in-words \"WHAT THE PERSON SAID\" --read-lead {sha}",
                        open_=(c.issue(rel) or {}).get("url"))
            do = ("a person who knows the field reads the lead and its figures and tells the coordinating agent their answer in their own "
                  "words (worth-confirming, try-instead with a direction, not-interesting with a reason, needs-an-expert with the expertise); "
                  "the agent records their words with this command, standing `told the agent`. Nothing else is asked of the person")
        if not pending:
            out.append(item("expert-wanted" if expert else "so-what-wanted",
                            (f"a so what from a person with this expertise: {said['data'].get('expertise')}" if expert else
                             "a person's so what on the reviewed lead: is it worth confirming?"),
                            (said["at"] if expert else (verdicts[-1]["at"] if verdicts else None)), "people", do, **step,
                            question=question, lead=f"{rel}/lead.md", lead_sha256=sha,
                            standing=(explore.so_what_in_words(ev, said, explore.so_what_ask_now(x, said)) if said else None)))
    given = explore.last(ev, "so-what.recorded")
    if (given and given["data"].get("route") == explore.SO_WHAT_PR and given["data"].get("answer") == "worth-confirming"
            and not explore.last(ev, "handed.over")):
        asked = explore.so_what_ask_now(x, given)
        if explore.so_what_standing(ev, given, asked) == sf.MERGE_FOUND:
            m = given["data"].get("merge") or {}
            words = explore.so_what_in_words(ev, given, asked)
            if not isinstance(asked, dict) or asked.get("result") == sf.NOT_CHECKED:
                words += f"; {explore.so_what_last_checked(ev, given) or NOT_RECHECKED}"
            out.append(item("so-what-merged-not-verified", "the so what was merged; GitHub has not confirmed the people who approved it",
                            given["at"], "people", "ask GitHub, with a read token for this repository (Contents and Pull requests, read), "
                            "and record its answer; the so what is verified only on GitHub's answer, and the lead is handed over after",
                            command=f"GH_TOKEN=YOUR-READ-TOKEN {c.tool('explore.py')} verify-so-what --exploration {rel} --by human:YOUR-ID",
                            open_=m.get("url") if str(m.get("url") or "").startswith("https://") else None, standing=words,
                            merge_commit=m.get("commit")))
    if stage == "explore" and xs.get("next_question"):
        said = explore.so_what_now(ev) or explore.last(ev, "so-what.recorded")
        picked = [e for e in ev if said and e["seq"] > said["seq"] and str(e["actor"]).startswith("agent:")
                  and e["kind"] in ("look.run", "look.refused", "choice.recorded", "note.raised", "lead.recorded", "knowledge.read")]
        if said and not picked:
            out.append(item("try-instead-not-picked-up", f"a person asked to try instead: {xs['next_question']}", said["at"], "agent:analysis",
                            "the coordinating agent starts the analysis agent on that direction; it looks, records choices, and writes up a "
                            "new version of the lead, which is reviewed and answered again",
                            command=f"{c.tool('explore.py')} look --exploration {rel} --by agent:analysis --model MODEL --why \"{xs['next_question'][:60]}\" -- uv run SCRIPT DATA",
                            direction=xs["next_question"], standing=explore.so_what_in_words(ev, said, explore.so_what_ask_now(x, said))))
    if stage == "spoiled":
        br = explore.breached(ev)
        out.append(item("exploration-spoiled", "set-aside data reached the exploration: no lead and no hand-over can come from it",
                        br[0]["at"] if br else None, "agent:analysis", "the analysis agent ends it as a stop and says so; a person decides "
                        "whether a new exploration, with something else set aside, is worth starting",
                        command=f"{c.tool('explore.py')} end --exploration {rel} --by agent:analysis --model MODEL --outcome stop --summary \"spoiled: WHY\""))
    return {"stage": stage, "outcome": xs.get("outcome")}, out


# ---------------------------------------------------------------- the queue of drafts
def common_lines(path: Path) -> list:
    return sf.common.json_lines(path, keep_unreadable=False)


def draft_items(c: Ctx, q: Path) -> list:
    """[(group path, item)] for every page at status draft in a queue, grouped by the study or exploration it was drafted from."""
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
        pr = c.acceptance_route == sf.PULL_REQUEST
        cmd = (f"{c.tool('knowledge.py')} " + (f"request-acceptance --queue {c.rel(q)} --wiki WIKI --page {p.relative_to(q).as_posix()} "
                                              "--by agent:coordinating --model MODEL --recommend merge --why \"WHY\"" if pr else
                                              f"told-the-agent --queue {c.rel(q)} --wiki WIKI --page {p.relative_to(q).as_posix()} --by agent:coordinating "
                                              "--model MODEL --told-by \"THE STEWARD'S NAME\" --in-words \"WHAT THEY SAID\""))
        out.append((group, item("draft-awaiting-the-steward", f"a drafted page for the wiki: {fm.get('title') or p.stem}", since, "people",
                                "a steward reads it and its sources and tells the coordinating agent whether to accept it; "
                                + ("the agent writes the acceptance request with this command, and the steward approves its pull request"
                                   if pr else "the agent records their word with this command, and the page enters the wiki accepted, not signed")
                                + ". A page declined stays out, with the reason", command=cmd, open_=None, page=c.rel(p), drafted_by=frm.get("by"))))
    return out


# ---------------------------------------------------------------- all of it
def waiting(workspaces: list, factory: Path) -> dict:
    asked_now = token_present()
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
            asked = [e for e in common_lines(q / "acceptances.jsonl") if e.get("kind") in ("acceptance.requested", "acceptance.recorded")]
            if asked and asked[-1].get("kind") == "acceptance.requested" and (q / "acceptance-request" / "EVIDENCE.md").is_file():
                found.setdefault(c.rel(q), {"kind": "queue", "id": q.name, "stage": None, "items": []})["items"].append(item(
                    "acceptance-request-not-merged", f"the acceptance of {len(asked[-1]['data'].get('pages') or [])} drafted page(s) into the wiki: the "
                    f"steward reads the request, approves and merges its pull request into `{c.branch}`", asked[-1].get("at"), "people",
                    f"read {c.rel(q)}/acceptance-request/EVIDENCE.md (the pull request shows it); approve and merge",
                    open_=c.pulls(f"{q.name}+acceptance-request"), summary=request_summary(q / "acceptance-request")))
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
                           "waiting": bool((found.get(path) or {}).get("items")), "kind": (found.get(path) or {}).get("kind"),
                           "stage": (found.get(path) or {}).get("stage")})
    groups.sort(key=lambda g: at_key(g["items"][0]["since"]))
    by = {}
    for g in groups:
        for i in g["items"]:
            by[i["what"]] = by.get(i["what"], 0) + 1
    order = ("workspace", "kind", "id", "path", "stage", "outcome", "tracking_issue", "items")
    return {"schema": SCHEMA, "asked_at": sf.now(),
            "standings": {"asked_now": asked_now, "words": ("asked of GitHub now, with the token in the environment" if asked_now else
                                                            "not re-checked now: no token in the environment (GH_TOKEN, GITHUB_TOKEN or "
                                                            "SF_PLATFORM_TOKEN), so a merged act stands at what git here shows")},
            "workspaces": [str(Path(w).resolve()) for w in workspaces], "repository": repo,
            "groups": [{k: g.get(k) for k in order} for g in groups], "tracking_issues": issues,
            "counts": {"groups": len(groups), "items": sum(by.values()), "by_what": dict(sorted(by.items()))}, "says": SAYS}


def in_words(w: dict) -> str:
    """The list in plain words, as Markdown: what the workflow writes to its job summary."""
    n = w["counts"]["items"]
    lines = [f"# Waiting on a person: {n} item(s) in {w['counts']['groups']} group(s)", "",
             f"Asked at {w['asked_at']}. Standings: {w['standings']['words']}.", ""]
    if not n:
        lines += ["Nothing waits on a person.", ""]
    for g in w["groups"]:
        iss = g.get("tracking_issue")
        lines += [f"## {g['path']} ({g['kind']}" + (f", stage {g['stage']}" if g.get("stage") else "") + ")"
                  + (f", tracking issue #{iss['number']}" if iss else ""), ""]
        for i in g["items"]:
            s = i["next_step"]
            lines.append(f"- **{i['wanted']}** ({i['what']}), since {i['since'] or 'a time the files do not say'}; who acts: {i['who']}.")
            lines.append(f"  {s['do'][0].upper() + s['do'][1:]}.")
            if s.get("command"):
                lines.append(f"  `{s['command']}`")
            if s.get("open"):
                lines.append(f"  Open {s['open']}")
            if i.get("standing"):
                lines.append(f"  Standing: {i['standing']}.")
        lines.append("")
    lines.append(SAYS)
    return "\n".join(lines) + "\n"


def selftest(*args, **kwargs) -> int:
    """The tool tests itself: tools/selftests/waiting.py, run from its source text in this tool's own globals."""
    return _selftests()["selftest"](*args, **kwargs)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    ap.add_argument("--workspace", action="append", type=Path, default=None, help="a workspace (studies/, explorations/, knowledge-queue/); repeatable (default: .)")
    ap.add_argument("--factory", type=Path, default=sf.FACTORY, help="the factory's definition (default: factory/ beside tools/)")
    ap.add_argument(sf.USE_ITS_CODE, dest="use_workspace_code", action="store_true", help=sf.USE_ITS_CODE_HELP)
    ap.add_argument("--json", action="store_true", help="print the JSON this docstring documents")
    ap.add_argument("--label-plan", dest="label_plan", type=Path, default=None, metavar="LABELS_YML",
                    help="print, as JSON, the stage label each tracking issue should carry and the stage labels to take off, from these labels")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    try:
        sf.refuse_dirty_environment()
        sf.refuse_inside_a_look()
        if a.selftest:
            return selftest()
        sf.refuse_foreign_definition(a.factory, a.use_workspace_code, "waiting.py")
        sf.LIVE = {}  # each act is asked about once in this command
        w = waiting(a.workspace or [Path(".")], a.factory)
    except Refused as r:
        print(f"REFUSED: {r}", file=sys.stderr)
        return 2
    if a.label_plan:
        try:
            names = [str(x.get("name")) for x in yaml.safe_load(a.label_plan.read_text()) or [] if isinstance(x, dict)]
        except (OSError, yaml.YAMLError) as e:
            print(f"REFUSED: the labels file could not be read ({e})", file=sys.stderr)
            return 2
        print(json.dumps(label_plan(w, names), indent=1))
        return 0
    print(json.dumps(w, indent=1) if a.json else in_words(w), end="" if not a.json else "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
