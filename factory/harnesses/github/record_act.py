#!/usr/bin/env -S uv run --no-config --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml"]
# ///
"""record_act: after a pull request that carried a lock request or a signature request is merged, write the act
into the study log; after one that carried a so-what request, write the person's so what into the exploration's log.

Run by the job that follows the merge on the protected branch (acts.workflow.yml), under the repository's own
identity. It reads the platform's record of the merged pull request and of its reviews, and hands the study tool
a small file made from them: the pull request, its author, who merged it, and each person other than the author
whose latest review is an approval, with the commit they approved. The study tool then checks the merge with git
(`sf.py lock --record-merge`, `sf.py signature --record-merge`) and writes the lock or the signature under the
actor `platform:github` (for a so what, `explore.py so-what --record-merge`, then `explore.py verify-so-what`). The names it handed over are recorded as handed over, and the act stands as `merge
found, people not verified`: the study tool cannot tell this job from anybody else who runs the same command with
a file of their own. The step after this one in the workflow, `sf.py verify-acts`, asks the platform itself, and
only its answer makes the act `verified`.

  record_act.py --repo CHECKOUT --pull PULL.json --reviews REVIEWS.json --commit MERGE_SHA [--verify] [--tools DIR] [--factory DIR]
  record_act.py --which-pull PULLS.json --commit MERGE_SHA     the number of the pull request that commit merged, or nothing
  record_act.py --selftest

  --pull      the platform's pull request object (the pulls API), after the merge
  --reviews   the platform's list of reviews of that pull request, one page or several
  --commit    the merge commit on the protected branch
  --verify    after recording, ask the platform about the act (`sf.py verify-acts`, with the token in the environment)
              and record its answer, whichever way it goes

Exit 0: every request the merge brought in is recorded, or it brought none. Exit 1: the study tool refused one
(the merge does not check out, too few people approved, a request changed after its approval), and says why.

What this cannot do: prove to anybody who approved. The names in the log entry are a copy this job made; the
record itself stays on the platform, and `sf.py verify-acts` is how anybody asks it. This program has never been run by
GitHub: it is tested here on payloads written in the platform's shapes and a throwaway repository.
"""
import sys

sys.dont_write_bytecode = True
# The clean start, the uv configuration guard and the source-only loader, held once in tools/_start.py and run from its
# source text before anything is imported (docs/WHAT-IS-ENFORCED.md, rows 1.19 and 1.34).
_start = __file__.replace("\\", "/").rpartition("/")[0] + "/../../../tools/_start.py"
exec(compile(open(_start, encoding="utf-8").read(), _start, "exec", dont_inherit=True), globals())

import argparse  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402
import importlib.util  # noqa: E402


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent  # the repository: this file is in factory/harnesses/github/


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = _source_spec(name, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
    return sys.modules[name]


check = _load("verify_request", HERE / "verify_request.py")  # the one reading of reviews and of which requests a change touches


def uv_env() -> dict:
    """The environment uv is called with: this one, without a setting of uv's own that is set and empty, which uv refuses
    before it runs anything (UV_NATIVE_TLS=, found by the first real run of the factory)."""
    return {k: v for k, v in os.environ.items() if not (k.startswith("UV_") and not v.strip())}


def which_pull(pulls, commit: str) -> str:
    for p in pulls if isinstance(pulls, list) else []:
        if isinstance(p, dict) and p.get("merge_commit_sha") == commit and p.get("merged_at"):
            return str(p.get("number"))
    return ""


def platform_record(repo: Path, pull: dict, reviews, study: str, act: str) -> dict:
    """What the study tool is handed: the platform's record of one merged pull request, for one request."""
    author = str((pull.get("user") or {}).get("login") or "")
    approved = []
    for w in check.approvals(reviews, author):
        shown = check.git(repo, "show", f"{w['commit_id']}:{study}/{act}-request/manifest.json", text=False)
        approved.append({**w, "manifest_sha_at_review": hashlib.sha256(shown.stdout).hexdigest() if shown.returncode == 0 else "not in this repository"})
    return {"platform": "github", "pull_request": pull.get("number"), "url": pull.get("html_url"), "author": author,
            "merged": bool(pull.get("merged")), "merge_commit": pull.get("merge_commit_sha"), "merged_at": pull.get("merged_at"),
            "merged_by": (pull.get("merged_by") or {}).get("login"), "merged_by_type": (pull.get("merged_by") or {}).get("type"),
            "base": (pull.get("base") or {}).get("ref"), "approved": approved}


def record(repo: Path, pull: dict, reviews, commit: str, tools: Path, factory: Path, verify: bool = False) -> int:
    if not pull.get("merged") or pull.get("merge_commit_sha") != commit:
        print(f"record_act: the platform's record does not say this pull request was merged as {commit[:12]}; nothing is recorded", file=sys.stderr)
        return 1
    found, _paths = check.requests_touched(repo, f"{commit}^1", commit)
    if not found:
        print("record_act: this merge brought in no lock, signature, so-what, void or acceptance request; nothing to record")
        return 0
    worst = 0
    for study, act in found:
        with tempfile.TemporaryDirectory() as t:
            rec = Path(t) / "platform-record.json"
            rec.write_text(json.dumps(platform_record(repo, pull, reviews, study, act), indent=1))
            uv = ["uv", "run", "--no-config", "--quiet"]
            argv = (uv + [str(tools / "explore.py"), "so-what", "--exploration", str(repo / study)] if act == "so-what" else
                    uv + [str(tools / "knowledge.py"), "accept", "--queue", str(repo / study), "--wiki", str(check.own_wiki(repo, factory))]
                    if act == "acceptance" else
                    uv + [str(tools / "sf.py"), "void-unread" if act == "void" else act, "--study", str(repo / study)]) + ["--factory", str(factory)]
            done = subprocess.run(argv + ["--record-merge", commit, "--platform-record", str(rec), "--by", "platform:github"],
                                  capture_output=True, text=True, stdin=subprocess.DEVNULL, env=uv_env())
        said = "\n".join(ln for ln in (done.stdout + done.stderr).splitlines() if not ln.startswith("warning: "))
        print(f"record_act: the {act} of {study}: " + ("recorded" if done.returncode == 0 else "NOT RECORDED") + "\n" + said)
        worst = max(worst, 1 if done.returncode else 0)
        if verify and done.returncode == 0:
            argv = (uv + [str(tools / "explore.py"), "verify-so-what", "--exploration", str(repo / study), "--by", "platform:github"] if act == "so-what" else
                    uv + [str(tools / "knowledge.py"), "verify-acceptance", "--queue", str(repo / study), "--wiki", str(check.own_wiki(repo, factory))]
                    if act == "acceptance" else
                    uv + [str(tools / "sf.py"), "verify-acts", "--study", str(repo / study), "--by", "platform:github"]) + ["--factory", str(factory)]
            asked = subprocess.run(argv, capture_output=True, text=True, stdin=subprocess.DEVNULL, env=uv_env())
            said = "\n".join(ln for ln in (asked.stdout + asked.stderr).splitlines() if not ln.startswith("warning: "))
            good = asked.returncode == 0 and (act != "so-what" or "; standing verified" in said)  # verify-so-what says the standing, and exits 0 either way
            print(f"record_act: the platform was asked about the acts of {study}: "
                  + ("verified" if good else "NOT VERIFIED (the act stays at `merge found, people not verified`)") + "\n" + said)
    return worst


def selftest(only: str | None = None) -> int:
    """One throwaway repository under the temporary folder, with a protected-branch stand-in (a branch named main),
    a study, a lock request on a branch of its own, the required check on payloads in the platform's shapes, a
    merge, the recording, the opening, and the same for the signature. Nothing here is a real person: the logins
    are the placeholders the fixtures carry."""
    import contextlib
    import io
    import shutil
    ex = _load("explore", ROOT / "tools" / "explore.py")  # first: it loads the study tool beside it, and the two share that one copy
    sf = _load("sf", ROOT / "tools" / "sf.py")
    results = []

    def ok(name: str, passed: bool, part: str) -> None:
        if only is None or only == part:
            results.append((name, bool(passed)))
    fixture = lambda name, **fill: json.loads(_fill((HERE / "fixtures" / name).read_text(), fill))  # noqa: E731

    def _fill(text: str, fill: dict) -> str:
        for k, v in fill.items():
            text = text.replace(k, v)
        return text
    A = sf.A
    V, R, X = "the required check", "recording the merge", "the so-what request"
    import argparse
    import yaml

    def _refused(fn, *args) -> str:
        try:
            fn(*args)
        except Exception as e:  # noqa: BLE001  a refusal of either tool, in its words
            return str(e)
        return ""
    held = {k: os.environ.get(k) for k in ("UV_NATIVE_TLS", "UV_NO_PROGRESS")}
    os.environ.update({"UV_NATIVE_TLS": "", "UV_NO_PROGRESS": "1"})
    try:
        for part, mine in ((V, check.uv_env()), (R, uv_env())):
            ok("uv is called without a setting of its own that is set and empty, which it refuses before it runs anything, and with the others",
               "UV_NATIVE_TLS" not in mine and mine.get("UV_NO_PROGRESS") == "1", part)
    finally:
        for k, v in held.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        tmp = Path(t).resolve()
        # the shipped definition takes the so what and the acceptance as the person's word to the agent; a group that wants them as
        # pull requests says `route: pull-request`, and this copy does, so that every request here is a pull request
        pr_factory = tmp / "package" / "factory"
        shutil.copytree(ROOT / "factory", pr_factory)
        (tmp / "package" / "tools").symlink_to(ROOT / "tools")  # the copy's harness scripts start from the tools beside it
        spec_text = (pr_factory / "factory.yaml").read_text()
        (pr_factory / "factory.yaml").write_text(spec_text.replace("    route: told-the-agent ", "    route: pull-request   "))
        saved_factory = sf.FACTORY
        repo = tmp / "repo"
        (repo / "studies").mkdir(parents=True)
        g = lambda *w: check.git(repo, "-c", "user.name=selftest", "-c", "user.email=s@example.invalid", "-c", "commit.gpgsign=false", *w)  # noqa: E731
        sha = lambda ref="HEAD": g("rev-parse", ref).stdout.strip()  # noqa: E731
        g("init", "-q", "-b", "main")
        (repo / "README.md").write_text("a throwaway repository for a self-test\n")
        g("add", "-A"), g("commit", "-q", "-m", "start")
        base = sha()
        sf.Study.default_model, sf.Study.default_route = "selftest-model", None  # the real route: nothing here is typed as a person's act
        sf.PLATFORM_CALL = sf._dead_platform  # no self-test asks a platform; recorded answers are put here where a check needs them
        sf.STAND_INS_COUNT = True  # inside this self-test a stand-in's `verified` counts; each answer is still marked as a stand-in's
        try:
            g("checkout", "-q", "-b", "lock/S1")
            study = sf._fresh(repo / "studies", "S1", start=A(id="STUDY-TEST", question=sf.PLAN["question"], by="agent:coordinating"))
            sf.cmd_test(study, A(what="known-answers", by="agent:analysis"))
            sf.cmd_test(study, A(what="working-data", by="agent:analysis"))
            sf.cmd_request_lock(study, A(by="agent:coordinating"))
            g("add", "-A"), g("commit", "-q", "-m", "lock request")
            head = sha()
            event = lambda **more: fixture("pull_request.opened.json", **{"HEAD_SHA": head, "BASE_SHA": base, "HEAD_REF": "lock/S1", "BASE_REF": "main", **more})  # noqa: E731
            tools, factory = ROOT / "tools", ROOT / "factory"
            run = lambda ev, reviews: check.verify(repo, ev, reviews, tools, factory)  # noqa: E731
            said = lambda got: "\n".join(got[1])  # noqa: E731

            ok("a study whose lock is only requested is not locked: no lock is in its log, and its status says the request waits",
               not study.last("lock.recorded") and "requested" in str(sf.acts_report(study)["lock"]), V)
            none = run(event(), fixture("reviews.none.json"))
            ok("a request nobody has approved, and nothing else wrong, waits: the check says so in words, not as a failure, with the "
               "evidence summary shown all the same, and its check run is `action_required` (GitHub counts only success, skipped and "
               "neutral as passing, so the merge stays blocked) titled \"Waiting on your approval: nothing is wrong\"",
               none[0] == 3 and said(none).startswith("# Waiting on your approval: nothing is wrong") and "- waiting: 1 or more people" in said(none)
               and "FAILED" not in said(none) and "nobody but the author" in said(none) and "# Lock request: STUDY-TEST" in said(none)
               and check.check_run(none[0], said(none))["conclusion"] == "action_required"
               and check.check_run(none[0], said(none))["output"]["title"] == "Waiting on your approval: nothing is wrong"
               and check.check_run(none[0], said(none))["output"]["summary"].startswith("Waiting on your approval: nothing is wrong")
               and check.check_run(1, "")["conclusion"] == "failure" and check.check_run(0, "")["conclusion"] == "success", V)
            own = run(event(), fixture("reviews.author-only.json", HEAD_SHA=head))
            ok("the author's own approval does not count, and a bystander's comment is not an approval",
               own[0] == 3 and "0 do" in said(own), V)
            good = run(event(), fixture("reviews.approved.json", APPROVED_SHA=head))
            ok("approved at its head by somebody other than the author, with a manifest that matches the files, the request passes",
               good[0] == 0 and "every check passed" in said(good) and "octo-steward" in said(good), V)
            base_url = "https://github.com/example-org/example-studies/raw/" + head
            shown = check.with_images("![a picture](../exploration-figures/LOOK-003-residual.svg)\n![away](https://example.org/x.png)\n![out](../../../../x.svg)",
                                      base_url, "studies/S1/lock-request")
            ok("the evidence summary on the pull request points each figure at the head of the pull request, so a reviewer sees it in the "
               "comment; a link elsewhere, or out of the repository, is left alone",
               f"]({base_url}/studies/S1/exploration-figures/LOOK-003-residual.svg)" in shown and "](https://example.org/x.png)" in shown
               and "](../../../../x.svg)" in shown, V)
            bots = run(event(), fixture("reviews.bot-only.json", APPROVED_SHA=head))
            ok("an approval by a bot or an app is not an approval by a person, whatever its login looks like",
               bots[0] == 3 and "nobody but the author" in said(bots), V)
            odd = run(event(), fixture("reviews.odd-entries.json", APPROVED_SHA=head))
            broken = run(event(), fixture("reviews.malformed.json"))
            ok("reviews that are not in the platform's shape approve nothing: entries with no account are passed over, and an answer that "
               "is not a list at all is `not checked`, never a pass",
               odd[0] == 3 and "nobody but the author" in said(odd) and broken[0] == 2 and "could not read who approved" in said(broken), V)
            gone = run(event(), fixture("reviews.approval-withdrawn.pages.json", APPROVED_SHA=head))
            ok("an approval its giver later replaced by a request for changes does not count, read from an answer that came in pages",
               gone[0] == 3 and "nobody but the author" in said(gone), V)
            ok("a pull request against another branch than the protected one fails",
               run(event(BASE_REF="develop"), fixture("reviews.approved.json", APPROVED_SHA=head))[0] == 1, V)
            # a bound file changed after the approval, with the request left as it was
            (study.d / "toy.py").write_text((study.d / "toy.py").read_text() + "\n# changed after the approval\n")
            g("add", "-A"), g("commit", "-q", "-m", "a change after the approval")
            later = sha()
            late = check.verify(repo, event(HEAD_SHA=later), fixture("reviews.approved.json", APPROVED_SHA=head), tools, factory)
            ok("a commit after the approval that changes a bound file fails the check, as a failure and not a wait: the manifest no longer "
               "matches the files", check.check_run(late[0], said(late))["conclusion"] == "failure" and late[0] == 1 and "FAILED: the request's manifest matches the files" in said(late) and "toy.py" in said(late), V)
            # the request prepared again: the files match, and the old approval no longer covers it
            sf.cmd_test(study, A(what="known-answers", by="agent:analysis"))
            sf.cmd_test(study, A(what="working-data", by="agent:analysis"))
            sf.cmd_request_lock(study, A(by="agent:coordinating"))
            g("add", "-A"), g("commit", "-q", "-m", "the request, prepared again")
            again = sha()
            stale = check.verify(repo, event(HEAD_SHA=again), fixture("reviews.approved.json", APPROVED_SHA=head), tools, factory)
            ok("a request prepared again after an approval passes the manifest check and waits on a fresh approval, naming the stale one",
               stale[0] == 3 and "passed: the request's manifest matches" in said(stale) and "changed after the approval of octo-steward" in said(stale), V)
            fresh = check.verify(repo, event(HEAD_SHA=again), fixture("reviews.approved.json", APPROVED_SHA=again), tools, factory)
            ok("approved again as it now stands, it passes", fresh[0] == 0, V)
            # a pull request that carries a request and also changes the tools
            g("checkout", "-q", "-b", "with-tools")
            (repo / "tools").mkdir()
            (repo / "tools" / "sf.py").write_text("# not the study tool\n")
            g("add", "-A"), g("commit", "-q", "-m", "a request and a change to the tools together")
            both = check.verify(repo, event(HEAD_SHA=sha()), fixture("reviews.approved.json", APPROVED_SHA=sha()), tools, factory)
            ok("a pull request that carries a request and also changes tools/ fails: the check is not brought along by what it checks",
               both[0] == 1 and "it also changes tools/sf.py" in said(both), V)
            g("checkout", "-q", "lock/S1")
            shutil.rmtree(repo / "tools", ignore_errors=True)
            g("checkout", "-q", "-b", "no-request", base)
            (repo / "notes.md").write_text("nothing to do with a study\n")
            g("add", "-A"), g("commit", "-q", "-m", "an ordinary change")
            ok("a pull request that touches no request has nothing to check and passes",
               check.verify(repo, event(HEAD_SHA=sha()), [], tools, factory) == (0, []), V)
            g("checkout", "-q", "lock/S1")

            # ---- the merge, and the recording
            pull = lambda **more: fixture("pull.merged.json", **{"HEAD_SHA": again, "BASE_SHA": base, "HEAD_REF": "lock/S1", "BASE_REF": "main", **more})  # noqa: E731
            reviews = fixture("reviews.approved.json", APPROVED_SHA=again)
            ok("the number of the pull request a commit merged is read from the platform's list, and a commit that merged none gives nothing",
               which_pull(fixture("commit.pulls.json", MERGE_SHA="abc"), "abc") == "7" and which_pull(fixture("commit.pulls.json", MERGE_SHA="abc"), "def") == "", R)
            ok("before the merge nothing can be recorded: the commit the request sits on is not on the protected branch",
               record(repo, pull(MERGE_SHA=again), reviews, again, tools, factory) == 1 and not study.last("lock.recorded"), R)
            g("checkout", "-q", "main")
            g("merge", "-q", "--no-ff", "-m", "Merge the lock request", "lock/S1")
            merge = sha()
            ok("a pull request the platform does not call merged is not recorded",
               record(repo, {**pull(MERGE_SHA=merge), "merged": False}, reviews, merge, tools, factory) == 1 and not study.last("lock.recorded"), R)
            ok("a merge approved by nobody but its author is not recorded",
               record(repo, pull(MERGE_SHA=merge), fixture("reviews.author-only.json", HEAD_SHA=again), merge, tools, factory) == 1
               and not study.last("lock.recorded"), R)
            ok("a merge whose only approval was given before the request changed is not recorded",
               record(repo, pull(MERGE_SHA=merge), fixture("reviews.approved.json", APPROVED_SHA=head), merge, tools, factory) == 1
               and not study.last("lock.recorded"), R)
            ok("a merge into another branch than the protected one is not recorded",
               record(repo, pull(MERGE_SHA=merge, BASE_REF="develop"), reviews, merge, tools, factory) == 1 and not study.last("lock.recorded"), R)
            tokens = {k: os.environ.pop(k) for k in ("SF_PLATFORM_TOKEN", "GH_TOKEN", "GITHUB_TOKEN") if k in os.environ}
            try:  # with no token in the environment the step that asks the platform asks nothing, and says so
                done = record(repo, pull(MERGE_SHA=merge), reviews, merge, tools, factory, verify=True)
            finally:
                os.environ.update(tokens)
            lock = study.last("lock.recorded")
            ok("asked to verify after recording, with no token, the job records that the platform was not asked: `not checked`, never a pass",
               done == 0 and study.last("act.verification")["actor"] == "platform:github" and study.last("act.verification")["data"]["result"] == "not checked"
               and "no token" in study.last("act.verification")["data"]["problems"][0], R)
            ok("the merge is recorded as the lock: under the platform's name, citing the merge commit, the pull request and the people "
               "who approved by the platform's record, with nothing typed",
               done == 0 and lock is not None and lock["actor"] == "platform:github" and lock["data"]["route"] == "pull-request"
               and lock["data"]["merge"]["commit"] == merge and lock["data"]["merge"]["pull_request"] == 7
               and lock["data"]["merge"]["people"] == {"author": "octo-author", "approved": ["octo-steward"], "merged_by": "octo-steward", "merged_by_type": "User"}
               and not any(e["actor"].startswith("human:") for e in study.events()), R)
            ok("what the job recorded stands as `merge found, people not verified`: the names it copied are shown as handed to the tool",
               sf.acts_report(study)["lock"]["standing"] == sf.MERGE_FOUND and "names_handed_to_the_tool" in sf.acts_report(study)["lock"], R)
            g("add", "-A"), g("commit", "-q", "-m", "Record the act merged in " + merge)
            ok("the held-out data is not opened on what the job recorded alone: the platform has to be asked",
               "opened only on a verified lock" in sf._refusal(sf.cmd_open_held_out, study, A(test="held-out", by="agent:coordinating"))
               and not study.last("opening.started"), R)
            sf.PLATFORM_CALL = sf._stand_in_platform(study, "lock", merge, again)
            sf.cmd_verify_acts(study, A(by="platform:github", factory=str(factory)))
            ok("the step after the recording asks the platform and records its answer under the platform's name: the lock is then verified",
               study.last("act.verification")["actor"] == "platform:github" and sf.acts_report(study)["lock"]["standing"] == sf.VERIFIED
               and sf.acts_report(study)["lock"]["approved_by"] == ["example-scientist"], R)
            group_words = sf.stage_of(study, factory)["in_plain_words"]
            (repo / ".github").mkdir(exist_ok=True)
            (repo / ".github" / "CODEOWNERS").write_text("* @example-scientist\n")  # one person: the work tree only, never committed here
            alone = sf.stage_of(study, factory)
            (repo / ".github" / "CODEOWNERS").unlink()
            ok("quiet standings: in a repository whose CODEOWNERS names one person, status says the verified lock was \"approved by you\", "
               "naming no standing, while the record keeps it in full; for a group it names the standing and who approved",
               alone["audience"] == "one-scientist" and alone["in_plain_words"][0] == "the lock: approved by you"
               and alone["acts"]["lock"]["standing"] == sf.VERIFIED and group_words[0] == "the lock: verified, approved by example-scientist", R)
            g("add", "-A"), g("commit", "-q", "-m", "Record the verification of " + merge)
            sf.cmd_open_held_out(study, A(test="held-out", by="agent:coordinating"))
            ok("with the lock recorded from the merge, committed, and confirmed by the platform when the opening asks, the held-out data is "
               "opened, with no practice flag anywhere",
               study.last("opening.finished") is not None and study.last("opening.started")["data"]["lock_route"] == "pull-request"
               and study.last("opening.started")["data"]["lock_standing"] == sf.VERIFIED, R)

            # ---- the signature, the same way
            g("checkout", "-q", "-b", "sign/S1")
            (tmp / "finding.md").write_text("a finding drafted from receipts\n")
            (tmp / "verdict.md").write_text("APPROVE\n")
            sf.cmd_attach(study, A(by="agent:analysis", file=str(tmp / "finding.md")))  # the lock is confirmed when attach asks the platform now
            sf.PLATFORM_CALL = sf._dead_platform
            sf.cmd_review(study, A(by="agent:review", verdict="approve", file=str(tmp / "verdict.md")))
            posted = sf._posted(study)
            sf.cmd_request_signature(study, A(by="agent:coordinating", decision="signed", anchor=posted, evidence=None, comment=None))
            g("add", "-A"), g("commit", "-q", "-m", "signature request")
            s_head = sha()
            s_event = fixture("pull_request.opened.json", HEAD_SHA=s_head, BASE_SHA=merge, HEAD_REF="sign/S1", BASE_REF="main")
            s_check = check.verify(repo, s_event, fixture("reviews.approved.json", APPROVED_SHA=s_head), tools, factory)
            ok("a signature request passes the same check, and its summary shows the finding and the review",
               s_check[0] == 0 and "# Signature request: STUDY-TEST" in said(s_check) and "a finding drafted from receipts" in said(s_check)
               and "agent:review: approve" in said(s_check), V)
            g("checkout", "-q", "main")
            g("merge", "-q", "--no-ff", "-m", "Merge the signature request", "sign/S1")
            s_merge = sha()
            s_pull = fixture("pull.merged.json", HEAD_SHA=s_head, BASE_SHA=merge, HEAD_REF="sign/S1", BASE_REF="main", MERGE_SHA=s_merge)
            s_done = record(repo, s_pull, fixture("reviews.approved.json", APPROVED_SHA=s_head), s_merge, tools, factory)
            sig = study.last("signature.recorded")
            ok("the merged signature request is recorded as the steward's signature, with the decision the request carried",
               s_done == 0 and sig is not None and sig["actor"] == "platform:github" and sig["data"]["decision"] == "signed"
               and sig["data"]["merge"]["commit"] == s_merge and sig["data"]["finding"]["sha"] == sf.sha_file(study.d / sig["data"]["finding"]["file"])
               and (study.d / sig["data"]["finding"]["file"]).read_text().startswith((tmp / "finding.md").read_text()), R)
            g("add", "-A"), g("commit", "-q", "-m", "Record the act merged in " + s_merge)
            ok("a study whose signature is a merge the job recorded, and nothing more, is awaiting verification and does not close as a signed finding",
               sf.check_log(study, posted)["status"] == sf.AWAITING
               and "awaiting verification, not signed" in sf._refusal(
                   sf.cmd_close, study, A(by="agent:coordinating", outcome="finding-signed", cite=None, comment=None, anchor=posted)), R)
            sf.PLATFORM_CALL = sf._either(sf._stand_in_platform(study, "lock", merge, again), sf._stand_in_platform(study, "signature", s_merge, s_head, number=8))
            sf.cmd_verify_acts(study, A(by="platform:github", factory=str(factory)))
            sf.cmd_close(study, A(by="agent:coordinating", outcome="finding-signed", cite=None, comment=None, anchor=posted))
            ok("a study whose lock and signature were merged pull requests, each confirmed by the platform, closes as a signed finding",
               study.last("study.closed")["data"]["outcome"] == "finding-signed" and sf.check_log(study, posted)["status"].startswith(sf.SIGNED), R)

            # ---- a person's so what on a reviewed lead, the same way: the agent writes it up, the App opens it, a person approves and merges
            XA, sf.PLATFORM_CALL = ex.A, sf._dead_platform
            g("checkout", "-q", "-b", "agent/so-what-X1", "main")
            x_base = sha()
            factory = sf.FACTORY = pr_factory  # the so what as a pull request: a group's definition, read in this process and handed to each tool
            x = ex.Exploration(repo / "explorations" / "X1")
            data = tmp / "data" / "record.json"
            data.parent.mkdir(parents=True)
            data.write_text(json.dumps({"window": {"start": "2024-01-01", "end": "2024-12-31"},
                                        "rows": [{"time": f"2024-{m:02d}-15T00:00:00Z", "x": m * 1.0, "y": m * 2.0} for m in range(1, 13)]}))
            (tmp / "request-X1.md").write_text("# Request\n\nDoes y follow x, and where does it not?\n")
            ex._start_typed(x, XA(by="agent:analysis-x", request=str(tmp / "request-X1.md"), id="X1", subject="record=toy,case=X1",
                                  set_aside_window="2025-01-01:2025-12-31", working_data=[str(data)], question="Does y follow x?"))
            ex.cmd_reviewer(x, XA(by="agent:coordinating-x", reviewer="agent:review-x"))
            ex.cmd_known(x, XA(by="agent:analysis-x", bundle=[]))
            (x.d / "looks").mkdir(exist_ok=True)
            (x.d / "looks" / "ratio.py").write_text("import json, sys\nrows = json.load(open(sys.argv[1]))['rows']\nprint('rows', len(rows))\n")
            ex.cmd_look(x, XA(by="agent:analysis-x", argv=["--", "{python}", "looks/ratio.py", str(data)], why="how many rows there are"))
            import yaml
            (tmp / "lead-X1.yaml").write_text(yaml.safe_dump({
                "summary": {"looks_true": "In 2024 y seems to follow x over twelve months.", "how_strong": "One look at one year of working data.",
                            "cannot_settle": "Whether it holds in 2025, which was set aside."},
                "what_looks_true": "y looks as if it follows x over the 2024 rows.", "how_it_was_found": "One look at the rows.",
                "evidence": ["LOOK-001"], "choices_that_would_change_it": [], "choices_that_would_not": [], "pitfalls": ["one year only"],
                "proposed_plan": {"question": "Over 2025, does y follow x within five percent?", "quantity_estimated": "the ratio of y to x",
                                  "difference_that_matters": "five percent, proposed", "rule_sketch": "supported if the interval lies inside the band"}}, sort_keys=False))
            ex.cmd_lead(x, XA(by="agent:analysis-x", file=str(tmp / "lead-X1.yaml")))
            (tmp / "review-X1.md").write_text("# Review (exploring)\n\nChecked the log and the look. No holes found in what it claims.\n")
            lead_sha = sf.sha_file(x.d / "lead.json")
            ex.cmd_review(x, XA(by="agent:review-x", verdict="no-holes-found", file=str(tmp / "review-X1.md"), read_lead=lead_sha))
            words = "Yes, that is worth a proper test on next year's data."
            ask = lambda **kw: XA(**{"by": "agent:coordinating-x", "answer": "worth-confirming", "in_words": words, "read_lead": lead_sha, **kw})  # noqa: E731
            ok("a so-what request for a lead the person did not read, with no words of theirs, or with an answer it does not take, is refused, and "
               "nothing is written", "--read-lead" in sf._refusal(ex.cmd_request_so_what, x, ask(read_lead="0" * 64))
               and "--in-words" in sf._refusal(ex.cmd_request_so_what, x, ask(in_words="yes"))
               and "direction" in sf._refusal(ex.cmd_request_so_what, x, ask(answer="try-instead"))
               and not (x.d / "so-what-request").exists(), X)
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed):
                ex.cmd_request_so_what(x, ask())
            ev_x = x.events()
            evidence = (x.d / "so-what-request" / "EVIDENCE.md").read_text()
            ok("request-so-what writes the request, records nothing as decided, and leaves the lead waiting on the person's merge",
               (x.d / "so-what-request" / "manifest.json").is_file() and ev_x[-1]["kind"] == "so-what.requested"
               and ex.so_what_now(ev_x) is None and ex.stage_of(x)["so_what_request"] == "so-what-request/EVIDENCE.md", X)
            ok("its evidence summary puts the answer and the person's words first, then the lead, the review, how many things were tried and what "
               "each answer leads to, below the layered top, which shows the answer and the words too",
               (lambda d: d.index("`worth-confirming`") < d.index(words) < d.index("## The lead") < d.index("## The review")
                < d.index("## What each answer leads to"))(evidence[evidence.index("\n# The details"):])
               and words in sf.common.five_minutes(evidence) and not sf.common.top_problems(evidence)
               and "1 looks were run and logged" in evidence and "No holes found in what it claims" in evidence, X)
            ok("it prints the agent's route with paths from the top of the repository, never a path of this machine",
               "git switch -c agent/so-what-X1" in printed.getvalue() and "git add -- explorations/X1" in printed.getvalue()
               and "Request-Body: explorations/X1/so-what-request/EVIDENCE.md" in printed.getvalue() and str(tmp) not in printed.getvalue(), X)
            g("add", "-A"), g("commit", "-q", "-m", "So what: X1")
            x_head = sha()
            by_app = lambda **more: {**event(HEAD_SHA=x_head, BASE_SHA=x_base, HEAD_REF="agent/so-what-X1", **more),  # noqa: E731
                                     }
            x_event = by_app()
            x_event["pull_request"] = {**x_event["pull_request"], "user": {"login": "example-agent[bot]", "type": "Bot"}}
            x_ok = check.verify(repo, x_event, fixture("reviews.approved.json", APPROVED_SHA=x_head), tools, factory)
            ok("a so-what request the App's bot authored and a person approved passes the required check, and the comment shows its evidence",
               x_ok[0] == 0 and "## The so-what of `explorations/X1`: every check passed" in said(x_ok) and words in said(x_ok), V)
            ok("unapproved, it waits like any request", check.verify(repo, x_event, fixture("reviews.none.json"), tools, factory)[0] == 3, V)
            told_here = check.verify(repo, x_event, fixture("reviews.approved.json", APPROVED_SHA=x_head), tools, ROOT / "factory")
            ok("where the definition takes the so what as the person's word to the agent (the shipped one), a so-what request fails the "
               "check, approved or not: nothing merges as a so what there", told_here[0] == 1 and "its route is told-the-agent" in said(told_here), V)
            (x.d / "so-what-request" / "EVIDENCE.md").write_text(evidence.replace(words, "Yes, confirm it."))
            g("add", "-A"), g("commit", "-q", "-m", "the words changed after the request was written")
            edited = check.verify(repo, {**x_event, "pull_request": {**x_event["pull_request"], "head": {"ref": "agent/so-what-X1", "sha": sha()}}},
                                  fixture("reviews.approved.json", APPROVED_SHA=sha()), tools, factory)
            ok("a so-what request whose evidence summary was edited after it was written fails the check", edited[0] == 1
               and "edited after the request was written" in said(edited), V)
            g("reset", "-q", "--hard", x_head)
            g("checkout", "-q", "main")
            g("merge", "-q", "--no-ff", "-m", "Merge the so-what request", "agent/so-what-X1")
            x_merge = sha()
            x_pull = fixture("pull.auto-merged.json", HEAD_SHA=x_head, BASE_SHA=x_base, HEAD_REF="agent/so-what-X1", BASE_REF="main", MERGE_SHA=x_merge)
            x_done = record(repo, x_pull, fixture("reviews.approved.json", APPROVED_SHA=x_head), x_merge, tools, factory)
            got = ex.so_what_now(x.events())
            ok("after the merge the job records the person's so what in the exploration's log under the platform's name, with their words, "
               "standing `merge found, people not verified`", x_done == 0 and got is not None and got["actor"] == "platform:github"
               and got["data"]["route"] == "pull-request" and got["data"]["in_words"] == words and got["data"]["merge"]["commit"] == x_merge
               and got["data"]["merge"]["people"]["approved"] == ["octo-steward"] and ex.so_what_standing(x.events(), got) == sf.MERGE_FOUND, R)
            ok("auto-merge: a pull request GitHub merged after the person's approval, which names the App as who merged, is recorded on "
               "that approval, with who merged as the platform says", got["data"]["merge"]["people"]["merged_by"] == "octo-agent[bot]"
               and got["data"]["merge"]["people"]["merged_by_type"] == "Bot" and got["data"]["merge"]["people"]["author"] == "octo-agent[bot]", R)
            x.add("platform:github", "so-what.verification", {"of": {"seq": got["seq"], "hash": got["hash"]}, "result": sf.VERIFIED, "problems": [],
                                                             "told": {}, "asked": [], "stand_in_for_the_platform": False, "note": "written by hand"})
            ok("A4-04: a verification appended to the log by hand moves nothing: the so what stays `merge found, people not verified`",
               ex.so_what_standing(x.events(), got, ex.so_what_ask_now(x, got)) == sf.MERGE_FOUND and "not re-checked now" in ex.so_what_in_words(
                   x.events(), got, ex.so_what_ask_now(x, got)), R)
            ok("a so what recorded from a merge and not confirmed by the platform holds the exploration's hand-over back",
               (sf._refusal(ex.cmd_end, x, XA(by="agent:analysis-x", outcome="lead", summary="worth a test, the person said")) == "")
               and "did not confirm when asked now" in sf._refusal(ex.cmd_hand_over, x, XA(by="agent:coordinating-x", study_id="STUDY-X1")), R)
            ok("the same merge is not recorded twice: a so what already stands on the lead",
               record(repo, x_pull, fixture("reviews.approved.json", APPROVED_SHA=x_head), x_merge, tools, factory) == 1, R)
            sf.PLATFORM_CALL = sf._stand_in_platform(x, "so-what", x_merge, x_head, number=9)
            ex.cmd_verify_so_what(x, XA(by="platform:github"))
            ok("asked as the lock is, the platform confirms the merge, and the so what stands verified on that answer alone",
               ex.so_what_standing(x.events(), got, ex.so_what_ask_now(x, got)) == sf.VERIFIED
               and ex.last(x.events(), "so-what.verification")["data"]["result"] == sf.VERIFIED
               and any(q["endpoint"].endswith("/pulls/9") for q in ex.last(x.events(), "so-what.verification")["data"]["asked"]), R)

            factory = sf.FACTORY = saved_factory
            # ---- a void, the same way: a fetch that failed and left nothing, written up by an agent, approved and merged by a person
            VD = "the void request"
            sf.PLATFORM_CALL = sf._dead_platform
            g("checkout", "-q", "-b", "lock/S2", "main")
            s2 = sf._fresh(repo / "studies", "S2", start=A(id="STUDY-S2", question=sf.PLAN["question"], by="agent:coordinating"))
            sf.cmd_test(s2, A(what="known-answers", by="agent:analysis"))
            sf.cmd_test(s2, A(what="working-data", by="agent:analysis"))
            sf.cmd_request_lock(s2, A(by="agent:coordinating"))
            g("add", "-A"), g("commit", "-q", "-m", "lock request S2")
            l2_head = sha()
            g("checkout", "-q", "main"), g("merge", "-q", "--no-ff", "-m", "Merge the lock request S2", "lock/S2")
            l2_merge = sha()
            record(repo, fixture("pull.merged.json", HEAD_SHA=l2_head, BASE_SHA=base, HEAD_REF="lock/S2", BASE_REF="main", MERGE_SHA=l2_merge),
                   fixture("reviews.approved.json", APPROVED_SHA=l2_head), l2_merge, tools, factory)
            g("add", "-A"), g("commit", "-q", "-m", "Record the lock S2")
            lock_said = sf._stand_in_platform(s2, "lock", l2_merge, l2_head, number=11)
            sf.PLATFORM_CALL = lock_said
            (s2.d / "fetch-is-down").write_text("")
            sf._refusal(sf.cmd_open_held_out, s2, A(test="held-out", by="agent:coordinating"))
            (s2.d / "fetch-is-down").unlink()
            ok("a typed void in a study whose lock was a pull request is refused unless it says practice, and nothing is voided",
               "request-void" in sf._refusal(sf.cmd_void_unread, s2, A(test="held-out", by="human:throwaway-placeholder", evidence=sf.URL,
                                                                       reason="the provider was down", local_practice=False))
               and not s2.last("opening.voided"), VD)
            ok("a void request without the agent's recommendation is refused, and nothing is written",
               "--recommend" in sf._refusal(sf.cmd_request_void, s2, A(test="held-out", by="agent:coordinating", reason="the provider was down",
                                                                        recommend=None)) and not (s2.d / "void-request").exists(), VD)
            g("checkout", "-q", "-b", "agent/void-S2")
            sf.cmd_request_void(s2, A(test="held-out", by="agent:coordinating", reason="the provider was down, exit 7",
                                      asked=["Did the provider say it was down?=Yes, their status page did."]))
            v_text = (s2.d / "void-request" / "EVIDENCE.md").read_text()
            ok("request-void writes a void request with the layered top, readable in thirty seconds, and the person's answer under what they told the agent; "
               "nothing is voided", not s2.last("opening.voided") and not sf.common.top_problems(v_text)
               and "*Did the provider say it was down?* Yes, their status page did." in v_text and "Whether to void opening 1 of held-out" in v_text, VD)
            g("add", "-A"), g("commit", "-q", "-m", "Void request S2")
            v_head = sha()
            v_event = fixture("pull_request.opened.json", HEAD_SHA=v_head, BASE_SHA=l2_merge, HEAD_REF="agent/void-S2", BASE_REF="main")
            v_check = check.verify(repo, v_event, fixture("reviews.approved.json", APPROVED_SHA=v_head), tools, factory)
            ok("the void request passes the required check like any request, and the comment shows its thirty-second part outside the details",
               v_check[0] == 0 and "## The void of `studies/S2`: every check passed" in said(v_check)
               and said(v_check).index("## What you are deciding") < said(v_check).index("<details>"), V)
            g("checkout", "-q", "main"), g("merge", "-q", "--no-ff", "-m", "Merge the void request", "agent/void-S2")
            v_merge = sha()
            v_done = record(repo, fixture("pull.merged.json", HEAD_SHA=v_head, BASE_SHA=l2_merge, HEAD_REF="agent/void-S2", BASE_REF="main",
                                          MERGE_SHA=v_merge), fixture("reviews.approved.json", APPROVED_SHA=v_head), v_merge, tools, factory)
            vd = s2.last("opening.voided")
            ok("after the merge the job records the void under the platform's name, standing `merge found, people not verified`",
               v_done == 0 and vd is not None and vd["actor"] == "platform:github" and vd["data"]["route"] == "pull-request"
               and vd["data"]["merge"]["commit"] == v_merge and sf.standing_of(s2.events(), vd) == sf.MERGE_FOUND, VD)
            g("add", "-A"), g("commit", "-q", "-m", "Record the void S2")
            ok("a new opening waits until the platform confirms the void: one it does not confirm is refused, and nothing is used up",
               "voided by a pull request whose people the platform did not confirm" in sf._refusal(sf.cmd_open_held_out, s2, A(test="held-out", by="agent:coordinating"))
               and len([e for e in s2.events() if e["kind"] == "opening.started"]) == 1, VD)
            sf.PLATFORM_CALL = sf._either(lock_said, sf._stand_in_platform(s2, "void", v_merge, v_head, number=12))
            sf.cmd_verify_acts(s2, A(by="platform:github", factory=str(factory)))
            g("add", "-A"), g("commit", "-q", "-m", "Record the verification of the void")
            s2.opening_by_the_workflow = False
            sf.cmd_open_held_out(s2, A(test="held-out", by="platform:github", local_practice=False, people_not_verified=None))
            ok("confirmed, the void lets the opening be tried once more, here by the opening workflow under the platform's name",
               sf.acts_report(s2).get("lock", {}).get("standing") == sf.VERIFIED and len([e for e in s2.events() if e["kind"] == "opening.started"]) == 2
               and s2.last("opening.finished")["actor"] == "platform:github" and s2.last("opening.finished")["data"]["exit"] == 0, VD)
            rep = "\n".join(sf.opening_report(s2, "held-out"))
            ok("the opening report tells the person what came out, in the layered shape, readable in thirty seconds",
               rep.startswith("# What came out: STUDY-TEST, opening 2 of held-out") and not sf.common.top_problems(rep) and "What the opening workflow recommends" in rep, VD)

            # ---- a knowledge acceptance, the same way: drafts in the queue, the agent's request, the steward's merge
            KA = "the knowledge acceptance"
            factory = sf.FACTORY = pr_factory  # the acceptance as a pull request, as for the so what above
            kn = _load("knowledge", ROOT / "tools" / "knowledge.py")
            g("checkout", "-q", "-b", "agent/acceptance-queue", "main")
            queue, wiki = repo / "knowledge-queue", repo / "openwiki"
            (queue / "gotchas").mkdir(parents=True), wiki.mkdir()
            (wiki / "index.md").write_text('---\nokf_version: "0.2"\n---\n\n# the wiki\n')
            draft = {"type": "dataset-gotcha", "title": "Passes flagged degraded sit at low stage", "description": "seen while exploring one year",
                     "tags": ["reach_q", "low-stage"], "generated": {"by": "claude-code/test", "at": "2026-11-25T00:00:00Z"}, "status": "draft",
                     "seen_while": "exploring", "drafted_from": {"exploration": "X1", "notes": ["NOTE-001"]},
                     "sources": [{"id": "look", "resource": "https://example.invalid/receipts/LOOK-001.json", "title": "the look"}]}
            (queue / "gotchas" / "degraded.md").write_text("---\n" + yaml.safe_dump(draft, sort_keys=False) + "---\n\nSeen while exploring.[^look]\n\n"
                                                         "**Who did what.** Explored by agent:analysis-x; reviewed by agent:review-x.\n\n[^look]: the look\n")
            ka = lambda **kw: argparse.Namespace(**{"queue": str(queue), "wiki": str(wiki), "by": "agent:coordinating", "model": "selftest-model",  # noqa: E731
                                                     "page": ["gotchas/degraded.md"], "recommend": "merge", "why": "It passes the queue's rules and cites its look.",
                                                     "asked": None, **kw})
            ok("an acceptance request without the agent's recommendation is refused", "--recommend" in _refused(kn.cmd_request_acceptance, ka(recommend="maybe"))
               and not (queue / "acceptance-request").exists(), KA)
            kn.cmd_request_acceptance(ka())
            k_text = (queue / "acceptance-request" / "EVIDENCE.md").read_text()
            ok("request-acceptance writes the layered top, readable in thirty seconds, and nothing enters the wiki",
               not (wiki / "gotchas").exists() and not sf.common.top_problems(k_text) and "Passes flagged degraded sit at low stage" in sf.common.thirty_seconds(k_text), KA)
            g("add", "-A"), g("commit", "-q", "-m", "Knowledge acceptance")
            k_head = sha()
            k_event = fixture("pull_request.opened.json", HEAD_SHA=k_head, BASE_SHA=sha("main"), HEAD_REF="agent/acceptance-queue", BASE_REF="main")
            k_check = check.verify(repo, k_event, fixture("reviews.approved.json", APPROVED_SHA=k_head), tools, factory)
            ok("the acceptance request passes the required check", k_check[0] == 0 and "## The acceptance of `knowledge-queue`: every check passed" in said(k_check), V)
            k_base = sha("main")
            g("checkout", "-q", "main"), g("merge", "-q", "--no-ff", "-m", "Merge the acceptance", "agent/acceptance-queue")
            k_merge = sha()
            k_done = record(repo, fixture("pull.merged.json", HEAD_SHA=k_head, BASE_SHA=k_base, HEAD_REF="agent/acceptance-queue", BASE_REF="main",
                                          MERGE_SHA=k_merge), fixture("reviews.approved.json", APPROVED_SHA=k_head), k_merge, tools, factory)
            page = wiki / "gotchas" / "degraded.md"
            ok("after the merge the job moves the page into the wiki with the platform's event, standing `merge found, people not verified`, and not signed",
               k_done == 0 and page.is_file() and not (queue / "gotchas" / "degraded.md").exists()
               and kn.signed_by(*kn.front_matter(page)) == (False, []) and kn.front_matter(page)[0]["verified"][0]["standing"] == sf.MERGE_FOUND, KA)
            g("add", "-A"), g("commit", "-q", "-m", "Record the acceptance")
            q = kn.Queue(queue)
            sf.PLATFORM_CALL = sf._stand_in_platform(q, "acceptance", k_merge, k_head, number=13)
            kn.cmd_verify_acceptance(argparse.Namespace(queue=str(queue), wiki=str(wiki), by=None, model=None, report_only=False))
            ok("asked as the signature is, the platform confirms who approved, and the page is signed by that account on its answer alone",
               kn.signed_by(*kn.front_matter(page)) == (True, ["human:example-scientist"]), KA)
        finally:
            sf.Study.default_model = sf.Study.default_route = None
            sf.PLATFORM_CALL = None
            sf.FACTORY = saved_factory
    if only is None:
        results += workflow_checks()
    for name, passed in results:
        print(("PASS  " if passed else "FAIL  ") + name)
    good = bool(results) and all(passed for _n, passed in results)
    print(f"selftest: {'PASS' if good else 'FAIL'} ({sum(p for _n, p in results)} of {len(results)})")
    return 0 if good else 1


def workflow_steps(template: str) -> dict:
    """{step name: (its run text, its env)} of a workflow template beside this file, every job's."""
    import yaml
    spec = yaml.safe_load((HERE / template).read_text())
    return {st.get("name"): (st["run"], st.get("env") or {}) for job in spec["jobs"].values() for st in job["steps"] if st.get("run")}


def run_step(text: str, cwd: Path, env: dict, stubs: str = "") -> tuple:
    """(exit code, what it printed, the job summary, the step's outputs) of one workflow step's text run with bash, as a runner
    runs it, with `stubs` (shell functions standing in for gh or uv) in front: nothing here asks GitHub or runs a tool."""
    import shutil
    runner = Path(tempfile.mkdtemp(prefix="sf-runner-"))
    try:
        full = {"PATH": os.environ.get("PATH", ""), "HOME": str(runner), "RUNNER_TEMP": str(runner), "GITHUB_STEP_SUMMARY": str(runner / "summary.md"),
                "GITHUB_OUTPUT": str(runner / "output.txt"), "GITHUB_REPOSITORY": "example-org/example-studies", **env}
        done = subprocess.run(["bash", "-e", "-c", stubs + "\n" + text], cwd=cwd, env=full, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        read = lambda n: (runner / n).read_text() if (runner / n).is_file() else ""  # noqa: E731
        return done.returncode, done.stdout + done.stderr, read("summary.md"), read("output.txt")
    finally:
        shutil.rmtree(runner, ignore_errors=True)


def workflow_checks() -> list:
    """The workflow templates' own steps, run with bash on a scratch layout as a runner would: the request check on the pull request
    that sets the factory up (G1), the Pages check (G5), the opening and tracking workflows, and the actions every template and the
    repository's own CI use (G2)."""
    import re as _re
    import shutil
    import yaml
    out = []
    W = lambda name, passed: out.append((name, bool(passed)))  # noqa: E731
    with tempfile.TemporaryDirectory() as t:
        work = Path(t)
        head = work / "head"
        g = lambda *w: check.git(head, "-c", "user.name=selftest", "-c", "user.email=s@example.invalid", "-c", "commit.gpgsign=false", *w)  # noqa: E731
        head.mkdir()
        g("init", "-q", "-b", "main")
        (head / "README.md").write_text("an empty study repository\n")
        g("add", "-A"), g("commit", "-q", "-m", "start")
        base = g("rev-parse", "HEAD").stdout.strip()
        (head / "tools").mkdir()
        (head / "tools" / "sf.py").write_text("# the factory, being set up\n")
        g("add", "-A"), g("commit", "-q", "-m", "set the factory up")
        setup = g("rev-parse", "HEAD").stdout.strip()
        (head / "studies" / "S1" / "lock-request").mkdir(parents=True)
        (head / "studies" / "S1" / "lock-request" / "manifest.json").write_text("{}\n")
        g("add", "-A"), g("commit", "-q", "-m", "and a request with it")
        with_request = g("rev-parse", "HEAD").stdout.strip()
        (work / "base").mkdir()
        text, env = workflow_steps("acts.workflow.yml")["Check the request"]
        env = {k: "" for k in env}
        uv = 'uv() { echo "uv $*"; }\n'  # stands in for the tool, which this check does not run
        code, said, summary, outs = run_step(text, work, {**env, "BASE_SHA": base, "HEAD_SHA": setup, "IMAGE_BASE": "https://x.invalid"}, uv)
        W("G1: on the pull request that sets the factory up, whose base has no factory, the request check passes with a plain note "
          "and runs nothing", code == 0 and "rc=0" in outs and "the protected branch has no factory yet, and this pull request carries no request" in summary
          and "uv run" not in said)
        code, said, summary, outs = run_step(text, work, {**env, "BASE_SHA": base, "HEAD_SHA": with_request, "IMAGE_BASE": "https://x.invalid"}, uv)
        W("G1: one that also carries a request fails, saying the protected branch has no factory yet (the step hands the result on, and the "
          "last step of the job fails on it)", code == 0 and "rc=1" in outs
          and "the protected branch has no factory yet: a request is checked with the factory of the protected branch" in summary
          and "studies/S1/lock-request/manifest.json" in summary)
        (work / "base" / "factory" / "harnesses" / "github").mkdir(parents=True)
        (work / "base" / "factory" / "harnesses" / "github" / "verify_request.py").write_text("# the protected branch's check\n")
        code, said, _s, _o = run_step(text, work, {**env, "BASE_SHA": base, "HEAD_SHA": with_request, "IMAGE_BASE": "https://x.invalid"}, uv)
        W("G1: with a factory on the protected branch, the step runs its verify_request.py on the pull request's head",
          code == 0 and "uv run --no-config base/factory/harnesses/github/verify_request.py --repo head --tools base/tools" in said
          and "--check-run-out" in said)
        steps = workflow_steps("acts.workflow.yml")
        post, _e = steps["Post the required check, request-check, in words"]
        gh = 'gh() { { echo "gh $*"; cat "$RUNNER_TEMP/post.json"; echo; } >&2; }\n'
        waiting = json.dumps(check.check_run(3, "the summary"))
        got = {rc: run_step(post, work, {"GH_TOKEN": "x", "RC": rc, "HEAD_SHA": "abc123", "DETAILS": "https://x.invalid/pull/7"},
                            gh + (f"printf '%s' '{waiting}' > \"$RUNNER_TEMP/check-run.json\"\n" if rc == "3" else "")) for rc in ("3", "1", "0")}
        posted = {rc: json.loads(next(ln for ln in g_[1].splitlines() if ln.startswith("{"))) for rc, g_ in got.items() if g_[0] == 0 and "{" in g_[1]}
        W("waiting, not failing: the job posts the check run request-check on the pull request's head, `action_required` and titled "
          "\"Waiting on your approval: nothing is wrong\" before the approval; `failure` when the factory is missing under a request; "
          "`success` when there is nothing to check",
          "gh api --method POST repos/example-org/example-studies/check-runs --input" in got["3"][1]
          and posted.get("3", {}).get("conclusion") == "action_required" and posted["3"]["head_sha"] == "abc123" and posted["3"]["name"] == "request-check"
          and posted["3"]["output"]["title"] == "Waiting on your approval: nothing is wrong" and posted["3"]["details_url"] == "https://x.invalid/pull/7"
          and posted.get("1", {}).get("conclusion") == "failure" and posted.get("0", {}).get("conclusion") == "success"
          and "action_required: Waiting on your approval: nothing is wrong" in got["3"][2])
        last_step, _e = steps["The job fails only when the request does not check out (waiting on an approval is no failure)"]
        W("the job itself passes while it waits on an approval and when the check passes, and fails when the request does not check out",
          [run_step(last_step, work, {"RC": rc})[0] for rc in ("3", "0", "1", "2")] == [0, 0, 1, 1])
        steps = workflow_steps("agent-requests.workflow.yml")
        auto, _e = steps["Turn auto-merge on, with a merge commit, so the person's approval is the one gesture"]
        on_ = run_step(auto, work, {"GH_TOKEN": "x", "BRANCH": "agent/lock-S1"},
                       'gh() { case "$1" in pr) echo PR_NODE_ID;; api) echo "gh $*" >&2;; esac; }')
        off = run_step(auto, work, {"GH_TOKEN": "x", "BRANCH": "agent/lock-S1"},
                       'gh() { case "$1" in pr) echo PR_NODE_ID;; api) echo "auto-merge is not allowed" >&2; return 1;; esac; }')
        W("auto-merge: after opening the pull request the agent's route turns GitHub's auto-merge on for it with a merge commit "
          "(enablePullRequestAutoMerge, mergeMethod MERGE), never merging it itself; where the repository does not allow it, the step "
          "says so and the pull request stays open for a person",
          on_[0] == 0 and "enablePullRequestAutoMerge" in on_[1] and "mergeMethod: MERGE" in on_[1] and "-f id=PR_NODE_ID" in on_[1]
          and "auto-merge is on" in on_[2] and not _re.search(r"^\s*gh pr merge", auto, _re.M)
          and off[0] == 0 and "a person merges it after approving" in off[2])
    for template in ("report.workflow.yml", "hub/hub.workflow.yml"):
        spec = yaml.safe_load((HERE / template).read_text())
        steps = workflow_steps(template)
        name = "Is GitHub Pages on, with the source GitHub Actions?"
        if name not in steps:
            W(f"G5: {template} asks whether Pages is on before it publishes", False)
            continue
        text, env = steps[name]
        answers = {"off": 'gh() { echo "HTTP 404: Not Found" >&2; return 1; }', "legacy": 'gh() { echo legacy; }', "on": 'gh() { echo workflow; }'}
        got = {k: run_step(text, Path(tempfile.gettempdir()), {"GH_TOKEN": "x"}, stub) for k, stub in answers.items()}
        upload = next(st for job in spec["jobs"].values() for st in job["steps"] if str(st.get("uses", "")).startswith("actions/upload-pages-artifact"))
        W(f"G5: {template}: with Pages off the job says to turn on GitHub Pages with the source GitHub Actions and passes, publishing "
          "nothing; with Pages on from a branch it says so too; with the source GitHub Actions it publishes",
          got["off"][0] == 0 and "turn on GitHub Pages with the source GitHub Actions" in got["off"][2] and "on=false" in got["off"][3]
          and got["legacy"][0] == 0 and "with the source legacy" in got["legacy"][2] and "on=false" in got["legacy"][3]
          and got["on"][0] == 0 and "on=true" in got["on"][3] and not got["on"][2]
          and upload.get("if") == "steps.pages.outputs.on == 'true'" and spec["jobs"]["publish"].get("if") == "needs.build.outputs.pages == 'true'")
    # the opening workflow: a new caller of open-held-out, under the platform's name, on a schedule and by hand, never a new opener
    spec = yaml.safe_load((HERE / "opening.workflow.yml").read_text())
    on = spec.get("on") or spec.get(True) or {}
    steps = workflow_steps("opening.workflow.yml")
    loop, loop_env = steps["For each study whose lock is verified and whose fresh data has arrived, open it once"]
    runs = "\n".join(t for t, _e in steps.values())
    W("the opening workflow runs on a schedule and by hand, one job at a time, from a checkout of the protected branch, with the job's own "
      "token, and never passes --people-not-verified or --local-practice",
      "schedule" in on and "workflow_dispatch" in on and spec.get("concurrency", {}).get("cancel-in-progress") is False
      and loop_env.get("GH_TOKEN") == "${{ github.token }}" and "--people-not-verified" not in runs and "--local-practice" not in runs
      and any(st.get("with", {}).get("ref") == "main" for job in spec["jobs"].values() for st in job["steps"]))
    with tempfile.TemporaryDirectory() as t:
        work = Path(t)
        for n in ("READY", "WAITING"):
            (work / "studies" / n).mkdir(parents=True)
            (work / "studies" / n / "study-log.jsonl").write_text("{}\n")
        stub = ('uv() { case "$*" in *opening-ready*READY*) echo "ready to open"; return 0;; *opening-ready*) echo "not ready: waiting"; return 2;; '
                '*open-held-out*) echo "uv $*"; echo opened > studies/READY/receipt.json;; *) echo "uv $*";; esac; }\n'
                'git() { case "$1" in diff) [ -f studies/READY/receipt.json ] && return 1 || return 0;; *) echo "git $*";; esac; }')
        code, said, summary, _o = run_step(loop, work, {"GH_TOKEN": "x", "GITHUB_ENV": str(work / "env.txt")}, stub)
        W("the opening workflow opens only the study opening-ready calls ready, under the platform's name, commits and pushes it to the "
          "protected branch, and hands the next step the studies it opened",
          code == 0 and "open-held-out --study studies/READY --by platform:github" in said and "studies/WAITING --by" not in said
          and "git push -q origin HEAD:main" in said and "not ready: waiting" in summary
          and (work / "env.txt").read_text().strip() == "opened= studies/READY")
    report, _e = steps["Tell the person what came out, in an issue, in the layered shape"]
    W("it tells the person what came out in an issue whose body is opening-report's layered shape", "opening-report --study" in report
      and "gh issue create" in report and "--body-file" in report)
    # the tracking workflow: the labels from .github/labels.yml, the stage labels by waiting.py's plan, the Project only with a token
    steps = workflow_steps("tracking.workflow.yml")
    text, _e = steps["The labels, made from .github/labels.yml or brought level"]
    with tempfile.TemporaryDirectory() as t:
        work = Path(t)
        (work / ".github").mkdir()
        shutil.copyfile(ROOT / ".github" / "labels.yml", work / ".github" / "labels.yml")
        code, said, _s, _o = run_step(text, work, {"GH_TOKEN": "x"}, 'gh() { echo "gh $*"; }')
        names = [x["name"] for x in yaml.safe_load((ROOT / ".github" / "labels.yml").read_text())]
        W("the tracking workflow makes every label .github/labels.yml lists, with its colour and description, by `gh label create --force`",
          code == 0 and said.count("gh label create") == len(names) and "gh label create stage: so what" in said and "--force" in said)
        text, _e = steps["Each tracking issue's stage label, in step with its study or exploration"]
        plan = '[{"number": 14, "path": "explorations/X1", "add": ["stage: so what"], "remove": ["stage: lock"], "waiting": true, "stage": "so-what"}]'
        code, said, summary, _o = run_step(text, work, {"GH_TOKEN": "x"}, f"uv() {{ echo '{plan}'; }}\ngh() {{ echo \"gh $*\" >&2; }}")
        W("it puts on each tracking issue the stage label of waiting.py's plan and takes the other stage labels off",
          code == 0 and "gh issue edit 14 --repo example-org/example-studies --add-label stage: so what" in said
          and "gh issue edit 14 --repo example-org/example-studies --remove-label stage: lock" in said)
        text, env = steps["The Project's Stage and Waiting fields, where a token allows"]
        code, said, summary, _o = run_step(text, work, {"GH_TOKEN": "", "PROJECT": ""}, 'gh() { echo "gh $*"; }')
        W("without a token that may write a Project it says so plainly and changes nothing", code == 0 and "the job's own token cannot write a Project" in summary
          and "gh project" not in said)
    want = {"actions/checkout": 5, "astral-sh/setup-uv": 7, "actions/create-github-app-token": 2}
    files = sorted(HERE.rglob("*.workflow.yml")) + sorted((ROOT / ".github" / "workflows").glob("*.yml"))
    old = [f"{f.relative_to(ROOT)}: {m.group(0)}" for f in files for m in _re.finditer(r"uses:\s*([\w.-]+/[\w.-]+)@v(\d+)", f.read_text())
           if m.group(1) in want and int(m.group(2)) < want[m.group(1)]]
    W("G2: every workflow template and the repository's own CI use actions/checkout@v5, astral-sh/setup-uv@v7 and "
      "actions/create-github-app-token@v2 or later, which run on Node 24" + (f" (older: {', '.join(old[:4])})" if old else ""),
      not old and any("create-github-app-token@v2" in f.read_text() for f in files))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    ap.add_argument("--repo")
    ap.add_argument("--pull")
    ap.add_argument("--reviews")
    ap.add_argument("--commit")
    ap.add_argument("--which-pull", dest="which_pull", default=None)
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--tools", default=None)
    ap.add_argument("--factory", default=None)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    try:
        if a.which_pull:
            print(which_pull(json.loads(Path(a.which_pull).read_text()), str(a.commit)))
            return 0
        if not (a.repo and a.pull and a.reviews and a.commit):
            ap.error("--repo, --pull, --reviews and --commit are required")
        repo = Path(a.repo).resolve()
        tools = Path(a.tools).resolve() if a.tools else repo / "tools"
        factory = Path(a.factory).resolve() if a.factory else tools.parent / "factory"
        return record(repo, json.loads(Path(a.pull).read_text()), json.loads(Path(a.reviews).read_text()), a.commit, tools, factory, a.verify)
    except (OSError, ValueError) as e:
        print(f"record_act: a file could not be read ({e})", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
