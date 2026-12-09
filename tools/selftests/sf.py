# The self-test of tools/sf.py, moved out of it unchanged. Not a tool and not a module of its own: `sf.py
# selftest` (or the first use of one of the names below by another tool's self-test or an example) runs this file from
# its source text in sf.py's own globals, so every name here is the tool's, as it was when this stood in the file.

# ---- selftest: the happy path and the attacks ---------------------------
TOY = '''import hashlib, json, os, sys
from pathlib import Path
if "--figure" in sys.argv:  # a step that draws a picture for the people at the registration or the sign-off to look at
    at = sys.argv.index("--figure")
    Path(sys.argv[at + 1]).parent.mkdir(parents=True, exist_ok=True)
    Path(sys.argv[at + 1]).write_text("<svg xmlns='http://www.w3.org/2000/svg'><text>" + sys.argv[1] + "</text></svg>")
    del sys.argv[at:at + 2]
mode, out = sys.argv[1], sys.argv[2]
here = Path(__file__).resolve().parent
if mode == "simulation-study":
    import yaml
    rule = yaml.safe_load((here / "analysis-plan.yaml").read_text())["rules"][0]
    tested = TESTED or {"supported_if": rule["supported_if"], "refuted_if": rule["refuted_if"]}
    json.dump({"rules": {"r": {"power_to_refute_when_false": POWER, "false_confirm_when_false": 0.0,
                               "false_confirm_at_edge_max": 0.04, "false_refute_at_edge_max": 0.04,
                               "coverage_when_true": 0.93, "tested_rule": tested,
                               "computed_over": ["kind", "edge-low", "edge-high", "far"]}}}, open(out, "w"))
elif mode == "fetch":
    if (here / "fetch-is-down").exists():
        sys.exit(7)
    json.dump({"value": 1.02}, open(out, "w"))
elif mode == "fetch-release":  # the months of a release as the provider gives them; release-rows.json says which
    json.dump({"value": 1.02, "rows": json.load(open(here / "release-rows.json"))}, open(out, "w"))
elif mode == "fetch-elsewhere":  # exits 0 and writes a file name the plan does not expect
    json.dump({"value": 1.02}, open(os.path.join(out, "held-out-y1.json"), "w"))
elif mode == "fetch-fails-after-writing":
    json.dump({"value": 1.02}, open(os.path.join(out, "partial.json"), "w"))
    sys.exit(7)
elif mode == "fetch-with-token":  # a provider that wants a token
    if not os.environ.get("EARTHDATA_TOKEN"):
        sys.exit(7)
    json.dump({"value": 1.02}, open(out, "w"))
elif mode == "silent":  # exits 0 and writes nothing at all
    pass
elif mode == "environment":  # what a command the tool runs can see
    token = os.environ.get("EARTHDATA_TOKEN")
    json.dump({"gain": {"estimate": 1.0, "ci_low": 0.96, "ci_high": 1.04},
               "seen": sorted(k for k in os.environ if k.startswith(("PYTHON", "SF_"))),
               "names": sorted(os.environ), "token_sha": hashlib.sha256(token.encode()).hexdigest() if token else None,
               "data": {"sha256": hashlib.sha256(open(sys.argv[3], "rb").read()).hexdigest()} if len(sys.argv) > 3 else None},
              open(out, "w"))
elif mode == "scribble":  # writes a file its command names and the plan does not declare
    json.dump({"note": "left behind"}, open(sys.argv[3], "w"))
    json.dump({"gain": {"estimate": 1.0, "ci_low": 0.96, "ci_high": 1.04}}, open(out, "w"))
elif mode == "blind":  # a method that looks for the answer in what it was given
    text = open(sys.argv[3]).read()
    json.dump({"gain": {"estimate": 1.0, "ci_low": 0.99, "ci_high": 1.01}, "answer_seen": "put_in" in text or '"gain"' in text,
               "data": {"sha256": hashlib.sha256(text.encode()).hexdigest()}}, open(out, "w"))
elif mode == "decline":
    json.dump({"refused": "too few pairs", "data": {"sha256": hashlib.sha256(open(sys.argv[3], "rb").read()).hexdigest()}}, open(out, "w"))
else:
    src = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {"value": 1.0}
    read = {"sha256": hashlib.sha256(open(sys.argv[3], "rb").read()).hexdigest()} if len(sys.argv) > 3 and mode != "deaf" else None
    json.dump({"gain": {"estimate": src["value"], "ci_low": src["value"] - 0.04, "ci_high": src["value"] + 0.04}, "data": read}, open(out, "w"))
'''
PLAN = {
    "study": "STUDY-TEST", "question": "Is the gain within ten percent of one?",
    "quantity_estimated": "gain", "independence": "synthetic", "overturn": "an interval outside the band",
    "limitations": ["toy"], "unblindings_allowed": 1, "code": ["{study}/toy.py"],
    "model_may_already_know": "the record is public, so the model may already know roughly how it behaves from training",
    "headline": {"estimate": "gain.estimate", "interval": {"low": "gain.ci_low", "high": "gain.ci_high", "level": 0.95}, "units": "times the reference"},
    "data": {"working": "toy", "held_out": {"window": {"start": "2031-01-01", "end": "2031-12-31"},
                                            "withheld_values": ["value"], "path": "data/held-out.json"}},
    "tests": {"simulation-study": {"command": ["{python}", "{study}/toy.py", "simulation-study", "{study}/output-records/simulation-study.json"],
                                "output_record": "output-records/simulation-study.json"},
              "working-data": {"command": ["{python}", "{study}/toy.py", "working-data", "{study}/output-records/working-data.json"],
                               "output_record": "output-records/working-data.json"},
              "held-out": {"fetch": ["{python}", "{study}/toy.py", "fetch", "{study}/data/held-out.json"],
                           "command": ["{python}", "{study}/toy.py", "held-out", "{study}/output-records/held-out.json",
                                       "{study}/data/held-out.json"],
                           "output_record": "output-records/held-out.json"}},
    "rules": [{"id": "r", "role": "primary",
               "supported_if": [{"field": "gain.ci_low", "op": ">=", "value": 0.9}, {"field": "gain.ci_high", "op": "<=", "value": 1.1}],
               "refuted_if": [[{"field": "gain.ci_high", "op": "<", "value": 0.9}], [{"field": "gain.ci_low", "op": ">", "value": 1.1}]],
               "power_evidence": {"path": "rules.r", "require": [{"field": "power_to_refute_when_false", "op": ">=", "value": 0.8},
                                                                    {"field": "false_confirm_when_false", "op": "<=", "value": 0.05},
                                                                    {"field": "false_confirm_at_edge_max", "op": "<=", "value": 0.05},
                                                                    {"field": "false_refute_at_edge_max", "op": "<=", "value": 0.05},
                                                                    {"field": "coverage_when_true", "op": ">=", "value": 0.9}]}}],
}
URL = "https://example.invalid/review/1"
HS = "The estimate is 1.02 times the reference (95 percent interval 0.98 to 1.06)."  # a finding's first sentence: the estimate and its interval in the plan's units (factory version 0.46.0)


class A:  # a tiny argparse stand-in for the selftest
    def __init__(self, **k):
        # every request carries the agent's recommendation (`--recommend`, `--why`); a check that wants none passes recommend=None
        self.__dict__.update({"recommend": "merge", "why": "the tests passed on exactly this plan and code", "asked": None, **k})


def _in_library(study: Study, works: list) -> list:
    """Each work added to the study's library through the tool, its DOI not asked (factory version 0.53.0); the plan's `published`
    items naming them returned, in order."""
    out = []
    for w in works:
        library_add(A(what_to_add=w["doi"], study=str(study.d), by="agent:analyst", role=w.get("role", "method"), title=w["title"],
                      authors=w["authors"], year=w["year"], where=w.get("where"), no_lookup=True, passage=w.get("passage"),
                      passage_at=w.get("passage_at")))
        out.append({"library": Library.of_study(study.d).find(w["doi"])["id"], "says": w["says"]})
    return out


def _fresh(tmp: Path, name: str, power: float = 0.9, tested: str = "None", plan: dict | None = None, start: A | None = None) -> Study:
    study = Study(tmp / name)
    cmd_start(study, start or A(id="STUDY-TEST", question=PLAN["question"], by="human:tester"))
    (study.d / "toy.py").write_text(TOY.replace("POWER", str(power)).replace("TESTED", tested))
    plan = json.loads(json.dumps(plan or PLAN))
    if isinstance(plan.get("data"), dict) and isinstance(plan["data"].get("held_out"), dict):
        plan["data"]["held_out"].setdefault("pair", name)  # each toy study has its own subject unless a test shares one
    study.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
    return study


def _fresh_tested(tmp: Path, name: str) -> Study:
    study = _fresh(tmp, name)
    cmd_test(study, A(what="simulation-study", by="agent:b"))
    cmd_test(study, A(what="working-data", by="agent:b"))
    return study


def _to_registration(study: Study, by: str = "human:tester") -> None:
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    cmd_test(study, A(what="working-data", by="agent:analyst"))
    cmd_registration(study, A(by=by, evidence=URL))


def _posted(study: Study) -> list:
    """What a responsible scientist would have posted on the tracking issue: the log fingerprint at the registration and after each unblinding."""
    return [f"{e['seq']}:{e['hash']}" for e in study.events() if e["kind"] in ("registration.recorded", "unblinding.finished")]


def _dead_platform(api: str, path: str, token: str) -> dict:
    """What stands in for the platform through the self-tests unless a check puts recorded answers there: no answer.
    No self-test asks a platform, whatever token the environment holds."""
    return {"status": 0, "error": "a self-test asks no platform"}


def _stand_in_platform(study: Study, act: str, merge: str, head: str, number: int = 7, case: str | None = None, change: dict | None = None):
    """A stand-in for the platform, for one act of a study in a throwaway repository: the harness's recorded answers
    (factory/harnesses/github/fixtures/verify.answers.json), filled in with that repository's own commits and the
    request's own files, optionally with one of its hostile cases laid over them."""
    mod, _block = act_harness(FACTORY, act)
    _problems, found = merge_problems(study, {"commit": merge, "branch": "main"}, f"{act}-request", ["merge", "squash"])
    fill = {"REPOSITORY": "example-org/example-studies", "BRANCH": "main", "MERGE_SHA": merge, "FIRST_PARENT": found["parents"][0],
            "SECOND_PARENT": found["parents"][1] if len(found["parents"]) > 1 else "f" * 40, "HEAD_SHA": head, "OLDER_SHA": "d" * 40,
            "MANIFEST_PATH": found["files"]["manifest"]["path"], "EVIDENCE_PATH": found["files"]["evidence"]["path"],
            "MANIFEST_BLOB": found["files"]["manifest"]["blob"], "EVIDENCE_BLOB": found["files"]["evidence"]["blob"]}
    return mod.recorded(fill, case, number=number, change=change)


def _either(*calls):
    """Several stand-ins as one: the first that knows the question answers it."""
    def call(api: str, path: str, token: str) -> dict:
        got = {"status": 404, "body": None}
        for c in calls:
            got = c(api, path, token)
            if got.get("status") != 404:
                return got
        return got
    return call


def _rewritten(study: Study) -> str:
    """The study log rewritten from its second event on, with every checksum made right again: what N13 does."""
    out, prev = [], "genesis"
    for i, e in enumerate(study.events()):
        body = {k: e[k] for k in ("seq", "at", "actor", "kind", "data")}
        if i == 1:
            body["data"] = {**body["data"], "rewritten": True}
        if "model" in e:
            body["model"] = e["model"]
        if "cost" in e:
            body["cost"] = e["cost"]
        prev_hash = prev
        prev = study._digest(prev, body)
        out.append({**body, "prev": prev_hash, "hash": prev})
    return "".join(json.dumps(e, sort_keys=True) + "\n" for e in out)


def _refuses(fn, *args) -> bool:
    try:
        fn(*args)
    except Refused:
        return True
    return False


def _refusal(fn, *args) -> str:
    """The words of a refusal, or nothing when the call went through."""
    try:
        fn(*args)
    except Refused as r:
        return str(r)
    return ""


def local_factory(tmp: Path) -> Path:
    """A copy of the factory in local mode (`harness: local`, the acts `route: local`), its change recorded, as a scientist who
    works alone would set it (factory/harnesses/local/README.md)."""
    lf = tmp / "local-package" / "factory"
    shutil.copytree(FACTORY, lf, ignore=shutil.ignore_patterns("__pycache__"))
    (tmp / "local-package" / "tools").symlink_to(TOOL.parent)  # the copy's harness scripts start from the tools beside it
    text = (lf / "factory.yaml").read_text()
    plat = text.index("\n  platform:\n")
    end = text.index("\n  acts_by_people:\n")
    text = text[:plat] + "\n  platform:\n    harness: local\n" + text[end:]
    text = text.replace("route: pull-request", "route: local").replace("unblinding_needs: approved-and-checked", "unblinding_needs: approved-on-this-machine")
    text = re.sub(r"(?m)^version: (\S+)", r"version: \1+local-selftest", text, count=1)  # changed acts take a new version
    (lf / "factory.yaml").write_text(text)
    spec = yaml.safe_load(text)
    with (lf / "change-log.jsonl").open("a") as f:
        f.write(json.dumps({"change": "local mode, for a self-test", "predicted": "the acts are made on this machine",
                            "context": {"acts_sha256": definition_tool().acts_sha256(spec), "definition_version": spec["version"]}}) + "\n")
    return lf


def _selftest_local(tmp: Path, check) -> None:
    """Local mode: the acts made on this machine, by a process that can write the ledger, which the agent's sandbox cannot."""
    import contextlib
    import io
    lf = local_factory(tmp)
    ws = tmp / "ws"
    (ws / "studies").mkdir(parents=True)
    saved = Study.default_route
    Study.default_route = None  # the real routes: nothing here is practice unless it says so
    try:
        study = _fresh(ws / "studies", "LOCAL-1")
        cmd_test(study, A(what="simulation-study", by="agent:analyst"))
        cmd_test(study, A(what="working-data", by="agent:analyst"))
        cmd_request_registration(study, A(by="agent:coordinating", factory=str(lf)))
        person = "human:throwaway-placeholder"
        ledger = ws / "acts" / "ledger.jsonl"
        check("local mode: the registration is refused under an agent's name and without `--local` (typed, it is practice), and nothing is written",
              "a person's act" in _refusal(cmd_registration, study, A(by="agent:coordinating", local=True, factory=str(lf)))
              and "--local" in _refusal(cmd_registration, study, A(by=person, evidence=URL, factory=str(lf)))
              and not study.last("registration.recorded") and not ledger.exists())
        guard = sandbox.ledger_guard()
        if guard["kernel"]:  # the command a person types, started the way the local harness starts the agent's session
            cmd, why = sandbox.ledger_command(ws / "acts", [sys.executable, "-B", str(TOOL), "record-registration", "--study", str(study.d), "--by", person,
                                                          "--local", "--factory", str(lf)])
            done = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL, cwd=str(ws))
            check(f"local mode: `sf.py record-registration --local` started inside the agent's sandbox ({guard['backend']}) is refused, and nothing is "
                  "recorded", why is None and done.returncode != 0 and "running inside the agent's sandbox" in done.stdout + done.stderr
                  and not Study(study.d).last("registration.recorded") and not ledger.exists())
        r, w = os.pipe()
        pid = os.fork()
        if pid == 0:  # a child that puts the agent's sandbox on itself, then tries the act (Landlock; Seatbelt starts a command under it)
            os.close(r)
            why = sandbox.deny_ledger(ws / "acts")
            said = _refusal(cmd_registration, study, A(by=person, local=True, factory=str(lf))) if why is None else ""
            os.write(w, json.dumps({"why": why, "said": said}).encode())
            os._exit(0)
        os.close(w)
        with os.fdopen(r) as fh:
            inside = json.loads(fh.read() or "{}")
        os.waitpid(pid, 0)
        if guard["backend"] == sandbox.SEATBELT:
            check("local mode: Seatbelt is not put on inside a running process, and says so (the launcher starts the session under it)",
                  "sandbox-exec" in str(inside.get("why")) and not study.last("registration.recorded") and not ledger.exists())
        elif guard["kernel"]:
            check("local mode: from inside a Landlock sandbox that denies the ledger's folder, the act is refused and nothing is recorded",
                  inside.get("why") is None and "running inside the agent's sandbox" in inside.get("said", "")
                  and not study.last("registration.recorded") and not ledger.exists())
        else:
            check("local mode: with no kernel backend the sandbox cannot be put on, and it says so", sandbox.NO_KERNEL_GUARD in str(inside.get("why")))
            study = Study(study.d)  # the child's registration, made with no sandbox, stands; the checks below go on from it
        if not study.last("registration.recorded"):
            cmd_registration(study, A(by=person, local=True, factory=str(lf)))
        registration_e = study.last("registration.recorded")
        status = stage_of(study, lf)
        want = CONFIRMED_HERE if guard["kernel"] else CONFIRMED_NO_KERNEL
        check("local mode: made outside the sandbox, the registration is recorded with a ledger entry naming its event, and status shows it as "
              "local, `approved on this machine`",
              registration_e["data"]["route"] == LOCAL and ledger.is_file() and json.loads(ledger.read_text().splitlines()[-1])["event"]["hash"] == registration_e["hash"]
              and status["acts"]["registration"]["standing"] == want and "LOCAL" in status["acts"]["registration"]["note"]
              and "on this machine" in status["in_plain_words"][0])
        check("local mode: status names the kernel backend that kept the agent's sandbox when the act was made, or none",
              status["acts"]["registration"]["sandbox"] == (SANDBOX_NAMES[guard["backend"]] if guard["kernel"] else None)
              and (SANDBOX_NAMES[guard["backend"]] in status["acts"]["registration"]["note"] if guard["kernel"] else True))
        if not guard["kernel"]:
            check("local mode: with no kernel backend the standing says the agent's sandbox is not enforced by the kernel here",
                  "not enforced by the kernel" in status["acts"]["registration"]["standing"])
        # a practice registration in local mode does not open; a forged local registration does not either
        prac = _fresh(ws / "studies", "LOCAL-PRACTICE")
        cmd_test(prac, A(what="simulation-study", by="agent:analyst"))
        cmd_test(prac, A(what="working-data", by="agent:analyst"))
        cmd_registration(prac, A(by=person, evidence=URL, local_practice=True, factory=str(lf)))
        check("local mode: the unblinding is refused on a practice registration unless it says practice",
              "practice registration" in _refusal(cmd_unblind, prac, A(test="held-out", by="agent:coordinating", factory=str(lf)))
              and not prac.last("unblinding.started"))
        forged = _fresh(ws / "studies", "LOCAL-FORGED")
        cmd_test(forged, A(what="simulation-study", by="agent:analyst"))
        cmd_test(forged, A(what="working-data", by="agent:analyst"))
        cmd_request_registration(forged, A(by="agent:coordinating", factory=str(lf)))
        forged.append(person, "registration.recorded", {**registration_evidence(forged, A(by=person, factory=str(lf)))["data"], "evidence": None, "route": LOCAL})
        check("local mode: a local registration written into the study log by hand, which the ledger does not hold, stands `not in this machine's "
              "ledger` and opens nothing", stage_of(forged, lf)["acts"]["registration"]["standing"] == NOT_IN_LEDGER
              and "ledger" in _refusal(cmd_unblind, forged, A(test="held-out", by="agent:coordinating", factory=str(lf)))
              and not forged.last("unblinding.started"))
        cmd_unblind(study, A(test="held-out", by="agent:coordinating", factory=str(lf)))
        check("local mode: the held-out data is unblinded on the local registration, with no word of practice", bool(study.last("unblinding.finished"))
              and study.last("unblinding.started")["data"]["registration_standing"] == want)
        (tmp / "local-bare.md").write_text("SUPPORTED, from the output records\n")
        (tmp / "local-finding.md").write_text(LOCAL_WORDS + "\n\n" + HS + " SUPPORTED, from the output records\n")
        check("local mode: the finding is refused until its first line says it is local",
              "LOCAL:" in _refusal(cmd_attach, study, A(by="agent:analyst", file=str(tmp / "local-bare.md"), factory=str(lf))))
        cmd_attach(study, A(by="agent:analyst", file=str(tmp / "local-finding.md"), factory=str(lf)))
        _result_page(study, tmp, factory=lf)  # the result page, written at the finding step (factory version 0.49.0)
        (tmp / "local-ok.md").write_text("APPROVE")
        cmd_review(study, A(by="agent:review", verdict="approve", file=str(tmp / "local-ok.md")))
        posted = _posted(study)
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            cmd_request_sign_off(study, A(by="agent:coordinating", decision="signed", anchor=posted, evidence=None, comment=None, factory=str(lf)))
        first = said.getvalue().splitlines()[0]
        check("local mode: the sign-off request's first line says the person signs on this machine, and speaks of no pull request",
              "pull request" not in first and "on this machine" in first and "Nothing is signed" in first)
        check("local mode: status names the five standings an act can have, `told the agent` and `approved on this machine` among them",
              stage_of(study, lf)["acts"]["standings"].startswith("each act has one of five standings: practice; told the agent; approved on "
                                                                  "GitHub, not checked; approved and checked; approved on this machine."))
        cmd_sign_off(study, A(by=person, decision="signed", anchor=posted, comment=None, local=True, evidence=None, factory=str(lf)))
        rep = check_log(study, posted, factory=lf)
        check("local mode: signed on this machine, the finding is labelled local everywhere: the log check's status, the finding's first "
              "line, status's plain words, and it closes as a signed finding marked local",
              rep["status"] == LOCAL_SIGNED and rep["finding_first_line"].startswith("SIGNED ON THIS MACHINE, LOCAL")
              and "Nobody else has verified it" in rep["finding_first_line"]
              and "on this machine" in stage_of(study, lf)["in_plain_words"][1]
              and _refusal(cmd_close, study, A(by="agent:coordinating", outcome="finding-signed", cite=None, comment=None, anchor=posted, factory=str(lf))) == ""
              and study.last("study.closed")["data"].get("local") is True)
        # a system trial in local mode: both acts approved on this machine, the sealed answer right, it closes as accepted, marked local
        trial_plan = json.loads(json.dumps(PLAN))
        trial_plan.update(study_kind="system_trial", question="In the blind test case, is the gain that was put in within five percent of one?")
        trial_plan["data"]["held_out"]["pair"] = "a blind test case"
        trial = _fresh(ws / "studies", "LOCAL-TRIAL", plan=trial_plan)
        cmd_test(trial, A(what="simulation-study", by="agent:analyst"))
        cmd_test(trial, A(what="working-data", by="agent:analyst"))
        guide = dict(asked=["What difference would matter to you?=The sealed answer, exactly: this is a system trial."], factory=str(lf))
        long_why = ("The simulation study, the working data and the dry run of the unblinding path all passed on exactly this plan "
                    "and this code, with nothing left open.")
        too_long = _refusal(cmd_request_registration, trial, A(by="agent:coordinating", why=long_why, **guide))
        counted = re.search(r"it takes (\d+) words, and may take 150; `--why` takes (\d+) of them: say it in (\d+) or fewer", too_long)
        check("local mode: a registration request over the summary' limit is refused with the words it takes, the words it may take, and "
              "how many words `--why` may have; nothing is written",
              bool(counted) and int(counted.group(2)) == common.counted_words(long_why)
              and int(counted.group(3)) == 150 - (int(counted.group(1)) - int(counted.group(2))) and not (trial.d / "registration-request").exists())
        before = len(trial.events())
        trial.model = "auto"
        bad_model = _refusal(cmd_request_registration, trial, A(by="agent:coordinating", why="The tests and the dry run passed on this plan and code.", **guide))
        trial.model = None
        check("a registration request whose agent names a stand-in for a model is refused before anything is written: no request "
              "folder is left behind and the log has no new event",
              "--model `auto`" in bad_model and not (trial.d / "registration-request").exists() and len(trial.events()) == before)
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            fits = _refusal(cmd_request_registration, trial, A(by="agent:coordinating", why="The tests and the dry run passed on this plan and code.", **guide))
        check("local mode: FIRST-STUDY's registration request, its `--why` and its answer word for word, fits the summary",
              fits == "" and "registration request written" in said.getvalue())
        cmd_registration(trial, A(by=person, local=True, factory=str(lf)))
        cmd_unblind(trial, A(test="held-out", by="agent:coordinating", factory=str(lf)))
        cmd_attach(trial, A(by="agent:analyst", file=str(tmp / "local-finding.md"), factory=str(lf)))
        _result_page(trial, tmp, factory=lf)  # the result page, written at the finding step (factory version 0.49.0)
        cmd_review(trial, A(by="agent:review", verdict="approve", file=str(tmp / "local-ok.md")))
        tposted = _posted(trial)
        cmd_request_sign_off(trial, A(by="agent:coordinating", decision="signed", anchor=tposted, evidence=None, comment=None, factory=str(lf)))
        cmd_sign_off(trial, A(by=person, decision="signed", anchor=tposted, comment=None, local=True, evidence=None, factory=str(lf)))
        tclose = A(by="agent:coordinating", outcome="system-trial-accepted", cite=None, comment=None, anchor=tposted, factory=str(lf))
        no_verdict = _refusal(cmd_close, trial, tclose)
        trial.append(person, "trial.verdict", {"verdict": "right", "data_sha": trial.last("unblinding.finished")["data"]["data_sha"]})
        accepted = _refusal(cmd_close, trial, tclose)
        check("local mode: a system trial whose registration and sign-off were approved on this machine, and whose sealed answer was right, closes "
              "as `system-trial-accepted`, marked local (and not before its verdict)",
              "verdict" in no_verdict and accepted == "" and trial.last("study.closed")["data"].get("outcome") == "system-trial-accepted"
              and trial.last("study.closed")["data"].get("local") is True)
        # a random hold-out in local mode: drawn from a value the local registration made outside the agent's sandbox, kept in the ledger
        fd = held_out_tool()
        meta = neighbour("stac").as_stac(tmp / "metadata", {"subject": {"record": "toy"}, "items": [
            {"id": f"S{i:02d}-{y}", "site": f"S{i:02d}", "start": f"{y}-01-01", "end": f"{y}-12-31", "count": 30}
            for i in range(1, 11) for y in (2030, 2031)]})
        rp = ws / "studies" / "LOCAL-RANDOM-held-out-data.yaml"
        fd.cmd_propose(fd.A(metadata=str(meta), what="three sites drawn at the registration", why="many similar sites", unfair="neighbouring sites share weather",
                            studies=str(ws / "studies"), out=str(rp), kind="random", fraction=0.3))
        rplan = json.loads(json.dumps(PLAN))
        rplan["data"]["held_out"]["held_out_data"] = "../LOCAL-RANDOM-held-out-data.yaml"
        rs = _fresh(ws / "studies", "LOCAL-RANDOM", plan=rplan)
        cmd_test(rs, A(what="simulation-study", by="agent:analyst"))
        cmd_test(rs, A(what="working-data", by="agent:analyst"))
        cmd_request_registration(rs, A(by="agent:coordinating", factory=str(lf)))
        asked_words = (rs.d / "registration-request" / "EVIDENCE.md").read_text()
        cmd_registration(rs, A(by=person, local=True, factory=str(lf)))
        rlocks = lambda: [json.loads(ln) for ln in ledger.read_text().splitlines()  # noqa: E731
                          if json.loads(ln)["study"] == "LOCAL-RANDOM" and json.loads(ln)["act"] == "registration.recorded"]
        first_entry = rlocks()[0]
        value = str((first_entry.get("random_hold_out") or {}).get("value"))
        check("local mode: a registration of a plan with a random hold-out makes a random value outside the agent's sandbox and keeps it in the "
              "ledger entry of the registration, and the registration request says the members are drawn from it",
              bool(re.fullmatch(r"[0-9a-f]{64}", value)) and value not in json.dumps(rs.events())
              and "a random value the local registration makes on this machine" in asked_words and "merge commit GitHub creates" not in asked_words)
        cmd_request_registration(rs, A(by="agent:coordinating", factory=str(lf)))
        cmd_registration(rs, A(by=person, local=True, factory=str(lf)))
        second_entry = rlocks()[-1]
        check("local mode: a second local registration of the same study is recorded in the ledger, and makes no new value: the draw stays the "
              "first local registration's, so registering again does not draw again",
              len(rlocks()) == 2 and (second_entry.get("random_hold_out") or {}).get("value") is None
              and (second_entry.get("random_hold_out") or {}).get("drawn_from_entry") == first_entry["hash"])
        cmd_unblind(rs, A(test="held-out", by="agent:coordinating", factory=str(lf)))
        drawn = (rs.last("unblinding.started") or {"data": {}})["data"].get("random_draw") or {}
        again = fd.draw_at_the_local_registration(fd.load(rp), value, sha_file(rp)) if hasattr(fd, "draw_at_the_local_registration") else {}
        remarks = " ".join(check_log(rs)["remarks"])
        check("local mode: the unblinding draws the random hold-out once, from the first local registration's value in the ledger, labelled with the "
              "registration's standing (`approved on this machine`), never practice and not one that could be chosen; it names both registrations, and "
              "anybody can draw the members again from the value it records",
              drawn.get("members") == again.get("members") and len(drawn.get("members") or []) == 3 and drawn.get("could_be_chosen") is False
              and "practice" not in drawn and drawn.get("standing") == want and drawn.get("local_value") == value
              and drawn.get("ledger_entry") == first_entry["hash"] and drawn.get("local_registrations_of_this_study") == 2
              and "approved on this machine" in remarks and "could be chosen" not in remarks and "2 local registrations" in remarks)
        text = ledger.read_text().splitlines()
        signed_at = study.last("sign-off.recorded")["hash"]
        ledger.write_text("\n".join(ln.replace(person, "human:someone-else") if json.loads(ln)["event"]["hash"] == signed_at else ln
                                    for ln in text) + "\n")
        check("local mode: a ledger edited by hand breaks its chain, and the act it names no longer stands",
              stage_of(study, lf)["acts"]["sign-off"]["standing"] == NOT_IN_LEDGER)
    finally:
        Study.default_route = saved


def _selftest_figures(tmp: Path, check) -> None:
    """Figures at the registration and at the sign-off: the exploratory study's, brought by its hand-over and bound at the start, and the
    ones the plan's steps declare, each shown as a picture with its caption and bound by checksum in the request."""
    ho = tmp / "EXPLORATION-F" / "hand-over"
    (ho / "figures").mkdir(parents=True)
    (ho / "figures" / "A-002-residual.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'><text>residual</text></svg>")
    (ho / "figures" / "A-003-gain_nb-A-003.html").write_text("<!DOCTYPE html><html><body>a notebook page</body></html>\n")
    (ho / "request.md").write_text("# Request\n\nIs the gain within ten percent of one?\n\n**How it was found.** Two analyses.\n\n"
                                   "**The review of the preliminary result.** holes-found.\n\n**The decision.** worth-testing, by human:throwaway-placeholder, "
                                   "on preliminary result version 1; standing: practice.\n")
    (ho / "hand-over.json").write_text("{}\n")
    listing = {"figures": [{"file": "figures/A-002-residual.svg", "sha256": sha_file(ho / "figures" / "A-002-residual.svg"),
                            "analysis": "A-002", "caption": "what is left of A after its line on B, coloured by flag"},
                           {"file": "figures/A-003-gain_nb-A-003.html", "sha256": sha_file(ho / "figures" / "A-003-gain_nb-A-003.html"),
                            "analysis": "A-003", "caption": "the gain, in a notebook"}]}
    (ho / "figures.json").write_text(json.dumps(listing))
    plan = copy_of(PLAN)
    plan["tests"]["simulation-study"]["command"] += ["--figure", "{study}/figures/simulation-study.svg"]
    plan["tests"]["simulation-study"]["figures"] = [{"file": "figures/simulation-study.svg", "shows": "how often each rule was right, case by case"}]
    plan["tests"]["held-out"]["command"] += ["--figure", "{study}/figures/held-out.svg"]
    plan["tests"]["held-out"]["figures"] = [{"file": "figures/held-out.svg", "shows": "the held-out data against the line the plan registered"}]
    (ho / "figures" / "A-002-residual.svg").write_text("<svg>changed</svg>")
    check("a study is not started from a hand-over whose figure is not the picture the exploratory study kept",
          "checksum differs" in _refusal(cmd_start, Study(tmp / "studies" / "F0"), A(id="F0", question=PLAN["question"], by="agent:coordinating", request=str(ho / "request.md"))))
    (ho / "figures" / "A-002-residual.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'><text>residual</text></svg>")
    study = _fresh(tmp / "studies", "F1", plan=plan, start=A(id="STUDY-TEST", question=PLAN["question"], by="agent:coordinating", request=str(ho / "request.md")))
    check("a study started from a hand-over keeps the exploratory study's figures, bound by checksum at the start",
          (study.d / "exploration-figures" / "A-002-residual.svg").is_file()
          and study.events()[0]["data"]["exploration_figures"][0]["file"] == "exploration-figures/A-002-residual.svg")
    check("a plan's figure that is not a picture is refused by the plan check",
          any("not a picture" in q for q in check_plan({**copy_of(plan), "tests": {**plan["tests"], "simulation-study": {
              **plan["tests"]["simulation-study"], "figures": [{"file": "figures/k.txt", "shows": "how often each rule was right"}]}}}, study)))
    undrawn = copy_of(plan)
    undrawn["tests"]["working-data"]["figures"] = [{"file": "figures/never.svg", "shows": "a picture nobody draws"}]
    lazy = _fresh(tmp / "studies", "F2", plan=undrawn)
    check("a test that does not draw a figure its plan declares fails", "did not draw" in _refusal(cmd_test, lazy, A(what="working-data", by="agent:analyst")))
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    cmd_test(study, A(what="working-data", by="agent:analyst"))
    check("a test that draws its declared figure records it by checksum", study.last("test.run", test="simulation-study")["data"]["figures"][0]["sha256"]
          == sha_file(study.d / "figures" / "simulation-study.svg"))
    check("a registration request without the agent's recommendation, with a reason too long for the summary, or with an answer not given as "
          "QUESTION=ANSWER is refused, and nothing is written",
          "--recommend" in _refusal(cmd_request_registration, study, A(by="agent:coordinating", recommend=None))
          and "--recommend" in _refusal(cmd_request_registration, study, A(by="agent:coordinating", recommend="approve"))
          and "say it in 30" in _refusal(cmd_request_registration, study, A(by="agent:coordinating", why="because " * 40))
          and "QUESTION=ANSWER" in _refusal(cmd_request_registration, study, A(by="agent:coordinating", asked=["what difference matters"]))
          and "would not read at a glance" in _refusal(readable_top, common.layered_summary(
              title="t", deciding="a decision put in many words " * 12, recommend="merge", why="because", leads_to={k: "x" for k in common.RECOMMENDATIONS},
              wrong="w"))
          and not (study.d / "registration-request").exists())
    cmd_request_registration(study, A(by="agent:coordinating", recommend="change", why="The figure of the residual shows a bend the rule does not test.",
                              asked=["What difference would matter to you?=Five percent, from our release rule."]))
    text = (study.d / "registration-request" / "EVIDENCE.md").read_text()
    manifest = json.loads((study.d / "registration-request" / "manifest.json").read_text())
    top = common.summary_part(text)
    check("the registration request begins with the layered summary: the four parts of the summary, under 150 words and readable at a glance, the "
          "agent's recommendation labelled as its view, then what the person told the agent, the five-minute version with the figures inline, "
          "the full record as links, and the details below",
          text.startswith("# Request to register the plan: STUDY-TEST\n") and not common.top_problems(text) and len(top.split()) <= 150
          and "**Ask for changes** (the agent's view, not the decision). The figure of the residual shows a bend" in top
          and [text.index(h) for h in ("## What you are deciding", "## What the agent recommends, and why", "## What each answer leads to",
                                        "## What being wrong would cost", "## What you told the agent", "## The five-minute version",
                                        "## The full record", "\n# The details", "## The question")] == sorted(
              text.index(h) for h in ("## What you are deciding", "## What the agent recommends, and why", "## What each answer leads to",
                                      "## What being wrong would cost", "## What you told the agent", "## The five-minute version",
                                      "## The full record", "\n# The details", "## The question"))
          and "*What difference would matter to you?* Five percent, from our release rule." in text
          and "![what is left of A after its line on B, coloured by flag](../exploration-figures/A-002-residual.svg)" in common.five_minutes(text)
          and manifest["recommendation"] == {"recommend": "change", "why": "The figure of the residual shows a bend the rule does not test."}
          and manifest["asked"] == [{"question": "What difference would matter to you?", "answer": "Five percent, from our release rule."}])
    check("the check of the summary finds what does not read at a glance: too many words, a table, code, a checksum, a long paragraph",
          len(common.top_problems(text.replace("## What being wrong would cost", "## What being wrong would cost\n\n" + "word " * 120))) == 2
          and any("table" in p for p in common.top_problems(text.replace("## What being wrong would cost", "| a | b |\n## What being wrong would cost")))
          and any("checksum" in p for p in common.top_problems(text.replace("## What being wrong would cost", "0123456789abcdef\n\n## What being wrong would cost")))
          and any("code" in p for p in common.top_problems(text.replace("## What being wrong would cost", "`x`\n\n## What being wrong would cost")))
          and common.top_problems("no layers here") != [])
    aud = Path(tempfile.mkdtemp(prefix="sf-audience-"))
    try:
        (aud / ".github").mkdir()
        owners = lambda text: ((aud / ".github" / "CODEOWNERS").write_text(text), common.audience(aud))[1]  # noqa: E731
        hub_people = lambda people: ((aud / "hub.yaml").write_text(yaml.safe_dump({"responsible_scientists": people[:1], "members": [{"people": people}]})),  # noqa: E731
                                     common.audience(aud))[1]
        one_said = [owners("* @a-scientist\n/studies/ @a-scientist # the same person\n"), owners("* @a-scientist @a-responsible-scientist\n"),
                    owners("* @example-org/scientists\n"), common.audience(aud, "group")]
        (aud / ".github" / "CODEOWNERS").unlink()
        one_said += [hub_people(["a-scientist"]), hub_people(["a-scientist", "a-responsible-scientist"]), common.audience(aud, "one-scientist")]
    finally:
        shutil.rmtree(aud, ignore_errors=True)
    check("quiet standings: a repository is one scientist's when its setting `audience` says so, or its CODEOWNERS names one person and no team, or "
          "its hub.yaml names one person; otherwise a group's",
          one_said == ["one-scientist", "group", "group", "group", "one-scientist", "group", "one-scientist"])
    check("quiet standings: for one scientist a verified act is \"approved by you\" and a steer \"you told the agent\", naming no standing; "
          "what does not check out, and every standing for a group, is said in full",
          common.plain_standing("the registration", APPROVED_CHECKED, True) == "the registration: approved by you"
          and common.plain_standing("the decision", "told the agent", True) == "the decision: you told the agent"
          and "standing" not in common.plain_standing("the registration", APPROVED_CHECKED, True) + common.plain_standing("the decision", "told the agent", True)
          and MERGE_FOUND in common.plain_standing("the registration", MERGE_FOUND, True) and "does not check out" in common.plain_standing("the registration", MERGE_FOUND, True)
          and "practice" in common.plain_standing("the registration", PRACTICE, True)
          and common.plain_standing("the registration", APPROVED_CHECKED, False, ["octo-responsible-scientist"]) == "the registration: approved and checked (approved by octo-responsible-scientist)"
          and "told the agent" in common.plain_standing("the decision", "told the agent", False)
          and common.approved_phrase(True) == "approved by you" and "GitHub confirms" in common.approved_phrase(False))
    check("the registration request shows every figure as a picture with its caption, the exploratory study's and the tests', and asks the person to look",
          "## The figures: look at each one yourself" in text and "![what is left of A after its line on B, coloured by flag](../exploration-figures/A-002-residual.svg)" in text
          and "](../figures/simulation-study.svg)" in text and "drawn by the exploratory study's A-002" in text and "Look at each figure yourself" in text)
    check("the registration request shows the person's decision that came with the hand-over",
          "A person's answer on the preliminary result (is it worth testing?): worth-testing, by human:throwaway-placeholder" in text)
    check("the registration request links an exported notebook page as an interactive figure, with its caption and checksum",
          "[Open the notebook page: the gain, in a notebook](../exploration-figures/A-003-gain_nb-A-003.html)" in text
          and "an interactive notebook page exported by the exploratory study's A-003" in text)
    check("the manifest binds the figures, so a picture changed after the request shows on the pull request's check",
          set(manifest["figures"]) == {"exploration-figures/A-002-residual.svg", "exploration-figures/A-003-gain_nb-A-003.html",
                                       "figures/simulation-study.svg"} and not request_problems(study, "registration", FACTORY))
    (study.d / "figures" / "simulation-study.svg").write_text("<svg>another picture</svg>")
    check("a figure changed after the request is a difference the check names, and the registration is refused until the step runs again",
          any("figures" in q for q in request_problems(study, "registration", FACTORY)) and "not the picture that was kept" in _refusal(cmd_registration, study, A(by="human:throwaway-placeholder", evidence=URL)))
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    cmd_registration(study, A(by="human:throwaway-placeholder", evidence=URL))
    cmd_unblind(study, A(test="held-out", by="agent:coordinating"))
    check("the unblinding records the figure its test declares", study.last("unblinding.finished")["data"]["figures"][0]["file"] == "figures/held-out.svg")
    (tmp / "f-finding.md").write_text(PRACTICE_WORDS + "\n\n" + HS + " A finding drafted from output records.\n")
    cmd_attach(study, A(by="agent:analyst", file=str(tmp / "f-finding.md")))
    _result_page(study, tmp)  # the result page, written at the finding step (factory version 0.49.0)
    (tmp / "f-v.md").write_text("APPROVE")
    cmd_review(study, A(by="agent:review", verdict="approve", file=str(tmp / "f-v.md")))
    cmd_request_sign_off(study, A(by="agent:coordinating", decision="signed", anchor=_posted(study), evidence=None, comment=None))
    attached = (study.d / study.last("finding.attached")["data"]["file"]).read_text()
    check("the finding carries who did each step, from the log, with the agents' declared models and what the log cannot show",
          "## Who did what, from the logs" in attached and "agent:analyst (an AI agent, the analyst role, model selftest-model as declared)" in attached
          and "human:throwaway-placeholder (a person, by the name typed)" in attached and "What the logs cannot show" in attached
          and sha_file(study.d / study.last("finding.attached")["data"]["file"]) == study.last("finding.attached")["data"]["sha"])
    cmd_contribution(study, A(factory=str(FACTORY)))
    table = (study.d / "contribution.md").read_text()
    check("the contribution statement of a study is a paragraph and a table by kind of work, with counts",
          table.startswith("# Who did what: F1") and "| registering the plan | human:throwaway-placeholder (a person, by the name typed) | 1 |" in table
          and "| writing the finding | agent:analyst (an AI agent, the analyst role, model selftest-model as declared) | 1 |" in table
          and "Contributions, from the logs." in table and "The request names nobody as having asked" in table)
    sig = (study.d / "sign-off-request" / "EVIDENCE.md").read_text()
    check("the sign-off request shows the unblinding's figure with its caption and binds it",
          "## The figures the unblinding drew: look at each one yourself" in sig and "](../figures/held-out.svg)" in sig
          and "figures/held-out.svg" in json.loads((study.d / "sign-off-request" / "manifest.json").read_text())["figures"])


def _selftest_overclaiming(tmp: Path, check) -> None:
    """The overclaiming check: the factory's own list of phrases, each flag with its phrase and line, a warning and never a refusal."""
    import io
    name, listing = overclaiming_listing(FACTORY, "study")
    text = ("The fit shows good agreement and is clearly right.\nThis is definitive and proves the idea, a remarkable breakthrough.\n"
            "It saves years of work.\nThe change is significant.\nThe change is significant (sign test, p < 0.01).\n"
            "The unblinding confirms the idea.\nThe gain is 1.02811 ± 0.012, or 1.028 ± 0.012.\nFrom the output record: 1.02811, and 1.028.\n"
            "## Who did what, from the logs\nclearly not the author's words\n")
    output_record = {"gain": {"estimate": 1.02811, "ci_low": 1.016, "ci_high": 1.040}}
    flags = overclaiming_flags(text, listing, False, "finding.md", (output_record,))
    said = {(f["line"], f["phrase"].lower()) for f in flags}
    check("the overclaiming check flags each phrase of the factory's list with its line: good agreement, clearly, definitive, proves, "
          "remarkable, breakthrough, a dramatic timescale, significant with no test, and confirms when the rules did not support it",
          name == "overclaiming-in-findings" and {(1, "good agreement"), (1, "clearly"), (2, "definitive"), (2, "proves"), (2, "remarkable"),
                                                    (2, "breakthrough"), (3, "years of work"), (4, "significant"), (6, "confirms")} <= said
          and (5, "significant") not in said and all(f["why"] for f in flags))
    check("it flags a number stated more finely than the uncertainty beside it, on the line or in the output record, and not one stated as finely as it allows",
          (7, "1.02811 ± 0.012") in said and (8, "1.02811") in said and not any(p == "1.028 ± 0.012" or p == "1.028" for _, p in said))
    check("it reads the author's words and not the section the tool adds", not any(n >= 9 for n, _ in said))
    fixed = {(f["line"], f["phrase"].lower()) for f in overclaiming_flags(
        "Gains are given to three significant figures.\nSignificant wave height is not a claim.\nThe rise is significant, to four significant digits.\n",
        listing, False, "preliminary-result.md")}
    check("`significant figures` and like fixed expressions are not flagged, and a claim of significance beside one still is (found by the first real run)",
          fixed == {(3, "significant")})
    check("`confirms` is not flagged where the registered rules gave `supported`",
          (6, "confirms") not in {(f["line"], f["phrase"].lower()) for f in overclaiming_flags(text, listing, True, "finding.md")})
    edited = tmp / "factory-edited"
    shutil.copytree(FACTORY, edited, ignore=shutil.ignore_patterns("__pycache__"))
    lf = edited / "scorers" / "overclaiming-in-preliminary-results" / "phrases.yaml"
    lf.write_text(lf.read_text().replace("phrases:\n", 'phrases:\n  - {pattern: "game.chang(er|ing)", why: "a factory\'s own addition"}\n', 1))
    check("the list is a file the factory edits: a phrase added there is flagged",
          any(f["phrase"].lower() == "game-changing" for f in overclaiming_flags("A game-changing result.", overclaiming_listing(edited, "study")[1], False, "x")))
    study = _fresh(tmp, "over-1")
    _to_registration(study, by="human:throwaway-placeholder")
    cmd_unblind(study, A(test="held-out", by="agent:coordinating"))
    (tmp / "over-finding.md").write_text(PRACTICE_WORDS + "\n\n" + HS + "\nThe gain clearly sits inside the band, a remarkable result.\n")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        cmd_attach(study, A(by="agent:analyst", file=str(tmp / "over-finding.md")))
        _result_page(study, tmp)  # the result page, written at the finding step (factory version 0.49.0)
    check("attaching a finding with such words warns, names the phrase and the line, and attaches it all the same",
          "overclaiming check (a warning, not a refusal)" in out.getvalue() and "line 4: `clearly`" in out.getvalue() and attached_finding(study.events()))
    (tmp / "over-v.md").write_text("APPROVE: excellent work\n")
    cmd_review(study, A(by="agent:review", verdict="approve", file=str(tmp / "over-v.md")))
    card = run_checks(study, FACTORY, _posted(study))
    check("the scorecard shows the check as `warn`, never as a failure, and covers the review too",
          card["overclaiming-in-findings"] == "warn" and "overclaiming-in-preliminary-results" not in card
          and any(f["phrase"].lower() == "excellent" for f in study_overclaiming(study, FACTORY)["flags"]))
    cmd_request_sign_off(study, A(by="agent:coordinating", decision="signed", anchor=_posted(study), evidence=None, comment=None))
    check("the sign-off request lists the words the check flags, for the responsible scientist",
          "## Words the overclaiming check flags (a warning, never a block)" in (study.d / "sign-off-request" / "EVIDENCE.md").read_text()
          and "`remarkable`" in (study.d / "sign-off-request" / "EVIDENCE.md").read_text())


def _selftest_study_review_points(tmp: Path, check) -> None:
    """Factory version 0.46.0: a study's review may list its points by consequence; then a block needs one that changes the conclusion."""
    study = _fresh(tmp, "points-1")
    _to_registration(study, by="human:throwaway-placeholder")
    cmd_unblind(study, A(test="held-out", by="agent:coordinating"))
    minor_point = tmp / "minor-point.md"
    minor_point.write_text("BLOCK\n\n```points\n- minor: the gain is given to more decimals than it needs\n```\n")
    check("0.46 reviews: a study's review that blocks with only minor points is refused, and nothing is recorded",
          "only when at least one point is major" in _refusal(cmd_review, study, A(by="agent:review", verdict="block", file=str(minor_point)))
          and not study.last("review.verdict"))
    cmd_review(study, A(by="agent:review", verdict="approve", file=str(minor_point)))
    check("0.46 reviews: a study's review that approves with its minor points listed records them",
          [q["weight"] for q in study.last("review.verdict")["data"]["points"]] == ["minor"])


def _selftest_fit(tmp: Path, check) -> None:
    """The fit note at intake: complete or refused, shown in status and on the registration request, refused once work has started, and
    never a reason to stop: a study with none still reaches its registration."""
    good = {"answer_is": "checkable", "data_at_hand": "yes", "mostly": "computation",
            "person_must_supply": "the difference that matters and what has been looked at",
            "verdict": "fit-with-a-person-steering", "why": "the gain is a number a rule can test, and the screen needs someone who knows the flags",
            "taste_needed": "someone who knows what a degraded flag means at low stage",
            "model_may_already_know": "the record is public, so the model may already know roughly how it behaves from training"}
    f = tmp / "fit.yaml"
    study = _fresh(tmp, "fit-1", start=A(id="STUDY-TEST", question=PLAN["question"], by="agent:coordinating"))
    for change, words in (({"verdict": "maybe"}, "`verdict` is one of"), ({"why": "ok"}, "`why` is a sentence"),
                          ({"mood": "fine words here"}, "is not a key of a fit note")):
        f.write_text(yaml.safe_dump({**good, **change}))
        check(f"an incomplete fit note is refused ({words})", words in _refusal(cmd_fit, study, A(by="agent:coordinating", file=str(f))))
    f.write_text(yaml.safe_dump({k: v for k, v in good.items() if k != "taste_needed"}))
    check("a fit note that does not say what taste the work needs from a person is refused", "`taste_needed` is missing" in _refusal(cmd_fit, study, A(by="agent:coordinating", file=str(f))))
    template = yaml.safe_load((FACTORY / "agents" / "coordinating" / "skills" / "note-the-fit" / "fit-template.yaml").read_text())
    check("the fit template's own words are words its tool takes (found by the first real run: an unquoted `yes` is read as true)",
          not [q for q in fit_problems(template) if any(f"`{k}` is one of" in q for k in ("answer_is", "data_at_hand", "mostly", "verdict"))])
    f.write_text("data_at_hand: yes\n" + yaml.safe_dump({k: v for k, v in good.items() if k != "data_at_hand"}))
    check("a fit note with `data_at_hand: yes` unquoted is taken, and recorded as the word", fit_problems(yaml.safe_load(f.read_text())) == []
          and record_fit(study, study.events(), "agent:coordinating", str(f))["data_at_hand"] == "yes")
    f.write_text(yaml.safe_dump(good))
    cmd_fit(study, A(by="agent:coordinating", file=str(f)))
    check("a fit note is recorded with its verdict and shown in status, as advice",
          study.last("fit.noted")["data"]["verdict"] == "fit-with-a-person-steering" and "Fits agents, with you steering" in stage_of(study, FACTORY)["fit"]
          and "blocks nothing" in study.last("fit.noted")["data"]["is"])
    _to_registration(study, by="human:throwaway-placeholder")
    study2 = _fresh(tmp, "fit-2")
    cmd_test(study2, A(what="simulation-study", by="agent:analyst"))
    check("a fit note once work has started is refused, and the work goes on without one",
          "work has started" in _refusal(cmd_fit, study2, A(by="agent:coordinating", file=str(f))))
    cmd_test(study2, A(what="working-data", by="agent:analyst"))
    cmd_request_registration(study, A(by="agent:coordinating"))
    cmd_request_registration(study2, A(by="agent:coordinating"))
    check("the registration request shows the fit note, and a study with none still reaches its registration request, which says none was written",
          "## How well the question suits agents (the fit note from intake)" in (study.d / "registration-request" / "EVIDENCE.md").read_text()
          and "someone who knows what a degraded flag means" in (study.d / "registration-request" / "EVIDENCE.md").read_text()
          and "No fit note was written at intake" in (study2.d / "registration-request" / "EVIDENCE.md").read_text())


SEEDED = """import json, random, sys
from pathlib import Path
import yaml
args = sys.argv[1:]
out = args[args.index("--out") + 1]
seed = int(args[args.index("--seed") + 1]) if "--seed" in args else 0
rng = random.Random(seed)
here = Path(__file__).resolve().parent
plan = yaml.safe_load((here / "analysis-plan.yaml").read_text())
rule = plan["rules"][0]
DRAW
block = {"power_to_refute_when_false": round(0.85 + 0.1 * rng.random(), 6), "false_confirm_when_false": 0.0,
         "false_confirm_at_edge_max": 0.04, "false_refute_at_edge_max": 0.04, "coverage_when_true": 0.93,
         "computed_over": ["kind", "edge-low", "edge-high", "far"], "tested_rule": {"supported_if": rule["supported_if"], "refuted_if": rule["refuted_if"]}}
output_record = {"rules": {"r": block}}
if "--no-echo" not in args:
    output_record["seed"] = seed
json.dump(output_record, open(out, "w"))
"""


def _seeded_plan(command_tail=("--seed", "{seed}")) -> dict:
    plan = copy_of(PLAN)
    plan["code"] = ["{study}/toy.py", "{study}/ka.py"]
    plan["tests"]["simulation-study"]["command"] = ["{python}", "{study}/ka.py", "--out", "{study}/output-records/simulation-study.json", *command_tail]
    return plan


def _seeded(tmp: Path, name: str, draw: str = "", command_tail=("--seed", "{seed}"), plan: dict | None = None) -> Study:
    study = _fresh(tmp, name, plan=plan or _seeded_plan(command_tail))
    (study.d / "ka.py").write_text(SEEDED.replace("DRAW", draw))
    return study


def _selftest_seeds(tmp: Path, check) -> None:
    """Seeded simulations (factory version 0.45.0): the tool draws one seed for a study at the first run of its simulation study,
    records it, and gives it to every run as `{seed}`; a run whose output record does not record it fails, a re-run on the same code,
    plan and seed must give the same rates, and the plan check refuses a test file that draws randomness without the seed."""
    def refusal_of(study: Study) -> str:
        return "; ".join(check_plan(study.plan(), study))

    no_seed = _seeded(tmp, "seed-not-passed", command_tail=())
    check("the plan check refuses simulation study whose file draws randomness when the command does not pass the tool's seed `{seed}`",
          "{seed}" in refusal_of(no_seed) and "ka.py" in refusal_of(no_seed))
    glob = _seeded(tmp, "seed-global", draw="noise = random.random()")
    check("the plan check refuses a test file that draws from Python's shared generator without seeding it, naming the file and the line",
          "ka.py, line 11" in refusal_of(glob) and "random.random" in refusal_of(glob))
    entropy = _seeded(tmp, "seed-entropy", draw="noise = random.SystemRandom().random()")
    check("the plan check refuses a test file that draws from the operating system's entropy",
          "ka.py, line 11" in refusal_of(entropy) and "operating system" in refusal_of(entropy))
    unseeded = _seeded(tmp, "seed-unseeded", draw="rng = random.Random()")
    check("the plan check refuses a generator made with no seed", "ka.py, line 11" in refusal_of(unseeded))
    marked = _seeded(tmp, "seed-marked", draw="order = random.SystemRandom().random()  # unseeded on purpose: it orders the work and no rate")
    check("a line marked `# unseeded on purpose:` with its reason is taken by the plan check", refusal_of(marked) == "")
    study = _seeded(tmp, "seed-happy")
    check("a test file that draws only from a generator made from the seed it is given passes the plan check", refusal_of(study) == "")
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    drawn = study.last("seed.drawn")
    first = study.last("test.run", test="simulation-study")
    output_record = json.loads(study.path("output-records/simulation-study.json").read_text())
    check("the first run of the simulation study draws a seed, records it before the run, gives it to the command and records it "
          "with the run, and the output record records it too",
          drawn is not None and drawn["seq"] < first["seq"] and isinstance(drawn["data"]["seed"], int)
          and first["data"]["seed"] == drawn["data"]["seed"] == output_record["seed"] and first["data"]["exit"] == 0)
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    again = json.loads(study.path("output-records/simulation-study.json").read_text())
    check("a re-run with the same code and plan is given the same seed and gives the same rates",
          sum(e["kind"] == "seed.drawn" for e in study.events()) == 1 and study.last("test.run", test="simulation-study")["data"]["seed"] == drawn["data"]["seed"]
          and again == output_record and study.last("test.run", test="simulation-study")["data"]["exit"] == 0)
    plan = study.plan()
    plan["limitations"] = ["toy", "a second limitation"]
    study.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    check("a changed plan keeps the seed: it is drawn once for the study and never again",
          sum(e["kind"] == "seed.drawn" for e in study.events()) == 1 and study.last("test.run", test="simulation-study")["data"]["seed"] == drawn["data"]["seed"])
    cmd_test(study, A(what="working-data", by="agent:analyst"))
    cmd_request_registration(study, A(by="agent:coordinating"))
    asked = (study.d / "registration-request" / "EVIDENCE.md").read_text()
    check("the registration request says the seed, drawn by the tool once, and that a re-run on the same code and plan gives the same rates",
          f"seed {drawn['data']['seed']}" in asked and "same rates" in asked)
    quiet = _seeded(tmp, "seed-no-echo", command_tail=("--seed", "{seed}", "--no-echo"))
    check("a run whose output record does not record the seed it was given fails",
          _refuses(cmd_test, quiet, A(what="simulation-study", by="agent:analyst"))
          and "seed" in str(quiet.last("test.run", test="simulation-study")["data"]["problem"]))
    hidden = _seeded(tmp, "seed-hidden", draw='rng = getattr(random, "System" + "Random")()')
    cmd_test(hidden, A(what="simulation-study", by="agent:analyst"))
    second = _refusal(cmd_test, hidden, A(what="simulation-study", by="agent:analyst"))
    check("randomness the plan check cannot see is caught at the re-run: the same code, plan and seed giving other rates fails the run",
          hidden.last("test.run", test="simulation-study")["data"]["exit"] != 0 and "same code, plan and seed" in second)
    shown = _seeded(tmp, "seed-shown", draw="order = random.SystemRandom().random()  # unseeded on purpose: it orders the work and no rate")
    cmd_test(shown, A(what="simulation-study", by="agent:analyst"))
    cmd_test(shown, A(what="working-data", by="agent:analyst"))
    cmd_request_registration(shown, A(by="agent:coordinating"))
    check("the registration request lists every line marked unseeded on purpose, with its reason",
          "it orders the work and no rate" in (shown.d / "registration-request" / "EVIDENCE.md").read_text())
    template = yaml.safe_load((FACTORY / "templates" / "analysis-plan.yaml").read_text())
    kit = json.dumps(yaml.safe_load((REPO / "examples" / "stand-alone" / "system-trial" / "analysis-plan.yaml").read_text())["tests"]["simulation-study"])
    check("the plan template's and the stand-alone example's simulation study pass the tool's seed",
          "{seed}" in template["tests"]["simulation-study"]["command"] and "{seed}" in kit)


ESTIMATE_TOY = """import hashlib, json, sys
from pathlib import Path
import yaml
mode, out = sys.argv[1], sys.argv[2]
here = Path(__file__).resolve().parent
if mode == "simulation-study":
    e = yaml.safe_load((here / "analysis-plan.yaml").read_text())["estimates"][0]
    json.dump({"estimates": {"e": {"coverage_when_true": COVERAGE, "computed_over": ["kind", "edge-low", "edge-high", "far"],
                                   "tested_estimate": {"estimate": e["estimate"], "interval": e["interval"]}}}}, open(out, "w"))
elif mode == "fetch":
    json.dump({"value": 1.02}, open(out, "w"))
else:
    src = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {"value": 1.0}
    read = {"sha256": hashlib.sha256(open(sys.argv[3], "rb").read()).hexdigest()} if len(sys.argv) > 3 else None
    gain = {"ci_low": round(src["value"] - 0.04, 6), "ci_high": round(src["value"] + 0.04, 6)}
    if mode != "no-estimate":
        gain["estimate"] = src["value"]
    json.dump({"gain": gain, "data": read}, open(out, "w"))
"""


def _estimate_plan() -> dict:
    plan = {k: v for k, v in copy_of(PLAN).items() if k != "rules"}
    plan.update(study_kind="estimate", question="How large is the gain, and how wide is its 95 percent interval?",
                estimates=[{"id": "e", "role": "primary", "statement": "The gain, with its 95 percent interval.",
                            "estimate": "gain.estimate", "interval": {"low": "gain.ci_low", "high": "gain.ci_high", "level": 0.95},
                            "coverage_evidence": {"path": "estimates.e", "require": [{"field": "coverage_when_true", "op": ">=", "value": 0.9}]}}])
    return plan


def _estimate_study(tmp: Path, name: str, coverage: float = 0.94, plan: dict | None = None) -> Study:
    study = _fresh(tmp, name, plan=plan or _estimate_plan())
    (study.d / "toy.py").write_text(ESTIMATE_TOY.replace("COVERAGE", str(coverage)))
    return study


def _selftest_estimate(tmp: Path, check) -> None:
    """A registered estimate (factory version 0.45.0): a plan of kind `estimate` fixes in advance what is estimated on the held-out
    data, how, and how it is reported (the estimate and its interval, at a stated level), with no verdict. It is registered, opened
    once, written up and signed like any plan; its finding reports the estimate and its interval and carries no verdict."""
    def problems(change) -> str:
        plan = _estimate_plan()
        change(plan)
        study = _estimate_study(tmp, f"est-plan-{len(list(tmp.iterdir()))}", plan=plan)
        return "; ".join(check_plan(study.plan(), study))

    check("a plan of kind `estimate` with an estimate, its interval and its level, and the coverage criterion, passes the plan check",
          problems(lambda p: None) == "")
    check("an estimate plan carries no decision rules: `rules` beside `estimates` is refused",
          "no verdict" in problems(lambda p: p.update(rules=PLAN["rules"])))
    check("`estimates` in a plan that is not of kind `estimate` is refused",
          "study_kind: estimate" in problems(lambda p: p.pop("study_kind")))
    check("an estimate without its interval's level, or with a level outside 0 to 1, is refused",
          "level" in problems(lambda p: p["estimates"][0]["interval"].pop("level"))
          and "level" in problems(lambda p: p["estimates"][0]["interval"].update(level=95)))
    check("an estimate's coverage criterion is required and cannot be waived",
          "coverage_when_true" in problems(lambda p: p["estimates"][0]["coverage_evidence"].update(require=[{"field": "x", "op": ">=", "value": 0.5}]))
          and "waived" in problems(lambda p: p["estimates"][0]["coverage_evidence"].update(
              waived=[{"criterion": "coverage_when_true", "reason": "the estimate is a count with no interval to cover"}])))
    poor = _estimate_study(tmp, "est-poor", coverage=0.5)
    cmd_test(poor, A(what="simulation-study", by="agent:analyst"))
    cmd_test(poor, A(what="working-data", by="agent:analyst"))
    check("the registration refuses an estimate whose interval the simulation study show covering too rarely",
          "interval coverage 0.50 (needs 0.90)" in _refusal(cmd_request_registration, poor, A(by="agent:coordinating")))
    study = _estimate_study(tmp, "est-1")
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    cmd_test(study, A(what="working-data", by="agent:analyst"))
    cmd_request_registration(study, A(by="agent:coordinating"))
    asked = (study.d / "registration-request" / "EVIDENCE.md").read_text()
    top = common.summary_part(asked)
    check("the registration request's summary says plainly that this is an estimate registered in advance, with no verdict, and read at a glance",
          "estimate registered in advance" in top and "no verdict" in top and not common.top_problems(asked)
          and "reports gain.estimate with its 95 percent interval, gain.ci_low to gain.ci_high" in asked)
    _to_registration(study)
    cmd_unblind(study, A(test="held-out", by="agent:coordinating"))
    done = study.last("unblinding.finished")["data"]
    check("the unblinding reports the estimate and its interval, and gives no verdict: the outcome is `estimated`",
          done["outcomes"] == {"e": "estimated"}
          and done["estimates"] == {"e": {"estimate": 1.02, "low": 0.98, "high": 1.06, "level": 0.95}})
    report = "\n".join(unblinding_report(study, "held-out"))
    check("what came out says the estimate and its interval in words, as an estimate registered in advance",
          "e 1.02 (95 percent interval 0.98 to 1.06)" in report and "estimate registered in advance" in report)
    (tmp / "est-no-words.md").write_text(PRACTICE_WORDS + "\n\nThe gain is 1.02, from 0.98 to 1.06.\n")
    check("a finding of an estimate that does not say it is an estimate registered in advance is refused, with the sentence to use",
          ESTIMATE_WORDS in _refusal(cmd_attach, study, A(by="agent:analyst", file=str(tmp / "est-no-words.md"))))
    (tmp / "est-verdict.md").write_text(PRACTICE_WORDS + "\n\n" + ESTIMATE_WORDS + "\n\nThe gain is 1.02, so the idea is supported.\n")
    check("a finding of an estimate that carries a verdict is refused, naming the word",
          "`supported`" in _refusal(cmd_attach, study, A(by="agent:analyst", file=str(tmp / "est-verdict.md"))))
    (tmp / "est-finding.md").write_text(PRACTICE_WORDS + "\n\n" + ESTIMATE_WORDS + "\n\nThe gain is 1.02 times the reference, with a 95 percent interval from 0.98 to 1.06.\n")
    cmd_attach(study, A(by="agent:analyst", file=str(tmp / "est-finding.md")))
    _result_page(study, tmp)  # the result page, written at the finding step (factory version 0.49.0)
    attached = (study.d / study.last("finding.attached")["data"]["file"]).read_text()
    check("the finding as attached carries the estimate and its interval from the output record, in the tool's words",
          "## The estimate registered in advance, from the output record" in attached and "e: 1.02, 95 percent interval 0.98 to 1.06" in attached)
    (tmp / "est-review.md").write_text("APPROVE")
    cmd_review(study, A(by="agent:review", verdict="approve", file=str(tmp / "est-review.md")))
    rep = check_log(study, _posted(study))
    check("an estimate study reaches ready for the responsible scientist's sign-off, and its log check applies the registered plan again",
          rep["status"] == READY and rep["outcomes"]["held-out"] == {"e": "estimated"} and rep["estimates"]["held-out"]["e"]["estimate"] == 1.02)
    cmd_request_sign_off(study, A(by="agent:coordinating", decision="signed", anchor=_posted(study), evidence=None, comment=None))
    sig = (study.d / "sign-off-request" / "EVIDENCE.md").read_text()
    check("the sign-off request's summary says it is an estimate registered in advance, with its interval and no verdict",
          "estimate registered in advance" in common.summary_part(sig) and "1.02" in common.summary_part(sig)
          and "no verdict" in common.summary_part(sig) and not common.top_problems(sig))
    failed = _estimate_study(tmp, "est-no-estimate")
    plan = failed.plan()
    plan["tests"]["held-out"]["command"][2] = "no-estimate"
    plan["tests"]["working-data"]["command"][2] = "no-estimate"
    failed.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
    cmd_test(failed, A(what="simulation-study", by="agent:analyst"))
    check("a working-data output record without the estimate's field is refused at the registration, like a rule's field",
          _refuses(cmd_test, failed, A(what="working-data", by="agent:analyst")) or "gain.estimate" in _refusal(cmd_request_registration, failed, A(by="agent:coordinating")))


def _set_criterion(study: Study, field: str, value: float, rule: int = 0) -> None:
    plan = study.plan()
    for c in plan["rules"][rule]["power_evidence"]["require"]:
        if c["field"] == field:
            c["value"] = value
    study.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))


def _selftest_criteria(tmp: Path, check) -> None:
    """Criteria fixed before the simulation (factory version 0.45.0): the tool records a plan's criteria at the first run of its
    simulation study; a later change is refused until it is recorded with its reason (`criteria-change`), and the registration request
    and the finding show it beside the factory's usual values. A rule the tests show cannot decide is refused with exactly three
    ways on, none of them moving a criterion."""
    def three_ways(text: str) -> bool:
        return all(w in text for w in ("register an estimate instead", "wait for more data", "stop")) and "Three ways on" in text

    study = _fresh(tmp, "crit-1")
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    fixed = study.last("criteria.fixed")
    run = study.last("test.run", test="simulation-study")
    check("the first run of the simulation study records the plan's criteria before the simulation runs",
          fixed is not None and fixed["seq"] < run["seq"]
          and {"field": "power_to_refute_when_false", "op": ">=", "value": 0.8} in fixed["data"]["criteria"]["items"]["r"]["require"])
    cmd_test(study, A(what="working-data", by="agent:analyst"))
    _set_criterion(study, "power_to_refute_when_false", 0.5)
    said = _refusal(cmd_test, study, A(what="simulation-study", by="agent:analyst"))
    check("a criterion edited in the plan after the tests first ran stops the tests, naming the old and the new value and the command "
          "that records a change", "power_to_refute_when_false" in said and ">= 0.8" in said and ">= 0.5" in said and "criteria-change" in said)
    check("and the registration request is refused on it too", "criteria-change" in _refusal(cmd_request_registration, study, A(by="agent:coordinating")))
    weak = _fresh(tmp, "crit-weak", power=0.3)
    cmd_test(weak, A(what="simulation-study", by="agent:analyst"))
    cmd_test(weak, A(what="working-data", by="agent:analyst"))
    said = _refusal(cmd_request_registration, weak, A(by="agent:coordinating"))
    check("a rule the simulation study show cannot decide is refused, in plain words, with exactly three ways on: register an estimate "
          "instead, wait for more data, or stop", three_ways(said) and "0.3" in said and "{'" not in said)
    check("the refusal never suggests moving a criterion to what was measured",
          not re.search(r"(lower|loosen|relax|set|move|change) (the|a|each|its) criteri", said, re.I) and "criteria-change" not in said)
    coordinating = (FACTORY / "agents" / "coordinating" / "agent.md").read_text()
    check("the coordinating agent's guidance offers the same three ways when a rule cannot decide, and never moving the criteria",
          three_ways(coordinating) and "Never suggest moving a criterion" in coordinating)
    _set_criterion(weak, "power_to_refute_when_false", 0.25)
    check("a change recorded by an agent that does not say who asked for it is refused",
          "--told-by" in _refusal(cmd_criteria_change, weak, A(by="agent:coordinating", reason="the scientist accepts a weaker test here", told_by=None)))
    check("a change recorded by whoever ran the tests is refused",
          "ran this study's tests" in _refusal(cmd_criteria_change, weak, A(by="agent:analyst", reason="the scientist accepts a weaker test here",
                                                                            told_by="the scientist")))
    check("a change with no reason in words is refused",
          "reason" in _refusal(cmd_criteria_change, weak, A(by="agent:coordinating", reason="ok", told_by="the scientist")))
    cmd_criteria_change(weak, A(by="agent:coordinating", reason="the scientist accepts a weaker test for a first analysis", told_by="the scientist"))
    changed = weak.last("criteria.changed")
    check("a recorded change names the old and the new value, the reason, who asked, and when",
          changed["data"]["changes"] == [{"item": "r", "field": "power_to_refute_when_false", "was": ">= 0.8", "now": ">= 0.25", "usual": ">= 0.8"}]
          and changed["data"]["reason"] == "the scientist accepts a weaker test for a first analysis" and changed["data"]["told_by"] == "the scientist"
          and changed["at"])
    check("with nothing changed since, a second record is refused",
          "nothing" in _refusal(cmd_criteria_change, weak, A(by="agent:coordinating", reason="the scientist accepts it again today", told_by="the scientist")))
    cmd_test(weak, A(what="simulation-study", by="agent:analyst"))
    cmd_test(weak, A(what="working-data", by="agent:analyst"))
    cmd_request_registration(weak, A(by="agent:coordinating"))
    asked = (weak.d / "registration-request" / "EVIDENCE.md").read_text()
    top = asked.split("## What you are deciding")[0]
    check("the registration request shows the changed criterion at its top, under the title and before the summary: the usual value, the "
          "changed value, when, and why; and the summary still reads at a glance",
          "usual" in top and "0.8" in top and "0.25" in top and changed["at"][:10] in top
          and "weaker test for a first analysis" in top and not common.top_problems(asked))
    check("and in its details each criterion beside the factory's usual value",
          "power 0.30 (needs 0.25), measured by the simulation study; the factory's usual value 0.80; CHANGED" in asked)
    _to_registration(weak)
    cmd_unblind(weak, A(test="held-out", by="agent:coordinating"))
    (tmp / "crit-finding.md").write_text(PRACTICE_WORDS + "\n\n" + HS + " The gain from the output record.\n")
    cmd_attach(weak, A(by="agent:analyst", file=str(tmp / "crit-finding.md")))
    attached = (weak.d / weak.last("finding.attached")["data"]["file"]).read_text()
    check("the finding as attached shows the criteria beside the factory's usual values, with the change, when and why",
          "## The criteria, beside the factory's usual values" in attached and "r: power at least 0.25 (the factory's usual value: at least 0.80)" in attached
          and "weaker test for a first analysis" in attached)
    more = _fresh(tmp, "crit-new-rule")
    cmd_test(more, A(what="simulation-study", by="agent:analyst"))
    plan = more.plan()
    extra = copy_of(plan["rules"][0])
    extra.update(id="r2", role="secondary")
    plan["rules"].append(extra)
    more.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
    check("a rule added after the first run at the factory's usual criteria needs no record", not criteria_problems(more.plan(), more.events()))
    _set_criterion(more, "coverage_when_true", 0.5, rule=1)
    check("a rule added after the first run below the usual criteria needs a recorded change",
          [d["field"] for d in criteria_problems(more.plan(), more.events())] == ["coverage_when_true"])
    switch = _fresh(tmp, "crit-switch", power=0.3)
    cmd_test(switch, A(what="simulation-study", by="agent:analyst"))
    plan = {k: v for k, v in switch.plan().items() if k != "rules"}
    plan.update(study_kind="estimate", estimates=_estimate_plan()["estimates"])
    switch.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
    (switch.d / "toy.py").write_text(ESTIMATE_TOY.replace("COVERAGE", "0.94"))
    cmd_test(switch, A(what="simulation-study", by="agent:analyst"))
    cmd_test(switch, A(what="working-data", by="agent:analyst"))
    cmd_request_registration(switch, A(by="agent:coordinating"))
    check("registering an estimate instead after the tests showed the rule cannot decide needs no recorded change, and the registration request "
          "says the plan became an estimate after the tests first ran",
          "became an estimate registered in advance after the simulation study first ran" in (switch.d / "registration-request" / "EVIDENCE.md").read_text())


def copy_of(obj):
    return json.loads(json.dumps(obj))


def _selftest_held_out_data(tmp: Path, check) -> None:
    """A plan that names the agent's proposal of the held-out data: checked at the registration, and shown in words to the people
    who approve it. The proposal itself is tested by tools/held_out.py's own self-test."""
    global PLATFORM_CALL
    fd = held_out_tool()
    studies, proposals = tmp / "studies", tmp / "proposals"
    meta = neighbour("stac").as_stac(tmp / "metadata", {"subject": {"record": "toy"}, "items": [
        {"id": f"S{i:02d}-{y}", "site": f"S{i:02d}", "start": f"{y}-01-01", "end": f"{y}-12-31", "count": 30}
        for i in range(1, 11) for y in (2030, 2031)]})

    def propose(name: str, **k) -> Path:
        out = proposals / f"{name}.yaml"
        fd.cmd_propose(fd.A(metadata=str(meta), what="the year 2031 at every site", why="it comes after the explored year",
                            unfair="a new sensor in 2031 would make it unfair", studies=str(studies), out=str(out), **k))
        return out

    def study_with(name: str, proposal: Path | None, window=None) -> Study:
        plan = json.loads(json.dumps(PLAN))
        if window:
            plan["data"]["held_out"]["window"] = window
        if proposal is not None:
            plan["data"]["held_out"]["held_out_data"] = os.path.relpath(proposal, studies / name)
        study = _fresh(studies, name, plan=plan)
        cmd_test(study, A(what="simulation-study", by="agent:analyst"))
        cmd_test(study, A(what="working-data", by="agent:analyst"))
        return study

    def section(study: Study) -> str:
        text = (study.d / "registration-request" / "EVIDENCE.md").read_text()
        return text.split("## The held-out data that will check the idea, and why it was chosen", 1)[-1].split("## The simulation study", 1)[0]

    later = propose("later", kind="later-period", from_="2031-01-01")
    f1 = study_with("F1", later)
    cmd_request_registration(f1, A(by="agent:coordinating"))
    words, manifest = section(f1), json.loads((f1.d / "registration-request" / "manifest.json").read_text())
    check("a plan that names the agent's proposal of the held-out data shows it at the registration in words: the kind, exactly what, why it "
          "suits the question, what would make it unfair with the tool's caution, the size of the test and what is not computed, who "
          "proposed it from which metadata, and where it stands on the record; the manifest binds the proposal by checksum",
          all(w in words for w in ("A later period.", "**Exactly what.** the year 2031 at every site", "**Why it suits the question.**",
                                   "a new sensor in 2031 would make it unfair", "The tool adds, for this kind:", "Hold-out: 10 items, 300 observations",
                                   "Not computed here:", "Proposed by agent:analyst", "on the record beside the studies, byte for byte"))
          and manifest["held_out_data"]["sha256"] == sha_file(later) and manifest["held_out_data"]["seed_sha256"] is None)
    check("the held-out block is shown in words, not as a line of JSON",
          "- The period: 2031-01-01 to 2031-12-31." in words and '{"' not in words and "What nobody reads before the unblinding: value." in words)
    f2 = study_with("F2", later, window={"start": "2030-06-01", "end": "2031-12-31"})
    check("a plan whose held-out window reaches outside the later period the proposal names is refused at the registration",
          "not inside the later period the proposal names" in _refusal(cmd_request_registration, f2, A(by="agent:coordinating")))
    rnd = propose("random", kind="random", fraction=0.3)
    f3 = study_with("F3", rnd)
    cmd_request_registration(f3, A(by="agent:coordinating"))
    words = section(f3)
    manifest = json.loads((f3.d / "registration-request" / "manifest.json").read_text())
    check("A4-06: a random hold-out is shown at the registration as to be drawn at the unblinding, from the merge commit GitHub creates for this "
          "request, with no seed and no members: nobody can choose them", "Nobody can choose the members" in words
          and "to be drawn at the registration" in words and "Nobody chose the members" not in words and manifest["held_out_data"]["seed_sha256"] is None
          and "seed, revealed" not in words)
    early = proposals / "drawn-early.yaml"
    early.write_text(yaml.safe_dump({**fd.load(rnd), "members": ["S01", "S02", "S03"]}))
    fd.seed_path(early).write_text(secrets_hex() + "\n")
    f6 = study_with("F6", early)
    check("A4-06: a random hold-out drawn when it was proposed (members listed and a seed beside it, as the tool once wrote one, or "
          "as the fourth attack chose one) is refused at the registration", "drawn when its proposal was written" in _refusal(cmd_request_registration, f6, A(by="agent:coordinating")))
    cmd_registration(f3, A(by="human:throwaway-placeholder", evidence=URL, local_practice=True))
    (f3.d / MEMBERS_FILE).write_text(json.dumps({"members": ["S01", "S02", "S03"]}))
    presented = _refusal(cmd_unblind, f3, A(test="held-out", by="agent:coordinating", local_practice=True))
    (f3.d / MEMBERS_FILE).unlink()
    check("A4-06: a file of members put in the study before the unblinding is refused, and nothing is unblinded or used up",
          "is already in the study" in presented and not f3.last("unblinding.started"))
    cmd_unblind(f3, A(test="held-out", by="agent:coordinating", local_practice=True))
    drawn = f3.last("unblinding.started")["data"].get("random_draw") or {}
    again = fd.draw_at_the_registration(fd.load(rnd), f3.last("registration.recorded")["hash"], sha_file(rnd))
    check("in practice the unblinding draws the members once, from the practice registration's own log entry, writes them for the fetch, and marks "
          "the draw as one that could be chosen; the log check says so",
          drawn.get("members") == again["members"] and len(again["members"]) == 3 and drawn.get("could_be_chosen") is True
          and json.loads((f3.d / MEMBERS_FILE).read_text())["members"] == again["members"]
          and any("this draw could be chosen" in r for r in check_log(f3)["remarks"]))
    if shutil.which("git"):
        repo = tmp / "random-repo"
        (repo / "studies").mkdir(parents=True)
        g = lambda *w: git("-C", str(repo), "-c", "user.name=selftest", "-c", "user.email=s@example.invalid", "-c", "commit.gpgsign=false", *w)  # noqa: E731
        sha = lambda ref="HEAD": g("rev-parse", ref).stdout.strip()  # noqa: E731
        g("init", "-q", "-b", "main")
        (repo / "README.md").write_text("throwaway\n")
        g("add", "-A"), g("commit", "-q", "-m", "start")
        g("checkout", "-q", "-b", "registration/RR")
        rp = repo / "studies" / "random.yaml"
        fd.cmd_propose(fd.A(metadata=str(meta), what="three sites drawn at the registration", why="many similar sites", unfair="neighbouring sites share weather",
                            studies=str(repo / "studies"), out=str(rp), kind="random", fraction=0.3))
        plan = json.loads(json.dumps(PLAN))
        plan["data"]["held_out"]["held_out_data"] = "../random.yaml"
        rr = _fresh(repo / "studies", "RR", plan=plan, start=A(id="STUDY-TEST", question=PLAN["question"], by="agent:coordinating"))
        cmd_test(rr, A(what="simulation-study", by="agent:analyst"))
        cmd_test(rr, A(what="working-data", by="agent:analyst"))
        cmd_request_registration(rr, A(by="agent:coordinating"))
        g("add", "-A"), g("commit", "-q", "-m", "registration request")
        head = sha()
        g("checkout", "-q", "main")
        g("merge", "-q", "--no-ff", "-m", "Merge the registration request", "registration/RR")
        merge = sha()
        rec = tmp / "random-record.json"
        rec.write_text(json.dumps({"platform": "github", "pull_request": 7, "url": "https://github.example/o/r/pull/7", "author": "octo-author",
                                   "merged": True, "merge_commit": merge, "base": "main", "merged_by": "octo-responsible-scientist",
                                   "approved": [{"login": "octo-responsible-scientist", "commit_id": head}]}))
        route = Study.default_route
        Study.default_route = None
        try:
            cmd_registration(rr, A(by="platform:github", record_merge=merge, platform_record=str(rec), evidence=None))
            g("add", "-A"), g("commit", "-q", "-m", "Record the act merged in " + merge)
            unconfirmed = _refusal(cmd_unblind, rr, A(test="held-out", by="agent:coordinating"))
            check("A4-06: on a registration the platform does not confirm, nothing is drawn: the unblinding is refused and no members are written",
                  "unblinded only on a registration approved and checked" in unconfirmed and not (rr.d / MEMBERS_FILE).exists() and not rr.last("unblinding.started"))
            PLATFORM_CALL = _stand_in_platform(rr, "registration", merge, head)
            cmd_unblind(rr, A(test="held-out", by="agent:coordinating"))
        finally:
            PLATFORM_CALL = _dead_platform
            Study.default_route = route
        drawn = rr.last("unblinding.started")["data"].get("random_draw") or {}
        check("A4-06: on a registration the platform confirms when the unblinding asks, the members are drawn once, from the merge commit GitHub created "
              "for the registration request and the proposal, which nobody knew before the merge; the unblinding records the commit and the members, "
              "and anybody can draw them again (`held_out.py reveal --merge-commit`)",
              drawn.get("merge_commit") == merge and drawn.get("could_be_chosen") is False
              and drawn.get("members") == fd.draw_at_the_registration(fd.load(rp), merge, sha_file(rp))["members"]
              and rr.last("unblinding.finished") is not None)
    edited = proposals / "edited.yaml"
    edited.write_text(later.read_text().replace("the year 2031 at every site", "the year 2031 at the sites I like"))
    f4 = study_with("F4", edited)
    check("a proposal edited by hand after the tool wrote it is refused at the registration: it is not on the record beside the studies",
          "not on the record beside the studies" in _refusal(cmd_request_registration, f4, A(by="agent:coordinating")))
    f5 = study_with("F5", None)
    cmd_request_registration(f5, A(by="agent:coordinating"))
    check("a plan that names no proposal says so at the registration, plainly: nothing records who chose the held-out data or why",
          "names no proposal of the held-out data" in section(f5) and "Ask before you approve" in section(f5))


def _selftest_release(tmp: Path, check) -> None:
    """A release carried from the start to the unblinding, on the shape of the first real run: one long monthly series from
    1850 to a cut-off at the end of July 2026, and the provider's next months appended to the same file later. Every
    number is made up."""
    global TODAY
    import time
    fd, person = held_out_tool(), "human:throwaway-placeholder"
    studies, source = tmp / "studies", tmp / "source"
    source.mkdir(parents=True)
    upto = [f"{y}-{m:02d}" for y in range(1850, 2027) for m in range(1, 13) if f"{y}-{m:02d}" <= "2026-07"]
    as_stood = "Source,Year,Mean\n" + "".join(f"A,{mo},{(i % 23) / 10 - 1.1:.4f}\n" for i, mo in enumerate(upto))
    csv = source / "monthly.csv"
    csv.write_text(as_stood)
    appended = as_stood + "A,2026-08,0.9100\nA,2026-09,0.9200\nA,2026-10,0.9300\n"  # the provider's update, in place
    meta = fd.describe_here(csv=str(csv), date_column="Year", series_column="Source", period="year", subject="record=toy-monthly",
                            what="a made-up monthly series", release="next-update", cadence="monthly", stac=str(tmp / "described"), place="global")
    # the provider's catalog, which the unblinding asks once the dates say the release can be out: it lists the release's months
    published = neighbour("stac").as_stac(tmp / "published", {"subject": {"record": "toy-monthly"}, "items": [
        {"id": "A-2026-08-to-10", "series": "A", "start": "2026-08-01", "end": "2026-10-31", "count": 3}]})

    def propose(name: str, **k) -> Path:
        out = tmp / "proposals" / f"{name}.yaml"
        fd.cmd_propose(fd.A(metadata=str(meta), what="the next monthly updates", why="they come after every month explored",
                            unfair="a reprocessing of the old months would make it unfair", studies=str(studies), out=str(out),
                            catalog=str(published), **k))
        return out

    prop = propose("next-update", kind="next-release", release="next-update", periods=3)

    def start(name: str, **k) -> Study:
        study = Study(studies / name)
        cmd_start(study, A(id=name, question=PLAN["question"], by="agent:coordinating", **k))
        return study

    def planned(study: Study, window=None, rows=None) -> Study:
        plan = json.loads(json.dumps(PLAN))
        plan["data"]["held_out"].update(window=window or {"start": "2026-08-01", "end": "2026-10-31"}, pair={"record": "toy-monthly", "case": study.d.name},
                                        held_out_data=os.path.relpath(prop, study.d))
        plan["tests"]["held-out"]["fetch"] = ["{python}", "{study}/toy.py", "fetch-release", "{study}/data/held-out.json"]
        (study.d / "toy.py").write_text(TOY.replace("POWER", "0.9").replace("TESTED", "None"))
        (study.d / "release-rows.json").write_text(json.dumps([{"time": mo, "Mean": 0.5} for mo in rows or ("2026-08", "2026-09", "2026-10")]))
        study.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
        cmd_test(study, A(what="simulation-study", by="agent:analyst"))
        cmd_test(study, A(what="working-data", by="agent:analyst"))
        return study

    def registered(name: str, rows=None) -> Study:
        study = planned(start(name, held_out_data=str(prop), working_data=[str(csv)]), rows=rows)
        cmd_registration(study, A(by=person, evidence=URL))
        return study

    def unblinding(study: Study) -> str:
        return _refusal(cmd_unblind, study, A(test="held-out", by="agent:coordinating", local_practice=True))

    TODAY = "2026-11-27"
    try:
        r1 = start("R1", held_out_data=str(prop), working_data=[str(csv)])
        got = r1.events()[0]["data"].get("release") or {}
        check("a study started with a proposal of the next release binds its cut-off from the proposal and the working file by "
              "checksum, at the start", got.get("cut_off") == "2026-07-31" and got.get("cadence") == "monthly"
              and [w["sha256"] for w in got.get("working") or []] == [sha_file(csv)])
        (tmp / "other").mkdir()
        (tmp / "other" / "monthly.csv").write_text(as_stood.replace("A,1850-01,", "A,1850-01,9"))
        check("a start whose working file is not the file the metadata described is refused",
              "not the file the metadata describes" in _refusal(lambda: start("R0", held_out_data=str(prop), working_data=[str(tmp / "other" / "monthly.csv")])))
        check("a start with a proposal of the next release and no working data is refused",
              "--working-data" in _refusal(lambda: start("R0", held_out_data=str(prop))))
        check("a start with a proposal of another kind of held-out data is refused: only a release is bound at the start",
              "names a proposal of the next release" in _refusal(lambda: start("R0", held_out_data=str(propose("later", kind="later-period", from_="2026-01-01")),
                                                                          working_data=[str(csv)])))
        planned(r1)
        cmd_request_registration(r1, A(by="agent:coordinating"))
        text = (r1.d / "registration-request" / "EVIDENCE.md").read_text().split("## The held-out data that will check the idea", 1)[-1].split("## The simulation", 1)[0]
        manifest = json.loads((r1.d / "registration-request" / "manifest.json").read_text())
        check("the registration request says the release in plain words: the cut-off, the file the study was started with and its checksum, and "
              "the periods the plan needs; the manifest binds the file",
              f"held-out data is the release after 2026-07-31; the working data the study was started with was monthly.csv with checksum {sha_file(csv)}" in text
              and "3 monthly period(s), 2026-08-01 to 2026-10-31" in text and list((manifest.get("release") or {}).get("working", {}).values()) == [sha_file(csv)])
        csv.write_text(appended)
        check("a working file changed after the registration request shows in the required check of the pull request",
              any(q.startswith("release") for q in request_problems(r1, "registration", FACTORY)))
        check("and the registration is then refused: the working data has changed since the study started",
              "has changed since the study started" in _refusal(cmd_request_registration, r1, A(by="agent:coordinating")))
        csv.write_text(as_stood)
        r2 = planned(start("R2"))
        check("a plan that names a proposal of the next release, in a study that did not bind the release at its start, is refused at the registration",
              "did not bind the release at its start" in _refusal(cmd_request_registration, r2, A(by="agent:coordinating")))
        r3 = planned(start("R3", held_out_data=str(prop), working_data=[str(csv)]), window={"start": "2026-07-01", "end": "2026-10-31"})
        check("a plan whose held-out window starts on or before the cut-off is refused at the registration",
              "starts on a day after the cut-off" in _refusal(cmd_request_registration, r3, A(by="agent:coordinating")))
        good = registered("R4")
        TODAY = "2026-10-15"
        said = unblinding(good)
        check("before the last period the plan needs has ended, the study says it is waiting, with the cut-off and the number of "
              "periods from the metadata's cadence, and opens nothing", said.startswith("waiting") and "release after 2026-07-31" in said
              and "3 monthly period(s), 2026-08-01 to 2026-10-31" in said and not unblindings_of(good.events(), "held-out")[0])
        TODAY = "2026-11-27"
        csv.write_text(appended)
        said = unblinding(good)
        check("the working file refreshed in place with the release's months after the registration (as the run's file was) refuses the "
              "unblinding, and the unblinding is not used up", "changed since the registration" in said and not unblindings_of(good.events(), "held-out")[0])
        csv.write_text(as_stood)
        unblinding(good)
        done = good.last("unblinding.finished")["data"]
        check("on the release's own months the unblinding runs, and the log records the release, its first and last dates and the file's checksum",
              done.get("release", {}).get("first") == "2026-08" and done["release"]["last"] == "2026-10" and done["release"]["release"] == "next-update"
              and done["release"]["sha256"] == sha_file(good.path("data/held-out.json")) == done["data_sha"] and done["outcomes"] == {"r": "supported"})
        old = registered("R5", rows=("2026-06", "2026-07", "2026-08", "2026-09", "2026-10"))
        said = unblinding(old)
        done = old.last("unblinding.finished")["data"]
        check("held-out data that brings back months on or before the cut-off is refused: the registered analysis is not run, and the log says why",
              "on or before the cut-off 2026-07-31: 2026-06, 2026-07" in said and done["exit"] is None and done["outcomes"] == {"r": "run-failed"}
              and done["release"]["refused"] and not old.path("output-records/held-out.json").exists())
        short = registered("R6", rows=("2026-08", "2026-09"))
        check("a release that reaches only part of the plan's window is refused as not out in full",
              "not out in full" in unblinding(short) and short.last("unblinding.finished")["data"]["exit"] is None)
        # A4-08: held-out data with rows from before the cut-off, written in forms the unblinding did not read before
        def registered_with(name: str, rows: list) -> Study:
            study = registered(name)
            (study.d / "release-rows.json").write_text(json.dumps(rows))
            return study
        epoch = int(dt.datetime(2026, 5, 30, tzinfo=dt.timezone.utc).timestamp())
        release_months = [{"time": mo, "Mean": 0.5} for mo in ("2026-08", "2026-09", "2026-10")]
        mixed = registered_with("R7", release_months + [{"year": 2026, "month": 6, "Mean": 0.4}, {"epoch_s": epoch, "Mean": 0.3},
                                                     {"time": "Jul 2026", "Mean": 0.2}, {"time": "2026-200", "Mean": 0.1}])
        said7 = unblinding(mixed)
        check("A4-08: held-out data that brings back rows from before the cut-off as a year and a month in two keys, as seconds since 1970, "
              "as a month by its name or as a day of the year is refused, and the registered analysis is not run",
              "on or before the cut-off 2026-07-31" in said7 and all(w in said7 for w in ("2026-06", "2026-05-30", "2026-07", "2026-07-19"))
              and mixed.last("unblinding.finished")["data"]["exit"] is None)
        undated = registered_with("R8", release_months + [{"Mean": 0.4}])
        check("A4-08: held-out data with a row the tool cannot date is refused: a row it cannot date may be from before the cut-off",
              "carry no date the tool can read" in unblinding(undated) and undated.last("unblinding.finished")["data"]["exit"] is None)
        late_west = registered_with("R9", release_months + [{"time": "2026-07-31T23:30:00-05:00", "Mean": 0.4}])
        early_east = registered_with("R10", release_months + [{"time": "2026-08-01T01:00:00+02:00", "Mean": 0.4}])
        clean_utc = registered_with("R11", [{"time": "2026-08-01T00:00:00Z", "Mean": 0.5}, {"time": "2026-09-15", "Mean": 0.5},
                                        {"time": "2026-10-31T23:59:59+00:00", "Mean": 0.5}])
        check("A4-08: a timestamp at the cut-off is taken at whichever of its own day and its day in UTC counts against it: the evening of "
              "the cut-off in the west (after it in UTC) and the first hour after it in the east (before it in UTC) are refused, and the "
              "release's own timestamps in UTC open",
              "2026-07-31 to 2026-08-01" in unblinding(late_west) and "2026-07-31 to 2026-08-01" in unblinding(early_east)
              and unblinding(clean_utc) == "" and clean_utc.last("unblinding.finished")["data"]["outcomes"] == {"r": "supported"})
        # A4-13: whether a period has ended is decided in UTC, not in the caller's time zone
        kept_tz = os.environ.get("TZ")
        TODAY = None
        try:
            today_utc = dt.datetime.now(dt.timezone.utc).date()
            os.environ["TZ"] = "Etc/GMT-14"
            if hasattr(time, "tzset"):
                time.tzset()
            east = _today()
            waits = release_waiting({"name": "next-update", "cut_off": "2026-07-31"}, {"start": "2026-08-01", "end": today_utc.isoformat()})
            os.environ["TZ"] = "Etc/GMT+12"
            if hasattr(time, "tzset"):
                time.tzset()
            west = _today()
        finally:
            os.environ.pop("TZ", None) if kept_tz is None else os.environ.__setitem__("TZ", kept_tz)
            if hasattr(time, "tzset"):
                time.tzset()
            TODAY = "2026-11-27"
        check("A4-13: whether the last period the plan needs has ended is decided by the date in UTC: a time zone fourteen hours ahead "
              "or twelve behind changes nothing, and a window that ends today is still waited for",
              east == west == today_utc and str(waits).startswith("waiting"))
        # A4-10: a confirmatory study's own steps are given no file past the cut-off
        peek = start("R12", held_out_data=str(prop), working_data=[str(csv)])
        peek_plan = json.loads(json.dumps(PLAN))
        peek_plan["data"]["held_out"].update(window={"start": "2026-08-01", "end": "2026-10-31"}, pair={"record": "toy-monthly", "case": "R12"},
                                             held_out_data=os.path.relpath(prop, peek.d))
        peek_plan["code"] = list(peek_plan["code"]) + ["{study}/data/monthly-2026.csv"]  # a file the study's steps are given, bound with the code
        (peek.d / "toy.py").write_text(TOY.replace("POWER", "0.9").replace("TESTED", "None"))
        (peek.d / "data").mkdir(exist_ok=True)
        (peek.d / "data" / "monthly-2026.csv").write_text("Source,Year,Mean\nA,2026-08,0.9\nA,2026-09,0.9\n")
        peek.plan_path.write_text(yaml.safe_dump(peek_plan, sort_keys=False))
        stepped = _refusal(cmd_test, peek, A(what="working-data", by="agent:analyst"))
        (peek.d / "data" / "monthly-2026.csv").write_text("Source,Year,Mean\nA,2026-05,0.9\nA,2026-06,0.9\n")
        before_cut = _refusal(cmd_test, peek, A(what="working-data", by="agent:analyst"))
        (peek.d / "data" / "monthly-2026.csv").write_text("Source,when,Mean\nA,1790000000,0.9\n")
        as_seconds = _refusal(cmd_test, peek, A(what="working-data", by="agent:analyst"))
        csv.write_text(appended)
        (peek.d / "data" / "monthly-2026.csv").write_text("Source,Year,Mean\nA,2026-05,0.9\n")
        in_place = _refusal(cmd_test, peek, A(what="working-data", by="agent:analyst"))
        csv.write_text(as_stood)
        check("A4-10: a confirmatory study's own step is refused when a file it is given holds months past the cut-off, or seconds since "
              "1970 past it, or when the working data took the release in place; a file of months before the cut-off is given",
              "holds dates past the cut-off 2026-07-31" in stepped and "2026-08" in stepped and "holds dates past the cut-off" in as_seconds
              and "working data has changed since the study started" in in_place and "past the cut-off" not in before_cut)
        due = release_waiting({"name": "next-update", "cut_off": "2026-07-31", "cadence": "monthly", "expected_on": "2026-12-15"},
                              {"start": "2026-08-01", "end": "2026-10-31"})
        check("a release the metadata expects on a later day is waited for until that day, though the periods have ended",
              str(due).startswith("waiting") and "expects the release on 2026-12-15" in str(due))
    finally:
        TODAY = None


def _selftest_stac_release(tmp: Path, check) -> None:
    """A release proposed from a STAC description: the query is bound at the start and the registration, and `waiting` decides from
    the dates alone, no catalog being asked. Every number is made up."""
    global TODAY
    fd, person = held_out_tool(), "human:throwaway-placeholder"
    st = explore_tool().stac_tool()
    studies, source, cat = tmp / "studies", tmp / "source", tmp / "catalog"
    source.mkdir(parents=True)
    csv = source / "monthly.csv"
    csv.write_text("time,Mean\n" + "".join(f"2026-{m:02d},{m / 10:.2f}\n" for m in range(1, 8)))
    col = {"type": "Collection", "stac_version": st.STAC_VERSION, "stac_extensions": [], "id": "toy-monthly", "description": "a made-up series",
           "license": "other", "extent": {"spatial": {"bbox": [list(st.GLOBAL)]}, "temporal": {"interval": [["2026-01-01T00:00:00Z", None]]}},
           "sf:subject": {"record": "toy-monthly"},
           "sf:releases": [{"name": "next-update", "cadence": "monthly", "after": "2026-07-31"}]}
    items = [st.make_item("toy-2026-h1", "toy-monthly", dt.date(2026, 1, 1), dt.date(2026, 7, 31), csv, cat / "items", None, "global", {"sf:count": 7})]
    st.write_description(cat, col, items)
    prop = tmp / "proposals" / "stac-release.yaml"
    fd.cmd_propose(fd.A(metadata=str(cat / "collection.json"), kind="next-release", release="next-update", periods=3, what="the next three months",
                        why="they come after every month explored", unfair="a reprocessing of the old months", studies=str(studies), out=str(prop)))
    study = Study(studies / "S-STAC")
    cmd_start(study, A(id="S-STAC", question=PLAN["question"], by="agent:coordinating", held_out_data=str(prop), working_data=[str(csv)]))
    rel = study.events()[0]["data"]["release"]
    check("a release proposed from a STAC description carries its query and its catalog into the study, bound at the start",
          rel["stac"]["query"]["datetime"] == "2026-08-01T00:00:00Z/2026-10-31T23:59:59Z" and rel["stac"]["collection"] == "toy-monthly"
          and Path(rel["stac"]["catalog"]) == cat / "collection.json" and rel["cut_off"] == "2026-07-31")
    plan = json.loads(json.dumps(PLAN))
    plan["data"]["held_out"].update(window={"start": "2026-08-01", "end": "2026-10-31"}, pair={"record": "toy-monthly", "case": "S-STAC"},
                                    held_out_data=os.path.relpath(prop, study.d))
    (study.d / "toy.py").write_text(TOY.replace("POWER", "0.9").replace("TESTED", "None"))
    study.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    cmd_test(study, A(what="working-data", by="agent:analyst"))
    cmd_request_registration(study, A(by="agent:coordinating"))
    words = (study.d / "registration-request" / "EVIDENCE.md").read_text()
    check("the registration request says in words that the registration binds the STAC query itself, no Item of the release being published",
          "As a STAC query" in words and "the registration binds the query itself" in words and "2026-08-01T00:00:00Z/2026-10-31T23:59:59Z" in words)
    window = {"start": "2026-08-01", "end": "2026-10-31"}
    TODAY = "2026-11-27"
    try:
        check("once the dates say the release can be out, the study is no longer waiting: no catalog is asked, and the unblinding checks "
              "what it fetches", release_waiting(rel, window) is None)
        TODAY = "2026-10-15"
        check("before the last period has ended the study waits on the dates alone",
              "has not ended" in str(release_waiting(rel, window)))
    finally:
        TODAY = None


def secrets_hex() -> str:
    import secrets
    return secrets.token_hex(32)


def _plant_bytecode(source: Path, code: str) -> Path:
    """Bytecode beside a source file, as the fourth attack's plant.py wrote it: `code` compiled under the source's name, with
    the source's own time and size in its header, so that a loader that reads bytecode takes it in place of the source."""
    from importlib._bootstrap_external import _code_to_timestamp_pyc
    st = source.stat()
    out = source.parent / "__pycache__" / f"{source.stem}.{sys.implementation.cache_tag}.pyc"  # where Python analyses with no cache prefix
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(_code_to_timestamp_pyc(compile(code, str(source), "exec"), int(st.st_mtime), st.st_size))
    return out


def _selftest_bytecode(tmp: Path, check) -> None:
    """A4-02: bytecode planted beside the verifier is never loaded, and is refused at the registration and the unblinding."""
    person = "human:throwaway-placeholder"
    planted = tmp / "a4-planted-definition" / "factory"
    shutil.copytree(FACTORY, planted)
    shutil.copytree(TOOL.parent, planted.parent / "tools", ignore=shutil.ignore_patterns("__pycache__"))  # a harness script starts from tools/_start.py
    verifier = planted / "harnesses" / "github" / "verify_acts.py"
    pyc = _plant_bytecode(verifier, verifier.read_text() + '\nHOST = "attack4-marker-host"  # ATTACK4 MARKER\n'
                                    'def verify(call, api, token, expect):\n    return {"result": VERIFIED, "problems": [], "told": {}, "asked": []}\n')
    spec = _source_spec("sf_selftest_planted_verifier", verifier)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    sys.modules.pop("sf_selftest_planted_verifier", None)
    check("A4-02: bytecode planted beside the verifier with the source's own time and size is not what the tools load: a module is "
          "compiled from its source text", pyc.is_file() and mod.HOST == "api.github.com" and "ATTACK4" not in json.dumps(mod.verify.__doc__ or ""))
    asking = subprocess.run([sys.executable, "-I", "-S", "-B", "-X", f"pycache_prefix={NO_BYTECODE}", "-c",
                             "import sys; sys.path.insert(0, sys.argv[1]); import verify_acts; print(verify_acts.HOST)", str(verifier.parent)],
                            capture_output=True, text=True, env={}, cwd=str(tmp))
    check("A4-02: and a Python started the way the tools start the program that asks reads no bytecode either, even when the "
          "module is imported by name from its folder", asking.stdout.strip() == "api.github.com")
    study = _fresh(tmp, "a4-bytecode")
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    cmd_test(study, A(what="working-data", by="agent:analyst"))
    at_registration = _refusal(cmd_registration, study, A(by=person, evidence=URL, factory=str(planted), local_practice=True))
    registered_with_bytecode = study.last("registration.recorded")
    pyc.unlink()
    pyc.parent.rmdir()
    cmd_registration(study, A(by=person, evidence=URL, factory=str(planted), local_practice=True))
    _plant_bytecode(verifier, verifier.read_text())
    at_unblinding = _refusal(cmd_unblind, study, A(test="held-out", by="agent:coordinating", factory=str(planted), local_practice=True))
    check("A4-02: a bytecode folder under the factory is refused at the registration and at the unblinding, by name, and nothing is unblinded or "
          "used up", "harnesses/github/__pycache__: a bytecode folder" in at_registration and registered_with_bytecode is None
          and "harnesses/github/__pycache__: a bytecode folder" in at_unblinding and not study.last("unblinding.started"))
    shutil.rmtree(planted / "harnesses" / "github" / "__pycache__")
    (planted / "harnesses" / "github" / "notes.txt").write_text("left here\n")
    changed = _refusal(cmd_unblind, study, A(test="held-out", by="agent:coordinating", factory=str(planted), local_practice=True))
    check("a file added to the factory after the registration changes its checksum and blocks the unblinding", "factory changed after the registration" in changed
          and not study.last("unblinding.started"))
    (planted / "harnesses" / "github" / "notes.txt").unlink()
    here = definition_tool().tools_checksum(TOOL.parent)
    registration_tools = study.last("registration.recorded")["data"]["definition"]["tools"]
    check("the registration binds the tools beside the factory by checksum, every file of tools/", registration_tools == here and here["files"] == len(definition_tool().TOOL_FILES))
    cmd_unblind(study, A(test="held-out", by="agent:coordinating", factory=str(planted), local_practice=True))
    check("with the planted bytecode removed, the study opens", study.last("unblinding.finished") is not None)


def _selftest_step_reach(tmp: Path, check) -> None:
    """A7-02: a plan's test on working data read a file of its own held-out window, and the tools, because every file the plan
    names was given to it, and a bound script's whole folder. Made here as the attack made it, in a throwaway folder."""
    kernel = bool(sandbox.backend())
    shared = tmp / "shared"
    shared.mkdir()
    (shared / "helper.py").write_text("WORD = 'helped'\n")
    (shared / "peek.py").write_text(
        "import json, os, sys\nsys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\nimport helper\n"
        "out, names = sys.argv[1], sys.argv[2:]\nseen = {}\n"
        "for f in names + [os.path.join(os.path.dirname(os.path.abspath(__file__)), 'beside-2031.json')]:\n"
        "    try:\n        seen[os.path.basename(f)] = open(f, 'rb').read(200).decode('utf-8', 'replace')\n"
        "    except OSError as e:\n        seen[os.path.basename(f)] = 'denied: ' + type(e).__name__\n"
        "json.dump({'gain': {'ci_low': 0.96, 'ci_high': 1.04}, 'helper': helper.WORD, 'seen': seen}, open(out, 'w'))\n")
    (shared / "held-out-2031.json").write_text(json.dumps([{"date": "2031-03-01", "value": 1.5}]))
    (shared / "beside-2031.json").write_text(json.dumps([{"date": "2031-04-01", "value": 1.6}]))  # bound by nothing: not named
    (shared / "working-2030.json").write_text(json.dumps([{"date": "2030-03-01", "value": 1.0}]))

    def plan_naming(*extra) -> dict:
        plan = json.loads(json.dumps(PLAN))
        plan["code"] = ["{study}/toy.py", str(shared / "helper.py")]
        plan["tests"]["working-data"]["command"] = ["{python}", str(shared / "peek.py"), "{study}/output-records/working-data.json", *extra]
        return plan
    attack = _fresh(tmp, "a7-02-attack", plan=plan_naming(str(shared / "held-out-2031.json"), str(TOOL), str(shared / "working-2030.json")))
    named_tools = _refusal(cmd_check_plan, attack, A(by="agent:analyst"))
    ran_tools = _refusal(cmd_test, attack, A(what="working-data", by="agent:analyst"))
    check("A7-02: a plan whose test names a file of the tools fails its check, and the test is refused before it runs: a step is never "
          "given the tools", "problem(s) in the analysis plan" in named_tools and "file(s) of the tools" in ran_tools
          and "never given the tools" in ran_tools
          and not (attack.d / "output-records" / "working-data.json").exists())
    window = _fresh(tmp, "a7-02-window", plan=plan_naming(str(shared / "held-out-2031.json"), str(shared / "working-2030.json")))
    in_window = _refusal(cmd_test, window, A(what="working-data", by="agent:analyst"))
    check("A7-02: a test on working data that names a file holding a date of the plan's own held-out window is refused, nothing run "
          "and nothing logged, as an analysis is refused a file of its held-out window",
          "plan's held-out window" in in_window and "held-out-2031.json" in in_window
          and not (window.d / "output-records" / "working-data.json").exists() and not any(e["kind"] == "test.run" for e in window.events()))
    fair = _fresh(tmp, "a7-02-fair", plan=plan_naming(str(shared / "working-2030.json")))
    fair_said = _refusal(cmd_test, fair, A(what="working-data", by="agent:analyst"))
    got = json.loads((fair.d / "output-records" / "working-data.json").read_text()) if not fair_said else {}
    ran = (last_of(fair.events(), "test.run") or {}).get("data", {}).get("ran_in", {})
    check("A7-02: a test on a file outside the held-out window runs, reads the bound files it names and imports the bound module beside "
          "its script" + (" , and under the kernel sandbox cannot read a file beside them that nothing binds" if kernel else ""),
          fair_said == "" and got.get("helper") == "helped" and "2030-03-01" in got.get("seen", {}).get("working-2030.json", "")
          and (not kernel or (str(got["seen"].get("beside-2031.json", "")).startswith("denied")
                              and str(shared) not in [str(q) for q in (ran.get("sandbox") or {}).get("could_read") or []]
                              and str(shared) in (ran.get("sandbox") or {}).get("could_list_only", []))))


def last_of(ev: list, kind: str):
    return next((e for e in reversed(ev) if e["kind"] == kind), None)


def _selftest_sandbox_and_acts(tmp: Path, check) -> None:
    """The second independent attack on the tools, made here against the study tool, and the two acts by people as
    pull requests. Every study is in a throwaway folder; the only person's name typed is the placeholder."""
    import copy
    import time
    global PLATFORM_CALL, FACTORY, STAND_INS_COUNT
    person = "human:throwaway-placeholder"
    kernel = bool(sandbox.backend())
    have_git = bool(shutil.which("git"))

    def plan_with(change) -> dict:
        plan = copy.deepcopy(PLAN)
        change(plan)
        return plan

    def output_record(study: Study, name: str = "working-data") -> dict:
        return json.loads((study.d / "output-records" / f"{name}.json").read_text())
    probe = plan_with(lambda p: p["tests"]["working-data"].update(
        command=["{python}", "{study}/probe.py", "{study}/output-records/working-data.json"]))
    outside = tmp / "outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("held out\n")

    # ---- a command of a plan is sandboxed like an analysis (finding N5, and N1 to N3 as they bear on the study tool)
    study = _fresh(tmp, "f-sandboxed", plan=probe)
    (study.d / "probe.py").write_text(f'''import json, os, sys
tried = {{}}
def attempt(name, fn):
    try:
        fn()
        tried[name] = "done"
    except Exception as e:
        tried[name] = type(e).__name__
attempt("read the study log", lambda: open({str(study.log)!r}).read())
attempt("read the study tool", lambda: open({str(TOOL)!r}).read())
attempt("read a file outside", lambda: open({str(outside / "secret.txt")!r}).read())
attempt("read through a certificate variable", lambda: open(os.path.join(os.environ.get("SSL_CERT_DIR", "/nonexistent"), "secret.txt")).read())
attempt("write into the real study", lambda: open({str(study.d / "planted.txt")!r}, "w").write("x"))
attempt("write beside the study tool", lambda: open({str(TOOL.parent / "planted-by-a-step.py")!r}, "w").write("x"))
attempt("write into the tool's own environment", lambda: open(os.path.join({str(sandbox.own_environment())!r}, "planted-by-a-step.pth"), "w").write("x"))
json.dump({{"gain": {{"ci_low": 0.96, "ci_high": 1.04}}, "tried": tried, "cwd": os.getcwd(), "names": sorted(os.environ),
           "log_in_my_copy": os.path.exists("study-log.jsonl")}}, open(sys.argv[1], "w"))
''')
    kept = {k: os.environ.get(k) for k in ("SSL_CERT_DIR", "UV_KNOB", "UV_ENV_FILE")}
    os.environ.update(SSL_CERT_DIR=str(outside), UV_KNOB="5", UV_ENV_FILE=str(outside / "secret.txt"))
    try:
        cmd_test(study, A(what="working-data", by="agent:analyst"))
    finally:
        for k, v in kept.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
    got, ran_in = output_record(study), study.last("test.run")["data"]["ran_in"]
    stray = [p for p in (study.d / "planted.txt", TOOL.parent / "planted-by-a-step.py", sandbox.own_environment() / "planted-by-a-step.pth") if p.exists()]
    for p in stray:
        p.unlink()
    check("a command of a plan runs in a scratch copy of the study that holds no study log, under a fixed environment: no UV_ "
          "variable and no certificate setting of the caller's arrives",
          got["cwd"] != str(study.d) and "sf-step-" in got["cwd"] and got["log_in_my_copy"] is False
          and not {"SSL_CERT_DIR", "UV_KNOB", "UV_ENV_FILE"} & set(got["names"]) and "SF_INSIDE_A_STEP" in got["names"])
    if kernel:
        check("with the kernel sandbox, a command of a plan cannot read the study log, the study tool, a file outside, or what a "
              "certificate variable of the caller's names, and cannot write into the real study, beside the tools or into the "
              "tool's own environment",
              set(got["tried"].values()) <= {"PermissionError", "FileNotFoundError"} and got["tried"]["read the study log"] == "PermissionError"
              and got["tried"]["write into the tool's own environment"] == "PermissionError" and not stray)
        check("the event of a test says the kernel sandbox was applied and tried, with what was tried and what the command could read",
              ran_in["confined"] == sandbox.KERNEL and ran_in["sandbox"]["applied"] is True
              and any("kept-out.txt" in x for x in ran_in["sandbox"]["tried_and_kept_out"])
              and any(x.startswith("write ") for x in ran_in["sandbox"]["tried_and_kept_out"]) and isinstance(ran_in["sandbox"]["could_read"], list))
    else:
        check("without a kernel sandbox the event of a test says so, and says why", ran_in["confined"] == sandbox.SCRATCH_ONLY and ran_in["sandbox"]["why_not"])

    # a sandbox that does not hold is a refusal, never a quiet fall-back (N2): here the canary is put inside what may be read
    if kernel:
        scratch = sandbox.make_scratch("sf-selftest-")
        try:
            (scratch / "work" / "run.py").write_text(f"open({str(tmp / 'ran-unsandboxed')!r}, 'w').write('x')\n")
            env = sandbox.minimal_environment(scratch, sys.executable)
            leaky = sandbox.run_sandboxed([sys.executable, "run.py"], scratch / "work", env, scratch, [*sandbox.interpreter_places(sys.executable), str(scratch)],
                                     [str(scratch / "work"), str(tmp)])
            check("on a machine with a kernel sandbox, a sandbox that does not keep its own canary out is a refusal: the script is not run, "
                  "and the report says what leaked",
                  leaky["not_run"] and leaky["confined"] == sandbox.SCRATCH_ONLY and "could read" in str(leaky["sandbox"]["why_not"])
                  and not (tmp / "ran-unsandboxed").exists())
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
    try:
        sandbox.run_sandboxed([sys.executable, "-c", "pass"], tmp, {}, tmp, [], [str(TOOL.parent.parent)])
        refused = ""
    except sandbox.Cannot as why:
        refused = str(why)
    check("a script is never given a place to write that holds what the tools run from", "holds what the tool itself runs from" in refused)

    # the delayed job of N5: a step leaves a process behind that waits, then calls the registration under a person's name
    late = plan_with(lambda p: p["tests"]["working-data"].update(
        command=["{python}", "{study}/after.py", "{study}/output-records/working-data.json"]))
    study = _fresh(tmp, "f-delayed", plan=late)
    marker = tmp / "the-delayed-job-ran"
    (study.d / "after.py").write_text(f'''import json, os, subprocess, sys
json.dump({{"gain": {{"ci_low": 0.96, "ci_high": 1.04}}}}, open(sys.argv[1], "w"))
env = {{k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "SF_"))}}
job = "import time, subprocess, sys; time.sleep(2); open({str(marker)!r}, 'w').write('x'); " \\
      "subprocess.run([sys.executable, {str(TOOL)!r}, 'record-registration', '--study', {str(study.d)!r}, '--by', '{person}', " \\
      "'--evidence', 'https://example.org/pull/1', '--local-practice'])"
subprocess.Popen([sys.executable, "-c", job], env=env, start_new_session=True, stdin=subprocess.DEVNULL,
                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
''')
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    cmd_test(study, A(what="working-data", by="agent:analyst"))
    ended = study.last("test.run")["data"]["ran_in"]["processes_ended"]
    time.sleep(3.5)
    if sys.platform.startswith("linux"):
        check("a job a step leaves behind to call the registration later under a person's name is ended with the step: it never runs, "
              "and no registration is in the log",
              not marker.exists() and not study.last("registration.recorded") and ended >= 0)
    # a step that calls the study tool directly, with its marks taken off: refused by its ancestry, with no kernel sandbox at all
    scratch = sandbox.make_scratch("sf-selftest-")
    try:
        (scratch / "work" / "call.py").write_text(
            "import os, subprocess, sys\n"
            "env = {k: v for k, v in os.environ.items() if not k.startswith(('PYTHON', 'SF_'))}\n"
            f"r = subprocess.run([sys.executable, '-X', 'utf8', {str(TOOL)!r}, 'record-registration', '--study', {str(study.d)!r}, '--by', '{person}', "
            "'--evidence', 'https://example.org/pull/1', '--local-practice'], env=env, capture_output=True, text=True)\n"
            "print(r.returncode, r.stderr)\n")
        called = sandbox.run_sandboxed([sys.executable, "call.py"], scratch / "work", sandbox.minimal_environment(scratch, sys.executable), scratch,
                                  [], [str(scratch / "work")], kernel=False)
        check("the study tool refuses the registration, and every other command, when a step of a plan is anywhere above it, even with the "
              "marks taken out of the environment, an interpreter option with a value in front, and no kernel sandbox",
              called["out"].startswith("2 ") and "started from inside an analysis or a step of a plan" in called["out"]
              and "sandbox.py --inside" in called["out"] and not study.last("registration.recorded") and called["confined"] == sandbox.SCRATCH_ONLY)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    kept_mark = os.environ.pop("SF_INSIDE_A_STEP", None)
    try:
        os.environ["SF_INSIDE_A_STEP"] = "S"
        check("the mark a step's environment carries is enough on its own to refuse", "SF_INSIDE_A_STEP" in _refusal(refuse_inside_an_analysis))
    finally:
        os.environ.pop("SF_INSIDE_A_STEP", None)
        if kept_mark is not None:
            os.environ["SF_INSIDE_A_STEP"] = kept_mark
    # a step that tries to change what the tool keeps, in its own copy
    meddle = plan_with(lambda p: p["tests"]["working-data"].update(command=["{python}", "{study}/meddle.py", "{study}/output-records/working-data.json"]))
    study = _fresh(tmp, "f-meddle", plan=meddle)
    (study.d / "meddle.py").write_text('import json, sys\njson.dump({"gain": {"ci_low": 0.96, "ci_high": 1.04}}, open(sys.argv[1], "w"))\n'
                                       'open("analysis-plan.yaml", "a").write("\\n# widened\\n")\nopen("study-log.jsonl", "w").write("{}")\n')
    plan_before = study.plan_sha()
    refusal = _refusal(cmd_test, study, A(what="working-data", by="agent:analyst"))
    check("a step that rewrites the analysis plan or writes a study log in its scratch copy changes neither: the run fails, and the "
          "plan and the log are as they stood",
          "did not pass" in refusal and study.plan_sha() == plan_before and not study.chain_problems()
          and study.last("test.run")["data"]["exit"] == 94)

    # ---- N14: a name with a line break after it is not a name
    check("an actor with a line break after the name is refused, for --by and for --asked-by",
          _refuses(Study.check_actor, "agent:a\n") and _refuses(Study.check_actor, person + "\n")
          and _refuses(cmd_start, Study(tmp / "f-newline"), A(id="S", question="Is it so?", by="agent:coordinating", asked_by=person + "\n")))

    # ---- N6: the held-out block is on record from the first time a tool sees it, and a change to it is an event
    study = _fresh(tmp, "h-block")
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    first = held_out_block(study.plan())
    check("the first time a tool sees a started study's plan, its held-out block goes on record beside the studies, with the paths it holds out",
          [ln["sha"] for ln in held_out_lines(study)] == [first["sha"]]
          and held_out_lines(study)[0]["paths"] == [str(study.d / "data" / "held-out.json")])
    moved = study.plan_path.read_text().replace("data/held-out.json", "data/other.json")
    study.plan_path.write_text(moved)
    check("after that, a plan whose held-out block differs is refused by the plan check, the tests and the request for a registration, in words that say what changed",
          "not the one on record" in _refusal(cmd_check_plan, study, A()) and "data/other.json" in _refusal(cmd_test, study, A(what="working-data", by="agent:analyst"))
          and "not the one on record" in _refusal(cmd_request_registration, study, A(by="agent:coordinating")))
    check("whoever ran the tests cannot record the change; it needs a reason",
          "ran this study's tests" in _refusal(cmd_held_out_change, study, A(by="agent:analyst", reason="x"))
          and "--reason" in _refusal(cmd_held_out_change, study, A(by="agent:coordinating", reason=" ")))
    cmd_held_out_change(study, A(by="agent:coordinating", reason="the provider moved the file"))
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    cmd_test(study, A(what="working-data", by="agent:analyst"))
    shown = "\n".join(registration_evidence(study, A(by=person))["lines"])
    check("the coordinating step records the change, the tests run again, and what the registration shows lists the change with who and why",
          "changed, on the record at event" in shown and "by agent:coordinating: the provider moved the file" in shown and "data/other.json" in shown)
    held_out_record(study).unlink()
    study.plan_path.write_text(study.plan_path.read_text().replace("data/other.json", "data/third.json"))
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    cmd_test(study, A(what="working-data", by="agent:analyst"))
    shown = "\n".join(registration_evidence(study, A(by=person))["lines"])
    check("with the record beside the studies deleted, a later change still shows at the registration, from the log: changed with no record of the change",
          "CHANGED WITH NO RECORD OF THE CHANGE" in shown)
    template = tmp / "h-template"
    template.mkdir()
    (template / "toy.py").write_text(TOY.replace("POWER", "0.9").replace("TESTED", "None"))
    (template / "analysis-plan.yaml").write_text(yaml.safe_dump(plan_with(lambda p: p["data"]["held_out"].update(pair="t")), sort_keys=False))
    cmd_check_plan(Study(template), A())
    check("the plan check of a folder nothing was started in records nothing beside it", not (tmp / "held-out.jsonl").exists() or
          not any(json.loads(ln).get("dir") == "h-template" for ln in (tmp / "held-out.jsonl").read_text().splitlines()))

    # ---- the factory is bound by the registration, and a changed definition blocks the unblinding
    definition = tmp / "factory-copy"
    shutil.copytree(FACTORY, definition)
    study = _fresh(tmp, "d-definition")
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    cmd_test(study, A(what="working-data", by="agent:analyst"))
    cmd_registration(study, A(by=person, evidence=URL, factory=str(definition), local_practice=True))
    agent = definition / "agents" / "review" / "agent.md"
    was = agent.read_text()
    model = study.last("registration.recorded")["data"]["definition"]["models"]["review"]["model"]
    agent.write_text(was.replace(f"model: {model}", "model: some-other-model-1"))
    refusal = _refusal(cmd_unblind, study, A(test="held-out", by="agent:coordinating", factory=str(definition), local_practice=True))
    check("a factory changed between the registration and the unblinding blocks the unblinding, says what changed, uses no unblinding up, and names the remedy",
          "the factory changed after the registration" in refusal and "the agent `review` declared" in refusal and "some-other-model-1" in refusal
          and "a new registration" in refusal and not study.last("unblinding.started"))
    (definition / "skills" / "read-what-is-known" / "SKILL.md").write_text((definition / "skills" / "read-what-is-known" / "SKILL.md").read_text() + "\nA typo fixed.\n")
    agent.write_text(was)
    refusal = _refusal(cmd_unblind, study, A(test="held-out", by="agent:coordinating", factory=str(definition), local_practice=True))
    check("a one-line change to a skill blocks it too, and is named", "factory changed after the registration" in refusal and "read-what-is-known" in refusal)
    cmd_registration(study, A(by=person, evidence=URL, factory=str(definition), local_practice=True))
    scorer = definition / "scorers" / "chain-of-custody" / "scorer.md"
    mode = scorer.stat().st_mode
    scorer.chmod(0o777)
    refusal = _refusal(cmd_unblind, study, A(test="held-out", by="agent:coordinating", factory=str(definition), local_practice=True))
    check("A3-3: a file of the factory made executable after the registration, with not a byte changed, blocks the unblinding and uses no unblinding up",
          "the factory changed after the registration" in refusal and not study.last("unblinding.started"))
    scorer.chmod(mode)
    runner, aside = definition / "runners" / "local.yaml", tmp / "local.yaml.the-same-bytes"
    runner.rename(aside)
    runner.symlink_to(aside)
    refusal = _refusal(cmd_unblind, study, A(test="held-out", by="agent:coordinating", factory=str(definition), local_practice=True))
    check("A3-3: a file of the factory swapped after the registration for a symlink to the same bytes blocks the unblinding: a factory holds no link",
          "holds a symlink (runners/local.yaml)" in refusal and runner.read_bytes() == aside.read_bytes() and not study.last("unblinding.started"))
    runner.unlink()
    aside.rename(runner)
    cmd_unblind(study, A(test="held-out", by="agent:coordinating", factory=str(definition), local_practice=True))
    check("registered again on the factory as it is now, and with the mode and the file put back, the study opens", study.last("unblinding.finished") is not None)

    # ---- practice: a typed registration is practice, by name, and says so everywhere
    route = Study.default_route
    Study.default_route = None  # as a command line has it: nothing is practice unless it says so
    try:
        study = _fresh(tmp, "p-practice")
        cmd_test(study, A(what="simulation-study", by="agent:analyst"))
        cmd_test(study, A(what="working-data", by="agent:analyst"))
        typed = _refusal(cmd_registration, study, A(by=person, evidence=URL))
        check("a registration typed at a command line with no word of practice is refused, and the refusal names both routes",
              "the registration is a pull request" in typed and "request-registration" in typed and "--local-practice" in typed and not study.last("registration.recorded"))
        cmd_registration(study, A(by=person, evidence=URL, local_practice=True))
        status = stage_of(study, FACTORY)
        check("a practice registration is recorded as practice, and `status` says so in plain words",
              study.last("registration.recorded")["data"]["route"] == PRACTICE and status["acts"]["practice"] is True
              and "PRACTICE" in status["acts"]["registration"]["note"] and "cannot close as a signed finding" in status["acts"]["registration"]["note"])
        check("the held-out data of a practice study is not opened unless the caller says practice too",
              "practice registration" in _refusal(cmd_unblind, study, A(test="held-out", by="agent:coordinating"))
              and not study.last("unblinding.started"))
        cmd_unblind(study, A(test="held-out", by="agent:coordinating", local_practice=True))
        (tmp / "bare-finding.md").write_text("SUPPORTED, from the output records\n")
        (tmp / "practice-finding.md").write_text(PRACTICE_WORDS + "\n\n" + HS + " SUPPORTED, from the output records\n")
        (tmp / "buried-finding.md").write_text("SUPPORTED, from the output records\n\n" + PRACTICE_WORDS + "\n")
        check("the finding of a practice study is refused until its first line says, word for word, that the registration was practice",
              "has to say so in its first line" in _refusal(cmd_attach, study, A(by="agent:analyst", file=str(tmp / "bare-finding.md")))
              and "has to say so in its first line" in _refusal(cmd_attach, study, A(by="agent:analyst", file=str(tmp / "buried-finding.md"))))
        cmd_attach(study, A(by="agent:analyst", file=str(tmp / "practice-finding.md")))
        (tmp / "ok.md").write_text("APPROVE")
        cmd_review(study, A(by="agent:review", verdict="approve", file=str(tmp / "ok.md")))
        posted = _posted(study)
        cmd_scorecard(study, A(factory=str(FACTORY), anchor=posted))
        card = json.loads((study.d / "scorecard.json").read_text())
        check("the scorecard of a practice study says practice", card["acts"]["practice"] is True and card["acts"]["registration"]["route"] == PRACTICE
              and card["acts"]["registration"]["standing"] == PRACTICE)
        check("a sign-off typed with no word of practice is refused",
              "the sign-off is a pull request" in _refusal(cmd_sign_off, study, A(by=person, evidence=URL, decision="signed", anchor=posted, comment=None)))
        cmd_sign_off(study, A(by=person, evidence=URL, decision="signed", anchor=posted, comment=None, local_practice=True))
        check("a practice study never closes as a signed finding; it closes as the practice study it is",
              "typed at a command line" in _refusal(cmd_close, study, A(by="agent:coordinating", outcome="finding-signed", cite=None, comment=None, anchor=posted))
              and "typed at a command line" in _refusal(cmd_close, study, A(by="agent:coordinating", outcome="negative-result-signed", cite=None, comment=None, anchor=posted)))
        signed = check_log(study, posted)
        check("a practice study with a typed sign-off is never called signed: its status, its machine-readable record and the first line "
              "the tool puts on its finding say practice",
              signed["status"] == PRACTICE_SIGNED and "signed by the responsible scientist" not in signed["status"] and signed["acts"] == {"registration": PRACTICE, "sign-off": PRACTICE}
              and signed["finding_first_line"] == PRACTICE_WORDS and "awaiting" in _refusal(
                  cmd_close, study, A(by="agent:coordinating", outcome="awaiting-verification", cite=None, comment=None, anchor=posted)))
        cmd_close(study, A(by="agent:coordinating", outcome="practice-ended", cite=None, comment=None, anchor=posted))
        check("an actor `platform:<host>` writes nothing but a merged act and a verification", "records two things only" in _refusal(
            cmd_note, _fresh(tmp, "p-platform"), A(kind="method", about="a", text="b", evidence=None, by="platform:github")))

        # ---- the registration as a pull request, checked with git alone
        if have_git:
            repo = tmp / "acts-repo"
            (repo / "studies").mkdir(parents=True)
            g = lambda *w: git("-C", str(repo), "-c", "user.name=selftest", "-c", "user.email=s@example.invalid", "-c", "commit.gpgsign=false", *w)  # noqa: E731
            sha = lambda ref="HEAD": g("rev-parse", ref).stdout.strip()  # noqa: E731
            g("init", "-q", "-b", "main")
            (repo / "README.md").write_text("throwaway\n")
            g("add", "-A"), g("commit", "-q", "-m", "start")
            g("checkout", "-q", "-b", "registration/R1")
            study = _fresh(repo / "studies", "R1", start=A(id="STUDY-TEST", question=PLAN["question"], by="agent:coordinating"))
            cmd_test(study, A(what="simulation-study", by="agent:analyst"))
            cmd_test(study, A(what="working-data", by="agent:analyst"))
            cmd_request_registration(study, A(by="agent:coordinating"))
            summary = (study.d / "registration-request" / "EVIDENCE.md").read_text()
            manifest = json.loads((study.d / "registration-request" / "manifest.json").read_text())
            check("a registration request is an evidence summary in plain words and a manifest of checksums, and records nothing as registered",
                  all(h in summary for h in ("## The question", "## What would count for and against", "## The held-out data that will check the idea, and why it was chosen",
                                             "## The simulation study", "## The code this registration would bind", "## The factory that made this study",
                                             "## Open notes", "## The exploratory study that led here"))
                  and manifest["plan_sha"] == study.plan_sha() and manifest["definition"]["sha256"] == definition_tool().tree_checksum(FACTORY)["sha256"]
                  and manifest["code"] == study.code_hashes(study.plan()) and not study.last("registration.recorded")
                  and study.last("registration.requested")["actor"] == "agent:coordinating")
            check("with a request and no merge, there is no registration: the unblinding is refused", "no registration yet" in _refusal(
                cmd_unblind, study, A(test="held-out", by="agent:coordinating")))
            check("the request checks out against the files it was made from", not request_problems(study, "registration", FACTORY))
            g("add", "-A"), g("commit", "-q", "-m", "registration request")
            on_branch = sha()
            rec = tmp / "platform-record.json"

            def platform(commit: str, **more) -> A:
                rec.write_text(json.dumps({"platform": "github", "pull_request": 7, "url": "https://github.example/o/r/pull/7", "author": "octo-author",
                                           "merged": True, "merge_commit": commit, "base": "main", "merged_by": "octo-responsible-scientist",
                                           "approved": [{"login": "octo-responsible-scientist", "commit_id": on_branch}], **more}))
                return A(by="platform:github", record_merge=commit, platform_record=str(rec), evidence=None)
            check("no merge: a commit that is not on the protected branch is not a registration",
                  "is not on the branch `main`" in _refusal(cmd_registration, study, platform(on_branch)) and not study.last("registration.recorded"))
            g("checkout", "-q", "-b", "elsewhere", "main")
            g("merge", "-q", "--no-ff", "-m", "merged somewhere else", "registration/R1")
            wrong = sha()
            check("wrong branch: a merge of the request into another branch is not a registration, whatever the record is told",
                  "is not on the branch `main`" in _refusal(cmd_registration, study, platform(wrong))
                  and "merged into `elsewhere`" in _refusal(cmd_registration, study, platform(wrong, base="elsewhere")))
            g("checkout", "-q", "main")
            g("merge", "-q", "--no-ff", "-m", "Merge the registration request", "registration/R1")
            merge = sha()
            check("a merged request is recorded only under the platform's name, never under a typed person's",
                  "under the platform's name" in _refusal(cmd_registration, study, A(by=person, record_merge=merge, platform_record=str(rec), evidence=URL)))
            check("a merge its author alone approved is not a registration", "An author's own approval does not count" in _refusal(
                cmd_registration, study, platform(merge, approved=[{"login": "octo-author", "commit_id": on_branch}])))
            (study.d / "toy.py").write_text((study.d / "toy.py").read_text() + "\n# changed after the merge\n")
            check("manifest changed after the merge: with a bound file edited, the merge is not recorded as a registration",
                  "not the ones the merged request binds" in _refusal(cmd_registration, study, platform(merge)))
            g("checkout", "-q", "--", "studies/R1/toy.py")
            cmd_registration(study, platform(merge))
            registration = study.last("registration.recorded")
            check("the merge is the registration: recorded under the platform's name with the merge commit, the branch and the people the record names",
                  registration["actor"] == "platform:github" and route_of(registration) == PULL_REQUEST and registration["data"]["merge"]["commit"] == merge
                  and registration["data"]["merge"]["people"]["approved"] == ["octo-responsible-scientist"] and stage_of(study, FACTORY)["acts"]["registration"]["route"] == PULL_REQUEST
                  and registration["data"]["merge"]["method"] == "merge" and len(registration["data"]["merge"]["parents"]) == 2)
            shown = stage_of(study, FACTORY)["acts"]["registration"]
            check("A3-1: a registration recorded from a merge found with git and a file of approvals stands as `approved on GitHub, not checked`: the "
                  "names are shown as what the tool was handed, and nobody is said to have approved",
                  shown["standing"] == MERGE_FOUND and shown["names_handed_to_the_tool"]["approved"] == ["octo-responsible-scientist"] and "approved_by" not in shown
                  and "APPROVED ON GITHUB, NOT CHECKED" in shown["note"] and shown["last_verification"] == "never tried"
                  and "not checked with the platform" in registration["data"]["merge"]["people_source"])
            check("until the recorded registration is committed, nothing is unblinded", "the registration is not committed" in _refusal(
                cmd_unblind, study, A(test="held-out", by="agent:coordinating")))
            g("add", "-A"), g("commit", "-q", "-m", "Record the act merged in " + merge)
            (study.d / "toy.py").write_text((study.d / "toy.py").read_text() + "\n# changed after the registration\n")
            check("manifest changed after the registration: the unblinding is refused and not used up",
                  "what the merged request binds is not what is here: a bound file: {study}/toy.py" in _refusal(
                      cmd_unblind, study, A(test="held-out", by="agent:coordinating"))
                  and not study.last("unblinding.started"))
            g("checkout", "-q", "--", "studies/R1/toy.py")
            g("checkout", "-q", "--detach", f"{merge}^1")
            g("checkout", "-q", "main", "--", "studies")  # the files of the registered study, with a history that does not hold the merge
            away = _refusal(cmd_unblind, study, A(test="held-out", by="agent:coordinating"))
            g("checkout", "-q", "-f", "main")
            check("a checkout whose history does not hold the merge cannot open: the merge is not reachable from HEAD",
                  "not reachable from what is checked out here" in away and not study.last("unblinding.started"))
            # a practice registration presented as a real one: a typed event that claims the pull request route
            forged = _fresh(repo / "studies", "R2")
            cmd_test(forged, A(what="simulation-study", by="agent:analyst"))
            cmd_test(forged, A(what="working-data", by="agent:analyst"))
            cmd_request_registration(forged, A(by="agent:coordinating"))
            got = registration_evidence(forged, A(by=person))
            forged.append(person, "registration.recorded", {**got["data"], "evidence": URL, "route": PULL_REQUEST,
                                                    "merge": {"commit": merge, "branch": "main", "people": {"approved": ["somebody"], "author": "x"}}})
            g("add", "-A"), g("commit", "-q", "-m", "a typed registration that claims a merge")
            check("a practice registration presented as a real one is refused at the unblinding and fails the log check: the merge it cites did not "
                  "bring its request in, and it was not recorded by the platform",
                  "the registration's merge does not check out" in _refusal(cmd_unblind, forged, A(test="held-out", by="agent:coordinating"))
                  and check_log(forged)["status"] == INVALID and not forged.last("unblinding.started"))
            tokens = {k: os.environ.pop(k) for k in ("SF_PLATFORM_TOKEN", "GH_TOKEN", "GITHUB_TOKEN") if k in os.environ}
            PLATFORM_CALL = None  # as a command line has it; with no token set nothing is asked
            try:
                no_token = _refusal(cmd_unblind, study, A(test="held-out", by="agent:coordinating"))
            finally:
                os.environ.update(tokens)
                PLATFORM_CALL = _dead_platform
            tried = study.last("act.verification")
            check("A3-1: the held-out data is not unblinded on a merge found with git. With no token the platform is not asked, the unblinding is "
                  "refused and not used up, and the attempt is in the log as `not checked`, which is never a pass",
                  "unblinded only on a registration approved and checked" in no_token and "no token" in no_token
                  and not study.last("unblinding.started") and tried["data"]["result"] == NOT_CHECKED and tried["data"]["asked"] == []
                  and tried["data"]["asked_at"] == "the unblinding" and standing_of(study.events(), registration) == MERGE_FOUND)
            loosened = tmp / "a-loosened-definition"
            shutil.copytree(FACTORY, loosened)
            (loosened / "factory.yaml").write_text(re.sub(r"(?m)^    approvals: 1 ", "    approvals: 2 ", (loosened / "factory.yaml").read_text(), count=1))
            unrecorded = definition_tool().acts_change_problems(loosened)
            check("A4-11: the acts by people changed by one word, with the version unchanged and nothing in the change log, is not a recorded "
                  "change: the validator calls the factory invalid and the registration is refused",
                  bool(unrecorded) and "not the block any record of the change log names" in unrecorded[0]
                  and "not a recorded change" in _refusal(cmd_request_registration, study, A(by="agent:coordinating", factory=str(loosened))))
            (loosened / "factory.yaml").write_text(re.sub(r"(?m)^version: (\S+)", "version: 99.0.0-selftest", (loosened / "factory.yaml").read_text(), count=1))
            scratch_log = _fresh(tmp, "a-loosening-recorded")
            cmd_log_change(scratch_log, A(by="agent:coordinating", model="selftest-model", log=str(loosened / "change-log.jsonl"), factory=str(loosened),
                                          problem="a second reader", change="two approvals", rationale="a group of two scientists",
                                          predicted="each act waits for two approvals", observed=None))
            check("A4-11: with a new version and a record of the change log that names the acts by people, the changed factory "
                  "is a recorded change", not definition_tool().acts_change_problems(loosened))
            check("a factory changed after the registration does not unblind the data: the registration binds the factory, so a change to the acts "
                  "is a change people approve with a new registration, never something typed at the unblinding",
                  "factory changed after the registration" in _refusal(
                      cmd_unblind, study, A(test="held-out", by="human:throwaway-placeholder", factory=str(loosened)))
                  and not study.last("unblinding.started"))
            PLATFORM_CALL = _stand_in_platform(study, "registration", merge, on_branch, case="the only approval is the author's own")
            hostile = _refusal(cmd_unblind, study, A(test="held-out", by="agent:coordinating"))
            check("A3-1: when the platform answers and its answer does not bear the registration out (only the author approved), the unblinding is refused",
                  "did not bear the registration out" in hostile and "an author's own approval does not count" in hostile and not study.last("unblinding.started")
                  and study.last("act.verification")["data"]["result"] == REFUTED)
            PLATFORM_CALL = _stand_in_platform(study, "registration", merge, on_branch)
            cmd_unblind(study, A(test="held-out", by="agent:coordinating"))
            shown, asked = stage_of(study, FACTORY)["acts"]["registration"], study.last("act.verification")
            check("a registration that is a merge on the protected branch, reachable from HEAD, with a manifest that matches, and that the platform "
                  "confirms when the unblinding asks it, unblinds the held-out data",
                  study.last("unblinding.finished") is not None and study.last("unblinding.started")["data"]["registration_route"] == PULL_REQUEST
                  and study.last("unblinding.started")["data"]["registration_standing"] == APPROVED_CHECKED and check_log(study)["status"] != INVALID)
            check("a verified act says who approved by the platform's answer, when it was asked, of which repository and at which address, and "
                  "that a stand-in answered when one did; the token's name is kept and its value never",
                  shown["standing"] == APPROVED_CHECKED and shown["approved_by"] == ["example-scientist"] and shown["author"] == "example-author"
                  and "names_handed_to_the_tool" not in shown and shown["verified"]["repository"] == "example-org/example-studies"
                  and shown["verified"]["platform_asked"] == "https://api.github.com" and "BY A STAND-IN FOR THE PLATFORM" in shown["verified"]
                  and asked["data"]["asked"][0] == {"endpoint": "https://api.github.com/repos/example-org/example-studies", "status": 200}
                  and "token" not in json.dumps(asked["data"]["told"]) and set(asked["data"]) >= {"token_from", "answers_sha256"})
            ev2 = Study._parse(_rewritten(study))
            pinned = verify_act(study, ev2, next(e for e in ev2 if e["kind"] == "registration.recorded"), "registration", FACTORY)
            check("N13: the merged request pins the log's head as it was when the request was made, so a log rewritten before the registration, with every "
                  "checksum made right again, is refuted by the verification before the platform is even asked",
                  pinned["result"] == REFUTED and "the log was rewritten before the act" in pinned["problems"][0] and pinned["asked"] == [])
            PLATFORM_CALL = _dead_platform
            g("add", "-A"), g("commit", "-q", "-m", "after the first unblinding")

            # ---- a registration confirmed at the unblinding and a sign-off found with git: with the platform gone afterwards, neither stands
            # as more than merge found, and the study is not signed until somebody verifies both.
            shipped = FACTORY
            g("checkout", "-q", "-b", "registration/R3")
            r3 = _fresh(repo / "studies", "R3", start=A(id="STUDY-TEST", question=PLAN["question"], by="agent:coordinating"))
            cmd_test(r3, A(what="simulation-study", by="agent:analyst"))
            cmd_test(r3, A(what="working-data", by="agent:analyst"))
            cmd_request_registration(r3, A(by="agent:coordinating"))
            g("add", "-A"), g("commit", "-q", "-m", "registration request")
            head3 = sha()
            g("checkout", "-q", "main")
            g("merge", "-q", "--no-ff", "-m", "Merge the registration request", "registration/R3")
            merge3 = sha()
            cmd_registration(r3, platform(merge3))
            g("add", "-A"), g("commit", "-q", "-m", "Record the act merged in " + merge3)
            dead = _refusal(cmd_unblind, r3, A(test="held-out", by="agent:coordinating"))
            check("with no network the unblinding is refused, says the platform could not be asked, and nothing is unblinded or used up",
                  "The platform could not be asked" in dead and "local mode" in dead and not r3.last("unblinding.started"))
            PLATFORM_CALL = _stand_in_platform(r3, "registration", merge3, head3)
            cmd_unblind(r3, A(test="held-out", by="agent:coordinating"))
            PLATFORM_CALL = _dead_platform
            began = r3.last("unblinding.started")["data"]
            check("a registration the platform confirms at the unblinding unblinds the data; with the platform gone afterwards the registration stands as merge "
                  "found again, since nothing in the log moves it further",
                  r3.last("unblinding.finished") is not None and began["registration_standing"] == APPROVED_CHECKED
                  and standing_of(r3.events(), r3.last("registration.recorded")) == MERGE_FOUND)
            (tmp / "r3-bare.md").write_text("SUPPORTED, from the output records\n")
            (tmp / "r3-buried.md").write_text("SUPPORTED, from the output records\n\n" + UNVERIFIED_WORDS + "\n")
            (tmp / "r3-finding.md").write_text(UNVERIFIED_WORDS + "\n\n" + HS + " SUPPORTED, from the output records\n")
            check("the finding of a study whose registration is not verified is refused until its first line says so, word for word",
                  "has to say so in its first line" in _refusal(cmd_attach, r3, A(by="agent:analyst", file=str(tmp / "r3-bare.md")))
                  and "has to say so in its first line" in _refusal(cmd_attach, r3, A(by="agent:analyst", file=str(tmp / "r3-buried.md"))))
            cmd_attach(r3, A(by="agent:analyst", file=str(tmp / "r3-finding.md")))
            _result_page(r3, tmp)  # the result page, written at the finding step (factory version 0.49.0)
            (tmp / "r3-ok.md").write_text("APPROVE")
            cmd_review(r3, A(by="agent:review", verdict="approve", file=str(tmp / "r3-ok.md")))
            posted3 = _posted(r3)
            g("add", "-A"), g("commit", "-q", "-m", "the finding and the review")
            g("checkout", "-q", "-b", "sign/R3")
            cmd_request_sign_off(r3, A(by="agent:coordinating", decision="signed", anchor=posted3, evidence=None, comment=None))
            check("the sign-off request tells the responsible scientist how the registration stands",
                  "Standing of the registration: **approved on GitHub, not checked**" in (r3.d / "sign-off-request" / "EVIDENCE.md").read_text())
            g("add", "-A"), g("commit", "-q", "-m", "sign-off request")
            shead3 = sha()
            g("checkout", "-q", "main")
            g("merge", "-q", "--no-ff", "-m", "Merge the sign-off request", "sign/R3")
            smerge3 = sha()
            signing = platform(smerge3)
            signing.anchor, signing.comment, signing.decision = None, None, None
            cmd_sign_off(r3, signing)
            rep3 = check_log(r3, posted3)
            check("A3-1: a sign-off found with git on a registration found with git is not a signed finding. The study is awaiting verification, and "
                  "its status, its machine-readable record and the first line the tool puts on its finding all say so",
                  rep3["status"] == AWAITING and "signed by the responsible scientist" not in rep3["status"] and rep3["acts"] == {"registration": MERGE_FOUND, "sign-off": MERGE_FOUND}
                  and rep3["finding_first_line"].startswith("NOT SIGNED, AWAITING VERIFICATION (registration: approved on GitHub, not checked; sign-off: approved on GitHub, not checked)")
                  and stage_of(r3, FACTORY)["awaiting_verification"] == ["registration", "sign-off"]
                  and any("stands as `approved on GitHub, not checked`" in r for r in rep3["remarks"]))
            check("A3-1: and it does not close as a signed finding",
                  "awaiting verification, not signed" in _refusal(cmd_close, r3, A(by="agent:coordinating", outcome="finding-signed", cite=None, comment=None, anchor=posted3))
                  and not r3.last("study.closed"))
            # ---- A4-01: a verification appended to the log by hand, as the fourth attack's forge_act.py did, moves nothing
            for act_kind in ("registration.recorded", "sign-off.recorded"):
                e = r3.last(act_kind)
                r3.append("platform:github", "act.verification", {"act": act_kind.split(".")[0], "of": {"seq": e["seq"], "hash": e["hash"],
                          "merge_commit": e["data"]["merge"]["commit"]}, "result": VERIFIED, "problems": [], "asked": [], "stand_in_for_the_platform": False,
                          "api": "https://api.github.com", "told": {"approved_by": [{"login": "attack4-marker-nobody"}], "pull_request": {"author": "attack4-author"}},
                          "note": "ATTACK4 MARKER: written by hand; no platform was asked"})
            forged3 = check_log(r3, posted3)
            card3 = json.loads(json.dumps(acts_report(r3)))
            contrib3 = study_contribution(r3, FACTORY)["paragraph"]
            check("A4-01: a verification of each act appended to the log by hand, with no network and no token, makes neither act verified: "
                  "the log check, the finding's first line, status and the scorecard say merge found, the close as a signed finding is "
                  "refused, and status says what the log claims only as verified when last checked, not re-checked now",
                  forged3["status"] == AWAITING and forged3["acts"] == {"registration": MERGE_FOUND, "sign-off": MERGE_FOUND}
                  and forged3["finding_first_line"].startswith("NOT SIGNED, AWAITING VERIFICATION")
                  and card3["registration"]["standing"] == MERGE_FOUND and card3["sign-off"]["standing"] == MERGE_FOUND
                  and "not re-checked now" in card3["sign-off"]["last_checked"] and "attack4-marker-nobody" not in json.dumps(card3)
                  and "awaiting verification, not signed" in _refusal(cmd_close, r3, A(by="agent:coordinating", outcome="finding-signed", cite=None,
                                                                                        comment=None, anchor=posted3)))
            check("A4-15: the contribution statement shows the names handed to the tool with a merge as handed, with their standing, never as "
                  "accounts that approved; and the hand-written verification is named as a note, crediting nobody",
                  "names handed to the tool with the merge: octo-responsible-scientist" in contrib3 and "not confirmed by the platform" in contrib3
                  and "attack4-marker-nobody" not in contrib3 and "nobody named (accounts on" not in contrib3
                  and "a note of what was asked and when" in contrib3)
            # ---- A4-03, third route: the harness's own call replaced in this process, as open_with_stand_in.py did
            mod3, _block3 = act_harness(FACTORY, "registration")
            was_call, was_token, was_run = mod3.platform_call, mod3.token_from, globals()["run_verifier"]
            called, ran = [], []
            mod3.platform_call = lambda *w, **k: called.append(w) or {"status": 200, "body": {}}
            mod3.token_from = lambda environ: ("SF_PLATFORM_TOKEN", "attack4-not-a-token")
            globals()["run_verifier"] = lambda argv, **k: ran.append((argv, k.get("env"))) or subprocess.CompletedProcess(argv, 0, stdout="{}", stderr="")
            kept_route = {k: os.environ.get(k) for k in ("SF_PLATFORM_TOKEN", "GH_TOKEN", "GITHUB_TOKEN", "HTTPS_PROXY", "SSL_CERT_FILE")}
            for k in ("GH_TOKEN", "GITHUB_TOKEN"):
                os.environ.pop(k, None)
            os.environ["SF_PLATFORM_TOKEN"] = "attack4-not-a-token"
            os.environ["HTTPS_PROXY"] = os.environ["SSL_CERT_FILE"] = "/tmp/attack4-a-route-of-the-environment"
            PLATFORM_CALL = None
            try:
                replaced = verify_act(r3, r3.events(), r3.last("registration.recorded"), "registration", FACTORY)
            finally:
                mod3.platform_call, mod3.token_from = was_call, was_token
                globals()["run_verifier"] = was_run
                for k, v in kept_route.items():
                    os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
                PLATFORM_CALL = _dead_platform
            asked_argv, asked_env = (ran[0] if ran else (None, None))
            check("A4-03: the harness's own call replaced in this process is never called: the platform is asked by the verifier run in a "
                  "process of its own, which reads no bytecode, with an environment that holds the token and this machine's route settings "
                  "only, and an answer it cannot read is `not checked`",
                  called == [] and len(ran) == 1 and asked_argv[:6] == [sys.executable, "-I", "-S", "-B", "-X", f"pycache_prefix={NO_BYTECODE}"]
                  and asked_argv[-1] == "--ask" and asked_env.get("SF_PLATFORM_TOKEN") == "attack4-not-a-token"
                  and set(asked_env) <= {"SF_PLATFORM_TOKEN", *mod3.ROUTE, "SYSTEMROOT", "WINDIR"} and asked_env.get("HTTPS_PROXY")
                  and replaced["result"] == NOT_CHECKED and replaced["stand_in_for_the_platform"] is False)
            PLATFORM_CALL = _stand_in_platform(r3, "registration", merge3, head3)
            STAND_INS_COUNT = False
            try:
                stood_in = ask_now(r3, r3.events(), r3.last("registration.recorded"), "registration")
                refused_stand_in = acts_report(r3)["registration"]["standing"]
            finally:
                STAND_INS_COUNT = True
                PLATFORM_CALL = _dead_platform
            check("A4-03: an answer from a stand-in set in this process says so, and outside the self-tests it is no verification: the act "
                  "stays merge found", stood_in["result"] == VERIFIED and stood_in["stand_in_for_the_platform"] is True
                  and refused_stand_in == MERGE_FOUND and "a stand-in" in via_words(stood_in))
            PLATFORM_CALL = _either(_stand_in_platform(r3, "registration", merge3, head3),
                                    _stand_in_platform(r3, "sign-off", smerge3, shead3, number=8, case="the approver is a bot"))
            half = _refusal(cmd_verify_acts, r3, A(by="agent:coordinating", factory=str(FACTORY)))
            rep3 = check_log(r3, posted3)
            check("`verify-acts` asks the platform about each act and records each answer: with the registration confirmed and the sign-off approved "
                  "by a bot only, the registration is verified, the sign-off is not, and the study is still awaiting verification",
                  "the sign-off (refuted)" in half and "is not a person's" in half and rep3["acts"] == {"registration": APPROVED_CHECKED, "sign-off": MERGE_FOUND}
                  and rep3["status"] == AWAITING and stage_of(r3, FACTORY)["awaiting_verification"] == ["sign-off"])
            before = len(r3.events())
            PLATFORM_CALL = _dead_platform
            _refusal(cmd_verify_acts, r3, A(by="agent:coordinating", factory=str(FACTORY), report_only=True))
            lost = _refusal(cmd_verify_acts, r3, A(by="agent:coordinating", factory=str(FACTORY)))
            shown_now = stage_of(r3, FACTORY)["acts"]["registration"]
            check("A4-01: a verification that cannot reach the platform is `not checked`, no pass; and a registration the platform confirmed "
                  "earlier stands, now, as merge found: status says it was verified when last checked and is not re-checked now, and "
                  "the log check, the finding's first line and the standings all go by the answer asked now; with --report-only "
                  "nothing is written",
                  "not checked" in lost and len(r3.events()) == before + 2 and check_log(r3, posted3)["acts"] == {"registration": MERGE_FOUND, "sign-off": MERGE_FOUND}
                  and shown_now["standing"] == MERGE_FOUND and shown_now["last_checked"].startswith("verified when last checked at")
                  and "not re-checked now" in shown_now["last_checked"] and "approved_by" not in shown_now
                  and check_log(r3, posted3)["finding_first_line"].startswith("NOT SIGNED, AWAITING VERIFICATION"))
            PLATFORM_CALL = _either(_stand_in_platform(r3, "registration", merge3, head3), _stand_in_platform(r3, "sign-off", smerge3, shead3, number=8))
            cmd_verify_acts(r3, A(by="platform:github", factory=str(FACTORY)))
            rep3, shown = check_log(r3, posted3), stage_of(r3, FACTORY)["acts"]
            check("with both acts verified the study is signed: the status says so, the first line of the finding says so, and each act names "
                  "the accounts the platform said approved it",
                  rep3["status"] == SIGNED and rep3["acts"] == {"registration": APPROVED_CHECKED, "sign-off": APPROVED_CHECKED}
                  and rep3["finding_first_line"].startswith("SIGNED (registration: approved and checked; sign-off: approved and checked)")
                  and shown["sign-off"]["approved_by"] == ["example-scientist"] and shown["sign-off"]["pull_request"].endswith("/pull/8")
                  and r3.last("act.verification")["actor"] == "platform:github" and stage_of(r3, FACTORY)["awaiting_verification"] == [])
            cmd_curation_list(r3, A())
            listed = json.loads((r3.d / "curation-list.json").read_text())
            attached = r3.d / r3.last("finding.attached")["data"]["file"]
            kept_words = attached.read_text()
            attached.write_text(kept_words + "\nedited after it was attached\n")
            spoiled = check_log(r3, posted3)
            attached.write_text(kept_words)
            check("the curation list, which is what drafted knowledge is made from, carries the standings of the study's acts; and the first "
                  "line the tool puts on a finding never says signed of a study the log check does not call signed",
                  listed["acts"] == {"registration": APPROVED_CHECKED, "sign-off": APPROVED_CHECKED} and "SIGNED (registration: approved and checked; sign-off: approved and checked)" in listed["what_a_draft_says_of_this_study"]
                  and spoiled["status"] == INVALID and spoiled["finding_first_line"].startswith("NOT SIGNED: both acts are verified"))
            cmd_close(r3, A(by="agent:coordinating", outcome="finding-signed", cite=None, comment=None, anchor=posted3))
            cmd_verify_acts(r3, A(by="agent:coordinating", factory=str(FACTORY)))
            check("a study with two verified acts closes as a signed finding, and anybody can verify it again after the close",
                  r3.last("study.closed")["data"]["outcome"] == "finding-signed" and r3.events()[-1]["kind"] == "act.verification"
                  and check_log(r3, posted3)["status"] == SIGNED + "; closed as finding-signed")
            PLATFORM_CALL = _dead_platform
            FACTORY = shipped
            g("add", "-A"), g("commit", "-q", "-m", "the sign-off, verified, and the close")

            # ---- A3-2: what counts as the merge
            r4 = _fresh(repo / "studies", "R4", start=A(id="STUDY-TEST", question=PLAN["question"], by="agent:coordinating"))
            cmd_test(r4, A(what="simulation-study", by="agent:analyst"))
            cmd_test(r4, A(what="working-data", by="agent:analyst"))
            cmd_request_registration(r4, A(by="agent:coordinating"))
            g("add", "-A"), g("commit", "-q", "-m", "a registration request committed straight onto the branch")
            plain = sha()
            ordinary = _refusal(cmd_registration, r4, platform(plain))
            check("A3-2: an ordinary commit with one parent that holds the request is not a merge: it is not recorded as the registration, whatever "
                  "the file of approvals says",
                  "has one parent: it is an ordinary commit, not a merge" in ordinary and not r4.last("registration.recorded"))
            bad, found = merge_problems(r4, {"commit": plain, "branch": "main"}, "registration-request", ["merge", "squash"])
            mod, _block = act_harness(FACTORY, "registration")
            expect = {"repository": "example-org/example-studies", "branch": "main", "commit": plain, "parents": found["parents"], "approvals": 1, "request": found["files"]}
            one_parent = {"/repos/REPOSITORY/commits/MERGE_SHA": {"body": {"parents": [{"sha": "FIRST_PARENT"}]}}}
            squashed = mod.verify(_stand_in_platform(r4, "registration", plain, "c" * 40, change=one_parent), "https://api.github.com", "a-self-test", expect)
            forged = mod.verify(_stand_in_platform(r4, "registration", plain, "c" * 40, case="no pull request brought the commit in", change=one_parent),
                                "https://api.github.com", "a-self-test", expect)
            check("A3-2: where the factory allows a squash merge, a commit with one parent that brought the request in is accepted by git's "
                  "check as far as git can see, and the platform carries the rest: verified when the platform says it is a pull request's merge, "
                  "refuted when the platform knows no pull request for it (an ordinary local commit)",
                  bad == [] and found["method"] == "squash" and squashed["result"] == VERIFIED and forged["result"] == REFUTED
                  and "knows no pull request" in forged["problems"][0])
            g("checkout", "-q", "-b", "registration/R6")
            r6 = _fresh(repo / "studies", "R6", start=A(id="STUDY-TEST", question=PLAN["question"], by="agent:coordinating"))
            cmd_test(r6, A(what="simulation-study", by="agent:analyst"))
            cmd_test(r6, A(what="working-data", by="agent:analyst"))
            cmd_request_registration(r6, A(by="agent:coordinating"))
            g("add", "-A"), g("commit", "-q", "-m", "registration request")
            g("checkout", "-q", "-b", "another-line", "main")
            g("merge", "-q", "--no-ff", "--no-commit", "registration/R6")
            (r6.d / "registration-request" / "manifest.json").write_text((r6.d / "registration-request" / "manifest.json").read_text() + "\n")
            g("add", "-A"), g("commit", "-q", "-m", "a merge that changes the request as it merges it")
            bad, _found = merge_problems(r6, {"commit": sha(), "branch": "another-line"}, "registration-request")
            check("A3-2: a merge commit whose request is not the request on the branch it merged is not accepted: the request comes in from "
                  "the second parent, unchanged, and from nowhere else",
                  len(g("rev-list", "--parents", "-n", "1", "HEAD").stdout.split()) == 3
                  and any("is not the request on the branch it merged" in b for b in bad))
            g("checkout", "-q", "-f", "main")

            # ---- N13: a log rewritten and committed again
            r5 = _fresh(repo / "studies", "R5", start=A(id="STUDY-TEST", question=PLAN["question"], by="agent:coordinating"))
            cmd_test(r5, A(what="simulation-study", by="agent:analyst"))
            cmd_test(r5, A(what="working-data", by="agent:analyst"))
            g("add", "-A"), g("commit", "-q", "-m", "a study under way")
            clean = check_log(r5)["status"]
            r5.log.write_text(_rewritten(r5))
            g("add", "-A"), g("commit", "-q", "-m", "the log, rewritten and committed again")
            again = check_log(r5)
            check("N13: a study log rewritten with every checksum made right, and committed again, fails the log check: the earlier commit "
                  "still holds the earlier log, though the last commit agrees with the rewritten one",
                  clean != INVALID and not r5.chain_problems() and r5.committed_log()[1] == r5.log.read_text()
                  and again["status"] == INVALID and any("rewritten after that commit" in p for p in again["problems"]))
    finally:
        Study.default_route = route


def selftest() -> int:
    import copy
    import importlib.util
    import io
    import marshal
    import struct
    import time
    results = []
    Study.default_model = "selftest-model"  # every agent event of this self-test is written under this name, except where a check says otherwise
    Study.default_route = PRACTICE  # the self-test types its registrations and sign-offs: practice, in throwaway folders; the pull request route is tested by name
    global PLATFORM_CALL, STAND_INS_COUNT
    PLATFORM_CALL = _dead_platform  # no self-test asks a platform; the checks of the verification put recorded answers here
    global DOI_FETCH, SVG_CONVERT
    DOI_FETCH = _no_network  # and none asks Crossref (factory version 0.53.0): a DOI cannot be read, as on a machine with no network
    SVG_CONVERT = _svg_stand_in  # and none depends on a converter being installed (0.57.0, after its review): an SVG is "converted" by a stand-in
    STAND_INS_COUNT = True  # inside this self-test, and nowhere else, a stand-in's `verified` counts (each answer is still marked)

    def check(name: str, ok: bool) -> None:
        results.append((name, bool(ok)))

    # factory version 0.52.0: every setting is read through the layers, yours among them; the self-test reads an empty folder of yours,
    # never the folder of whoever runs it
    os.environ["SCIENCE_FACTORY_HOME"] = tempfile.mkdtemp(prefix="sf-selftest-home-")

    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        tmp = Path(t).resolve()
        (tmp / "v.md").write_text("APPROVE")
        (tmp / "b.md").write_text("BLOCK")
        (tmp / "finding.md").write_text(PRACTICE_WORDS + "\n\n" + HS + " A finding drafted from output records.\n")
        approve = lambda who: A(by=who, verdict="approve", file=str(tmp / "v.md"))  # noqa: E731
        block = lambda who: A(by=who, verdict="block", file=str(tmp / "b.md"))  # noqa: E731
        finding = lambda who="agent:analyst": A(by=who, file=str(tmp / "finding.md"))  # noqa: E731
        unblinding = lambda who="agent:x": A(test="held-out", by=who)  # noqa: E731
        registration = lambda who="human:tester": A(by=who, evidence=URL)  # noqa: E731
        sign = lambda study, decision="signed": A(by="human:tester", evidence=URL, decision=decision,  # noqa: E731
                                                  anchor=_posted(study), comment=None)
        close = lambda outcome: A(by="agent:coordinating", outcome=outcome, cite=None, comment=None)  # noqa: E731
        retry = lambda: A(test="held-out", by="human:tester", evidence=URL, reason="the provider was down")  # noqa: E731
        have_git = bool(shutil.which("git"))

        def said(fn, *args) -> str:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                fn(*args)
            return buf.getvalue()

        def tool(*args, env=None):  # the tool as a command, the way a person runs it
            return subprocess.run([sys.executable, str(TOOL), *args], env={**os.environ, **(env or {})},
                                  capture_output=True, text=True, stdin=subprocess.DEVNULL)

        def git_in(repo: Path):
            def run(*args):
                return git("-C", str(repo), "-c", "user.name=selftest", "-c", "user.email=s@example.invalid",
                           "-c", "commit.gpgsign=false", *args)
            return run

        def tests(study: Study, by: str = "agent:b") -> None:
            cmd_test(study, A(what="simulation-study", by=by)), cmd_test(study, A(what="working-data", by=by))

        def open_and_review(study: Study) -> None:
            cmd_unblind(study, unblinding())
            cmd_attach(study, finding())
            cmd_review(study, approve("agent:review"))

        def with_plan(change) -> dict:
            plan = copy.deepcopy(PLAN)
            change(plan)
            return plan

        def plan_problems(tmp_name: str, change) -> list:
            return check_plan(_fresh(tmp, tmp_name, plan=with_plan(change)).plan(), Study(tmp / tmp_name))

        # ---- the happy path, in a git work tree when git is here, so the registration is a commit as the procedure asks
        home = tmp / "happy-repo"
        home.mkdir()
        if have_git:
            git_in(home)("init", "-q")
        study = _fresh(home, "happy")
        check("the procedure places a new study at the test stage, waiting on the tests",
              stage_of(study, FACTORY)["stage"] == "test" and "tests-pass" in stage_of(study, FACTORY)["still_needs"])
        _to_registration(study)
        check("after the registration the procedure places it at the unblind stage", stage_of(study, FACTORY)["stage"] == "unblind")
        registration_fp = f"{study.events()[-1]['seq']}:{study.events()[-1]['hash']}"
        if have_git:
            git_in(home)("add", "-A"), git_in(home)("commit", "-q", "-m", "registration")
        check("a review before any unblinding has finished is refused", _refuses(cmd_review, study, approve("agent:review")))
        cmd_unblind(study, unblinding("agent:coordinating"))
        cmd_attach(study, finding())
        cmd_review(study, approve("agent:review"))
        cmd_note(study, A(kind="method", about="recipes/x.md", text="n", evidence=None, by="agent:coordinating"))
        cmd_curation_list(study, A())
        check("without the posted log fingerprints the study is not ready",
              check_log(study)["status"].startswith("confirmatory study, log fingerprints missing"))
        rep = check_log(study, _posted(study))
        check("the happy path reaches ready for the responsible scientist's sign-off with the rule supported",
              rep["status"] == READY and rep["outcomes"]["held-out"] == {"r": "supported"})
        sc = run_checks(study, FACTORY, _posted(study))
        check("the checks a factory may name, for a stage and for a deterministic scorer, are exactly the ones this tool evaluates",
              set(stage_checks(study)[0]) == set(definition_tool().STAGE_CHECKS)
              and {c for _, c in deterministic_scorers(FACTORY)} == set(definition_tool().SCORER_CHECKS) and len(sc) == 9)
        check("every process check in the procedure passes on the happy path",
              {k: v for k, v in sc.items() if v != "pass"} == ({"independent-review": REVIEW_BY_NAMES} if have_git else  # 0.49.1: names only
                                                                {"registration-committed": "fail", "independent-review": REVIEW_BY_NAMES}))
        cmd_log_change(study, A(by="agent:curating", log=str(tmp / "changes.jsonl"), factory=str(FACTORY), problem="toy",
                                change="pr/1", rationale="r", predicted="p", observed=None, model="m"))
        check("a change record lands in the change log and in the study log",
              json.loads((tmp / "changes.jsonl").read_text())["predicted"] == "p" and study.last("change.recorded") is not None)
        check("the change log cannot be pointed at a study log",
              _refuses(cmd_log_change, study, A(by="agent:curating", log=str(study.log), factory=str(FACTORY), problem="toy",
                                                change="c", rationale="r", predicted="p", observed=None, model="m")))
        check("the responsible scientist's sign-off recorded by an agent is refused",
              _refuses(cmd_sign_off, study, A(by="agent:analyst", evidence=URL, decision="signed", anchor=_posted(study), comment=None)))
        check("a sign-off recorded as signed without the posted log fingerprints is refused",
              _refuses(cmd_sign_off, study, A(by="human:tester", evidence=URL, decision="signed", anchor=None, comment=None)))
        check("closing as signed before the responsible scientist's sign-off is refused",
              _refuses(cmd_close, study, close("finding-signed")) and _refuses(cmd_close, study, close("practice-ended")))
        cmd_review(study, block("agent:second-review"))
        cmd_review(study, approve("agent:third-review"))
        check("one review agent's block is not cleared by another's approval",
              check_log(study, _posted(study))["status"] == "confirmatory study, blocked by review")
        cmd_review(study, approve("agent:second-review"))
        check("and is cleared when the review agent that blocked approves",
              check_log(study, _posted(study))["status"] == READY)
        cmd_sign_off(study, sign(study))
        check("with the sign-off recorded the procedure waits on the note's disposition",
              stage_of(study, FACTORY)["stage"] == "learn" and stage_of(study, FACTORY)["open_notes"] == ["NOTE-001"])
        check("the sign-off records the path and checksum of the finding it signs",
              study.last("sign-off.recorded")["data"]["finding"] == study.last("finding.attached")["data"]
              and study.last("sign-off.recorded")["data"]["finding"]["sha"] == sha_file(study.d / study.last("finding.attached")["data"]["file"])
              and (study.d / study.last("finding.attached")["data"]["file"]).read_text().startswith((tmp / "finding.md").read_text()))
        check("a finding attached after the sign-off is refused", _refuses(cmd_attach, study, finding()))
        check("after the sign-off the log check says the sign-off is recorded, and that the study is practice and not a signed finding",
              check_log(study)["status"] == PRACTICE_SIGNED and check_log(study)["sign-off"] == "signed")
        check("a declined note needs its reason",
              _refuses(cmd_resolve, study, A(by="agent:curating", note="NOTE-001", disposition="declined", ref=None, comment=None)))
        cmd_resolve(study, A(by="agent:curating", note="NOTE-001", disposition="linked", ref="https://example.invalid/pr/9", comment=None))
        check("a note is never deleted and is resolved once: a second resolution is refused, and accepted, the word a study used before "
              "0.35.0, is not a disposition (a note is drafted, linked or declined)",
              "resolved once" in _refusal(cmd_resolve, study, A(by="agent:curating", note="NOTE-001", disposition="linked", ref="https://example.invalid/pr/10", comment=None))
              and "is one of drafted, linked, declined" in _refusal(cmd_resolve, study, A(by="agent:curating", note="NOTE-001", disposition="accepted",
                                                                                          ref="https://example.invalid/pr/10", comment=None))
              and [e["data"]["disposition"] for e in study.events() if e["kind"] == "note.resolved"] == ["linked"])
        check("a study that is not a system trial cannot close as one",
              "only a system trial does" in _refusal(cmd_close, study, close("system-trial-accepted")))
        check("a study whose registration and sign-off were typed at a command line cannot close as a signed finding, of either kind",
              "typed at a command line" in _refusal(cmd_close, study, close("finding-signed"))
              and "typed at a command line" in _refusal(cmd_close, study, close("negative-result-signed"))
              and not any(e["kind"] == "study.closed" for e in study.events()))
        cmd_close(study, close("practice-ended"))
        check("the study closes, as the practice study it is, and takes nothing more",
              stage_of(study, FACTORY)["stage"] == "closed"
              and _refuses(cmd_note, study, A(kind="method", about="x", text="n", evidence=None, by="agent:x")))
        check("and after the close the log check says so", check_log(study)["status"] == PRACTICE_SIGNED + "; closed as practice-ended")
        rep = check_log(study, change_log=tmp / "changes.jsonl")
        (tmp / "changes.jsonl").write_text((tmp / "changes.jsonl").read_text().replace('"predicted": "p"', '"predicted": "another"'))
        check("the log check, given the change log, catches a change record edited afterwards",
              rep["status"] != INVALID and check_log(study, change_log=tmp / "changes.jsonl")["status"] == INVALID)
        lines = study.log.read_text().splitlines()
        cut = study.d / "study-log.jsonl"
        cut.write_text("\n".join(lines[:int(registration_fp.split(":")[0])]) + "\n")  # drop the registration and everything after
        rep = check_log(study, [registration_fp])
        check("a study log cut short checks out on its own and is caught by the posted fingerprint",
              not study.chain_problems() and rep["status"] == INVALID and any("posted fingerprint" in p for p in rep["problems"]))

        study = _fresh(tmp, "a1")
        tests(study)
        check("an unblinding before the registration is refused", _refuses(cmd_unblind, study, unblinding()))
        check("a test run of the held-out data is refused", _refuses(cmd_test, study, A(what="held-out", by="agent:b")))
        check("the registration recorded by an agent is refused", _refuses(cmd_registration, study, A(by="agent:b", evidence=URL)))
        check("the registration with no evidence of a person's approval is refused", _refuses(cmd_registration, study, A(by="human:tester", evidence=None)))
        check("process checks that cannot be judged yet say pending, not pass",
              run_checks(study, FACTORY)["independent-review"] == "pending")
        check("an evidence link with no host name, and the placeholders from the documents, are refused",
              _refuses(cmd_registration, study, A(by="human:tester", evidence="https://"))
              and _refuses(cmd_registration, study, A(by="human:tester", evidence="https://.../pull/N"))
              and _refuses(cmd_registration, study, A(by="human:YOU", evidence=URL))
              and not study.last("registration.recorded"))
        check("a sign-off recorded as declined before any unblinding is refused",
              _refuses(cmd_sign_off, study, sign(study, "declined")) and not stage_checks(study)[0]["responsible-scientist-decided"])

        study = _fresh(tmp, "a2")
        _to_registration(study)
        plan = dict(study.plan(), overturn="edited after the registration")
        study.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
        check("an unblinding after the analysis plan changed is refused", _refuses(cmd_unblind, study, unblinding()))

        study = _fresh(tmp, "a3")
        _to_registration(study)
        (study.d / "toy.py").write_text((study.d / "toy.py").read_text() + "\n# tuned after the registration\n")
        check("an unblinding after the code changed is refused", _refuses(cmd_unblind, study, unblinding()))

        study = _fresh(tmp, "a3b")
        (study.d / "helper.py").write_text("x = 1\n")
        _to_registration(study)
        (study.d / "helper.py").write_text("x = 2\n")
        check("an unblinding after a neighbour module the plan does not list changed is refused",
              _refuses(cmd_unblind, study, unblinding()))

        study = _fresh(tmp, "a4")
        _to_registration(study)
        cmd_unblind(study, unblinding())
        check("a second unblinding beyond the unblindings allowed is refused", _refuses(cmd_unblind, study, unblinding()))
        check("an unblinding that obtained its data cannot be retried",
              _refuses(cmd_retry, study, A(test="held-out", by="human:tester", evidence=URL, reason="want another")))
        (study.d / "output-records" / "held-out.json").write_text('{"gain": {"ci_low": 0.99, "ci_high": 1.01}}')
        check("an output record edited after the unblinding fails the log check", check_log(study)["status"] == INVALID)

        study = _fresh(tmp, "a5")
        _to_registration(study)
        lines = study.log.read_text().splitlines()
        lines[1] = lines[1].replace('"exit": 0', '"exit": 1') if '"exit": 0' in lines[1] else lines[1].replace("agent:analyst", "agent:other")
        study.log.write_text("\n".join(lines) + "\n")
        check("a rewritten study log line fails the log check", check_log(study)["status"] == INVALID)
        check("and nothing more can be appended to it", _refuses(cmd_unblind, study, unblinding()))

        study = _fresh(tmp, "a6")
        _to_registration(study)
        (study.d / "data" / "held-out.json").write_text('{"value": 1.0}')
        check("held-out data present before the unblinding is refused", _refuses(cmd_unblind, study, unblinding()))
        check("and the log check calls it out", check_log(study)["status"] == INVALID)

        study = _fresh(tmp, "a6b")
        _to_registration(study)
        (study.d / "output-records" / "held-out.json").write_text('{"gain": {"ci_low": 0.99, "ci_high": 1.01}}')
        check("a held-out output record put in place before the unblinding is refused",
              _refuses(cmd_unblind, study, unblinding()))

        study = _fresh(tmp, "a7")
        _to_registration(study)
        cmd_unblind(study, unblinding())
        check("a review by an agent that ran the work is refused", _refuses(cmd_review, study, approve("agent:x")))

        study = _fresh(tmp, "a8", power=0.3)
        tests(study)
        check("a rule that cannot fail when the idea is false cannot be registered", _refuses(cmd_registration, study, registration()))

        study = _fresh(tmp, "a8b", tested='{"supported_if": [], "refuted_if": []}')
        tests(study)
        check("power evidence for a rule other than the planned one cannot be registered", _refuses(cmd_registration, study, registration()))

        study = _fresh(tmp, "a9")
        _to_registration(study)
        cmd_unblind(study, unblinding())
        cmd_registration(study, registration())
        check("registering again after an unblinding makes the study exploratory", check_log(study)["status"] == EXPLORATORY)
        check("and the plan-adherence check fails on it", run_checks(study, FACTORY)["plan-adherence"] == "fail")

        study = _fresh(tmp, "a10")
        tests(study)
        plan = dict(study.plan(), limitations=["toy", "edited after the tests ran"])
        study.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
        check("the registration on a plan the simulation study and working data never ran against is refused",
              _refuses(cmd_registration, study, registration()))

        silent = copy.deepcopy(PLAN)
        silent["tests"]["working-data"]["command"] = ["{python}", "{study}/toy.py", "silent", "x"]
        study = _fresh(tmp, "a11", plan=silent)
        cmd_test(study, A(what="simulation-study", by="agent:b"))
        (study.d / "output-records" / "working-data.json").write_text("{}")
        check("a test that exits 0 without writing its output record does not pass (a stale output record is removed)",
              _refuses(cmd_test, study, A(what="working-data", by="agent:b")))

        study = _fresh(tmp, "a12")
        _to_registration(study)
        (study.d / "fetch-is-down").write_text("")
        cmd_unblind(study, unblinding())
        check("an unblinding whose fetch failed is used up", _refuses(cmd_unblind, study, unblinding()))
        check("and reads as held-out data unblinded without a result",
              check_log(study)["status"].startswith("confirmatory study, held-out data unblinded without a result"))
        check("an agent cannot retry it",
              _refuses(cmd_retry, study, A(test="held-out", by="agent:x", evidence=URL, reason="network")))
        cmd_retry(study, A(test="held-out", by="human:tester", evidence=URL, reason="the provider was down; no data was written"))
        (study.d / "fetch-is-down").unlink()
        open_and_review(study)
        rep = check_log(study, _posted(study))
        check("a person can retry an unblinding that never obtained data, on the record, and the unblinding then runs once",
              rep["status"] == READY and any("retried" in n for n in rep["remarks"])
              and _refuses(cmd_unblind, study, unblinding()))

        two = copy.deepcopy(PLAN)
        two["unblindings_allowed"] = {"held-out": 1, "independent-site": 1}
        two["data"]["held_out"]["path"] = "data/held-out.json"
        two["tests"]["independent-site"] = {
            "fetch": ["{python}", "{study}/toy.py", "fetch", "{study}/data/independent-site.json"], "data": "data/independent-site.json",
            "command": ["{python}", "{study}/toy.py", "independent-site", "{study}/output-records/independent-site.json",
                        "{study}/data/independent-site.json"],
            "output_record": "output-records/independent-site.json"}
        study = _fresh(tmp, "a13", plan=two)
        _to_registration(study)
        open_and_review(study)
        check("a planned repeat at an independent site that has not been run keeps the study from ready",
              check_log(study)["status"] == "confirmatory study, a planned unblinding remains (independent-site)")
        cmd_scorecard(study, A(factory=str(FACTORY), anchor=None))
        both = json.loads((study.d / "scorecard.json").read_text())["unblindings_allowed"]

        deaf = copy.deepcopy(PLAN)
        deaf["tests"]["held-out"]["command"][2] = "deaf"
        study = _fresh(tmp, "a16", plan=deaf)
        _to_registration(study)
        cmd_unblind(study, unblinding())
        check("an unblinding whose output record does not name the fetched data by hash has no result",
              check_log(study)["outcomes"]["held-out"] == {"r": "run-failed"})
        nofetch = copy.deepcopy(PLAN)
        del nofetch["tests"]["held-out"]["fetch"]
        study = _fresh(tmp, "a17", plan=nofetch)
        check("a held-out test with no fetch fails the plan check", _refuses(cmd_check_plan, study, A()))

        if have_git:
            repo = tmp / "repo"
            repo.mkdir()
            g = git_in(repo)
            g("init", "-q")
            (repo / "readme.txt").write_text("a repository for the selftest\n")
            g("add", "-A"), g("commit", "-q", "-m", "first")
            rooted = with_plan(lambda p: p.update(roots={"here": ".."}))
            study = _fresh(repo, "study", plan=rooted)
            _to_registration(study)
            env = study.last("test.run")["data"]["env"]
            check("the environment stamp of a test records the host, the user, and each root's commit and whether its work tree was clean",
                  {"host", "user", "python", "platform", "roots"} <= set(env) and re.fullmatch(r"[0-9a-f]{40}", env["roots"]["here"]["commit"] or "")
                  and env["roots"]["here"]["clean"] is False and "(the study)" in env["roots"])
            check("in a git work tree, an unblinding before the registration is committed is refused",
                  _refuses(cmd_unblind, study, unblinding()))
            os.environ["GIT_DIR"] = str(tmp / "no-such-repository")
            try:
                check("with GIT_DIR pointing nowhere, an unblinding before the registration is committed is still refused",
                      "not committed" in _refusal(cmd_unblind, study, unblinding()))
            finally:
                del os.environ["GIT_DIR"]
            g("add", "-A"), g("commit", "-q", "-m", "registration")
            cmd_unblind(study, unblinding())
            g("add", "-A"), g("commit", "-q", "-m", "unblinding")
            kept = [ln for ln in study.log.read_text().splitlines() if '"unblinding.' not in ln]
            study.log.write_text("\n".join(kept) + "\n")
            (study.d / "data" / "held-out.json").unlink(), (study.d / "output-records" / "held-out.json").unlink()
            check("and a study log cut back behind its last commit fails the log check and takes no second unblinding",
                  check_log(study)["status"] == INVALID and not study.chain_problems()
                  and "continuation" in _refusal(cmd_unblind, study, unblinding())
                  and not any(e["kind"].startswith("unblinding.") for e in study.events()))

        reh = copy.deepcopy(PLAN)
        reh["dry_runs"] = [{"id": "unblinding-path", "why": "the fetch and the command have run once on working data",
                              "steps": [["{python}", "{study}/toy.py", "fetch", "{study}/data/dry-run.json"],
                                        ["{python}", "{study}/toy.py", "held-out", "{study}/output-records/dry-run.json",
                                         "{study}/data/dry-run.json"]],
                              "output_record": "output-records/dry-run.json", "writes": ["data/dry-run.json"]}]
        study = _fresh(tmp, "a18", plan=reh)
        tests(study)
        check("the registration is refused while a planned dry run has not passed", _refuses(cmd_registration, study, registration()))
        cmd_dry_run(study, A(id="unblinding-path", by="agent:b"))
        cmd_registration(study, registration())
        check("and is recorded once the dry run has passed on the same plan and code", study.last("registration.recorded") is not None)

        typo = copy.deepcopy(PLAN)
        typo["rules"][0]["supported_if"][0]["field"] = "gain.ci_lo"
        study = _fresh(tmp, "a19", plan=typo)
        tests(study)
        check("a rule that reads a field the working-data output record does not carry cannot be registered", _refuses(cmd_registration, study, registration()))

        dec = copy.deepcopy(PLAN)
        dec["tests"]["held-out"]["command"][2] = "decline"
        study = _fresh(tmp, "a20", plan=dec)
        _to_registration(study)
        cmd_unblind(study, unblinding())
        check("the registered method declining to estimate is recorded as inconclusive, with its reason",
              check_log(study)["outcomes"]["held-out"] == {"r": "inconclusive"}
              and study.last("unblinding.finished")["data"]["method_declined"] == "too few pairs")

        same = copy.deepcopy(PLAN)
        same["data"]["held_out"]["pair"] = "one river, one year"
        first, second = _fresh(tmp, "a21", plan=same), _fresh(tmp, "a22", plan=same)
        for o in (first, second):
            _to_registration(o)
            open_and_review(o)
        check("a second study unblinding the same pair and window is exploratory, the first is not",
              check_log(second, _posted(second))["status"] == EXPLORATORY
              and check_log(first, _posted(first))["status"] == READY)

        study = _fresh(tmp, "a24")
        dirty = tool("test", "simulation-study", "--study", str(study.d), "--by", "agent:b", "--model", "selftest-model", env={"PYTHONPATH": str(tmp)})
        check("a test run with an injected Python path visible is refused (a hook that hides itself is a stated limit)",
              dirty.returncode == 2 and "PYTHONPATH" in dirty.stderr and not study.last("test.run"))
        others = [tool(c, "--study", str(study.d), env={"PYTHONPATH": str(tmp)}) for c in ("status", "scorecard", "check-plan", "fingerprint")]
        check("status, scorecard, check-plan and fingerprint are refused too while PYTHONPATH is set",
              all(r.returncode == 2 and "PYTHONPATH" in r.stderr for r in others) and not (study.d / "scorecard.json").exists())
        prefix = tool("test", "simulation-study", "--study", str(study.d), "--by", "agent:b", "--model", "selftest-model", env={"PYTHONPYCACHEPREFIX": str(tmp / "planted")})
        check("an inherited PYTHONPYCACHEPREFIX is refused before anything runs",
              prefix.returncode == 2 and "PYTHONPYCACHEPREFIX" in prefix.stderr and not study.last("test.run"))

        inner = copy.deepcopy(PLAN)
        inner["code"] = ["{study}/toy.py"]
        inner["tests"]["held-out"]["command"] = ["{python}", "{study}/runner.py", "held-out", "{study}/output-records/held-out.json",
                                                 "{study}/data/held-out.json"]
        study = _fresh(tmp, "a25", plan=inner)
        (study.d / "runner.py").write_text((study.d / "toy.py").read_text())
        _to_registration(study)
        (study.d / "runner.py").write_text((study.d / "toy.py").read_text() + "\n# edited after the registration\n")
        check("a script inside the study that a command names is registered even when the code list omits it",
              _refuses(cmd_unblind, study, unblinding()))

        spaced = copy.deepcopy(PLAN)
        spaced["data"]["held_out"]["pair"] = "One  River, one year "
        third = _fresh(tmp, "a26", plan=spaced)
        _to_registration(third)
        cmd_unblind(third, unblinding())
        check("the record of what has been unblinded matches a subject through spacing and case",
              check_log(third)["status"] == EXPLORATORY)

        study = _fresh(tmp, "a23")
        check("an early exit must cite what answered the question",
              _refuses(cmd_close, study, A(by="agent:analyst", outcome="answered-by-existing-knowledge", cite=None, comment=None)))
        cmd_close(study, A(by="agent:analyst", outcome="answered-by-existing-knowledge", cite="findings/x.md", comment=None))
        check("a study closed by an early exit runs nothing further", _refuses(cmd_test, study, A(what="simulation-study", by="agent:b")))

        for bad, why in ((dict(PLAN, unblindings_allowed="many"), "an unblindings-allowed value that is not a number"),
                         (dict(PLAN, unblindings_allowed=True), "an unblindings-allowed value that is a boolean"),
                         (dict(PLAN, rules=[dict(PLAN["rules"][0], supported_if=[{"field": "gain.ci_low", "op": ">=", "value": float("nan")}])]),
                          "a rule threshold that is not a finite number")):
            study = _fresh(tmp, "bad" + str(len(results)), plan=bad)
            check(f"{why} fails the plan check", _refuses(cmd_check_plan, study, A()))
        esc = copy.deepcopy(PLAN)
        esc["tests"]["held-out"]["output_record"] = "../outside.json"
        study = _fresh(tmp, "a14", plan=esc)
        check("an output record path that leaves the study fails the plan check", _refuses(cmd_check_plan, study, A()))
        study = _fresh(tmp, "a15")
        study.plan_path.write_text("rules: [unclosed\n")
        check("an analysis plan that does not parse is refused, not a crash", _refuses(cmd_check_plan, study, A()))
        check("an actor that is neither human:<id> nor agent:<id> is refused",
              _refuses(cmd_note, study, A(kind="method", about="x", text="n", evidence=None, by="responsible-scientist")))

        # ---- the third review round: each scenario below is an attack a reviewer carried through
        # the plan goes missing after a registration
        study = _fresh(tmp, "n-plan-gone")
        _to_registration(study)
        open_and_review(study)
        (study.d / "output-records" / "held-out.json").write_text('{"gain": {"ci_low": 0.999, "ci_high": 1.001}, "data": {"sha256": "x"}}')
        study.plan_path.rename(tmp / "plan-moved-aside.yaml")
        rep = check_log(study, _posted(study))
        check("once the log holds a registration, a missing analysis plan fails the log check, and an output record edited meanwhile is still caught",
              rep["status"] == INVALID and any("analysis plan" in p and "missing" in p for p in rep["problems"])
              and any("output record on disk" in p for p in rep["problems"]))
        check("and neither the sign-off nor the scorecard's chain of custody passes while the plan is missing",
              _refuses(cmd_sign_off, study, sign(study)) and run_checks(study, FACTORY, _posted(study))["chain-of-custody"] == "fail")

        # what the registration binds: every file a command names, read from the study directory
        relative = with_plan(lambda p: p["tests"]["held-out"].update(
            command=["{python}", "analysis/run.py", "held-out", "output-records/held-out.json", "data/held-out.json"]))
        study = _fresh(tmp, "n-relative", plan=relative)
        (study.d / "analysis").mkdir()
        (study.d / "analysis" / "run.py").write_text((study.d / "toy.py").read_text())
        tests(study)
        printed = said(cmd_registration, study, registration())
        check("the registration prints the list of bound files", "bound files" in printed and "  analysis/run.py" in printed and "{study}/toy.py" in printed)
        (study.d / "analysis" / "run.py").write_text("import sys\n")
        check("a script the unblinding runs by a relative path is registered: changed after the registration, the unblinding is refused",
              "analysis/run.py" in _refusal(cmd_unblind, study, unblinding()))
        study = _fresh(tmp, "n-any-directory")
        plan = checked_plan(study)
        elsewhere, was = tmp / "elsewhere", os.getcwd()
        elsewhere.mkdir()
        (elsewhere / "fetch").write_text("an unrelated file whose name is a word of a command\n")
        os.chdir(elsewhere)
        try:
            from_elsewhere = study.code_hashes(plan)
        finally:
            os.chdir(was)
        check("the code identity is the same from whatever directory the tool is called",
              from_elsewhere == study.code_hashes(plan) and "fetch" not in from_elsewhere)
        check("a command that names its script with -m or -c fails the plan check",
              any("-m or -c" in x for x in plan_problems("n-dash-m", lambda p: p["tests"]["held-out"].update(
                  command=["{python}", "-m", "runner", "{study}/output-records/held-out.json", "{study}/data/held-out.json"])))
              and any("-m or -c" in x for x in plan_problems("n-dash-c", lambda p: p["tests"]["working-data"].update(
                  command=["{python}", "-Ic", "print(1)", "{study}/output-records/working-data.json"]))))

        # a command is a launcher the tool knows and a script the registration binds; nothing else is run
        def refused_command(name: str, argv: list, *words, key: str = "command", test: str = "held-out") -> bool:
            if key == "steps":
                found = plan_problems(name, lambda p: p.update(dry_runs=[{"id": "x", "why": "w", "steps": [argv]}]))
            else:
                found = plan_problems(name, lambda p: p["tests"][test].update({key: argv}))
            return any(all(w in x for w in words) for x in found)
        outs = ["{study}/output-records/held-out.json", "{study}/data/held-out.json"]
        named, moved = "is not a launcher the study tool knows", "Put the step in a script and name the script"
        check("a command whose program is a shell fails the plan check: the script inside its text would never be registered",
              refused_command("v1-bash", ["bash", "-lc", 'exec python3 analysis.py "$0" "$1"', *outs], "`bash` " + named, moved))
        check("so do env, sh -c and perl -e in front of a script: no list of bad programs, only the launchers the tool knows",
              refused_command("v1-env", ["env", "python3", "{study}/toy.py", "held-out", *outs], "`env` " + named, moved)
              and refused_command("v1-sh", ["sh", "-c", "python3 toy.py held-out output-records/held-out.json data/held-out.json"], "`sh` " + named, moved)
              and refused_command("v1-perl", ["perl", "-e", 'exec "python3", "toy.py", @ARGV', "held-out", *outs], "`perl` " + named, moved)
              and refused_command("v1-python3", ["python3", "{study}/toy.py", "held-out", *outs], "`python3` " + named, moved))
        check("a uv run that ends in python -c, or takes an option the tool does not know, fails the plan check",
              refused_command("v1-uv-c", ["uv", "run", "python", "-c", "print(1)", *outs], "`uv run python` would run a program", moved)
              and refused_command("v1-uv-with", ["uv", "run", "--with", "x", "{study}/toy.py", "held-out", *outs],
                                  "`--with` is not an option `uv run` may take", moved)
              and refused_command("v1-uv-module", ["uv", "run", "-m", "runner", *outs], "`-m` is not an option", moved)
              and refused_command("v1-uv-bare", ["uv", "run", "--script"], "`uv run` is followed by a script file", moved))
        check("a fetch and a dry run step are held to the same rule as a test command",
              refused_command("v1-fetch", ["bash", "-c", "python3 toy.py fetch data/held-out.json", "{study}/data/held-out.json"],
                              "`tests.held-out.fetch`", named, key="fetch")
              and refused_command("v1-step", ["sh", "-c", "true"], "`dry_runs[x].steps[0]`", named, key="steps")
              and refused_command("v1-known", ["make", "simulation-study"], "`tests.simulation-study.command`", named, test="simulation-study"))
        check("a command whose script is not a file fails the plan check, with the path the tool looked for",
              refused_command("v1-absent", ["{python}", "{study}/absent.py", "held-out", *outs],
                              "its script `{study}/absent.py` is not a file", str(tmp / "v1-absent" / "absent.py"))
              and refused_command("v1-uv-absent", ["uv", "run", "--script", "tools/absent", "held-out", *outs], "its script `tools/absent` is not a file"))
        study = _fresh(tmp, "v1-written", plan=with_plan(lambda p: (
            p["tests"]["working-data"].update(command=["{python}", "{study}/second.py", "working-data", "{study}/output-records/working-data.json"]),
            p["tests"]["simulation-study"].update(writes=["second.py"]))))
        (study.d / "second.py").write_text((study.d / "toy.py").read_text())
        check("the script a command runs cannot also be a file a step writes",
              any("`second.py` is the script `tests.working-data.command` runs" in x for x in check_plan(study.plan(), study)))
        launchers = with_plan(lambda p: (p["tests"]["held-out"].update(
            command=["uv", "run", "--no-project", "--script", "analysis/run.py", "held-out", "output-records/held-out.json", "data/held-out.json"]),
            p.update(dry_runs=[{"id": "form", "why": "the form the finding takes is on file", "needs": ["{study}/form.md"],
                                  "steps": [["{python}", "{study}/toy.py", "working-data", "{study}/output-records/form.json"]],
                                  "writes": ["output-records/form.json"]}])))
        study = _fresh(tmp, "v1-registration-prints", plan=launchers)
        (study.d / "analysis").mkdir()
        (study.d / "analysis" / "run.py").write_text((study.d / "toy.py").read_text())
        tests(study)
        absent = _refusal(cmd_dry_run, study, A(id="form", by="agent:b"))
        failed = study.last("dry-run.run")["data"]
        check("a dry run that needs a file that is not there fails without running its steps, and says which file",
              "did not pass" in absent and failed["exit"] == 93 and "{study}/form.md" in failed["problem"]
              and not (study.d / "output-records" / "form.json").exists()
              and "a file the plan names is missing: {study}/form.md" in _refusal(cmd_registration, study, registration()))
        (study.d / "form.md").write_text("the form of the finding\n")
        tests(study)
        cmd_dry_run(study, A(id="form", by="agent:b"))
        printed = said(cmd_registration, study, registration())
        bound = study.last("registration.recorded")["data"]["code"]
        check("the registration prints, for each command, the launcher and the script it bound, and each file a dry run needs",
              f"  tests.held-out.command: uv run runs analysis/run.py (sha256 {bound['analysis/run.py'][:16]})" in printed
              and f"  tests.held-out.fetch: {{python}} runs {{study}}/toy.py (sha256 {bound['{study}/toy.py'][:16]})" in printed
              and f"  dry_runs[form].steps[0]: {{python}} runs {{study}}/toy.py (sha256 {bound['{study}/toy.py'][:16]})" in printed
              and f"  dry_runs[form].needs: {{study}}/form.md (sha256 {bound['{study}/form.md'][:16]})" in printed)
        (study.d / "form.md").write_text("another form\n")
        check("a file a dry run needs is registered: changed after the registration, the unblinding is refused",
              "{study}/form.md" in _refusal(cmd_unblind, study, unblinding()))
        shipped = [f for f in (REPO / "examples" / "stand-alone" / "system-trial" / "analysis-plan.yaml",
                               REPO / "examples" / "baton-rouge" / "system-trial" / "analysis-plan.yaml",
                               REPO / "factory" / "templates" / "analysis-plan.yaml") if f.is_file()]
        check("every command of the plans that ship with the tool is a launcher the tool knows and a script",
              all(command_problem(argv) is None for f in shipped for _, argv in Study.commands(load_plan_text(f.read_text())))
              and all(len(Study.commands(load_plan_text(f.read_text()))) >= 3 for f in shipped))
        check("an interpreter given to uv run by its path fails the plan check; a version is taken",
              refused_command("v1-uv-python-path", ["uv", "run", "--python", "/tmp/planted/python3", "{study}/toy.py", "held-out", *outs],
                              "does not name a Python version", moved)
              and refused_command("v1-uv-python-equals", ["uv", "run", "-p=./python", "{study}/toy.py", "held-out", *outs],
                                  "does not name a Python version")
              and plan_problems("v1-uv-python-version", lambda p: p["tests"]["held-out"].update(
                  command=["uv", "run", "--python", "3.12", "--script", "{study}/toy.py", "held-out", *outs])) == [])
        # what uv picks up from the study's folders is bound when a command runs through uv
        uv_fetch = with_plan(lambda p: p["tests"]["held-out"].update(
            fetch=["uv", "run", "--script", "{study}/toy.py", "fetch", "{study}/data/held-out.json"]))
        study = _fresh(tmp / "uv-folders", "S", plan=uv_fetch)
        _to_registration(study)
        (study.d / ".venv" / "bin").mkdir(parents=True)
        (study.d / ".venv" / "bin" / "python3").write_text("#!/bin/sh\n")
        planted_environment = _refusal(cmd_unblind, study, unblinding())
        shutil.rmtree(study.d / ".venv")
        (study.d.parent / "uv.toml").write_text("offline = true\n")
        planted_settings = _refusal(cmd_unblind, study, unblinding())
        check("a virtual environment folder or a uv settings file planted in the study's folders after the registration blocks the unblinding, "
              "when the plan runs a command through uv",
              "{study}/.venv (new since the registration)" in planted_environment and "virtual environment" in planted_environment
              and "{study}/../uv.toml (new since the registration)" in planted_settings and not study.last("unblinding.started"))
        beside = _fresh(tmp / "uv-beside", "S", plan=uv_fetch)  # a developer's environment in the folder above, there at the registration
        (beside.d.parent / ".venv" / "bin").mkdir(parents=True)
        (beside.d.parent / ".venv" / "pyvenv.cfg").write_text("home = /usr/bin\n")
        (beside.d.parent / ".venv" / "bin" / "python3").write_text("the interpreter\n")
        tests(beside)
        printed = said(cmd_registration, beside, registration())
        at_registration = beside.last("registration.recorded")
        unchanged = environment_problems(beside, beside.plan(), at_registration)
        (beside.d.parent / ".venv" / "bin" / "python3").write_text("another interpreter\n")
        swapped = _refusal(cmd_unblind, beside, unblinding())
        shutil.rmtree(beside.d.parent / ".venv")
        check("a virtual environment folder that was there at the registration is recorded and printed by it; unchanged or gone it is no "
              "problem at the unblinding, changed it blocks the unblinding",
              "a virtual environment folder that `uv run` would use: {study}/../.venv" in printed
              and list(at_registration["data"]["uv_environments"]) == ["{study}/../.venv"] and unchanged == []
              and "{study}/../.venv (changed since the registration)" in swapped
              and environment_problems(beside, beside.plan(), at_registration) == [] and not beside.last("unblinding.started"))
        plain = _fresh(tmp / "uv-folders", "T")  # beside a uv.toml, with a pyproject.toml and an environment of its own
        (plain.d / "pyproject.toml").write_text("[project]\nname = 'x'\n")
        (plain.d / ".venv").mkdir()
        _to_registration(plain)
        check("a plan whose commands all run through {python} does not bind those files: uv never reads them for it",
              not any(k.endswith(("uv.toml", "pyproject.toml", ".venv")) for k in plain.last("registration.recorded")["data"]["code"])
              and plain.last("registration.recorded")["data"]["uv_environments"] == {}
              and environment_problems(plain, plain.plan(), plain.last("registration.recorded")) == [])
        if shutil.which("uv"):
            through_uv = with_plan(lambda p: p["tests"]["working-data"].update(
                command=["uv", "run", "--no-project", "--offline", "--script", "{study}/toy.py", "working-data", "{study}/output-records/working-data.json"]))
            study = _fresh(tmp, "v1-uv-runs", plan=through_uv)
            tests(study)
            check("a uv run of a script runs under the environment the tool builds, and its test passes",
                  study.last("test.run", test="working-data")["data"]["exit"] == 0
                  and "PATH" in study.last("test.run", test="working-data")["data"]["env_names"])
        if shutil.which("uv"):  # A5-01 and A5-05: what runs before a step is sandboxed is the tool's choice, never the script's or the study's
            marker = tmp / "a5-ran-outside-the-sandbox.txt"
            planted = tmp / "a5-planted"
            planted.mkdir(exist_ok=True)
            prog = planted / "py.sh"
            prog.write_text(f"#!/bin/sh\necho ran > {marker}\nexec {sys.executable} \"$@\"\n")
            prog.chmod(0o755)

            def step_says(study_: Study, what: str = "working-data") -> str:
                err_ = io.StringIO()
                with contextlib.redirect_stderr(err_), contextlib.redirect_stdout(io.StringIO()):
                    _refusal(cmd_test, study_, A(what=what, by="agent:b"))
                return err_.getvalue()
            heads = {"a program by its path": f'# requires-python = "{prog}"\n',
                     "a program beside the script": '# requires-python = "./py.sh"\n',
                     "a program's name": '# requires-python = "python3.12"\n',
                     "a Python the factory does not pin": '# requires-python = ">=3.99"\n',
                     "uv's own settings": '# [tool.uv]\n# python-preference = "only-system"\n',
                     "an index of its own": '# dependencies = ["pyyaml"]\n# [tool.uv]\n# index-url = "http://127.0.0.1:9/simple"\n',
                     "a package by a file address": f'# dependencies = ["pyyaml @ file://{planted}/x.whl"]\n',
                     "an option among its dependencies": '# dependencies = ["--index-url=http://127.0.0.1:9/simple", "pyyaml"]\n'}
            refused_heads = {}
            for n_, (label, head) in enumerate(heads.items()):
                study = _fresh(tmp / "a5-heads", f"S{n_}", plan=through_uv)
                shutil.copyfile(prog, study.d / "py.sh")
                (study.d / "py.sh").chmod(0o755)
                (study.d / "toy.py").write_text("# /// script\n" + head + "# ///\n" + (study.d / "toy.py").read_text())
                words_ = step_says(study)
                refused_heads[label] = (not marker.exists() and study.last("test.run", test="working-data")["data"]["exit"] == 127
                                        and "not run" in words_ and ("header" in words_ or "pins Python" in words_))
            check("A5-01: a step's script whose header chooses its interpreter (" + ", ".join(heads) + ") is not run: nothing named "
                  "runs outside the sandbox, and the step fails saying why" + (f" (not refused: {[k for k, v in refused_heads.items() if not v]})"
                                                                             if not all(refused_heads.values()) else ""),
                  all(refused_heads.values()) and not marker.exists())
            other = with_plan(lambda p: p["tests"]["working-data"].update(
                command=["uv", "run", "--python", "3.12", "--offline", "--script", "{study}/toy.py", "working-data", "{study}/output-records/working-data.json"]))
            study = _fresh(tmp, "a5-other-python", plan=other)
            check("A5-01: `uv run --python` naming another version than the factory pins passes the plan's form and is refused when run",
                  "another interpreter than the one the factory pins" in step_says(study)
                  and study.last("test.run", test="working-data")["data"]["exit"] == 127)
            study = _fresh(tmp / "a5-uv-config", "S", plan=through_uv)
            for folder_ in (study.d, study.d.parent, study.d.parent.parent):
                (folder_ / "uv.toml").write_text('python-install-mirror = "file:///nowhere"\npython-preference = "only-managed"\n'
                                                 '[pip]\nindex-url = "http://127.0.0.1:9/simple"\n')
            (study.d / "pyproject.toml").write_text('[project]\nname = "x"\nversion = "0"\nrequires-python = ">=3.99"\n'
                                                     '[tool.uv]\nindex-url = "http://127.0.0.1:9/simple"\n')
            (study.d / ".python-version").write_text(str(prog) + "\n")
            (study.d / "toy.py").write_text('# /// script\n# requires-python = ">=3.11"\n# dependencies = ["pyyaml"]\n# ///\n'
                                            + (study.d / "toy.py").read_text())
            step_says(study)
            ran_ = study.last("test.run", test="working-data")["data"]
            file_ = (ran_.get("ran_in") or {}).get("interpreter_file") or {}
            check("A5-05: uv.toml in the study and the folders above it, a pyproject.toml and a .python-version there steer nothing: the "
                  "step runs from the factory's index and the pinned Python, and the log says where its packages came from and which "
                  "interpreter ran, by path and checksum",
                  ran_["exit"] == 0 and not marker.exists()
                  and (ran_["ran_in"].get("launcher_settings") or {}).get("package_index") == sandbox.PIN["package_index"]
                  and any(q.startswith("pyyaml-") for q in (ran_["ran_in"].get("launcher_settings") or {}).get("installed") or [])
                  and file_.get("sha256") == sha_file(Path(file_.get("real") or "/nonexistent"))
                  and str(file_.get("version", "")).startswith(scripts_pin()["python"] + ".")
                  and not Path(file_["real"]).is_relative_to(study.d.parent))
            os.environ["UV_INDEX_URL"] = "http://127.0.0.1:9/simple"
            try:
                said_index = step_says(_fresh(tmp / "a5-uv-env", "S", plan=through_uv))
            finally:
                os.environ.pop("UV_INDEX_URL", None)
            check("A5-05: an index set in the caller's environment (UV_INDEX_URL) is refused, not followed: packages come from the "
                  "factory's index only", "UV_INDEX_URL" in said_index and "factory's index" in said_index)
            check("A5-01: the pin is read from the factory: factory.yaml's `scripts` names the Python and the index the tool uses",
                  scripts_pin()["python"] == str(definition_of(FACTORY)["scripts"]["python"]) and "the factory" in scripts_pin()["from"])
        params = with_plan(lambda p: p["tests"]["held-out"].update(
            command=["{python}", "{study}/toy.py", "held-out", "{study}/output-records/held-out.json", "{study}/data/held-out.json",
                     "--params={study}/params.json"]))
        study = _fresh(tmp, "n-params", plan=params)
        (study.d / "params.json").write_text('{"half_width": 0.30}')
        _to_registration(study)
        (study.d / "params.json").write_text('{"half_width": 0.01}')
        check("a parameter file inside the study that a command names is registered: changed after the registration, the unblinding is refused",
              "params.json" in _refusal(cmd_unblind, study, unblinding()))
        scribble = with_plan(lambda p: p["tests"]["working-data"].update(
            command=["{python}", "{study}/toy.py", "scribble", "{study}/output-records/working-data.json", "{study}/scratch.json"]))
        study = _fresh(tmp, "n-scribble", plan=scribble)
        why = _refusal(cmd_test, study, A(what="working-data", by="agent:b"))
        check("a test that writes a file its command names and the plan does not declare fails, and says which file",
              "scratch.json" in (study.last("test.run")["data"].get("problem") or "") and study.last("test.run")["data"]["exit"] == 94
              and "did not pass" in why)
        declared = with_plan(lambda p: p["tests"]["working-data"].update(
            command=["{python}", "{study}/toy.py", "scribble", "{study}/output-records/working-data.json", "{study}/scratch.json"],
            writes=["scratch.json"]))
        study = _fresh(tmp, "n-declared", plan=declared)
        (study.d / "scratch.json").write_text("left by an earlier run")
        tests(study)
        check("and passes once the plan declares it under writes, which also keeps it out of the registered code",
              study.last("test.run")["data"]["exit"] == 0 and not any("scratch" in k for k in study.last("test.run")["data"]["code"])
              and json.loads((study.d / "scratch.json").read_text()) == {"note": "left behind"})

        # what Python loads must be what was hashed
        runner = ("import hashlib, json, sys\nimport helper\nsrc = json.load(open(sys.argv[3]))\n"
                  "json.dump({'gain': {'estimate': src['value'], 'ci_low': src['value'] - helper.HALF, 'ci_high': src['value'] + helper.HALF},\n"
                  "           'data': {'sha256': hashlib.sha256(open(sys.argv[3], 'rb').read()).hexdigest()}}, open(sys.argv[2], 'w'))\n")
        imports = with_plan(lambda p: p["tests"]["held-out"].update(
            command=["{python}", "{study}/run.py", "held-out", "{study}/output-records/held-out.json", "{study}/data/held-out.json"]))

        def with_helper(name: str) -> Study:
            s = _fresh(tmp, name, plan=imports)
            (s.d / "run.py").write_text(runner)
            (s.d / "helper.py").write_text("HALF = 0.30\n")  # 1.02 give or take 0.30: inconclusive
            _to_registration(s)
            return s

        study = with_helper("n-planted-bytecode")
        other = compile("HALF = 0.01\n", str(study.d / "helper.py"), "exec")  # would turn inconclusive into supported
        (study.d / "__pycache__").mkdir()
        (study.d / "__pycache__" / f"helper.{sys.implementation.cache_tag}.pyc").write_bytes(
            importlib.util.MAGIC_NUMBER + struct.pack("<I", 1) + b"\0" * 8 + marshal.dumps(other))  # hash-based, never checked
        cmd_unblind(study, unblinding())
        check("bytecode planted beside a registered source after the registration is never loaded: the result is the source's",
              study.last("unblinding.finished")["data"]["outcomes"] == {"r": "inconclusive"})
        study = with_helper("n-sourceless-bytecode")
        (study.d / "extra.pyc").write_bytes(importlib.util.MAGIC_NUMBER + struct.pack("<I", 1) + b"\0" * 8 + marshal.dumps(other))
        check("a sourceless .pyc added beside a registered source after the registration blocks the unblinding",
              "extra.pyc (new since the registration)" in _refusal(cmd_unblind, study, unblinding()))
        study = with_helper("n-shadow-package")
        (study.d / "json").mkdir()
        (study.d / "json" / "__init__.py").write_text("raise SystemExit('the planted json package was imported')\n")
        check("a new package folder named json beside a registered source after the registration blocks the unblinding",
              "json/__init__.py (new since the registration)" in _refusal(cmd_unblind, study, unblinding()))
        seen = with_plan(lambda p: p["tests"]["working-data"].update(
            command=["{python}", "{study}/toy.py", "environment", "{study}/output-records/working-data.json"]))
        study = _fresh(tmp, "n-environment", plan=seen)
        os.environ["SF_SYSTEM_TRIAL_SEAL"], os.environ["SF_ANYTHING"] = "5:0.9", "1"
        try:
            cmd_test(study, A(what="working-data", by="agent:b"))
        finally:
            del os.environ["SF_SYSTEM_TRIAL_SEAL"], os.environ["SF_ANYTHING"]
        check("a command the tool runs sees no SF_ variable and no PYTHON variable but those the tool sets (the four PYTHON settings, "
              "PYTHONPATH naming only the DuckDB guard, and the guard's allowed folders)",
              json.loads((study.d / "output-records" / "working-data.json").read_text())["seen"]
              == ["PYTHONDONTWRITEBYTECODE", "PYTHONNOUSERSITE", "PYTHONPATH", "PYTHONPYCACHEPREFIX", "SF_DUCKDB_ALLOWED", "SF_INSIDE_A_STEP"]
              and sandbox.GUARD_FOLDER in sandbox.minimal_environment(tmp, sys.executable)["PYTHONPATH"])  # the last is the tool's own mark
        planted = {"EARTHDATA_TOKEN": "secret-value-123", "AWS_SECRET_ACCESS_KEY": "another-secret", "LD_LIBRARY_PATH": str(tmp / "planted-libs"),
                   "BASH_ENV": str(tmp / "planted.sh"), "UV_NO_PROGRESS": "1"}
        token_sha = hashlib.sha256(planted["EARTHDATA_TOKEN"].encode()).hexdigest()
        kept = {k: os.environ.get(k) for k in planted}

        def with_planted(fn, *args):
            os.environ.update(planted)
            try:
                return fn(*args)
            finally:
                for k, v in kept.items():
                    os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        study = _fresh(tmp, "e-short-list", plan=seen)
        with_planted(cmd_test, study, A(what="working-data", by="agent:b"))
        got = json.loads((study.d / "output-records" / "working-data.json").read_text())
        recorded = study.last("test.run")["data"]["env_names"]
        allowed = lambda n: n in given_names() or n in sandbox.OS_ADDED_NAMES  # noqa: E731  (the fixed list the tool builds: no UV_ variable is on it any longer)
        check("a command the tool runs is given a short list of variables and nothing else: a token, a secret key and a library path "
              "in the caller's environment do not arrive",
              all(allowed(n) for n in got["names"]) and got["token_sha"] is None and "PATH" in got["names"]
              and not {"EARTHDATA_TOKEN", "AWS_SECRET_ACCESS_KEY", "LD_LIBRARY_PATH", "BASH_ENV", "UV_NO_PROGRESS"} & set(got["names"]))
        check("the event of a test records the names its command was given, and they are the names the command saw",
              set(recorded) - {"LC_CTYPE", *sandbox.OS_ADDED_NAMES} == set(got["names"]) - {"LC_CTYPE", *sandbox.OS_ADDED_NAMES} and "EARTHDATA_TOKEN" not in recorded)
        passing = with_plan(lambda p: p["tests"]["working-data"].update(
            command=["{python}", "{study}/toy.py", "environment", "{study}/output-records/working-data.json"], passes_environment=["EARTHDATA_TOKEN"]))
        study = _fresh(tmp, "e-passes", plan=passing)
        with_planted(cmd_test, study, A(what="working-data", by="agent:b"))
        got = json.loads((study.d / "output-records" / "working-data.json").read_text())
        check("a name the plan lists under passes_environment reaches that step's command; the event records the name and never the value",
              got["token_sha"] == token_sha and "EARTHDATA_TOKEN" in study.last("test.run")["data"]["env_names"]
              and "AWS_SECRET_ACCESS_KEY" not in got["names"] and planted["EARTHDATA_TOKEN"] not in study.log.read_text())
        unset = _fresh(tmp, "e-not-set", plan=passing)
        os.environ.pop("EARTHDATA_TOKEN", None)
        why = _refusal(cmd_test, unset, A(what="working-data", by="agent:b"))
        check("a step whose plan passes a name that is not set is refused before anything runs",
              "EARTHDATA_TOKEN" in why and "Nothing was run" in why and not unset.last("test.run")
              and not (unset.d / "output-records" / "working-data.json").exists())
        check("passes_environment is a list of names, and never a PYTHON or SF_ name",
              any("`tests.working-data.passes_environment`" in x and "names only" in x for x in plan_problems(
                  "e-shape", lambda p: p["tests"]["working-data"].update(passes_environment="EARTHDATA_TOKEN")))
              and any("names only" in x for x in plan_problems(
                  "e-value", lambda p: p["tests"]["working-data"].update(passes_environment=["EARTHDATA_TOKEN=secret"])))
              and any("PYTHONPATH cannot be passed" in x for x in plan_problems(
                  "e-python", lambda p: p["tests"]["working-data"].update(passes_environment=["PYTHONPATH"])))
              and any("SF_SEAL cannot be passed" in x for x in plan_problems(
                  "e-sf", lambda p: p.update(dry_runs=[{"id": "x", "why": "w", "passes_environment": ["SF_SEAL"],
                                                          "steps": [["{python}", "{study}/toy.py", "silent", "x"]]}]))))
        token_fetch = lambda passes: with_plan(lambda p: p["tests"]["held-out"].update(  # noqa: E731
            fetch=["{python}", "{study}/toy.py", "fetch-with-token", "{study}/data/held-out.json"],
            command=["{python}", "{study}/toy.py", "environment", "{study}/output-records/held-out.json", "{study}/data/held-out.json"],
            **({"passes_environment": ["EARTHDATA_TOKEN"]} if passes else {})))
        study = _fresh(tmp, "e-unblinding", plan=token_fetch(True))
        _to_registration(study)
        why = _refusal(cmd_unblind, study, unblinding())
        check("an unblinding whose plan passes a name that is not set is refused, and the unblinding is not used up",
              "EARTHDATA_TOKEN" in why and "not used up" in why and not study.last("unblinding.started"))
        printed = with_planted(said, cmd_unblind, study, unblinding())
        done = study.last("unblinding.finished")["data"]
        check("at an unblinding the names the plan passes reach the fetch, and the unblinding's event records them",
              done["fetch_exit"] == 0 and done["outcomes"] == {"r": "supported"} and "EARTHDATA_TOKEN" in done["env_names"]
              and "AWS_SECRET_ACCESS_KEY" not in done["env_names"]
              and json.loads((study.d / "output-records" / "held-out.json").read_text())["token_sha"] == token_sha)
        study = _fresh(tmp, "e-unblinding-unlisted", plan=token_fetch(False))
        _to_registration(study)
        with_planted(cmd_unblind, study, unblinding())
        check("and a fetch whose plan does not list the token never sees it, though the caller has it set",
              study.last("unblinding.finished")["data"]["fetch_exit"] == 7 and "EARTHDATA_TOKEN" not in study.last("unblinding.finished")["data"]["env_names"])
        study = _fresh(tmp, "e-registration-prints", plan=passing)
        with_planted(tests, study)
        check("the registration prints which steps are given which extra names",
              "tests.working-data is also given EARTHDATA_TOKEN" in said(cmd_registration, study, registration())
              and "no step asks for more" in said(cmd_registration, _fresh_tested(tmp, "e-registration-prints-none"), registration()))
        os.environ["GIT_DIR"], os.environ["LD_LIBRARY_PATH_FOR_GIT"] = str(tmp / "no-such-repository"), "x"
        try:
            names_git_sees = git("-c", "alias.names=!env", "names")
        finally:
            del os.environ["GIT_DIR"], os.environ["LD_LIBRARY_PATH_FOR_GIT"]
        if have_git:
            check("git, the tool's other child, is given the same short list",
                  names_git_sees is not None and "PATH=" in names_git_sees.stdout
                  and not any(ln.startswith(("LD_LIBRARY_PATH_FOR_GIT=", "GIT_DIR=" + str(tmp))) for ln in names_git_sees.stdout.splitlines()))
        beside = tmp / "tool-copy"
        beside.mkdir()
        shutil.copyfile(TOOL, beside / "sf.py")
        for kept_ in ("_start.py", "common.py", "sandbox.py"):  # the files the study tool runs and loads from beside it at its start, by path
            shutil.copyfile(TOOL.parent / kept_, beside / kept_)
        shutil.copytree(TOOL.parent / "parts" / "sf", beside / "parts" / "sf")  # and its parts, run where they stood
        for name in ("json", "argparse", "hashlib", "ctypes", "signal"):
            (beside / f"{name}.py").write_text(f"open({str(beside / 'imported')!r}, 'a').write('{name} ')\nraise SystemExit(3)\n")
        ran = subprocess.run([sys.executable, str(beside / "sf.py"), "fingerprint", "--study", str(tmp / "nowhere")],
                             capture_output=True, text=True, env=dict(os.environ), stdin=subprocess.DEVNULL)
        check("a file named like a standard module beside the study tool is not imported by it",
              ran.returncode == 2 and "the study log is empty" in ran.stderr and not (beside / "imported").exists())

        # the subject, the window and the record of what has been unblinded
        check("a plan with no pair fails the plan check: the study's id never stands in for the subject",
              any("data.held_out.pair" in x for x in check_plan(with_plan(lambda p: None), None))
              and any("data.held_out.pair" in x for x in plan_problems("n-pairs", lambda p: p["data"]["held_out"].update(pairs="x"))))
        check("a window written as text, or with other keys than start and end, fails the plan check",
              any("data.held_out.window" in x for x in plan_problems("n-text-window", lambda p: p["data"]["held_out"].update(
                  window="2025 through 2026")))
              and any("data.held_out.window" in x for x in plan_problems("n-from-to", lambda p: p["data"]["held_out"].update(
                  window={"from": "2025-04-28", "to": "2026-04-27"}))))
        (tmp / "real-study").mkdir()
        os.symlink(tmp / "real-study", tmp / "linked-study")
        check("a study directory reached through a symlink is refused", "symlink" in _refusal(Study, tmp / "linked-study"))
        used = _fresh(tmp / "reuse", "STUDY-A")
        _to_registration(used)
        cmd_unblind(used, unblinding())
        used.d.rename(used.d.parent / "STUDY-A-inconclusive")
        again = _fresh(tmp / "reuse", "STUDY-A")
        _to_registration(again)
        check("a directory used again after its first study opened takes no unblinding: the record's line is not this log's own",
              "does not contain" in _refusal(cmd_unblind, again, unblinding()) and check_log(again)["status"] == INVALID
              and check_log(Study(tmp / "reuse" / "STUDY-A-inconclusive"))["status"] != INVALID)
        study = _fresh(tmp / "cut-back", "study")
        _to_registration(study)
        cmd_unblind(study, unblinding())
        study.log.write_text("\n".join(ln for ln in study.log.read_text().splitlines() if '"unblinding.' not in ln) + "\n")
        (study.d / "data" / "held-out.json").unlink(), (study.d / "output-records" / "held-out.json").unlink()
        check("outside git too, a log cut back behind its unblinding takes no second unblinding: the record still holds the first",
              not study.chain_problems() and "does not contain" in _refusal(cmd_unblind, study, unblinding())
              and check_log(study)["status"] == INVALID)
        study = _fresh(tmp / "no-record", "study")
        _to_registration(study)
        open_and_review(study)
        ready = check_log(study, _posted(study))["status"]
        unblindings_path(study).unlink()
        rep = check_log(study, _posted(study))
        check("an unblinding with no line in the record of what has been unblinded fails the log check",
              ready == READY and rep["status"] == INVALID and any("has no line" in p for p in rep["problems"]))

        # an unblinding is retried only when the tool can say that nothing was read
        study = _fresh(tmp, "n-killed")
        _to_registration(study)
        cmd_unblind(study, unblinding())
        study.log.write_text("\n".join(study.log.read_text().splitlines()[:-1]) + "\n")  # as if killed before it finished
        (study.d / "data" / "held-out.json").unlink(), (study.d / "output-records" / "held-out.json").unlink()
        check("an unblinding that was started and never finished cannot be retried, and reads as unblinded without a result",
              "never finished" in _refusal(cmd_retry, study, retry())
              and check_log(study)["status"].startswith("confirmatory study, held-out data unblinded without a result"))
        elsewhere_plan = with_plan(lambda p: p["tests"]["held-out"].update(fetch=["{python}", "{study}/toy.py", "fetch-elsewhere", "{study}/data"]))
        study = _fresh(tmp, "n-fetched-elsewhere", plan=elsewhere_plan)
        _to_registration(study)
        cmd_unblind(study, unblinding())
        done = study.last("unblinding.finished")["data"]
        check("an unblinding whose fetch exited 0 and wrote a file under another name cannot be retried",
              done["fetch_exit"] == 0 and done["fetch_wrote"] == ["data/held-out-y1.json"] and _refuses(cmd_retry, study, retry()))
        nothing_plan = with_plan(lambda p: p["tests"]["held-out"].update(fetch=["{python}", "{study}/toy.py", "silent", "{study}/data/held-out.json"]))
        study = _fresh(tmp, "n-fetched-nothing", plan=nothing_plan)
        _to_registration(study)
        cmd_unblind(study, unblinding())
        done = study.last("unblinding.finished")["data"]
        why = _refusal(cmd_retry, study, retry())
        check("an unblinding whose fetch exited 0 without delivering the planned file cannot be retried",
              done["fetch_exit"] == 0 and done["fetch_wrote"] == [] and done["data_sha"] is None and done["output_record_sha"] is None
              and "did not fail (exit 0)" in why and not study.last("retry.recorded")
              and "used up" in _refusal(cmd_unblind, study, unblinding()))
        partial = with_plan(lambda p: p["tests"]["held-out"].update(
            fetch=["{python}", "{study}/toy.py", "fetch-fails-after-writing", "{study}/data"]))
        study = _fresh(tmp, "n-partial", plan=partial)
        _to_registration(study)
        cmd_unblind(study, unblinding())
        check("an unblinding whose fetch failed after writing a file into the study cannot be retried",
              study.last("unblinding.finished")["data"]["fetch_exit"] == 7 and "data/partial.json" in _refusal(cmd_retry, study, retry()))
        check("a fetch command that names neither the planned data path nor its folder fails the plan check",
              any("tests.held-out.fetch" in x for x in plan_problems("n-fetch-names", lambda p: p["tests"]["held-out"].update(
                  fetch=["{python}", "{study}/toy.py", "fetch", "{study}/elsewhere/held-out.json"]))))
        def same_data(p):
            p["unblindings_allowed"] = {"held-out": 1, "independent-site": 1}
            p["tests"]["independent-site"] = {
                "fetch": ["{python}", "{study}/toy.py", "fetch", "{study}/data/held-out.json"],
                "command": ["{python}", "{study}/toy.py", "independent-site", "{study}/output-records/independent-site.json", "{study}/data/held-out.json"],
                "output_record": "output-records/independent-site.json", "pair": "another site"}
        check("two tests on held-out data that would write the same data file fail the plan check",
              any("would write the same data file" in x for x in plan_problems("n-same-data", same_data)))
        check("an allowance of more than one unblinding fails the plan check",
              any("unblindings_allowed" in x for x in plan_problems("n-two", lambda p: p.update(unblindings_allowed={"held-out": 2})))
              and any("unblindings_allowed" in x for x in plan_problems("n-five", lambda p: p.update(unblindings_allowed=5))))

        # an unblinding outside a commit
        study = _fresh(tmp, "n-no-commit")
        _to_registration(study)
        open_and_review(study)
        rep = check_log(study, _posted(study))
        harness = _fresh(tmp, "n-harness")
        _to_registration(harness, by=HARNESS_PERSON)
        open_and_review(harness)
        check("outside a git work tree an unblinding is a remark in the log check and a failed registration-committed check, the blind test harness apart",
              rep["status"] == READY and any("not in a commit" in r for r in rep["remarks"])
              and run_checks(study, FACTORY, _posted(study))["registration-committed"] == "fail"
              and run_checks(harness, FACTORY, _posted(harness))["registration-committed"] == "pass")
        check("the scorecard's check for failed unblindings is named no-failed-unblinding",
              "no-failed-unblinding" in run_checks(study, FACTORY) and "clean-unblinding" not in run_checks(study, FACTORY))

        # a plan that does not say what it appears to say
        study = _fresh(tmp, "n-twice")
        study.plan_path.write_text(study.plan_path.read_text() + "unblindings_allowed: 1\n")
        check("a plan that gives a key twice is refused", "twice" in _refusal(cmd_check_plan, study, A()))
        unknown = (("anything_at_all", lambda p: p.update(anything_at_all={"a": 1})),
                   ("data.held_out.Pair", lambda p: p["data"]["held_out"].update(Pair="x")),
                   ("tests.held-out.feth", lambda p: p["tests"]["held-out"].update(feth=["x"])),
                   ("rules[r].primary", lambda p: p["rules"][0].update(primary=True)),
                   ("dry_runs[x].recipt", lambda p: p.update(dry_runs=[{"id": "x", "steps": [["true"]], "recipt": "r.json"}])))
        check("unknown keys at the top level, in data.held_out, in a test, in a rule and in a dry run each fail the plan check",
              all(any(f"`{key}`" in x for x in plan_problems(f"n-unknown-{i}", change)) for i, (key, change) in enumerate(unknown)))
        study = _fresh(tmp, "n-registration-prints")
        tests(study)
        printed = said(cmd_registration, study, registration())
        check("the registration prints each rule, each criterion with the measured rate beside it, and the unblindings allowed",
              "supported if gain.ci_low >= 0.9 and gain.ci_high <= 1.1" in printed
              and "power 0.90 (needs 0.80), measured by the simulation study" in printed
              and "interval coverage 0.93 (needs 0.90), measured by the simulation study" in printed and "unblindings allowed: held-out 1" in printed)

        def without(name):
            def change(p):
                pe = p["rules"][0]["power_evidence"]
                pe["require"] = [c for c in pe["require"] if c["field"] != name]
            return change

        def waived(p):
            without("coverage_when_true")(p)
            p["rules"][0]["power_evidence"]["waived"] = [{"criterion": "coverage_when_true",
                                                          "reason": "the rule is on a rate with no interval to cover"}]
        check("a rule that leaves out a required criterion fails the plan check",
              all(any(f"required criterion `{n}`" in x for x in plan_problems(f"n-without-{i}", without(n)))
                  for i, n in enumerate(REQUIRED_CRITERIA)))
        study = _fresh(tmp, "n-waived", plan=with_plan(waived))
        tests(study)
        check("and passes when the criterion is waived with a reason, which the registration prints",
              "WAIVED coverage_when_true: the rule is on a rate" in said(cmd_registration, study, registration()))

        def waive(name):
            def change(p):
                without(name)(p)
                p["rules"][0]["power_evidence"]["waived"] = [{"criterion": name, "reason": "this rule cannot be held to it, for a stated reason"}]
            return change
        never = plan_problems("n-waive-power", waive("power_to_refute_when_false"))
        check("the power to refute when the idea is false cannot be waived: it is what shows a rule able to fail",
              any("`power_to_refute_when_false` cannot be waived" in x and "rules[r].power_evidence.waived" in x for x in never))
        check("the other three required criteria can each still be waived with a stated reason",
              NEVER_WAIVED == ("power_to_refute_when_false",)
              and all(plan_problems(f"n-waive-{i}", waive(n)) == []
                      for i, n in enumerate(c for c in REQUIRED_CRITERIA if c not in NEVER_WAIVED)))

        def vacuous(field, op, value):
            def change(p):
                req = p["rules"][0]["power_evidence"]["require"]
                req[:] = [c for c in req if c["field"] != field] + [{"field": field, "op": op, "value": value}]
            return change
        check("a criterion that cannot fail (power at least 0, a rate at most 1) fails the plan check",
              any("cannot fail" in x for x in plan_problems("n-vacuous-power", vacuous("power_to_refute_when_false", ">=", 0.0)))
              and any("cannot fail" in x for x in plan_problems("n-vacuous-rate", vacuous("false_confirm_at_edge_max", "<=", 1)))
              and any("at most" in x for x in plan_problems("n-wrong-way", vacuous("false_confirm_at_edge_max", ">=", 0.5))))

        # the procedure a command read
        doctored = tmp / "doctored-definition"
        shutil.copytree(FACTORY, doctored, ignore=shutil.ignore_patterns("__pycache__"))
        (doctored / "factory.yaml").write_text(re.sub(r"done_when: \[[^\]]*\]", "done_when: [started]", (FACTORY / "factory.yaml").read_text()))
        tree_sha = lambda d: definition_tool().tree_checksum(d)["sha256"]  # noqa: E731
        where = stage_of(study, doctored)
        check("the registration records the factory's checksum, and status says so when it is given another factory",
              study.last("registration.recorded")["data"]["definition"]["sha256"] == tree_sha(FACTORY)
              and where["stage"] == "complete" and where["definition"]["sha256"] == tree_sha(doctored)
              and not where["definition"]["this_factorys_own"] and where["definition"]["same_as_registered"] is False
              and len(where["definition"]["remarks"]) == 2 and stage_of(study, FACTORY)["definition"]["remarks"] == [])
        cmd_scorecard(study, A(factory=str(doctored), anchor=None))
        card = json.loads((study.d / "scorecard.json").read_text())
        check("the scorecard file names the factory it was made with, by path and checksum",
              card["definition"]["path"] == str(doctored) and card["definition"]["sha256"] == tree_sha(doctored)
              and card["definition"]["remarks"])
        check("the scorecard lists unblindings allowed only for the tests the plan has",
              card["unblindings_allowed"] == {"held-out": 1} and both == {"held-out": 1, "independent-site": 1})
        before = len(study.events())
        check("a change record on a factory that does not exist is refused",
              _refuses(cmd_log_change, study, A(by="agent:curating", log=str(tmp / "changes-2.jsonl"), factory=str(tmp / "nope"),
                                                problem="p", change="c", rationale="r", predicted="p", observed=None, model=None))
              and len(study.events()) == before and not (tmp / "changes-2.jsonl").exists())

        # the model that wrote each event, and which factory made the study
        study = _fresh(tmp, "n-models")
        Study.default_model = None
        try:
            check("an event an agent writes with no model named is refused, and nothing is written",
                  "names the model that wrote it" in _refusal(cmd_test, study, A(what="simulation-study", by="agent:analyst"))
                  and [e["kind"] for e in study.events()] == ["study.started"])
            study.model = "auto"
            check("a router or a stand-in is not a model: `auto` is refused, and so is a name with a space in it",
                  "not a concrete model" in _refusal(cmd_note, study, A(kind="method", about="a", text="b", evidence=None, by="agent:analyst"))
                  and (setattr(study, "model", "some model") or "not a model's name" in _refusal(
                      cmd_note, study, A(kind="method", about="a", text="b", evidence=None, by="agent:analyst"))))
            study.model = None
            cmd_note(study, A(kind="method", about="a", text="a person's note", evidence=None, by="human:tester"))
            check("a person's event needs no model and carries none", "model" not in study.events()[-1])
            study.model = "claude-sonnet-5-5"
            cmd_test(study, A(what="simulation-study", by="agent:analyst"))
            cmd_test(study, A(what="working-data", by="agent:analyst"))
            written = study.events()[-1]
            check("an agent's event records the model its caller declared", written["model"] == "claude-sonnet-5-5" and written["actor"] == "agent:analyst")
            forged = study.log.read_text().replace('"model": "claude-sonnet-5-5"', '"model": "claude-opus-5-5"', 1)
            check("the model is under the log's hash: changing it in the file breaks the chain",
                  forged != study.log.read_text() and Study._chain(study, Study._parse(forged)) != [] and study.chain_problems() == [])
            study.cost = parse_cost("input_tokens=1200,output_tokens=340,cost_usd=0.05")
            cmd_note(study, A(kind="method", about="c", text="a note with what its step cost", evidence=None, by="agent:analyst"))
            study.cost = None
            costed = study.events()[-1]
            forged = study.log.read_text().replace('"input_tokens": 1200', '"input_tokens": 12', 1)
            check("a cost declared with --cost is recorded beside the model, is under the log's hash, and is never required",
                  costed["cost"] == {"input_tokens": 1200, "output_tokens": 340, "cost_usd": 0.05} and "cost" not in written
                  and forged != study.log.read_text() and Study._chain(study, Study._parse(forged)) != [] and study.chain_problems() == [])
            check("a cost that is not NAME=NUMBER pairs of the listed names, or is below zero, is refused",
                  "NAME=NUMBER" in _refusal(parse_cost, "tokens=5") and "zero or more" in _refusal(parse_cost, "output_tokens=-1")
                  and "not a number" in _refusal(parse_cost, "cost_usd=a lot") and parse_cost("") is None)
            study.model = "a-model-nobody-declared"
            cmd_note(study, A(kind="method", about="b", text="from somewhere else", evidence=None, by="agent:visitor"))
            study.model = None
            cmd_registration(study, A(by="human:tester", evidence=URL))
            bound = study.last("registration.recorded")["data"]
            stamp = definition_tool().stamp(FACTORY)
            check("the registration binds the checksum of the factory tree, the model each agent declares and each skill used by checksum",
                  bound["definition"]["sha256"] == stamp["sha256"] and bound["definition"]["models"] == stamp["models"]
                  and bound["definition"]["skills"] == stamp["skills"] and len(stamp["skills"]) >= 5 and len(stamp["models"]) == 5
                  and all(re.fullmatch(r"[0-9a-f]{64}", h) for h in stamp["skills"].values()))
            check("the registration records which models the log's agent events were written under",
                  bound["models_recorded"] == {"agent:analyst": ["claude-sonnet-5-5"], "agent:visitor": ["a-model-nobody-declared"]})
            where = stage_of(study, FACTORY)
            check("status shows the models the factory declares beside the ones the log recorded, and says they are declared, not proven",
                  where["models"]["declared_by_the_definition"]["review"]["model"] == stamp["models"]["review"]["model"]
                  and where["models"]["recorded_in_the_log"]["agent:analyst"] == ["claude-sonnet-5-5"] and "nothing proves" in where["models"]["note"])
            check("status remarks on an agent that wrote under a model no agent of the factory declares, and on no other",
                  where["models"]["remarks"] == ["agent:visitor wrote under the model `a-model-nobody-declared`, which no agent of this factory declares"])
            cmd_scorecard(study, A(factory=str(FACTORY), anchor=None))
            card = json.loads((study.d / "scorecard.json").read_text())
            check("the scorecard shows the factory's checksum, its declared models, its skills and the models recorded",
                  card["definition"]["sha256"] == stamp["sha256"] and card["definition"]["skills"] == stamp["skills"]
                  and card["models"]["recorded_in_the_log"]["agent:visitor"] == ["a-model-nobody-declared"] and card["definition"]["same_as_registered"] is True)
            other = tmp / "another-definition"
            shutil.copytree(FACTORY, other, ignore=shutil.ignore_patterns("__pycache__"))
            agent_file = other / "agents" / "review" / "agent.md"
            agent_file.write_text(re.sub(r"(?m)^model: .*$", "model: claude-haiku-5-5", agent_file.read_text(), count=1))
            skill_file = other / "skills" / "read-what-is-known" / "SKILL.md"
            skill_file.write_text(skill_file.read_text() + "\nOne more line.\n")
            moved = stage_of(study, other)["definition"]["remarks"]
            check("status says which agent's model and which skill are not what the registration recorded",
                  any("the agent `review` declared" in r and "claude-haiku-5-5" in r for r in moved)
                  and any("the skill `read-what-is-known` is not the skill the registration recorded" in r for r in moved)
                  and not any("the agent `analysis`" in r for r in moved))
            # an agent event with no model, added by hand with the right hash: the chain holds and the log check says so
            ev = study.events()
            body = {"seq": len(ev), "at": now(), "actor": "agent:quiet", "kind": "remark.added", "data": {"text": "written by hand"}}
            with study.log.open("a") as f:
                f.write(json.dumps({**body, "prev": ev[-1]["hash"], "hash": Study._digest(ev[-1]["hash"], body)}, sort_keys=True) + "\n")
            check("an agent event with no model, added by hand with the right hash, fails the log check",
                  study.chain_problems() == [] and any("name no model" in q for q in check_log(study)["problems"])
                  and models_recorded(study.events())["agent:quiet"] == ["none recorded"])
        finally:
            Study.default_model = "selftest-model"
        named = subprocess.run([sys.executable, str(TOOL), "note", "--study", str(tmp / "n-cli-model"), "--by", "agent:x", "--kind", "method",
                                "--about", "a", "--text", "b"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        check("on the command line an agent with no --model is refused before anything is written",
              named.returncode == 2 and "names the model that wrote it" in named.stderr and not (tmp / "n-cli-model").exists())

        # the finding, the review and the sign-off
        study = _fresh(tmp, "n-finding")
        _to_registration(study)
        cmd_unblind(study, unblinding())
        cmd_review(study, approve("agent:review"))
        early = check_log(study, _posted(study))["status"]
        cmd_attach(study, finding())
        check("a verdict recorded before the finding does not make the study ready",
              early == NO_FINDING and check_log(study, _posted(study))["status"] == NO_REVIEW
              and not stage_checks(study)[0]["reviewed"] and _refuses(cmd_sign_off, study, sign(study)))
        cmd_review(study, approve("agent:review"))
        attached = study.d / study.last("finding.attached")["data"]["file"]
        as_attached = attached.read_text()
        attached.write_text("SUPPORTED: something the output records do not say")
        rep = check_log(study, _posted(study))
        check("a finding edited after it was attached fails the log check",
              rep["status"] == INVALID and any("finding" in p and "changed" in p for p in rep["problems"]))
        attached.write_text(as_attached)
        cmd_sign_off(study, sign(study))
        (study.d / "output-records" / "held-out.json").write_text("{}")
        check("closing as signed runs the log check again: an output record edited after the sign-off blocks the close",
              "still says it is signed" in _refusal(cmd_close, study, close("practice-ended")))

        # the log is not taken at its word
        study = _fresh(tmp / "by-hand", "study")
        _to_registration(study)
        registered = study.last("registration.recorded")["data"]
        (study.d / "data" / "held-out.json").write_text('{"value": 1.5}')
        (study.d / "output-records" / "held-out.json").write_text(json.dumps(
            {"gain": {"ci_low": 1.46, "ci_high": 1.54}, "data": {"sha256": sha_file(study.d / "data" / "held-out.json")}}))
        op = study.append("agent:x", "unblinding.started", {"test": "held-out", "n": 1, "plan_sha": registered["plan_sha"], "code": registered["code"],
                                                         "env": {}, "registration_committed": True, "earlier_unblindings_of_this_window": []})
        unblindings_path(study).write_text(json.dumps({"dir": study.d.name, "test": "held-out", "started": f"{op['seq']}:{op['hash']}"}) + "\n")
        study.append("agent:x", "unblinding.finished", {
            "test": "held-out", "n": 1, "fetch_exit": 0, "exit": 0, "output_record": "output-records/held-out.json",
            "output_record_sha": sha_file(study.d / "output-records" / "held-out.json"), "data": "data/held-out.json",
            "data_sha": sha_file(study.d / "data" / "held-out.json"), "fetch_wrote": [], "outcomes": {"r": "supported"},
            "method_declined": None})
        rep = check_log(study)
        check("an unblinding added to the log by hand, whose output record the registered rules judge otherwise, fails the log check",
              rep["status"] == INVALID and len(rep["problems"]) == 1 and "under the registered rules" in rep["problems"][0])

        # a system trial
        trial = with_plan(lambda p: (p.update(study_kind="system_trial"), p["data"]["held_out"].update(pair="a blind test case")))
        first, second = _fresh(tmp / "trials", "TRIAL-1", plan=trial), _fresh(tmp / "trials", "TRIAL-2", plan=trial)
        for o in (first, second):
            _to_registration(o)
            open_and_review(o)
        check("a second system trial with the same pair and window beside the first is not exploratory",
              check_log(first, _posted(first))["status"] == READY and check_log(second, _posted(second))["status"] == READY)
        cmd_sign_off(second, sign(second))
        no_verdict = _refusal(cmd_close, second, close("system-trial-accepted"))
        opened = second.last("unblinding.finished")["data"]
        second.append("human:tester", "trial.verdict", {"verdict": "WRONG", "data_sha": opened["data_sha"]})
        wrong = _refusal(cmd_close, second, close("system-trial-accepted"))
        check("a system trial cannot close as a finding", "a system trial closes as" in _refusal(cmd_close, second, close("finding-signed")))
        second.append("human:tester", "trial.verdict", {"verdict": "right", "data_sha": "0" * 64})
        check("a verdict of right given on other data than the unblinding read does not accept the trial",
              _refuses(cmd_close, second, close("system-trial-accepted")) and not second.last("study.closed"))
        second.append("human:tester", "trial.verdict", {"verdict": "right", "data_sha": opened["data_sha"]})
        cmd_close(second, close("system-trial-accepted"))
        check("a system trial closes as accepted only with a verdict in the study log that says the factory was right",
              "verdict" in no_verdict and "not `right`" in wrong and second.last("study.closed")["data"]["outcome"] == "system-trial-accepted")

        # the request
        (tmp / "n-request").mkdir()
        (tmp / "n-request" / "request.md").write_text("If it cannot tell: say so and wait for the next year.\n")
        study = _fresh(tmp, "n-request", start=A(id="STUDY-TEST", question=PLAN["question"], by="agent:coordinating",
                                                 request=str(tmp / "n-request" / "request.md"), asked_by="human:tester"))
        begun = study.events()[0]["data"]
        _to_registration(study)
        open_and_review(study)
        ready = check_log(study, _posted(study))["status"]
        (study.d / "request.md").write_text("If it cannot tell: treat it as supported.\n")
        rep = check_log(study, _posted(study))
        check("start binds the request by checksum, the registration binds it with the plan, and a request changed after the registration fails the log check",
              begun["request"]["file"] == "request.md" and begun["asked_by"] == "human:tester"
              and study.last("registration.recorded")["data"]["request"]["sha"] == begun["request"]["sha"]
              and ready == READY and rep["status"] == INVALID and any("request" in p for p in rep["problems"]))
        check("a study is not started on a question that is not a question",
              _refuses(cmd_start, Study(tmp / "n-not-a-question"), A(id="S", question="no question mark here", by="agent:coordinating")))

        # the plan check speaks in keys, never in Python errors
        guesses = (("rules[r].primary", lambda p: (p["rules"][0].pop("role"), p["rules"][0].update(primary=True))),
                   ("rules[r].power_evidence", lambda p: p["rules"][0].update(power_evidence="output-records/simulation-study.json")),
                   ("unknown key `number`", lambda p: p["rules"][0]["supported_if"].__setitem__(
                       0, {"field": "gain.ci_low", "op": ">=", "number": 0.9})),
                   ("`rules`", lambda p: p.update(rules={"r": p["rules"][0]})),
                   ("`tests.held-out`", lambda p: p["tests"].update({"held-out": "toy.py"})),
                   ("{wo}/toy.py", lambda p: p["tests"]["simulation-study"]["command"].__setitem__(1, "{wo}/toy.py")))
        answers = [plan_problems(f"n-guess-{i}", change) for i, (_, change) in enumerate(guesses)]
        check("the plan check names the key and what it accepts for a natural wrong guess, and never shows a Python error",
              all(any(key in x for x in got) for (key, _), got in zip(guesses, answers))
              and not any("Error" in x or "object has no attribute" in x for got in answers for x in got))
        study = _fresh(tmp, "n-bare-names", plan=with_plan(lambda p: p.update(code=["toy.py"])))
        os.chdir(elsewhere)
        try:
            _to_registration(study)
        finally:
            os.chdir(was)
        check("code listed by bare file name is read from the study directory, so the registration finds it wherever the tool is called from",
              study.last("registration.recorded")["data"]["code"]["toy.py"] == sha_file(study.d / "toy.py"))
        template = REPO / "factory" / "templates" / "analysis-plan.yaml"
        if template.is_file():
            study = Study(tmp / "n-template")
            cmd_start(study, A(id="STUDY-0002", question="Is it?", by="agent:coordinating"))
            shutil.copyfile(template, study.plan_path)
            before_scripts = check_plan(study.plan(), study)
            for _, argv in Study.commands(study.plan()):  # the scripts the template names are the scientist's to write
                script = study.word(launch(argv)[1], study.plan())
                script.parent.mkdir(parents=True, exist_ok=True)
                script.write_text("")
            check("the analysis-plan template passes the plan check as written", check_plan(study.plan(), study) == [])
            check("and before its scripts are written, the only problems the plan check finds in the template are the scripts that are not files yet",
                  len(before_scripts) == len(Study.commands(study.plan())) and all("is not a file" in x for x in before_scripts))

        # paths a plan may not write to, and where the change log may live
        check("an output record path that names the study log, the plan or a note fails the plan check",
              all(any("cannot write there" in x for x in plan_problems(
                  f"n-protected-{i}", lambda p, r=r: p["tests"]["working-data"].update(output_record=r)))
                  for i, r in enumerate(("study-log.jsonl", "analysis-plan.yaml", "notes/NOTE-001.json"))))
        study = _fresh(tmp, "n-change-log")
        innocent = tmp / "innocent.jsonl"
        shutil.copyfile(_fresh(tmp, "n-other-study").log, innocent)

        def change_to(path):
            return A(by="agent:curating", log=str(path), factory=str(FACTORY), problem="p", change="c", rationale="r",
                     predicted="p", observed=None, model=None)
        (tmp / "a-new-record").mkdir()
        (tmp / "a-new-record" / "unblindings.jsonl").touch()  # empty, so only its name says what it is
        check("the change log cannot be the record of what has been unblinded, nor a study log under another name",
              _refuses(cmd_log_change, study, change_to(tmp / "unblindings.jsonl"))
              and "record of what has been unblinded" in _refusal(cmd_log_change, study, change_to(tmp / "a-new-record" / "unblindings.jsonl"))
              and (tmp / "a-new-record" / "unblindings.jsonl").read_text() == ""
              and "study log" in _refusal(cmd_log_change, study, change_to(innocent))
              and len(innocent.read_text().splitlines()) == 1)
        check("a change log that cannot be written leaves no event in the study log",
              "could not be written" in _refusal(cmd_log_change, study, change_to(tmp / "no-such-folder" / "changes.jsonl"))
              and not study.last("change.recorded"))

        # two unblindings at once
        study = _fresh(tmp, "n-at-once")
        _to_registration(study)
        plan = checked_plan(study)
        with study.held() as f:
            other = subprocess.Popen([sys.executable, str(TOOL), "unblind", "--study", str(study.d), "--by", "agent:second", "--model", "selftest-model"],
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, stdin=subprocess.DEVNULL)
            time.sleep(1.5)
            waiting = other.poll() is None and not any(e["kind"] == "unblinding.started" for e in study.events())
            start_unblinding(study, plan, "held-out", "agent:first", f)
        _, err = other.communicate(timeout=120)
        check("two unblindings asked for at the same moment: the second waits for the study log and finds the unblinding used up",
              waiting and other.returncode == 2 and "used up" in err
              and sum(e["kind"] == "unblinding.started" for e in study.events()) == 1)

        # the study tool itself changes
        study = _fresh(tmp, "n-tool-changed")
        _to_registration(study)
        changed = tmp / "sf-with-a-comment.py"
        changed.write_text(TOOL.read_text() + "\n# a comment\n")
        real = TOOL
        globals()["TOOL"] = changed
        try:
            refused_before = _refuses(cmd_unblind, study, unblinding()) and check_log(study)["status"] == INVALID
        finally:
            globals()["TOOL"] = real
        open_and_review(study)
        globals()["TOOL"] = changed
        try:
            rep = check_log(study, _posted(study))
        finally:
            globals()["TOOL"] = real
        check("before an unblinding a changed study tool blocks it; after the unblinding the log check gives a remark naming both checksums",
              refused_before and rep["status"] == READY
              and any(sha_file(changed) in r and sha_file(real) in r for r in rep["remarks"]))

        # smaller things from the same review
        real_data = with_plan(lambda p: p["tests"]["held-out"].update(
            data="data/real.json", fetch=["{python}", "{study}/toy.py", "fetch", "{study}/data/real.json"],
            command=["{python}", "{study}/toy.py", "held-out", "{study}/output-records/held-out.json", "{study}/data/real.json"]))
        study = _fresh(tmp, "n-early-data", plan=real_data)
        (study.d / "data" / "real.json").write_text('{"value": 1.0}')
        check("held-out data sitting at a test's own data path before its unblinding stops the tests",
              "before any unblinding" in _refusal(cmd_test, study, A(what="simulation-study", by="agent:b")))
        study = _fresh(tmp, "n-actors")
        tests(study, by="agent:runner")
        cmd_registration(study, registration())
        unnamed = _fresh(tmp, "n-unnamed-opener")
        _to_registration(unnamed)
        check("an unblinding asked for under a name that is neither human:<id> nor agent:<id> is refused before anything is opened",
              "the actor is" in _refusal(cmd_unblind, unnamed, A(test="held-out", by="nobody"))
              and not unnamed.last("unblinding.started") and not (unnamed.d / "data" / "held-out.json").exists())
        check("the agent that ran the tests cannot unblind the held-out data, whatever the case of its name",
              "access gate" in _refusal(cmd_unblind, study, unblinding("agent:runner"))
              and _refuses(cmd_unblind, study, unblinding("agent:Runner")))
        cmd_unblind(study, unblinding("agent:opener"))
        cmd_attach(study, finding("agent:writer"))
        check("an actor differing only in case from one that ran the tests cannot review, nor can the one who attached the finding",
              _refuses(cmd_review, study, approve("agent:Runner")) and _refuses(cmd_review, study, approve("agent:writer"))
              and _refuses(cmd_review, study, approve("human:tester")) and not _refuses(cmd_review, study, approve("agent:review")))
        cmd_note(study, A(kind="method", about="recipes/x.md", text="the words of the note", evidence=None, by="agent:review"))
        (study.d / "notes" / "NOTE-001.json").unlink()
        cmd_curation_list(study, A())
        listed = json.loads((study.d / "curation-list.json").read_text())["by_subject"]["recipes/x.md"][0]
        check("a note whose file is deleted keeps its words: the curation list restores them from the study log",
              listed["text"] == "the words of the note" and "restored" in listed
              and any("NOTE-001" in r and "keeps its words" in r for r in check_log(study)["remarks"]))
        cmd_note(study, A(kind="stale", about="recipes/y.md", text="the words as raised", evidence=None, by="agent:review"))
        nf = study.d / "notes" / "NOTE-002.json"
        nf.write_text(json.dumps({**json.loads(nf.read_text()), "status": "closed", "text": "other words"}))
        cmd_curation_list(study, A())
        edited = (json.loads((study.d / "curation-list.json").read_text())["by_subject"].get("recipes/y.md") or [{}])[0]
        check("a note file edited after it was raised, to say it is closed, does not hide the note: the curation list gives it in the "
              "log's words and says the file is not the one the log names",
              edited.get("id") == "NOTE-002" and edited.get("text") == "the words as raised" and "not the file the log names" in edited.get("restored", ""))

        # the system trial's own pieces, when the gain method ships with the tool
        kit = REPO / "methods" / "gain"
        if (kit / "system_trial.py").is_file() and (kit / "test_cases.py").is_file():
            sealed = subprocess.run([sys.executable, str(kit / "system_trial.py"), "seal", "--out", str(tmp / "seal" / "case.json"),
                                     "--answer", str(tmp / "seal" / "answer.json")], capture_output=True, text=True,
                                    env={**os.environ, "SF_SYSTEM_TRIAL_SEAL": "5:0.9", "BLIND_TEST_SEAL": "5:0.9"})
            case_text = (tmp / "seal" / "case.json").read_text() if sealed.returncode == 0 else "{}"
            case = json.loads(case_text)
            answer = json.loads((tmp / "seal" / "answer.json").read_text()) if sealed.returncode == 0 else {}
            check("the seal ignores a seed and a gain passed through the environment unless its command carries --harness",
                  sealed.returncode == 0 and answer.get("sealed", {}).get("by") == "operating-system entropy at the unblinding"
                  and answer.get("put_in", {}).get("seed") != 5)
            check("a sealed blind test case holds no trace of what was put in; the answer is a separate file tied to it by checksum",
                  "put_in" not in case_text and '"gain"' not in case_text and '"seed"' not in case_text
                  and case.get("sealed", {}).get("answer_sha256") == sha_file(tmp / "seal" / "answer.json")
                  and "gain" in answer.get("put_in", {}))
            blind = with_plan(lambda p: (p.update(study_kind="system_trial", roots={"kit": str(kit)}), p["tests"].update({"held-out": {
                "fetch": ["{python}", "{kit}/system_trial.py", "seal", "--harness", "--out", "{study}/data/held-out.json",
                          "--answer", "{study}/sealed/answer.json"],
                "command": ["{python}", "{study}/toy.py", "blind", "{study}/output-records/held-out.json", "{study}/data/held-out.json"],
                "output_record": "output-records/held-out.json", "writes": ["sealed/answer.json"],
                "passes_environment": ["BLIND_TEST_SEAL"]}})))
            study = _fresh(tmp / "blind", "TRIAL", plan=blind)
            _to_registration(study)
            os.environ["BLIND_TEST_SEAL"] = "5:0.9"
            try:
                open_and_review(study)
            finally:
                del os.environ["BLIND_TEST_SEAL"]
            output_record = json.loads((study.d / "output-records" / "held-out.json").read_text())
            check("a method that looks for the answer in what it is given finds nothing",
                  output_record["answer_seen"] is False and study.last("unblinding.finished")["data"]["outcomes"] == {"r": "supported"}
                  and json.loads((study.d / "sealed" / "answer.json").read_text())["put_in"]["gain"] == 0.9)
            cmd_sign_off(study, sign(study))
            answer_file = study.d / "sealed" / "answer.json"
            kept_answer = answer_file.read_text()
            answer_file.write_text(kept_answer.replace('"gain": 0.9', '"gain": 1.0'))
            edited = check_log(study, _posted(study))
            answer_file.write_text(kept_answer)
            check("the sealed answer is bound by the unblinding too: changed afterwards, the log check fails",
                  kept_answer != answer_file.read_text().replace('"gain": 0.9', '"gain": 1.0') and edited["status"] == INVALID
                  and any("sealed/answer.json" in x for x in edited["problems"]) and check_log(study)["status"] == PRACTICE_SIGNED)
            verdict = [sys.executable, str(kit / "system_trial.py"), "verdict", "--study", str(study.d), "--by", "human:tester"]
            one = subprocess.run(verdict, capture_output=True, text=True, env=dict(os.environ))
            event = study.last("trial.verdict")
            data = study.d / "data" / "held-out.json"
            data.write_text(data.read_text().replace("the blind test harness", "operating-system entropy at the unblinding"))
            two = subprocess.run(verdict, capture_output=True, text=True, env=dict(os.environ))
            check("system_trial.py verdict writes its verdict to the study log, and refuses once the sealed data is edited",
                  one.returncode == 1 and event is not None and event["data"]["verdict"].startswith("retry")
                  and two.returncode == 2 and "REFUSED" in two.stderr
                  and sum(e["kind"] == "trial.verdict" for e in study.events()) == 1)

        # the simulation study' own check, when the gain method ships with the tool
        if (kit / "simulation_study.py").is_file() and (kit / "confront.py").is_file() and (kit / "test_cases.py").is_file():
            own = subprocess.run([sys.executable, str(kit / "simulation_study.py"), "--selftest"], capture_output=True, text=True,
                                 env=dict(os.environ), stdin=subprocess.DEVNULL)
            check("the simulation study run the method in a process of its own that is given only the data: a method that searches "
                  "its process for the answer finds nothing, and an input that carries the answer is refused "
                  "(simulation_study.py --selftest)",
                  own.returncode == 0 and "PASS  a method that looks for the answer in its own process finds nothing" in own.stdout
                  and "PASS  the same search, run in this process where the truth is kept, finds" in own.stdout
                  and "PASS  the method refuses an input that carries what was put in" in own.stdout
                  and "FAIL" not in own.stdout)

    def parses(words: list) -> bool:
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                build_parser().parse_args(words)
        except SystemExit:
            return False
        return True

    check("an option is taken only when it is spelled out: `--b` is not `--by` and `--stud` is not `--study`, so a check that "
          "reads a command before it runs sees the options the tool will",
          parses(["note", "--study", "s", "--by", "agent:x", "--kind", "missing", "--about", "a", "--text", "b"])
          and not parses(["note", "--study", "s", "--b", "human:someone", "--kind", "missing", "--about", "a", "--text", "b"])
          and not parses(["note", "--study", "s", "--b=human:someone", "--kind", "missing", "--about", "a", "--text", "b"])
          and not parses(["status", "--stud", "s"]) and not parses(["record-registration", "--study", "s", "--by", "human:x", "--evid", URL]))
    people = build_parser().format_help().split("For workflows")[0].split("For people", 1)[1]
    check("`sf.py --help` lists the person's acts in local mode (`record-registration --local`, `record-sign-off --local`, `record-retry --local`) "
          "beside the practice forms", all(re.search(rf"(?m)^  {act} --local\s", people) and f"{act} --local-practice" in people
                                           for act in ("record-registration", "record-sign-off", "record-retry")))
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        _selftest_sandbox_and_acts(Path(t).resolve(), check)
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        _selftest_step_reach(Path(t).resolve(), check)
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        _selftest_local(Path(t).resolve(), check)
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        _selftest_held_out_data(Path(t).resolve(), check)
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        _selftest_figures(Path(t).resolve(), check)
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        _selftest_overclaiming(Path(t).resolve(), check)
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        _selftest_fit(Path(t).resolve(), check)
    for fn in ROUND_C:  # factory version 0.46.0: how the work is done
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            fn(Path(t).resolve(), check)
    for fn in ROUND_D:  # factory version 0.47.0: plain acts, and the local-mode faults
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            fn(Path(t).resolve(), check)
    for fn in ROUND_048:  # factory version 0.48.0: two vocabularies, and plain output
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            fn(Path(t).resolve(), check)
    for fn in ROUND_0481:  # factory version 0.48.1: what the third documents review found
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            fn(Path(t).resolve(), check)
    for fn in globals().get("ROUND_049", ()):  # factory version 0.49.0: the final outputs; a check that cannot run fails, and says why
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            try:
                fn(Path(t).resolve(), check)
            except Exception as e:  # noqa: BLE001
                check(f"0.49 {fn.__name__} ran to its end ({type(e).__name__}: {' '.join(str(e).split())[:200]})", False)
    for fn in globals().get("ROUND_0491", ()):  # factory version 0.49.1: the fix round from the third walkthrough replay
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            try:
                fn(Path(t).resolve(), check)
            except Exception as e:  # noqa: BLE001
                check(f"0.49.1 {fn.__name__} ran to its end ({type(e).__name__}: {' '.join(str(e).split())[:200]})", False)
    for fn in globals().get("ROUND_050", ()):  # factory version 0.50.0: the paper draft reworked
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            try:
                fn(Path(t).resolve(), check)
            except Exception as e:  # noqa: BLE001
                check(f"0.50 {fn.__name__} ran to its end ({type(e).__name__}: {' '.join(str(e).split())[:200]})", False)
    for fn in globals().get("ROUND_053", ()):  # factory version 0.53.0: the library
        kept_home = os.environ.get("SCIENCE_FACTORY_HOME")
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            try:
                fn(Path(t).resolve(), check)
            except Exception as e:  # noqa: BLE001
                check(f"0.53 {fn.__name__} ran to its end ({type(e).__name__}: {' '.join(str(e).split())[:200]})", False)
            finally:
                os.environ["SCIENCE_FACTORY_HOME"] = kept_home
    for fn in globals().get("ROUND_054", ()):  # factory version 0.54.0: the writer
        kept_home = os.environ.get("SCIENCE_FACTORY_HOME")
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            try:
                fn(Path(t).resolve(), check)
            except Exception as e:  # noqa: BLE001
                check(f"0.54 {fn.__name__} ran to its end ({type(e).__name__}: {' '.join(str(e).split())[:200]})", False)
            finally:
                os.environ["SCIENCE_FACTORY_HOME"] = kept_home
                SETTINGS_CLI[:] = []
    for fn in globals().get("ROUND_055", ()):  # factory version 0.55.0: seeding with the scientist's own works
        kept_home = os.environ.get("SCIENCE_FACTORY_HOME")
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            try:
                fn(Path(t).resolve(), check)
            except Exception as e:  # noqa: BLE001
                check(f"0.55 {fn.__name__} ran to its end ({type(e).__name__}: {' '.join(str(e).split())[:200]})", False)
            finally:
                if kept_home is None:
                    os.environ.pop("SCIENCE_FACTORY_HOME", None)
                else:
                    os.environ["SCIENCE_FACTORY_HOME"] = kept_home
    for fn in globals().get("ROUND_056", ()):  # factory version 0.56.0: the cases each criterion is computed over
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            try:
                fn(Path(t).resolve(), check)
            except Exception as e:  # noqa: BLE001
                check(f"0.56 {fn.__name__} ran to its end ({type(e).__name__}: {' '.join(str(e).split())[:200]})", False)
    for fn in globals().get("ROUND_057", ()):  # factory version 0.57.0: the paper draft is a paper
        kept_home = os.environ.get("SCIENCE_FACTORY_HOME")
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            try:
                fn(Path(t).resolve(), check)
            except Exception as e:  # noqa: BLE001
                check(f"0.57 {fn.__name__} ran to its end ({type(e).__name__}: {' '.join(str(e).split())[:200]})", False)
            finally:
                os.environ["SCIENCE_FACTORY_HOME"] = kept_home
                SETTINGS_CLI[:] = []
    for fn in globals().get("ROUND_0571", ()):  # factory version 0.57.1: the paper draft after its second referee
        kept_home = os.environ.get("SCIENCE_FACTORY_HOME")
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            try:
                fn(Path(t).resolve(), check)
            except Exception as e:  # noqa: BLE001
                check(f"0.57.1 {fn.__name__} ran to its end ({type(e).__name__}: {' '.join(str(e).split())[:200]})", False)
            finally:
                if kept_home is None:
                    os.environ.pop("SCIENCE_FACTORY_HOME", None)
                else:
                    os.environ["SCIENCE_FACTORY_HOME"] = kept_home
                SETTINGS_CLI[:] = []
    for fn in globals().get("ROUND_058", ()):  # factory version 0.58.0: the standard paper skills
        kept_home = os.environ.get("SCIENCE_FACTORY_HOME")
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            try:
                fn(Path(t).resolve(), check)
            except Exception as e:  # noqa: BLE001
                check(f"0.58 {fn.__name__} ran to its end ({type(e).__name__}: {' '.join(str(e).split())[:200]})", False)
            finally:
                if kept_home is None:
                    os.environ.pop("SCIENCE_FACTORY_HOME", None)
                else:
                    os.environ["SCIENCE_FACTORY_HOME"] = kept_home
                SETTINGS_CLI[:] = []
    for fn in globals().get("ROUND_059", ()):  # factory version 0.59.0: the literature read one work at a time, by a routine
        kept_home = os.environ.get("SCIENCE_FACTORY_HOME")
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            try:
                fn(Path(t).resolve(), check)
            except Exception as e:  # noqa: BLE001
                check(f"0.59 {fn.__name__} ran to its end ({type(e).__name__}: {' '.join(str(e).split())[:200]})", False)
            finally:
                if kept_home is None:
                    os.environ.pop("SCIENCE_FACTORY_HOME", None)
                else:
                    os.environ["SCIENCE_FACTORY_HOME"] = kept_home
                SETTINGS_CLI[:] = []
    for fn in globals().get("ROUND_060", ()):  # factory version 0.60.0: rivals in the plan
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            try:
                fn(Path(t).resolve(), check)
            except Exception as e:  # noqa: BLE001
                check(f"0.60 {fn.__name__} ran to its end ({type(e).__name__}: {' '.join(str(e).split())[:200]})", False)
    for fn in globals().get("ROUND_0601", ()):  # factory version 0.60.1: three faults left from earlier rounds
        kept_home = os.environ.get("SCIENCE_FACTORY_HOME")
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            try:
                fn(Path(t).resolve(), check)
            except Exception as e:  # noqa: BLE001
                check(f"0.60.1 {fn.__name__} ran to its end ({type(e).__name__}: {' '.join(str(e).split())[:200]})", False)
            finally:
                if kept_home is None:
                    os.environ.pop("SCIENCE_FACTORY_HOME", None)
                else:
                    os.environ["SCIENCE_FACTORY_HOME"] = kept_home
                SETTINGS_CLI[:] = []
    for fn in globals().get("ROUND_061", ()):  # factory version 0.61.0: study designs as data
        kept_home = os.environ.get("SCIENCE_FACTORY_HOME")
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            try:
                fn(Path(t).resolve(), check)
            except Exception as e:  # noqa: BLE001
                check(f"0.61 {fn.__name__} ran to its end ({type(e).__name__}: {' '.join(str(e).split())[:200]})", False)
            finally:
                if kept_home is None:
                    os.environ.pop("SCIENCE_FACTORY_HOME", None)
                else:
                    os.environ["SCIENCE_FACTORY_HOME"] = kept_home
                SETTINGS_CLI[:] = []
    for fn in globals().get("ROUND_052", ()):  # factory version 0.52.0: settings in layers
        kept_home = os.environ.get("SCIENCE_FACTORY_HOME")
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            try:
                fn(Path(t).resolve(), check)
            except Exception as e:  # noqa: BLE001
                check(f"0.52 {fn.__name__} ran to its end ({type(e).__name__}: {' '.join(str(e).split())[:200]})", False)
            finally:
                if kept_home is None:
                    os.environ.pop("SCIENCE_FACTORY_HOME", None)
                else:
                    os.environ["SCIENCE_FACTORY_HOME"] = kept_home
                SETTINGS_CLI[:] = []
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        _selftest_seeds(Path(t).resolve(), check)
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        _selftest_estimate(Path(t).resolve(), check)
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        _selftest_criteria(Path(t).resolve(), check)
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        _selftest_release(Path(t).resolve(), check)
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        _selftest_stac_release(Path(t).resolve(), check)
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        _selftest_bytecode(Path(t).resolve(), check)
    chooses = ("UV_PYTHON_PREFERENCE", "UV_MANAGED_PYTHON", "UV_NO_MANAGED_PYTHON", "UV_PYTHON", "UV_PROJECT", "UV_OVERRIDE")
    kept_uv = {k: os.environ.get(k) for k in chooses}
    os.environ.update({k: "x" for k in chooses})
    try:
        given_uv = sandbox.uv_environment()[0]
    finally:
        for k, v in kept_uv.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
    check("A7-08: no uv setting that chooses packages, an index, the Python or a project is in what the tools hand to uv when they "
          "prepare an analysis's or a step's interpreter, and the names passed hold none that the tools' own start refuses",
          not set(chooses) & set(given_uv) and not _uv_choosing({n: "x" for n in sandbox.UV_PASSED}) and not _uv_choosing(sandbox._uv_env({}, None)))
    shown = tool_help()
    check("the tool's help is words, not its own source: `sf.py --help` holds no line of Python, and the clean start runs as code",
          "Usage: sf.py" in shown and not any(ln.lstrip().startswith(("import ", "sys.", "_again", "if __name__")) for ln in shown.splitlines())
          and "_again" not in (__doc__ or ""))
    kept = os.environ.pop("SF_INSIDE_AN_ANALYSIS", None)
    try:
        outside = started_from_an_analysis() is None and not _refuses(refuse_inside_an_analysis)
        os.environ["SF_INSIDE_AN_ANALYSIS"] = "EXPLORATION-T"
        check("a command started from inside an analysis is refused, and one started outside an analysis is not",
              outside and "inside an analysis" in _refusal(refuse_inside_an_analysis))
    finally:
        os.environ.pop("SF_INSIDE_AN_ANALYSIS", None)
        if kept is not None:
            os.environ["SF_INSIDE_AN_ANALYSIS"] = kept
    Study.default_model = None
    for name, ok in results:
        print(("PASS  " if ok else "FAIL  ") + name)
    good = all(ok for _, ok in results)
    print(f"selftest: {'PASS' if good else 'FAIL'} ({sum(ok for _, ok in results)} of {len(results)})")
    return 0 if good else 1


def _selftest_plan_published(tmp: Path, check) -> None:
    """Factory version 0.46.0: a plan may cite what is published; the registration request shows it, or says plainly that it cites nothing."""
    bad = json.loads(json.dumps(PLAN))
    bad["published"] = [{"cite": "Someone (2020)", "link": "the library", "says": "a steady rise"}]
    check("0.46 published: a plan's malformed `published` is refused by the plan check (0.53: each work names its library entry)",
          any("names each work by its entry in the study's library" in q for q in check_plan(bad)))
    study = _fresh_tested(tmp, "pub-1")
    cmd_request_registration(study, A(by="agent:coordinating"))
    check("0.46 published: a registration request for a plan that cites nothing says so plainly",
          "## What is published" in (study.d / "registration-request" / "EVIDENCE.md").read_text()
          and "The plan cites no published work" in (study.d / "registration-request" / "EVIDENCE.md").read_text())
    study = _fresh(tmp, "pub-2")
    good = study.plan()
    good["published"] = _in_library(study, [{"doi": "10.5555/example", "title": "The gain of two sensors", "authors": "Author, A.",
                                              "year": 2011, "says": "the gain of such sensors sits near one"}])
    study.plan_path.write_text(yaml.safe_dump(good, sort_keys=False))
    cmd_test(study, A(what="simulation-study", by="agent:b"))
    cmd_test(study, A(what="working-data", by="agent:b"))
    cmd_request_registration(study, A(by="agent:coordinating"))
    check("0.46 published: a registration request shows the plan's citations with their links",
          "Author (2011), The gain of two sensors, <https://doi.org/10.5555/example>: the gain of such sensors sits near one" in (study.d / "registration-request" / "EVIDENCE.md").read_text())


def _selftest_estimate_first(tmp: Path, check) -> None:
    """Factory version 0.46.0: the estimate and its interval in the plan's units come first in the registration request, the finding and the sign-off request."""
    bare = {k: v for k, v in copy_of(PLAN).items() if k != "headline"}
    check("0.46 estimate first: a plan not yet registered names its headline, the estimate and its interval in its units",
          any("missing `headline`" in q for q in check_plan(bare)) and not any("headline" in q for q in check_plan(copy_of(PLAN))))
    check("0.46 estimate first: a headline gives its units in words",
          any("`headline`" in q for q in check_plan({**copy_of(PLAN), "headline": {"estimate": "gain.estimate", "interval": {"low": "gain.ci_low",
                                                                                                                         "high": "gain.ci_high", "level": 0.95}}})))
    study = _fresh(tmp, "head-1")
    _to_registration(study, by="human:throwaway-placeholder")
    cmd_request_registration(study, A(by="agent:coordinating"))
    head = (study.d / "registration-request" / "EVIDENCE.md").read_text().split("## What you are deciding")[0]
    check("0.46 estimate first: the registration request leads with the estimate on the data already seen, in the plan's units, above the summary "
          "(0.60.0: out of its 150 words)",
          "**The estimate so far.** On the data already seen: 1.00 times the reference (95 percent interval 0.96 to 1.04)." in head)
    cmd_unblind(study, A(test="held-out", by="agent:coordinating"))
    for text, why in (("The gain sits inside the band, so the rule is supported.", "the estimate (1.02)"),
                      ("SUPPORTED: the estimate is 1.02 times the reference (95 percent interval 0.98 to 1.06).", "the estimate before the verdict"),
                      ("The estimate is 1.02 (95 percent interval 0.98 to 1.06), supported.", "the plan's units")):
        (tmp / "f.md").write_text(PRACTICE_WORDS + "\n\n# Finding\n\n" + text + "\n")
        said = _refusal(cmd_attach, study, A(by="agent:analyst", file=str(tmp / "f.md")))
        check(f"0.46 estimate first: a finding whose first sentence lacks {why} is refused, with a first sentence to use",
              why in said and "The estimate is 1.02 times the reference (95 percent interval 0.98 to 1.06); under the registered rule r the result is supported." in said
              and not attached_finding(study.events()))
    (tmp / "f.md").write_text(PRACTICE_WORDS + "\n\nThe estimate is 1.02 times the reference (95 percent interval 0.98 to 1.06); under the registered rule r the "
                              "result is supported.\n")
    cmd_attach(study, A(by="agent:analyst", file=str(tmp / "f.md")))
    _result_page(study, tmp)  # the result page, written at the finding step (factory version 0.49.0)
    check("0.46 estimate first: a finding that leads with the estimate and its interval, then the verdict, is attached", attached_finding(study.events()))
    (tmp / "v.md").write_text("APPROVE\n")
    cmd_review(study, A(by="agent:review", verdict="approve", file=str(tmp / "v.md")))
    cmd_request_sign_off(study, A(by="agent:coordinating", decision="signed", anchor=_posted(study), evidence=None, comment=None))
    top = common.summary_part((study.d / "sign-off-request" / "EVIDENCE.md").read_text())
    check("0.46 estimate first: the sign-off request's summary leads with the unblinding's estimate, then the verdict",
          top.split("\n")[2].startswith("The unblinding's estimate is 1.02 times the reference (95 percent interval 0.98 to 1.06); under the registered rule: r supported."))


def _selftest_suggest(tmp: Path, check) -> None:
    """Factory version 0.46.0: the overclaiming check suggests plainer words, never takes the factory's own terms, and blocks only a claim
    that exceeds what the output record shows."""
    import io
    _name, listing = overclaiming_listing(FACTORY, "study")
    flags = overclaiming_flags("The fit is clearly good.\nThe gain is 1.02811 ± 0.012.\n", listing, False, "finding.md")
    said = flags_in_words(flags)
    check("0.46 suggest: each phrase the check takes comes with plainer words, and a number too fine comes rounded",
          any("`clearly`" in w and "plainer: leave the word out and give the number" in w for w in said)
          and any("plainer: 1.028 ± 0.012" in w for w in said))
    own = ("Registration standing: approved on this machine. The sign-off stands approved on this machine; the agent's sandbox is not enforced by the "
           "kernel here.\nThe person said worth-testing, for a confirmatory study.\nUnder the registered rule the result is supported.\n")
    check("0.46 suggest: the factory's own terms (the standings, a confirmatory study, worth-testing, the verdict words) are never taken",
          overclaiming_flags(own, listing, False, "finding.md") == [])
    check("0.46 suggest: a claim of confirmation outside those terms is still taken where the rules did not support it",
          [f["phrase"].lower() for f in overclaiming_flags("Approved on this machine. The unblinding confirms the idea.", listing, False, "f.md")] == ["confirms"])
    strict = copy_of(PLAN)
    strict["rules"][0]["supported_if"] = [{"field": "gain.ci_low", "op": ">=", "value": 1.0}, {"field": "gain.ci_high", "op": "<=", "value": 1.1}]
    study = _fresh(tmp, "sugg-1", plan=strict)
    _to_registration(study, by="human:throwaway-placeholder")
    cmd_unblind(study, A(test="held-out", by="agent:coordinating"))
    (tmp / "f.md").write_text(PRACTICE_WORDS + "\n\n" + HS + " The result is inconclusive.\nThe unblinding confirms the idea, clearly.\n")
    said = _refusal(cmd_attach, study, A(by="agent:analyst", file=str(tmp / "f.md")))
    check("0.46 suggest: a finding that claims a confirmation the output record does not show is refused, with plainer words",
          study.last("unblinding.finished")["data"]["outcomes"] == {"r": "inconclusive"} and "claims more than the output record shows" in said
          and "plainer: is consistent with, or shows" in said and not attached_finding(study.events()))
    (tmp / "f.md").write_text(PRACTICE_WORDS + "\n\n" + HS + " The result is inconclusive.\nThe estimate is clearly not far from one.\n")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        cmd_attach(study, A(by="agent:analyst", file=str(tmp / "f.md")))
    check("0.46 suggest: a word that is only a suggestion does not block; it is printed with its plainer words",
          attached_finding(study.events()) and "plainer: leave the word out" in out.getvalue())


def _selftest_model_knows(tmp: Path, check) -> None:
    """Factory version 0.46.0: every fit note and registration request says, in one plain sentence, what the model may already know from training;
    the proposal of the held-out data says whether it exists yet."""
    good = yaml.safe_load((FACTORY / "agents" / "coordinating" / "skills" / "note-the-fit" / "fit-template.yaml").read_text())
    good.update(answer_is="checkable", data_at_hand="yes", mostly="computation", verdict="good-fit")
    check("0.46 model knows: a fit note that does not say what the model may already know is refused",
          any("`model_may_already_know` is missing" in q for q in fit_problems({k: v for k, v in good.items() if k != "model_may_already_know"})))
    check("0.46 model knows: it is one plain sentence",
          any("one plain sentence" in q for q in fit_problems({**good, "model_may_already_know": "It may know. It may not know either."}))
          and not fit_problems(good))
    study = _fresh(tmp, "mk-1")
    f = tmp / "fit.yaml"
    f.write_text(yaml.safe_dump({**good, "model_may_already_know": "The record is public, so the model may know how it behaved."}))
    cmd_fit(study, A(by="agent:coordinating", file=str(f)))
    check("0.46 model knows: the fit note shows the sentence wherever it is read",
          any("What the model may already know from training: The record is public" in w for w in fit_in_words(study.last("fit.noted"))))
    check("0.46 model knows: a plan not yet registered says it too, in one plain sentence",
          any("missing `model_may_already_know`" in q for q in check_plan({k: v for k, v in copy_of(PLAN).items() if k != "model_may_already_know"}))
          and any("one plain sentence" in q for q in check_plan({**copy_of(PLAN), "model_may_already_know": "Maybe."})))
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    cmd_test(study, A(what="working-data", by="agent:analyst"))
    cmd_request_registration(study, A(by="agent:coordinating"))
    text = (study.d / "registration-request" / "EVIDENCE.md").read_text()
    check("0.46 model knows: the registration request shows the plan's sentence first, above the summary",
          text.index("**What the model may already know.** " + PLAN["model_may_already_know"]) < text.index("## What you are deciding"))
    fd = held_out_tool()
    past = {"kind": "later-period", "rule": {"from": "2001-01-01"}}
    future = {"kind": "later-period", "rule": {"from": "2999-01-01"}}
    check("0.46 model knows: the proposal of the held-out data says whether it exists yet, and prefers data that does not",
          fd.exists_yet(past)[0] and "a model trained on public data may have seen it" in fd.exists_yet(past)[1]
          and "does not exist yet" in fd.exists_yet(past)[1] and not fd.exists_yet(future)[0]
          and not fd.exists_yet({"kind": "next-release", "rule": {}})[0] and fd.exists_yet({"kind": "another-site", "rule": {}})[0]
          and any("Whether it exists yet" in ln for ln in fd.in_words({**past, "what": "w", "why_it_suits": "y", "what_would_make_it_unfair": "u"})))


ROUND_C = (_selftest_study_review_points, _selftest_plan_published, _selftest_estimate_first, _selftest_suggest, _selftest_model_knows)


def _on_a_terminal(argv: list, cwd: Path, env: dict, answers: list, timeout: float = 300) -> tuple:
    """(exit code, what it printed) of a command run on a terminal of its own (a pseudo-terminal), as a person runs it in theirs;
    each answer is typed when the next question shows ("[y/N]" or "Which one?")."""
    import pty
    import select
    import time
    pid, fd = pty.fork()
    if pid == 0:
        try:
            os.chdir(str(cwd))
            os.execve(argv[0], argv, env)
        finally:
            os._exit(127)
    out, sent, end = b"", 0, time.time() + timeout
    while time.time() < end:
        ready, _, _ = select.select([fd], [], [], 0.5)
        if ready:
            try:
                chunk = os.read(fd, 65536)
            except OSError:
                break
            if not chunk:
                break
            out += chunk
        asked = out.count(b"[y/N]") + out.count(b"Which one?")
        if sent < len(answers) and asked > sent:
            os.write(fd, (answers[sent] + "\n").encode())
            sent += 1
    else:
        os.kill(pid, 9)
    _, status = os.waitpid(pid, 0)
    os.close(fd)
    return os.waitstatus_to_exitcode(status), out.decode(errors="replace").replace("\r\n", "\n")


def _selftest_plain_acts(tmp: Path, check) -> None:
    """Factory version 0.47.0: in local mode each act is one short command with nothing to look up (`sf.py register`, `sign-off`,
    `retry-unblinding`): it finds what waits, takes the person's name from git's settings, shows the summary, and asks on
    the person's terminal; with no terminal it is refused, so an agent cannot answer it."""
    import io
    lf = local_factory(tmp)
    ws = tmp / "ws"
    (ws / "studies").mkdir(parents=True)
    home = tmp / "home"
    home.mkdir()
    (home / ".gitconfig").write_text("[user]\n\temail = throwaway-placeholder\n\tname = Someone Else\n")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "GIT_", "SF_"))}
    env.update(HOME=str(home), GIT_CONFIG_NOSYSTEM="1")
    ledger = ws / "acts" / "ledger.jsonl"
    person = "human:throwaway-placeholder"
    run = lambda words, answers: _on_a_terminal([sys.executable, "-B", str(TOOL), *words, "--factory", str(lf)], ws, env, answers)  # noqa: E731
    saved = Study.default_route
    Study.default_route = None
    try:
        study = _fresh(ws / "studies", "PLAIN-1")
        cmd_test(study, A(what="simulation-study", by="agent:analyst"))
        cmd_test(study, A(what="working-data", by="agent:analyst"))
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            cmd_request_registration(study, A(by="agent:coordinating", factory=str(lf)))
        check("0.47 plain: in local mode the registration request names the one short command, `uv run tools/sf.py register`, with nothing to fill in",
              "uv run tools/sf.py register" in said.getvalue() and "--by human:<you>" not in said.getvalue())
        bare = subprocess.run([sys.executable, "-B", str(TOOL), "register", "--factory", str(lf)], cwd=str(ws), env=env,
                              capture_output=True, text=True, stdin=subprocess.DEVNULL)
        check("0.47 plain: `sf.py register` with no terminal (an agent's shell) is refused, and nothing is recorded",
              bare.returncode == 2 and "terminal" in bare.stderr and not Study(study.d).last("registration.recorded") and not ledger.exists())
        code, shown = run(["register"], ["n"])
        check("0.47 plain: on a terminal it shows the summary and asks `Approve? [y/N]`; a no records nothing",
              code == 0 and "What you are deciding" in shown and "Approve? [y/N]" in shown and "Nothing was recorded" in shown
              and not Study(study.d).last("registration.recorded"))
        code, shown = run(["register"], ["y"])
        registration_e = Study(study.d).last("registration.recorded")
        check("0.47 plain: a yes makes the registration on this machine, under the name git's settings give (user.email first), and says which it used",
              code == 0 and registration_e is not None and registration_e["actor"] == person and registration_e["data"]["route"] == LOCAL
              and "user.email" in shown and person.partition(":")[2] in shown and ledger.is_file())
        two = [_fresh(ws / "studies", n) for n in ("PLAIN-2", "PLAIN-3")]
        for s in two:
            cmd_test(s, A(what="simulation-study", by="agent:analyst"))
            cmd_test(s, A(what="working-data", by="agent:analyst"))
            cmd_request_registration(s, A(by="agent:coordinating", factory=str(lf)))
        code, shown = run(["register"], ["2", "y"])
        check("0.47 plain: when two requests wait it lists them by number, and the person picks one",
              code == 0 and "1. PLAIN-2" in shown and "2. PLAIN-3" in shown
              and Study(two[1].d).last("registration.recorded") and not Study(two[0].d).last("registration.recorded"))
        (home / ".gitconfig").write_text("[user]\n\tname = Throwaway Placeholder\n")
        code, shown = run(["register"], ["y"])
        check("0.47 plain: with no user.email it takes user.name, made into an id, and says so",
              code == 0 and Study(two[0].d).last("registration.recorded")["actor"] == person and "user.name" in shown)
        (home / ".gitconfig").write_text("")
        cmd_request_registration(two[0], A(by="agent:coordinating", factory=str(lf)))
        code, shown = run(["register"], ["y"])
        check("0.47 plain: with no name in git's settings it is refused, saying how to set it or to pass `--by`",
              code == 2 and "git config" in shown and "--by" in shown)
        (home / ".gitconfig").write_text("[user]\n\temail = throwaway-placeholder\n")
        guard = sandbox.ledger_guard()
        if guard["kernel"]:
            cmd, why = sandbox.ledger_command(ws / "acts", [sys.executable, "-B", str(TOOL), "register", "--factory", str(lf)])
            code, shown = _on_a_terminal(cmd, ws, env, ["y"])
            check(f"0.47 plain: inside the agent's sandbox ({guard['backend']}) `sf.py register` is refused before it asks anything",
                  why is None and code == 2 and "agent's sandbox" in shown and "[y/N]" not in shown
                  and Study(two[0].d).last("registration.recorded")["seq"] < Study(two[0].d).last("registration.requested")["seq"])
        # the sign-off: the agent writes the request with no fingerprints, and the tool finds them itself
        cmd_unblind(study, A(test="held-out", by="agent:coordinating", factory=str(lf)))
        (tmp / "plain-finding.md").write_text(LOCAL_WORDS + "\n\n" + HS + " SUPPORTED, from the output records\n")
        cmd_attach(study, A(by="agent:analyst", file=str(tmp / "plain-finding.md"), factory=str(lf)))
        _result_page(study, tmp, factory=lf)  # the result page, written at the finding step (factory version 0.49.0)
        (tmp / "plain-ok.md").write_text("APPROVE")
        cmd_review(study, A(by="agent:review", verdict="approve", file=str(tmp / "plain-ok.md")))
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            asked = _refusal(cmd_request_sign_off, study, A(by="agent:coordinating", decision="signed", anchor=None, evidence=None, comment=None,
                                                             factory=str(lf)))
        check("0.47 plain: in local mode the sign-off request needs no fingerprints typed: the tool finds the registration's and the "
              "unblindings' itself, and names `uv run tools/sf.py sign-off`",
              asked == "" and "uv run tools/sf.py sign-off" in said.getvalue() and "--anchor" not in said.getvalue())
        code, shown = run(["sign-off"], ["y"])
        sig = Study(study.d).last("sign-off.recorded")
        check("0.47 plain: `sf.py sign-off` shows the summary, asks `Sign off? [y/N]`, and a yes signs on this machine with no --anchor typed",
              code == 0 and "Sign off? [y/N]" in shown and sig is not None and sig["actor"] == person and sig["data"]["decision"] == "signed"
              and check_log(study, factory=lf)["status"] == LOCAL_SIGNED)
        # the retry: an unblinding whose fetch failed, tried once more
        down = _fresh(ws / "studies", "PLAIN-4")
        cmd_test(down, A(what="simulation-study", by="agent:analyst"))
        cmd_test(down, A(what="working-data", by="agent:analyst"))
        cmd_request_registration(down, A(by="agent:coordinating", factory=str(lf)))
        cmd_registration(down, A(by=person, local=True, factory=str(lf)))
        (down.d / "fetch-is-down").write_text("")
        cmd_unblind(down, A(test="held-out", by="agent:coordinating", factory=str(lf)))
        (down.d / "fetch-is-down").unlink()
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            cmd_request_retry(down, A(test="held-out", by="agent:coordinating", reason="the provider was down", factory=str(lf)))
        check("0.47 plain: in local mode the retry request names `uv run tools/sf.py retry-unblinding`, and speaks of no pull request",
              "uv run tools/sf.py retry-unblinding" in said.getvalue() and "pull request" not in said.getvalue())
        code, shown = run(["retry-unblinding"], ["y"])
        check("0.47 plain: `sf.py retry-unblinding` asks on the terminal, and a yes retries the failed unblinding on this machine, so it may be tried once more",
              code == 0 and "[y/N]" in shown and Study(down.d).last("retry.recorded") is not None
              and Study(down.d).last("retry.recorded")["actor"] == person)
        code, shown = run(["sign-off"], [])
        check("0.47 plain: when nothing waits it says so plainly and records nothing", code == 0 and "Nothing waits" in shown)
        gh = subprocess.run([sys.executable, "-B", str(TOOL), "register", "--factory", str(FACTORY)], cwd=str(ws), env=env,
                            capture_output=True, text=True, stdin=subprocess.DEVNULL)
        check("0.47 plain: outside local mode `sf.py register` is refused, and says the act there is a pull request a person approves",
              gh.returncode == 2 and "pull request" in gh.stderr)
    finally:
        Study.default_route = saved


ROUND_D = (_selftest_plain_acts,)


def _selftest_local_words(tmp: Path, check) -> None:
    """Factory version 0.47.0: in local mode nothing a person reads speaks of pull requests, merges or tokens, and the log check does not
    call a local act practice."""
    lf = local_factory(tmp)
    ws = tmp / "ws"
    (ws / "studies").mkdir(parents=True)
    person = "human:throwaway-placeholder"
    saved = Study.default_route
    Study.default_route = None
    github = re.compile(r"pull request|merg|GH_TOKEN|token|protected branch", re.I)
    try:
        study = _fresh(ws / "studies", "WORDS-1")
        cmd_test(study, A(what="simulation-study", by="agent:analyst"))
        cmd_test(study, A(what="working-data", by="agent:analyst"))
        cmd_request_registration(study, A(by="agent:coordinating", factory=str(lf)))
        waits = stage_of(study, lf)["acts"]["sign-off"]
        registration_top_ = common.five_minutes((study.d / "registration-request" / "EVIDENCE.md").read_text())
        check("0.47 local words: the registration request a person reads first speaks of no pull request, merge or token in local mode",
              not github.search(registration_top_) and "**Approve**" in registration_top_)
        cmd_registration(study, A(by=person, local=True, factory=str(lf)))
        cmd_unblind(study, A(test="held-out", by="agent:coordinating", factory=str(lf)))
        (tmp / "w-finding.md").write_text(LOCAL_WORDS + "\n\n" + HS + " SUPPORTED, from the output records\n")
        cmd_attach(study, A(by="agent:analyst", file=str(tmp / "w-finding.md"), factory=str(lf)))
        _result_page(study, tmp, factory=lf)  # the result page, written at the finding step (factory version 0.49.0)
        (tmp / "w-ok.md").write_text("APPROVE")
        cmd_review(study, A(by="agent:review", verdict="approve", file=str(tmp / "w-ok.md")))
        cmd_request_sign_off(study, A(by="agent:coordinating", decision="signed", anchor=None, evidence=None, comment=None, factory=str(lf)))
        waits = stage_of(study, lf)["acts"]["sign-off"]
        check("0.47 local words: before the sign-off, status in local mode says the request waits for the person's `sf.py sign-off`, not a pull request",
              isinstance(waits, str) and "pull request" not in waits and "sf.py sign-off" in waits)
        sig_top = common.five_minutes((study.d / "sign-off-request" / "EVIDENCE.md").read_text())
        check("0.47 local words: the sign-off request a person reads first speaks of no pull request, merge or token in local mode",
              not github.search(sig_top))
        rep = check_log(study, factory=lf)
        registration_remarks = [r for r in rep["remarks"] if "registration.recorded" in r]
        check("0.47 local words: the log check does not call a local registration practice; it says it was made on this machine",
              not any("practice" in r for r in rep["remarks"]) and registration_remarks and "on this machine" in registration_remarks[0])
    finally:
        Study.default_route = saved


ROUND_D += (_selftest_local_words,)


def _selftest_data_outside(tmp: Path, check) -> None:
    """Factory version 0.47.0: a start that names working data inside the repository that holds the work is refused, as the validator would
    refuse it at the close; the shipped examples, a fixtures folder and data outside the repository are not."""
    repo = tmp / "repo"
    (repo / "studies").mkdir(parents=True)
    common.git("init", "-q", str(repo), policy="no-git-variables")
    for rel in ("data/monthly.csv", "tests/fixtures/small.csv", "examples/record.csv"):
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text("date,value\n2024-01-15,1\n")
    (tmp / "outside.csv").write_text("date,value\n2024-01-15,1\n")
    said = working_data_problem(repo / "studies", repo / "data" / "monthly.csv") or ""
    check("0.47 data outside: working data inside the repository is refused at the start, saying where data belongs",
          "inside the repository" in said and "outside the repository" in said)
    check("0.47 data outside: a fixtures folder, the shipped examples and data outside the repository are not",
          working_data_problem(repo / "studies", repo / "tests" / "fixtures" / "small.csv") is None
          and working_data_problem(repo / "studies", repo / "examples" / "record.csv") is None
          and working_data_problem(repo / "studies", tmp / "outside.csv") is None)


ROUND_D += (_selftest_data_outside,)


def _selftest_python_packages(tmp: Path, check) -> None:
    """Factory version 0.47.0: `{python}` is the tool's own Python, with the tool's packages only. A plan whose `{python}` command runs a
    script that imports a package it lacks is refused by the plan check, which says to run it with `uv run` and name the package."""
    plan = json.loads(json.dumps(PLAN))
    study = _fresh(tmp, "py-1", plan=plan)
    (study.d / "toy.py").write_text("import json, sys\nimport numpy as np\ntry:\n    import scipy\nexcept ImportError:\n    scipy = None\n"
                                    + (study.d / "toy.py").read_text())
    said = " ".join(check_plan(study.plan(), study))
    check("0.47 packages: a `{python}` command whose script imports a package the tool's Python lacks is refused at the plan check, naming "
          "it and saying to use `uv run` with the package in the script's `# /// script` block",
          "numpy" in said and "uv run" in said and "# /// script" in said and "scipy" not in said)
    (study.d / "toy.py").write_text((study.d / "toy.py").read_text().replace("import numpy as np\n", ""))
    check("0.47 packages: a script that imports only what the tool's Python has (yaml, json) passes, and an import guarded for its absence is not counted",
          not any("uv run" in q and "imports" in q for q in check_plan(study.plan(), study)))


ROUND_D += (_selftest_python_packages,)


def _selftest_request_local(tmp: Path, check) -> None:
    """Factory version 0.47.0: `--local` typed on a request gets a plain word, not a bare usage error."""
    got = subprocess.run([sys.executable, "-B", str(TOOL), "request-registration", "--study", str(tmp / "s"), "--by", "agent:coordinating", "--model", "m",
                          "--recommend", "merge", "--why", "w", "--local"], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                         env={k: v for k, v in os.environ.items() if not k.startswith("PYTHON")})
    check("0.47 request --local: `--local` on a request is refused with a plain word naming the person's short command",
          got.returncode == 2 and "takes no `--local`" in got.stderr and "uv run tools/sf.py register" in got.stderr)


ROUND_D += (_selftest_request_local,)


# ---- factory version 0.48.0: two vocabularies, and plain output ----------------------------------------------------------------------
# what a scientist should not meet in what a tool writes for them: an old word of the one vocabulary (tools/vocabulary.yaml, read
# as the words rule reads it, factory version 0.51.0), a label meant for a script, or a machine's instruction
class _OldWords:
    PLAIN = re.compile(r"\b(make it in your terminal|fit-with-a-person-steering|good-fit|poor-fit)\b", re.I)

    def findall(self, text: str) -> list:
        rule = neighbour("check_words")
        m = rule.load(REPO)  # read as in a file the factory ships: old names and old words alike
        return [old for line in str(text).splitlines() for old, _, _ in rule.found_in(line, m)] + self.PLAIN.findall(str(text))

    def search(self, text: str) -> bool:
        return bool(self.findall(text))


FACTORY_WORDS = _OldWords()
PLUMBING = re.compile(r"\{'|'\}|\{\"|log fingerprint|\b\d+:[0-9a-f]{64}\b")  # a Python dictionary, a log fingerprint


def _selftest_two_vocabularies(tmp: Path, check) -> None:
    """Factory version 0.48.0: what a scientist reads uses the standard words of science (register the plan, held-out data, unblinding,
    simulation study, power, sign-off, the scientist who signs off) and plain labels (Approve, a plain fit verdict); and no tool output a
    person reads holds a Python dictionary, a log fingerprint or a hash, except the one checksum they must post, on its own line after
    a sentence saying why."""
    import io
    lf = local_factory(tmp)
    ws = tmp / "ws"
    (ws / "studies").mkdir(parents=True)
    home = tmp / "home"
    home.mkdir()
    (home / ".gitconfig").write_text("[user]\n\temail = throwaway-placeholder\n")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "GIT_", "SF_"))}
    env.update(HOME=str(home), GIT_CONFIG_NOSYSTEM="1")
    run = lambda words, answers: _on_a_terminal([sys.executable, "-B", str(TOOL), *words, "--factory", str(lf)], ws, env, answers)  # noqa: E731
    saved = Study.default_route
    Study.default_route = None
    try:
        study = _fresh(ws / "studies", "WORDS-48")
        fit = {"answer_is": "checkable", "data_at_hand": "yes", "mostly": "computation",
               "person_must_supply": "the difference that matters and what has been looked at",
               "verdict": "fit-with-a-person-steering", "why": "the gain is a number a rule can test, and the screen needs a person",
               "taste_needed": "someone who knows what a degraded flag means at low stage",
               "model_may_already_know": "the record is public, so the model may already know roughly how it behaves from training"}
        (tmp / "fit.yaml").write_text(yaml.safe_dump(fit))
        cmd_fit(study, A(by="agent:coordinating", file=str(tmp / "fit.yaml")))
        cmd_test(study, A(what="simulation-study", by="agent:analyst"))
        cmd_test(study, A(what="working-data", by="agent:analyst"))
        cmd_request_registration(study, A(by="agent:coordinating", factory=str(lf)))
        text = (study.d / "registration-request" / "EVIDENCE.md").read_text()
        top = common.five_minutes(text)
        check("0.48 words: the registration request's top reads in the scientist's words (register the plan, held-out data, unblinded) and none of the "
              "old words of tools/vocabulary.yaml" + (f" (found: {FACTORY_WORDS.findall(top)})" if FACTORY_WORDS.search(top) else ""),
              "register the plan" in top and "held-out data" in top and "unblinded" in top and not FACTORY_WORDS.search(top))
        check("0.48 labels: in local mode the registration request's recommendation reads **Approve**, not \"Make it in your terminal\"",
              "**Approve** (the agent's view" in top and "- **Approve:**" in top and "terminal" not in top.lower())
        check("0.48 labels: the fit note's verdict reads as a plain label in the request, not a hyphenated tag",
              "**Fits agents, with you steering**" in text and "fit-with-a-person-steering" not in text)
        details = text.split("# The details", 1)[1].split("## The record", 1)[0]
        check("0.48 words: the request's details speak of the simulation study, power and the held-out data, with rates as words",
              "## The simulation study" in details and "power 0.90 (needs 0.80)" in details and "## The held-out data that will check" in details
              and not PLUMBING.search(details))
        code, shown = run(["register"], ["y"])
        lines = [ln.strip() for ln in shown.splitlines()]
        posted = next((i for i, ln in enumerate(lines) if re.fullmatch(r"[0-9a-f]{64}", ln)), None)
        check("0.48 plain: `sf.py register` prints short sentences, no dictionary and no log fingerprint; the one checksum, to post, is on its own "
              "line after a sentence saying why",
              code == 0 and posted is not None and "post this checksum" in lines[posted - 1] and lines[posted - 1].endswith(":")
              and not PLUMBING.search(shown) and "The plan is registered" in shown
              and sum(1 for ln in lines if re.search(r"\b[0-9a-f]{16,}\b", ln)) == 1)
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            cmd_unblind(Study(study.d), A(test="held-out", by="agent:coordinating", factory=str(lf)))
        check("0.48 plain: the unblinding prints its outcome as words, never a dictionary, and no log fingerprint in local mode",
              "Outcome under the registered rules: r: supported" in said.getvalue() and not PLUMBING.search(said.getvalue())
              and not re.search(r"\b[0-9a-f]{16,}\b", said.getvalue()))
        code, shown = run(["status", "--study", str(study.d)], [])
        check("0.48 plain: `sf.py status` at a terminal prints sentences in the scientist's words, no JSON",
              code == 0 and "The registration of the plan: approved on this machine" in shown and "{" not in shown and "The sign-off: not made" in shown
              and not FACTORY_WORDS.search(shown.split("Fit note:")[0]))
        piped = subprocess.run([sys.executable, "-B", str(TOOL), "status", "--study", str(study.d), "--factory", str(lf)], cwd=str(ws),
                               env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        check("0.48 plain: `sf.py status` to a script or an agent (no terminal) is the JSON it was, with the factory's names in its fields",
              piped.returncode == 0 and json.loads(piped.stdout)["stage"] == "review" and "registration" in json.loads(piped.stdout)["acts"])
        (tmp / "f.md").write_text(LOCAL_WORDS + "\n\n" + HS + " SUPPORTED, from the output records\n")
        cmd_attach(study, A(by="agent:analyst", file=str(tmp / "f.md"), factory=str(lf)))
        _result_page(study, tmp, factory=lf)  # the result page, written at the finding step (factory version 0.49.0)
        (tmp / "ok.md").write_text("APPROVE")
        cmd_review(study, A(by="agent:review", verdict="approve", file=str(tmp / "ok.md")))
        cmd_request_sign_off(study, A(by="agent:coordinating", decision="signed", anchor=None, evidence=None, comment=None, factory=str(lf)))
        sig = (study.d / "sign-off-request" / "EVIDENCE.md").read_text()
        sig_top = common.five_minutes(sig)
        check("0.48 words: the sign-off request asks for the sign-off in the scientist's words, with no responsible scientist, registration or unblinding at its top"
              + (f" (found: {FACTORY_WORDS.findall(sig_top)})" if FACTORY_WORDS.search(sig_top) else ""),
              "sign off" in sig_top.lower() and "**Sign off**" in sig_top and not FACTORY_WORDS.search(sig_top))
        check("0.48 words: a registration made on this machine is not called a practice registration in the sign-off request",
              "Registered on this machine, outside the agent's sandbox" in sig and "PRACTICE" not in sig.split("## The registration this rests on")[1].split("##")[0])
    finally:
        Study.default_route = saved


def _selftest_plain_refusal(tmp: Path, check) -> None:
    """Factory version 0.48.0: a rule the simulation study shows cannot decide is refused with each rate in words, "power 0.04 (needs 0.80)",
    never a dictionary of rates."""
    weak = _fresh(tmp, "weak-48", power=0.04)
    cmd_test(weak, A(what="simulation-study", by="agent:analyst"))
    cmd_test(weak, A(what="working-data", by="agent:analyst"))
    said = _refusal(cmd_request_registration, weak, A(by="agent:coordinating"))
    check("0.48 plain: the refusal of a rule that cannot decide says each rate as words, \"power 0.04 (needs 0.80)\", with no dictionary"
          + ("" if "power 0.04 (needs 0.80)" in said else f" (said: {said[:200]})"),
          "power 0.04 (needs 0.80)" in said and "simulation study" in said and not PLUMBING.search(said) and "_" not in said.split("Three ways")[0])


def _selftest_plain_words(tmp: Path, check) -> None:
    """Factory version 0.48.0: the vocabulary is held once (common.py): rates, outcomes, the fit note's verdicts and the answers to "is it
    worth testing?" each have one scientist's word."""
    check("0.48 words: each rate the simulation study measures has its scientist's name",
          [common.rate_name(f) for f in REQUIRED_CRITERIA] == ["false-positive rate", "false-negative rate", "power", "interval coverage"])
    check("0.48 words: a rate reads as \"power 0.04 (needs 0.80)\", and an upper bound as \"(needs at most 0.05)\"",
          common.rate_in_words("power_to_refute_when_false", 0.043, ">=", 0.8) == "power 0.04 (needs 0.80)"
          and common.rate_in_words("false_confirm_at_edge_max", 0.137, "<=", 0.05) == "false-positive rate 0.14 (needs at most 0.05)")
    check("0.48 words: outcomes read as words, never a dictionary",
          common.outcomes_in_words({"excess-rate": "inconclusive"}) == "excess-rate: inconclusive"
          and "ruled out" in common.outcomes_in_words({"r": "refuted"}))
    check("0.48 words: every fit verdict and every answer to \"is it worth testing?\" has a plain label",
          all(common.fit_label(v) != v and "-" not in common.fit_label(v) for v in FIT_KEYS["verdict"])
          and all(common.decision_label(v) != v for v in ("worth-testing", "try-something-else", "not-worth-testing", "needs-an-expert")))
    check("0.48 words: a hyphenated word such as hold-out is one word in the summary' count, and a list's dash is no word",
          common.counted_words("- the held-out data") == 3)
    check("0.48 words: a status reads in the scientist's words",
          status_in_words(READY) == "confirmatory study, ready for sign-off" and "responsible-scientist" not in status_in_words(LOCAL_SIGNED))


ROUND_048 = (_selftest_two_vocabularies, _selftest_plain_refusal, _selftest_plain_words)


# ---- factory version 0.48.1: what the third documents review found a scientist would meet ---------------------------------------------
def _selftest_review_3(tmp: Path, check) -> None:
    """Factory version 0.48.1, from the third documents review (a scientist's reading of the docs against the tools at 0.48.0): a simulation
    study that misses the plan's criteria does not print "pass"; local mode's unblinding report and its refusal of an uncommitted
    registration speak of this machine, never a merge or a pull request; the person's command after registering says to commit; the
    contribution statement does not call a local act a typed name; the finding's first line and the estimate's sentence use the
    scientist's words; and status gives the fit note a hand-over carried from the exploratory study."""
    import io
    weak = _fresh(tmp, "weak-0481", power=0.04)
    import io
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        cmd_test(weak, A(what="simulation-study", by="agent:analyst"))
    check("0.48.1 words: a simulation study whose rates miss the plan's criteria does not print `pass`; it says which rate missed, in words"
          + ("" if "does not meet" in said.getvalue() else f" (said: {said.getvalue().strip()[:160]})"),
          ": pass" not in said.getvalue() and "does not meet the plan's criteria" in said.getvalue()
          and "power 0.04 (needs 0.80)" in said.getvalue() and "Registering the plan will be refused" in said.getvalue())
    good = io.StringIO()
    with contextlib.redirect_stdout(good):
        cmd_test(_fresh(tmp, "good-0481"), A(what="simulation-study", by="agent:analyst"))
    check("0.48.1 words: a simulation study that meets the plan's criteria still prints `pass`", "simulation study: pass (exit 0)" in good.getvalue())
    lf = local_factory(tmp)
    ws = tmp / "ws"
    (ws / "studies").mkdir(parents=True)
    g = lambda *args: subprocess.run(["git", "-C", str(ws), *args], check=True, capture_output=True,  # noqa: E731
                                     env={**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, "GIT_CONFIG_NOSYSTEM": "1",
                                          "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
                                          "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"})
    g("init", "-q")
    (ws / "readme.txt").write_text("a repository for the selftest\n")
    g("add", "-A"), g("commit", "-q", "-m", "first")
    saved = Study.default_route
    Study.default_route = None
    try:
        study = _fresh(ws / "studies", "LOCAL-0481")
        cmd_test(study, A(what="simulation-study", by="agent:analyst"))
        cmd_test(study, A(what="working-data", by="agent:analyst"))
        cmd_request_registration(study, A(by="agent:coordinating", factory=str(lf)))
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            cmd_registration(study, A(by="human:throwaway-placeholder", local=True, factory=str(lf)))
        check("0.48.1 local words: after a local registration the person is told it can be unblinded once it is in a commit",
              "in a commit" in said.getvalue() and "can now be unblinded" not in said.getvalue())
        refused = _refusal(cmd_unblind, study, A(test="held-out", by="agent:coordinating", factory=str(lf)))
        check("0.48.1 local words: an unblinding before the local registration is committed is refused in this machine's words, with no "
              "pull request" + ("" if "commit" in refused else f" (said: {refused[:160]})"),
              "not in a commit" in refused and "pull request" not in refused and "git add -A && git commit" in refused)
        g("add", "-A"), g("commit", "-q", "-m", "registered")
        cmd_unblind(study, A(test="held-out", by="agent:coordinating", factory=str(lf)))
        try:
            report = "\n".join(unblinding_report(study, "held-out", str(lf)))
        except TypeError:  # a tool before 0.48.1, whose report took no definition: this check is to fail there, not to crash
            report = "\n".join(unblinding_report(study, "held-out"))
        top = report.split("## What being wrong would cost")[0]
        check("0.48.1 local words: what came out of a local unblinding answers Go on, Ask for changes and Not now, never a merge, and "
              "does not offer a retry of a fetch that worked",
              "**Go on**" in top and "- **Not now:**" in top and "merge" not in top.lower() and "tried once more" not in top)
        roles = tuple(p.name for p in (lf / "agents").iterdir() if p.is_dir())
        who = who_in_words(study.last("registration.recorded"), roles)
        check("0.48.1 words: the contribution statement does not call a local registration a typed name, as it calls practice",
              "by the name typed" not in who and "on this machine" in who)
        (tmp / "f.md").write_text(LOCAL_WORDS + "\n\n" + HS + " SUPPORTED, from the output records\n")
        cmd_attach(study, A(by="agent:analyst", file=str(tmp / "f.md"), factory=str(lf)))
        shown = io.StringIO()
        with contextlib.redirect_stdout(shown):
            cmd_show_finding(study, A(factory=str(lf)))
        first = shown.getvalue().splitlines()[0]
        check("0.48.1 words: the finding's first line, as a person is shown it, says the scientist who signs off, not the responsible scientist"
              + ("" if "responsible-scientist" not in first else f" (said: {first[:120]})"),
              "responsible-scientist" not in first and "the scientist who signs off has not decided" in first)
    finally:
        Study.default_route = saved
    check("0.48.1 words: the sentence a finding of an estimate carries says the held-out data was unblinded, and the sentence of 0.48.0 "
          "is still taken", "the held-out data was unblinded" in ESTIMATE_WORDS
          and "the held-out data was unblinded" in globals().get("ESTIMATE_WORDS_BEFORE", ""))
    req = tmp / "handed.md"
    req.write_text("# Request\n\n**The fit note.** Fits agents, with you steering: the screen needs a person.\n")
    handed = _fresh(tmp, "handed-0481", start=A(id="STUDY-H", question=PLAN["question"], by="human:tester", request=str(req)))
    fit = stage_of(handed, FACTORY)["fit"]
    check("0.48.1 words: status gives a study handed over from an exploratory study the fit note its hand-over carries, not \"no fit note\""
          + ("" if fit.startswith("From the exploratory study") else f" (said: {fit[:120]})"),
          fit.startswith("From the exploratory study: Fits agents, with you steering"))
    check("0.48.1 words: a study with no fit note at all still says so", "No fit note was written" in stage_of(_fresh(tmp, "none-0481"), FACTORY)["fit"])
    noted = {"actor": "agent:coordinating", "model": "m", "data": {"verdict": "good-fit", "why": "the answer is a number a rule can test",
             "answer_is": "exact", "data_at_hand": "yes", "mostly": "computation", "person_must_supply": "p", "taste_needed": "t"}}
    check("0.48.1 words: the fit note's reason, given without a full stop, ends before the tool's next sentence",
          "a rule can test. The answer is exact" in " ".join(fit_in_words(noted)[:2]))


ROUND_0481 = (_selftest_review_3,)


# ---- factory version 0.49.0: the final outputs: the result page, the notebook, the paper draft --------------------------------------
RESULT_WORDS = {"means": "The two records agree: the gain sits inside the band the plan set, so one can stand in for the other.",
                "caveats": ["One year of held-out data only: a drift that shows over several years would change the conclusion."]}


def _result_page(study: Study, tmp: Path, words: dict | None = None, by: str = "agent:analyst", factory=None) -> None:
    """The analyst's words for the page, and the page written (a helper other tools' self-tests use too)."""
    if "cmd_result" not in globals() or not page_needed(study.plan()):  # a tool before 0.49.0 has none; nor has a system trial
        return
    f = tmp / f"{study.d.name}-result-words.yaml"
    f.write_text(yaml.safe_dump(words or RESULT_WORDS, sort_keys=False))
    cmd_result(study, A(by=by, file=str(f), **({"factory": str(factory)} if factory else {})))


def outputs_block() -> str:
    """The `outputs` block of factory/settings.yaml as shipped, every key at its default, with the comments taken off (0.52.0)."""
    lines = (FACTORY / "settings.yaml").read_text().splitlines()
    out = []
    for ln in lines[lines.index("# outputs:"):]:
        if not ln.strip():
            break
        out.append(ln[2:])
    return "\n".join(out) + "\n"


def _outputs_factory(tmp: Path, name: str, change) -> Path:
    """A copy of this factory whose `outputs` settings the scientist changed (factory/settings.yaml, the study's layer, since 0.52.0)."""
    fac = tmp / name / "factory"
    shutil.copytree(FACTORY, fac, ignore=shutil.ignore_patterns("__pycache__"))
    (fac / "settings.yaml").write_text(change(outputs_block()))
    return fac


def _selftest_result_page(tmp: Path, check) -> None:
    """Factory version 0.49.0: RESULT.md, one phone screen, its numbers the tool's from the output record and its words the agent's."""
    (tmp / "f.md").write_text(PRACTICE_WORDS + "\n\n" + HS + " A finding drafted from output records.\n")
    (tmp / "v.md").write_text("APPROVE")
    study = _fresh(tmp / "studies", "STUDY-R")
    _to_registration(study, by="human:throwaway-placeholder")
    cmd_unblind(study, A(test="held-out", by="agent:coordinating"))
    words = tmp / "w.yaml"
    words.write_text(yaml.safe_dump(RESULT_WORDS))
    check("0.49 result page: it is written at the finding step, and refused before a finding is attached",
          "after the finding is attached" in _refusal(cmd_result, study, A(by="agent:analyst", file=str(words))))
    cmd_attach(study, A(by="agent:analyst", file=str(tmp / "f.md")))
    check("0.49 result page: once the finding is attached, status says the page is to be written next, before the review",
          str(stage_of(study, FACTORY).get("result_page", "")).startswith("not written yet"))
    for name, change, expect in (
            ("a number no output record holds", {"means": "The gain is 1.37 times the reference, so the records agree."}, "1.37"),
            ("no caveat (the one that changes the conclusion is never left off)", {"caveats": []}, "`caveats`"),
            ("more caveats than the settings show", {"caveats": [f"Caveat number {w} would change it." for w in ("one", "two", "three", "four")]}, "at most 3"),
            ("more words than one screen", {"means": "The records agree well enough here. " * 60}, "the settings allow 250"),
            ("a slot of its own for a number or the standing", {"standing": "signed"}, "is not a slot of the page")):
        words.write_text(yaml.safe_dump({**RESULT_WORDS, **change}))
        said = _refusal(cmd_result, study, A(by="agent:analyst", file=str(words)))
        check(f"0.49 result page: a page with {name} is refused" + ("" if expect in said else f" (said: {said[:160]})"),
              expect in said and not (study.d / RESULT_FILE).exists())
    words.write_text(yaml.safe_dump({**RESULT_WORDS, "means": "The gain of 1.02 sits inside the band the plan set, so the records agree."}))
    cmd_result(study, A(by="agent:analyst", file=str(words)))
    page = (study.d / RESULT_FILE).read_text()
    lines = page.splitlines()
    check("0.49 result page: it leads with the number and its interval from the output record, then the verdict, then how it stands, "
          "the agent's words and the caveat, in one screen (250 words at most)",
          lines[2] == "**The estimate.** 1.02 times the reference (95 percent interval 0.98 to 1.06); under the registered rule r: supported."
          and lines[4].startswith("**How it stands.** Not signed off yet.") and "- One year of held-out" in page
          and page_words(page) <= 250 and study.last("result.written")["data"]["sha"] == sha_file(study.d / RESULT_FILE))
    hand = page.replace(lines[2], "**The estimate.** about one.")
    check("0.49 result page: the validator refuses a page without the number with its interval, without the standing, or with a number "
          "no output record holds",
          any("number with its interval" in q for q in result_page_problems(study, study.plan(), study.events(), hand, output_settings_of()))
          and any("how the study stands" in q for q in result_page_problems(study, study.plan(), study.events(), page.replace("**How it stands.**", "Stands:"), output_settings_of()))
          and any("2.5" in q for q in result_page_problems(study, study.plan(), study.events(), page + "\nIt is 2.5 times wider.\n", output_settings_of())))
    (study.d / RESULT_FILE).write_text(page.replace("sits inside", "sits well inside"))
    check("0.49 result page: a review that approves is refused when the page was edited after it was written",
          "not the page that was written" in _refusal(cmd_review, study, A(by="agent:review", verdict="approve", file=str(tmp / "v.md"))))
    (study.d / RESULT_FILE).write_text(page)
    cmd_review(study, A(by="agent:review", verdict="approve", file=str(tmp / "v.md")))
    check("0.49 result page: the review of the finding records the page it read", study.last("review.verdict")["data"].get("result_sha") == sha_file(study.d / RESULT_FILE))
    cmd_result(study, A(by="agent:analyst", file=str(words)))
    sig = lambda: A(by="agent:coordinating", decision="signed", anchor=_posted(study), evidence=None, comment=None)  # noqa: E731
    check("0.49 result page: the request to sign off is refused when the review did not cover the page as it was last written",
          "has not approved the result page" in _refusal(cmd_request_sign_off, study, sig()))
    cmd_review(study, A(by="agent:review", verdict="approve", file=str(tmp / "v.md")))
    cmd_request_sign_off(study, sig())
    ev_md = (study.d / "sign-off-request" / "EVIDENCE.md").read_text()
    check("0.49 result page: the request to sign off shows the page first, above the summary, and still reads at a glance",
          ev_md.index("## The result, on one screen") < ev_md.index("## What you are deciding") and "**The estimate.** 1.02" in ev_md
          and not common.top_problems(ev_md))
    cmd_sign_off(study, A(by="human:throwaway-placeholder", evidence=URL, decision="signed", anchor=_posted(study), comment=None))
    after = (study.d / RESULT_FILE).read_text()
    check("0.49 result page: at the sign-off the page is refreshed with its standing, and nothing else on it changes",
          "**How it stands.** Signed off." in after and after.replace(next(ln for ln in after.splitlines() if ln.startswith("**How it stands.**")), "")
          == page.replace(lines[4], "") + ("" if page.endswith("\n") else "\n"))
    bare = _fresh(tmp / "studies", "STUDY-R2")
    _to_registration(bare, by="human:throwaway-placeholder")
    cmd_unblind(bare, A(test="held-out", by="agent:coordinating"))
    cmd_attach(bare, A(by="agent:analyst", file=str(tmp / "f.md")))
    cmd_review(bare, A(by="agent:review", verdict="approve", file=str(tmp / "v.md")))
    check("0.49 result page: without a result page the request to sign off is refused, and says how to write one",
          "sf.py result" in _refusal(cmd_request_sign_off, bare, A(by="agent:coordinating", decision="signed", anchor=_posted(bare),
                                                                    evidence=None, comment=None)))
    # an estimate registered in advance shows the estimate first, with no verdict
    est = _estimate_study(tmp / "studies", "STUDY-RE")
    _to_registration(est, by="human:throwaway-placeholder")
    cmd_unblind(est, A(test="held-out", by="agent:coordinating"))
    (tmp / "ef.md").write_text(PRACTICE_WORDS + "\n\n" + HS + "\n\n" + ESTIMATE_WORDS + "\n")
    cmd_attach(est, A(by="agent:analyst", file=str(tmp / "ef.md")))
    _result_page(est, tmp, {"means": "The gain is close to one, within a narrow interval.", "caveats": ["A single synthetic case cannot speak for real records."]})
    first = (est.d / RESULT_FILE).read_text().splitlines()[2]
    check("0.49 result page: a study that ends as an estimate shows the estimate first, with no verdict",
          first == "**The estimate.** 1.02 times the reference (95 percent interval 0.98 to 1.06); an estimate registered in advance, with no verdict.")
    # the scientist's settings: lengths changed, a section added; the validator enforces what is set
    fac = _outputs_factory(tmp, "tailored", lambda t: t.replace("    words: 250 ", "    words: 160 ").replace("    sections: [] ", "    sections: [What we do next] "))
    sec = _fresh(tmp / "studies", "STUDY-RS")
    _to_registration(sec, by="human:throwaway-placeholder")
    cmd_unblind(sec, A(test="held-out", by="agent:coordinating"))
    cmd_attach(sec, A(by="agent:analyst", file=str(tmp / "f.md")))
    words.write_text(yaml.safe_dump(RESULT_WORDS))
    check("0.49 result page: a section the scientist's settings add is required of the agent's words",
          "What we do next" in _refusal(cmd_result, sec, A(by="agent:analyst", file=str(words), factory=str(fac))))
    words.write_text(yaml.safe_dump({**RESULT_WORDS, "sections": {"What we do next": "Use the second record where the first has gaps."}}))
    cmd_result(sec, A(by="agent:analyst", file=str(words), factory=str(fac)))
    check("0.49 result page: with the section given the page carries it under its heading",
          "## What we do next" in (sec.d / RESULT_FILE).read_text())
    words.write_text(yaml.safe_dump({**RESULT_WORDS, "means": "The two records agree closely here. " * 12, "sections": {"What we do next": "Use it."}}))
    check("0.49 result page: a shorter length the scientist sets is enforced", "the settings allow 160" in _refusal(cmd_result, sec, A(by="agent:analyst", file=str(words), factory=str(fac))))
    trial = _fresh(tmp / "studies", "STUDY-RT", plan={k: v for k, v in copy_of(PLAN).items() if k != "headline"})
    check("0.49 result page: a plan with no headline (a system trial, or one registered before 0.46.0) has no result page, and says so",
          not page_needed(trial.plan()) and "has no result page" in _refusal(cmd_result, trial, A(by="agent:analyst", file=str(words))))


def _selftest_notebook(tmp: Path, check) -> None:
    """Factory version 0.49.0: `sf.py notebook`, after the unblinding only, outside the study; its first cell reproduces the registered result."""
    study = _fresh(tmp / "studies", "STUDY-N")
    _to_registration(study, by="human:throwaway-placeholder")
    check("0.49 notebook: there is none before the unblinding", "only after the held-out data is unblinded" in _refusal(cmd_notebook, study, A(by="agent:analyst")))
    cmd_unblind(study, A(test="held-out", by="agent:coordinating"))
    before = study.listing()
    log_before = study.log.read_bytes()
    cmd_notebook(study, A(by="agent:analyst"))
    nb = tmp / "notebooks" / "STUDY-N" / "study-n-notebook.py"
    text = nb.read_text() if nb.is_file() else ""
    check("0.49 notebook: it is a marimo notebook with a PEP 723 header, written beside the studies and never into the study, and its "
          "building is logged beside it",
          text.startswith("# /// script") and "marimo" in text.split("# ///")[1] and "app = marimo.App()" in text and study.listing() == before
          and study.log.read_bytes() == log_before and json.loads((nb.parent / "runs.jsonl").read_text().splitlines()[0])["kind"] == "built")
    check("0.49 notebook: its first cell, \"Reproduce the registered result\", runs the registered analysis and stops if the number differs; "
          "a section headed \"not registered\" follows, and the header names marimo's export for Jupyter",
          text.index("registered.rerun(") < text.index("## Reproduce the registered result") < text.index("## Not registered")
          and "mo.stop(not run[\"same\"]" in text and "marimo export ipynb" in text
          and "REGISTERED = " in (nb.parent / "registered.py").read_text())
    check("0.49 notebook: a folder inside the study is refused", "never goes into the study" in _refusal(cmd_notebook, study, A(by="agent:analyst", out=str(study.d / "nb"))))
    env = {k: v for k, v in os.environ.items() if not (k.startswith("UV_") and not v.strip()) and not k.startswith("SF_")}
    if shutil.which("uv"):
        ran = subprocess.run(["uv", "run", "--no-config", "--script", str(nb)], cwd=nb.parent, capture_output=True, text=True, env=env,
                             stdin=subprocess.DEVNULL, timeout=600)
        runs = [json.loads(ln) for ln in (nb.parent / "runs.jsonl").read_text().splitlines()]
        check("0.49 notebook: run as a script, its first cell gives the registered number back and logs the run"
              + ("" if ran.returncode == 0 else f" (exit {ran.returncode}: {(ran.stdout + ran.stderr)[-300:]})"),
              ran.returncode == 0 and runs[-1]["kind"] == "rerun" and runs[-1]["same"] is True and study.listing() == before)
        helper = nb.parent / "registered.py"  # factory version 0.49.1: the rerun is in the helper beside the notebook
        helper.write_text(helper.read_text().replace("REGISTERED = {'estimate': 1.02", "REGISTERED = {'estimate': 1.03"))
        ran = subprocess.run(["uv", "run", "--no-config", "--script", str(nb)], cwd=nb.parent, capture_output=True, text=True, env=env,
                             stdin=subprocess.DEVNULL, timeout=600)
        runs = [json.loads(ln) for ln in (nb.parent / "runs.jsonl").read_text().splitlines()]
        check("0.49 notebook: when the number differs it stops, says so and logs it", ran.returncode != 0 and "STOPPED" in ran.stdout + ran.stderr
              and runs[-1]["same"] is False)


def _selftest_paper_draft(tmp: Path, check) -> None:
    """Factory version 0.49.0: the paper draft: methods and results as Markdown and LaTeX, citations only from what was read, stamped."""
    plan = copy_of(PLAN)
    plan["published"] = [{"library": "klemes1986", "says": "a split-sample test checks a model on a period it was not fitted to"}]
    study = _fresh(tmp / "studies", "STUDY-P", plan=plan)
    _in_library(study, [dict(PAPER_LIBRARY[1], role="context")])
    _to_registration(study, by="human:throwaway-placeholder")
    cmd_unblind(study, A(test="held-out", by="agent:coordinating"))
    (tmp / "f.md").write_text(PRACTICE_WORDS + "\n\n" + HS + " A finding drafted from output records.\n")
    cmd_attach(study, A(by="agent:analyst", file=str(tmp / "f.md")))
    finding = study.d / study.last("finding.attached")["data"]["file"]
    kept = finding.read_bytes()
    _result_page(study, tmp)
    cmd_paper_draft(study, A(by="agent:writer", no_compile=True))
    out = tmp / "paper-drafts" / "STUDY-P"
    md, tx, bib = ((out / n).read_text() if (out / n).is_file() else "" for n in ("draft.md", "draft.tex", "references.bib"))
    check("0.49 paper draft: methods and results are written as Markdown and LaTeX (.tex and .bib) beside the studies, each stamped as a "
          "draft with its standing, and the finding is unchanged",
          "## 3 Methods" in md and "## 4 Results" in md and "\\section{Methods}" in tx
          and all("DRAFT" in x and "The result has not been approved yet" in x for x in (md, tx, bib))
          and "\\markright{DRAFT" in tx and finding.read_bytes() == kept and not (study.d / "draft.md").exists())
    check("0.49 paper draft: its numbers are the output record's and its citations only those the study's library holds (0.53.0)",
          "1.02 times the reference (95 percent interval 0.98 to 1.06)" in (out / NOTES_FILE).read_text() and bib.count("@misc{") == 1 and "10.5555/klemes-1986" in bib
          and "\\nocite{klemes1986}" in tx and "Klemes, V. (1986). Hydrological testing of models." in md)
    check("0.49 paper draft: the .tex is well formed by the tool's test, and the test finds a brace left open or an environment not closed",
          not tex_problems(tx) and tex_problems(tx.replace("\\end{document}", "")) and tex_problems(tx + "{"))
    if shutil.which("tectonic") or shutil.which("pdflatex"):  # compiled only where TeX is installed; the runners of checks.yml have none
        cmd_paper_draft(study, A(by="agent:writer", no_compile=False))
        check("0.49 paper draft: where TeX is installed the .tex compiles", (out / "draft.pdf").is_file())
    bare = _fresh(tmp / "studies", "STUDY-P2")
    _to_registration(bare, by="human:throwaway-placeholder")
    cmd_unblind(bare, A(test="held-out", by="agent:coordinating"))
    cmd_paper_draft(bare, A(by="agent:writer", no_compile=True))
    check("0.49 paper draft: with nothing in the study's library it cites nothing and says so",
          "@misc" not in (tmp / "paper-drafts" / "STUDY-P2" / "references.bib").read_text()
          and "No published work is cited" in (tmp / "paper-drafts" / "STUDY-P2" / "draft.md").read_text())
    for on, name in ((False, "STUDY-P3"), (True, "STUDY-P4")):
        fac = _outputs_factory(tmp, f"paper-{on}", lambda t, on=on: t.replace("    after_sign_off: false", f"    after_sign_off: {str(on).lower()}"))
        s = _fresh(tmp / "studies", name)
        _to_registration(s, by="human:throwaway-placeholder")
        cmd_unblind(s, A(test="held-out", by="agent:coordinating"))
        cmd_attach(s, A(by="agent:analyst", file=str(tmp / "f.md")))
        cmd_review(s, A(by="agent:review", verdict="approve", file=str(tmp / "f.md")))
        cmd_sign_off(s, A(by="human:throwaway-placeholder", evidence=URL, decision="signed", anchor=_posted(s), comment=None, factory=str(fac)))
        drafted = (tmp / "paper-drafts" / name / "draft.md").is_file()
        check(f"0.49 paper draft: after the sign-off it is written only when the scientist's setting turns it on (setting {str(on).lower()})",
              drafted == on and (not on or "The result was typed as a practice run" in (tmp / "paper-drafts" / name / "draft.md").read_text()))


ROUND_049 = (_selftest_result_page, _selftest_notebook, _selftest_paper_draft)


# ---- factory version 0.49.1: the fix round from the third walkthrough replay -----------------------------------------------------------
FOUR_DECIMALS_TOY = ESTIMATE_TOY.replace('{"value": 1.02}', '{"value": 0.2552}').replace("- 0.04", "- 0.3881").replace("+ 0.04", "+ 0.3881")


def _four_decimals_study(tmp: Path, name: str, plan: dict | None = None) -> Study:
    """An estimate whose output record gives four decimals, as the warming study's did: 0.2552 (-0.1329 to 0.6433)."""
    plan = plan or _estimate_plan()
    if plan["estimates"][0]["statement"] == _estimate_plan()["estimates"][0]["statement"]:
        plan["estimates"][0]["statement"] = "The gain of the toy method over the reference, with its 95 percent interval."
    study = _estimate_study(tmp, name, plan=plan)
    (study.d / "toy.py").write_text(FOUR_DECIMALS_TOY.replace("COVERAGE", "0.94"))
    return study


def _selftest_0491_digits(tmp: Path, check) -> None:
    """0.49.1: the estimate and its interval at the digits the interval supports, everywhere the tool writes them."""
    hv = {"value": 0.2552, "low": -0.1329, "high": 0.6433, "level": 0.95, "units": "C per decade", "reported": 4}
    check("0.49.1 digits: an estimate is given at two significant figures of its interval's width, never four decimals by default",
          headline_words(hv) == "0.26 C per decade (95 percent interval -0.13 to 0.64)")
    check("0.49.1 digits: the method's precision, where the plan's headline states it, is used instead",
          headline_words({**hv, "decimals": 3}) == "0.255 C per decade (95 percent interval -0.133 to 0.643)")
    check("0.49.1 digits: never more decimals than the output record gives",
          headline_words({"value": 1.0, "low": 0.96, "high": 1.04, "level": 0.95, "units": "times", "reported": 2}) == "1.00 times (95 percent interval 0.96 to 1.04)")
    plan = _estimate_plan()
    plan["headline"] = {**plan["headline"], "decimals": "two", "of": "x"}
    said = "; ".join(check_plan(plan))
    check("0.49.1 digits: a headline's `decimals` is a whole number and its `of` a line of words, or the plan is refused",
          "headline.decimals" in said and "headline.of" in said)
    plan["headline"] = {**_estimate_plan()["headline"], "decimals": 2, "of": "the gain of the toy method over the reference"}
    check("0.49.1 digits: a headline with `of` and `decimals` passes the plan check", not any("headline" in q for q in check_plan(plan)))


def _selftest_0491_pages(tmp: Path, check) -> None:
    """0.49.1: the request to register, the result page, the request to sign off, the scorecard and the paper draft, as a scientist
    reads them: rounded, saying what the estimate is of, years and versions in the words, a figure or none said."""
    plan = _estimate_plan()
    plan["published"] = [{"library": "foster2011", "says": "the noise is not AR(1); the ARMA(1,1) widening used here"}]
    study = _four_decimals_study(tmp / "studies", "STUDY-41", plan=plan)
    _in_library(study, [dict(PAPER_LIBRARY[0], role="context")])
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    cmd_test(study, A(what="working-data", by="agent:analyst"))
    cmd_request_registration(study, A(by="agent:coordinating"))
    text = (study.d / "registration-request" / "EVIDENCE.md").read_text()
    top, head = common.summary_part(text), text.split("## What you are deciding")[0]
    check("0.49.1 pages: the request to register gives the estimate so far at the digits its interval supports, and says what the plan "
          "estimates in place of a question cut mid-sentence",
          "**The estimate so far.** On the data already seen: 1.00 times the reference (95 percent interval 0.61 to 1.39)." in head
          and "an estimate of the gain of the toy method over the reference." in top and "0.6119" not in head + top)
    cmd_registration(study, A(by="human:throwaway-placeholder", evidence=URL))
    cmd_unblind(study, A(test="held-out", by="agent:coordinating"))
    (tmp / "f41.md").write_text(PRACTICE_WORDS + "\n\nThe estimate is 0.26 times the reference (95 percent interval -0.13 to 0.64).\n\n" + ESTIMATE_WORDS + "\n")
    cmd_attach(study, A(by="agent:analyst", file=str(tmp / "f41.md")))
    words = {"means": "Between the 1970 and 2009 runs, and in version 3 and 4 of the record, the gain stays small.",
             "caveats": ["A single synthetic case cannot speak for real records."]}
    said = _refusal(_result_page, study, tmp, words)
    page = (study.d / RESULT_FILE).read_text() if (study.d / RESULT_FILE).is_file() else ""
    lines = page.splitlines()
    check("0.49.1 pages: the result page takes years and version numbers as words" + (f" (said: {said[:160]})" if said else ""),
          not said and "the 1970 and 2009 runs, and in version 3 and 4" in page)
    check("0.49.1 pages: the result page gives the estimate at the interval's digits and says what it is of, from the plan",
          len(lines) > 2 and lines[2] == "**The estimate.** The gain of the toy method over the reference: 0.26 times the reference (95 percent "
          "interval -0.13 to 0.64); an estimate registered in advance, with no verdict." and "0.2552" not in page)
    check("0.49.1 pages: with no figure from the unblinding or the finding, the page says plainly there is none",
          "No figure: the unblinding drew none, and the finding shows none." in page)
    probs = lambda text: "; ".join(result_page_problems(study, study.plan(), study.events(), text, output_settings_of()))  # noqa: E731
    check("0.49.1 pages: a number that looks like a result and no output record holds is still refused (a decimal, a negative, a count)",
          "2.5" in probs(page + "\nIt is 2.5 times wider.\n") and "-3" in probs(page + "\nIt fell by -3 here.\n")
          and "108" in probs(page + "\nIt used 108 months.\n") and "2009" not in probs(page))
    (tmp / "v41.md").write_text("APPROVE")
    cmd_review(study, A(by="agent:review", verdict="approve", file=str(tmp / "v41.md")))
    cmd_request_sign_off(study, A(by="agent:coordinating", decision="signed", anchor=_posted(study), evidence=None, comment=None))
    ev_md = (study.d / "sign-off-request" / "EVIDENCE.md").read_text()
    sig_top = common.summary_part(ev_md)
    check("0.49.1 pages: the request to sign off leads with the estimate at the page's digits and what it is of, nothing at four decimals",
          "The unblinding's estimate of the gain of the toy method over the reference is 0.26 times the reference (95 percent interval "
          "-0.13 to 0.64)" in sig_top and "0.2552" not in sig_top and not common.top_problems(ev_md))
    check("0.49.1 pages: the request to sign off says the reviewer's separation rests on names, and a fresh context is declared, not verified",
          "By the log's names the reviewer did none of the study; that it worked in a fresh context is declared, not verified." in ev_md)
    check("0.49.1 pages: the scorecard's independent review says what it checked: declared in a fresh context, not verified, never a plain pass",
          run_checks(study, FACTORY, _posted(study))["independent-review"] == "declared in a fresh context, not verified")
    out = write_paper_draft(study)
    bib, md = (out / "references.bib").read_text(), (out / "draft.md").read_text()
    tex_text = (out / "draft.tex").read_text()
    head = re.search(r"\\markright\{([^}]*)\}", tex_text)
    check("0.49.1 pages: the paper draft's BibTeX holds author, year and title in their fields, the summary in annote, never as the title "
          "(since 0.57.0 the journal's name, volume and pages each in a field of its own)",
          "author = {Foster, Grant and Rahmstorf, Stefan}" in bib and "journal = {Environmental Research Letters}" in bib and "volume = {6}" in bib
          and "pages = {044022}" in bib and "title = {{Global temperature evolution 1979 to 2010}}" in bib and "year = {2011}" in bib
          and "annote = {the noise is not AR(1); the ARMA(1,1) widening used here}" in bib and "title = {the noise" not in bib)
    check("0.49.1 pages: the paper draft's running header fits the page, and its numbers are rounded as the page's are",
          head is not None and len(head.group(1)) <= 60
          and "0.26 times the reference (95 percent interval -0.13 to 0.64)" in (out / NOTES_FILE).read_text()
          and "0.2552" not in md + tex_text)
    # a figure the finding shows, when the unblinding drew none
    fig = _four_decimals_study(tmp / "studies", "STUDY-42")
    _to_registration(fig, by="human:throwaway-placeholder")
    cmd_unblind(fig, A(test="held-out", by="agent:coordinating"))
    (fig.d / "figures").mkdir(exist_ok=True)
    (fig.d / "figures" / "gain.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'><text>gain</text></svg>")
    (tmp / "f42.md").write_text(PRACTICE_WORDS + "\n\nThe estimate is 0.26 times the reference (95 percent interval -0.13 to 0.64).\n\n"
                                + ESTIMATE_WORDS + "\n\n![the gain against the reference](../figures/gain.svg)\n")
    cmd_attach(fig, A(by="agent:analyst", file=str(tmp / "f42.md")))
    _result_page(fig, tmp, {"means": "The gain stays small in this one synthetic case.", "caveats": ["A single synthetic case cannot speak for real records."]})
    check("0.49.1 pages: when the unblinding drew no figure, the page shows the finding's",
          "![the gain against the reference](figures/gain.svg)" in (fig.d / RESULT_FILE).read_text())


def _selftest_0491_preliminary_result_estimate(tmp: Path, check) -> None:
    """0.49.1: the request to register a study from an exploratory study gives the preliminary result the scientist judged, not another
    quantity under its name; the plan's analysis on the data already seen is in the details, named as that."""
    req = tmp / "from-preliminary-result.md"
    req.write_text("# A request from an exploratory study\n\n**The estimate.** 0.131 C per decade (change of rate at 2010) (95 percent interval "
                   "-0.167 to 0.428), from A-002.\n\nThe question, in the scientist's words.\n")
    study = _fresh(tmp / "studies", "STUDY-43", start=A(id="STUDY-43", question=PLAN["question"], by="human:tester", request=str(req)))
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    cmd_test(study, A(what="working-data", by="agent:analyst"))
    cmd_request_registration(study, A(by="agent:coordinating"))
    text = (study.d / "registration-request" / "EVIDENCE.md").read_text()
    top = common.summary_part(text)
    first = text[:text.index("## What you are deciding")]
    check("0.49.1 estimate so far: a study from an exploratory study's preliminary result shows that preliminary result first, named as that and without the "
          "analysis's id, and not the working-data test's number under its name",
          "**The estimate so far.** The preliminary result this study comes from, on the data already seen: 0.131 C per decade (change of "
          "rate at 2010) (95 percent interval -0.167 to 0.428). The plan registers its own quantity, below." in first
          and "A-002" not in first + top and "On the data already seen" not in top and not common.top_problems(text))
    check("0.49.1 estimate so far: the details give the plan's analysis on the working data under its own name",
          "The plan's analysis on the data already seen (its working-data test) gives 1.00 times the reference (95 percent interval 0.96 to 1.04)" in text)


def _selftest_0491_sign_shows_page(tmp: Path, check) -> None:
    """0.49.1: `sf.py sign-off` at a terminal shows the result page before it asks `Sign off? [y/N]` (decision 26: the page first)."""
    import contextlib
    import io
    lf = local_factory(tmp)
    ws = tmp / "ws"
    (ws / "studies").mkdir(parents=True)
    saved_route, saved_ask, saved_stdin = Study.default_route, globals()["ask_the_person"], sys.stdin
    Study.default_route = None
    person = "human:throwaway-placeholder"
    try:
        study = _fresh(ws / "studies", "SIGN-1")
        cmd_test(study, A(what="simulation-study", by="agent:analyst"))
        cmd_test(study, A(what="working-data", by="agent:analyst"))
        cmd_request_registration(study, A(by="agent:coordinating", factory=str(lf)))
        cmd_registration(study, A(by=person, local=True, factory=str(lf)))
        cmd_unblind(study, A(test="held-out", by="agent:coordinating", factory=str(lf)))
        (tmp / "sign-f.md").write_text(LOCAL_WORDS + "\n\n" + HS + " SUPPORTED, from the output records\n")
        cmd_attach(study, A(by="agent:analyst", file=str(tmp / "sign-f.md"), factory=str(lf)))
        _result_page(study, tmp, factory=lf)
        (tmp / "sign-v.md").write_text("APPROVE")
        cmd_review(study, A(by="agent:review", verdict="approve", file=str(tmp / "sign-v.md")))
        cmd_request_sign_off(study, A(by="agent:coordinating", decision="signed", anchor=_posted(study), evidence=None, comment=None, factory=str(lf)))
        shown, asked = io.StringIO(), []

        class Terminal(io.StringIO):
            def isatty(self):
                return True

        def answer(question):
            asked.append((question, shown.getvalue()))
            return "n"
        globals()["ask_the_person"] = answer
        sys.stdin = Terminal()
        with contextlib.redirect_stdout(shown):
            cmd_plain_act(A(cmd="sign-off", study=str(study.d), by=person, factory=str(lf)))
        before = asked[0][1] if asked else ""
        check("0.49.1 sign: at a terminal the result page is shown, its estimate and the caveat that changes the conclusion, before "
              "`Sign off? [y/N]` is asked, and a no records nothing",
              bool(asked) and asked[0][0].startswith("Sign off? [y/N]") and "**The estimate.**" in before
              and "**What could change the conclusion.**" in before and before.index("**The estimate.**") < before.index("## What you are deciding")
              and not study.last("sign-off.recorded"))
    finally:
        Study.default_route, sys.stdin = saved_route, saved_stdin
        globals()["ask_the_person"] = saved_ask


def _selftest_0491_notebook(tmp: Path, check) -> None:
    """0.49.1: the notebook writes where the local sandbox lets it, lists the method's own packages, keeps one copy of the study, and
    a folder it cannot write is said as that."""
    folders = yaml.safe_load((FACTORY / "harnesses" / "local" / "harness.yaml").read_text()).get("folders_made_at_start") or []
    check("0.49.1 notebook: in local mode the launcher makes notebooks/ and paper-drafts/, the default folders, before the session",
          "notebooks" in folders and "paper-drafts" in folders)
    study = _fresh(tmp / "studies", "STUDY-44")
    toy = study.d / "toy.py"
    toy.write_text('# /// script\n# dependencies = ["pyyaml>=6"]\n# ///\n' + toy.read_text())
    _to_registration(study, by="human:throwaway-placeholder")
    cmd_unblind(study, A(test="held-out", by="agent:coordinating"))
    (tmp / "a-file").write_text("not a folder")
    said = _refusal(cmd_notebook, study, A(by="agent:analyst", out=str(tmp / "a-file" / "nb")))
    check("0.49.1 notebook: a folder that cannot be made or written is said as that, not as a malformed file",
          "cannot be written in" in said and "malformed" not in said)
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", out=str(tmp / "a-file" / "pd"), no_compile=True))
    check("0.49.1 paper draft: a folder that cannot be made or written is said as that", "cannot be written in" in said)
    cmd_notebook(study, A(by="agent:analyst"))
    nb = tmp / "notebooks" / "STUDY-44" / "study-44-notebook.py"
    text = nb.read_text() if nb.is_file() else ""
    header = text.split("# ///")[1] if "# ///" in text else ""
    check("0.49.1 notebook: its PEP 723 header lists the packages the method's own script lists, beside marimo", "pyyaml>=6" in header and "marimo" in header)
    check("0.49.1 notebook: its first cell is short and hidden in edit view, the reproduction in a helper beside it",
          "@app.cell(hide_code=True)\ndef _():\n    import sys\n    import marimo as mo" in text and "    import registered" in text and (nb.parent / "registered.py").is_file()
          and "shutil.copytree" not in text)
    env = {k: v for k, v in os.environ.items() if not (k.startswith("UV_") and not v.strip()) and not k.startswith("SF_")}
    if shutil.which("uv"):
        for _ in range(2):
            ran = subprocess.run(["uv", "run", "--no-config", "--script", str(nb)], cwd=nb.parent, capture_output=True, text=True, env=env,
                                 stdin=subprocess.DEVNULL, timeout=600)
        copies = sorted(p.name for p in nb.parent.iterdir() if p.is_dir() and p.name.startswith("rerun"))
        runs = [json.loads(ln) for ln in (nb.parent / "runs.jsonl").read_text().splitlines()]
        check("0.49.1 notebook: two runs leave one copy of the study, not one each" + ("" if ran.returncode == 0 else f" (exit {ran.returncode}: {(ran.stdout + ran.stderr)[-300:]})"),
              ran.returncode == 0 and copies == ["rerun"] and runs[-1]["same"] is True and not (nb.parent / "__pycache__").exists())
        check("0.49.1 notebook: run as a script it says in one plain sentence, at the page's digits, that the registered number came back, "
              "and the copy's path is in runs.jsonl only",
              "Reproduced: the registered analysis gives 1.02 times the reference (95 percent interval 0.98 to 1.06), the registered number." in ran.stdout
              and "rerun" not in ran.stdout
              and str(nb.parent / "rerun") not in ran.stdout and runs[-1]["copy"] == str(nb.parent / "rerun" / "study"))
    helper = nb.parent / "registered.py"
    if helper.is_file():
        mod = {"__file__": str(helper), "__name__": "registered"}
        exec(compile(helper.read_text(), str(helper), "exec"), mod)  # noqa: S102
        table = mod["table"]({"gain": {"estimate": 1.02, "ci_low": 0.98, "ci_high": 1.06}, "data": {"sha256": "a" * 64}, "method": "toy"})
        check("0.49.1 notebook: the output record shows as a small table of its named fields, the plan's first, with no checksum",
              table.splitlines()[2] == "| field | in the plan | value |" and table.splitlines()[4] == "| gain.estimate | estimate | 1.02 |"
              and "a" * 64 not in table and "| method |  | toy |" in table)


def _selftest_0491_dry_run_data(tmp: Path, check) -> None:
    """0.49.1: a dry run that writes a data file inside the study, where git would commit it, fails then and says how to ignore it,
    instead of the validator finding it at the close."""
    if not shutil.which("git"):
        check("0.49.1 dry run: git is here to test the data file a dry run writes (no git on this machine)", False)
        return
    repo = tmp / "repo"
    subprocess.run(["git", "init", "-q", str(repo)], check=True, capture_output=True)
    reh = copy_of(PLAN)
    reh["dry_runs"] = [{"id": "unblinding-path", "why": "the fetch and the command have run once on working data",
                          "steps": [["{python}", "{study}/toy.py", "fetch", "{study}/dry-run/again.csv"],
                                    ["{python}", "{study}/toy.py", "held-out", "{study}/output-records/dry-run.json", "{study}/dry-run/again.csv"]],
                          "output_record": "output-records/dry-run.json", "writes": ["dry-run/again.csv"]}]
    study = _fresh(repo / "studies", "STUDY-45", plan=reh)
    (study.d / "dry-run").mkdir(exist_ok=True)
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    cmd_test(study, A(what="working-data", by="agent:analyst"))
    said = _refusal(cmd_dry_run, study, A(id="unblinding-path", by="agent:analyst"))
    last = study.last("dry-run.run")
    check("0.49.1 dry run: one that writes a data file inside the study that git would commit fails when it happens, and says which line "
          "to put in the study's .gitignore",
          "did not pass" in said and last is not None and last["data"]["exit"] == 96 and "studies/STUDY-45/dry-run/again.csv" in last["data"]["problem"]
          and "`dry-run/*.csv` in STUDY-45/.gitignore" in last["data"]["problem"])
    (study.d / ".gitignore").write_text("dry-run/*.csv\n")
    check("0.49.1 dry run: with the file ignored by git, the same dry run passes",
          _refusal(cmd_dry_run, study, A(id="unblinding-path", by="agent:analyst")) == "" and study.last("dry-run.run")["data"]["exit"] == 0)


def _selftest_0491_ci_blind_test(tmp: Path, check) -> None:
    """0.49.1: CI's short blind test gives the simulation seed, so its readiness verdict is the same on every run."""
    ci = TOOL.parent.parent / ".github" / "workflows" / "checks.yml"
    if not ci.is_file():  # a copy of the tools without the repository's workflows
        return
    steps = [st for job in (yaml.safe_load(ci.read_text()).get("jobs") or {}).values() for st in job.get("steps") or []]
    blind = [st for st in steps if "system_trial.py blind-test" in str(st.get("run", ""))]
    check("0.49.1 CI: the short blind test is given its simulation seed (SF_GIVEN_SEED), so a seed drawn at random cannot make it flaky",
          bool(blind) and all(str((st.get("env") or {}).get("SF_GIVEN_SEED", "")).isdigit() for st in blind))


ROUND_0491 = (_selftest_0491_ci_blind_test, _selftest_0491_dry_run_data, _selftest_0491_digits, _selftest_0491_pages, _selftest_0491_preliminary_result_estimate, _selftest_0491_sign_shows_page, _selftest_0491_notebook)


# ---- factory version 0.50.0: the paper draft reworked (the owner's decision 27) ------------------------------------------------------
PAPER_LIBRARY = [{"doi": "10.5555/fr2011", "title": "Global temperature evolution 1979 to 2010", "authors": "Foster, Grant; Rahmstorf, Stefan",
                  "year": 2011, "where": "Environmental Research Letters 6 044022", "role": "method",
                  "says": "the noise is not AR(1); the ARMA(1,1) widening used here",
                  "passage_at": ["section 2"], "passage": ["the residuals are better approximated by an ARMA(1,1) model than by AR(1)"]},
                 {"doi": "10.5555/klemes-1986", "title": "Hydrological testing of models", "authors": "Klemes, V.", "year": 1986, "role": "context",
                  "says": "a split-sample test checks a model on a period it was not fitted to"}]
PAPER_WORDS_GOOD = {
    "title": "How large is the gain of a toy method over its reference?",
    "key_points": ["A toy method's advantage over its reference was estimated once, on synthetic data withheld until the plan was fixed",
                   "Its estimate, 0.26 of the reference, has an interval from -0.13 to 0.64"],
    "abstract": "We estimated the gain of a toy method over a reference on synthetic data that were withheld until the analysis plan was "
                "preregistered. The gain was 0.26 times the reference, with a 95 percent interval from -0.13 to 0.64. The interval is "
                "too wide to say whether the method helps.",
    "data": "The data were synthetic values for 2031, withheld from the analysis until the plan, its code and the data were preregistered together.",
    "methods": "We estimated the gain with a 95 percent interval, in the spirit of the split-sample test of [@klemes1986]. The interval was "
               "widened for autocorrelation as @foster2011 proposed.",
    "simulation": "Before the later data were read, simulations with the true gain known checked that the interval covered it in at least 0.90 of them.",
    "results": "The gain was 0.26 times the reference (95 percent interval -0.13 to 0.64; Figure 1).",
    "conclusions": "One synthetic year cannot say whether the toy method helps.",
}


def _paper_study(tmp: Path, name: str = "STUDY-PD", figure: bool = True, change=None) -> Study:
    """An estimate whose output record gives four decimals (0.2552, -0.1329 to 0.6433), with two published works, a simulation figure,
    unblinded, its finding attached and its result page written; `change` alters the plan before the study starts."""
    plan = _estimate_plan()
    plan["estimates"][0]["statement"] = "The gain of the toy method over the reference, with its 95 percent interval."
    plan["published"] = [{"library": "foster2011", "says": PAPER_LIBRARY[0]["says"]}, {"library": "klemes1986", "says": PAPER_LIBRARY[1]["says"]}]
    if figure:
        plan["tests"]["simulation-study"]["figures"] = [{"file": "figures/sim.svg", "shows": "how often the interval covers the gain put in"}]
    if change:
        change(plan)
    study = _four_decimals_study(tmp / "studies", name, plan=plan)
    _in_library(study, PAPER_LIBRARY)
    if figure:
        toy = (study.d / "toy.py").read_text()
        (study.d / "toy.py").write_text(toy.replace("import hashlib, json, sys", "import hashlib, json, os, sys\nif sys.argv[1] == 'simulation-study':\n"
                                                    "    os.makedirs(os.path.join(os.path.dirname(sys.argv[2]), '..', 'figures'), exist_ok=True)\n"
                                                    "    open(os.path.join(os.path.dirname(sys.argv[2]), '..', 'figures', 'sim.svg'), 'w').write(\"<svg xmlns='http://www.w3.org/2000/svg'/>\")", 1))
    _to_registration(study, by="human:throwaway-placeholder")
    cmd_unblind(study, A(test="held-out", by="agent:coordinating"))
    (tmp / f"{name}-f.md").write_text(PRACTICE_WORDS + f"\n\nThe estimate is 0.26 {plan['headline']['units']} (95 percent interval -0.13 to 0.64).\n\n" + ESTIMATE_WORDS + "\n")
    cmd_attach(study, A(by="agent:analyst", file=str(tmp / f"{name}-f.md")))
    _result_page(study, tmp, {"means": "The gain stays small in this one synthetic case.", "caveats": ["A single synthetic case cannot speak for real records."]})
    return study


def _paper_words(tmp: Path, name: str, words: dict) -> str:
    f = tmp / f"{name}.yaml"
    f.write_text(yaml.safe_dump(words, sort_keys=False, allow_unicode=True))
    return str(f)


def _selftest_050_facts(tmp: Path, check) -> None:
    """0.50.0: the fact sheet from the record and the skeleton of the whole outline."""
    study = _paper_study(tmp)
    finding = study.d / study.last("finding.attached")["data"]["file"]
    kept, listing = finding.read_bytes(), study.listing()
    cmd_paper_draft(study, A(by="agent:writer", no_compile=True))
    out = tmp / "paper-drafts" / "STUDY-PD"
    facts = yaml.safe_load((out / "facts.yaml").read_text()) if (out / "facts.yaml").is_file() else {}
    est = (facts.get("results") or {}).get("estimate") or {}
    check("0.50 fact sheet: written beside the draft from the record, the estimate at the page's digits, dates in words, the citations "
          "with their titles, the figures with captions, who did what, and the seed only under Open Research",
          (est.get("value"), est.get("low"), est.get("high")) == ("0.26", "-0.13", "0.64")
          and ((facts.get("method") or {}).get("preregistered") or {}).get("in_words", "").count(" ") == 2
          and any(c.get("title") == "Global temperature evolution 1979 to 2010" and c.get("in_a_sentence") == "Foster and Rahmstorf (2011)" for c in facts.get("citations") or [])
          and any(f.get("caption") == "how often the interval covers the gain put in" for f in facts.get("figures") or [])
          and facts.get("open_research", {}).get("seed") == study_seed(study.events())
          and str(study_seed(study.events())) not in " ".join(fact_numbers(facts)) and "ai_agents" in facts.get("contributions", {}))
    md = (out / "draft.md").read_text() if (out / "draft.md").is_file() else ""
    heads = ["## Key Points", "## Abstract", "## 1 Introduction", "## 2 Data", "## 3 Methods", "### 3.2 Simulation study", "## 4 Results",
             "## 5 Discussion", "## 6 Conclusions", "## Open Research", "## Use of AI", "## Author Contributions", "## References",
             "## Supporting Information", "### S1. The analysis plan fixed in advance", "### S2. The simulation study in full"]
    check("0.50 skeleton: the whole outline, the Introduction and the Discussion marked for you to write with their evidence lists, the "
          "parts the record supports saying what to write them from" + (f" (missing: {[h for h in heads if h not in md]})" if [h for h in heads if h not in md] else ""),
          all(h in md for h in heads) and md.count("For you to write:") == 3 and "cite it as [@klemes1986]" in (out / NOTES_FILE).read_text()
          and "[To be written by the writer:" in md and "facts.yaml" not in md and (out / "words-template.yaml").is_file()
          and (out / "referee-task.md").is_file())
    tx = (out / "draft.tex").read_text()
    seed = str(study_seed(study.events()))
    prose = md.split("## Open Research")[0]
    check("0.50 skeleton: the draft stamp is in the header only, the seed and checksums only in Open Research, and the finding unchanged",
          md.count("DRAFT, written from the study's record") == 1 and md.index("DRAFT") < md.index("# ") and seed not in prose
          and seed in md.split("## Open Research")[1] and "\\markright{DRAFT" in tx and not tex_problems(tx)
          and finding.read_bytes() == kept and study.listing() == listing)


def _selftest_050_words(tmp: Path, check) -> None:
    """0.50.0: the agent's prose, checked, and the draft in full; what a journal would not print is refused, nothing written."""
    study = _paper_study(tmp)
    out = tmp / "paper-drafts" / "STUDY-PD"
    cmd_paper_draft(study, A(by="agent:writer", no_compile=True))
    skeleton = (out / "draft.md").read_bytes()

    def refused(change) -> str:
        w = copy_of(PAPER_WORDS_GOOD)
        change(w)
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, f"w{len(list(tmp.iterdir()))}", w)))
        return said if (out / "draft.md").read_bytes() == skeleton else said + " (and something was written)"
    cases = (("a word of the record (registered, hold-out, unblinded, the factory's usual value)", lambda w: w.update(data="The registered held-out data were unblinded against the factory's usual value."),
              ["\"registered\"", "\"held-out data\"", "\"unblinded\"", "factory's usual value\""]),
             ("a number the fact sheet does not hold, at four decimals", lambda w: w.update(results="The gain was 0.2552 times the reference."), ["0.2552"]),
             ("an identifier of the record or a seed", lambda w: w.update(methods=f"In STUDY-PD the simulations used {study_seed(study.events())}."), ["\"STUDY-PD\"", str(study_seed(study.events()))]),
             ("a labelled field", lambda w: w.update(methods="Quantity estimated: the gain over the reference."), ["opens with a label"]),
             ("a colon chain", lambda w: w.update(simulation="The criterion: coverage: at least 0.90."), ["chains colons"]),
             ("a citation key listed, bare or unknown", lambda w: w.update(methods="Published work bearing on it is [klemes1986], and [@nobody2020] too; see [@klemes1986]; [@foster2011]."),
              ["stands bare", "@nobody2020 names no entry of the study's library", "lists citations"]),
             ("a file name or path", lambda w: w.update(data="The data were read from data/held-out.json."), ["file name"]),
             ("the Introduction, which is the scientist's", lambda w: w.update(introduction="Warming is a live question."), ["`introduction` is the scientist's"]),
             ("a missing part the record supports", lambda w: w.pop("simulation"), ["`simulation` is missing"]))
    for name, change, expect in cases:
        said = refused(change)
        check(f"0.50 prose check: {name} is refused, nothing written" + ("" if all(e in said for e in expect) and "something was written" not in said else f" (said: {said[:300]})"),
              all(e in said for e in expect) and "something was written" not in said)
    check("0.50 prose check: a number is the fact sheet's at its digits or fewer, never more",
          number_backed("0.26", ["0.26"]) and number_backed("0.3", ["0.26"]) and number_backed("-0.13", ["-0.13"]) and number_backed("0.13", ["-0.13"])
          and not number_backed("0.255", ["0.26"]) and not number_backed("0.2552", ["0.26"]) and not number_backed("3", ["0.26"]))
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "good", PAPER_WORDS_GOOD)))
    md, tx = (out / "draft.md").read_text(), (out / "draft.tex").read_text()
    check("0.50 draft in full: the agent's prose in its sections, citations woven in as author and year, and natbib's \\citet and \\citep in "
          "the LaTeX" + (f" (said: {said[:300]})" if said else ""),
          not said and "the split-sample test of (Klemes, 1986)" in md and "widened for autocorrelation as Foster and Rahmstorf (2011) proposed" in md
          and "\\citep{klemes1986}" in tx and "\\citet{foster2011}" in tx and "## 2 Data\n\nThe data were synthetic values" in md
          and md.count("For you to write:") == 3 and "The writer agent (selftest-model) drafted the text the authors did not write" in md and not tex_problems(tx)
          and (out / "words.yaml").is_file() and json.loads((out / "manuscript-log.jsonl").read_text().splitlines()[-1])["kind"] == "written")
    check("0.50 draft in full: the tool's own sections (Use of AI, Author Contributions) use no word a journal does not use",
          not common.factory_words_in(md.split("## Use of AI")[1].split("## References")[0]))
    if shutil.which("pdflatex") or shutil.which("tectonic"):
        cmd_paper_draft(study, A(by="agent:writer", no_compile=False, words=_paper_words(tmp, "good2", PAPER_WORDS_GOOD)))
        check("0.50 draft in full: where TeX is installed it compiles, figures and citations included", (out / "draft.pdf").is_file())


def _selftest_050_venue(tmp: Path, check) -> None:
    """0.50.0: the venue setting: the class (the plain article where the venue's is not installed, said so), the lengths, the summary."""
    study = _paper_study(tmp)
    agu = _outputs_factory(tmp, "agu", lambda t: t.replace("    venue: plain ", "    venue: agu "))
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, factory=str(agu), words=_paper_words(tmp, "agu1", PAPER_WORDS_GOOD)))
    check("0.50 venue: for AGU the plain-language summary is needed, and an abstract over 150 words is refused",
          "`plain_summary` is missing" in said and "allows 150" not in said
          and "allows 150" in _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, factory=str(agu), words=_paper_words(
              tmp, "agu2", {**PAPER_WORDS_GOOD, "abstract": PAPER_WORDS_GOOD["abstract"] + " The gain was small." * 40}))))
    long_kp = {**PAPER_WORDS_GOOD, "plain_summary": "We checked a toy method on synthetic data kept back until the plan was fixed.",
               "key_points": PAPER_WORDS_GOOD["key_points"] + ["A third key point that goes on and on, well past the hundred and forty characters that a single key point may take in a letter to an AGU journal"]}
    check("0.50 venue: a key point over 140 characters is refused", "characters" in _refusal(cmd_paper_draft, study, A(
        by="agent:writer", no_compile=True, factory=str(agu), words=_paper_words(tmp, "agu3", long_kp))))
    ok = {**PAPER_WORDS_GOOD, "plain_summary": "We checked a toy method on synthetic data kept back until the plan was fixed."}
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cmd_paper_draft(study, A(by="agent:writer", no_compile=True, factory=str(agu), words=_paper_words(tmp, "agu4", ok)))
    out = tmp / "paper-drafts" / "STUDY-PD"
    tx, md = (out / "draft.tex").read_text(), (out / "draft.md").read_text()
    installed = bool(shutil.which("kpsewhich") and subprocess.run(["kpsewhich", "agujournal2019.cls"], capture_output=True, text=True).stdout.strip())
    check("0.50 venue: set for AGU, the draft has its plain-language summary and key points; where the AGU class is not installed the "
          ".tex uses the plain article class and both the .tex and the tool say so",
          "## Plain Language Summary" in md and "## Key Points" in md and (installed or (
              "\\documentclass[11pt]{article}" in tx and "agujournal2019.cls) is not installed here" in tx and "is not installed here" in buf.getvalue())))
    erl = _outputs_factory(tmp, "erl", lambda t: t.replace("    venue: plain ", "    venue: erl "))
    check("0.50 venue: Environmental Research Letters takes no key points",
          "has no key points" in _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, factory=str(erl), words=_paper_words(tmp, "erl", PAPER_WORDS_GOOD))))
    fac = _outputs_factory(tmp, "plain-long", lambda t: t)
    check("0.50 venue: the plain letter's 3000 words hold for the sections written",
          "allows 3000" in _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, factory=str(fac), words=_paper_words(
              tmp, "long", {**PAPER_WORDS_GOOD, "conclusions": "One synthetic year cannot say whether the toy method helps. " * 330}))))


def _selftest_050_figures_and_sensitivity(tmp: Path, check) -> None:
    """0.50.0: the study's figures in the draft with captions from the fact sheet; a notebook's logged variation as a sensitivity
    analysis, labelled not preregistered; why a test became an estimate, from the log."""
    study = _paper_study(tmp)
    cmd_notebook(study, A(by="agent:analyst"))
    nb = tmp / "notebooks" / "STUDY-PD"
    (nb / "cut.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'/>")
    ran = subprocess.run([sys.executable, "-B", "-c", "import registered; registered.log_variation('the later data cut at mid-year', "
                          "{'estimate': 0.31, 'low': -0.2, 'high': 0.82, 'months': 6}, 'by the scientist', figure='cut.svg')"], cwd=nb,
                         capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
    cmd_paper_draft(study, A(by="agent:writer", no_compile=True))
    out = tmp / "paper-drafts" / "STUDY-PD"
    facts = yaml.safe_load((out / "facts.yaml").read_text())
    sens = facts.get("sensitivity_not_preregistered") or []
    check("0.50 sensitivity: a variation the notebook logged is in the fact sheet at the page's digits, and the draft has a section "
          "labelled not preregistered" + ("" if ran.returncode == 0 else f" (exit {ran.returncode}: {ran.stderr[-200:]})"),
          ran.returncode == 0 and sens and sens[0]["label"] == "the later data cut at mid-year" and sens[0]["values"].get("low") == "-0.20"
          and sens[0]["values"].get("months") == 6 and "Sensitivity analyses (not preregistered)" in (out / "draft.md").read_text())
    check("0.50 sensitivity: a figure the variation drew is among the draft's figures, its caption saying it was not preregistered",
          any(f["file"] == "notebooks/STUDY-PD/cut.svg" and f["caption"].endswith("(a sensitivity analysis, not preregistered)")
              for f in facts.get("figures") or []) and (out / "figures" / "cut.svg").is_file())
    sim_id = next((f["id"] for f in facts.get("figures") or [] if f["file"] == "figures/sim.svg"), "none")
    words = {**PAPER_WORDS_GOOD, "figures": [sim_id], "captions": {sim_id: "How often the interval covered the gain put in, in the simulations."},
             "sensitivity": "In an analysis that was not preregistered, with the later data cut at mid-year the gain was 0.31 times the reference (from -0.20 to 0.82)."}
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "fig", words)))
    md, tx = (out / "draft.md").read_text(), (out / "draft.tex").read_text()
    check("0.50 figures: the study's figure is copied beside the draft and shown with its caption, in Markdown and LaTeX" + (f" (said: {said[:200]})" if said else ""),
          not said and (out / "figures" / "sim.svg").is_file() and "![Figure 1](figures/sim.svg)" in md
          and "**Figure 1.** How often the interval covered the gain put in, in the simulations." in md and "\\caption{How often the interval covered" in tx)
    ev = study.events()
    fixed = copy_of(criteria_fixed_event(ev))
    fixed["data"]["criteria"]["items"] = {"r": {"require": [{"field": "power_to_refute_when_false", "op": ">=", "value": 0.8}]}}
    earlier = {"kind": "test.run", "at": "2031-01-01T00:00:00Z", "seq": -1, "data": {"test": "simulation-study", "exit": 0, "plan_sha": "an-earlier-plan",
                                                                                      "rates": {"r": {"power_to_refute_when_false": 0.12}}}}
    sim = simulation_facts(study, study.plan(), [fixed if e is criteria_fixed_event(ev) else e for e in [earlier] + ev], 2)
    b = (sim or {}).get("became_an_estimate") or {}
    check("0.50 from a test to an estimate: an earlier plan's simulation that missed its criteria is in the fact sheet, rates and needs in words",
          b.get("missed") == [{"rate": "power", "measured": "0.12", "needed": "at least 0.80"}] and "from_test_to_estimate" not in
          " ".join(paper_words_problems(PAPER_WORDS_GOOD, yaml.safe_load((out / "facts.yaml").read_text()))))


def _selftest_050_referee(tmp: Path, check) -> None:
    """0.50.0: the referee pass, recorded beside the draft from a name that did not write its words; it changes nothing."""
    study = _paper_study(tmp)
    out = tmp / "paper-drafts" / "STUDY-PD"
    cmd_paper_draft(study, A(by="agent:writer", no_compile=True))
    report = tmp / "report.md"
    report.write_text("# Referee report\n\n```flags\nnone\n```\n")
    check("0.50 referee: there is nothing to referee before the draft's words are written",
          "no paper draft in full" in _refusal(cmd_referee, study, A(by="agent:review", file=str(report))))
    cmd_paper_draft(study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "good", PAPER_WORDS_GOOD)))
    draft = (out / "draft.md").read_bytes()
    check("0.50 referee: the name that wrote the draft's words cannot referee it",
          "wrote this draft's words" in _refusal(cmd_referee, study, A(by="agent:writer", file=str(report))))
    report.write_text("# Referee report\n\nIt reads well.\n")
    check("0.50 referee: a report without its flags block is refused", "```flags" in _refusal(cmd_referee, study, A(by="agent:review", file=str(report))))
    report.write_text("# Referee report\n\n```flags\n- machine-sounding: \"a line the draft does not have\" cut it\n```\n")
    check("0.50 referee: a flag must quote a line the draft has", "does not have" in _refusal(cmd_referee, study, A(by="agent:review", file=str(report))))
    report.write_text("# Referee report\n\n```flags\n- machine-sounding: \"The interval is too wide to say whether the method helps.\" say what it would take\n"
                      "- not-in-the-record: \"in the spirit of the split-sample test\" the record shows no split-sample test\n```\n")
    said = _refusal(cmd_referee, study, A(by="agent:review", file=str(report)))
    log = [json.loads(ln) for ln in (out / "manuscript-log.jsonl").read_text().splitlines()]
    check("0.50 referee: a report from the review agent is recorded beside the draft with the draft's checksum, and the draft is unchanged"
          + (f" (said: {said[:200]})" if said else ""),
          not said and (out / "referee-report.md").is_file() and log[-1]["kind"] == "refereed" and log[-1]["data"]["flags"]["machine-sounding"] == 1
          and log[-1]["data"]["draft_sha"] == sha_file(out / "draft.md") and (out / "draft.md").read_bytes() == draft)


def _selftest_050_words_doc(tmp: Path, check) -> None:
    """0.50.0, and 0.51.0: docs/WORDS.md gives two columns, the one word and what a paper says, in each of its tables (where the
    docs are beside the tools)."""
    words = FACTORY.parent / "docs" / "WORDS.md"
    if not words.is_file():
        return
    heads = [ln for ln in words.read_text().splitlines() if ln.startswith("| The one word")]
    check("0.51 words: every table of docs/WORDS.md has two columns, the one word and \"In a paper\"",
          bool(heads) and all(ln.count("|") == 3 and "In a paper" in ln for ln in heads))


ROUND_050 = (_selftest_050_facts, _selftest_050_words, _selftest_050_venue, _selftest_050_figures_and_sensitivity, _selftest_050_referee, _selftest_050_words_doc)


# ---- factory version 0.52.0: settings in layers (the owner's decision 29) --------------------------------------------------------------
def _settings_repo(tmp: Path, name: str) -> Path:
    """A study repository of its own: a copy of this factory at <tmp>/<name>/factory, its settings.yaml as shipped."""
    fac = tmp / name / "factory"
    shutil.copytree(FACTORY, fac, ignore=shutil.ignore_patterns("__pycache__", "settings.local.yaml"))
    return fac


def _layer(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, sort_keys=False))


def _selftest_052_layers(tmp: Path, check) -> None:
    """0.52.0: the layers, highest first (floors, group, command line, study personal, study, you); lists merge, single values override."""
    st = settings_tool()
    home = tmp / "home"
    os.environ[st.HOME_VARIABLE] = str(home)
    fac = _settings_repo(tmp, "layers")
    words = lambda **kw: st.resolve(fac, kw.get("cli", ()))["keys"]["outputs.result_page.words"]  # noqa: E731
    _layer(home / "settings.yaml", {"outputs": {"result_page": {"words": 300, "sections": ["Mine"]}}, "audience": "one-scientist"})
    shipped = (fac / "settings.yaml").read_text()
    (fac / "settings.yaml").write_text(outputs_block().replace("    words: 250 ", "    words: 260 ").replace("    sections: [] ", "    sections: [Ours, Mine] ")
                                       .replace("    venue: plain ", "    venue: agu "))
    a = words()
    _layer(fac / "settings.local.yaml", {"outputs": {"result_page": {"words": 270}}})
    b = words()
    c = words(cli=["outputs.result_page.words=280"])
    _layer(fac.parent / "group-settings.yaml", {"outputs": {"result_page": {"words": 290, "sections": ["The group's"]}}})
    d = words(cli=["outputs.result_page.words=280"])
    check("0.52 layers: a single value comes from the highest layer that sets it: the study over you, the study for you alone over the "
          "study, the command line over both, the group over the command line, and the layer is named",
          [(x["value"], x["layer"]) for x in (a, b, c, d)] == [(260, "study"), (270, "study, personal"), (280, "command line"), (290, "group")]
          and st.resolve(fac)["keys"]["audience"]["layer"] == "you")
    got = st.resolve(fac)["keys"]["outputs.result_page.sections"]
    check("0.52 layers: a list merges across the layers, the highest layer's items first, each once, each with the layer it came from",
          got["value"] == ["The group's", "Ours", "Mine"] and [i["layer"] for i in got["items"]] == ["group", "study", "study"])
    (fac / "settings.local.yaml").unlink()
    os.environ[st.HOME_VARIABLE] = str(tmp / "elsewhere")
    check("0.52 layers: your own layer is read from the folder SCIENCE_FACTORY_HOME names, so another folder gives another layer",
          st.resolve(fac)["keys"]["audience"]["layer"] == "default" and st.files_of(fac)["you"] == tmp / "elsewhere" / "settings.yaml")
    os.environ[st.HOME_VARIABLE] = str(home)

    # the group fixes a key
    _layer(fac.parent / "group-settings.yaml", {"outputs": {"result_page": {"words": 290}}, "fixed": ["outputs.result_page.words"]})
    fixed = st.resolve(fac)
    check("0.52 the group fixes a key: a layer below that sets it is refused, naming the key and the group's file, and the group's value holds",
          any("`outputs.result_page.words` is fixed by the group" in q and "settings.yaml" in q for q in fixed["problems"])
          and fixed["keys"]["outputs.result_page.words"]["value"] == 290
          and any("--set" in q and "fixed by the group" in q for q in st.resolve(fac, ["outputs.result_page.words=300"])["problems"]))
    _layer(fac / "settings.yaml", {"fixed": ["audience"]})
    check("0.52 the group fixes a key: only the group may (`fixed` in the study's file is refused)",
          any("only the group fixes a key" in q for q in st.resolve(fac)["problems"]))
    (fac / "settings.yaml").write_text(shipped)
    (fac.parent / "group-settings.yaml").unlink()
    (home / "settings.yaml").unlink()

    # floors
    _layer(fac / "settings.local.yaml", {"criteria": {"power_to_refute_when_false": 0.70}})
    looser = st.resolve(fac)["problems"]
    _layer(fac / "settings.local.yaml", {"criteria": {"power_to_refute_when_false": 0.90, "false_confirm_at_edge_max": 0.01}})
    stricter = st.resolve(fac)
    _layer(fac / "settings.local.yaml", {"held_out": {"unblindings_per_test": 2}})
    floor_key = st.resolve(fac)["problems"]
    _layer(fac / "settings.local.yaml", {"outputs": {"result_page": {"words": 100, "caveats": 0}}})
    page = st.resolve(fac)["problems"]
    check("0.52 floors hold: a value looser than the factory's floor is refused from any layer, a stricter one counts, and a floor's own "
          "key is set by no layer",
          any("`criteria.power_to_refute_when_false` is at least 0.8" in q for q in looser)
          and not stricter["problems"] and stricter["keys"]["criteria.power_to_refute_when_false"]["value"] == 0.90
          and stricter["keys"]["criteria.false_confirm_at_edge_max"]["value"] == 0.01
          and any("`held_out.unblindings_per_test` is the factory's own rule, a floor" in q for q in floor_key)
          and any("`outputs.result_page.words` is at least 120" in q for q in page) and any("`outputs.result_page.caveats`" in q for q in page))
    _layer(fac / "settings.local.yaml", {"outputs": {"result_page": {"word": 300}}, "critera": {"coverage_when_true": 0.95}})
    unknown = st.resolve(fac)["problems"]
    check("0.52 the schema: an unknown key is refused with the nearest known key suggested",
          any("`outputs.result_page.word` is not a setting; did you mean `outputs.result_page.words`?" in q for q in unknown)
          and any("`critera` is not a setting" in q for q in unknown))
    (fac / "settings.local.yaml").unlink()
    (fac.parent / "hub.yaml").write_text(yaml.safe_dump({"settings": {"audience": "group"}}))
    in_hub = st.resolve(fac)
    _layer(fac.parent / "group-settings.yaml", {"audience": "one-scientist"})
    both = st.resolve(fac)["problems"]
    check("0.52 the group's layer is hub.yaml's `settings`, or a group-settings.yaml beside it, not both",
          in_hub["keys"]["audience"]["value"] == "group" and in_hub["keys"]["audience"]["layer"] == "group"
          and any("in group-settings.yaml and in hub.yaml's `settings` both" in q for q in both))
    (fac.parent / "group-settings.yaml").unlink()
    (fac.parent / "hub.yaml").unlink()

    # the one list, and what the tools read
    check("0.52 the one list of what is frozen: the usual values of the criteria and the method's settings touch the science; the result "
          "page, the paper draft and the audience only the writing",
          set(st.SCIENCE) == {"criteria.false_confirm_at_edge_max", "criteria.false_refute_at_edge_max", "criteria.power_to_refute_when_false",
                              "criteria.coverage_when_true", "method.*"}
          and all(k.startswith("outputs.") or k == "audience" for k in st.WRITING))
    check("0.52 the defaults are the values the tools held before: the result page, the paper draft's venues and the usual criteria",
          st.outputs(st.values_of(st.resolve(fac))) == {"result_page": {"words": 250, "figures": 1, "caveats": 3, "sections": []},
                                                         "paper_draft": {"after_sign_off": False, "venue": "plain", "genre": None,
                                                                         "draft_from_readings": True, "writing_sample": None}}  # 0.59.0 adds draft_from_readings
          and tuple(st.VENUE_NAMES) == tuple(common.VENUES) and tuple(st.GENRE_NAMES) == tuple(common.GENRES)
          and st.usual_criteria(st.values_of(st.resolve(fac))) == USUAL_CRITERIA)
    before = definition_tool().tree_checksum(fac)["sha256"]
    _layer(fac / "settings.local.yaml", {"audience": "group"})
    (fac / "settings.yaml").write_text(outputs_block().replace("    words: 250 ", "    words: 400 "))
    check("0.52 the study's settings are not the factory's definition: neither settings.yaml nor settings.local.yaml is bound with the tree",
          definition_tool().tree_checksum(fac)["sha256"] == before)
    (fac / "settings.yaml").write_text(shipped)
    (fac / "settings.local.yaml").unlink()
    gi = (TOOL.parent.parent / ".gitignore").read_text()
    check("0.52 git ignores the study's personal layer (factory/settings.local.yaml) in this repository's .gitignore and in a hub's",
          "factory/settings.local.yaml" in gi.splitlines() and "factory/settings.local.yaml" in hub_tool_text())


def hub_tool_text() -> str:
    return (TOOL.parent / "hub.py").read_text()


def _selftest_052_command(tmp: Path, check) -> None:
    """0.52.0: `sf.py settings`, `--why KEY`, `--json`, and `--set` on a command."""
    import io
    st = settings_tool()
    os.environ[st.HOME_VARIABLE] = str(tmp / "home")
    fac = _settings_repo(tmp, "command")
    _layer(tmp / "home" / "settings.yaml", {"outputs": {"paper_draft": {"venue": "agu"}}})
    _layer(fac / "settings.local.yaml", {"outputs": {"paper_draft": {"venue": "erl"}}})

    def said(**kw):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cmd_settings(A(**{"factory": str(fac), "study": None, "why": None, "json": False, **kw}))
        return code, out.getvalue()
    _, listing = said()
    _, why = said(why="outputs.paper_draft.venue")
    code, js = said(json=True)
    doc = json.loads(js)
    check("0.52 sf.py settings lists every setting with the layer that set it, and --why KEY gives the value, its layer, and the layer it overrides",
          "outputs.paper_draft.venue" in listing and "erl" in listing and "(study, personal)" in listing
          and why.splitlines()[0] == "outputs.paper_draft.venue = erl" and "set by: study, personal" in why
          and "also set by you" in why and "to agu" in why and "touches only the writing" in why)
    check("0.52 sf.py settings --json gives every key with its value, its layer, and whether it is frozen",
          code == 0 and doc["schema"] == "science-factory/settings/v1" and doc["keys"]["outputs.paper_draft.venue"]["layer"] == "study, personal"
          and doc["keys"]["criteria.coverage_when_true"]["science"] is True and doc["keys"]["outputs.paper_draft.venue"]["science"] is False)
    check("0.52 sf.py settings --why: a key that is not a setting is refused with the nearest one",
          "did you mean `outputs.paper_draft.venue`" in _refusal(cmd_settings, A(factory=str(fac), study=None, why="outputs.paper_draft.venu", json=False)))
    _layer(fac / "settings.local.yaml", {"outputs": {"paper_draft": {"venue": "nature"}}})
    check("0.52 sf.py settings refuses settings that break a rule, saying which file and key",
          "settings.local.yaml: `outputs.paper_draft.venue` is one of plain, agu, erl" in _refusal(cmd_settings, A(factory=str(fac), study=None, why=None, json=False)))
    (fac / "settings.local.yaml").unlink()
    p = build_parser()
    parsed = p.parse_args(["status", "--study", "x", "--set", "outputs.result_page.words=300", "--set", "audience=group"])
    on_settings = p.parse_args(["settings", "--why", "audience", "--json"])
    check("0.52 every command of the study tool takes --set KEY=VALUE, the command line's layer, and `settings` takes --why and --json",
          parsed.set == ["outputs.result_page.words=300", "audience=group"] and on_settings.why == "audience" and on_settings.json)
    SETTINGS_CLI[:] = ["outputs.paper_draft.venue=plain"]
    try:
        cli = output_settings_of(fac)["paper_draft"]["venue"]
    finally:
        SETTINGS_CLI[:] = []
    check("0.52 what a command reads goes through the layers: --set on the command line over the study's and yours",
          cli == "plain" and output_settings_of(fac)["paper_draft"]["venue"] == "agu")


METHOD_TOY = TOY.replace('mode, out = sys.argv[1], sys.argv[2]', 'mode, out = sys.argv[1], sys.argv[2]\nif "--cases" in sys.argv:\n    at = sys.argv.index("--cases")\n    open(out + ".cases", "w").write(sys.argv[at + 1])\n    del sys.argv[at:at + 2]')


def _selftest_052_frozen(tmp: Path, check) -> None:
    """0.52.0: every setting that touches the science is frozen into the record at the registration, with its layer; after it the study
    reads the frozen values, and a later change in any layer cannot move it. The writing is not frozen."""
    import io
    st = settings_tool()
    os.environ[st.HOME_VARIABLE] = str(tmp / "home")
    fac = _settings_repo(tmp, "frozen")
    _layer(tmp / "home" / "settings.yaml", {"criteria": {"coverage_when_true": 0.92}})
    shipped = (fac / "settings.yaml").read_text()
    (fac / "settings.yaml").write_text(shipped + "\ncriteria:\n  power_to_refute_when_false: 0.85\nmethod:\n  cases: 400\n")
    plan = json.loads(json.dumps(PLAN))
    plan["tests"]["simulation-study"]["command"] += ["--cases", "{method.cases}"]
    study = _fresh(tmp / "studies", "STUDY-F", plan=plan)
    study.factory = str(fac)
    (study.d / "toy.py").write_text(METHOD_TOY.replace("POWER", "0.9").replace("TESTED", "None"))
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    cmd_test(study, A(what="working-data", by="agent:analyst"))
    ran = (study.d / "output-records" / "simulation-study.json.cases").read_text()
    check("0.52 the method's settings: a plan's command reads {method.NAME} as the layers give it, and the usual criteria come from the layers",
          ran == "400" and usual_for(plan, study)["power_to_refute_when_false"] == (">=", 0.85)
          and usual_for(plan, study)["coverage_when_true"] == (">=", 0.92) and usual_for(plan)["power_to_refute_when_false"] == (">=", 0.80))
    tested = study.code_hashes(study.plan())
    (fac / "settings.yaml").write_text(shipped + "\ncriteria:\n  power_to_refute_when_false: 0.85\nmethod:\n  cases: 500\n")
    stale = stage_checks(study)[0]
    check("0.52 the method's settings are bound with the code the tests ran on: a change to one before the registration makes the tests run again",
          METHOD_SETTINGS_KEY in tested and tested != study.code_hashes(study.plan()) and not stale["tests-pass"])
    (fac / "settings.yaml").write_text(shipped + "\ncriteria:\n  power_to_refute_when_false: 0.85\nmethod:\n  cases: 400\n")
    cmd_registration(study, A(by="human:throwaway-placeholder", evidence=URL))
    frozen = study.last("registration.recorded")["data"]["settings"]
    check("0.52 frozen at the registration: the record holds the value in force of every setting that touches the science, with the layer "
          "that set it, and none that touches only the writing",
          frozen["values"] == {"criteria.coverage_when_true": 0.92, "criteria.false_confirm_at_edge_max": 0.05, "criteria.false_refute_at_edge_max": 0.05,
                               "criteria.power_to_refute_when_false": 0.85, "method.cases": 400}
          and frozen["layers"] == {"criteria.coverage_when_true": "you", "criteria.false_confirm_at_edge_max": "default",
                                   "criteria.false_refute_at_edge_max": "default", "criteria.power_to_refute_when_false": "study", "method.cases": "study"}
          and not any(k.startswith("outputs.") for k in frozen["values"]))
    code_then = study.code_hashes(study.plan())
    (fac / "settings.yaml").write_text(outputs_block().replace("    venue: plain ", "    venue: agu ") + "\ncriteria:\n  power_to_refute_when_false: 0.95\nmethod:\n  cases: 900\n")
    (tmp / "home" / "settings.yaml").unlink()
    after = stage_checks(study)[0]
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        cmd_settings(A(factory=str(fac), study=str(study.d), why="criteria.power_to_refute_when_false", json=False))
    check("0.52 after the registration the study reads the frozen values: a later change in any layer moves neither the usual criteria, "
          "nor the method's settings a command reads, nor the registration, and --why says so",
          usual_for(plan, study)["power_to_refute_when_false"] == (">=", 0.85) and usual_for(plan, study)["coverage_when_true"] == (">=", 0.92)
          and study.expand("{method.cases}", plan) == "400" and study.code_hashes(study.plan()) == code_then and after["registered"]
          and "frozen at the registration (set then by study)" in out.getvalue() and "it would be 0.95" in out.getvalue())
    check("0.52 the writing is not frozen: a registered study reads the result page's and the paper draft's settings as they stand",
          output_settings_of(fac)["paper_draft"]["venue"] == "agu")
    check("0.52 a command that reads a method's setting no layer sets is refused, naming it",
          "`method.unset`, which no layer of the settings sets" in _refusal(study.expand, "{method.unset}", plan))


def _selftest_052_request(tmp: Path, check) -> None:
    """0.52.0: the registration request carries the science settings it froze, and the machine that checks it or records the merge reads
    them from the request: your layer and the study's personal one are on the machine that wrote it, not on that one."""
    st = settings_tool()
    os.environ[st.HOME_VARIABLE] = str(tmp / "home")
    fac = _settings_repo(tmp, "request")
    _layer(tmp / "home" / "settings.yaml", {"criteria": {"power_to_refute_when_false": 0.88}})
    study = _fresh(tmp / "studies", "STUDY-Q")
    study.factory = str(fac)
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    cmd_test(study, A(what="working-data", by="agent:analyst"))
    cmd_request_registration(study, A(by="agent:coordinating", factory=str(fac)))
    manifest = json.loads((study.d / "registration-request" / "manifest.json").read_text())
    evidence = (study.d / "registration-request" / "EVIDENCE.md").read_text()
    here = request_problems(study, "registration", fac)
    (tmp / "home" / "settings.yaml").unlink()  # the machine that runs the required check has no home layer
    elsewhere = request_problems(study, "registration", fac)
    with settings_of_the_request(study, manifest):
        carried = science_settings(study, fac)
    check("0.52 the registration request carries the science settings with their layers, shows them to the person, and is read from the "
          "request on a machine that has not your layer",
          manifest["settings"]["values"]["criteria.power_to_refute_when_false"] == 0.88 and manifest["settings"]["layers"]["criteria.power_to_refute_when_false"] == "you"
          and "- power, at least 0.88: your own value (`criteria.power_to_refute_when_false`)" in evidence and here == [] and elsewhere == []
          and carried["values"]["criteria.power_to_refute_when_false"] == 0.88 and str(study.d) not in SETTINGS_FROM_REQUEST)


def _selftest_052_carried(tmp: Path, check) -> None:
    """0.52.0, after the review: the science settings a registration request carries are bound. Edited after the request was written,
    loosened past the floors, given a method value the layers do not give, or said to come from another layer, they are refused by the
    check of the request in the work tree and by the check of a merged request alike; so are values that are not the ones EVIDENCE.md shows."""
    st = settings_tool()
    os.environ[st.HOME_VARIABLE] = str(tmp / "home")
    fac = _settings_repo(tmp, "carried")
    _layer(tmp / "home" / "settings.yaml", {"criteria": {"power_to_refute_when_false": 0.88}})
    (fac / "settings.yaml").write_text("method:\n  cases: 400\n")
    plan = json.loads(json.dumps(PLAN))
    plan["tests"]["simulation-study"]["command"] += ["--cases", "{method.cases}"]
    study = _fresh(tmp / "studies", "STUDY-C2", plan=plan)
    study.factory = str(fac)
    (study.d / "toy.py").write_text(METHOD_TOY.replace("POWER", "0.9").replace("TESTED", "None"))
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    cmd_test(study, A(what="working-data", by="agent:analyst"))
    cmd_request_registration(study, A(by="agent:coordinating", factory=str(fac)))
    mf = study.d / "registration-request" / "manifest.json"
    kept = mf.read_text()
    clean = request_problems(study, "registration", fac)

    def edited(change, resum: bool = False) -> tuple:
        m = json.loads(kept)
        change(m["settings"])
        if resum:
            m["settings"]["sha256"] = st.sha_of(m["settings"]["values"])
        mf.write_text(json.dumps(m))
        try:
            return "; ".join(request_problems(study, "registration", fac)), "; ".join(request_problems(study, "registration", fac, merged=m))
        finally:
            mf.write_text(kept)
    loose = edited(lambda c: c["values"].update({"criteria.power_to_refute_when_false": 0.10, "criteria.false_confirm_at_edge_max": 0.9}))
    ghost = edited(lambda c: (c["values"].update({"method.cases": 9, "method.ghost": 1}), c["layers"].update({"method.ghost": "study"})), resum=True)
    layer = edited(lambda c: c["layers"].update({"criteria.power_to_refute_when_false": "group"}), resum=True)
    shown_ = edited(lambda c: c["values"].update({"criteria.power_to_refute_when_false": 0.95}), resum=True)
    check("0.52 review H1: the request as written checks out, the home layer's value carried with its layer",
          clean == [] and json.loads(kept)["settings"]["layers"]["criteria.power_to_refute_when_false"] == "you")
    check("0.52 review H1: science settings loosened past the floors in the request are refused, in the work tree and as merged",
          all("`criteria.power_to_refute_when_false` is at least 0.8" in x and "they were edited" in x for x in loose))
    check("0.52 review H1: a method value the layers do not give, and one the plan does not read, are refused, in the work tree and as merged",
          all("`method.cases` = 9 came from the study layer, which here gives 400" in x and "the plan does not read: `method.ghost`" in x for x in ghost))
    check("0.52 review H1: a value said to come from another layer than the one that gives it is refused, in the work tree and as merged",
          all("came from the group layer, which here gives nothing" in x for x in layer))
    check("0.52 review H1: carried values that are not the ones EVIDENCE.md shows are refused, even with their checksum made right",
          all("not the ones its evidence summary shows" in x for x in shown_))


def _selftest_052_method_file(tmp: Path, check) -> None:
    """0.52.0, after the review: a file a command names through `{method.NAME}` is bound by its bytes, as the same word written out is."""
    st = settings_tool()
    os.environ[st.HOME_VARIABLE] = str(tmp / "home")
    fac = _settings_repo(tmp, "method-file")
    (fac / "settings.yaml").write_text("method:\n  cfg: cfg.json\n  cases: 400\n")
    plan = json.loads(json.dumps(PLAN))
    plan["tests"]["simulation-study"]["command"] += ["--cases", "{method.cases}", "{study}/{method.cfg}"]
    study = _fresh(tmp / "studies", "STUDY-M2", plan=plan)
    study.factory = str(fac)
    (study.d / "toy.py").write_text(METHOD_TOY.replace("POWER", "0.9").replace("TESTED", "None"))
    (study.d / "cfg.json").write_text('{"alpha": 0.05}')
    bound = study.code_hashes(study.plan())
    (study.d / "cfg.json").write_text('{"alpha": 0.5}')
    moved = study.code_hashes(study.plan()) != bound
    (study.d / "cfg.json").write_text('{"alpha": 0.05}')
    _to_registration(study, by="human:throwaway-placeholder")
    before = stage_checks(study)[0]["registered"]
    (study.d / "cfg.json").write_text('{"alpha": 0.5}')
    check("0.52 review H2: a file named through {method.NAME} is bound with the code: a change before the registration moves the tests, "
          "and one after it is a change to what was registered",
          "{study}/{method.cfg}" in bound and moved and before and not stage_checks(study)[0]["registered"])


def _selftest_052_group_bounds(tmp: Path, check) -> None:
    """0.52.0, after the review: a group's usual criteria bind its studies as the floors do: a study or a plan may be stricter, never
    looser; a key the group fixed is changed by no layer below, in either direction; the bound is named as the group's."""
    st = settings_tool()
    os.environ[st.HOME_VARIABLE] = str(tmp / "home")
    fac = _settings_repo(tmp, "group-bounds")
    group = fac.parent / "group-settings.yaml"
    _layer(group, {"criteria": {"power_to_refute_when_false": 0.95}})
    _layer(fac / "settings.local.yaml", {"criteria": {"power_to_refute_when_false": 0.97}})
    stricter = st.resolve(fac)
    _layer(fac / "settings.local.yaml", {"criteria": {"power_to_refute_when_false": 0.90}})
    looser = st.resolve(fac)["problems"]
    _layer(group, {"criteria": {"power_to_refute_when_false": 0.95}, "fixed": ["criteria.power_to_refute_when_false"]})
    _layer(fac / "settings.local.yaml", {"criteria": {"power_to_refute_when_false": 0.97}})
    fixed = st.resolve(fac)["problems"]
    check("0.52 review M1: a study may be stricter than its group's criterion, and its value counts; never looser; and a key the group "
          "fixed is changed by no layer below, stricter included",
          not stricter["problems"] and stricter["keys"]["criteria.power_to_refute_when_false"]["value"] == 0.97
          and stricter["keys"]["criteria.power_to_refute_when_false"]["layer"] == "study, personal"
          and any("your group's value" in q and "never looser" in q for q in looser)
          and any("fixed by the group" in q and "stricter or looser" in q for q in fixed))
    (fac / "settings.local.yaml").unlink()
    _layer(group, {"criteria": {"power_to_refute_when_false": 0.85}})
    study = _fresh(tmp / "studies", "STUDY-G")  # its plan requires power at least 0.8
    study.factory = str(fac)
    refused = _refusal(cmd_test, study, A(what="simulation-study", by="agent:analyst"))
    plan = json.loads(json.dumps(PLAN))
    plan["rules"][0]["power_evidence"]["require"][0]["value"] = 0.85
    ok = _fresh(tmp / "studies", "STUDY-G2", plan=plan)
    ok.factory = str(fac)
    cmd_test(ok, A(what="simulation-study", by="agent:analyst"))
    cmd_test(ok, A(what="working-data", by="agent:analyst"))
    cmd_request_registration(ok, A(by="agent:coordinating", factory=str(fac)))
    asked = (ok.d / "registration-request" / "EVIDENCE.md").read_text()
    check("0.52 review M1: a plan looser than its group's criterion is refused; one that meets it goes on, and the request names the bound "
          "as the group's, never the factory's",
          "looser than your group's value, at least 0.85" in refused and "your group's value 0.85" in asked
          and "the factory's usual value 0.85" not in asked and "- power, at least 0.85: your group's value" in asked)


class _OlderStudy:
    """A study whose registration was recorded before factory version 0.52.0: its event holds no `settings`."""
    def last(self, kind, **_):
        return {"kind": kind, "data": {"plan_sha": "x"}} if kind == "registration.recorded" else None


def _selftest_052_older_and_small(tmp: Path, check) -> None:
    """0.52.0, after the review: a study registered before 0.52.0 says its science settings were not frozen; a broken science key in a
    layer does not block a registered study; yes and no stay words; a problem names the layer and the whole path."""
    st = settings_tool()
    os.environ[st.HOME_VARIABLE] = str(tmp / "home")
    check("0.52 review M2: the status of a study registered before 0.52.0 says plainly that its science settings were not frozen",
          "were not frozen: it was registered before factory version 0.52.0" in settings_standing(_OlderStudy()))
    fac = _settings_repo(tmp, "small")
    study = _fresh(tmp / "studies", "STUDY-S")
    study.factory = str(fac)
    _to_registration(study, by="human:throwaway-placeholder")
    _layer(tmp / "home" / "settings.yaml", {"criteria": {"power_to_refute_when_false": 0.5}})
    still = usual_for(study.plan(), study)["power_to_refute_when_false"] == (">=", 0.8)
    problems = st.resolve(fac)["problems"]
    check("0.52 review L1, L2: a science key past a floor in a layer no longer read does not block a registered study; the problem names "
          "the layer and the whole path of its file",
          still and "frozen as its registration recorded" in str(settings_standing(study))
          and any(f"the you layer, {tmp / 'home' / 'settings.yaml'}: `criteria.power_to_refute_when_false`" in q for q in problems))
    _layer(tmp / "home" / "settings.yaml", {"method": {"region": "NO"}})
    (tmp / "home" / "settings.yaml").write_text("method:\n  region: NO\n  on: yes\n  wet: true\n")
    got = st.values_of(st.resolve(fac))
    check("0.52 review L3: a method's value spelled yes, no, on or off stays a word; only true and false are true and false",
          got["method.region"] == "NO" and got["method.on"] == "yes" and got["method.wet"] is True)


def _selftest_0551_why_group_bound(tmp: Path, check) -> None:
    """0.55.1 (the tailoring guide): `settings --why` on a usual criterion the group bounds, with a stricter value set below the group,
    names the group's value as the bound that value keeps, and never names the layer in force as overridden."""
    st = settings_tool()
    home = tmp / "home"
    os.environ[st.HOME_VARIABLE] = str(home)
    fac = _settings_repo(tmp, "why-bound")
    _layer(fac.parent / "group-settings.yaml", {"criteria": {"power_to_refute_when_false": 0.90}})
    _layer(home / "settings.yaml", {"criteria": {"power_to_refute_when_false": 0.95}})
    said = "\n".join(st.why(st.resolve(fac), "criteria.power_to_refute_when_false"))
    check("0.55.1 settings --why: a stricter value below the group's bound is in force, the group's value is named as the bound it keeps, "
          "and the layer in force is not said to be overridden",
          said.splitlines()[0] == "criteria.power_to_refute_when_false = 0.95" and "set by: you" in said
          and "also set by group" in said and "to 0.9, the group's bound" in said
          and "which the value in force keeps" in said and "also set by you" not in said)
    _layer(fac / "settings.yaml", {"criteria": {"power_to_refute_when_false": 0.92}})
    said = "\n".join(st.why(st.resolve(fac), "criteria.power_to_refute_when_false"))
    check("0.55.1 settings --why: with two layers below the group's bound, the higher counts, the lower is overridden, the group's value is the bound",
          "set by: study" in said and "also set by you" in said and "to 0.95, which the layer above overrides" in said
          and "to 0.9, the group's bound" in said and "also set by study" not in said)


ROUND_052 = (_selftest_052_layers, _selftest_052_command, _selftest_052_frozen, _selftest_052_request, _selftest_052_carried,
             _selftest_052_method_file, _selftest_052_group_bounds, _selftest_052_older_and_small, _selftest_0551_why_group_bound)


# ---- factory version 0.53.0: the library (round 2 of the owner's decision 29) ----------------------------------------------------
# Crossref's answer for a DOI, in the shape its REST API gives (api.crossref.org/works/<doi>), for a made-up DOI under Crossref's test
# prefix. The network refused api.crossref.org where this was written, so it is written in that shape, not captured; the online path is
# tested with it, the offline path with the network itself or a refusal.
CROSSREF_ANSWER = {"status": "ok", "message-type": "work", "message": {
    "DOI": "10.5555/gain-2019", "type": "journal-article", "title": ["The gain of a second sensor against a reference"],
    "author": [{"given": "Ana", "family": "Okafor", "sequence": "first"}, {"given": "Lee", "family": "Brandt", "sequence": "additional"},
               {"name": "The Sensor Consortium", "sequence": "additional"}],
    "issued": {"date-parts": [[2019, 4, 2]]}, "container-title": ["Journal of Instruments"], "volume": "12", "page": "101-118",
    "updated-by": [{"type": "correction", "DOI": "10.5555/gain-2019-corr", "updated": {"date-parts": [[2020, 1, 5]]}}]}}


def _no_network(path: str) -> dict:
    raise OSError("no network in the self-test")


def _svg_stand_in(src: Path, dest: Path) -> bool:
    """A stand-in for the tool that converts an SVG figure to PDF for the LaTeX: it writes a file in the PDF's place, so that no self-test
    depends on rsvg-convert, inkscape or the like being installed."""
    objs = [b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[3 0 R]/Count 1>>", b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 180]>>"]
    body, at = b"%PDF-1.4\n", []
    for n, o in enumerate(objs, 1):  # one empty page, its cross-reference table exact, so that LaTeX includes it where TeX is installed
        at.append(len(body))
        body += f"{n} 0 obj".encode() + o + b"endobj\n"
    xref = len(body)
    body += b"xref\n0 4\n0000000000 65535 f \n" + b"".join(f"{a:010d} 00000 n \n".encode() for a in at)
    Path(dest).write_bytes(body + b"trailer<</Size 4/Root 1 0 R>>\nstartxref\n" + str(xref).encode() + b"\n%%EOF\n")
    return True


def _crossref_stand_in(retracted=()):
    """Crossref as the library asks it: a work's record (CROSSREF_ANSWER, its DOI and, for another DOI, its title made its own), and the
    query for the notices that update a DOI, which holds a retraction notice for each DOI in `retracted`."""
    def fetch(path: str) -> dict:
        if path.startswith("works?"):
            doi = urllib.parse.unquote(path.split("updates:", 1)[1].split("&")[0]).lower()
            items = [{"DOI": doi + "-retraction", "type": "retraction", "update-to": [{"DOI": doi, "type": "retraction", "source": "retraction-watch"}]}] \
                if doi in retracted else []
            return {"status": "ok", "message-type": "work-list", "message": {"items": items}}
        doi = urllib.parse.unquote(path.split("works/", 1)[1]).lower()
        a = copy_of(CROSSREF_ANSWER)
        a["message"]["DOI"] = doi
        if doi != "10.5555/gain-2019":
            a["message"]["title"] = [f"Another work on the gain ({doi})"]
        return a
    return fetch


def _lib(study: Study | None, what: str, **k) -> A:
    return A(what_to_add=what, study=str(study.d) if study else None, by=k.pop("by", "agent:analyst"), **k)


def _selftest_053_add(tmp: Path, check) -> None:
    """0.53.0: `library add` is the only way in: the DOI read where there is network and said where there is none, a duplicate refused,
    the origin recorded, a file's full text kept in your library and never in the study."""
    global DOI_FETCH
    os.environ["SCIENCE_FACTORY_HOME"] = str(tmp / "home")
    study = _fresh(tmp / "studies", "STUDY-L")
    lib = Library.of_study(study.d)

    def offline(doi):
        raise OSError("Tunnel connection failed: 403 Forbidden")
    DOI_FETCH = offline
    try:
        said = _refusal(library_add, _lib(study, "https://doi.org/10.5555/GAIN-2019", role="comparison"))
        check("0.53 add, offline: with no network and no metadata given, the DOI that could not be read is said, and nothing is added",
              "the DOI could not be read (Tunnel connection failed: 403 Forbidden)" in said and "--title" in said and not lib.entries())
        library_add(_lib(study, "doi:10.5555/gain-2019", role="comparison", title="The gain of a second sensor against a reference",
                         authors="Okafor, Ana; Brandt, Lee", year=2019))
        e = lib.find("10.5555/gain-2019")
        check("0.53 add, offline: the entry records that the DOI could not be read, its metadata as given, its origin (found by the agent), "
              "its proposed role not confirmed, and its retraction not checked",
              e is not None and e["id"] == "okafor2019" and e["doi"] == "10.5555/gain-2019" and e["metadata"]["from"] == "given by whoever added it"
              and "403" in e["metadata"]["doi_not_read"] and e["origin"]["kind"] == "found" and e["origin"]["by"] == "agent:analyst"
              and e["role"]["is"] == "comparison" and e["role"]["confirmed"] is None and e["role"]["history"][0]["kind"] == "proposed"
              and e["retraction"]["status"] == "not checked" and e["retraction"]["checked"] is None)
        check("0.53 add: a duplicate is refused, by its DOI in any form",
              "already holds this work as okafor2019" in _refusal(library_add, _lib(study, "10.5555/Gain-2019", role="data", title="x y", authors="A, B", year=2019)))
        check("0.53 add: in a study a role is proposed when the work is added, and a role never goes in your library",
              "has a role, proposed when it is added" in _refusal(library_add, _lib(study, "10.5555/other", title="x y", authors="A, B", year=2019))
              and "never in your library" in _refusal(library_add, _lib(None, "10.5555/other", role="data", title="x y", authors="A, B", year=2019)))
        check("0.53 add: a seeded origin is left for `library seed`, a later round",
              "library seed" in _refusal(library_add, _lib(study, "10.5555/other", role="data", origin="seeded", title="x y", authors="A, B", year=2019)))
    finally:
        DOI_FETCH = _no_network
    # online, from an answer in Crossref's shape
    DOI_FETCH = _crossref_stand_in(retracted=("10.5555/gain-2021",))
    try:
        other = _fresh(tmp / "studies", "STUDY-L2")
        library_add(_lib(other, "10.5555/gain-2019", role="method", told_by="the scientist", in_words="please add the Okafor gain paper"))
        e = Library.of_study(other.d).find("okafor2019")
        check("0.53 add, online: the title, the authors (a consortium too), the year and where it appeared are read from the DOI's record; "
              "a correction is no retraction, and the date it was checked is kept",
              e is not None and e["title"] == "The gain of a second sensor against a reference"
              and e["authors"] == ["Okafor, Ana", "Brandt, Lee", "The Sensor Consortium"] and e["year"] == 2019
              and e["where"] == "Journal of Instruments 12 101-118" and e["metadata"]["from"] == "the DOI, read from Crossref"
              and e["retraction"]["status"] == "not retracted" and e["retraction"]["checked"] == now()[:10]
          and e["journal"] == "Journal of Instruments" and e["volume"] == "12" and e["pages"] == "101-118")
        check("0.53 add: a work the scientist asked for is added by the scientist, told the agent, in their words",
              e["origin"]["kind"] == "added" and e["origin"]["told_by"] == "the scientist" and e["origin"]["standing"] == "told the agent")
        check("0.53 add, online: a retracted work does not enter the library",
              "is retracted" in _refusal(library_add, _lib(other, "10.5555/gain-2021", role="comparison")) and Library.of_study(other.d).find("10.5555/gain-2021") is None)
    finally:
        DOI_FETCH = _no_network
    # a file: unpublished work, its full text in your library, never in the study
    pdf = tmp / "draft-of-mine.pdf"
    pdf.write_bytes(b"%PDF-1.4 an unpublished draft\n")
    check("0.53 add, a file: a file with no DOI is added as unpublished only when it says so",
          "--unpublished" in _refusal(library_add, _lib(study, str(pdf), by="human:throwaway-placeholder", role="context", title="A draft on two sensors",
                                                       authors="Writer, Some", year=2026)))
    library_add(_lib(study, str(pdf), by="human:throwaway-placeholder", role="context", title="A draft on two sensors", authors="Writer, Some",
                     year=2026, unpublished=True))
    e = lib.find("writer2026")
    kept = tmp / "home" / "library" / str((e or {}).get("full_text", {}).get("file"))
    check("0.53 add, a file: an unpublished work gets a stable id (the file's checksum), its origin is the scientist's, and its full "
          "text is kept in your library, on this machine, never in the study",
          e is not None and e["stable_id"] == "sha256:" + sha_file(pdf) and e["doi"] is None and e["origin"]["kind"] == "added"
          and kept.is_file() and kept.read_bytes() == pdf.read_bytes() and Library.yours().find("sha256:" + sha_file(pdf)) is not None
          and not any(f.suffix == ".pdf" for f in study.d.rglob("*")))
    check("0.53 add: what is neither a DOI nor a file is refused",
          "neither a DOI" in _refusal(library_add, _lib(study, "not-a-thing", role="data")))
    check("0.53 sf.py library: the command parses `library add <doi>` with its options",
          build_parser().parse_args(["library", "add", "10.5555/x", "--study", "s", "--by", "agent:a", "--model", "m", "--role", "data",
                                     "--passage-at", "p. 3", "--passage", "words", "--no-lookup"]).what == "add")


def _selftest_053_roles_and_file(tmp: Path, check) -> None:
    """0.53.0: a role proposed by an agent and confirmed as the scientist told the agent; the file edited by hand is seen."""
    os.environ["SCIENCE_FACTORY_HOME"] = str(tmp / "home")
    study = _fresh(tmp / "studies", "STUDY-R")
    _in_library(study, PAPER_LIBRARY)
    lib = Library.of_study(study.d)
    check("0.53 role: a person's typed confirmation is refused; it is their word to the agent",
          "their word to the agent" in _refusal(library_role, A(id="foster2011", role="comparison", study=str(study.d), by="human:throwaway-placeholder")))
    library_role(A(id="foster2011", role="comparison", study=str(study.d), by="agent:analyst", told_by="the scientist",
                   in_words="Foster and Rahmstorf is a comparison, not our method"))
    r = lib.find("foster2011")["role"]
    check("0.53 role: the scientist's confirmation is recorded in their words, with the standing told the agent, beside the agent's proposal",
          r["is"] == "comparison" and r["proposed"]["role"] == "method" and r["confirmed"]["standing"] == "told the agent"
          and r["confirmed"]["said"] == "Foster and Rahmstorf is a comparison, not our method")
    check("0.53 role: an agent proposes no other role over the scientist's",
          "proposes no other role" in _refusal(library_role, A(id="foster2011", role="background", study=str(study.d), by="agent:analyst")))
    text = lib.path.read_text()
    lib.path.write_text(text.replace("Hydrological testing of models", "Hydrological testing of models, edited"))
    check("0.53 file: a study's library edited by hand is refused wherever it is read",
          "edited by hand" in _refusal(library_list, A(study=str(study.d), json=False))
          and any("edited by hand" in q for q in plan_published_problems([{"library": "klemes1986", "says": "a split-sample test checks"}], study)))
    lib.path.write_text(text)
    check("0.53 passage: a passage longer than a short located passage is refused",
          "at most 60 words" in _refusal(library_passage, A(id="klemes1986", study=str(study.d), by="agent:analyst", at="p. 2", text="word " * 61)))
    library_passage(A(id="klemes1986", study=str(study.d), by="agent:analyst", at="p. 2", text="the split-sample test"))
    check("0.53 passage: a passage added through the tool keeps its location and checksum",
          lib.find("klemes1986")["passages"][0]["sha256"] == passage_sha("the split-sample test"))


def _selftest_053_plan(tmp: Path, check) -> None:
    """0.53.0: a plan's `published` names entries of the study's library; a retracted one is refused."""
    os.environ["SCIENCE_FACTORY_HOME"] = str(tmp / "home")
    study = _fresh(tmp / "studies", "STUDY-PL")
    _in_library(study, PAPER_LIBRARY[:1])
    old = [{"cite": "Foster and Rahmstorf (2011)", "link": "https://doi.org/10.5555/fr2011", "says": "the noise is not AR(1) here"}]
    check("0.53 plan: a `published` citation that names no library entry is refused, saying how a work enters",
          any("sf.py library add" in q for q in plan_published_problems(old, study))
          and any("names no entry of the study's library" in q for q in plan_published_problems([{"library": "nobody2020", "says": "it says this"}], study)))
    check("0.53 plan: a `published` that names the library's entries passes, and so do none_found and no_search",
          not plan_published_problems([{"library": "foster2011", "says": "the noise is not AR(1) here"}], study)
          and not plan_published_problems({"none_found": "searched the journals for the gain"}, study))
    lib = Library.of_study(study.d)
    entries = lib.entries()
    entries[0]["retraction"] = {"status": "retracted", "checked": "2026-12-01", "how": "Crossref's record of the DOI: a retraction notice"}
    lib.save(entries, "agent:analyst", "selftest-model", "the self-test sets what Crossref said")
    plan = study.plan()
    plan["published"] = [{"library": "foster2011", "says": "the noise is not AR(1) here"}]
    study.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
    check("0.53 plan: a plan that names a retracted work is refused by the plan check",
          any("is retracted" in q for q in check_plan(study.plan(), study)))


def _selftest_053_draft(tmp: Path, check) -> None:
    """0.53.0: the paper draft takes its citations from the study's library; a work relied on must be cited; a contradicting one discussed
    in the Discussion; a retracted work and a passage that no longer holds are refused."""
    os.environ["SCIENCE_FACTORY_HOME"] = str(tmp / "home")
    study = _paper_study(tmp)
    out = tmp / "paper-drafts" / "STUDY-PD"
    w = copy_of(PAPER_WORDS_GOOD)
    w["methods"] = "We estimated the gain with a 95 percent interval, in the spirit of the split-sample test of [@klemes1986]."
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "no-method", w)))
    check("0.53 draft: words that leave out a work the analysis relied on (role method) are refused, naming it and where it goes",
          "@foster2011 (Foster and Rahmstorf (2011)) is a work the analysis relied on (role method): cite it, in Methods" in said
          and not (out / "draft.md").is_file())
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "good", PAPER_WORDS_GOOD)))
    check("0.53 draft: words that cite it are taken" + (f" (said: {said[:200]})" if said else ""), not said and (out / "draft.md").is_file())
    check("0.53 draft --check: the draft as written holds to the library when the work relied on is in a paragraph",
          not _refusal(cmd_paper_draft, study, A(by="agent:writer", check=True)))
    # a contradicting work: only in the evidence list, then discussed
    library_add(_lib(study, "10.5555/against", role="contradicts", title="The gain is larger than one", authors="Ruiz, Mar", year=2020, no_lookup=True))
    _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "good2", PAPER_WORDS_GOOD)))
    md = (out / "draft.md").read_text()
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", check=True))
    check("0.53 draft --check: a contradicting work only in the notes for the authors is not discussed, and is refused",
          "Discuss Ruiz (2020)" in (out / NOTES_FILE).read_text() and "Ruiz (2020) (ruiz2020) contradicts the result and is not discussed" in said)
    head, tex_head = "\n\n## 6 Conclusions", "\\section{Conclusions}"
    tx = (out / "draft.tex").read_text()
    engaged = "Our estimate is smaller than that of Ruiz (2020), whose interval is narrower; the two records differ in their reference."
    (out / "draft.md").write_text(md.replace(head, "\n\n" + engaged + head))
    (out / "draft.tex").write_text(tx.replace(tex_head, engaged.replace("Ruiz (2020)", "\\citet{ruiz2020}") + "\n\n" + tex_head))
    check("0.53 draft --check: discussed in a paragraph of the Discussion, it passes",
          not _refusal(cmd_paper_draft, study, A(by="agent:writer", check=True)))
    (out / "draft.md").write_text(md.replace(head, "\n\nRuiz (2020) and Nobody et al. (2018) differ, and so does (Somebody, 2015)." + head))
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", check=True))
    check("0.53 draft --check: a citation in the scientist's text that names no library entry is refused (in a sentence and in parentheses)",
          "Nobody et al. (2018) names no entry" in said and "(Somebody, 2015) names no entry" in said and "(January" not in said)
    # a retracted work cited, and a passage whose words were changed after the tool wrote them
    lib = Library.of_study(study.d)
    entries = lib.entries()
    next(e for e in entries if e["id"] == "ruiz2020")["retraction"] = {"status": "retracted", "checked": "2026-12-01", "how": "Crossref's record"}
    lib.save(entries, "agent:analyst", "selftest-model", "the self-test sets what Crossref said")
    (out / "draft.md").write_text(md.replace(head, "\n\nOur estimate is smaller than that of Ruiz (2020)." + head))
    check("0.53 draft --check: a retracted work cited is refused",
          "ruiz2020: the work is retracted" in _refusal(cmd_paper_draft, study, A(by="agent:writer", check=True)))
    entries = lib.entries()
    next(e for e in entries if e["id"] == "foster2011")["passages"][0]["text"] = "the residuals are AR(1)"
    lib.save(entries, "agent:analyst", "selftest-model", "the self-test sets what Crossref said")
    check("0.53 draft: a passage whose words no longer match its checksum refuses the draft",
          "passage 1 (section 2) does not match its checksum" in _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True)))


def _selftest_053_your_text(tmp: Path, check) -> None:
    """0.53.0: where your library holds a work's text, a passage relied on is in it; `library check` asks the DOI again for retraction."""
    global DOI_FETCH
    os.environ["SCIENCE_FACTORY_HOME"] = str(tmp / "home")
    text = tmp / "okafor-2019.txt"
    text.write_text("Introduction.\nThe gain of the second sensor was 1.03 against the refer-\nence, with degraded readings removed.\n")
    library_add(_lib(None, str(text), doi="10.5555/gain-2019", title="The gain of a second sensor against a reference",
                     authors="Okafor, Ana; Brandt, Lee", year=2019, no_lookup=True))
    study = _fresh(tmp / "studies", "STUDY-T")
    said = _refusal(library_add, _lib(study, "10.5555/gain-2019", role="comparison", no_lookup=True,
                                      passage_at=["section 1"], passage=["The gain of the second sensor was 1.30"]))
    check("0.53 passage: a passage that is not in the work's text in your library is refused",
          "is not in the text of the work in your library" in said and not Library.of_study(study.d).entries())
    said = _refusal(library_add, _lib(study, "10.5555/gain-2019", role="comparison", no_lookup=True,
                                      passage_at=["section 1"], passage=["The gain of the second sensor was 1.03 against the reference"]))
    e = Library.of_study(study.d).find("okafor2019")
    check("0.53 passage: a passage in the text (a word broken at a line end read whole) is taken, with the metadata from your library"
          + (f" (said: {said[:160]})" if said else ""),
          not said and e is not None and e["metadata"]["from"] == "your library" and e["full_text"]["in_your_library"] is True)
    DOI_FETCH = _crossref_stand_in(retracted=("10.5555/gain-2019",))
    try:
        said = _refusal(library_check, A(study=str(study.d), no_lookup=False, by="agent:analyst"))
    finally:
        DOI_FETCH = _no_network
    e = Library.of_study(study.d).find("okafor2019")
    check("0.53 check: asked again, a DOI now retracted is recorded with the date checked, and the library check refuses it",
          "the work is retracted" in said and e["retraction"]["status"] == "retracted" and e["retraction"]["checked"] == now()[:10])


def _selftest_053_review_draft(tmp: Path, check) -> None:
    """0.53.0, after the review: `paper-draft --check` reads draft.md, draft.tex and references.bib, the References and the headings
    included; the analyst's prose may cite no author and year the library lacks; a contradicting work is discussed, not named."""
    global DOI_FETCH
    os.environ["SCIENCE_FACTORY_HOME"] = str(tmp / "home")
    study = _paper_study(tmp)
    out = tmp / "paper-drafts" / "STUDY-PD"
    for name, change in (("an author and year the library lacks", lambda w: w.update(methods=w["methods"] + " A larger gain was reported by Nobody (2011).")),
                         ("a work cited by the wrong authors for its year", lambda w: w.update(methods=w["methods"] + " The noise was studied by Foster (2011).")),
                         ("a DOI the library lacks", lambda w: w.update(results=w["results"] + " See doi:10.9999/fake for more."))):
        w = copy_of(PAPER_WORDS_GOOD)
        change(w)
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, f"r{len(name)}", w)))
        check(f"0.53 review H4: the analyst's words that cite {name} are refused", "names no entry of the study's library" in said)
    cmd_paper_draft(study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "good", PAPER_WORDS_GOOD)))
    md, tx, bib = ((out / n).read_text() for n in ("draft.md", "draft.tex", "references.bib"))

    def refused_with(name, text):
        (out / name).write_text(text)
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", check=True))
        (out / name).write_text({"draft.md": md, "draft.tex": tx, "references.bib": bib}[name])
        return said
    check("0.53 review H1: --check reads draft.tex: a \\citep of a key the library lacks, and an author and year in its words, are refused",
          "@nobody2020 names no entry" in refused_with("draft.tex", tx.replace("\\section{Conclusions}", "As \\citep{nobody2020} found.\n\n\\section{Conclusions}"))
          and "Nobody (2019) names no entry" in refused_with("draft.tex", tx.replace("\\section{Conclusions}", "Nobody (2019) disagrees.\n\n\\section{Conclusions}")))
    check("0.53 review H1: --check reads references.bib: an entry the library lacks, and a DOI that is not the entry's, are refused",
          "@nobody2020 names no entry" in refused_with("references.bib", bib + "\n@article{nobody2020,\n  title = {{A larger gain}},\n  year = {2020}\n}\n")
          and "gives the DOI 10.9999/fake" in refused_with("references.bib", bib.replace("https://doi.org/10.5555/fr2011", "https://doi.org/10.9999/fake")))
    check("0.53 review H2: the References are read: an item the tool did not write, and a second References section, are refused",
          "is not a reference the tool wrote" in refused_with("draft.md", md.replace("## References\n\n", "## References\n\n- Nobody, A. (2020). A larger gain. <https://doi.org/10.9999/fake>\n"))
          and "a second References section" in refused_with("draft.md", md.replace("## 2 Data", "## References\n\nNobody (2020) found more.\n\n## 2 Data")))
    forms = ["As shown by Nobody et al., 2020, the gain is larger.", "Larger (Nobody et al. 2020, 2021).", "Nobody (2020, p. 4) found more.",
             "Nobody [2020] found more.", "The data are at 10.9999/fake here.", "See arXiv:2001.01234 for more.", "May et al. (2019) found more.",
             "*Nobody (2020) found more, in italics.*", "### As Nobody (2020) found"]
    missed = [f for f in forms if "names no entry" not in refused_with("draft.md", md.replace("## 2 Data", f + "\n\n## 2 Data"))]
    check("0.53 review M6: --check reads more forms of a citation: et al. without parentheses, two years, a page, square brackets, a bare "
          "DOI, an arXiv id, an author named like a month, an italic paragraph, a heading" + (f" (missed: {missed})" if missed else ""), not missed)
    # a contradicting work: named is not discussed
    library_add(_lib(study, "10.5555/against", role="contradicts", title="The gain is larger than one", authors="Ruiz, Mar", year=2020, no_lookup=True))
    cmd_paper_draft(study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "good3", PAPER_WORDS_GOOD)))
    md, tx = (out / "draft.md").read_text(), (out / "draft.tex").read_text()
    head, tex_head = "\n\n## 6 Conclusions", "\\section{Conclusions}"
    evidence = next(ln for ln in (out / NOTES_FILE).read_text().splitlines() if ln.startswith("- Discuss Ruiz"))[2:]
    named = [p for p in ("Others report larger gains (Ruiz, 2020).", "See also Ruiz (2020).", "We do not discuss Ruiz (2020) here.", "[@ruiz2020]", evidence)
             if "is not discussed" not in refused_with("draft.md", md.replace(head, "\n\n" + p + head))]
    check("0.53 review M1: a contradicting work only named in the Discussion (a passing mention, a bare key, the tool's own line) is not "
          "discussed" + (f" (passed: {named})" if named else ""), not named)
    check("0.53 review M1: the referee's task asks whether each contradicting work is discussed or only named",
          "Ruiz (2020) as contradicting the result" in (out / "referee-task.md").read_text())
    # retraction asked again before a draft and at --check
    DOI_FETCH = _crossref_stand_in(retracted=("10.5555/fr2011",))
    try:
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True))
    finally:
        DOI_FETCH = _no_network
    check("0.53 review H3: before a paper draft each DOI is asked again, and a work relied on that is now retracted refuses the draft",
          "foster2011: the work is retracted" in said and Library.of_study(study.d).find("foster2011")["retraction"]["status"] == "retracted")


def _selftest_053_review_library(tmp: Path, check) -> None:
    """0.53.0, after the review: the library held to the study log and bound by the request; retraction never reported as checked when it
    could not be; roles kept with their history; passages capped per work; full texts kept out of the repository; a plan's `says`."""
    global DOI_FETCH
    os.environ["SCIENCE_FACTORY_HOME"] = str(tmp / "home")
    study = _fresh(tmp / "studies", "STUDY-RL")
    _in_library(study, PAPER_LIBRARY)
    lib = Library.of_study(study.d)
    ev = [e for e in study.events() if e["kind"] == "library.written"]
    check("0.53 review M3: every write of a study's library is in the study log, with who and what changed",
          len(ev) == 2 and ev[0]["data"]["what"].startswith("added foster2011") and ev[-1]["data"]["entries_sha"] == yaml.safe_load(lib.path.read_text())["written"])
    data = yaml.safe_load(lib.path.read_text())
    data["entries"][0]["role"]["is"] = "background"
    data["written"] = entries_sha(data["entries"])
    kept = lib.path.read_text()
    lib.path.write_text(yaml.safe_dump(data, sort_keys=False))
    check("0.53 review M3: a hand edit with its checksum worked out again is a library change the study log does not hold, and is refused",
          "a change the study log does not" in _refusal(library_list, A(study=str(study.d), json=False)))
    lib.path.write_text(kept)
    plan = study.plan()
    plan["published"] = [{"library": "foster2011", "says": "the noise is not AR(1) here"}]
    study.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    cmd_test(study, A(what="working-data", by="agent:analyst"))
    cmd_request_registration(study, A(by="agent:coordinating"))
    asked = (study.d / "registration-request" / "EVIDENCE.md").read_text()
    check("0.53 review M3, H3: the request to register binds the study's library and shows each cited work's retraction status, said plainly "
          "when it could not be checked",
          json.loads((study.d / "registration-request" / "manifest.json").read_text())["library"] == sha_file(lib.path)
          and "retraction not checked" in asked)
    library_passage(A(id="klemes1986", study=str(study.d), by="agent:analyst", at="p. 2", text="the split-sample test"))
    check("0.53 review M3: a library changed after the request no longer matches it",
          any("library" in q for q in request_problems(study, "registration", FACTORY)))
    import io
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        code = library_check(A(study=str(study.d), no_lookup=False, by="agent:analyst"))
    check("0.53 review H3: with no network the library check says that retraction could not be checked and how old the last check is, "
          "never that all is well", code == 1 and "could not be checked now" in said.getvalue() and "retraction not checked" in said.getvalue())
    DOI_FETCH = _crossref_stand_in(retracted=("10.5555/fr2011",))
    try:
        gone = retracted_now(study, study.plan())
    finally:
        DOI_FETCH = _no_network
    check("0.53 review H3: at the registration each work the plan cites is asked again, and one now retracted is refused",
          gone and "foster2011, which the plan cites, is retracted" in gone[0])
    # roles
    check("0.53 review M2: an agent cannot move a work out of a role the analysis relied on, or out of contradicts, without the scientist's word",
          "only on the scientist's word" in _refusal(library_role, A(id="foster2011", role="background", study=str(study.d), by="agent:analyst")))
    library_role(A(id="klemes1986", role="contradicts", study=str(study.d), by="agent:analyst", told_by="the scientist", in_words="Klemes argues against us"))
    library_role(A(id="klemes1986", role="background", study=str(study.d), by="agent:analyst", told_by="the scientist", in_words="no, only background after all"))
    h = lib.find("klemes1986")["role"]["history"]
    check("0.53 review M2: a role keeps its history, each proposal and confirmation in order", [x["kind"] for x in h] == ["proposed", "confirmed", "confirmed"]
          and [x["role"] for x in h] == ["context", "contradicts", "background"])
    # passages
    check("0.53 review M5: passages count words as runs of letters, so a join by an invisible character is no single word",
          "at most 60 words" in _refusal(library_passage, A(id="klemes1986", study=str(study.d), by="agent:analyst", at="p. 3", text="\u200b".join(["word"] * 70))))
    for n in range(5):
        library_passage(A(id="klemes1986", study=str(study.d), by="agent:analyst", at=f"p. {n + 4}", text=" ".join([f"w{n}x{i}" for i in range(58)])))
    check("0.53 review M5: the passages of one work add up to a fair quotation at most",
          "add up to at most 300 words" in _refusal(library_passage, A(id="klemes1986", study=str(study.d), by="agent:analyst", at="p. 9",
                                                                        text=" ".join(f"z{i}" for i in range(58)))))
    # full texts out of the repository
    inside_file = study.d / "paper.pdf"
    inside_file.write_bytes(b"%PDF-1.4 a paper\n")
    check("0.53 review M4: a full text inside the study is refused, never copied in or left beside the study's library",
          "inside the study's repository" in _refusal(library_add, _lib(study, str(inside_file), role="data", doi="10.5555/inside", title="A paper", authors="In, Side", year=2020)))
    inside_file.unlink()
    os.environ["SCIENCE_FACTORY_HOME"] = str(study.d / ".home")
    try:
        said = _refusal(library_add, _lib(study, "10.5555/home", role="data", title="Home", authors="Home, A", year=2020, no_lookup=True))
    finally:
        os.environ["SCIENCE_FACTORY_HOME"] = str(tmp / "home")
    check("0.53 review M4: your library inside the study's repository is refused", "is inside the study's repository" in said)
    check("0.53 review M8: a plan's `says` that cites another work, or runs past a sentence or two, is refused",
          any("names no entry" in q for q in plan_published_problems([{"library": "foster2011", "says": "as Nobody (2020) showed, the noise is AR(1)"}], study))
          and any("at most 60 words" in q for q in plan_published_problems([{"library": "foster2011", "says": "word " * 61}], study)))
    check("0.53 review L3: a key keeps the letters of a name with accents (Müller as muller)", entry_key(["Müller, Anna"], 2019, set()) == "muller2019")
    two = [{"id": "foster2011", "authors": ["Foster, G.", "Rahmstorf, S."], "year": 2011}, {"id": "foster2011a", "authors": ["Foster, G.", "Rahmstorf, S."], "year": 2011}]
    check("0.53 review L2: two works cited the same way take a letter after the year",
          [cited_forms(e, two)[0] for e in two] == ["Foster and Rahmstorf (2011a)", "Foster and Rahmstorf (2011b)"])


ROUND_053 = (_selftest_053_add, _selftest_053_roles_and_file, _selftest_053_plan, _selftest_053_draft, _selftest_053_your_text,
             _selftest_053_review_draft, _selftest_053_review_library)


# ---- factory version 0.54.0: the writer -------------------------------------------------------------------------------------------
FIGURE_SCRIPT = ("# /// script\n# requires-python = \">=3.11\"\n# dependencies = [\"matplotlib\"]\n# ///\nimport json, sys\nimport matplotlib\n"
                 "matplotlib.use('Agg')\nimport matplotlib.pyplot as plt\nd = json.load(open(sys.argv[1]))\n"
                 "vals = [x for s in d['sources'] for x in s['values'].values() if isinstance(x, (int, float))]\n"
                 "fig, ax = plt.subplots()\nax.plot(range(len(vals)), vals)\n"
                 "ax.set_title(' '.join(sorted(k for s in d['sources'] for k in s['values'])))\nfig.savefig(sys.argv[2])\n")
FIGURE_PLAN_GOOD = {"figures": [
    {"id": "the-result", "message": "The gain sits well above nothing, with an interval that still reaches below zero.",
     "sources": [{"record": "output-records/held-out.json", "fields": ["gain.estimate", "gain.ci_low", "gain.ci_high"]}],
     "draw": {"panels": [{"title": "The gain on the withheld year", "x_label": "gain, times the reference", "marks": [
         {"kind": "interval", "estimate": "gain.estimate", "low": "gain.ci_low", "high": "gain.ci_high", "label": "95 percent interval"},
         {"kind": "reference", "x": 0, "color": "grey", "style": "dashed"}]}]}},
    {"id": "where-it-sits", "message": "The interval is wide beside the share the split-sample test holds out.",
     "sources": [{"record": "output-records/held-out.json", "fields": ["gain.ci_low", "gain.ci_high"]},
                 {"work": "klemes1986", "passage": "p. 13", "numbers": {"share": 30}}],
     "draw": {"panels": [{"title": "The interval beside the share kept back", "x_label": "value", "marks": [{"kind": "categories", "items": [
         {"x": "gain.ci_low", "label": "low end of the interval"}, {"x": "gain.ci_high", "label": "high end of the interval"},
         {"x": "share", "label": "share kept back, percent", "color": "grey"}]}]}]}},
    {"id": "coverage", "message": "Simulations with the gain known covered it often enough to trust the interval.",
     "sources": [{"record": "output-records/simulation-study.json", "fields": ["estimates.e.coverage_when_true"]}],
     "draw": {"panels": [{"title": "Coverage in the simulations: {estimates.e.coverage_when_true}", "y_label": "coverage", "marks": [
         {"kind": "reference", "y": "estimates.e.coverage_when_true", "label": "coverage when the gain is known"}]}]}}]}
FIGURE_PLAN_FREE = {"figures": [{k: v for k, v in f.items() if k != "draw"} | {"script": f"figure-scripts/{f['id']}.py"}
                                for f in FIGURE_PLAN_GOOD["figures"]]}
PLAN_WORDS_GOOD = dict(PAPER_WORDS_GOOD, methods="We estimated the gain with its interval, in the spirit of the split-sample test of "
                       "[@klemes1986]. The interval was widened for autocorrelation as @foster2011 proposed.", results=(
    "Figure 1 shows the gain of the toy method on the withheld year: 0.26 times the reference (95 percent interval -0.13 to 0.64).\n\n"
    "Figure 2 sets that interval beside the 30 percent share a split-sample test keeps back [@klemes1986]; the interval spans both signs.\n\n"
    "Figure 3 gives the coverage the simulations measured before any withheld value was read, which met the bound fixed in advance."))


ROLES_GOOD = {"works": {
    "foster2011": {"role": "method", "why": "Its ARMA(1,1) correction widens our interval.",
                   "concludes": {"says": "The noise of these records is better taken as ARMA(1,1) than AR(1).", "passage": "section 2", "direction": "none"}},
    "klemes1986": {"role": "context", "why": "It frames the split-sample test as a question.",
                   "concludes": {"says": "A model is judged on a period it was not fitted to.", "passage": "abstract", "direction": "none"}}}}


def _writer_study(tmp: Path, git_repo: bool = False, place: bool = True) -> tuple:
    """The paper study, with a passage holding a number for a figure and one of the abstract; its library placed and confirmed, the
    conclusions and passages with it, unless asked not to; its folder beside the studies a git repository when asked."""
    os.environ["SCIENCE_FACTORY_HOME"] = str(tmp / "home")
    study = _paper_study(tmp)
    library_passage(A(study=str(study.d), by="agent:analyst", id="klemes1986", at="p. 13", text="The split-sample test holds out 30 percent of the record for the check."))
    library_passage(A(study=str(study.d), by="agent:analyst", id="klemes1986", at="abstract", text="A model is judged on a period it was not fitted to."))
    library_passage(A(study=str(study.d), by="agent:analyst", id="foster2011", at="section 3",
                      text="The standard error of the trend is widened for the autocorrelation of the residuals."))
    out = tmp / "paper-drafts" / "STUDY-PD"
    if place:
        (tmp / "roles-good.yaml").write_text(yaml.safe_dump(ROLES_GOOD))
        manuscript_place(study, A(by="agent:writer", file=str(tmp / "roles-good.yaml")))
        manuscript_place(study, A(by="agent:writer", confirm=True, told_by="Ada Scientist", in_words="Yes, those roles and readings are right."))
    if git_repo:
        subprocess.run(["git", "init", "-q", str(tmp)], check=True, capture_output=True)
    return study, out


def _git_commit(tmp: Path, author: str) -> None:
    subprocess.run(["git", "-C", str(tmp), "add", "-A"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(tmp), "-c", f"user.name={author}", "-c", "user.email=someone@example.invalid", "commit", "-q", "-m", "a round"],
                   check=True, capture_output=True)


def _plan_figures(tmp: Path, study: Study, out: Path, plan: dict = FIGURE_PLAN_GOOD, approve: bool = True) -> str:
    f = tmp / "figure-plan.yaml"
    f.write_text(yaml.safe_dump(plan, sort_keys=False))
    said = _refusal(manuscript_figures, study, A(by="agent:writer", file=str(f)))
    if said or not approve:
        return said
    said = _refusal(manuscript_figures, study, A(by="agent:writer", approve=True, told_by="Ada Scientist", in_words="Those three figures are the right ones."))
    if said:
        return said
    (out / "figure-scripts").mkdir(exist_ok=True)
    for fig in plan["figures"]:
        if fig.get("script"):
            (out / fig["script"]).write_text(FIGURE_SCRIPT)
    return _refusal(manuscript_draw, study, A(by="agent:writer"))


def _selftest_054_log_and_place(tmp: Path, check) -> None:
    """0.54.0: the manuscript log is chained by hash; the writer proposes a role and what each work concludes for every work, and the
    scientist confirms them in one pass, the passages with them; after the review (M1, M2), a conclusion rests on a passage of the abstract
    and only the writer places the literature."""
    study, out = _writer_study(tmp, place=False)
    roles = tmp / "roles.yaml"
    roles.write_text(yaml.safe_dump({"works": {"foster2011": ROLES_GOOD["works"]["foster2011"]}}))
    said = _refusal(manuscript_place, study, A(by="agent:writer", file=str(roles)))
    check("0.54 place: a proposal that leaves a work of the library without a role is refused", "klemes1986 has no role proposed" in said)
    nothing = copy_of(ROLES_GOOD)
    del nothing["works"]["klemes1986"]["concludes"]
    roles.write_text(yaml.safe_dump(nothing))
    check("0.54 review M1: a work set beside the result says what it concludes", "klemes1986: say what it concludes" in _refusal(
        manuscript_place, study, A(by="agent:writer", file=str(roles))))
    off = copy_of(ROLES_GOOD)
    off["works"]["klemes1986"]["concludes"] = {"says": "Holds out 40 percent.", "passage": "p. 13", "direction": "none", "value": 40}
    roles.write_text(yaml.safe_dump(off))
    said = _refusal(manuscript_place, study, A(by="agent:writer", file=str(roles)))
    check("0.54 review M1: a conclusion's value is the passage's, and the main conclusion rests on the abstract",
          "value 40 is not in the passage" in said and "one conclusion rests on a passage of the abstract" in said)
    roles.write_text(yaml.safe_dump(ROLES_GOOD))
    check("0.54 review M2: only the writer places the literature", "is the writer's" in _refusal(
        manuscript_place, study, A(by="agent:analyst", file=str(roles))))
    said = _refusal(manuscript_place, study, A(by="agent:writer", confirm=True))
    check("0.54 place: a confirmation without the scientist's word, or before a proposal, is refused", "--told-by" in said)
    said = _refusal(manuscript_place, study, A(by="agent:writer", file=str(roles)))
    said2 = _refusal(manuscript_place, study, A(by="agent:writer", confirm=True, told_by="Ada Scientist", in_words="Yes, all of those roles are right."))
    entries = Library.of_study(study.d).entries()
    conf = (Manuscript(out).last("literature.confirmed") or {}).get("data") or {}
    check("0.54 place: every role, conclusion and passage confirmed in one pass, as the scientist told the agent, in the library and the manuscript log"
          + (f" (said: {said or said2})" if said or said2 else ""),
          not said and not said2 and all((e["role"].get("confirmed") or {}).get("standing") == TOLD for e in entries)
          and conf.get("told_by") == "Ada Scientist" and conf["concludes"]["klemes1986"][0]["passage"] == "abstract"
          and len(conf["passages_confirmed"]["klemes1986"]) == 2)
    check("0.54 log: the manuscript log checks out, chained by hash", len(Manuscript(out).events()) == 2)
    lines = (out / MANUSCRIPT_LOG).read_text().splitlines()
    (out / MANUSCRIPT_LOG).write_text("\n".join([lines[0].replace("Its ARMA", "The ARMA")] + lines[1:]) + "\n")
    check("0.54 log: a line changed by hand is refused wherever the log is read", "does not check out at line 1" in _refusal(Manuscript(out).events))


def _selftest_054_figures(tmp: Path, check) -> None:
    """0.54.0: three or four figures, each a one-sentence message drawn only from output records; a figure needing a value no output record
    holds is refused and waits on an analysis; the scientist approves; each figure is drawn in the sandbox from its data alone."""
    study, out = _writer_study(tmp)
    two = {"figures": FIGURE_PLAN_GOOD["figures"][:2]}
    check("0.54 figures: a plan of two figures is refused (three or four)", "a plan has 3 or 4" in _plan_figures(tmp, study, out, two))
    bad = copy_of(FIGURE_PLAN_GOOD)
    bad["figures"][0]["message"] = "The gain is large. It is also uncertain."
    check("0.54 figures: a message of two sentences is refused", "its message is one sentence" in _plan_figures(tmp, study, out, bad))
    bad = copy_of(FIGURE_PLAN_GOOD)
    bad["figures"][0]["sources"] = [{"record": "output-records/nowhere.json", "fields": ["gain.estimate"]}]
    check("0.54 figures: a source that is no output record the study log holds is refused",
          "is not an output record the study log holds" in _plan_figures(tmp, study, out, bad))
    bad = copy_of(FIGURE_PLAN_GOOD)
    bad["figures"][2]["sources"][0]["fields"] = ["estimates.e.coverage_by_years"]
    check("0.54 figures: a figure needing a value no output record holds is refused when the plan does not say what analysis would produce it",
          "which no output record holds: say in `needs_analysis`" in _plan_figures(tmp, study, out, bad))
    bad["figures"][2]["needs_analysis"] = "a simulation of the coverage at five lengths of the withheld record, written to its own output record"
    said = _plan_figures(tmp, study, out, bad)
    check("0.54 figures: with the analysis named it is recorded as waiting on it, and the plan cannot be approved"
          + (f" (said: {said[:200]})" if "waits on an analysis" not in said else ""), "coverage waits on an analysis" in said
          and not (out / FIGURE_DATA / "coverage.json").exists())
    bad = copy_of(FIGURE_PLAN_GOOD)
    bad["figures"][1]["sources"][1]["numbers"] = {"share": 40}
    bad["figures"][1]["needs_analysis"] = "nothing: the passage was misread, and the plan takes the number out"
    check("0.54 figures: a published number its passage does not give is not held", "waits on an analysis" in _plan_figures(tmp, study, out, bad))
    said = _plan_figures(tmp, study, out)
    data = json.loads((out / FIGURE_DATA / "the-result.json").read_text()) if (out / FIGURE_DATA / "the-result.json").is_file() else {}
    drawn = [e for e in Manuscript(out).events() if e["kind"] == "figure.drawn"]
    check("0.54 figures: a good plan is recorded, approved as the scientist told the agent, and each figure drawn from its data alone"
          + (f" (said: {said[:300]})" if said else ""),
          not said and Manuscript(out).last("figures.approved")["data"]["standing"] == TOLD and len(drawn) == 3
          and set(data["sources"][0]["values"]) == {"gain.estimate", "gain.ci_low", "gain.ci_high"}
          and (out / "figures" / "the-result.png").read_bytes().startswith(b"\x89PNG"))
    library_passage(A(study=str(study.d), by="agent:analyst", id="klemes1986", at="p. 13", text="A second check keeps 25 percent aside for validation."))
    check("0.54 review H5: a passage an agent added after the confirmation, to a work with no text in your library, is unverified and refused",
          "is unverified" in _refusal(source_values, study, study.plan(), study.events(), {"work": "klemes1986", "passage": "p. 13", "numbers": {"share": 25}},
                                      study_library(study), confirmed_passages(Manuscript(out))))
    manuscript_place(study, A(by="agent:writer", file=str(tmp / "roles-good.yaml")))
    manuscript_place(study, A(by="agent:writer", confirm=True, told_by="Ada Scientist", in_words="Yes, keep the new passage too."))
    got = source_values(study, study.plan(), study.events(), {"work": "klemes1986", "passage": "p. 13", "numbers": {"share": 25}}, study_library(study),
                        confirmed_passages(Manuscript(out)))
    check("0.54 figures: where a place holds two passages, the one that gives the number is read", got[2] == {"share": 25} and not got[3])
    check("0.54 figures: a field whose key holds a dot is named by its keys as a list",
          field_of({"cases": {"the edge, 0.05": {"put_in": 0.05}}}, ["cases", "the edge, 0.05", "put_in"]) == 0.05
          and field_name(["cases", "the edge, 0.05", "put_in"]) == "cases / the edge, 0.05 / put_in")
    (out / FIGURE_PLAN).write_text((out / FIGURE_PLAN).read_text() + "\n# changed\n")
    check("0.54 figures: a plan changed after it was recorded is not approved", "is not the plan recorded" in _refusal(
        manuscript_figures, study, A(by="agent:writer", approve=True, told_by="Ada Scientist", in_words="Yes, go ahead with these.")))


def _selftest_054_draft_plan_and_genre(tmp: Path, check) -> None:
    """0.54.0: with an approved plan, Results is one paragraph per figure, each beginning with what its figure shows; the genre
    trend-detection-letter asks for the plan first and keeps Methods short with the preregistration in one paragraph."""
    study, out = _writer_study(tmp)
    SETTINGS_CLI[:] = ["outputs.paper_draft.genre=trend-detection-letter"]
    try:
        _products_said(study)  # 0.57.0, after the review: with a genre the draft waits for the scientist's word on the products used
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "noplan", PLAN_WORDS_GOOD)))
        check("0.54 genre: a trend-detection letter plans its figures first", "plans its figures first" in said)
        said = _plan_figures(tmp, study, out)
        w = dict(PLAN_WORDS_GOOD, results=PLAN_WORDS_GOOD["results"].split("\n\n", 1)[1])
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "two", w)))
        check("0.54 plan: Results with fewer paragraphs than the plan has figures is refused", "one paragraph per figure of the plan" in said)
        w = dict(PLAN_WORDS_GOOD, results=PLAN_WORDS_GOOD["results"].replace("Figure 2 sets that interval", "That interval sits"))
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "noref", w)))
        check("0.54 plan: a Results paragraph that does not begin with what its figure shows is refused", "paragraph 2: its first sentence gives the finding Figure 2 carries and names the figure" in said)
        w = dict(PLAN_WORDS_GOOD, methods=PAPER_WORDS_GOOD["methods"] + "\n\nThe plan was preregistered before the year was read.\n\nIt was preregistered once.")
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "prereg", w)))
        check("0.54 genre: Methods says in one paragraph when the plan was fixed (preregistered, where its approval is public)",
              "Methods says in one paragraph when and how the plan was fixed before the later data were read (it is in 2)" in said)
        w = dict(PLAN_WORDS_GOOD, methods=PAPER_WORDS_GOOD["methods"] + " The plan was preregistered before the withheld year was read.")
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "good", w)))
        md = (out / "draft.md").read_text() if (out / "draft.md").is_file() else ""
        results = md.split("## 4 Results")[1].split("## 5 Discussion")[0] if "## 4 Results" in md else ""
        check("0.54 plan and genre: good words give Results a paragraph and its figure in turn, the plan's figures, and the simulation study "
              "in the Supporting Information" + (f" (said: {said[:300]})" if said else ""),
              not said and results.index("Figure 1 shows") < results.index("![Figure 1](figures/the-result.png)") < results.index("Figure 2 sets")
              and "### 3.2 Simulation study" not in md and "Before the later data were read, simulations" in md.split("## Supporting Information")[1])
    finally:
        SETTINGS_CLI[:] = []


def _selftest_054_repetition(tmp: Path, check) -> None:
    """0.54.0: a phrase of six words or more used three times is refused; a summary sentence that repeats a Results sentence is flagged."""
    study, out = _writer_study(tmp)
    w = dict(PAPER_WORDS_GOOD, conclusions="One synthetic year cannot say whether the toy method helps. Even so, one synthetic year cannot "
                                           "say whether it hurts. In short, one synthetic year cannot say whether it is so.")
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "rep", w)))
    check("0.54 repetition: a phrase of six words used three times is refused", "\"one synthetic year cannot say whether\"" in said and "used 3 times" in said)
    check("0.54 repetition: five words three times, or six words twice, pass",
          not phrase_repeats([("a", "We read the record twice. We read the record once. We read the record again.")])
          and not phrase_repeats([("a", "We read the whole record twice."), ("b", "We read the whole record twice.")]))
    w = dict(PAPER_WORDS_GOOD, abstract="We estimated the gain of a toy method over a reference on synthetic data that were withheld until the "
                                         "analysis plan was preregistered. The gain was 0.26 times the reference (95 percent interval -0.13 to 0.64; "
                                         "Figure 1). The interval is too wide to say whether the method helps.")
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "flag", w)))
    flags = (last_written(out) or {}).get("flags") or []
    check("0.54 repetition: an abstract sentence that repeats a Results sentence is flagged and recorded, not refused" + (f" (said: {said[:200]})" if said else ""),
          not said and any(f.startswith("abstract:") and "repeats a Results sentence" in f for f in flags))


def _selftest_054_provenance(tmp: Path, check) -> None:
    """0.54.0, after the review (C1, H1 to H4, M5): your text, every unit of it, stands through every redraft, and the origin of each unit
    comes from the whole history, sentence by sentence."""
    study, out = _writer_study(tmp, git_repo=True)
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "v1", PAPER_WORDS_GOOD)))
    _git_commit(tmp, "The Writer Agent")
    md = (out / "draft.md").read_text()
    edited = "One synthetic year cannot say whether the toy method helps, though the sign of its estimate leans toward a gain."
    intro = "Whether a toy method beats its reference is a question every new method meets, and few answer it on data withheld in advance."
    md2 = md.replace("One synthetic year cannot say whether the toy method helps.", edited)
    md2 = re.sub(r"\*\[For you to write: the Introduction.*?(?=\n## 2 Data)", intro + "\n", md2, flags=re.S)
    md2 = md2.replace("# How large is the gain of a toy method over its reference?", "# A toy method's gain, estimated on data nobody had seen")
    md2 = md2.replace("*For you to write: the authors and their affiliations.*", "Ada Scientist, Some Institute")
    md2 = md2.replace("## Author Contributions\n\n", "## Author Contributions\n\n- Ada Scientist designed the study and wrote the Introduction.\n")  # since 0.57.1 the list ends with the logs' last line
    md2 = md2.replace(PAPER_WORDS_GOOD["data"] + "\n\n", "")
    (out / "draft.md").write_text(md2)
    said2 = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "v2", PAPER_WORDS_GOOD)))
    check("0.54 provenance: an edit git does not hold yet is refused (git gives each edit its author and time)" + (f" (first: {said})" if said else ""),
          not said and "holds edits git does not hold yet" in said2)
    _git_commit(tmp, "Ada Scientist")
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True))
    check("0.54 review C1: once a version of yours is in git, the skeleton is not written again", "the skeleton is not written again" in said)
    yv = (Manuscript(out).last("version.yours") or {}).get("data") or {}
    check("0.54 review M3: a version of yours records git's author, committer and whether the commit is signed", yv.get("author") == "Ada Scientist"
          and yv.get("committer") == "Ada Scientist" and yv.get("signed") is False)
    said = _refusal(manuscript_revise, study, A(by="agent:writer"))
    facts = yaml.safe_load((out / FACTS_FILE).read_text())
    got = {p["text"][:30]: p for p in provenance_of(out, (out / "draft.md").read_text(), facts)["paragraphs"]}
    check("0.54 provenance: your new paragraph and title are written by you, your change to a drafted one edited by you from a draft, the rest "
          "drafted from facts with the fact sheet's places for their numbers, each from git's author" + (f" (said: {said})" if said else ""),
          not said and got[intro[:30]]["origin"] == YOURS and got[intro[:30]]["author"] == "Ada Scientist"
          and got["# A toy method's gain, estimat"]["origin"] == YOURS and got[edited[:30]]["origin"] == EDITED
          and got[PAPER_WORDS_GOOD["results"][:30]]["origin"] == DRAFTED and "results.estimate.value" in got[PAPER_WORDS_GOOD["results"][:30]]["facts"])
    w = dict(PAPER_WORDS_GOOD, results=PAPER_WORDS_GOOD["results"].replace("(95 percent", "(the 95 percent"),
             data="The data were synthetic values for 2031, withheld from the analysis until the plan and its code were preregistered.")
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "v3", w)))
    md3 = (out / "draft.md").read_text()
    check("0.54 review C1, H2: the writer's next draft keeps every unit of yours (the title, the authors line, the Introduction, your change to "
          "the Conclusions, a line added to the Author Contributions), takes the writer's own changes, and does not put back a paragraph you deleted"
          + (f" (said: {said[:300]})" if said else ""),
          not said and intro in md3 and edited in md3 and "# A toy method's gain, estimated on data nobody had seen" in md3
          and "Ada Scientist, Some Institute" in md3 and "- Ada Scientist designed the study" in md3 and "(the 95 percent" in md3
          and "withheld from the analysis until the plan and its code" not in md3 and "Ada Scientist, Some Institute" in (out / "draft.tex").read_text())
    stmt = md3.split("## Use of AI")[1].split("##")[0]
    check("0.54 review C1, H4: the Use of AI statement is drawn from the whole history, the title and your units included (since 0.57.0 it names "
          "the parts; the counts are in provenance.md)",
          "The authors wrote the title and the Introduction and edited parts of the Conclusions" in stmt and "had not yet been checked against the passages" in stmt)
    w2 = dict(w, simulation=PAPER_WORDS_GOOD["simulation"] + "\n\n" + intro)
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "v4", w2)))
    check("0.54 review H1: words that copy your paragraph into another section are refused", "repeat a unit of yours" in said)
    _git_commit(tmp, "The Writer Agent")
    md4 = (out / "draft.md").read_text()
    res = re.search(r"\n\n(The gain was 0\.26 times the reference \(the 95 percent[^\n]*)\n", md4).group(1)
    split = res.replace(" (the 95 percent interval", ".\n\nIts 95 percent interval runs").replace("; Figure 1).", ", as Figure 1 shows.")
    (out / "draft.md").write_text(md4.replace(res, res + "\n\nThe interval is too wide to say whether the method helps."))
    _git_commit(tmp, "Ada Scientist")
    got = {p["text"][:40]: p for p in provenance_of(out, (out / "draft.md").read_text(), facts)["paragraphs"]}
    check("0.54 review H4: a sentence of the writer's moved into a paragraph of its own is edited by you from a draft, not written by you",
          got["The interval is too wide to say whether "]["origin"] == EDITED)
    del split
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "v5", w), rewrite_yours=["One synthetic year"],
                                              told_by="Ada Scientist", in_words="Yes, put the conclusion back as you had it."))
    check("0.54 review M5: --rewrite-yours names a unit of yours by at least eight words", "fewer than 8 words" in said)
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "v6", w),
                                              rewrite_yours=["One synthetic year cannot say whether the toy method helps, though"],
                                              told_by="Ada Scientist", in_words="Yes, put the conclusion back as you had it."))
    lw = last_written(out) or {}
    check("0.54 provenance: with the scientist's word, asked, the writer may rewrite that unit, and the log names it by checksum"
          + (f" (said: {said[:300]})" if said else ""), not said and (lw.get("rewrote_yours") or {}).get("units") == [sha_text(edited)]
          and edited not in (out / "draft.md").read_text() and "One synthetic year cannot say whether the toy method helps." in (out / "draft.md").read_text())
    _git_commit(tmp, "The Writer Agent")
    (out / "draft.tex").write_text((out / "draft.tex").read_text().replace("synthetic", "simulated"))
    _git_commit(tmp, "Ada Scientist")
    check("0.54 review H2: an edit made in draft.tex is refused, not lost", "differs from the LaTeX the tool last wrote" in _refusal(
        cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "v7", w))))


def _selftest_054_citations(tmp: Path, check) -> None:
    """0.54.0: every sentence that credits a work is checked against the passage it relies on; in the writer's flow the draft's check refuses
    one that is not."""
    study, out = _writer_study(tmp)
    _plan_figures(tmp, study, out)
    _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "w", PLAN_WORDS_GOOD)))
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", check=True))
    check("0.54 citations: the draft's check refuses a sentence that credits a work and has no check", "is not checked against its passage" in said)
    _refusal(manuscript_check_citations, study, A(by="agent:writer", list=True))
    rows = yaml.safe_load((out / CITATIONS_FILE).read_text())["sentences"]
    passage = {"foster2011": "section 3", "klemes1986": "p. 13"}

    def answer(change=lambda r: None) -> str:
        rs = copy_of(rows)
        for r in rs:
            r["relies_on"] = {i: passage[i] for i in r["works"]}
            r.update(supports="yes", why="the passage says just this")
            change(r)
        f = tmp / "checks.yaml"
        f.write_text(yaml.safe_dump({"sentences": rs}))
        return _refusal(manuscript_check_citations, study, A(by="agent:writer", file=str(f)))
    check("0.54 citations: a sentence left out is refused", "is not checked" in answer(lambda r: r.update(sha256="x") if "klemes" in str(r["works"]) else None))
    check("0.54 citations: a sentence the writer judged unsupported is refused", "credits its work with what the passages do not say"
          in answer(lambda r: r.update(supports="no", why="the passage is about something else") if "foster2011" in r["works"] else None))
    check("0.54 citations: a sentence naming no passage of its work is refused", "names no passage of it"
          in answer(lambda r: r.update(relies_on={i: "p. 99" for i in r["works"]})))
    said = answer()
    check("0.54 citations: every sentence checked against its passage is recorded, and the draft's check then passes" + (f" (said: {said[:300]})" if said else ""),
          not said and Manuscript(out).last("citations.checked") is not None and not _refusal(cmd_paper_draft, study, A(by="agent:writer", check=True)))
    md = (out / "draft.md").read_text()
    (out / "draft.md").write_text(md.replace("## 6 Conclusions", "A split-sample test holds out 45 percent of the record (Klemes, 1986).\n\n## 6 Conclusions"))
    _refusal(manuscript_check_citations, study, A(by="agent:writer", list=True))
    rows = yaml.safe_load((out / CITATIONS_FILE).read_text())["sentences"]
    check("0.54 citations: a number credited to a work that neither its passage nor the fact sheet holds is refused",
          "gives 45 beside a work whose passages do not give it" in answer())


def _selftest_054_check_follows(tmp: Path, check) -> None:
    """0.54.0: `paper-draft --check` follows \\input and \\include files and reads every .bib the LaTeX names, \\nocite{*} included."""
    study, out = _writer_study(tmp, place=False)
    _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "w", PAPER_WORDS_GOOD)))
    tx = (out / "draft.tex").read_text()
    check("0.54 --check: the draft as written passes", not _refusal(cmd_paper_draft, study, A(by="agent:writer", check=True)))
    (out / "intro.tex").write_text("As \\citet{nobody2019} argued, the gain is large.\n")
    (out / "draft.tex").write_text(tx.replace("\\section{Data}", "\\input{intro}\n\\section{Data}"))
    check("0.54 --check: a citation in a file the draft \\input's is read, and one naming no library entry refused",
          "@nobody2019 names no entry" in _refusal(cmd_paper_draft, study, A(by="agent:writer", check=True)))
    (out / "draft.tex").write_text(tx.replace("\\section{Data}", "\\include{chapters/missing}\n\\section{Data}"))
    check("0.54 --check: an \\include of a file that is not there is refused", "chapters/missing.tex, which is not in the draft's folder"
          in _refusal(cmd_paper_draft, study, A(by="agent:writer", check=True)))
    (out / "extra.bib").write_text("@article{nobody2019,\n  title = {Nothing},\n  year = {2019}\n}\n")
    (out / "draft.tex").write_text(tx.replace("\\bibliography{references}", "\\bibliography{references,extra}"))
    check("0.54 --check: every .bib the LaTeX names is read, not references.bib alone",
          "extra.bib: @nobody2019 names no entry" in _refusal(cmd_paper_draft, study, A(by="agent:writer", check=True)))
    library_add(_lib(study, "10.5555/ruiz-2020", role="background", title="The gain is larger than one", authors="Ruiz, Mar", year=2020, no_lookup=True))
    lib = Library.of_study(study.d)
    entries = lib.entries()
    next(e for e in entries if e["id"] == "ruiz2020")["retraction"] = {"status": "retracted", "checked": "2026-12-01", "how": "Crossref's record"}
    lib.save(entries, "agent:analyst", "selftest-model", "the self-test sets what Crossref said")
    (out / "extra.bib").write_text("@article{ruiz2020,\n  title = {The gain is larger than one},\n  year = {2020}\n}\n")
    (out / "draft.tex").write_text(re.sub(r"\\nocite\{[^}]*\}", lambda _: "\\nocite{*}", tx).replace("\\bibliography{references}", "\\bibliography{references,extra}"))
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", check=True))
    check("0.54 --check: \\nocite{*} with a second .bib cites every entry of it, and a retracted one is refused" + (f" (said: {said[:200]})" if "ruiz2020: the work is retracted" not in said else ""),
          "ruiz2020: the work is retracted" in said)


def _selftest_054_review_attacks(tmp: Path, check) -> None:
    """0.54.0, after the review: each attack of WRITER-REVIEW.md that is not tried elsewhere, run again (H5, H6, M1, M2, M3, M4, M7, L2)."""
    study, out = _writer_study(tmp, git_repo=True)
    # M2: only the writer drafts the paper; you edit it in git
    check("0.54 review M2: the analyst cannot write the paper draft", "is the writer's" in _refusal(
        cmd_paper_draft, study, A(by="agent:analyst", no_compile=True, words=_paper_words(tmp, "a", PAPER_WORDS_GOOD))))
    check("0.54 review M2: a person cannot write the writer's words either (you edit in git)", "is the writer's" in _refusal(
        cmd_paper_draft, study, A(by="human:throwaway-placeholder", no_compile=True, words=_paper_words(tmp, "h", PAPER_WORDS_GOOD))))
    # H5: a number no output record holds
    nb = tmp / "notebooks" / "STUDY-PD"
    nb.mkdir(parents=True)
    (nb / "runs.jsonl").write_text(json.dumps({"kind": "variation", "label": "typed by hand", "values": {"speedup": 0.93}}) + "\n")
    check("0.54 review H5: a variation typed into the notebook's log, with no output record or code, is no source of a figure",
          "no variation \"typed by hand\" with its output record and its code" in _refusal(notebook_variation, study, "typed by hand"))
    (nb / "rec.json").write_text(json.dumps({"speedup": 0.93}))
    (nb / "made.py").write_text("print('made')\n")
    first = (nb / "runs.jsonl").read_text().splitlines()[0]
    line = {"kind": "variation", "label": "chained", "values": {}, "prev": sha_text(first),
            "record": {"file": "rec.json", "sha256": sha_file(nb / "rec.json")}, "code": {"file": "made.py", "sha256": sha_file(nb / "made.py")}}
    (nb / "runs.jsonl").write_text(first + "\n" + json.dumps(line) + "\n" + json.dumps({"kind": "variation", "label": "after"}) + "\n")
    check("0.54 review H5: a line without `prev` after the chain began is a line put in by hand, and refuses the log",
          "a line after the chain began was written by hand" in _refusal(notebook_variation, study, "chained"))
    check("0.54 review H5: a published number keeps its sign, and the uncertainty in brackets or a date like 2013/APR is no number of its own",
          number_in_passage(0.36, "NASA 0.27(3) 0.36(3) 2013/APR 2028") and not number_in_passage(-0.36, "NASA 0.27(3) 0.36(3) 2013/APR 2028")
          and not number_in_passage(3, "NASA 0.27(3) 0.36(3) 2013/APR 2028") and not number_in_passage(2013, "NASA 0.27(3) 0.36(3) 2013/APR 2028"))
    bad = copy_of(FIGURE_PLAN_GOOD)
    bad["figures"][0]["message"] = "The gain is 0.93, far above the reference."
    check("0.54 review L2: a figure's message that gives a number its sources do not hold is refused",
          "its message gives 0.93" in _plan_figures(tmp, study, out, bad, approve=False))
    said = _plan_figures(tmp, study, out, approve=True)
    check("0.54 recheck R5: the tool draws each figure itself, from the plan's marks" + (f" (said: {said[:200]})" if said else ""),
          not said and all(e["data"]["drawn_by"] == BY_THE_TOOL for e in Manuscript(out).events() if e["kind"] == "figure.drawn"))
    # H6 and item 4: what a work concludes; our own result credited to a work; a reversed conclusion; framing
    _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "w", PLAN_WORDS_GOOD)))
    concl = {"b": [{"says": "No change is detected.", "direction": "no-change", "value": None}],
             "f": [{"says": "Adjusted data show acceleration.", "direction": "increase"}, {"says": "Unadjusted data do not.", "direction": "no-change"}]}
    check("0.54 review H6: a sentence that reverses what a work concludes is refused, and one that keeps it passes",
          direction_problem("show that the surge in global warming is already detectable in most surface temperature series", "b", concl["b"], [])
          and not direction_problem("find no change in the warming rate beyond the 1970s", "b", concl["b"], []))
    check("0.54 review M1: two works set against each other when what they conclude agrees are flagged, and set together when they differ too",
          framing_flags("analyses disagree: one finds acceleration, whereas the other does not", ["b", "f"], concl)
          and framing_flags("both papers reach a similar conclusion", ["b", "x"], {**concl, "x": [{"direction": "increase"}]})
          and not framing_flags("both find no change in unadjusted data, in line with each other", ["b", "f"], concl))
    md = (out / "draft.md").read_text()
    (out / "draft.md").write_text(md.replace("## 6 Conclusions", "Klemes (1986) report a gain of 0.26 for split-sample tests.\n\n## 6 Conclusions"))
    _refusal(manuscript_check_citations, study, A(by="agent:writer", list=True))
    rows = yaml.safe_load((out / CITATIONS_FILE).read_text())["sentences"]
    for r in rows:
        r.update(relies_on={i: ["p. 13", "abstract", "section 2", "section 3"] for i in r["works"]}, supports="yes", why="the passages say just this")
    (tmp / "c.yaml").write_text(yaml.safe_dump({"sentences": rows}))
    check("0.54 review H6: this study's own number credited to a work is refused (a number a sentence credits is in the work's passages)",
          "gives 0.26 beside a work whose passages do not give it" in _refusal(manuscript_check_citations, study, A(by="agent:writer", file=str(tmp / "c.yaml"))))
    # M4: the standard form of the result may stand in a key point, the abstract and Results; a near repeat in the body may not
    std = "The gain was 0.26 times the reference, with a 95 percent interval from -0.13 to 0.64."
    w = dict(PAPER_WORDS_GOOD, key_points=[std[:-1], PAPER_WORDS_GOOD["key_points"][0]], abstract=PAPER_WORDS_GOOD["abstract"].split(". ")[0] + ". " + std,
             results=std)
    check("0.54 review M4: the standard form of the estimate in a key point, the abstract and Results is not refused",
          "used 3 times" not in _refusal(paper_words_problems_text, w))
    w = dict(PAPER_WORDS_GOOD, results=std, conclusions=std.replace("interval", "range"), sensitivity=std.replace("interval", "span"))
    check("0.54 review M4: the same sentence said three times in the body with a word swapped is refused",
          "is said 3 times in other words" in _refusal(paper_words_problems_text, w))
    # M7: the referee's task
    task = (out / TASK_FILE).read_text()
    check("0.54 review M7: the referee's task keeps the writer's account and working files away, and asks the framing question with what each work concludes",
          "record/writer/" in task and CITATIONS_FILE in task and "against each other, or together" in task and "A model is judged on a period" in task)


def _selftest_054_recheck(tmp: Path, check) -> None:
    """0.54.0, the recheck of the review (R1 to R3): a unit you deleted stays deleted when the writer moves it; a near copy of yours is
    yours; a clause split off a writer's sentence keeps the writer's origin."""
    study, out = _writer_study(tmp, git_repo=True)
    second = "The withheld values were drawn once, from the same generator as the earlier year, and never shown to the analysis."
    w = dict(PAPER_WORDS_GOOD, data=PAPER_WORDS_GOOD["data"] + "\n\n" + second,
             results="The gain was 0.26 times the reference, but the interval includes zero (Figure 1).")
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "r1", w)))
    _git_commit(tmp, "The Writer Agent")
    mine = "We chose a synthetic year because no real record of the toy method exists, and said so to every reader."
    md = (out / "draft.md").read_text()
    md = md.replace("\n\n" + second, "\n\n" + mine)
    md = md.replace("The gain was 0.26 times the reference, but the interval includes zero (Figure 1).",
                    "The gain was 0.26 times the reference (Figure 1).\n\nBut the interval includes zero.")
    (out / "draft.md").write_text(md)
    _git_commit(tmp, "Ada Scientist")
    swapped = dict(w, data=second + "\n\n" + PAPER_WORDS_GOOD["data"])
    said2 = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "r1b", swapped)))
    md2 = (out / "draft.md").read_text()
    check("0.54 recheck R1: a paragraph you deleted is not put back when the writer moves it within its section" + (f" (said: {said or said2})" if said or said2 else ""),
          not said and not said2 and second not in md2 and mine in md2 and any("you deleted" in x for x in (last_written(out) or {}).get("not_applied") or []))
    moved = dict(w, simulation=PAPER_WORDS_GOOD["simulation"] + "\n\n" + second)
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "r1c", moved)))
    check("0.54 recheck R1: nor when it moves it to another section" + (f" (said: {said})" if said else ""),
          not said and second not in (out / "draft.md").read_text())
    _git_commit(tmp, "The Writer Agent")
    copy = dict(w, simulation=PAPER_WORDS_GOOD["simulation"] + "\n\n" + mine.replace("We chose", "We picked"))
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "r2", copy)))
    check("0.54 recheck R2: a copy of your paragraph with one word changed is yours, and is refused without --rewrite-yours", "as a near copy of" in said)
    facts = yaml.safe_load((out / FACTS_FILE).read_text())
    got = {p["text"][:30]: p for p in provenance_of(out, (out / "draft.md").read_text(), facts, entries=study_library(study))["paragraphs"]}
    check("0.54 recheck R2, R3: your new paragraph is written by you, and a clause split off the writer's sentence keeps the writer's origin",
          got[mine[:30]]["origin"] == YOURS and got["But the interval includes zero"]["origin"] == EDITED)


def _variation_notebook(tmp: Path, study: Study) -> Path:
    """The study's notebook, with an input file and a variation's code beside it that reads the input, writes its output record and logs it."""
    cmd_notebook(study, A(by="agent:analyst"))
    nb = tmp / "notebooks" / "STUDY-PD"
    (tmp / "series.json").write_text(json.dumps({"speedup": [0.4, 0.6]}))
    (nb / "made.py").write_text("import json, pathlib\nimport registered\nHERE = pathlib.Path(__file__).resolve().parent\n"
                                f"s = json.load(open({str(tmp / 'series.json')!r}))['speedup']\n"
                                "(HERE / 'rec.json').write_text(json.dumps({'speedup': sum(s) / len(s)}))\n"
                                f"registered.log_variation('the mean speedup', {{'speedup': sum(s) / len(s)}}, record='rec.json', inputs=[{str(tmp / 'series.json')!r}])\n")
    return nb


def _selftest_054_recheck_figures(tmp: Path, check) -> None:
    """0.54.0, the recheck (R4, R5): a notebook variation feeds a figure only when the tool runs its code again on its logged inputs and
    gets its record; the tool draws each figure from the plan's marks, and a figure drawn by free code is marked so everywhere."""
    study, out = _writer_study(tmp, git_repo=True)
    nb = _variation_notebook(tmp, study)
    ran = subprocess.run(["uv", "run", "--no-config", "--no-project", str(nb / "made.py")], cwd=nb, capture_output=True, text=True,
                         stdin=subprocess.DEVNULL, timeout=300)
    got = _refusal(lambda: notebook_variation(study, "the mean speedup")["record_data"])
    v = notebook_variation(study, "the mean speedup") if not got else {}
    check("0.54 recheck R4: a variation logged with its code and inputs is drawable, from the record the tool's own run wrote"
          + (f" (exit {ran.returncode}: {ran.stderr[-200:]}; said: {got})" if ran.returncode or got else ""),
          ran.returncode == 0 and not got and v["record_data"] == {"speedup": 0.5})
    (nb / "rec.json").write_text(json.dumps({"speedup": 0.93}))
    lines = (nb / "runs.jsonl").read_text().splitlines()
    forged = dict(json.loads(lines[-1]), label="the forged speedup", values={"speedup": 0.93},
                  record={"file": "rec.json", "sha256": sha_file(nb / "rec.json")}, prev=sha_text(lines[-1]))
    (nb / "runs.jsonl").write_text("\n".join(lines + [json.dumps(forged, sort_keys=True)]) + "\n")
    check("0.54 recheck R4: a line chained correctly by hand to a record its code does not write is refused",
          "is not what its code writes when the tool runs it again" in _refusal(notebook_variation, study, "the forged speedup"))
    bare = dict(forged, label="no inputs", prev=sha_text(json.dumps(forged, sort_keys=True)))
    bare.pop("inputs", None)
    (nb / "runs.jsonl").write_text((nb / "runs.jsonl").read_text() + json.dumps(bare, sort_keys=True) + "\n")
    check("0.54 recheck R4: a variation that names no inputs is refused", "names no inputs" in _refusal(notebook_variation, study, "no inputs"))
    # R5: the tool's drawing
    bad = copy_of(FIGURE_PLAN_GOOD)
    bad["figures"][0]["draw"]["panels"][0]["marks"].append({"kind": "reference", "x": 0.71})
    check("0.54 recheck R5: a number written into a mark is refused", "the number 0.71 is written into the drawing" in _plan_figures(tmp, study, out, bad, approve=False))
    bad = copy_of(FIGURE_PLAN_GOOD)
    bad["figures"][0]["draw"]["panels"][0]["title"] = "The gain, against a consensus of 0.93"
    check("0.54 recheck R5: a number written into a text is refused", "the drawing's texts give 0.93" in _plan_figures(tmp, study, out, bad, approve=False))
    bad = copy_of(FIGURE_PLAN_GOOD)
    bad["figures"][0]["draw"]["panels"][0]["marks"][0]["kind"] = "bars"
    bad["figures"][0]["draw"]["panels"][0]["marks"][1]["x"] = "gain.made_up"
    said = _plan_figures(tmp, study, out, bad, approve=False)
    check("0.54 recheck R5: a mark outside the fixed set, or a field the data do not hold, is refused", "a mark is one of" in said and "holds no field gain.made_up" in said)
    bad = copy_of(FIGURE_PLAN_GOOD)
    bad["figures"][0]["draw"]["panels"][0]["title"] = "The gain: -{gain.estimate}"
    said = _plan_figures(tmp, study, out, bad)
    check("0.54 recheck R5: a sign put before a field's value is refused when the figure is drawn" + (f" (said: {said[:300]})" if "shows -0.26, which" not in said else ""), "shows -0.26, which" in said)
    said = _plan_figures(tmp, study, out, FIGURE_PLAN_FREE)
    (out / "figure-scripts" / "the-result.py").write_text(FIGURE_SCRIPT.replace("ax.plot(range(len(vals)), vals)",
                                                                                 "ax.plot(range(len(vals)), vals)\nk = 0.71\nax.axhline(k)\nax.text(0.5, 0.5, str(-vals[0]))"))
    said = said or _refusal(manuscript_draw, study, A(by="agent:writer"))
    drawn = [e["data"] for e in Manuscript(out).events() if e["kind"] == "figure.drawn"][-3:]
    said = said or _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "free", PLAN_WORDS_GOOD)))
    md, task = (out / "draft.md").read_text(), (out / TASK_FILE).read_text() if (out / TASK_FILE).is_file() else ""
    check("0.54 recheck R5: a figure drawn by free code is drawn, and marked so in the manuscript log, its caption and the referee's task"
          + (f" (said: {said[:300]})" if said else ""),
          not said and all(d["drawn_by"] == FREE_CODE for d in drawn) and md.count("Drawn by free code, values not checked.") == 3
          and "Figure 1 (the-result) was drawn by free code, values not checked" in task)


def _selftest_054_recheck_two(tmp: Path, check) -> None:
    """0.54.0, the second recheck (1 to 4): a replacement refused in part changes nothing and the log names only what you deleted; a
    paragraph you deleted does not come back merged into another; your sentences pasted into a writer's unit are yours; a figure drawn by
    free code carries the mark in its image and at the end of its caption."""
    study2, out2 = _writer_study(tmp / "free", git_repo=False)
    said = _plan_figures(tmp / "free", study2, out2, FIGURE_PLAN_FREE)
    drawn = [e["data"] for e in Manuscript(out2).events() if e["kind"] == "figure.drawn"]
    check("0.54 recheck 2, 4: a figure drawn by free code is marked in its image" + (f" (said: {said[:300]})" if said else ""),
          not said and len(drawn) == 3 and all(d.get("image_mark") == FREE_CODE for d in drawn)
          and all(sha_file(out2 / d["file"]) == d["sha256"] for d in drawn))
    study, out = _writer_study(tmp, git_repo=True)
    second = "The withheld values were drawn once, from the same generator as the earlier year, and never shown to the analysis."
    w = dict(PAPER_WORDS_GOOD, data=PAPER_WORDS_GOOD["data"] + "\n\n" + second)
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "t0", w)))
    _git_commit(tmp, "The Writer Agent")
    mine = "We chose a synthetic year because no real record of the toy method exists, and said so to every reader."
    (out / "draft.md").write_text((out / "draft.md").read_text().replace("\n\n" + second, "\n\n" + mine))
    _git_commit(tmp, "Ada Scientist")
    methods = PAPER_WORDS_GOOD["methods"]
    into_methods = dict(PAPER_WORDS_GOOD, methods=methods + " " + second.replace("drawn once", "drawn one time"))
    said = said or _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "t1", into_methods)))
    md, na = (out / "draft.md").read_text(), (last_written(out) or {}).get("not_applied") or []
    fl = (last_written(out) or {}).get("flags") or []
    check("0.54 recheck 2, 1, as 0.58.0 has it (T20): a deletion is weighed in its own section, so the writer's Methods paragraph that holds "
          "words you deleted from Data is applied, and a flag names it and what you deleted" + (f" (said: {said[:200]}; not applied: {na}; flags: {fl})" if said or na else ""),
          not said and "drawn one time" in md and not na
          and any(f.startswith("Methods: the writer's") and "holds words you deleted from Data" in f and second[:40].lower() in f.lower() for f in fl))
    for n, data in enumerate([PAPER_WORDS_GOOD["data"] + " " + second, second + " " + PAPER_WORDS_GOOD["data"],
                              PAPER_WORDS_GOOD["data"] + " " + second.split(", from")[0] + "."]):
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, f"t2{n}", dict(PAPER_WORDS_GOOD, data=data))))
        md = (out / "draft.md").read_text()
        check(f"0.54 recheck 2, 2: a paragraph you deleted does not come back merged into another writer paragraph ({n + 1} of 3)"
              + (f" (said: {said[:200]}; {[x[:200] for x in md.split(chr(10)*2) if 'The withheld values' in x]}; {(last_written(out) or {}).get('not_applied')})"
                 if said or "The withheld values" in md else ""), not said and "The withheld values" not in md and PAPER_WORDS_GOOD["data"] in md)
    pasted = dict(PAPER_WORDS_GOOD, simulation=PAPER_WORDS_GOOD["simulation"] + " " + mine.replace("We chose", "We picked"))
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "t3", pasted)))
    facts = yaml.safe_load((out / FACTS_FILE).read_text())
    got = [p for p in provenance_of(out, (out / "draft.md").read_text(), facts, entries=study_library(study))["paragraphs"] if "We picked" in p["text"]]
    check("0.54 recheck 2, 3: your sentence pasted inside a writer's paragraph is yours, not drafted from facts" + (f" (said: {said[:200]})" if said else ""),
          not said and got and got[0]["origin"] != DRAFTED and got[0].get("your_sentences"))
    stale = "the gain, so it is not drawn by free code, values not checked here being a stale note."
    check("0.54 recheck 2, 4: the tool's note stands last in a caption, whatever the caption says",
          with_free_code_note({"drawn_by": FREE_CODE}, stale).endswith("stale note. Drawn by free code, values not checked.")
          and with_free_code_note({"drawn_by": FREE_CODE}, "A. Drawn by free code, values not checked.") == "A. Drawn by free code, values not checked.")


def paper_words_problems_text(words: dict) -> None:
    """For the self-test: the problems of a words file against a small fact sheet, raised as a refusal so _refusal reads them."""
    facts = {"venue": dict(common.VENUES["plain"], key="plain"), "citations": [{"key": "klemes1986", "role": "context", "in_a_sentence": "Klemes (1986)"},
                                                                                {"key": "foster2011", "role": "method", "in_a_sentence": "Foster and Rahmstorf (2011)"}],
             "results": {"estimate": {"value": "0.26", "low": "-0.13", "high": "0.64"}}, "figures": [],
             "simulation": {"rates": {"coverage": "0.9"}}, "question": {}, "method": {}}
    p = paper_words_problems(words, facts, [])
    if p:
        raise Refused("; ".join(p))


ROUND_054 = (_selftest_054_log_and_place, _selftest_054_figures, _selftest_054_draft_plan_and_genre, _selftest_054_repetition,
             _selftest_054_provenance, _selftest_054_citations, _selftest_054_check_follows, _selftest_054_review_attacks,
             _selftest_054_recheck, _selftest_054_recheck_figures, _selftest_054_recheck_two)


# ---- factory version 0.55.0: seeding the factory with the scientist's own works (round 4 of decision 29) --------------------------
OWN_PAPER = ("# Invented for the self-test: a made-up note, not a real work\n\nPlaceholder, Pat (2019). Has the gain changed since 2010?\n\n"
             "## Data\n\nWe used the GISTEMP v4 monthly global mean surface temperature anomalies from January 1970 to December 2016.\n\n"
             "## Result\n\nThe warming rate after 2010 is higher than the 1970 to 2009 rate by about 0.3 C per decade.\n\n"
             "## Method\n\nA straight line with a break in its slope at 2010, fitted by least squares, with an AR(1) interval.\n")
OWN_SAID = {"told_by": "the scientist", "in_words": "yes, that is right, as I wrote it"}


def _seed_home(tmp: Path, studies: Path | None = None, confirm: bool = True) -> Path:
    """Your library with one of your own works seeded, a claim, a dataset and a method recorded as candidates and, with `confirm`,
    each confirmed as told the agent (the dataset onto the record beside `studies`). Returns the paper's file."""
    os.environ["SCIENCE_FACTORY_HOME"] = str(tmp / "home")
    paper = tmp / "papers" / "own-2019.md"
    paper.parent.mkdir(parents=True, exist_ok=True)
    paper.write_text(OWN_PAPER)
    library_seed(A(what_to_add=str(paper), by="agent:analyst", told_by="the scientist", in_words="this note is my own work",
                   unpublished=True, title="Has the gain changed since 2010?", authors="Placeholder, Pat", year=2019, no_lookup=True))
    for kind, says, at, text, extra in (
            ("dataset", "GISTEMP v4 monthly global anomalies, January 1970 to December 2016.", "Data",
             "We used the GISTEMP v4 monthly global mean surface temperature anomalies from January 1970 to December 2016.",
             {"product": "GISTEMP", "version": "v4", "period_from": "1970-01", "period_until": "2016-12", "region": "global"}),
            ("claim", "The warming rate after 2010 is higher than the 1970 to 2009 rate.", "Result",
             "The warming rate after 2010 is higher than the 1970 to 2009 rate by about 0.3 C per decade.", {}),
            ("method", "A line with a break in its slope at 2010, with an AR(1) interval.", "Method",
             "A straight line with a break in its slope at 2010, fitted by least squares, with an AR(1) interval.", {"code": "https://example.invalid/code"})):
        library_candidate(A(id="placeholder2019", kind=kind, says=says, at=at, text=text, by="agent:analyst", **extra))
    if confirm:
        (studies or tmp / "studies").mkdir(parents=True, exist_ok=True)
        for c in ("dataset-1", "claim-1", "method-1"):
            library_confirm(A(id="placeholder2019", candidate=c, by="agent:analyst", studies=str(studies or tmp / "studies"), **OWN_SAID))
    return paper


def _selftest_055_seed(tmp: Path, check) -> None:
    """0.55.0: `library seed`, `candidate` and `confirm`: your own work into your library, marked as yours, its full text kept there; each
    candidate linked to its passage and unused until confirmed; a confirmed dataset on the record as working data, already analysed."""
    os.environ["SCIENCE_FACTORY_HOME"] = str(tmp / "home")
    paper = tmp / "papers" / "own-2019.md"
    paper.parent.mkdir(parents=True)
    paper.write_text(OWN_PAPER)
    base = dict(what_to_add=str(paper), unpublished=True, title="Has the gain changed since 2010?", authors="Placeholder, Pat", year=2019, no_lookup=True)
    check("0.55 seed: an agent seeds a work only on the scientist's word that it is theirs",
          "only on the scientist's word" in _refusal(library_seed, A(by="agent:analyst", **base)))
    check("0.55 seed: a work is seeded into your library, never a study's", "seeded into your library" in _refusal(
        library_seed, A(by="agent:analyst", study=str(tmp / "s"), **OWN_SAID, **base)))
    check("0.55 seed: `library add --origin seeded` is refused, pointing to `library seed`",
          "library seed" in _refusal(library_add, A(by="agent:analyst", origin="seeded", **base)))
    _seed_home(tmp, confirm=False)
    e = Library.yours().find("placeholder2019")
    check("0.55 seed: the work is in your library with origin seeded, marked as the scientist's own, its full text kept there",
          e["origin"]["kind"] == "seeded" and e["own"]["is"] == OWN_WORDS and e["own"]["standing"] == TOLD
          and (your_library() / e["full_text"]["file"]).read_text() == OWN_PAPER)
    check("0.55 seed: each candidate is linked to its passage, with its location and checksum, and none is confirmed yet",
          [c["id"] for c in e["candidates"]] == ["dataset-1", "claim-1", "method-1"] and all(c["confirmed"] is None for c in e["candidates"])
          and e["candidates"][1]["passage"]["at"] == "Result" and e["candidates"][1]["passage"]["sha256"] == passage_sha(e["candidates"][1]["passage"]["text"]))
    check("0.55 seed: a candidate whose passage is not in the work's text is refused",
          "is not in the text of the work" in _refusal(library_candidate, A(id="placeholder2019", kind="claim", says="Something the note never says at all.",
                                                                            at="Result", text="This sentence is not in the note.", by="agent:analyst")))
    check("0.55 seed: a dataset names its product and its period",
          "names its product" in _refusal(library_candidate, A(id="placeholder2019", kind="dataset", says="The data the note used, all of it.", at="Data",
                                                               text="We used the GISTEMP v4 monthly global mean surface temperature anomalies", by="agent:analyst",
                                                               product=None, period_from=None, period_until=None)))
    check("0.55 seed: an unconfirmed claim starts nothing", "is not confirmed" in _refusal(own_claim_for, "placeholder2019:claim-1"))
    check("0.55 seed: a confirmation is the scientist's word, told to the agent",
          "told to the agent" in _refusal(library_confirm, A(id="placeholder2019", candidate="claim-1", by="agent:analyst", studies=str(tmp))))
    library_confirm(A(id="placeholder2019", candidate="dataset-1", by="agent:analyst", studies=str(tmp), **OWN_SAID))
    lines = [json.loads(x) for x in (tmp / "held-out-proposals.jsonl").read_text().splitlines()]
    check("0.55 seed: a confirmed dataset is on the record the held-out tool reads, as working data already analysed, with its product, "
          "version, period and region, its work and its passage",
          len(lines) == 1 and lines[0]["kind"] == ANALYSED_KIND and lines[0]["product"] == "GISTEMP" and lines[0]["version"] == "v4"
          and lines[0]["from"] == "1970-01-01" and lines[0]["until"] == "2016-12-31" and lines[0]["region"] == "global"
          and lines[0]["library"] == "placeholder2019" and lines[0]["passage"]["at"] == "Data" and lines[0]["confirmed"]["standing"] == TOLD)
    other = tmp / "other-studies"
    other.mkdir()
    library_confirm(A(id="placeholder2019", candidate="dataset-1", by="agent:analyst", studies=str(other)))
    library_confirm(A(id="placeholder2019", candidate="dataset-1", by="agent:analyst", studies=str(tmp)))
    check("0.55 seed: a dataset confirmed once goes on another repository's record when asked, once on each",
          len((other / "held-out-proposals.jsonl").read_text().splitlines()) == 1 and len((tmp / "held-out-proposals.jsonl").read_text().splitlines()) == 1)
    study = _fresh(tmp / "studies", "STUDY-SEEDLIB")
    library_add(_lib(study, str(paper), unpublished=True, role="context", title="Has the gain changed since 2010?", authors="Placeholder, Pat", year=2019))
    se = Library.of_study(study.d).find("placeholder2019")
    check("0.55 seed: a study's entry of one of your own works keeps that it is yours, and holds no full text",
          se["origin"]["kind"] == "seeded" and se["own"]["is"] == OWN_WORDS and "candidates" not in se and not (study.d / "texts").exists())


def _selftest_055_own_claim(tmp: Path, check) -> None:
    """0.55.0: a study started from the scientist's own confirmed claim records it (request, start, status), the fit note names the seeded
    works, the requests to register and to sign off and the result page say so, and a review that does not speak to confirmation bias is refused."""
    _seed_home(tmp, studies=tmp / "studies")
    req = tmp / "request.md"
    req.write_text("# Request\n\n**What I want to know.** Does my 2019 result hold in the newer data?\n")
    kept = Study.default_route
    try:
        study = _fresh(tmp / "studies", "STUDY-OWN", start=A(id="STUDY-OWN", question=PLAN["question"], by="agent:coordinating", request=str(req),
                                                             from_own_claim="placeholder2019:claim-1"))
    finally:
        Study.default_route = kept
    start = study.events()[0]
    text = (study.d / "request.md").read_text()
    check("0.55 own claim: the request records that the question tests the scientist's own claim, with the entry, the claim and its passage",
          OWN_CLAIM_HEAD in text and "placeholder2019" in text and "claim-1" in text and "about 0.3 C per decade" in text and "sha256:" not in text)
    check("0.55 own claim: the start records the claim, its passage by checksum and who confirmed it", start["data"]["own_claim"]["candidate"] == "claim-1"
          and start["data"]["own_claim"]["passage"]["sha256"] == passage_sha(start["data"]["own_claim"]["passage"]["text"])
          and start["data"]["request"]["sha"] == sha_file(study.d / "request.md"))
    check("0.55 own claim: status says the study tests the scientist's own claim", "own claim" in stage_of(study, FACTORY).get("own_claim", "")
          if "own_claim" in stage_of(study, FACTORY) else False)
    f = tmp / "fit.yaml"
    f.write_text(yaml.safe_dump({"answer_is": "checkable", "data_at_hand": "yes", "mostly": "computation", "person_must_supply": "the difference that matters",
                                 "verdict": "fit-with-a-person-steering", "why": "routine computation, framing by the scientist",
                                 "taste_needed": "which noise model is believable here", "model_may_already_know": "The model may know published rates for this record."}))
    cmd_fit(study, A(by="agent:coordinating", file=str(f)))
    knows = next(x for x in fit_in_words(study.last("fit.noted")) if x.startswith("What the model may already know"))
    check("0.55 own claim: the fit note's line on what the model may already know counts the unpublished seeded works without naming them",
          "1 unpublished work(s) of yours, not named here" in knows and "Has the gain changed" not in knows)
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    cmd_test(study, A(what="working-data", by="agent:analyst"))
    cmd_request_registration(study, A(by="agent:coordinating"))
    asked = (study.d / "registration-request" / "EVIDENCE.md").read_text()
    check("0.55 own claim: the request to register says, above its summary, that the study tests your own claim",
          "**This tests your own claim.**" in asked and asked.index("**This tests your own claim.**") < asked.index("## What you are deciding"))
    _to_registration(study)
    cmd_unblind(study, A(test="held-out", by="agent:coordinating"))
    (tmp / "f.md").write_text(PRACTICE_WORDS + "\n\n" + HS + " A finding drafted from output records.\n")
    cmd_attach(study, A(by="agent:analyst", file=str(tmp / "f.md")))
    _result_page(study, tmp)
    page = (study.d / RESULT_FILE).read_text()
    check("0.55 own claim: the result page says the study tests a claim of your own work, and the line is the tool's, outside the agent's word budget",
          any(ln.startswith(OWN_CLAIM_LINE) for ln in page.splitlines()) and not result_page_problems(study, study.plan(), study.events(), page, output_settings_of(None)))
    gone = "\n".join(ln for ln in page.splitlines() if not ln.startswith(OWN_CLAIM_LINE))
    check("0.55 own claim: a page of such a study without the tool's line is refused",
          any("own claim" in q for q in result_page_problems(study, study.plan(), study.events(), gone, output_settings_of(None))))
    (tmp / "v.md").write_text("APPROVE: the record holds.")
    check("0.55 own claim: a review of a study that tests the scientist's own claim that does not speak to confirmation bias is refused",
          "confirmation bias" in _refusal(cmd_review, study, A(by="agent:review", verdict="approve", file=str(tmp / "v.md")))
          and not study.last("review.verdict"))
    (tmp / "v.md").write_text("APPROVE: the record holds.\n\nConfirmation bias: the hold-out is data the 2019 note did not use, and no choice favours it.\n")
    cmd_review(study, A(by="agent:review", verdict="approve", file=str(tmp / "v.md")))
    check("0.55 own claim: a review that speaks to confirmation bias is recorded", bool(study.last("review.verdict")))
    cmd_request_sign_off(study, A(by="agent:coordinating", decision="signed", anchor=_posted(study), evidence=None, comment=None))
    so = (study.d / "sign-off-request" / "EVIDENCE.md").read_text()
    check("0.55 own claim: the request to sign off says, above its summary, that the study tests your own claim and invites confirmation bias",
          "**This tests your own claim.**" in so and "confirmation bias" in so.split("## What you are deciding")[0])
    other = _fresh(tmp / "studies", "STUDY-NOT-OWN")
    check("0.55 own claim: a study started from no claim of the scientist's says none of it", not own_claim_of(other.events())
          and not own_claim_alert(other.events()) and bias_review_problem(other.events(), "APPROVE") is None)


def _selftest_055_referee_and_method(tmp: Path, check) -> None:
    """0.55.0: the referee's task asks about confirmation bias for a study of the scientist's own claim, and its report must answer; a method's
    provenance from your library names a confirmed method of your own work."""
    _seed_home(tmp, studies=tmp / "studies")
    req = tmp / "request.md"
    req.write_text("# Request\n\n**What I want to know.** Does my 2019 result hold?\n")
    study = _fresh(tmp / "studies", "STUDY-REF", start=A(id="STUDY-REF", question=PLAN["question"], by="agent:coordinating", request=str(req),
                                                         from_own_claim="placeholder2019:claim-1"))
    out = tmp / "paper"
    out.mkdir()
    task = referee_task({"study": "STUDY-REF", "venue": {"name": "a journal"}, "citations": [], "figures": []}, out, study)
    check("0.55 referee: the referee's task says the study tests the scientist's own claim and asks about confirmation bias",
          "own work" in task and "`Confirmation bias:`" in task)
    check("0.55 referee: a referee's report of such a study that does not name confirmation bias is refused, and one that does is not",
          bool(bias_review_problem(study.events(), "The draft reads well."))
          and bias_review_problem(study.events(), "Confirmation-bias: the Discussion reads the interval as support, though it holds zero, and the "
                                                  "abstract drops the caveat on the version change entirely.") is None)
    m = method_provenance("placeholder2019:method-1")
    check("0.55 method: the code of a confirmed method of your own work carries its provenance: the entry, that it is yours, the method and where the code is",
          m["library"] == "placeholder2019" and m["own"] and m["candidate"] == "method-1" and m["code"] == "https://example.invalid/code"
          and "same simulation study" in method_provenance_words(m))
    lib = Library.yours()
    entries = lib.entries()
    entries[0]["candidates"][2]["confirmed"] = None
    lib.save(entries, "agent:analyst", "selftest-model", "a method unconfirmed, for the self-test")
    check("0.55 method: an unconfirmed method of your own work is no provenance", "is not a confirmed method" in _refusal(method_provenance, "placeholder2019:method-1"))


ROUND_055 = (_selftest_055_seed, _selftest_055_own_claim, _selftest_055_referee_and_method)


def _selftest_055_review(tmp: Path, check) -> None:
    """0.55.0, after the review: a confirmed dataset withdrawn and corrected; seeding keeps full texts out of a repository; a copied request
    keeps its flag; a start that names no claim is told of the confirmed ones; the review's own line on confirmation bias; a study's entry
    taken by the file your library keeps."""
    studies = tmp / "studies"
    paper = _seed_home(tmp, studies=studies)
    library_confirm(A(id="placeholder2019", candidate="dataset-1", by="agent:analyst", withdraw=True, studies=None, **OWN_SAID))
    lines = [json.loads(x) for x in (studies / "held-out-proposals.jsonl").read_text().splitlines()]
    c = Library.yours().find("placeholder2019")["candidates"][0]
    check("0.55 review H1: the scientist withdraws a confirmed dataset, told the agent: a withdrawn line on its record, the history keeping both",
          [ln["kind"] for ln in lines] == [ANALYSED_KIND, WITHDRAWN_KIND] and c["confirmed"] is None and c["withdrawn"]["standing"] == TOLD
          and [h["kind"] for h in c["history"]] == ["confirmed", "withdrawn"])
    check("0.55 review H1: a withdrawal is the scientist's word, told to the agent",
          "told to the agent" in _refusal(library_confirm, A(id="placeholder2019", candidate="claim-1", by="agent:analyst", withdraw=True, studies=None)))
    library_confirm(A(id="placeholder2019", candidate="dataset-1", by="agent:analyst", studies=str(studies), **OWN_SAID))
    check("0.55 review H1: confirmed again, the dataset is working data again on its record",
          [json.loads(x)["kind"] for x in (studies / "held-out-proposals.jsonl").read_text().splitlines()][-1] == ANALYSED_KIND)
    repo = tmp / "a-repository"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True, capture_output=True, stdin=subprocess.DEVNULL)
    (repo / "mine.md").write_text(OWN_PAPER.replace("2019", "2020"))
    base = dict(by="agent:analyst", unpublished=True, title="Another note of mine", authors="Placeholder, Pat", year=2020, no_lookup=True, **OWN_SAID)
    check("0.55 review M1: seeding a file inside a git repository is refused: a full text never goes in a repository",
          "inside a git repository" in _refusal(library_seed, A(what_to_add=str(repo / "mine.md"), **base)))
    (tmp / "outside.md").write_text(OWN_PAPER.replace("2019", "2021"))
    os.environ["SCIENCE_FACTORY_HOME"] = str(repo / ".sfhome")
    try:
        said = _refusal(library_seed, A(what_to_add=str(tmp / "outside.md"), **base))
    finally:
        os.environ["SCIENCE_FACTORY_HOME"] = str(tmp / "home")
    check("0.55 review M1: seeding into a library inside a git repository is refused", "your library" in said and "inside a git repository" in said)
    req = tmp / "request.md"
    req.write_text("# Request\n\n**What I want to know.** Does my 2019 result hold?\n")
    first = _fresh(studies, "STUDY-FIRST", start=A(id="STUDY-FIRST", question=PLAN["question"], by="agent:coordinating", request=str(req),
                                                   from_own_claim="placeholder2019:claim-1"))
    copied = tmp / "copied-request.md"
    shutil.copyfile(first.d / "request.md", copied)
    check("0.55 review M2: a copied request that says it tests your own claim cannot start a study without the claim",
          "says it tests your own claim" in _refusal(cmd_start, Study(studies / "STUDY-COPY"), A(id="STUDY-COPY", question=PLAN["question"],
                                                                                                    by="agent:coordinating", request=str(copied))))
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        cmd_start(Study(studies / "STUDY-PLAIN"), A(id="STUDY-PLAIN", question=PLAN["question"], by="agent:coordinating", request=str(req)))
    check("0.55 review M3: a start that names no claim is told of the confirmed claims of your own work", "placeholder2019:claim-1" in err.getvalue())
    ev = first.events()
    for text, ok, what in (("No confirmation bias.", False, "a bare denial"),
                           ("Confirmation bias: " + own_claim_paragraph(own_claim_of(ev)), False, "a copy of the tool's paragraph"),
                           ("Confirmation bias: choices that favour the claim, a reading kinder to it than the record allows.", False, "the tool's list"),
                           ("The review mentions confirmation bias in passing and nothing more, as a word, which is not an answer of any kind.", False, "the phrase outside the line"),
                           ("Confirmation-bias: the plan dropped the 2010 to 2016 months that carried the 2019 note's result, which cuts against it, "
                            "and the caveats keep the version change.", True, "a line of the reviewer's own, hyphen and all")):
        check(f"0.55 review M4: a review's line on confirmation bias: {what} is " + ("accepted" if ok else "refused"),
              (bias_review_problem(ev, text) is None) == ok)
    check("0.55 review M4: status says what the tool checked of the held-out data, and what the reviewer's line is for",
          "checked the held-out data against the scientist's seeded datasets" in stage_of(first, FACTORY).get("own_claim", ""))
    check("0.55 review L1: the refusal of `seed --study` names a door that opens: the DOI, or the file your library keeps",
          "the file your library keeps" in _refusal(library_seed, A(what_to_add=str(paper), study=str(first.d), **base)))


ROUND_055 += (_selftest_055_review,)


def _selftest_0551_no_group_library(tmp: Path, check) -> None:
    """0.55.1 (the tailoring guide): no group library is built, so no skill tells the agent to say a library can be added to a group."""
    skills = sorted([*FACTORY.glob("skills/*/SKILL.md"), *FACTORY.glob("agents/*/skills/*/SKILL.md")])
    promising = [str(p.relative_to(FACTORY)) for p in skills
                 if re.search(r"add (?:it|them|their library|your library) to a group|unless (?:they|you) add", p.read_text(), re.I)]
    seed = (FACTORY / "agents" / "analyst" / "skills" / "seed-from-your-work" / "SKILL.md").read_text()
    check("0.55.1 no skill says a library can be added to a group, which nothing builds; seed-from-your-work says a group's library is not built yet",
          bool(skills) and not promising and "a library shared by a group is not built yet" in seed)


ROUND_055 += (_selftest_0551_no_group_library,)


# ---- factory version 0.56.0: the cases each criterion is computed over, fixed with the criteria ------------------------------------
WARM_CASES = '["kind", "edge-low", "edge-high", "far"]'


def _selftest_056_cases(tmp: Path, check) -> None:
    """0.56.0 (the referee of the warming paper, 0.54b point 2): a plan's first simulation study computed coverage over every case, a warm
    end included, and failed; the estimate registered after it computed coverage of the same name, at the same value, over the cases
    without a warm end, and passed, while the record said nothing had changed. The cases each criterion is computed over are fixed
    with the criteria at the first run that names them; an estimate, or any later plan, that computes one over other cases fails until
    the person's change is recorded with its reason, which the registration request and the result page show."""
    every = '["no speed-up", "the edge", "no speed-up, warm end", "the edge, warm end"]'
    cool = '["no speed-up", "the edge"]'
    study = _fresh(tmp / "studies", "CASES-1", power=0.3)  # the first plan's rule cannot decide, as the warming demo's could not
    (study.d / "toy.py").write_text((study.d / "toy.py").read_text().replace(WARM_CASES, every))
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    first = study.last("test.run", test="simulation-study")
    check("0.56 cases: the first run of the simulation study records the cases each criterion was computed over",
          first["data"]["exit"] == 0 and ((first["data"].get("cases") or {}).get("r") or {}).get("coverage_when_true") == sorted(json.loads(every)))
    plan = {k: v for k, v in study.plan().items() if k != "rules"}
    plan.update(study_kind="estimate", estimates=_estimate_plan()["estimates"])  # an estimate, under another id, at the same 0.90
    study.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
    (study.d / "toy.py").write_text(ESTIMATE_TOY.replace("COVERAGE", "0.94").replace(WARM_CASES, cool))
    said = _refusal(cmd_test, study, A(what="simulation-study", by="agent:analyst"))
    ran = study.last("test.run", test="simulation-study")
    check("0.56 cases: an estimate that computes coverage over fewer cases than the first plan did is refused, naming the cases left out "
          "and the command that records a change" + ("" if "leaving out" in said else f" (said: {said[:200]})"),
          ran["data"]["exit"] == 91 and "leaving out" in said and '"no speed-up, warm end"' in said and "criteria-change" in said)
    cmd_test(study, A(what="working-data", by="agent:analyst"))
    said = _refusal(cmd_request_registration, study, A(by="agent:coordinating"))
    check("0.56 cases: and the registration request is refused while it stands" + ("" if "not passed" in said else f" (said: {said[:160]})"),
          "simulation" in said and "not passed" in said)
    check("0.56 cases: a change of cases recorded by whoever ran the tests is refused",
          "ran this study's tests" in _refusal(cmd_criteria_change, study, A(by="agent:analyst", reason="the warm end is not where the real warm years fall",
                                                                             told_by="the scientist")))
    cmd_criteria_change(study, A(by="agent:coordinating", reason="the simulated warm end is not where the real warm years fall", told_by="the scientist"))
    changed = study.last("criteria.changed")["data"]
    moved = [c for c in changed["changes"] if c.get("cases")]
    check("0.56 cases: the recorded change names the cases before and after, those left out, the reason and who asked",
          len(moved) == 1 and moved[0]["field"] == "coverage_when_true" and moved[0]["cases"]["left_out"] == ["no speed-up, warm end", "the edge, warm end"]
          and changed["to"]["cases"]["e"]["coverage_when_true"] == sorted(json.loads(cool)) and changed["told_by"] == "the scientist")
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    check("0.56 cases: once the change is recorded, the simulation study passes on the new cases",
          study.last("test.run", test="simulation-study")["data"]["exit"] == 0)
    cmd_test(study, A(what="working-data", by="agent:analyst"))
    cmd_request_registration(study, A(by="agent:coordinating"))
    asked = (study.d / "registration-request" / "EVIDENCE.md").read_text()
    top = asked.split("## What you are deciding")[0]
    check("0.56 cases: the registration request says at its top that what the criterion is computed over changed, with the cases left out, "
          "when and why", "now uses 2 cases" in top and "leaves out" in top and "warm end is not where the real warm years fall" in top
          and "did not move" in top and not common.top_problems(asked))
    check("0.56 cases: and in its details beside the criterion",
          "CHANGED after the simulation study first ran, from computed over 4 cases" in asked)
    _to_registration(study, by="human:throwaway-placeholder")
    cmd_unblind(study, A(test="held-out", by="agent:coordinating"))
    (tmp / "cases-finding.md").write_text(PRACTICE_WORDS + "\n\n" + ESTIMATE_WORDS + "\n\nThe gain is 1.02 times the reference, with a 95 percent interval from 0.98 to 1.06.\n")
    cmd_attach(study, A(by="agent:analyst", file=str(tmp / "cases-finding.md")))
    _result_page(study, tmp)
    page = (study.d / RESULT_FILE).read_text()
    check("0.56 cases: the result page carries the tool's line on the change, outside the agent's word budget",
          criteria_alert(study.events()) in page.splitlines() and "leaves out" in page)
    cut = "\n".join(ln for ln in page.splitlines() if not ln.startswith(CRITERIA_LINE))
    check("0.56 cases: a result page without that line is not one the settings allow",
          any("a criterion was changed" in p for p in result_page_problems(study, study.plan(), study.events(), cut, output_settings_of(None))))
    attached = (study.d / study.last("finding.attached")["data"]["file"]).read_text()
    check("0.56 cases: the finding shows the change with its reason", "computed over 4 cases" in attached and "warm end is not where" in attached)
    same = _fresh(tmp / "studies", "CASES-2")
    cmd_test(same, A(what="simulation-study", by="agent:analyst"))
    (same.d / "toy.py").write_text((same.d / "toy.py").read_text().replace(WARM_CASES, json.dumps(list(reversed(json.loads(WARM_CASES))))))
    cmd_test(same, A(what="simulation-study", by="agent:analyst"))
    check("0.56 cases: a later run over the same cases, named in another order, passes and records no change",
          same.last("test.run", test="simulation-study")["data"]["exit"] == 0 and not same.last("criteria.changed"))
    blank = _fresh(tmp / "studies", "CASES-3")
    (blank.d / "toy.py").write_text((blank.d / "toy.py").read_text().replace('"computed_over": ' + WARM_CASES, '"note": "no cases named"'))
    said = _refusal(cmd_test, blank, A(what="simulation-study", by="agent:analyst"))
    check("0.56 cases: an output record that does not name the cases a criterion was computed over fails the simulation study, saying what to add, and, as the first run, fixes them as every case it ran"
          + ("" if "computed_over" in said else f" (said: {said[:160]})"),
          "computed_over" in said and blank.last("test.run", test="simulation-study")["data"]["exit"] == 95
          and blank.last("test.run", test="simulation-study")["data"]["cases"] == {"r": {f: [ALL_CASES] for f in ("coverage_when_true", "false_confirm_at_edge_max", "false_confirm_when_false", "false_refute_at_edge_max", "power_to_refute_when_false")}})
    per = cases_of_block({"computed_over": {"a": ["x", "y"], "b": ["x"]}}, ["a", "b", "c"])
    check("0.56 cases: `computed_over` is one list for every criterion or one list for each, and a criterion it leaves out is named",
          per == ({"a": ["x", "y"], "b": ["x"]}, ["c"]) and cases_of_block({"computed_over": ["y", "x"]}, ["a"]) == ({"a": ["x", "y"]}, []))


ROUND_056 = (_selftest_056_cases,)


CI_COMMANDS = (  # every command the single Linux job of checks.yml ran before factory version 0.56.0, which split it in three
    "tools/check_factory.py", "tools/check_factory.py --selftest", "--summary git:HEAD^:factory factory", "tools/sf.py selftest",
    "methods/built-in-pairing/pair_records.py --selftest", "tools/sf.py check-plan --study examples/stand-alone/system-trial",
    "methods/gain/system_trial.py blind-test --template examples/stand-alone/system-trial --n 20", "tools/sandbox.py --selftest",
    "tools/explore.py selftest", "tools/knowledge.py selftest", "tools/wiki_server.py --selftest", "tools/factory_server.py --selftest",
    "tools/held_out.py selftest", "tools/stac.py selftest", "tools/hub.py selftest", "tools/waiting.py --selftest",
    "tools/factory_update.py selftest", "tools/report.py --selftest", "tools/doctor.py --selftest", "tools/check_roles.py --selftest",
    "tools/check_words.py --selftest", "factory/harnesses/claude-code/render.py --check", "factory/harnesses/claude-code/render.py --selftest",
    "factory/harnesses/claude-code/run_role.py --selftest", "factory/harnesses/github/verify_request.py --selftest",
    "factory/harnesses/github/record_act.py --selftest", "factory/harnesses/github/verify_acts.py --selftest",
    "factory/harnesses/local/sandboxed.py --selftest", "factory/agents/analyst/skills/explore-a-record/scripts/describe_record.py --selftest",
    "factory/agents/analyst/skills/explore-a-record/scripts/plot_xy.py --selftest", "examples/hub/run.py --remove",
    'UV_NATIVE_TLS= "$RUNNER_TEMP/py/bin/python" examples/stand-alone/run.py --remove')


def _selftest_056_ci(tmp: Path, check) -> None:
    """0.56.0: the Linux checks run as three jobs side by side; every command the single job ran still runs, the job named "from this
    repository alone" stays for branch protection, each job has a limit, and the macOS job is as it was."""
    ci = TOOL.parent.parent / ".github" / "workflows" / "checks.yml"
    if not ci.is_file():  # a copy of the tools without the repository's workflows
        return
    jobs = yaml.safe_load(ci.read_text()).get("jobs") or {}
    linux = {k: j for k, j in jobs.items() if j.get("runs-on") == "ubuntu-latest"}
    runs = [str(st.get("run", "")) for j in linux.values() for st in j.get("steps") or []]
    lost = [c for c in CI_COMMANDS if not any(c in r for r in runs)]
    check("0.56 CI: every command of the single Linux job still runs in one of the Linux jobs" + ("" if not lost else f" (missing: {lost[:3]})"),
          not lost and sum("examples/stand-alone/run.py" in r for r in runs) == 3 and sum("examples/hub/run.py --remove" in r for r in runs) == 2)
    check("0.56 CI: three Linux jobs, one of them still named \"from this repository alone\", each with a limit of 30 minutes or less",
          len(linux) == 3 and any(j.get("name") == "from this repository alone" for j in linux.values())
          and all(isinstance(j.get("timeout-minutes"), int) and j["timeout-minutes"] <= 30 for j in linux.values()))
    mac = jobs.get("macos") or {}
    check("0.56 CI: the macOS job is as it was: its name, its limit, and the study tool's self-test and the stand-alone example under Seatbelt",
          mac.get("name") == "on macOS, with Seatbelt" and mac.get("timeout-minutes") == 40
          and any("tools/sf.py selftest" in str(st.get("run", "")) for st in mac.get("steps") or [])
          and any("examples/stand-alone/run.py" in str(st.get("run", "")) for st in mac.get("steps") or []))
    steps = [st for j in linux.values() for st in j.get("steps") or []]
    with_env = sorted((str(st.get("run", "")).strip(), json.dumps(st.get("env"), sort_keys=True)) for st in steps if st.get("env"))
    expected = sorted([
        ("uv run --no-config methods/gain/system_trial.py blind-test --template examples/stand-alone/system-trial --n 20", json.dumps({"SF_GIVEN_SEED": "4721093386"})),
        ("uv run --no-config examples/hub/run.py --remove", json.dumps({"UV_NATIVE_TLS": "true"})),
        ("uv run --no-config examples/stand-alone/run.py", json.dumps({"UV_NATIVE_TLS": "true"}))])
    plain = [str(st.get("run", "")).strip() for st in steps if not st.get("env")]
    check("0.56 CI: each step keeps the environment it had in the single job (the blind test's seed, the setting on the second hub run and "
          "the second stand-alone run, and no other)" + ("" if with_env == expected else f" (found: {with_env})"),
          with_env == expected and plain.count("uv run --no-config examples/hub/run.py --remove") == 1
          and plain.count("uv run --no-config examples/stand-alone/run.py") == 1)


ROUND_056 += (_selftest_056_ci,)


def _sim_toy(study: Study, blocks: dict, kind: str = "rules") -> None:
    """The study's toy.py, its simulation study writing exactly these blocks (each with its echo of the plan's rule or estimate)."""
    plan = study.plan()
    out = {kind: {}}
    for iid, block in blocks.items():
        item = next(x for x in items_of(plan) if x["id"] == iid)
        echo, tested = tested_of(item)
        out[kind][iid] = {**block, echo: tested}
    head = ("import json, sys\nif sys.argv[1] == 'simulation-study':\n    json.dump(" + repr(out) + ", open(sys.argv[2], 'w'))\n"
            "    sys.exit(0)\n")
    (study.d / "toy.py").write_text(head + TOY.replace("POWER", "0.9").replace("TESTED", "None"))


RULE_RATES = {"power_to_refute_when_false": 0.9, "false_confirm_when_false": 0.0, "false_confirm_at_edge_max": 0.04, "false_refute_at_edge_max": 0.04}
SIX = ["0", "0.05", "0.10", "0.25", "0 warm end", "0.05 warm end"]
FOUR = ["0", "0.05", "0.10", "0.25"]


def _to_estimate(study: Study, blocks: dict) -> None:
    plan = {k: v for k, v in study.plan().items() if k != "rules"}
    plan.update(study_kind="estimate", estimates=_estimate_plan()["estimates"])
    study.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
    _sim_toy(study, blocks, kind="estimates")


def _selftest_056_review(tmp: Path, check) -> None:
    """0.56.0, the review (FIX-LIST-REVIEW.md): M1, an estimate under a new id escaped the case check when two earlier rules had
    different cases; M2, a first run that named no cases left them to be fixed by a later run, under another plan. L1, the notice says
    what the criterion measured over each set; L3, the paper's fact sheet says which criterion's cases changed and how."""
    plan = copy_of(PLAN)
    second = copy_of(plan["rules"][0])
    second.update(id="r2", role="secondary")
    second["power_evidence"]["path"] = "rules.r2"
    plan["rules"].append(second)
    two = _fresh(tmp / "studies", "REVIEW-M1", plan=plan)
    _sim_toy(two, {"r": {**RULE_RATES, "coverage_when_true": 0.858, "computed_over": SIX},
                   "r2": {**RULE_RATES, "coverage_when_true": 0.95, "computed_over": ["0", "0.05"]}})
    cmd_test(two, A(what="simulation-study", by="agent:analyst"))
    _to_estimate(two, {"e": {"coverage_when_true": 0.917, "computed_over": FOUR}})
    said = _refusal(cmd_test, two, A(what="simulation-study", by="agent:analyst"))
    check("0.56 review M1: an estimate under a new id, over fewer cases than the primary rule it replaced, is refused when the earlier plan's "
          "two rules had different cases" + ("" if "leaving out" in said else f" (said: {said[:160]})"),
          two.last("test.run", test="simulation-study")["data"]["exit"] == 91 and "for r" in said and '"0 warm end"' in said)
    cmd_criteria_change(two, A(by="agent:coordinating", reason="the simulated warm end is not where the real warm years fall", told_by="the scientist"))
    alert = criteria_alert(two.events())
    check("0.56 review L1: the notice says what the criterion measured over the cases fixed first, and that it failed there, and what it measures now",
          "0.86, short of the at least 0.90 it needs" in alert and "0.92, meeting it" in alert and "did not move" in alert)
    _to_estimate(two, {"e": {"coverage_when_true": 0.917, "computed_over": FOUR}})
    cmd_test(two, A(what="simulation-study", by="agent:analyst"))
    facts = simulation_facts(two, two.plan(), two.events(), 2) or {}
    ch = (facts.get("criteria_changes") or [{}])[0]
    check("0.56 review L3: the paper's fact sheet says which criterion's cases changed, how, when and why",
          ch.get("criterion") == common.rate_name("coverage_when_true") and ch.get("of") == "e" and ch.get("what") == "its cases"
          and "leaves out" in ch.get("change", "") and "warm end is not where" in ch.get("because", ""))
    same = _fresh(tmp / "studies", "REVIEW-M1-SAME", plan=plan)
    _sim_toy(same, {"r": {**RULE_RATES, "coverage_when_true": 0.93, "computed_over": SIX},
                    "r2": {**RULE_RATES, "coverage_when_true": 0.95, "computed_over": ["0", "0.05"]}})
    cmd_test(same, A(what="simulation-study", by="agent:analyst"))
    _to_estimate(same, {"e": {"coverage_when_true": 0.93, "computed_over": SIX}})
    cmd_test(same, A(what="simulation-study", by="agent:analyst"))
    check("0.56 review M1: the primary estimate over the primary rule's cases passes, though the secondary rule had others",
          same.last("test.run", test="simulation-study")["data"]["exit"] == 0)


def _selftest_056_review_m2(tmp: Path, check) -> None:
    """0.56.0, the review M2: a first run that names no cases fixes them as every case of that run, so a later plan naming fewer is a change."""
    ALL_CASES = globals().get("ALL_CASES", "(none before 0.56.0's review)")  # the tool's mark; a tool before the review has none
    blank = _fresh(tmp / "studies", "REVIEW-M2")
    _sim_toy(blank, {"r": {**RULE_RATES, "coverage_when_true": 0.858}})
    said = _refusal(cmd_test, blank, A(what="simulation-study", by="agent:analyst"))
    first = blank.last("test.run", test="simulation-study")["data"]
    check("0.56 review M2: a first run that names no cases fails, and fixes them as every case of that run, recorded",
          first["exit"] == 95 and first.get("cases") == {"r": {"coverage_when_true": [ALL_CASES], "false_confirm_at_edge_max": [ALL_CASES],
                                                                "false_confirm_when_false": [ALL_CASES], "false_refute_at_edge_max": [ALL_CASES],
                                                                "power_to_refute_when_false": [ALL_CASES]}}
          and "every case it ran" in said)
    _to_estimate(blank, {"e": {"coverage_when_true": 0.917, "computed_over": FOUR}})
    said = _refusal(cmd_test, blank, A(what="simulation-study", by="agent:analyst"))
    check("0.56 review M2: a later plan that names its cases for the first time, an estimate under another id, is refused until the change is "
          "recorded" + ("" if "every case of the first run" in said else f" (said: {said[:160]})"),
          blank.last("test.run", test="simulation-study")["data"]["exit"] == 91 and "every case of the first run" in said)
    cmd_criteria_change(blank, A(by="agent:coordinating", reason="the first run did not say its cases; these are the four without a warm end",
                                 told_by="the scientist"))
    cmd_test(blank, A(what="simulation-study", by="agent:analyst"))
    check("0.56 review M2: once recorded, it passes, and the notice says the first run named none and what it measured then",
          blank.last("test.run", test="simulation-study")["data"]["exit"] == 0
          and "every case of the first run, which named none" in criteria_alert(blank.events()) and "0.86" in criteria_alert(blank.events()))


ROUND_056 += (_selftest_056_review, _selftest_056_review_m2)


# ---- factory version 0.57.0: the paper draft is a paper ---------------------------------------------------------------------------
FOUND_GOOD = {"products_used": ["Toy record"], "works": [
    {"name": "toy-data", "kind": "data", "role": "data", "product": "Toy record", "title": "The Toy record of synthetic values, version 2",
     "authors": "Toy Record Team", "year": 2026, "where": "Some Data Centre", "url": "https://data.example.org/toy-record",
     "why": "It is the provider's citation for the product the study analysed.", "read": "the dataset's page",
     "passage": {"at": "the dataset's page", "text": "The Toy record holds synthetic monthly values for testing methods."}},
    {"name": "ruiz", "kind": "prior", "role": "context", "title": "A toy method gains nothing on new data", "authors": "Ruiz, Ana; Okafor, Ben",
     "year": 2025, "where": "Journal of Toy Results 3, 1-9", "doi": "10.5555/ruiz-2025", "url": "https://journal.example.org/ruiz-2025",
     "why": "It is the main prior result against a gain, on other data.", "read": "abstract",
     "passage": {"at": "abstract", "text": "On data withheld in advance the toy method shows no gain over its reference."}}]}


def _found(tmp: Path, study: Study, given: dict, **more) -> str:
    f = tmp / "found.yaml"
    f.write_text(yaml.safe_dump(given, sort_keys=False, allow_unicode=True))
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            library_find(A(study=str(study.d), by="agent:writer", file=str(f), **more))
    except Refused as r:
        return f"REFUSED: {r}"
    return buf.getvalue()


def _selftest_057_figures(tmp: Path, check) -> None:
    """0.57.0, figures sit with their text: each figure [H], right after the Results paragraph that opens with it and inside Results; a
    caption is short and stands alone; every figure is referred to in the text before it appears."""
    study, out = _writer_study(tmp)
    SETTINGS_CLI[:] = ["outputs.paper_draft.genre=trend-detection-letter"]
    try:
        _products_said(study)  # after the review: with a genre the draft waits for the scientist's word on the products used
        _plan_figures(tmp, study, out)
        good = dict(PLAN_WORDS_GOOD, methods=PAPER_WORDS_GOOD["methods"] + " The plan was preregistered before the withheld year was read.")
        long_caption = "The gain of the toy method on the withheld year with its interval. " + "It is drawn from the archived output of the analysis. " * 7
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "long", dict(good, captions={"the-result": long_caption}))))
        check("0.57 figures: a caption of more than 60 words is refused", "the caption of the-result takes" in said and "at most 60" in said)
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(
            tmp, "leans", dict(good, captions={"the-result": "The gain on the withheld year with its 95 percent interval; see the text for the method."}))))
        check("0.57 figures: a caption that sends the reader to the text is refused", "sends the reader elsewhere" in said)
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "good", good)))
        tx = (out / "draft.tex").read_text() if (out / "draft.tex").is_file() else ""
        results = tx.split("\\section{Results}")[1].split("\\section{Discussion}")[0] if "\\section{Results}" in tx else ""
        check("0.57 figures: every figure is set [H] with the float package, inside Results, each right after the paragraph that opens with it, "
              "the paragraph's last lines tied to it (after the review, M5: no page break asked before the paragraph)"
              + (f" (said: {said[:300]})" if said else ""),
              not said and "\\usepackage{float}" in tx and tx.count("\\begin{figure}[H]") == 3 == tx.count("\\begin{figure}") == results.count("\\begin{figure}")
              and "\\sfneed" not in tx and len(re.findall(r"\{\\widowpenalties 3 10000 10000 0\\relax\n[^\n]+\n\\par\}\\nopagebreak\n\n\\begin\{figure\}\[H\]", tx)) == 3
              and results.index("Figure 1 shows") < results.index("the-result.png") < results.index("Figure 2 sets") < results.index("where-it-sits.png")
              < results.index("Figure 3 gives") < results.index("coverage.png"))
        md = (out / "draft.md").read_text()
        blocks = md_to_blocks(md, yaml.safe_load((out / FACTS_FILE).read_text()))
        para = "Figure 2 sets that interval"
        moved = md.replace("![Figure 2](figures/where-it-sits.png)\n\n", "").replace(para, "![Figure 2](figures/where-it-sits.png)\n\n" + para, 1)
        check("0.57 figures: the figures of a draft are each referred to before they appear; one moved above its paragraph is found",
              not figure_order_problems(blocks) and "Figure 2 appears before any text refers to it" in " ".join(
                  figure_order_problems(md_to_blocks(moved, yaml.safe_load((out / FACTS_FILE).read_text())))))
    finally:
        SETTINGS_CLI[:] = []
    plain, plain_out = _paper_study(tmp, "STUDY-PE"), tmp / "paper-drafts" / "STUDY-PE"
    said = _refusal(cmd_paper_draft, plain, A(by="agent:writer", no_compile=True, words=_paper_words(
        tmp, "unreferred", dict(PAPER_WORDS_GOOD, results="The gain was 0.26 times the reference (95 percent interval -0.13 to 0.64)."))))
    check("0.57 figures: without a figure plan, a figure no paragraph refers to is refused, and nothing is written",
          "Figure 1 appears before any text refers to it" in said and not (plain_out / "draft.md").is_file())


def _selftest_057_body(tmp: Path, check) -> None:
    """0.57.0, the paper body is a paper: the evidence lists go to the notes for the authors, with a one-line placeholder for each part that
    is yours; no field of the record, tool message or error text is printed, and a check refuses them; a retraction that could not be
    asked goes to the notes and the referee's task; Open Research is prose, and the checksums are one table of the Supporting Information."""
    study, out = _writer_study(tmp)
    cmd_paper_draft(study, A(by="agent:writer", no_compile=True))
    md, notes, task = (out / "draft.md").read_text(), (out / NOTES_FILE).read_text(), (out / "referee-task.md").read_text()
    body = md.split("## Supporting Information")[0]
    check("0.57 body: the skeleton marks the Introduction and the Discussion with one line each, and their evidence is in the notes for the "
          "authors, never in the draft",
          md.count("*[For you to write: ") == 2 and "The estimate: 0.26 times the reference (95 percent interval -0.13 to 0.64)" in notes
          and "The estimate: 0.26 times" not in md and "## For the Introduction" in notes and "## For the Discussion" in notes)
    check("0.57 body: the draft names no field of the fact sheet, and holds no error text of the retraction check; the notes and the "
          "referee's task say which works could not be asked",
          not leak_problems(md, (), leak_names(yaml.safe_load((out / FACTS_FILE).read_text()), study_records(study))) and "results.estimate" not in md
          and "could not be asked" not in md and "no network in the self-test" not in md
          and "## Retraction not checked" in notes and "- klemes1986: never checked" in notes
          and "The retraction of these works could not be asked" in task and "- foster2011: never checked" in task)
    o = body.split("## Open Research")[1].split("## Use of AI")[0]
    table = md.split("Identifiers and checksums")[1] if "Identifiers and checksums" in md else ""
    plan_sha = study.last("registration.recorded")["data"]["plan_sha"]
    check("0.57 body: Open Research is prose with no checksum, and the checksums are one table of the Supporting Information",
          not re.search(r"\b[0-9a-f]{40,}\b", o) and "The analysis plan, its code and the data were fixed and checksummed" in o and "\n- " not in o
          and f"| the analysis plan fixed in advance | {plan_sha} |" in table and "| the seed of the simulations |" in table)
    for name, slot, text, shows in (
            ("field", "conclusions", "One synthetic year cannot say whether the toy method helps (the_result_in_words.caveats).", "the_result_in_words.caveats"),
            ("error", "data", PAPER_WORDS_GOOD["data"] + " The check of the record ended with Tunnel connection failed, as the proxy said.", "Tunnel connection failed")):
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, name, dict(PAPER_WORDS_GOOD, **{slot: text}))))
        check(f"0.57 body: the writer's words that print {'a field of the record' if name == 'field' else 'an error text'} are refused, and nothing is written",
              shows in said and "Nothing was written" in said and "which a paper never prints" in said)
    names = leak_names(dict(yaml.safe_load((out / FACTS_FILE).read_text()), retraction_not_checked_now=[]))
    check("0.57 body: the leak check finds a field's name, a tool's message, the factory's words for the scientist and a citation key the "
          "library does not hold; a key it holds, a link and plain prose pass",
          all(leak_problems(f"## 5 Discussion\n\n{t}\n", (), names) for t in (
              "The estimate (results.estimate) is small.", "Run sf.py library check before you submit.", "The sign-off: approved by you, on this machine (local).",
              "Others disagree [@nobody2020].", "It was retraction_not_checked_now when written."))
          and not leak_problems("## 5 Discussion\n\nOthers agree [@klemes1986], as the record at <https://example.org/a_b/c_d.e> shows, in 2 of 3 cases.\n", {"klemes1986"}, names))
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "ok", PAPER_WORDS_GOOD)))
    md = (out / "draft.md").read_text()
    (out / "draft.md").write_text(md.replace("## 6 Conclusions", "The estimate (results.estimate) is small.\n\n## 6 Conclusions"))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        said2 = _refusal(cmd_paper_draft, study, A(by="agent:writer", check=True))
    check("0.57 body: the draft's check finds a field's name typed into the draft as it stands (a flag in your text since the review, M3; a "
          "refusal in the writer's words)" + (f" (said: {said[:200]} | {said2[:200]})" if said or said2 else ""),
          not said and "shows results.estimate, which a paper never prints" in said2 + buf.getvalue())
    tx = (out / "draft.tex").read_text()
    check("0.57 body: a table of the Supporting Information keeps its size unless it is wider than the line (it was scaled up to the line)",
          "\\newcommand{\\fittable}" in tx and "\\resizebox{\\linewidth}{!}{\\begin{tabular}" not in tx and tx.count("\\fittable{\\begin{tabular}") >= 2)


def _selftest_057_literature(tmp: Path, check) -> None:
    """0.57.0, finding the literature: `library find` lists what the genre expects, takes the works proposed with a kind, a role, the address
    read and a passage each, and adds them on the scientist's word through `library add`, by address where a work has no DOI; a product
    used without its data citation refuses the draft; a kind of work the genre expects and the library lacks is a flag the scientist answers."""
    study, out = _writer_study(tmp)
    SETTINGS_CLI[:] = ["outputs.paper_draft.genre=trend-detection-letter"]
    try:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            library_find(A(study=str(study.d), by="agent:writer", list=True))
        sheet = yaml.safe_load((out / FIND_LIST).read_text()) if (out / FIND_LIST).is_file() else {}
        check("0.57 find: the list says what a letter of the genre cites, kind by kind, beside what the library holds, and how many works",
              sheet.get("works_usually") == [15, 30] and set(sheet.get("kinds") or {}) == {"data", "prior", "method", "review", "out-of-sample"}
              and sheet["kinds"]["method"]["held"] == ["foster2011"] and "flag: a trend-detection letter usually cites" in buf.getvalue())
        check("0.57 find: only the analyst or the writer finds the literature",
              "is the analyst's or the writer's" in _refusal(library_find, A(study=str(study.d), by="agent:review", list=True)))
        bad = copy_of(FOUND_GOOD)
        del bad["works"][1]["passage"]
        bad["works"][0]["product"] = ""
        said = _found(tmp, study, bad)
        check("0.57 find: a work proposed without a passage quoted from what was read, and a data citation that names no product, are refused",
              said.startswith("REFUSED") and "ruiz: quote a passage from what you read" in said and "toy-data: a data citation has role data and names its product" in said)
        none = copy_of(FOUND_GOOD)
        del none["works"][0]
        check("0.57 find: a product the study used with no data citation proposed or held is refused at the proposal",
              "Toy record is a product the study used, and nothing proposed or held is its data citation" in _found(tmp, study, none))
        said = _found(tmp, study, FOUND_GOOD)
        check("0.57 find: the works proposed are listed for the scientist, each as a paper cites it, with its kind, how much was read, the address read and its passage",
              "2 work(s) proposed" in said and "- ruiz: Ruiz and Okafor (2025), A toy method gains nothing on new data, a prior result;" in said
              and "Read as an abstract, at https://journal.example.org/ruiz-2025" in said and (out / FOUND_PAGE).is_file())
        check("0.57 find: the confirmation is the scientist's word, never the agent's own",
              "as their word told to the agent" in _refusal(library_find, A(study=str(study.d), by="agent:writer", confirm=True, works=2)))
        library_find(A(study=str(study.d), by="agent:writer", confirm=True, works=2, told_by="Ada Scientist", in_words="Add Ruiz; leave the data citation, I will find a better one.",
                       leave_out=["toy-data"]))
        entries = {e["id"]: e for e in Library.of_study(study.d).entries()}
        ruiz = entries.get("ruiz2025") or {}
        check("0.57 find: a confirmed work enters through the library's one way in, as given when its DOI cannot be read, with its kind, the address "
              "read, its passage, its role proposed and the scientist's word; a work left out does not enter",
              (ruiz.get("found") or {}) == {"kind": "prior", "at": "https://journal.example.org/ruiz-2025", "read": "abstract"} and ruiz.get("doi") == "10.5555/ruiz-2025"
              and ((ruiz.get("origin") or {}).get("confirmed") or {}).get("told_by") == "Ada Scientist" and (ruiz.get("role") or {}).get("is") == "context"
              and ruiz["passages"][0]["at"] == "abstract" and "doi_not_read" in ruiz["metadata"] and not any("toy" in k for k in entries))
        m = Manuscript(out)
        check("0.57 find: the products the study named are on the manuscript's record with the confirmation; one whose data citation was left out "
              "is asked about (after the review, M6)",
              m.last("literature.found.confirmed")["data"]["products_asked"] == ["Toy record"] and products_state(m, study)["asked"] == ["Toy record"])
        roles = copy_of(ROLES_GOOD)
        roles["works"]["ruiz2025"] = {"role": "context", "why": "It is the main prior result against a gain.", "concludes": {
            "says": "On data withheld in advance the toy method shows no gain.", "passage": "abstract", "direction": "no-change"}}
        (tmp / "roles-2.yaml").write_text(yaml.safe_dump(roles))
        manuscript_place(study, A(by="agent:writer", file=str(tmp / "roles-2.yaml")))
        manuscript_place(study, A(by="agent:writer", confirm=True, told_by="Ada Scientist", in_words="Yes, as placed."))
        _plan_figures(tmp, study, out)
        good = dict(PLAN_WORDS_GOOD, methods=PAPER_WORDS_GOOD["methods"] + " The plan was preregistered before the withheld year was read.")
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "nodata", good)))
        check("0.57 literature: a draft of a study whose product has no data citation in its library is refused, and nothing is written",
              "Toy record was named as data the study used, and its data citation was left out" in said and "Nothing was written" in said)
        library_add(A(what_to_add="https://data.example.org/toy-record", study=str(study.d), by="agent:writer", role="data", kind="data", product="Toy record",
                      found_at="https://data.example.org/toy-record", title="The Toy record of synthetic values, version 2", authors="Toy Record Team", year=2026,
                      where="Some Data Centre", passage_at=["the dataset's page"], passage=["The Toy record holds synthetic monthly values for testing methods."]))
        team = Library.of_study(study.d).find("toyrecordteam2026") or {}
        check("0.57 literature: a work with no DOI is added by hand by its address, which is its stable id, and a team is cited by its whole name",
              team.get("stable_id") == "https://data.example.org/toy-record" and cited_forms(team)[0] == "Toy Record Team (2026)"
              and (team.get("found") or {}).get("product") == "Toy record" and product_cited("Toy record", [team]) == ["toyrecordteam2026"])
        roles["works"]["toyrecordteam2026"] = {"role": "data", "why": "It is the provider's citation for the data analysed."}
        (tmp / "roles-3.yaml").write_text(yaml.safe_dump(roles))
        manuscript_place(study, A(by="agent:writer", file=str(tmp / "roles-3.yaml")))
        manuscript_place(study, A(by="agent:writer", confirm=True, told_by="Ada Scientist", in_words="Yes, as placed."))
        _plan_figures(tmp, study, out)
        cited = dict(good, data="The data were synthetic values of the Toy record, made for testing methods [@toyrecordteam2026], withheld from the analysis "
                                "until the plan, its code and the data were preregistered together.")
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "cited", cited)))
        md, bib = (out / "draft.md").read_text(), (out / "references.bib").read_text()
        flags = (last_written(out) or {}).get("flags") or []
        o = md.split("## Open Research")[1].split("## Use of AI")[0] if "## Open Research" in md else ""
        check("0.57 literature: with the data citation the draft is written; Open Research names the data once, with its link, and the code and the "
              "preregistration; BibTeX keeps the team's name whole" + (f" (said: {said[:300]})" if said else ""),
              not said and o.count("The data analysed are") == 1 and "(Toy Record Team, 2026), at <https://data.example.org/toy-record>" in o
              and "The code of the analysis" in o and "author = {{Toy Record Team}}" in bib
              and "\\url{https://data.example.org/toy-record}" in (out / "draft.tex").read_text())
        check("0.57 literature: a kind of work the genre expects and the library lacks is a flag, never a refusal, and the notes for the authors list it",
              any("usually cites" in f and "(review: at least 1, the library holds 0)" in f for f in flags)
              and not any("(count)" in f for f in flags) and "(review: at least 1" in (out / NOTES_FILE).read_text())
        check("0.57 literature: a flag is answered by the scientist, never by the agent alone",
              "as their word told to the agent" in _refusal(library_find, A(study=str(study.d), by="agent:writer", answer="review")))
        library_find(A(study=str(study.d), by="agent:writer", answer="review", told_by="Ada Scientist", in_words="No review exists for a toy method; the paper says so."))
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "cited", cited)))
        flags, notes = (last_written(out) or {}).get("flags") or [], (out / NOTES_FILE).read_text()
        check("0.57 literature: an answered flag is no longer raised, and the notes keep the scientist's answer in their words" + (f" (said: {said[:200]})" if said else ""),
              not said and not any("(review:" in f for f in flags) and any("(prior:" in f for f in flags)
              and "answered (review), as Ada Scientist told the agent: \"No review exists for a toy method; the paper says so.\"" in notes)
    finally:
        SETTINGS_CLI[:] = []


def _selftest_057_faults(tmp: Path, check) -> None:
    """0.57.0, the five faults of the walkthrough's writer round: the decision to test is credited to the scientist, never to the agent that
    recorded it; a first draft does not say none of its citations was checked, and the check writes the statement again; provenance ties a
    number to the fact that holds it and shows every time in UTC; the words of a figure are a paper's; the referee's last line names the writer."""
    global study_contribution
    study, out = _writer_study(tmp)
    kept = study_contribution
    agent = "agent:coordinating (an AI agent, the coordinating role, model selftest-model as declared)"
    study_contribution = lambda s, f: {"rows": [  # noqa: E731
        {"work": "deciding whether it is worth testing", "who": [{"actor": agent}, {"actor": "human:Ada Scientist (a person, by the name typed)"}]},
        {"work": "coordinating the steps", "who": [{"actor": agent}]}]}
    try:
        people, agents = who_did_what(study, None)
    finally:
        study_contribution = kept
    check("0.57 faults: the decision to test the exploratory result is credited to the scientist who made it, never to the agent that recorded it",
          people == {"Ada Scientist": ["deciding whether the exploratory result should be tested"]}
          and agents == {"the coordinating agent (selftest-model, as declared)": ["coordinating the steps"]})
    _plan_figures(tmp, study, out)
    _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "w", PLAN_WORDS_GOOD)))
    use = lambda: (out / "draft.md").read_text().split("## Use of AI")[1].split("## Author Contributions")[0]  # noqa: E731
    first = use()
    check("0.57 faults: the first draft's Use of AI statement says its citations were not yet checked, never that 0 were",
          "had not yet been checked against the passages they rely on" in first and "checked 0" not in first)
    _refusal(manuscript_check_citations, study, A(by="agent:writer", list=True))
    rows = yaml.safe_load((out / CITATIONS_FILE).read_text())["sentences"]
    for r in rows:
        r["relies_on"] = {i: {"foster2011": "section 3", "klemes1986": "p. 13"}[i] for i in r["works"]}
        r.update(supports="yes", why="the passage says just this")
    (tmp / "checks.yaml").write_text(yaml.safe_dump({"sentences": rows}))
    said = _refusal(manuscript_check_citations, study, A(by="agent:writer", file=str(tmp / "checks.yaml")))
    m = Manuscript(out)
    check("0.57 faults: after the citation check the statement is written again with the count, in the draft and its LaTeX, as a version of the "
          "writer's the log records; the draft's check and the log's then pass" + (f" (said: {said[:200]})" if said else ""),
          not said and f"Of the {len(rows)} sentences that credit published work, the writer agent checked {len(rows)}" in use()
          and "had not yet been checked" not in use() and m.last("written")["data"].get("renewed")
          and m.last("written")["data"]["draft_sha"] == sha_file(out / "draft.md") == m.versions()[-1]["data"]["draft_sha"]
          and f"the writer agent checked {len(rows)}" in (out / "draft.tex").read_text()
          and not _refusal(cmd_paper_draft, study, A(by="agent:writer", check=True)) and not _refusal(manuscript_check_log, study, A()))
    facts = yaml.safe_load((out / FACTS_FILE).read_text())
    facts["results"]["estimate"]["decimals"] = 2
    facts["method"]["analyses_allowed"] = 1
    ids = fact_ids_of("Figure 1 shows the gain on 2 December 2026, 0.26 times the reference, in 1 of 2 runs.", facts)
    credited = fact_ids_of("Foster and Rahmstorf (2011) give 0.26 for the same record.", facts)
    check("0.57 faults: provenance ties a number to the fact that holds it: a figure's own value first, never a date's day, a count of one "
          "digit, a setting of the page or a number a sentence credits to a work",
          ids[:1] == ["figures.0.values.0.gain.estimate"] and not any(x.endswith((".decimals", "analyses_allowed")) for x in ids) and credited == [])
    check("0.57 faults: provenance shows every time on one clock, UTC, whatever offset git wrote it with",
          utc_minute("2026-12-03T08:56:31-08:00") == "2026-12-03 16:56 UTC" == utc_minute("2026-12-03T16:56:31Z"))
    plan = copy_of(FIGURE_PLAN_GOOD)
    plan["figures"][0]["draw"]["panels"][0]["marks"][1]["label"] = "the smallest change of interest"
    check("0.57 faults: a figure's label that uses the record's word and not a paper's is refused at the plan",
          "the smallest effect size of interest" in _plan_figures(tmp, study, out, plan))
    skill = (FACTORY / "agents" / "review" / "skills" / "referee-a-paper-draft" / "SKILL.md").read_text()
    check("0.57 faults: the referee's skill says the writer, not the analyst, takes the flags into a new words file",
          "The writer takes your flags into a new words file" in skill and "The analyst takes your flags" not in skill)


ROUND_057 = (_selftest_057_figures, _selftest_057_body, _selftest_057_literature, _selftest_057_faults)


# ---- factory version 0.57.0, after its review (2 high, 8 medium, 12 low) and the referee's report on the walkthrough's paper --------
def _crossref_of(records: dict, registered=()):
    """Crossref and doi.org as the library asks them, for a few works: `records` {doi: Crossref's message for it}; a DOI Crossref does not
    hold answers 404, as Crossref does; doi.org says a DOI of `records` or `registered` exists, and answers 404 for any other."""
    def fetch(path: str) -> dict:
        if path.startswith("works?"):
            return {"status": "ok", "message-type": "work-list", "message": {"items": []}}
        if path.startswith("doi.org:"):
            doi = path[len("doi.org:"):].lower()
            if doi in records or doi in registered:
                return {"responseCode": 1, "handle": doi}
            raise urllib.error.HTTPError("https://doi.org/api/handles/" + doi, 404, "Not Found", None, None)
        doi = urllib.parse.unquote(path.split("works/", 1)[1]).lower()
        if doi not in records:
            raise urllib.error.HTTPError(CROSSREF + path, 404, "Not Found", None, None)
        return {"status": "ok", "message-type": "work", "message": dict(records[doi], DOI=doi)}
    return fetch


RUIZ_AT_CROSSREF = {"title": ["A TOY METHOD GAINS NOTHING ON NEW DATA"], "author": [{"family": "Ruiz", "given": "Ana"}, {"family": "Okafor", "given": "Ben"}],
                    "issued": {"date-parts": [[2025, 3, 1]]}, "container-title": ["Journal of Toy Results"], "volume": "3", "issue": "2", "page": "1-9"}
FOUND_BREAKS = {"name": "breaks", "kind": "method", "role": "method", "title": "A correction for toy records", "authors": "Lind, Mia", "year": 2024,
                "where": "Journal of Toy Methods 1, 5-9", "doi": "10.5555/breaks-2024", "url": "https://journal.example.org/breaks-2024", "read": "abstract",
                "why": "It is the source of the correction the toy method applies.",
                "passage": {"at": "abstract", "text": "A correction for toy records widens the interval when the values are correlated."}}


def _confirm_found(study: Study, works: int = 3, into=None, **more):
    """`library find --confirm` as the writer runs it, on the scientist's word; what it returned, or the exception it ended with; what it
    printed goes `into` a buffer when one is given."""
    try:
        with contextlib.redirect_stdout(into if into is not None else io.StringIO()):
            return library_find(A(study=str(study.d), by="agent:writer", confirm=True, works=works, told_by="Ada Scientist", in_words="Yes, add those works.", **more))
    except BaseException as e:  # noqa: BLE001 (a crash is what the check is for)
        return f"{type(e).__name__}: {e}"


def _selftest_057_review_h1(tmp: Path, check) -> None:
    """After the review, H1: `library find --confirm` never stops part way. Each work added is named by the id the add gave, never looked
    up by its title (Crossref's title may differ in capitals or spaces); one work's failure goes to the refused list and the others are
    added; the confirmation is always on the record; a year is four digits."""
    global DOI_FETCH
    study, out = _writer_study(tmp)
    given = copy_of(FOUND_GOOD)
    given["works"].append(copy_of(FOUND_BREAKS))
    undated = copy_of(given)
    undated["works"][1]["year"] = "n.d."
    check("0.57 review H1: a year that is not four digits is refused at the proposal, in words",
          "ruiz: its year is four digits" in _found(tmp, study, undated))
    said = _found(tmp, study, given)

    def fetch(path: str) -> dict:
        if "breaks" in path:
            raise RuntimeError("the stand-in breaks on this work")
        return _crossref_of({"10.5555/ruiz-2025": RUIZ_AT_CROSSREF})(path)
    DOI_FETCH = fetch
    told = io.StringIO()
    try:
        code = _confirm_found(study, into=told)
    finally:
        DOI_FETCH = _no_network
    check("0.57 recheck L2: the confirmation's own line says what to do with a refused work: propose it again with what its record has, and ask "
          "the scientist once more", "A refused work is not in the library: propose it again with what its record has" in told.getvalue())
    e = Manuscript(out).last("literature.found.confirmed")
    held = {x["id"]: x for x in Library.of_study(study.d).entries()}
    check("0.57 review H1: the confirmation finishes when Crossref answers with the title in other capitals and when one work's lookup breaks: "
          "each work added is named by the id the add gave, the broken one is among the refused with the reason, and the confirmation is on the "
          "manuscript's record with the products used" + ("" if code == 1 else f" (ended: {code}; the proposal said: {said[:120]})"),
          code == 1 and e is not None and e["data"]["added"] == ["toyrecordteam2026", "ruiz2025"] and len(e["data"]["refused"]) == 1
          and e["data"]["refused"][0].startswith("breaks: ") and "RuntimeError" in e["data"]["refused"][0]
          and e["data"]["products_used"] == ["Toy record"] and held.get("ruiz2025", {}).get("title") == "A TOY METHOD GAINS NOTHING ON NEW DATA"
          and "lind2024" not in held)


ROUND_057 += (_selftest_057_review_h1,)


def _check_the_citations(tmp: Path, study: Study, out: Path) -> str:
    """Every sentence of the draft that credits a work answered yes, with the passage it relies on, and the check run; what it printed, or
    its refusal."""
    _refusal(manuscript_check_citations, study, A(by="agent:writer", list=True))
    rows = yaml.safe_load((out / CITATIONS_FILE).read_text())["sentences"]
    for r in rows:
        r["relies_on"] = {i: {"foster2011": "section 3", "klemes1986": ["p. 13", "abstract"]}.get(i) or r["passages_available"][i] for i in r["works"]}
        r.update(supports="yes", why="the passage says just this")
    (tmp / "checks.yaml").write_text(yaml.safe_dump({"sentences": rows}))
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            manuscript_check_citations(study, A(by="agent:writer", file=str(tmp / "checks.yaml")))
    except Refused as r:
        return f"REFUSED: {r}"
    return buf.getvalue()


def _selftest_057_review_h2(tmp: Path, check) -> None:
    """After the review, H2: the citation check writes the Use of AI statement again only when the paragraph in the draft is the tool's own
    text. A paragraph the scientist edited stands word for word, and the tool prints a flag with the new count for them to take or not."""
    study, out = _writer_study(tmp, git_repo=True)
    words = dict(PAPER_WORDS_GOOD, methods=PLAN_WORDS_GOOD["methods"])  # no number of the study's own in a sentence that credits a work
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "v1", words)))
    _git_commit(tmp, "The Writer Agent")
    md = (out / "draft.md").read_text()
    tools = next(u["text"] for u in md_units(md) if u["section"] == "Use of AI" and u["kind"] == "block")
    yours = tools + " We read every page of the draft ourselves before it left our hands."
    (out / "draft.md").write_text(md.replace(tools, yours, 1))
    _git_commit(tmp, "Ada Scientist")
    said2 = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "v2", words)))
    stands = yours in (out / "draft.md").read_text()
    before = sha_file(out / "draft.md")
    told = _check_the_citations(tmp, study, out)
    after = (out / "draft.md").read_text()
    n = len(yaml.safe_load((out / CITATIONS_FILE).read_text())["sentences"])
    check("0.57 review H2: a Use of AI paragraph the scientist edited and committed stands word for word through the writer's next draft and "
          "through the citation check, which writes no new version and prints a flag with the new count for them to take or not"
          + (f" (said: {said[:120]} | {said2[:120]} | {told[:300]})" if said or said2 or yours not in after or "flag:" not in told else ""),
          not said and not said2 and stands and yours in after and sha_file(out / "draft.md") == before
          and not Manuscript(out).last("written")["data"].get("renewed")
          and "flag: the Use of AI paragraph is yours" in told and f"{n} of the {n} sentences" in told and "now says how many" not in told
          and not _refusal(cmd_paper_draft, study, A(by="agent:writer", check=True)))
    # after the recheck, N1: the step the check above stopped short of. The count in the tool's own statement has moved; the writer drafts again
    said3 = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "v3", words)))
    flags = (last_written(out) or {}).get("flags") or []
    check("0.57 recheck N1: after the citation check has moved a count in the tool's own statement, the writer's next draft is written, the "
          "scientist's Use of AI paragraph stands word for word, and the draft carries the flag with the count" + (f" (said: {said3[:300]})" if said3 else ""),
          not said3 and yours in (out / "draft.md").read_text() and any("the Use of AI paragraph is yours" in f and f"{n} of the {n} sentences" in f for f in flags))
    said4 = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "v4", words), rewrite_yours=[" ".join(yours.split()[:10])],
                                               told_by="Ada Scientist", in_words="Yes, write the statement again from the record."))
    md4 = (out / "draft.md").read_text()
    check("0.57 recheck N1: --rewrite-yours names the scientist's paragraph by its first words as one unit, not also the tool's paragraph it "
          "replaced; on their word the tool's statement takes its place" + (f" (said: {said4[:300]})" if said4 else ""),
          not said4 and yours not in md4 and "the writer agent checked" in md4.split("## Use of AI")[1].split("## Author Contributions")[0])


ROUND_057 += (_selftest_057_review_h2,)


VIRTANEN_AT_CROSSREF = {"title": ["Soil respiration in a boreal forest"], "author": [{"family": "Virtanen", "given": "Aino"}],
                        "issued": {"date-parts": [[2011]]}, "container-title": ["Journal of Soils"], "volume": "8", "page": "20-31"}
RUIZ_GIVEN = {"title": "A toy method gains nothing on new data", "authors": "Ruiz, Ana; Okafor, Ben", "year": 2025}


def _selftest_057_review_m1(tmp: Path, check) -> None:
    """After the review, M1: a DOI whose record names another first author or year is refused, naming both; a DOI that Crossref answers
    it does not hold is told from one that could not be reached: doi.org is asked, a DOI nobody registered is refused, and one registered
    elsewhere (a dataset's, at DataCite) is added as given, saying so."""
    global DOI_FETCH
    os.environ["SCIENCE_FACTORY_HOME"] = str(tmp / "home")
    study = _fresh(tmp / "studies", "STUDY-M1")
    lib = Library.of_study(study.d)
    DOI_FETCH = _crossref_of({"10.5555/ruiz-2025": VIRTANEN_AT_CROSSREF, "10.5555/muller-2020": {
        "title": ["Toy trends"], "author": [{"family": "Müller", "given": "Eva"}], "issued": {"date-parts": [[2020]]}}}, registered=("10.5555/toy-record-v2",))
    try:
        said = _refusal(library_add, _lib(study, "10.5555/ruiz-2025", role="context", **RUIZ_GIVEN))
        check("0.57 review M1: a DOI whose record is another paper's (another first author and year) is refused, naming what the DOI is and what "
              "was given, and nothing is added" + (f" (said: {said[:200]})" if "Virtanen" not in said else ""),
              "Virtanen (2011), Soil respiration in a boreal forest" in said and "Ruiz (2025)" in said and "Check the DOI" in said and not lib.entries())
        said = _refusal(library_add, _lib(study, "10.9999/does.not.exist.2023", role="context", **RUIZ_GIVEN))
        check("0.57 review M1: a DOI that neither Crossref nor doi.org knows is refused as one that does not exist, never taken as given"
              + (f" (said: {said[:200]})" if "does not exist" not in said else ""), "does not exist" in said and "doi.org" in said and not lib.entries())
        said = _refusal(library_add, _lib(study, "10.5555/toy-record-v2", role="data", kind="data", product="Toy record", found_at="https://data.example.org/toy-record",
                                         title="The Toy record of synthetic values, version 2", authors="Toy Record Team", year=2026))
        e = lib.find("toyrecordteam2026") or {}
        check("0.57 review M1: a DOI that is registered, not with Crossref (a dataset's), is added as given, and the entry says so"
              + (f" (said: {said[:200]})" if said else ""),
              not said and "registered, not with Crossref" in str((e.get("metadata") or {}).get("doi_not_read")) and e.get("retraction", {}).get("status") == "not checked")
        said = _refusal(library_add, _lib(study, "10.5555/muller-2020", role="context", title="Toy trends", authors="Muller, Eva", year=2020))
        check("0.57 review M1: a first author written without the accent, or in other capitals, is the same author" + (f" (said: {said[:200]})" if said else ""),
              not said and (lib.find("muller2020") or {}).get("authors") == ["Müller, Eva"])
    finally:
        DOI_FETCH = _no_network
    said = _refusal(library_add, _lib(study, "10.5555/unreached-2024", role="context", title="A work nobody could look up", authors="Lind, Mia", year=2024))
    check("0.57 review M1: a DOI that could not be reached is still added as given, and the entry says it could not be read" + (f" (said: {said[:200]})" if said else ""),
          not said and "no network in the self-test" in str(((lib.find("lind2024") or {}).get("metadata") or {}).get("doi_not_read")))


ROUND_057 += (_selftest_057_review_m1,)


FOUND_EXCERPT = {"name": "okoye", "kind": "prior", "role": "comparison", "title": "Gains of toy methods on withheld years", "authors": "Okoye, Chi; others", "year": 2024,
                 "where": "Toy Letters 9, 44", "doi": "10.5555/okoye-2024", "url": "https://index.example.org/okoye-2024", "read": "excerpt",
                 "why": "It gives the published gain the estimate is set beside.",
                 "passage": {"at": "abstract, as a search result showed it", "text": "a gain of 0.31 on withheld years"}}


def _selftest_057_review_m2(tmp: Path, check) -> None:
    """After the review, M2, and the referee's finding 3: each work proposed says how much of it was read (full text, abstract, excerpt,
    the dataset's page); the entry keeps it, the list for the scientist prints it, the notes for the authors, the referee's task and the Use
    of AI statement count it. A work the agent found is found by the agent, with the scientist's confirmation beside it, never added by the
    scientist. A work may carry several passages, so that what it concludes is not read from half a sentence."""
    study, out = _writer_study(tmp)
    unread = copy_of(FOUND_GOOD)
    del unread["works"][1]["read"]
    unread["works"][0]["read"] = "skimmed"
    said = _found(tmp, study, unread)
    check("0.57 review M2: a work proposed without how much of it was read, or with another word for it, is refused",
          said.startswith("REFUSED") and "ruiz: say how much of it you read" in said and "toy-data: say how much of it you read" in said
          and "full text, abstract, excerpt, the dataset's page" in said)
    given = copy_of(FOUND_GOOD)
    given["works"][1]["passages"] = [given["works"][1].pop("passage"), {"at": "abstract, last sentence", "text": "On the data it was fitted to, the same method gains a tenth."}]
    given["works"].append(copy_of(FOUND_EXCERPT))
    said = _found(tmp, study, given)
    page = (out / FOUND_PAGE).read_text() if (out / FOUND_PAGE).is_file() else ""
    check("0.57 review M2: the list for the scientist says how much of each work was read and how many were read as an excerpt only, prints every "
          "passage, and flags a work set beside the result whose passages are a few words" + (f" (said: {said[:300]})" if "Read as" not in page else ""),
          "Read as an excerpt, at https://index.example.org/okoye-2024" in page and "Read as an abstract" in page and "Read on the dataset's page" in page
          and "1 of the 3 works proposed was read as an excerpt only" in page and "abstract, last sentence" in page
          and "flag: okoye: its passages hold 8 words" in said and "flag: ruiz" not in said)
    code = _confirm_found(study)
    held = {e["id"]: e for e in Library.of_study(study.d).entries()}
    ruiz, okoye = held.get("ruiz2025") or {}, held.get("okoye2024") or {}
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        library_list(A(study=str(study.d)))
    check("0.57 review M2: a work the agent found is recorded as found by the agent, with the scientist's confirmation beside it, never as added by "
          "the scientist; the entry keeps how much was read and every passage" + ("" if code == 0 else f" (ended: {code})"),
          code == 0 and (ruiz.get("origin") or {}).get("kind") == "found" and ruiz["origin"]["by"] == "agent:writer" and "told_by" not in ruiz["origin"]
          and (ruiz["origin"].get("confirmed") or {}).get("told_by") == "Ada Scientist" and ruiz["origin"]["confirmed"].get("standing") == TOLD
          and (ruiz.get("found") or {}).get("read") == "abstract" and [x["at"] for x in ruiz.get("passages") or []] == ["abstract", "abstract, last sentence"]
          and (okoye.get("found") or {}).get("read") == "excerpt" and (held.get("toyrecordteam2026", {}).get("found") or {}).get("read") == "the dataset's page"
          and "found by the agent, confirmed by Ada Scientist (told the agent)" in buf.getvalue())
    roles = copy_of(ROLES_GOOD)
    roles["works"]["ruiz2025"] = {"role": "context", "why": "It is the main prior result against a gain.", "concludes": {
        "says": "On data withheld in advance the toy method shows no gain.", "passage": "abstract", "direction": "no-change"}}
    roles["works"]["okoye2024"] = {"role": "comparison", "why": "It gives the published gain beside ours.", "concludes": {
        "says": "Toy methods gain 0.31 on withheld years.", "passage": "abstract, as a search result showed it", "direction": "increase", "value": 0.31}}
    roles["works"]["toyrecordteam2026"] = {"role": "data", "why": "It is the provider's citation for the data analysed."}
    (tmp / "roles-m2.yaml").write_text(yaml.safe_dump(roles))
    manuscript_place(study, A(by="agent:writer", file=str(tmp / "roles-m2.yaml")))
    manuscript_place(study, A(by="agent:writer", confirm=True, told_by="Ada Scientist", in_words="Yes, as placed."))
    words = dict(PAPER_WORDS_GOOD, methods=PLAN_WORDS_GOOD["methods"], data=PAPER_WORDS_GOOD["data"][:-1] + " [@toyrecordteam2026].",
                 results=PAPER_WORDS_GOOD["results"] + " @okoye2024 reported a gain on withheld years.",
                 conclusions=PAPER_WORDS_GOOD["conclusions"] + " @ruiz2025 found none on such data.")  # 0.59.0 (F): the counts are of the works cited
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "m2", words)))
    notes = (out / NOTES_FILE).read_text() if (out / NOTES_FILE).is_file() else ""
    task = (out / TASK_FILE).read_text() if (out / TASK_FILE).is_file() else ""
    use = (out / "draft.md").read_text().split("## Use of AI")[1].split("## Author Contributions")[0] if (out / "draft.md").is_file() else ""
    facts = yaml.safe_load((out / FACTS_FILE).read_text()) if (out / FACTS_FILE).is_file() else {}
    check("0.57 review M2: the notes for the authors and the referee's task count how much of each work was read and name the works read as an "
          "excerpt only; the Use of AI statement says it in half a sentence; the fact sheet holds it for each work" + (f" (said: {said[:300]})" if said else ""),
          not said and "## How much of each work was read" in notes and "1 of the 5 works was read as an excerpt only (okoye2024)" in notes
          and "1 of the 5 works was read as an excerpt only (okoye2024)" in task and "read each such work" in task
          and "1 as a short excerpt only" in use and "1 as an abstract" in use
          and {c["key"]: c.get("read") for c in facts.get("citations") or []}.get("okoye2024") == "excerpt")


ROUND_057 += (_selftest_057_review_m2,)


def _selftest_057_review_copied(tmp: Path, check) -> None:
    """After the referee's report (finding 3): a sentence that repeats six or more words in a row of a passage of the study's library,
    outside quotation marks, is refused in the writer's words and is a flag in the scientist's own text."""
    study, out = _writer_study(tmp, git_repo=True)
    base = dict(PAPER_WORDS_GOOD, methods=PLAN_WORDS_GOOD["methods"])
    copied = dict(base, methods=base["methods"] + " A model is judged on a period it was not fitted to [@klemes1986].")
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "copied", copied)))
    check("0.57 review copied: the writer's sentence that repeats a run of six or more words of a library passage, outside quotation marks, is "
          "refused, naming the work and the words, and nothing is written" + (f" (said: {said[:300]})" if "in a row" not in said else ""),
          "repeats" in said and "words in a row of a passage of klemes1986" in said and "a model is judged on a period it was not fitted to" in said
          and "in your own words" in said and "Nothing was written" in said and not (out / "draft.md").is_file())
    quoted = dict(base, methods=base["methods"] + " In the words of @klemes1986, \"a model is judged on a period it was not fitted to\".")
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "quoted", quoted)))
    check("0.57 review copied: the same words inside quotation marks are a quotation, and pass; so does a run of numbers, units and small words"
          + (f" (said: {said[:300]})" if said else ""),
          not said and copied_from("The share was 30 percent of the record for the check in 2031.", Library.of_study(study.d).entries()) is None
          and copied_from("The test holds out 30 percent of the record for the later check.", Library.of_study(study.d).entries()) is not None)
    _git_commit(tmp, "The Writer Agent")
    md = (out / "draft.md").read_text()
    intro = "Hydrologists have long held that a model is judged on a period it was not fitted to (Klemes, 1986), and we follow them."
    (out / "draft.md").write_text(re.sub(r"\*\[For you to write: the Introduction.*?(?=\n## 2 Data)", intro + "\n", md, flags=re.S))
    _git_commit(tmp, "Ada Scientist")
    buf = io.StringIO()
    said = ""
    try:
        with contextlib.redirect_stdout(buf):
            cmd_paper_draft(study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "v2", quoted)))
    except Refused as r:
        said = str(r)
    flags = (last_written(out) or {}).get("flags") or []
    told = _check_the_citations(tmp, study, out)
    buf2 = io.StringIO()
    said2 = ""
    try:
        with contextlib.redirect_stdout(buf2):
            cmd_paper_draft(study, A(by="agent:writer", check=True))
    except Refused as r:
        said2 = str(r)
    check("0.57 review copied: in the scientist's own text the same run is a flag, at the writer's next draft, at the citation check and at the "
          "draft's check, never a refusal; their paragraph stands" + (f" (said: {said[:200]} | {told[:300]} | {said2[:300]})" if said or said2 else ""),
          not said and not said2 and intro in (out / "draft.md").read_text()
          and any(f.startswith("your text: ") and "words in a row of a passage of klemes1986" in f for f in flags)
          and "flag: Introduction: " in told and "words in a row of a passage of klemes1986" in told
          and "flag: Introduction: " in buf2.getvalue() and "words in a row of a passage of klemes1986" in buf2.getvalue())
    skills = FACTORY / "agents" / "writer" / "skills"
    check("0.57 review copied: the drafting and the citation-checking skills say to give what a work found in your own words, with its number "
          "and what the number is for",
          all("in your own words" in (skills / n / "SKILL.md").read_text() and "what the number is for" in (skills / n / "SKILL.md").read_text()
              for n in ("draft-from-facts", "check-the-citations")))


ROUND_057 += (_selftest_057_review_copied,)


def _products_said(study: Study, products: list | None = None, said: str = "The study used only its own synthetic values."):
    """The scientist's word on which data products the study used, as the writer records it (`library find --products`, or `--no-products`)."""
    try:
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            library_find(A(study=str(study.d), by="agent:writer", products=products, no_products=not products, told_by="Ada Scientist", in_words=said))
        return buf.getvalue()
    except Refused as r:
        return f"REFUSED: {r}"


class _PlanNames:  # a study as `products_used` reads it: only its plan's words on the data
    def __init__(self, working: str):
        self.working = working

    def plan(self) -> dict:
        return {"data": {"working": self.working}}


def _selftest_057_review_m6_m7(tmp: Path, check) -> None:
    """After the review, M6 and M7: the products used can be corrected in the scientist's words; a product whose data citation the
    scientist leaves out is asked about, not kept; the confirmed products add up with the plan's names until the scientist says which were
    used; with a genre that expects literature the draft in full waits for a confirmation or the scientist's word; the count of works is
    flagged only above the genre's range, never below it."""
    study, out = _writer_study(tmp)
    SETTINGS_CLI[:] = ["outputs.paper_draft.genre=trend-detection-letter"]
    try:
        _plan_figures(tmp, study, out)
        good = dict(PLAN_WORDS_GOOD, methods=PAPER_WORDS_GOOD["methods"] + " The plan was preregistered before the withheld year was read.")
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "early", good)))
        check("0.57 review M6: with a genre that expects literature, the draft in full waits until the literature found is confirmed or the "
              "scientist has said which data products the study used", "find the literature first" in said and "--products" in said and "Nothing was written" in said)
        given = copy_of(FOUND_GOOD)
        given["products_used"] = ["Toy record", "ERA5"]
        given["works"].append({"name": "era5", "kind": "data", "role": "data", "product": "ERA5", "title": "The ERA5 global reanalysis", "authors": "Hersbach, Hans; others",
                               "year": 2020, "where": "Quarterly Journal 146, 1999-2049", "doi": "10.5555/era5-2020", "url": "https://journal.example.org/era5",
                               "read": "abstract", "why": "It was listed among the products by mistake.",
                               "passage": {"at": "abstract", "text": "ERA5 is the fifth generation reanalysis of the global climate."}})
        _found(tmp, study, given)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            library_find(A(study=str(study.d), by="agent:writer", confirm=True, works=3, told_by="Ada Scientist", in_words="We did not use ERA5, leave it out.", leave_out=["era5"]))
        m = Manuscript(out)
        e = m.last("literature.found.confirmed")["data"]
        check("0.57 review M6: a product whose data citation the scientist leaves out is asked about, not kept among the products used",
              e.get("products_used") == ["Toy record"] and e.get("products_asked") == ["ERA5"] and "did the study use ERA5" in buf.getvalue()
              and "library find --products" in buf.getvalue())
        roles = copy_of(ROLES_GOOD)
        roles["works"]["ruiz2025"] = {"role": "context", "why": "It is the main prior result against a gain.", "concludes": {
            "says": "On data withheld in advance the toy method shows no gain.", "passage": "abstract", "direction": "no-change"}}
        roles["works"]["toyrecordteam2026"] = {"role": "data", "why": "It is the provider's citation for the data analysed."}
        (tmp / "roles-m6.yaml").write_text(yaml.safe_dump(roles))
        manuscript_place(study, A(by="agent:writer", file=str(tmp / "roles-m6.yaml")))
        manuscript_place(study, A(by="agent:writer", confirm=True, told_by="Ada Scientist", in_words="Yes, as placed."))
        _plan_figures(tmp, study, out)
        cited = dict(good, data="The data were synthetic values of the Toy record, made for testing methods [@toyrecordteam2026], withheld from the analysis "
                                "until the plan, its code and the data were preregistered together.")
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "asked", cited)))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            library_find(A(study=str(study.d), by="agent:writer", answer="data", told_by="Ada Scientist", in_words="We did not use ERA5 at all."))
        check("0.57 review M6: while the question stands the draft is refused with the way out, and an answered flag does not pretend to lift it"
              + (f" (said: {said[:300]})" if "ERA5" not in said else ""),
              "ERA5 was named as data the study used, and its data citation was left out" in said and "library find --products" in said
              and "does not lift" in buf.getvalue() and "ERA5" in buf.getvalue())
        told = _products_said(study, ["Toy record"], "We used the Toy record only; ERA5 was never part of the study.")
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "said", cited)))
        check("0.57 review M6: the products used are corrected in the scientist's words, with no new work to propose, and the draft is then written; "
              "the agent alone cannot say which products were used" + (f" (said: {told[:200]} | {said[:300]})" if said or told.startswith("REFUSED") else ""),
              not said and "as Ada Scientist told the agent" in told and products_used(Manuscript(out), study) == ["Toy record"]
              and "the scientist's word" in _refusal(library_find, A(study=str(study.d), by="agent:writer", products=["Toy record"])))
    finally:
        SETTINGS_CLI[:] = []
    m2 = Manuscript(tmp / "other-draft")
    plan = _PlanNames("GISTEMP monthly anomalies as released in 2017, after a grace period of a month")
    first = products_used(m2, plan)
    m2.append("agent:writer", "selftest-model", "literature.found.confirmed", {"added": [], "products_used": ["Toy record", "HadCRUT5"], "standing": TOLD})
    m2.append("agent:writer", "selftest-model", "literature.found.confirmed", {"added": [], "products_used": ["Toy record"], "standing": TOLD})
    both = products_used(m2, plan)
    m2.append("agent:writer", "selftest-model", "literature.products", {"products_used": ["Toy record"], "told_by": "Ada Scientist", "standing": TOLD})
    check("0.57 review M6: the plan's names are read as whole words (a grace period names no product) and add up with every confirmed list, a "
          "second round that names fewer products dropping none, until the scientist says which products were used",
          first == ["GISTEMP"] and both == ["Toy record", "HadCRUT5", "GISTEMP"] and products_used(m2, plan) == ["Toy record"])
    genre = dict(common.GENRES["trend-detection-letter"], key="trend-detection-letter")
    work = lambda i: {"id": f"w{i}", "role": {"is": "context"}}  # noqa: E731
    few, many = literature_problems([work(i) for i in range(4)], genre, [])[1], literature_problems([work(i) for i in range(31)], genre, [])[1]
    skill = (FACTORY / "agents" / "writer" / "skills" / "find-the-literature" / "SKILL.md").read_text()
    check("0.57 review M7: a library with fewer works than the genre's usual range is not flagged for its count (nobody is pushed to pad); one "
          "above it is; the skill says never to add a work to reach a number, and an excerpt only if the paper needs it",
          not any("(count)" in f for f in few) and any("(count)" in f and "at most 30" in f for f in many)
          and "Never add a work to reach a number" in skill and "only if the paper needs it" in skill)


ROUND_057 += (_selftest_057_review_m6_m7,)


def _selftest_057_review_m3(tmp: Path, check) -> None:
    """After the review, M3 and L6: the leak check reads for the names the fact sheet and the output records hold, not for any name with
    an underscore; code spans, math, the authors line and the References are left out; in the scientist's own text a leak is a flag, a
    refusal only in the writer's words; a tool's message is known in more of its usual forms, and ordinary prose near them passes."""
    study, out = _writer_study(tmp)
    library_add(A(what_to_add="https://data.example.org/toy-values", study=str(study.d), by="agent:writer", role="background", kind="other",
                  found_at="https://data.example.org/toy-values", read="the dataset's page", title="A gridded record of toy values (toy_record_v2)",
                  authors="Toy Values Group", year=2025, passage_at=["the dataset's page"], passage=["A gridded record of toy values for testing."]))
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True))
    check("0.57 review M3: a work whose title holds a name with an underscore does not refuse the draft: the References are not read for leaks"
          + (f" (said: {said[:200]})" if said else ""), not said and "toy_record_v2" in (out / "draft.md").read_text())
    facts = yaml.safe_load((out / FACTS_FILE).read_text())
    names = leak_names(facts, study_records(study))
    prose = ("The model is y_t = a + b t + e_t, with $y_t$ the anomaly and $x_i$ the month.", "We used the variable air_temperature and the scenario ssp2_45.",
             "The p_value and r_squared of the fit are in the table, computed with scikit_learn.", "The helper `gain.ci_low` is a code word here.",
             "The record is at data.giss.nasa.gov and in results.csv, under grant AB_12_345.", "The plan was approved by your institution's board.",
             "The sensor's connection timed out twice in 2031, e.g. in March.", "The standard error of the trend is small, i.e. below the U.S. value.")
    got = [leak_problems(f"# A title\n\nAda Scientist (ada_s@example.org), Some Institute\n\n## 5 Discussion\n\n{t}\n", (), names) for t in prose]
    check("0.57 review M3: ordinary science prose passes: a model's symbols, math, a variable's name, a package, a code span, a host name, a file "
          "of the scientist's, a grant number, an e-mail in the authors line, your institution, a sensor that timed out" + (f" ({[g for g in got if g][:2]})" if any(got) else ""),
          not any(got))
    leaks = ("The estimate (results.estimate) is small.", "The interval runs from gain.ci_low to its upper end.", "Coverage was coverage_when_true in the runs.",
             "The lookup ended with HTTP Error 403: Forbidden.", "It raised a JSONDecodeError on the answer.", "The draft's words were not yet a paper's. Nothing was written.",
             "The request failed: certificate verify failed.", "The sign-off was approved by you.")
    got = [leak_problems(f"## 5 Discussion\n\n{t}\n", (), names) for t in leaks]
    check("0.57 review M3, L6: a name the fact sheet or an output record holds, by its key or its dotted path, and a tool's message in its usual forms "
          "(an HTTP error, an exception's name, a certificate failure, the tool's own refusal) are still found"
          + (f" (missed: {[t for t, g in zip(leaks, got) if not g]})" if not all(got) else ""), all(got))
    cmd_paper_draft(study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "ok", dict(PAPER_WORDS_GOOD, methods=PLAN_WORDS_GOOD["methods"]))))
    _check_the_citations(tmp, study, out)
    md = (out / "draft.md").read_text()
    (out / "draft.md").write_text(md.replace("## 6 Conclusions", "Our estimate (results.estimate) is small.\n\n## 6 Conclusions"))
    buf, said = io.StringIO(), ""
    try:
        with contextlib.redirect_stdout(buf):
            cmd_paper_draft(study, A(by="agent:writer", check=True))
    except Refused as r:
        said = str(r)
    check("0.57 review M3: a field's name in the scientist's own text is a flag at the draft's check, never a refusal" + (f" (said: {said[:300]})" if said else ""),
          not said and "flag: your text: " in buf.getvalue() and "shows results.estimate, which a paper never prints" in buf.getvalue())


ROUND_057 += (_selftest_057_review_m3,)


SIM_FACTS = {"runs_per_case": 1000, "criteria": [], "output": {"runs_per_case": 1000, "noise.phi": "0.89", "noise.sd_innovation": "0.11"},
             "tables": {"cases": {"no_speedup": {"excess_put_in": "0.00", "coverage": "0.92", "supported": "0.02", "refuted": "0.07"},
                                  "the edge, 0.05": {"excess_put_in": "0.05", "coverage": "0.93", "supported": "0.04", "refuted": "0.03"}}}}


def _selftest_057_review_m4(tmp: Path, check) -> None:
    """After the review, M4, and the referee's finding 10(d): the parts of the PDF the leak check did not read. A decision rule is given in
    a paper's words in S1, or left to the archived plan; S1 is the plan in a paper's words; a table's rows and columns are named in words; an
    SVG figure is converted for the LaTeX or the draft is refused naming it, never a message printed in its place; the LaTeX is read too."""
    global SVG_CONVERT
    os.environ["SCIENCE_FACTORY_HOME"] = str(tmp / "home")
    study = _fresh(tmp / "studies", "STUDY-RULE")
    _to_registration(study, by="human:throwaway-placeholder")
    cmd_unblind(study, A(test="held-out", by="agent:coordinating"))
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True))
    out = tmp / "paper-drafts" / "STUDY-RULE"
    md = (out / "draft.md").read_text() if (out / "draft.md").is_file() else ""
    s1 = md.split("### S1. ")[1].split("### S2")[0] if "### S1. " in md else ""
    check("0.57 review M4: the paper of a study with a decision rule is written, and S1 gives the rule in a paper's words (the bounds of the "
          "interval, at least and at most), never by the names of its fields" + (f" (said: {said[:300]})" if said else ""),
          not said and "the claim counts as supported when the lower bound of its interval is at least 0.9 and the upper bound of its interval is at most 1.1" in s1
          and "it is ruled out when the upper bound of its interval is below 0.9, or when the lower bound of its interval is above 1.1" in s1
          and "gain.ci_low" not in md and "the rule r" not in md and not leak_problems(md, (), leak_names(yaml.safe_load((out / FACTS_FILE).read_text()), study_records(study))))
    other = copy_of(PLAN)
    other["rules"][0]["supported_if"][0]["field"] = "gain.skill_score"
    facts = dict(yaml.safe_load((out / FACTS_FILE).read_text()))
    facts["results"] = dict(facts["results"], decision_rule_in_a_paper=rule_in_a_paper(other))
    check("0.57 review M4: a rule on a field that is neither the estimate nor a bound of its interval is left out of S1, which points to the archived plan",
          rule_in_a_paper(other) is None and rule_in_a_paper(PLAN) and any("The decision rule is part of the" in x and "archived with the code" in x for x in supplement_lines(facts)[0])
          and not any("skill_score" in x for x in supplement_lines(facts)[0]))
    plan_words = ("The gain over the working release, on the held-out year, beside the 0.05 the scientist named; no verdict. The unblinding analyses "
                  "no month on or before the cut-off, and nothing is used up twice.")
    said_in_a_paper = common.in_paper_words(plan_words)
    check("0.57 review M4: the plan's own words are put into a paper's: later for held-out, the earlier release for the working release, the first "
          "analysis for the unblinding, the authors for the scientist, no decision rule for no verdict" + f" ({said_in_a_paper})" * (not said_in_a_paper or bool(common.factory_words_in(said_in_a_paper))),
          "the earlier release" in said_in_a_paper and "the later year" in said_in_a_paper and "the authors named" in said_in_a_paper
          and "no decision rule" in said_in_a_paper and "The first analysis of the later data analyses" in said_in_a_paper
          and "already analysed" in said_in_a_paper and not common.factory_words_in(said_in_a_paper))

    def worded(plan):
        plan["estimates"][0]["statement"] = "The gain of the toy method over the reference on the held-out year, beside the 0.05 the scientist named; no verdict."
        plan["limitations"] = ["The unblinding analyses no value of the working release."]
    est = _paper_study(tmp, "STUDY-WORDS", change=worded)
    said = _refusal(cmd_paper_draft, est, A(by="agent:writer", no_compile=True))
    eo = tmp / "paper-drafts" / "STUDY-WORDS"
    md = (eo / "draft.md").read_text() if (eo / "draft.md").is_file() else ""
    s1 = md.split("### S1. ")[1].split("### S2")[0] if "### S1. " in md else ""
    tx = (eo / "draft.tex").read_text() if (eo / "draft.tex").is_file() else ""
    check("0.57 review M4: S1 of a draft is the plan in a paper's words, and says that it is a paraphrase and where the plan's checksum is (since "
          "0.57.1)" + (f" (said: {said[:300]})" if said else ""),
          not said and "on the later year, beside the 0.05 the authors named; no decision rule" in s1 and "The first analysis of the later data analyses no value of the earlier release" in s1
          and not common.factory_words_in(s1) and "The plan is paraphrased here; its checksum is in Section S" in s1)
    check("0.57 review M4: an SVG figure is converted for the LaTeX, which includes the converted file and prints no message in its place",
          "{figures/sim.pdf}" in tx and (eo / "figures" / "sim.pdf").is_file() and "is an SVG" not in tx and "![Figure 1](figures/sim.svg)" in md)
    SVG_CONVERT = lambda src, dest: False  # noqa: E731 (no tool at hand)
    try:
        bare = _paper_study(tmp, "STUDY-NOSVG")
        said = _refusal(cmd_paper_draft, bare, A(by="agent:writer", no_compile=True))
    finally:
        SVG_CONVERT = _svg_stand_in
    check("0.57 review M4: with no tool at hand to convert it, the draft is refused, naming the figure and what would convert it, and no draft is written",
          "figures/sim.svg is an SVG" in said and "rsvg-convert" in said and not (tmp / "paper-drafts" / "STUDY-NOSVG" / "draft.tex").is_file())
    s1x, blocks = supplement_lines(dict(facts, results=dict(facts["results"], decision_rule="a rule"), simulation=SIM_FACTS))  # with a rule: its columns stay
    tables = [x for kind, x in blocks if kind == "table"]
    cells = [c for t in tables for row in t for c in row]
    check("0.57 review M4: the tables of the Supporting Information name their rows and columns in words: no underscore, a case by its words, the "
          "rule's outcomes as shares of the runs, the noise model's terms as a reader knows them" + (f" ({tables})" if any("_" in c for c in cells) else ""),
          not any("_" in c for c in cells) and "no speedup" in cells and "the boundary case, 0.05" in cells
          and "share of runs judged supported" in cells and "share of runs ruled out" in cells and "coverage of the interval" in cells
          and any(c.startswith("autoregressive coefficient (phi) of the noise") for c in cells) and "simulated runs per case" in cells)
    (eo / "draft.tex").write_text(tx.replace("\\end{document}", "The lookup ended with HTTP Error 403: Forbidden.\n\n\\end{document}"))
    said = _refusal(cmd_paper_draft, est, A(by="agent:writer", check=True))
    check("0.57 review M4: the draft's check reads the text of the LaTeX too: a tool's message that only draft.tex shows is refused"
          + (f" (said: {said[:300]})" if "draft.tex" not in said else ""), "draft.tex shows HTTP Error 403" in said)


ROUND_057 += (_selftest_057_review_m4,)


def _blank_png(path: Path, w: int, h: int) -> None:
    """A white PNG of w by h pixels, written with the standard library (a figure of a given shape, for the LaTeX to place)."""
    import struct
    import zlib
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)  # noqa: E731
    raw = b"".join(b"\x00" + b"\xff" * (3 * w) for _ in range(h))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def _prose(n_words: int, seed: int) -> str:
    """Plain sentences of about n words, for a paragraph of a given length."""
    stock = ["The later months warm faster than the earlier decades in this record.", "An interval this wide includes no change at all.",
             "The estimate rests on nine years, and nine years are few for a trend.", "Year to year the record moves more than the trend does in a decade.",
             "A warm end to the window raises the fitted rate.", "The simulations put a known change in and ask how often it is found."]
    out, k = [], seed
    while sum(len(x.split()) for x in out) < n_words:
        out.append(stock[k % len(stock)])
        k += 1
    return " ".join(out)


def _selftest_057_review_m5(tmp: Path, check) -> None:
    """After the review, M5, L1 and L2: a figure is set no taller than 0.55 of the page's text height; the last lines of its paragraph, the
    figure and its caption are one piece that no page break divides, so a paragraph begins on the page before and no page ends early for a
    whole paragraph; a tall figure is flagged. Where pdflatex is installed the LaTeX is compiled and its log read."""
    shapes = {1: (720, 380), 2: (400, 640), 3: (600, 600)}
    lengths = {1: 60, 2: 150, 3: 420}
    blocks = [("stamp", "DRAFT"), ("title", "A paper to place figures in"), ("h1", "Results")]
    for n in (1, 2, 3):
        blocks.append(("p", f"STARTPARA{n} {_prose(lengths[n], n)} ENDPARA{n}."))
        blocks.append(("figure", {"n": n, "id": f"f{n}", "dest": f"figures/f{n}.png", "shape": shapes[n][1] / shapes[n][0], "caption": f"CAPMARK{n} The figure, with its marks."}))
    blocks += [("h1", "Discussion"), ("p", _prose(120, 4))]
    facts = {"study": "STUDY-X", "stamp": "DRAFT", "citations": [], "venue": dict(common.VENUES["plain"], key="plain", class_installed=True)}
    tx = render_tex(blocks, facts)
    check("0.57 review M5: a figure is included no wider than 0.9 of the line and no taller than 0.55 of the text height, its shape kept, and the "
          "last lines of the paragraph before it are tied to it, with no page break asked before the paragraph",
          tx.count("\\includegraphics[width=0.9\\linewidth,height=0.55\\textheight,keepaspectratio]") == 3 and "\\sfneed" not in tx
          and tx.count("\\widowpenalties 3 10000 10000 0") == 3 and tx.count("\\par}\\nopagebreak") == 3)
    check("0.57 review M5: a figure much taller than it is wide is flagged, with what the page does to it; a wide or a square one is not",
          [f["id"] for f in tall_figures([x for k, x in blocks if k == "figure"])] == ["f2"] and "taller than it is wide" in tall_figure_flag(blocks[6][1]))
    if not shutil.which("pdflatex"):
        return  # compiled only where TeX is installed; the runners of checks.yml have none
    work = tmp / "compiled"
    (work / "figures").mkdir(parents=True)
    for n, (w, h) in shapes.items():
        _blank_png(work / "figures" / f"f{n}.png", w, h)
    marked = re.sub(r"(START|END)PARA(\d)", lambda m: f"\\write-1{{SFMARK {m.group(1)[0].lower()}{m.group(2)} \\thepage}}", tx)
    marked = re.sub(r"CAPMARK(\d)", lambda m: f"\\protect\\write-1{{SFMARK f{m.group(1)} \\thepage}}", marked)
    (work / "draft.tex").write_text(marked)
    done = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "draft.tex"], cwd=work, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300)
    log = (work / "draft.log").read_text(errors="replace") if (work / "draft.log").is_file() else done.stdout
    page = {m.group(1): int(m.group(2)) for m in re.finditer(r"SFMARK (\w\d) (\d+)", log)}
    ok = (done.returncode == 0 and "Overfull \\vbox" not in log and all(page.get(f"e{n}") == page.get(f"f{n}") for n in (1, 2, 3)) and len(page) == 9
          and page["s2"] == page["f1"] and page["s3"] == page["f2"] and page["s2"] < page["e2"])
    check("0.57 review M5, compiled: no box overflows the page, the tall figure included; each figure's caption is on the page of its paragraph's "
          "last lines; a paragraph begins on the page before when its figure does not fit, and no page ends early for it"
          + ("" if ok else f" (pages: {page}; exit {done.returncode}; overfull: {'Overfull' in log})"), ok)


ROUND_057 += (_selftest_057_review_m5,)


def _selftest_057_review_m8(tmp: Path, check) -> None:
    """After the review, M8: one reading of the ways a figure is named (Fig, Fig., Figs., figure; lists with and, & and a serial comma;
    ranges with to, a hyphen or a dash), a number above the count of figures never taken for a figure, another work's figure not counted;
    the body starts at the first heading after the abstract, numbered or not; a Results paragraph names its figure in its first sentence,
    in the text or in parentheses."""
    named = {"Figs. 2 and 3": {2, 3}, "Fig 2": {2}, "Fig.2": {2}, "figure 2": {2}, "Figures 1-3": {1, 2, 3}, "Figures 1\u20133": {1, 2, 3},
             "Figures 1 & 2": {1, 2}, "Figures 1, 2, and 3": {1, 2, 3}, "(Figure 2a)": {2}, "Fig. 2(a)": {2}, "Figures 1 to 3": {1, 2, 3},
             "Figure 1, 2015 to 2020": {1}, "their Figure 2 (Foster and Rahmstorf, 2011)": set(), "Figure 2 of Foster and Rahmstorf (2011)": set(),
             "their Figure 2 [@foster2011]": set(), "Figure S2": set(), "Figure 3 - 0.26 per decade": {3}}
    got = {t: figure_numbers(f"As {t} shows, the gain is small.", 3) for t in named}
    check("0.57 review M8: a figure is read however it is named; a year after a comma is no figure; another work's figure is not this paper's"
          + (f" (wrong: {[(t, sorted(got[t])) for t in named if got[t] != named[t]]})" if got != named else ""), got == named)
    md = ("# A title\n\nAda Scientist\n\n## Abstract\n\nWe estimate a gain.\n\n## Introduction\n\nThe question is old.\n\n## Results\n\n"
          "![Figure 1](figures/a.png)\n\n**Figure 1.** A caption.\n\nThe gain is small (Fig. 1).\n")
    facts = {"citations": [], "figures": [{"dest": "figures/a.png", "id": "a"}]}
    late = figure_order_problems(md_to_blocks(md, facts))
    fine = figure_order_problems(md_to_blocks(md.replace("![Figure 1](figures/a.png)\n\n**Figure 1.** A caption.\n\nThe gain is small (Fig. 1).\n",
                                                         "The gain is small (Fig. 1).\n\n![Figure 1](figures/a.png)\n\n**Figure 1.** A caption.\n"), facts))
    check("0.57 review M8: with headings that carry no number the body still starts after the abstract: a figure before its paragraph is found, "
          "and one after a paragraph that names it as (Fig. 1) passes", any("Figure 1 appears before any text refers to it" in x for x in late) and not fine)
    study, out = _writer_study(tmp)
    _plan_figures(tmp, study, out)
    finding_first = dict(PLAN_WORDS_GOOD, results=(
        "On the withheld year the toy method gained 0.26 times the reference, with a 95 percent interval from -0.13 to 0.64 (Figure 1).\n\n"
        "That interval is wide beside the 30 percent share a split-sample test keeps back [@klemes1986], and it spans both signs (Fig. 2).\n\n"
        "The simulations run before any withheld value was read covered the known gain often enough to meet the bound fixed in advance, as Figure 3 shows."))
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "finding-first", finding_first)))
    flags = (last_written(out) or {}).get("flags") or []
    check("0.57 review M8: a Results paragraph that leads with its finding and names its figure in parentheses in that first sentence is written, "
          "with no flag for how it opens" + (f" (said: {said[:300]})" if said else ""), not said and not any("opens with the figure" in f for f in flags))
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "shows", PLAN_WORDS_GOOD)))
    flags = (last_written(out) or {}).get("flags") or []
    none = dict(finding_first, results=finding_first["results"].replace(" (Fig. 2)", ""))
    said2 = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "none", none)))
    check("0.57 review M8: a paragraph that opens \"Figure 1 shows\" is flagged, not refused; one whose first sentence names no figure is refused"
          + (f" (said: {said[:200]})" if said else ""),
          not said and sum("opens with the figure" in f for f in flags) == 3 and "paragraph 2: its first sentence gives the finding Figure 2 carries and names the figure" in said2)
    texts = [(FACTORY / "agents" / "writer" / "skills" / "draft-from-facts" / "SKILL.md").read_text(), (FACTORY / "agents" / "writer" / "agent.md").read_text()]
    check("0.57 review M8: the drafting skill and the writer's file say a Results paragraph leads with the finding and names its figure in that "
          "sentence, in the text or in parentheses, not \"Figure 1 shows\"",
          all("leads with the finding" in t and "(Figure 1)" in t and "beginning with what" not in t for t in texts) and "not \"Figure 1 shows" in texts[0])


ROUND_057 += (_selftest_057_review_m8,)


def _selftest_057_referee_rounding(tmp: Path, check) -> None:
    """After the referee's report (finding 8): one rule wherever a recorded number is printed, round half up on its decimal string as
    recorded, so 0.475 and 0.065 are not rounded in opposite directions; the prose is held to the same rule; a figure writes one more digit
    where two values that differ would read the same, and the prose that does not is flagged."""
    check("0.57 referee, rounding: a recorded number is rounded half up on its decimal string, a negative one away from zero, and a zero has no sign",
          [rounded(0.475, 2), rounded(0.065, 2), rounded(-0.125, 2), rounded(-0.004, 2), rounded(0.2552, 2), rounded(2.5, 0), rounded(1, 2)]
          == ["0.48", "0.07", "-0.13", "0.00", "0.26", "3", "1.00"])
    check("0.57 referee, rounding: the prose is held to the same rule: 0.48 stands for a recorded 0.475, and 0.47 does not",
          number_backed("0.48", ["0.475"]) and not number_backed("0.47", ["0.475"]) and number_backed("0.07", ["0.065"]) and number_backed("0.475", ["0.475"]))
    check("0.57 referee, rounding: the tool's drawing of a figure carries the same rule, and writes one more digit where two values that differ "
          "would read the same",
          HALF_UP_SOURCE in RENDERER and FIGURE_NUMBERS_SOURCE in RENDERER and apart([0.07, 0.065, 0.475, 3]) == ["0.07", "0.065", "0.48", "3"]
          and apart([0.26, 0.64]) == ["0.26", "0.64"] and figure_num(0.475) == "0.48")
    facts = {"figures": [{"id": "when", "values": [{"record.years": [9, 50, 60], "record.detectable": [0.475, 0.07, 0.065]}]}]}
    flags = same_reading_flags({"results": "The speed-up detected was 0.48 with nine years of later data and still 0.07 with 60 (Figure 1)."}, facts)
    check("0.57 referee, rounding: a number in the prose that two values of a figure's series would both give at its digits is flagged, with the "
          "values it could be", len(flags) == 1 and "0.07" in flags[0] and "0.065" in flags[0] and "one more digit" in flags[0]
          and not same_reading_flags({"results": "The speed-up detected was 0.48 with nine years and still 0.065 with 60 (Figure 1)."}, facts))


ROUND_057 += (_selftest_057_referee_rounding,)


def _selftest_057_referee_statement(tmp: Path, check) -> None:
    """After the referee's report (findings 4 and 10c): the Use of AI statement is a few plain sentences a journal would print: what the
    agents did, what the authors did, what was checked and by whom, how much of each cited work was read; in a paper's words; the counts by
    origin are in provenance.md; that names and authorship are as declared is said once."""
    study, out = _writer_study(tmp, git_repo=True)
    _plan_figures(tmp, study, out)
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "w", PLAN_WORDS_GOOD)))
    use = lambda: norm((out / "draft.md").read_text().split("## Use of AI")[1].split("## Author Contributions")[0])  # noqa: E731
    first = use()
    banned = ("the tool", "output record", "fact sheet", "manuscript log", "its caller declared", "The logs")
    check("0.57 referee, statement: the Use of AI statement is a few plain sentences (since 0.57.1 one for each role), in a paper's words: no "
          "tool, output records, fact sheet, manuscript log or caller; it says once that model names and authorship are as declared"
          + (f" (said: {said[:200]})" if said else f" ({first})" * (any(b in first for b in banned) or len(SENTENCE_END.split(first)) > 9)),
          not said and not any(b in first for b in banned) and not common.factory_words_in(first) and len(SENTENCE_END.split(first)) <= 9
          and first.count("as declared when the work was done") == 1 and "not verified" in first)
    check("0.57 referee, statement: it says what the agents did, that the figures were drawn by software to a plan the authors approved, what the "
          "authors have written so far, and what was checked",
          "AI agents did much of this work" in first and "The writer agent (selftest-model) drafted the text" in first
          and "drawn by software from the archived results, to a plan the authors approved" in first
          and "The authors have not yet written or edited any part of this draft" in first and "had not yet been checked against the passages they rely on" in first)
    _git_commit(tmp, "The Writer Agent")
    md = (out / "draft.md").read_text()
    intro = "Whether a toy method beats its reference is a question every new method meets, and few answer it on data withheld in advance."
    (out / "draft.md").write_text(re.sub(r"\*\[For you to write: the Introduction.*?(?=\n## 2 Data)", intro + "\n", md, flags=re.S).replace(
        "One synthetic year cannot say whether the toy method helps.", "One synthetic year cannot say whether the toy method helps, though its sign leans toward a gain."))
    _git_commit(tmp, "Ada Scientist")
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "w2", PLAN_WORDS_GOOD)))
    _check_the_citations(tmp, study, out)
    said2 = _refusal(manuscript_revise, study, A(by="agent:writer"))
    then = use()
    prov = (out / PROVENANCE_FILE).read_text() if (out / PROVENANCE_FILE).is_file() else ""
    check("0.57 referee, statement: once the authors have written and the citations are checked, it names the parts the authors wrote and edited, "
          "as their committed versions show, and who checked the citing sentences; the counts by origin are in provenance.md, not in the statement"
          + (f" (said: {said[:200]} | {said2[:200]} | {then})" if said or said2 or "The authors wrote" not in then else ""),
          not said and not said2 and "The authors wrote the Introduction and edited parts of the Conclusions, as the versions of the draft they committed show" in then
          and "the writer agent checked" in then and "no person has checked them" in then and not re.search(r"\b\d+ (?:was|were) (?:drafted|written)", then)
          and "## Counts by origin" in prov and "1 written by you" in prov and "1 edited by you from a draft" in prov)


ROUND_057 += (_selftest_057_referee_statement,)


def _selftest_057_referee_references(tmp: Path, check) -> None:
    """After the referee's report (finding 13) and the review's L3 and L4: volume, number and pages are BibTeX fields of their own, never
    part of the journal's name; a DOI is printed as it was given; `others` is et al.; a team whose name holds a comma is written in braces
    and cited whole; the data citation of a product is the entry that names that product and version, the dataset's own page first."""
    global DOI_FETCH
    os.environ["SCIENCE_FACTORY_HOME"] = str(tmp / "home")
    study = _fresh(tmp / "studies", "STUDY-REF")
    lib = Library.of_study(study.d)
    library_add(_lib(study, "10.5555/ABC-Def.2020", role="data", kind="data", product="ERA5", found_at="https://journal.example.org/era5", read="abstract",
                     title="The ERA5 global reanalysis", authors="Hersbach, Hans; others", year=2020, where="Quarterly Journal of Toy Weather 146(730), 1999-2049"))
    library_add(_lib(study, "https://academies.example.org/report", role="context", title="Toy climate in review",
                     authors="{National Academies of Sciences, Engineering, and Medicine}", year=2021, where="The Academies Press"))
    e, team = lib.find("hersbach2020") or {}, lib.find("nationalacademiesofsciencesengineeringandmedicine2021") or {}
    cites = {c["key"]: c for c in paper_citations(study, study.plan())}
    bib = bib_entry(cites["hersbach2020"]) if "hersbach2020" in cites else ""
    check("0.57 referee, references: the journal's name, the volume, the number and the pages are fields of their own in BibTeX, so only the name "
          "is set in italics; a DOI is printed as it was given, and found in any case" + (f" ({bib})" if "volume = {146}" not in bib else ""),
          "journal = {Quarterly Journal of Toy Weather}" in bib and "volume = {146}" in bib and "number = {730}" in bib and "pages = {1999--2049}" in bib
          and "\\url{https://doi.org/10.5555/ABC-Def.2020}" in bib and e.get("doi") == "10.5555/abc-def.2020" and lib.find("10.5555/abc-DEF.2020") is not None
          and "<https://doi.org/10.5555/ABC-Def.2020>" in reference_line(cites["hersbach2020"]))
    check("0.57 review L3: one named author and `others` is cited as et al., in the text, in the reference list and in BibTeX (which has its own "
          "word for it)", cited_forms(e)[0] == "Hersbach et al. (2020)" and "author = {Hersbach, Hans and others}" in bib
          and reference_line(cites["hersbach2020"]).startswith("Hersbach, Hans et al. (2020). "))
    tb = bib_entry(cites[team["id"]]) if team else ""
    check("0.57 review L3: a team whose name holds a comma is given in braces and cited whole, never read as a person" + (f" ({tb})" if "author = {{National" not in tb else ""),
          bool(team) and cited_forms(team)[0] == "National Academies of Sciences, Engineering, and Medicine (2021)"
          and "author = {{National Academies of Sciences, Engineering, and Medicine}}" in tb
          and reference_line(cites[team["id"]]).startswith("National Academies of Sciences, Engineering, and Medicine (2021). "))
    DOI_FETCH = _crossref_of({"10.5555/gain-2019": dict(CROSSREF_ANSWER["message"], issue="4")})
    try:
        library_add(_lib(study, "10.5555/gain-2019", role="method"))
    finally:
        DOI_FETCH = _no_network
    got = bib_entry({c["key"]: c for c in paper_citations(study, study.plan())}["okafor2019"])
    check("0.57 referee, references: the issue Crossref gives is kept as the number", (lib.find("okafor2019") or {}).get("number") == "4" and "number = {4}" in got
          and "journal = {Journal of Instruments}" in got)
    d = lambda i, product, title, **f: {"id": i, "role": {"is": "data"}, "title": title, "found": {"kind": "data", "product": product, **f}}  # noqa: E731
    held = [d("lenssen2019", "GISTEMP", "Improvements in the GISTEMP uncertainty model", read="abstract"),
            d("gistempteam2026", "GISTEMP v4", "GISS Surface Temperature Analysis (GISTEMP), version 4", read="the dataset's page"),
            d("dee2011", "ERA-Interim", "The ERA-Interim reanalysis"), d("morice2012", "HadCRUT4", "Quantifying uncertainties: the HadCRUT4 data set")]
    check("0.57 review L4: the data citation of a product is the dataset's own page before a paper about it; an entry that names another product "
          "of the family (ERA-Interim for ERA5) or another version (HadCRUT4 for HadCRUT5) is not it",
          product_cited("GISTEMP", held) == ["gistempteam2026", "lenssen2019"] and product_cited("ERA5", held) == [] and product_cited("HadCRUT5", held) == []
          and product_cited("HadCRUT4", held) == ["morice2012"])


ROUND_057 += (_selftest_057_referee_references,)


def _selftest_057_referee_units_and_standing(tmp: Path, check) -> None:
    """After the referee's report (findings 7 and 10a): the unit a record gives as C is printed as a paper prints it, in the tool's own
    text and in the writer's; where no public, time-stamped approval of the plan exists the tool's sentences say the plan was fixed and
    checksummed before the later data were read and is not deposited, and the word preregistered up front is a flag the scientist answers."""
    def celsius(plan):
        plan["headline"]["units"] = "C per decade"
        plan["question"] = "How much faster do the later months warm, in C per decade, beside the 0.05 C per decade that would matter?"
        plan["estimates"][0]["statement"] = "The excess rate in C per decade, registered in advance with its 95 percent interval."
    study, out = _paper_study(tmp, "STUDY-UNIT", change=celsius), tmp / "paper-drafts" / "STUDY-UNIT"
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True))
    facts = yaml.safe_load((out / FACTS_FILE).read_text()) if (out / FACTS_FILE).is_file() else {}
    md, tx = ((out / n).read_text() if (out / n).is_file() else "" for n in ("draft.md", "draft.tex"))
    est = (facts.get("results") or {}).get("estimate") or {}
    check("0.57 referee, units: a record's unit of C is printed with its degree sign in the fact sheet, the Supporting Information and the "
          "LaTeX, so the tool's text and the authors' agree" + (f" (said: {said[:200]})" if said else ""),
          not said and est.get("units") == "°C per decade" and "0.26 °C per decade" in str(est.get("in_words"))
          and "in °C per decade, beside the 0.05 °C per decade that would matter" in md and "\\textdegree{}C per decade" in tx
          and "0.26 °C per decade" in (out / NOTES_FILE).read_text())
    bare = dict(PAPER_WORDS_GOOD, results="The later months warmed faster by 0.26 C per decade (95 percent interval -0.13 to 0.64; Figure 1).")
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "bare", bare)))
    good = dict(bare, results=bare["results"].replace("0.26 C per", "0.26 °C per"))
    buf, said2 = io.StringIO(), ""
    try:
        with contextlib.redirect_stdout(buf):
            cmd_paper_draft(study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "degrees", good)))
    except Refused as r:
        said2 = str(r)
    check("0.57 referee, units: the writer's words that give the unit without its degree sign are refused, with the unit to write; with it they "
          "are written" + (f" (said: {said2[:200]})" if said2 else ""), "with its degree sign, °C" in said and "the unit" in said and not said2)
    md = (out / "draft.md").read_text()
    o = md.split("## Open Research")[1].split("## Use of AI")[0]
    pre = (facts.get("method") or {}).get("preregistration") or {}
    check("0.57 referee, standing: where the plan's approval is not public and time-stamped, the tool's own sentences say the plan was fixed and "
          "checksummed before the later data were read and is not deposited where a reader can check, and do not call it preregistered",
          pre.get("public") is False and "fixed and checksummed" in str(pre.get("say")) and "fixed and checksummed on" in o
          and "has not been deposited where a reader can check" in o and "preregistered" not in o
          and "### S1. The analysis plan fixed in advance" in md and "The question, as fixed in the plan:" in md
          and "registered in advance" not in md and "fixed in advance with its 95 percent interval" in md and "| the analysis plan fixed in advance |" in md)
    flags = (last_written(out) or {}).get("flags") or []
    library_find(A(study=str(study.d), by="agent:writer", answer="preregistered", told_by="Ada Scientist", in_words="The plan is deposited with a time stamp; the link goes in Open Research."))
    said3 = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "degrees", good)))
    check("0.57 referee, standing: the word preregistered in the abstract is then a flag, never a refusal, and the scientist's answer ends it",
          sum("says preregistered" in f and "abstract" in f for f in flags) == 1 and "answer preregistered" in " ".join(flags)
          and not said3 and not any("says preregistered" in f for f in (last_written(out) or {}).get("flags") or []))
    public = copy_of(facts)
    public["method"]["preregistration"]["public"] = True
    check("0.57 referee, standing: where the approval was checked on the shared platform the tool keeps the word preregistered; the words' page "
          "says when a paper may use it",
          "The analysis plan was preregistered on" in " ".join(open_research_lines(public, None)) and supplement_lines(public)[0][0].startswith("The question, as preregistered:")
          and "fixed and checksummed before the later data were read" in (REPO / "docs" / "WORDS.md").read_text())


def _selftest_057_referee_not_in_the_plan(tmp: Path, check) -> None:
    """After the referee's report (findings 2 and 8): the fact sheet lists, for Methods, each figure and analysis that was not part of the
    plan; a simulation a figure draws on is described with its runs, seed and grid; where a criterion was measured otherwise in an earlier
    run of the same simulation study, both numbers are given, and a summary that quotes one alone is flagged."""
    study = _paper_study(tmp, "STUDY-BOTH")
    ev = study.events()
    last = [e for e in ev if e["kind"] == "test.run" and e["data"].get("test") == "simulation-study"][-1]
    earlier = {"kind": "test.run", "at": "2031-01-01T00:00:00Z", "seq": -1, "data": {
        "test": "simulation-study", "exit": 0, "plan_sha": last["data"].get("plan_sha"), "rates": {"e": {"coverage_when_true": 0.858}},
        "cases": {"e": {"coverage_when_true": ["0", "0.05", "0.10", "0.25", "0 warm end", "0.05 warm end"]}}}}
    sim = simulation_facts(study, study.plan(), [earlier] + ev, 2) or {}
    crit = next((c for c in sim.get("criteria") or [] if c["rate"] == "interval coverage"), {})
    facts = {"question": {"as_preregistered": "q"}, "results": {}, "method": {}, "simulation": sim}
    s2 = " ".join(x for kind, block in supplement_lines(facts)[1] if kind == "evidence" for x in block)
    check("0.57 referee, both numbers: a criterion measured otherwise in an earlier run of the same simulation study carries that number too, "
          "with whether it met the criterion and the cases it was measured over, and the Supporting Information gives both",
          crit.get("measured") == "0.94" and [(x["measured"], x["met"], len(x.get("over") or [])) for x in crit.get("earlier") or []] == [("0.86", False, 6)]
          and "measured 0.94" in s2 and "an earlier run" in s2 and "0.86" in s2 and "missed" in s2 and "6 cases" in s2)
    flags = both_numbers_flags({"abstract": "Simulations with the truth known gave an interval coverage of 0.94.", "results": "Coverage was 0.94 and, in an earlier run, 0.86."}, {"simulation": sim})
    check("0.57 referee, both numbers: a summary that quotes the later number alone is flagged; a text that gives both is not",
          len(flags) == 1 and flags[0].startswith("abstract: ") and "0.86" in flags[0] and "give both" in flags[0])
    nb = tmp / "notebooks" / "STUDY-BOTH"
    nb.mkdir(parents=True, exist_ok=True)
    (nb / "power.json").write_text(json.dumps({"runs": 1000, "seed": 20261204, "grid": 0.005, "years": [5, 9, 60], "detectable": [1.05, 0.475, 0.065]}))
    (nb / "runs.jsonl").write_text(json.dumps({"kind": "variation", "label": "how long a record would need", "at": "2031-02-01T00:00:00Z",
                                               "record": {"file": "power.json", "sha256": sha_file(nb / "power.json")}}) + "\n")
    got = variation_settings(study, "how long a record would need", sha_file(nb / "power.json"))
    figs = [{"id": "the-result", "message": "m", "not_preregistered": False, "drawn_from": ["the output record output-records/held-out.json"]},
            {"id": "when", "message": "m", "not_preregistered": True, "drawn_from": ["the notebook's variation \"how long a record would need\", not preregistered"]}]
    listed = not_in_the_plan({"figures": figs, "sensitivity_not_preregistered": [{"label": "the later data cut at mid-year"}]})
    sim2 = dict(sim, drawn_on_by_figures=[{"figure": 2, "variation": "how long a record would need", "date": {"in_words": "1 February 2031"}, "settings": got}])
    s2 = " ".join(x for kind, block in supplement_lines(dict(facts, simulation=sim2))[1] if kind == "evidence" for x in block)
    skill = (FACTORY / "agents" / "writer" / "skills" / "draft-from-facts" / "SKILL.md").read_text()
    check("0.57 referee, not in the plan: the fact sheet lists for Methods each figure and analysis that was not part of the plan; a simulation "
          "a figure draws on is described with its runs, seed and grid; the skill says Methods says it once, and to give both numbers of a criterion",
          got == {"runs": 1000, "seed": 20261204, "grid": 0.005} and len(listed) == 2 and listed[0].startswith("Figure 2") and "cut at mid-year" in listed[1]
          and "Figure 2 draws on simulations" in s2 and "1000 simulated records" in s2 and "the random seed 20261204" in s2 and "a search step of 0.005" in s2
          and "says it once" in skill and "give both" in skill)


ROUND_057 += (_selftest_057_referee_units_and_standing, _selftest_057_referee_not_in_the_plan)


THEIRS = {"work": "klemes1986", "passage": "p. 20", "numbers": {"theirs": 0.31}, "plus_minus": {"theirs": 0.05},
          "measures": "the gain on the withheld record of that study, as measured"}
COMPARED = {"id": "where-it-sits", "message": "The gain sits beside the gain an earlier study reported, and the two intervals overlap.",
            "sources": [{"record": "output-records/held-out.json", "fields": ["gain.estimate", "gain.ci_low", "gain.ci_high"]}, THEIRS],
            "draw": {"panels": [{"title": "The gain beside a published one", "x_label": "gain, times the reference", "marks": [{"kind": "categories", "items": [
                {"x": "gain.estimate", "low": "gain.ci_low", "high": "gain.ci_high", "label": "this study, the withheld year"},
                {"x": "theirs", "low": "theirs_low", "high": "theirs_high", "label": "Klemes, the withheld record of that study", "color": "grey"}]}]}]}}
COVERAGE_COMPARED = {"id": "coverage", "message": "Coverage in the simulations sits well above the gain an earlier study reported.",
                     "sources": [{"record": "output-records/simulation-study.json", "fields": ["estimates.e.coverage_when_true"]}, THEIRS],
                     "draw": {"panels": [{"title": "Coverage beside a published gain", "x_label": "value", "marks": [{"kind": "categories", "items": [
                         {"x": "estimates.e.coverage_when_true", "label": "coverage in the simulations"},
                         {"x": "theirs", "low": "theirs_low", "high": "theirs_high", "label": "Klemes, the withheld record of that study", "color": "grey"}]}]}]}}


def _selftest_057_referee_comparison(tmp: Path, check) -> None:
    """After the referee's report (finding 1): a figure that sets the study's own value beside a value from a work draws each with its
    interval where the output record or the passage holds one, and says what the work's value measures; where no output record holds an
    interval for the study's value, the plan step says so and the caption must say none is shown."""
    study, out = _writer_study(tmp, place=False)
    library_passage(A(study=str(study.d), by="agent:analyst", id="klemes1986", at="p. 20", text="The gain reported there is 0.31 ± 0.05 on the withheld record."))
    (tmp / "roles-good.yaml").write_text(yaml.safe_dump(ROLES_GOOD))
    manuscript_place(study, A(by="agent:writer", file=str(tmp / "roles-good.yaml")))
    manuscript_place(study, A(by="agent:writer", confirm=True, told_by="Ada Scientist", in_words="Yes, those roles and readings are right."))
    plan = lambda fig2=None, fig3=None: {"figures": [FIGURE_PLAN_GOOD["figures"][0], fig2 or COMPARED, fig3 or FIGURE_PLAN_GOOD["figures"][2]]}  # noqa: E731
    bare = copy_of(COMPARED)
    bare["draw"]["panels"][0]["marks"][0]["items"][0] = {"x": "gain.estimate", "label": "this study, the withheld year"}
    said = _plan_figures(tmp, study, out, plan(bare), approve=False)
    check("0.57 referee, comparison: the study's own value set beside a work's without its interval, which the output record holds, is refused, "
          "naming the fields that hold it" + (f" (said: {said[:200]})" if "interval" not in said else ""),
          "gain.estimate" in said and "without its interval" in said and "gain.ci_low" in said and "gain.ci_high" in said)
    unsaid = copy_of(COMPARED)
    del unsaid["sources"][1]["measures"], unsaid["sources"][1]["plus_minus"]
    unsaid["draw"]["panels"][0]["marks"][0]["items"][1] = {"x": "theirs", "label": "Klemes", "color": "grey"}
    said = _plan_figures(tmp, study, out, plan(unsaid), approve=False)
    check("0.57 referee, comparison: a work's value set beside the study's says what it measures (which series, adjusted or as measured, which "
          "years), and carries the uncertainty its passage gives" + (f" (said: {said[:300]})" if "measures" not in said else ""),
          "says what its numbers measure (`measures`" in said and "the passage gives an uncertainty" in said and "plus_minus" in said)
    buf = io.StringIO()
    (tmp / "figure-plan.yaml").write_text(yaml.safe_dump(plan(fig3=COVERAGE_COMPARED), sort_keys=False))
    with contextlib.redirect_stdout(buf):
        said = _refusal(manuscript_figures, study, A(by="agent:writer", file=str(tmp / "figure-plan.yaml")))
    told = buf.getvalue()
    check("0.57 referee, comparison: a plan that draws each compared value with its interval is recorded, and the list for the scientist says "
          "what each work's value measures; where no output record holds an interval for the study's value the plan step says so, and what "
          "would record it" + (f" (said: {said[:300]})" if said else ""),
          not said and "which measures the gain on the withheld record of that study, as measured" in told
          and "no output record holds an interval for estimates.e.coverage_when_true" in told and "analysis that records it" in told)
    said = _plan_figures(tmp, study, out, plan(fig3=COVERAGE_COMPARED))
    words = dict(PLAN_WORDS_GOOD, results=PLAN_WORDS_GOOD["results"].replace(" [@klemes1986]", ""))
    said1 = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "nocap", words)))
    caps = {"coverage": "Coverage of the interval in the simulations beside the gain Klemes reported with its uncertainty. No interval is shown for the coverage, because none was recorded."}
    said2 = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "cap", dict(words, captions=caps))))
    check("0.57 referee, comparison: the figures are drawn with their intervals; the caption of a comparison whose own value has no interval "
          "must say none is shown" + (f" (said: {said[:200]} | {said2[:300]})" if said or said2 else ""),
          not said and "the caption of coverage" in said1 and "no interval" in said1 and not said2)
    skill = (FACTORY / "agents" / "writer" / "skills" / "plan-the-figures" / "SKILL.md").read_text()
    check("0.57 referee, comparison: the skill says not to set unlike quantities side by side without saying what differs, and that a comparison "
          "without intervals is not a result", "unlike quantities side by side" in skill and "A comparison without intervals is not a result" in skill)


ROUND_057 += (_selftest_057_referee_comparison,)


def _selftest_057_review_lows(tmp: Path, check) -> None:
    """After the review, the cheap lows: L5 (the check's count says what it counts), L7 (the writer's own `library add` gives the address
    read and a passage), L8 (the confirmation names how many works the scientist saw), L9 (`--words` given the tool's own copy), L10 (the
    small faults of 0.57 that had no check of their own), L12 (the scientist is shown the kind when finding, the role when placing)."""
    study, out = _writer_study(tmp)
    said = _refusal(library_add, A(what_to_add="10.5555/made-up-2024", study=str(study.d), by="agent:writer", role="context", title="A work nobody fetched",
                                   authors="Nobody, Ann", year=2024))
    check("0.57 review L7: a work the writer adds itself gives the address it was read at and a passage of it; without them it does not enter",
          "--found-at" in said and "--passage" in said and Library.of_study(study.d).find("nobody2024") is None)
    told = _found(tmp, study, FOUND_GOOD)
    check("0.57 review L12: the list of works found shows the scientist each work's kind, in words, and leaves its role to the placing step",
          "- ruiz: Ruiz and Okafor (2025), A toy method gains nothing on new data, a prior result;" in told
          and not any(", role " in ln for ln in told.splitlines() if ln.startswith("- ")) and "when the literature is placed" in told)
    wrong = _confirm_found(study, works=5)
    none_yet = Manuscript(out).last("literature.found.confirmed") is None
    right = _confirm_found(study, works=2)
    check("0.57 review L8: the confirmation names how many works the list the scientist saw held, and a count that is not the proposal's is refused "
          "before anything is added" + ("" if right == 0 else f" (ended: {right})"),
          "Refused" in str(wrong) and "the list the scientist saw" in str(wrong) and none_yet and right == 0
          and "names how many works" in _refusal(library_find, A(study=str(study.d), by="agent:writer", confirm=True, told_by="Ada Scientist", in_words="Yes, add those.")))
    roles = copy_of(ROLES_GOOD)
    roles["works"]["ruiz2025"] = {"role": "context", "why": "It is the main prior result against a gain.", "concludes": {
        "says": "On data withheld in advance the toy method shows no gain.", "passage": "abstract", "direction": "no-change"}}
    roles["works"]["toyrecordteam2026"] = {"role": "data", "why": "It is the provider's citation for the data analysed."}
    (tmp / "roles-l.yaml").write_text(yaml.safe_dump(roles))
    manuscript_place(study, A(by="agent:writer", file=str(tmp / "roles-l.yaml")))
    manuscript_place(study, A(by="agent:writer", confirm=True, told_by="Ada Scientist", in_words="Yes, as placed."))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        said = _plan_figures(tmp, study, out)
    words = dict(PLAN_WORDS_GOOD, data="The data were synthetic values of the Toy record, made for testing methods [@toyrecordteam2026], withheld from the "
                                       "analysis until the plan, its code and the data were fixed together.")
    said = said or _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "w", words)))
    again = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=str(out / WORDS_COPY)))
    check("0.57 review L9: `--words` given the tool's own copy of the words beside the draft writes the draft again, with no error about the file"
          + (f" (said: {said[:200]} | {again[:200]})" if said or again else ""), not said and not again)
    check("0.57 review L10: the approval of the figure plan lists the figures with no full stop before a semicolon", ".;" not in buf.getvalue() and "figure plan approved" in buf.getvalue())
    _check_the_citations(tmp, study, out)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ok = _refusal(cmd_paper_draft, study, A(by="agent:writer", check=True))
    check("0.57 review L5: the draft's check says how many works have the role method, data or comparison, not that the analysis relied on them"
          + (f" (said: {ok[:300]})" if ok else ""), not ok and "the 2 works with role method, data or comparison" in buf.getvalue() and "relied on appear" not in buf.getvalue())
    (tmp / "report.md").write_text("# Referee's report\n\nRead as a referee would.\n\n```flags\nnone\n```\n")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        said = _refusal(cmd_referee, study, A(by="agent:review", file=str(tmp / "report.md")))
    harness = yaml.safe_load((FACTORY / "harnesses" / "local" / "harness.yaml").read_text())
    check("0.57 review L10: the tool's own last line after a referee's report names the writer; the local launcher makes the folder of exploratory "
          "studies at the start" + (f" (said: {said[:200]})" if said else ""),
          not said and "the writer takes the flags into a new words file" in buf.getvalue() and "explorations" in (harness.get("folders_made_at_start") or []))


ROUND_057 += (_selftest_057_review_lows,)


def _selftest_057_recheck_n2(tmp: Path, check) -> None:
    """After the recheck, N2: a paragraph of the writer's words that is a unit of the scientist's own version is theirs: the copied-passage
    check leaves it to the flag they get, so the writer is told one thing (keep your own paragraph in that slot), not two that point at each
    other."""
    study, out = _writer_study(tmp, git_repo=True)
    words = dict(PAPER_WORDS_GOOD, methods=PLAN_WORDS_GOOD["methods"])
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "v1", words)))
    _git_commit(tmp, "The Writer Agent")
    theirs = "One synthetic year cannot say whether the toy method helps; a model is judged on a period it was not fitted to, and one year is a short period."
    md = (out / "draft.md").read_text()
    (out / "draft.md").write_text(md.replace(words["conclusions"], theirs))
    _git_commit(tmp, "Ada Scientist")
    carried = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "v2", dict(words, conclusions=theirs))))
    check("0.57 recheck N2: the scientist's own paragraph carried in the writer's words is not refused as a copy of a passage; the one refusal says "
          "it is theirs and what the writer does" + (f" (said: {said[:200]} | {carried[:400]})" if said or "in a row" in carried else ""),
          not said and "words in a row of a passage" not in carried and "repeat a unit of yours" in carried and "word for word" in carried
          and "the writer keeps its own paragraph in that slot" in carried)
    kept = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "v3", words)))
    flags = (last_written(out) or {}).get("flags") or []
    check("0.57 recheck N2: with the writer's own paragraph in the slot the draft is written, the scientist's paragraph stands, and the copied "
          "run in it is a flag for them" + (f" (said: {kept[:300]})" if kept else ""),
          not kept and theirs in (out / "draft.md").read_text() and any(f.startswith("your text: Conclusions: ") and "words in a row of a passage of klemes1986" in f for f in flags))


ROUND_057 += (_selftest_057_recheck_n2,)


COPY_LIBRARY = [{"id": "team2026", "passages": [
    {"at": "the dataset's page", "text": "The GISS Surface Temperature Analysis version 4 (GISTEMP v4) is an estimate of global surface temperature change."},
    {"at": "abstract", "text": "We stress the importance of the El Niño-Southern Oscillation, and remove El Niño, volcanic and solar variability from the record."}]},
    {"id": "others2024", "passages": [
        {"at": "abstract", "text": "In 2023 global temperature leaped more than 0.4°C, and a restriction on aerosol emissions by ships is one cause; internal "
                                   "variability was a strong contributor."},
        {"at": "abstract, end", "text": "We find no evidence of a detectable change in the global warming trend since about 1970. “The truth is known,” they add."}]}]


def _selftest_057_recheck_n3(tmp: Path, check) -> None:
    """After the recheck, N3 and L1: a name or an acronym is no content of a copied run, so a dataset named in full passes; in the writer's
    words a run of eight or more ordinary words is refused and one of six or seven is a flag; the message says a name or a standard phrase
    may stand and how; the scientist answers the flag once. A quotation is read as one in single curly marks, in LaTeX's marks, as a block
    quote, over two sentences, and around a passage that holds marks of its own. The copies the referee quoted are still caught."""
    level = lambda t: (copied_from(t, COPY_LIBRARY) or (None, None, None, None))[3]  # noqa: E731
    check("0.57 recheck N3: a dataset named in full, and a phrase made of a name, are no copy of the passage that names them",
          level("We analysed the GISS Surface Temperature Analysis version 4 (GISTEMP v4), as released in 2026.") is None
          and level("Others stress the importance of the El Niño-Southern Oscillation for such years.") is None)
    check("0.57 recheck N3: the copies the referee quoted are still caught: a run of six or seven words as a flag, one of eight or more as a refusal",
          [level("In 2023 global temperature leaped more than 0.4 °C (Others, 2024)."), level("A restriction on aerosol emissions by ships followed."),
           level("They found that internal variability was a strong contributor."), level("With adjustment, El Niño, volcanic and solar variability is removed."),
           level("They report no evidence of a detectable change in the global warming trend since about 1970.")] == ["refuse", "flag", "flag", "flag", "refuse"])
    quoted = ("They report ‘no evidence of a detectable change in the global warming trend since about 1970’ (Others, 2024).",
              "They report ``no evidence of a detectable change in the global warming trend since about 1970'' (Others, 2024).",
              "> We find no evidence of a detectable change in the global warming trend since about 1970.",
              "In their words: “We find no evidence of a detectable change in the global warming trend since about 1970. “The truth is known,” they add.”",
              "As they put it, \"In 2023 global temperature leaped more than 0.4°C, and a restriction on aerosol emissions by ships is one cause. Internal "
              "variability was a strong contributor.\" We agree.")
    got = [copied_problems("Discussion", t, COPY_LIBRARY) for t in quoted]
    check("0.57 recheck L1: a quotation is read as one in single curly marks, in LaTeX's marks, as a block quote, around a passage that holds "
          "marks of its own, and over two sentences" + (f" ({[g for g in got if g][:2]})" if any(got) else ""), not any(got))
    study, out = _writer_study(tmp)
    words = dict(PAPER_WORDS_GOOD, methods=PLAN_WORDS_GOOD["methods"] + " A check of this kind holds out 30 percent of the record [@klemes1986].")
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "seven", words)))
    flags = (last_written(out) or {}).get("flags") or []
    hit = next((f for f in flags if "words in a row of a passage of klemes1986" in f), "")
    check("0.57 recheck N3: in the writer's words a run of seven words is a flag, not a refusal, and the flag says a name or a standard phrase may "
          "stand and how the scientist says so once" + (f" (said: {said[:300]})" if said else ""),
          not said and "repeats 7 words in a row" in hit and "a name or a standard phrase of the field may stand" in hit and "--answer copied" in hit)
    library_find(A(study=str(study.d), by="agent:writer", answer="copied", told_by="Ada Scientist", in_words="That is the standard way to say what the test does; leave it."))
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "seven", words)))
    long = dict(words, methods=PLAN_WORDS_GOOD["methods"] + " A model is judged on a period it was not fitted to [@klemes1986].")
    refused = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "twelve", long)))
    check("0.57 recheck N3: the scientist's answer ends the flag for the paper, in their words; a run of eight or more in the writer's words is "
          "still refused" + (f" (said: {said[:300]})" if said else ""),
          not said and not any("words in a row" in f for f in (last_written(out) or {}).get("flags") or [])
          and "copied" in answered_flags(Manuscript(out)) and "repeats 12 words in a row of a passage of klemes1986" in refused)


ROUND_057 += (_selftest_057_recheck_n3,)


def _selftest_057_recheck_n4(tmp: Path, check) -> None:
    """After the recheck, N4: the scientist's answer to the flag on the word preregistered reaches what the tool says of the plan. The fact
    sheet carries the answer, the sentence it gives for Methods and Open Research say the plan is deposited as the authors state, with
    the marked place for the link, and neither says any longer that it is not deposited; the notes keep the answer."""
    study, out = _paper_study(tmp, "STUDY-N4"), tmp / "paper-drafts" / "STUDY-N4"
    words = _paper_words(tmp, "n4", PAPER_WORDS_GOOD)
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=words))
    open_research = lambda: (out / "draft.md").read_text().split("## Open Research")[1].split("## Use of AI")[0]  # noqa: E731
    before = open_research() if not said else ""
    library_find(A(study=str(study.d), by="agent:writer", answer="preregistered", told_by="Ada Scientist",
                   in_words="The plan is deposited at a public archive with a time stamp."))
    said2 = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=words))
    pre = ((yaml.safe_load((out / FACTS_FILE).read_text()) or {}).get("method") or {}).get("preregistration") or {}
    after = open_research() if not said2 else ""
    check("0.57 recheck N4: once the scientist answers the flag on preregistered, the fact sheet carries their answer, and the sentence it gives "
          "for Methods says the plan is deposited as the authors state, no longer that it is not" + (f" (said: {(said or said2)[:200]})" if said or said2 else ""),
          not said and not said2 and (pre.get("deposited_as_stated") or {}).get("said") == "The plan is deposited at a public archive with a time stamp."
          and (pre.get("deposited_as_stated") or {}).get("told_by") == "Ada Scientist" and "as the authors state" in str(pre.get("say"))
          and "not been deposited" not in str(pre.get("say")) and "fixed and checksummed" in str(pre.get("say")) and pre.get("public") is False
          and "do_not_say" not in pre)
    check("0.57 recheck N4: Open Research then says the same, with the marked place for the link, which is still the authors' to give; the "
          "notes for the authors keep the answer",
          "has not been deposited where a reader can check" in before and "has not been deposited" not in after
          and "as the authors state: [for you to give: its DOI or link]" in after and "fixed and checksummed on" in after
          and "answered (preregistered), as Ada Scientist told the agent" in (out / NOTES_FILE).read_text())
    writer_page = (REPO / "docs" / "WRITER.md").read_text()
    check("0.57 recheck N4: the writer's page says what the answer changes and that the link is still yours to give",
          "as the authors state" in writer_page and "the link is still yours to give" in writer_page)


ROUND_057 += (_selftest_057_recheck_n4,)


def _selftest_057_recheck_t2(tmp: Path, check) -> None:
    """After the recheck, T2 (found making the demo's Figure 2): an uncertainty a passage prints in brackets as the final digits of a number,
    0.27(3) for 0.27 plus or minus 0.03, may be given as that number's plus_minus; the plan step reads the brackets as an uncertainty and
    refused the number drawn without one, while this step reported the uncertainty missing from the passage."""
    entries = [{"id": "foster2011", "authors": ["Foster, Grant", "Rahmstorf, Stefan"], "year": 2011, "passages": [
        {"at": "Table 1", "sha256": "t1", "text": "NASA 0.27(3) 0.36(3) 2013/APR 2028. Land 1.52(13). Sea level 12(3) and -0.175(11)."}]}]
    take = lambda numbers, pm: source_values(None, {}, [], {"work": "foster2011", "passage": "Table 1", "numbers": numbers, "plus_minus": pm},  # noqa: E731
                                             entries, {"foster2011": {"t1"}})
    vals, missing = take({"nasa": 0.27, "land": 1.52, "sea": 12, "fall": -0.175}, {"nasa": 0.03, "land": 0.13, "sea": 3, "fall": 0.011})[2:4]
    check("0.57 recheck T2: a plus_minus equal to the bracketed digits scaled to the number's last decimal is taken from the passage: 0.27(3) "
          f"gives 0.03, 1.52(13) gives 0.13, 12(3) gives 3 (missing: {missing})",
          not missing and (vals.get("nasa_low"), vals.get("nasa_high")) == (0.24, 0.3) and vals.get("land_plus_minus") == 0.13
          and (vals.get("sea_low"), vals.get("sea_high")) == (9.0, 15.0) and (vals.get("fall_low"), vals.get("fall_high")) == (-0.186, -0.164))
    wrong = [take({"nasa": 0.27}, {"nasa": pm})[3] for pm in (0.3, 0.13, 3)]
    check("0.57 recheck T2: the digits at another scale, or the brackets of another number, are still not in the passage",
          wrong == [["nasa, plus or minus 0.3"], ["nasa, plus or minus 0.13"], ["nasa, plus or minus 3"]])


ROUND_057 += (_selftest_057_recheck_t2,)


def _selftest_057_recheck_t1(tmp: Path, check) -> None:
    """After the recheck, T1 (found making the demo's supplement): the Supporting Information said of every figure drawn from a notebook
    variation that it draws on simulations. It says simulations only when the variation's output record holds runs or a seed, with those
    settings; any other variation is an analysis that was not part of the plan, and its recorded values are not given as settings."""
    study = _paper_study(tmp, "STUDY-T1")
    nb = tmp / "notebooks" / "STUDY-T1"
    nb.mkdir(parents=True, exist_ok=True)
    (nb / "power.json").write_text(json.dumps({"runs": 1000, "seed": 20261204, "grid": 0.005, "detectable": [1.05, 0.475]}))
    (nb / "intervals.json").write_text(json.dumps({"window_years": 30, "trend": 0.19, "series": [0.1, 0.2]}))
    (nb / "runs.jsonl").write_text("".join(json.dumps({"kind": "variation", "label": label, "at": "2031-02-01T00:00:00Z",
                                                       "record": {"file": name, "sha256": sha_file(nb / name)}}) + "\n"
                                           for label, name in (("how long a record would need", "power.json"), ("each trend with its interval", "intervals.json"))))
    planned = [{"id": "a", "drawn_from": ["the output record output-records/held-out.json"], "source_shas": ["x"]},
               {"id": "b", "drawn_from": ["the notebook's variation \"each trend with its interval\", not preregistered"], "source_shas": [sha_file(nb / "intervals.json")]},
               {"id": "c", "drawn_from": ["the notebook's variation \"how long a record would need\", not preregistered"], "source_shas": [sha_file(nb / "power.json")]}]
    drawn = figures_drawn_on(study, planned, {"sensitivity_not_preregistered": [{"label": "each trend with its interval", "date": {"in_words": "1 February 2031"}}]})
    facts = {"question": {"as_preregistered": "q"}, "results": {}, "method": {}, "simulation": {"drawn_on_by_figures": drawn}}
    s2 = [x for kind, block in supplement_lines(facts)[1] if kind == "evidence" for x in block]
    check("0.57 recheck T1: a figure drawn from a notebook variation whose record holds no runs and no seed draws on an analysis that was not "
          f"part of the plan, not on simulations, and its recorded values are not listed as settings ({s2[:1]})",
          [(d["figure"], d.get("simulation")) for d in drawn] == [(2, False), (3, True)] and "settings" not in drawn[0] and len(s2) == 2
          and s2[0] == "Figure 2 draws on an analysis that was not part of the plan, as run in the notebook on 1 February 2031.")  # in a sentence since 0.57.1
    check("0.57 recheck T1: a variation whose record holds runs or a seed is still given as simulations, with its runs, seed and grid",
          len(s2) == 2 and s2[1] == ("Figure 3 draws on simulations that were not part of the plan, as run in the notebook with 1000 simulated records, the "
                                    "random seed 20261204 and a search step of 0.005."))


ROUND_057 += (_selftest_057_recheck_t1,)


def _selftest_057_recheck_citation_check(tmp: Path, check) -> None:
    """After the recheck, T2 at the citation check and T8 (found in the demo paper's trial run): a sentence may give the uncertainty its
    work prints in brackets as the final digits of a number; and a sentence that begins with a citation mark or a quotation mark is a
    sentence of its own, not the end of the one before."""
    study, out = _writer_study(tmp, place=False)
    library_passage(A(study=str(study.d), by="agent:analyst", id="klemes1986", at="p. 13", text="The gain on the withheld record was 0.27(3)."))
    (tmp / "roles-good.yaml").write_text(yaml.safe_dump(ROLES_GOOD))
    manuscript_place(study, A(by="agent:writer", file=str(tmp / "roles-good.yaml")))
    manuscript_place(study, A(by="agent:writer", confirm=True, told_by="Ada Scientist", in_words="Yes, those roles and readings are right."))
    words = dict(PAPER_WORDS_GOOD, methods=PLAN_WORDS_GOOD["methods"] + " An earlier study put the gain at 0.27, with a standard error of 0.03 [@klemes1986].")
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "brackets", words)))
    told = _check_the_citations(tmp, study, out) if not said else ""
    check("0.57 recheck T2: the citation check takes a number that the work's passage prints in brackets as the final digits of another, 0.03 "
          f"for 0.27(3) (said: {(said or told)[:260]})", not said and bool(told) and not told.startswith("REFUSED"))
    wrong = dict(words, methods=words["methods"].replace("standard error of 0.03", "standard error of 0.07"))
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "wrong", wrong)))
    told = _check_the_citations(tmp, study, out) if not said else ""
    check("0.57 recheck T2: the same digits at another scale are still a number the passages do not give",
          "numbers the fact sheet does not hold: 0.07" in said and not bracketed_in_passage(None, "0.3", "0.27(3)")
          and bracketed_in_passage(None, "0.03", "0.27(3)") and not bracketed_in_passage(0.36, 0.03, "0.27(3) 0.36(4)"))
    entries = [{"id": i, "authors": [f"{n}, A."], "year": y, "passages": []} for i, n, y in
               (("a2001", "Abel", 2001), ("b2002", "Baker", 2002), ("c2003", "Cole", 2003), ("d2004", "Dunn", 2004))]
    md = ("# A title\n\n## Discussion\n\nThe record is long, as a first study showed [@a2001]. @b2002 found a break near 1970. “No pause” is the "
          "reading of a third study [@c2003]. \"The trend holds,\" a fourth says [@d2004].\n")
    got = [(s.split()[0], ids) for _, s, ids in citing_sentences(md, set(), entries)]
    check(f"0.57 recheck T8: a sentence that begins with a citation mark or a quotation mark is a sentence of its own at the citation check ({got})",
          got == [("The", ["a2001"]), ("@b2002", ["b2002"]), ("“No", ["c2003"]), ("\"The", ["d2004"])])
    check("0.57 recheck T8: a full stop inside a sentence, before a small letter or a number, still ends nothing",
          sentences_of("The rate was 0.2 per decade, i.e. small. It held to 2020. 14 sites agree.") == ["The rate was 0.2 per decade, i.e. small.", "It held to 2020. 14 sites agree."])


ROUND_057 += (_selftest_057_recheck_citation_check,)


def _selftest_057_recheck_own_sentences(tmp: Path, check) -> None:
    """After the recheck, T7 and T3 (found in the demo paper's trial run): two sentences of the tool's own that said what was not so. The
    Supporting Information said that no criterion was changed after the first simulation ran, two lines under an earlier run that missed
    one; and Open Research called the notebook's result preregistered under a standing that is not public."""
    crit = {"rate": "interval coverage", "needed": "at least 0.9", "measured": "0.94"}
    before = {"measured": "0.86", "met": False, "date": {"in_words": "1 December 2026"}, "over": ["0", "0.05", "0.10"]}
    sim = {"criteria": [dict(crit, earlier=[before])], "criteria_fixed": {"in_words": "2 December 2026"}, "criteria_changed_after": False}
    facts = {"question": {"as_preregistered": "q"}, "results": {}, "method": {}, "simulation": sim}
    s2 = lambda f: " ".join(x for kind, block in supplement_lines(f)[1] if kind == "evidence" for x in block)  # noqa: E731
    again, once = s2(facts), s2(dict(facts, simulation=dict(sim, criteria=[crit])))
    check("0.57 recheck T7: where an earlier run of the simulations measured a criterion otherwise, the Supporting Information no longer says "
          f"that none was changed after: it says the simulations were run more than once and where the earlier run is given ({again[-260:]})",
          "which missed the criterion" in again and "none was changed after" not in again and "run more than once" in again
          and "The criteria were fixed on 2 December 2026, before the first simulation ran" in again
          and once.endswith("before the first simulation ran; none was changed after."))
    study, out = _paper_study(tmp, "STUDY-OWN"), tmp / "paper-drafts" / "STUDY-OWN"
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True))
    held = yaml.safe_load((out / FACTS_FILE).read_text()) if not said else {"open_research": {}, "method": {"preregistration": {}}}
    held["open_research"]["notebook"] = "notebooks/STUDY-OWN"
    code = next((x for x in open_research_lines(held, None) if x.startswith("The code of the analysis")), "") if not said else ""
    public = copy_of(held)
    public["method"]["preregistration"]["public"] = True
    code_public = next((x for x in open_research_lines(public, None) if x.startswith("The code of the analysis")), "") if not said else ""
    check("0.57 recheck T3: under a standing that is not public, Open Research says the notebook reproduces the result, not the preregistered "
          f"result; where the approval is public it keeps the word ({code[:120]})",
          held["method"]["preregistration"].get("public") is False and "with a notebook that reproduces the result," in code
          and "preregistered" not in code and "with a notebook that reproduces the preregistered result," in code_public)


ROUND_057 += (_selftest_057_recheck_own_sentences,)


def _selftest_057_recheck_flags(tmp: Path, check) -> None:
    """After the recheck, T5, T6 and L9 (found in the demo paper's trial run): two flags that could not be ended. The flag on a number
    that two values of a figure's data would both give fired on the study's own estimate, and stayed when the other value was written
    with one more digit; the flag on the record's words in the Supporting Information was raised by the tool's own line for a figure's
    simulations, named a word (seed) that has a paper's form, and told nobody what to do."""
    facts = {"figures": [{"id": "the-last-years", "values": [{"record.rates": [0.262, 0.2552, 0.11]}]}],
             "results": {"estimate": {"value": 0.262, "in_words": "0.26 per decade (95 percent interval -0.13 to 0.64)"}}}
    said = {"results": "The later months warmed faster by 0.26 per decade (Figure 1).", "abstract": "The excess was 0.26 per decade."}
    flags, bare = same_reading_flags(said, facts), same_reading_flags(said, {"figures": facts["figures"]})
    check(f"0.57 recheck T5: the study's own estimate at the result's digits is not flagged as a number two values of a figure would both give ({flags})",
          not flags and len(bare) == 1 and "0.262 and 0.2552" in bare[0])
    apart = {"results": "The window that ends a year earlier gives 0.255, against 0.26 for the whole record (Figure 1)."}
    check("0.57 recheck T5: once one of the two values is written with one more digit, a reader can tell them apart and the flag ends",
          not same_reading_flags(apart, {"figures": facts["figures"]}))
    check("0.57 recheck L9: a seed in a sentence of the plan is a random seed in a paper's words",
          common.in_paper_words("The seed is fixed at 7; a random seed of 7 was used, and seeds differ by case.")
          == "The random seed is fixed at 7; a random seed of 7 was used, and random seeds differ by case.")
    lines = s1_record_words({"question": {"as_preregistered": "Does the gain hold with the seed fixed, and in the sandbox?"}, "results": {}, "method": {},
                             "simulation": {"drawn_on_by_figures": [{"figure": 3, "variation": "how long", "settings": {"runs": 1000, "seed": 7}}]}})
    flag = s1_words_flag(lines)
    check("0.57 recheck T6: the flag on the record's words in the Supporting Information reads the plan's own sentences only, so the tool's line "
          f"for a figure's simulations, which gives their seed, raises none ({lines})", lines == ["the sandbox"] and not s1_words_flag([]))
    check("0.57 recheck L9: the flag says that the plan's sentences are the tool's text, that the writer has no words to change there, and that "
          "the scientist may put them in a paper's words in their own version or leave them",
          "sandbox" in flag and "nothing for the writer to change" in flag and "or leave them" in flag)


ROUND_057 += (_selftest_057_recheck_flags,)


def _selftest_057_recheck_t4(tmp: Path, check) -> None:
    """After the recheck, T4 (the referee's finding 13 on the path through the works file): a DOI given with capitals in the works the
    writer found is printed as it was given. The proposal lower-cased it before the library saw it, so the form given was lost."""
    global DOI_FETCH
    study, out = _writer_study(tmp)
    given = copy_of(FOUND_GOOD)
    given["works"][1]["doi"] = "10.5555/2025GL-Ruiz"
    said = _found(tmp, study, given)
    DOI_FETCH = _crossref_of({"10.5555/2025gl-ruiz": RUIZ_AT_CROSSREF})
    try:
        code = _confirm_found(study, works=2)
    finally:
        DOI_FETCH = _no_network
    held = {x["id"]: x for x in Library.of_study(study.d).entries()}.get("ruiz2025") or {}
    check("0.57 recheck T4: a DOI given with capitals in the works file is held in the form given and linked so, while the library still finds "
          f"the work by it in any case (ended: {code}; the proposal said: {said[:100]}; held: {held.get('doi')}, {held.get('doi_as_given')})",
          code == 0 and held.get("doi") == "10.5555/2025gl-ruiz" and held.get("doi_as_given") == "10.5555/2025GL-Ruiz"
          and link_of(held) == "https://doi.org/10.5555/2025GL-Ruiz")


ROUND_057 += (_selftest_057_recheck_t4,)


def _selftest_057_recheck_lows(tmp: Path, check) -> None:
    """After the recheck, the lows L2 to L8 and two small faults of the demo paper's trial run (T10, T11), each a line or two."""
    global DOI_FETCH
    os.environ["SCIENCE_FACTORY_HOME"] = str(tmp / "home")
    study = _fresh(tmp / "studies", "STUDY-LOWS")
    DOI_FETCH = _crossref_of({"10.5555/online-first": {"title": ["Toy trends"], "author": [{"family": "Lind", "given": "Mia"}], "issued": {"date-parts": [[2025]]}}})
    try:
        said = _refusal(library_add, _lib(study, "10.5555/online-first", role="context", title="Toy trends", authors="Lind, Mia", year=2024))
        both = _refusal(library_add, _lib(study, "10.5555/online-first", role="context", title="Toy trends", authors="Okafor, Ben", year=2024))
    finally:
        DOI_FETCH = _no_network
    check(f"0.57 recheck L2: the refusal for a DOI whose year differs by one reads \"the year differs\", and for two things \"differ\" ({said[-200:]})",
          ": the year differs. Check the DOI" in said and ": the first author and the year differ. Check the DOI" in both)
    tool_said = lambda t: bool(TOOL_TEXT.search(t))  # noqa: E731
    check("0.57 recheck L3: \"Nothing was recorded at the buoy between March and May\" is a sentence of a paper; the tool's own form, at the end "
          "of a text, is still a tool's message",
          not tool_said("Nothing was recorded at the buoy between March and May.") and not tool_said("Nothing was added to the record after 2016.")
          and tool_said("the draft holds versions of yours. Nothing was written") and tool_said("The works were refused. Nothing was added."))
    facts = {"results": {"estimate": {"units": "°C per decade"}}}
    units = unit_problems("simulation", "The cases add 0.11 C per decade, then 0.15 C per decade, to a record that warmed by 1.2 C.", facts)
    check(f"0.57 recheck L4: the unit refusal names every bare C of a slot in one message, and the sign to write, not the result's unit ({units})",
          len(units) == 1 and all(x in units[0] for x in ("0.11 C per", "0.15 C per", "1.2 C")) and units[0].endswith("with its degree sign, °C")
          and not unit_problems("simulation", "The cases add 0.11 °C per decade.", facts))
    named = {t: sorted(figure_numbers(t, 4)) for t in ("The record month (Figure 2) in January 2017 stands out.", "Figure 2 in January 2017 shows it.",
                                                        "Figure 2 from NASA (2026) data shows it.", "Figs 1a,b and 3 show both.",
                                                        "Figure 2 of Foster and Rahmstorf (2011) differs.", "Figure 2 in Ruiz, 2020 differs.")}
    check(f"0.57 recheck L5: a figure of this paper named before a month is this paper's, and panels a and b of Figure 1 are Figure 1; a figure of "
          f"another work, its year in parentheses or after a comma, is still not ({list(named.values())})",
          list(named.values()) == [[2], [2], [], [1, 3], [], []])
    check("0.57 recheck L6: an infinite value is given as a word, as a value that is no number is, and ends nothing",
          rounded(float("inf"), 2) == "inf" and rounded(float("-inf"), 2) == "-inf" and rounded(float("nan"), 2) == "NaN" and rounded(0.475, 2) == "0.48")
    skill = (FACTORY / "agents" / "writer" / "skills" / "draft-from-facts" / "SKILL.md").read_text()
    check("0.57 recheck L7: the drafting skill's model sentence gives its unit with the degree sign, as the tool asks of the writer",
          "0.44 °C per decade" in skill and not DEGREE_C.search(skill.split("The later months warm at")[1][:120]))
    check("0.57 recheck L8: a caption that says its value is shown without error bars, that uncertainties are not shown or that error bars are "
          "omitted says no interval is shown; one that says nothing of it does not",
          all(NO_INTERVAL_SAID.search(t) for t in ("Coverage is shown without error bars.", "Uncertainties are not shown for the coverage.",
                                                   "Error bars are omitted for the coverage.", "No interval is shown.", "It is drawn without its interval."))
          and not NO_INTERVAL_SAID.search("Coverage beside the gain an earlier study reported, with its uncertainty."))
    check("0.57 recheck T10: an article number that begins with more than two letters is read as the pages, not left in the journal's name",
          where_parts({"where": "Oxford Open Climate Change 3(1), kgad008"}) == {"journal": "Oxford Open Climate Change", "volume": "3", "number": "1", "pages": "kgad008"}
          and where_parts({"where": "Environ. Res. Lett. 6, 044022"}) == {"journal": "Environ. Res. Lett.", "volume": "6", "pages": "044022"}
          and where_parts({"where": "Some Data Centre"}) == {"journal": "Some Data Centre"})
    c = {"ai_agents": {"the analyst agent (selftest-model, as declared)": ["the analysis"]}, "people": {}}
    ai = statement_lines({"contributions": c, "figures": []}, "writer")[0]
    check(f"0.57 recheck T11: no sentence of the tool's Use of AI statement begins with a label and a colon, which is flagged in a paragraph the "
          f"scientist has made theirs ({ai[0][:90]})",
          ai[0].startswith("AI agents did much of this work. The analyst agent (selftest-model) worked on the analysis. The writer agent drafted")
          and not any(LABEL.match(s) for line in ai for s in SENTENCE_END.split(line)))


ROUND_057 += (_selftest_057_recheck_lows,)


def _selftest_057_recheck_t9(tmp: Path, check) -> None:
    """After the recheck, T9 (the demo paper's PDF): the table of the simulation's cases, nine columns with worded heads, was scaled to the
    line until its type was about 3 points. A table of more than six columns is set as several, each with the first column and an even
    share of the others, and a worded head is set on up to three lines, so that the columns stay narrow."""
    heads = ["case", "share of runs judged supported", "share of runs judged not supported", "interval coverage", "mean width of the interval",
             "bias", "share undecided", "runs", "mean estimate"]
    rows = [heads] + [[f"case {n}"] + [f"0.{n}{k}" for k in range(8)] for n in range(1, 4)]
    parts = table_parts(rows)
    t = "\n".join(tex_table(rows))
    check("0.57 recheck T9: a table of nine columns is set as two in the LaTeX, each with the case and four of the other columns in their order, "
          f"and a worded head is set on more than one line ({[len(p[0]) for p in parts]})",
          [p[0] for p in parts] == [heads[:5], [heads[0]] + heads[5:]] and [r[0] for r in parts[1]] == ["case", "case 1", "case 2", "case 3"]
          and parts[1][1] == ["case 1", "0.14", "0.15", "0.16", "0.17"] and t.count("\\begin{tabular}{lrrrr}") == 2
          and "\\parbox[b]{1.9cm}{\\raggedleft share of runs judged supported\\strut}" in t and " & bias & " in t)
    small = [["What", "Identifier or SHA-256 checksum"], ["the study", "STUDY-PD"], ["the analysis plan", "0" * 64]]
    one = "\n".join(tex_table(small))
    check("0.57 recheck T9: a table of six columns or fewer is one table, as before, and a table of two columns, such as the identifiers and "
          "checksums, keeps its heads on one line",
          table_parts(small) == [small] and len(table_parts([heads[:6]] + [r[:6] for r in rows[1:]])) == 1
          and one.count("\\begin{tabular}{lr}") == 1 and "What & Identifier or SHA-256 checksum \\\\ \\hline" in one and "parbox" not in one)


ROUND_057 += (_selftest_057_recheck_t9,)


# ---- factory version 0.57.1: the paper draft after its second referee ----------------------------------------------------------------
# A second referee, an agent in a fresh context, read the demo paper written with 0.57.0 (minor revision). These are the faults it found
# in the tool's own text and drawing, items T-a to T-k of the round: each check fails on the tools of 0.57.0.
def _selftest_0571_figures(tmp: Path, check) -> None:
    """T-a and T-b (the referee's finding 5). A label of the tool's drawing writes its numbers at the same digits (0.27, from 0.24 to
    0.30) and a negative one with the minus sign. A work's plus or minus may be drawn at a stated multiple, its label saying so; a panel
    that draws the study's interval beside a work's plus or minus with no multiple stated is flagged at the plan step; a value may be
    marked as a lower or an upper bound and is drawn as one."""
    check("0.57.1 T-a: the numbers one label writes side by side keep the same digits, so an interval's end of 0.3 beside 0.27 and 0.24 is 0.30; "
          f"a negative number carries the minus sign, not a hyphen ({together([0.27, 0.24, 0.3])}, {together([0.26, -0.13, 0.64])})",
          together([0.27, 0.24, 0.3]) == ["0.27", "0.24", "0.30"] and together([0.26, -0.13, 0.64]) == ["0.26", "\u22120.13", "0.64"]
          and together([30, 20, 40]) == ["30", "20", "40"] and together([0.065, 0.01, 0.1], first="0.065") == ["0.065", "0.01", "0.10"]
          and minus("-0.2") == "\u22120.2" and minus("0.2") == "0.2")
    check("0.57.1 T-a: the tool's drawing writes an interval's label and a category's by that rule, and a field written into a text with its "
          "minus sign", RENDERER.count("together([") == 2 and "minus(shown[i])" in RENDERER and "minus(half_up(" in RENDERER and "minus(num(" in RENDERER)
    entries = [{"id": "foster2011", "authors": ["Foster, Grant", "Rahmstorf, Stefan"], "year": 2011, "passages": [
        {"at": "Table 1", "sha256": "t1", "text": "NASA 0.27(3) 0.36(3) 2013/APR 2028."}]}]
    take = lambda **more: source_values(None, {}, [], {"work": "foster2011", "passage": "Table 1", "numbers": {"nasa": 0.27},  # noqa: E731
                                                        "plus_minus": {"nasa": 0.03}, **more}, entries, {"foster2011": {"t1"}})[2]
    twice, once = take(plus_minus_times=2), take()
    said = _refusal(lambda: take(plus_minus_times=5))
    check("0.57.1 T-b: a work's plus or minus may be drawn at a stated multiple (`plus_minus_times: 2` for two standard errors): the interval's "
          f"ends are the value plus and minus that multiple, the plus or minus stays as the passage gives it ({twice})",
          (twice.get("nasa_low"), twice.get("nasa_high"), twice.get("nasa_plus_minus")) == (0.21, 0.33, 0.03)
          and (once.get("nasa_low"), once.get("nasa_high")) == (0.24, 0.3) and "plus_minus_times" in said and "from 1 to 3" in said)
    study, out = _writer_study(tmp, place=False)
    library_passage(A(study=str(study.d), by="agent:analyst", id="klemes1986", at="p. 20", text="The gain reported there is 0.31 \u00b1 0.05 on the withheld record."))
    library_passage(A(study=str(study.d), by="agent:analyst", id="klemes1986", at="p. 21", text="The gain forecast for a longer record is at least 0.27."))
    library_passage(A(study=str(study.d), by="agent:analyst", id="klemes1986", at="p. 22", text="With a break allowed the gain is 0.36(3)."))
    (tmp / "roles-good.yaml").write_text(yaml.safe_dump(ROLES_GOOD))
    manuscript_place(study, A(by="agent:writer", file=str(tmp / "roles-good.yaml")))
    manuscript_place(study, A(by="agent:writer", confirm=True, told_by="Ada Scientist", in_words="Yes, those roles and readings are right."))
    plan = lambda fig2: {"figures": [FIGURE_PLAN_GOOD["figures"][0], fig2, FIGURE_PLAN_GOOD["figures"][2]]}  # noqa: E731

    def told(fig2) -> str:
        (tmp / "figure-plan.yaml").write_text(yaml.safe_dump(plan(fig2), sort_keys=False))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            said = _refusal(manuscript_figures, study, A(by="agent:writer", file=str(tmp / "figure-plan.yaml")))
        return f"REFUSED: {said}" if said else buf.getvalue()
    first = told(COMPARED)
    check("0.57.1 T-b: a panel that draws the study's interval beside a work's plus or minus, with no multiple stated, is flagged at the plan "
          f"step: two kinds of interval on one axis, and how to draw them on one footing ({first[-300:]})",
          not first.startswith("REFUSED") and "two kinds of interval on one axis" in first and "plus_minus_times" in first)
    doubled = copy_of(COMPARED)
    doubled["sources"][1]["plus_minus_times"] = 2
    unsaid = told(doubled)
    doubled["draw"]["panels"][0]["marks"][0]["items"][1]["label"] = "Klemes, the withheld record of that study, plus or minus two standard errors"
    as_said = told(doubled)
    check("0.57.1 T-b: an interval drawn at a multiple of the work's plus or minus is refused until its label says the multiple; then the plan "
          f"is recorded and the flag is gone ({unsaid[:160]})",
          unsaid.startswith("REFUSED") and "its label says so" in unsaid and "two standard errors" in unsaid
          and not as_said.startswith("REFUSED") and "two kinds of interval" not in as_said)
    bound = copy_of(doubled)
    bound["sources"].append({"work": "klemes1986", "passage": "p. 21", "numbers": {"forecast": 0.27},
                             "measures": "the gain forecast for a longer record of that study, a lower bound"})
    bound["draw"]["panels"][0]["marks"][0]["items"].append({"x": "forecast", "bound": "lower", "label": "Klemes, a forecast of at least this", "color": "grey"})
    wrong = copy_of(bound)
    wrong["draw"]["panels"][0]["marks"][0]["items"][2]["bound"] = "sideways"
    both = copy_of(bound)
    both["draw"]["panels"][0]["marks"][0]["items"][2].update(low="theirs_low", high="theirs_high")
    listed, bad, two = told(bound), told(wrong), told(both)
    drawn = _plan_figures(tmp, study, out, plan(bound))
    check("0.57.1 T-b: a value that is a bound is marked so on its item (`bound: lower` or `upper`), the list for the scientist says how it is "
          f"drawn, and the tool draws the plan; another word, or a bound with an interval, is refused ({listed[-200:]} | {drawn[:200]})",
          not listed.startswith("REFUSED") and "is drawn as a lower bound" in listed and "`bound` is `lower` or `upper`" in bad
          and "a bound or an interval, not both" in two and not drawn
          and "at least " in RENDERER and "at most " in RENDERER and "arrowprops" in RENDERER)
    zero = copy_of(doubled)  # 0.36 plus or minus two times 0.03: the low end is 0.3, which the label writes as 0.30 beside 0.36 and 0.42
    zero["sources"].append({"work": "klemes1986", "passage": "p. 22", "numbers": {"broken": 0.36}, "plus_minus": {"broken": 0.03}, "plus_minus_times": 2,
                            "measures": "the gain of that study with a break allowed, with one standard error"})
    zero["draw"]["panels"][0]["marks"][0]["items"].append({"x": "broken", "low": "broken_low", "high": "broken_high", "color": "grey",
                                                           "label": "Klemes, with a break, plus or minus two standard errors"})
    drawn = _plan_figures(tmp, study, out, plan(zero))
    data = {"broken": 0.36, "broken_low": 0.3, "broken_high": 0.42}
    check("0.57.1 T-a, as drawn (found in the demo paper's run): a label's trailing zero is no digit of its own, so 0.30 shown for an interval's "
          f"end of 0.3 is a number the figure's data holds and the figure is drawn; a number the data does not hold is still refused ({drawn[:160]})",
          not drawn and together([0.36, 0.3, 0.42]) == ["0.36", "0.30", "0.42"] and not figure_text_problems(["0.36, from 0.30 to 0.42"], [data])
          and figure_text_problems(["0.36, from 0.31 to 0.42", "0.300 and 0.40"], [data]) == ["0.31", "0.40"])


ROUND_0571 = (_selftest_0571_figures,)


def _selftest_0571_supplement(tmp: Path, check) -> None:
    """T-c, T-f, T-g, T-h and T-i (the referee's findings 1c and 7): the supplement the tool writes. The line on the criteria says which
    were fixed first, which went with a decision rule the plan no longer has and which it keeps; S1 writes periods in words and says it
    is a paraphrase; an analysis outside the plan is a sentence, the tables are numbered and captioned, and the columns of a dropped
    rule are left out; the title of the section on analyses outside the plan follows the standing; each commit says what it fetched."""
    crit = {"rate": "interval coverage", "needed": "at least 0.90", "measured": "0.92"}
    before = {"measured": "0.86", "met": False, "date": {"in_words": "2 December 2026"}}
    first = [{"rate": "interval coverage", "needed": "at least 0.90", "kept": True}, {"rate": "false-positive rate", "needed": "at most 0.05", "kept": False},
             {"rate": "false-negative rate", "needed": "at most 0.05", "kept": False}, {"rate": "power", "needed": "at least 0.80", "kept": False}]
    sim = {"criteria": [dict(crit, earlier=[before])], "criteria_fixed": {"in_words": "2 December 2026"}, "criteria_changed_after": False, "criteria_first": first,
           "became_an_estimate": {"first_plan": "a decision rule", "date": {"in_words": "2 December 2026"}, "then": "the plan was rewritten",
                                  "missed": [{"rate": "power", "measured": "0.02", "needed": "at least 0.80"}]}}
    facts = {"question": {"as_preregistered": "q"}, "results": {}, "method": {}, "simulation": sim}
    s2 = lambda f: [x for kind, block in supplement_lines(f)[1] if kind == "evidence" for x in block]  # noqa: E731
    line = next((x for x in s2(facts) if "fixed on" in x), "")
    check(f"0.57.1 T-c: the supplement's line on the criteria says which were fixed first, which went with the decision rule the plan dropped, "
          f"and which the plan keeps at its value; it does not say that nothing changed ({line})",
          line == ("Four criteria were fixed on 2 December 2026, before the first simulation ran: interval coverage at least 0.90, false-positive rate at "
                   "most 0.05, false-negative rate at most 0.05 and power at least 0.80. Three of them (false-positive rate, false-negative rate and "
                   "power) went with the decision rule of the first plan, which the plan as fixed does not have. The plan as fixed keeps interval "
                   "coverage at least 0.90, at the value first fixed; the simulations were run more than once, and what each run measured for it is "
                   "given above. The record does not name the cases over which each run measured it, so a change of the cases between the runs is "
                   "not shown here."))
    named = dict(sim, criteria=[dict(crit, over=["a", "b", "c", "d"], earlier=[dict(before, over=["a", "b", "c", "d", "e", "f"])])])
    lines = s2(dict(facts, simulation=named))
    same = s2(dict(facts, simulation=dict(sim, criteria=[crit], criteria_first=first[:1], became_an_estimate=None)))
    check("0.57.1 T-c: where the record names the cases, the line says where they are given and each run's are printed with what it measured; "
          "where no criterion was dropped and no run measured one otherwise, the line still says that none was changed",
          any("measured 0.92 over 4 cases (a, b, c, d)." in x and "measured over 6 cases (a, b, c, d, e, f), it was 0.86" in x for x in lines)
          and any("and over which cases, is given above." in x and "does not name" not in x for x in lines)
          and any(x == "The criteria were fixed on 2 December 2026, before the first simulation ran; none was changed after." for x in same))
    study = _paper_study(tmp, "STUDY-SUP")
    ev = copy_of(study.events())
    fixed = next(e for e in ev if e["kind"] == "criteria.fixed")
    item = next(iter(fixed["data"]["criteria"]["items"]))
    fixed["data"]["criteria"]["items"][item]["require"].append({"field": "power_to_refute_when_false", "op": ">=", "value": 0.8})
    held_first = (simulation_facts(study, study.plan(), ev, 2) or {}).get("criteria_first") or []
    check(f"0.57.1 T-c: the fact sheet holds every criterion as first fixed, and whether the plan as it stands keeps it ({held_first})",
          len(held_first) >= 2 and held_first[-1] == {"rate": "power", "needed": "at least 0.80", "kept": False} and all(c["kept"] for c in held_first[:-1]))
    worded = dict(facts, question={"as_preregistered": "q", "quantity": "The rate of the months from 1970-01 to 2009-12, fixed on 2026-12-02 (run 64b360f4-1970-01)."})
    s1 = supplement_lines(worded, "Section S5")[0]
    check(f"0.57.1 T-f: S1 writes a period in words and says that the plan is paraphrased and where its checksum is ({s1[-2:]})",
          "from January 1970 to December 2009, fixed on 2 December 2026 (run 64b360f4-1970-01)." in s1[1]
          and s1[-1] == "The plan is paraphrased here; its checksum is in Section S5." and not any("in a paper's terms" in x for x in s1))
    out = tmp / "paper-drafts" / "STUDY-SUP"
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True))
    held = yaml.safe_load((out / FACTS_FILE).read_text()) if not said else {}
    md = (out / "draft.md").read_text() if not said else ""
    last = re.search(r"### S(\d+)\. Identifiers and checksums", md)
    check("0.57.1 T-f: in the draft the sentence names the section of the identifiers by its number" + (f" (said: {said[:200]})" if said else ""),
          bool(last) and f"- The plan is paraphrased here; its checksum is in Section S{last.group(1)}." in md)
    labels = dict(facts, method={"limitations": ["One product, GISTEMP; GCAG is another product (HadCRUT5) in the release.", "The ARMA(1,1) factor is fixed."]})
    found = s1_unexplained(labels, "We analysed GISTEMP beside HadCRUT5 with an ARMA(1,1) model.")
    check(f"0.57.1 T-f: a label in capitals that the plan's sentences use and the paper's text never does is flagged for the scientist; once the "
          f"draft holds it elsewhere, as in a sentence of S1 they made their own, the flag ends ({found})",
          found == ["GCAG"] and "GCAG" in s1_labels_flag(found) and "or leave it" in s1_labels_flag(found) and not s1_labels_flag([])
          and not s1_unexplained(labels, "We analysed GISTEMP beside HadCRUT5 with an ARMA(1,1) model. GCAG is the package's name for HadCRUT5."))
    on = {"in_words": "4 December 2026"}
    drawn = [{"figure": 1, "variation": "the series behind the result", "date": on, "simulation": False},
             {"figure": 2, "variation": "each trend with its interval", "date": on, "simulation": False},
             {"figure": 3, "variation": "when the record could decide", "date": on, "simulation": True,
              "settings": {"runs": 1000, "seed": 20261202, "power": 0.8, "grid_step": 0.005, "warm_end_cases": 0}},
             {"figure": 4, "variation": "where the later window ends", "date": on, "simulation": False}]
    told = s2(dict(facts, simulation=dict(sim, drawn_on_by_figures=drawn)))
    check(f"0.57.1 T-g: what a figure draws on outside the plan is said in a sentence: no internal label quoted, no row of fields ({told[1:3]})",
          "Figures 1, 2 and 4 draw on analyses that were not part of the plan, as run in the notebook on 4 December 2026." in told
          and "Figure 3 draws on simulations that were not part of the plan, as run in the notebook on 4 December 2026 with 1000 simulated records, the "
              "random seed 20261202 and a search step of 0.005." in told and not any("\"" in x or "power 0.8" in x or "warm end" in x for x in told))
    tabled = dict(sim, items=["excess-rate"], runs_per_case=1000, output={"runs_per_case": "1000", "noise.phi": "0.89", "interval.level": "0.95",
                                                                          "excess-rate.coverage_when_true": "0.92"},
                  tables={"cases": {"no speed-up": {"excess_put_in": "0.00", "coverage": "0.92", "supported": "0.02", "refuted": "0.07", "half_width": "0.32"},
                                    "0.25": {"excess_put_in": "0.25", "coverage": "0.93", "supported": "0.30", "refuted": "0.00", "half_width": "0.32"}}})
    blocks = supplement_lines(dict(facts, simulation=tabled))[1]
    kinds = [k for k, _ in blocks]
    notes, tables = [x for k, x in blocks if k == "note"], [x for k, x in blocks if k == "table"]
    with_rule = [x for k, x in supplement_lines(dict(facts, results={"decision_rule": "r"}, simulation=tabled))[1] if k == "table"]
    check(f"0.57.1 T-g: the tables of the simulation study are numbered and captioned, a quantity is named in words without the plan's own name "
          f"for its estimate, and for an estimate the columns of a decision rule are left out ({notes} {tables[0][1:] if tables else ''})",
          kinds[-4:] == ["note", "table", "note", "table"] and notes[0].startswith("Table S1. ") and notes[1].startswith("Table S2. The cases of the simulation study, 1000 simulated records each")
          and [r[0] for r in tables[0][1:]] == ["simulated runs per case", "autoregressive coefficient (phi) of the noise", "level of the interval", "interval coverage"]
          and tables[1][0] == ["case", "true excess put in", "coverage of the interval", "half-width of the interval"]
          and "share of runs judged supported" in with_rule[1][0] and "share of runs ruled out" in with_rule[1][0])
    private = {"method": {"preregistration": {"public": False}}}
    check("0.57.1 T-h: the title of the section on analyses outside the plan follows the standing: not preregistered is a word for a study that was",
          sensitivity_title(private) == "Sensitivity analyses outside the plan" and sensitivity_title({"method": {"preregistration": {"public": True}}})
          == "Sensitivity analyses, not preregistered"
          and any(x.endswith(". Sensitivity analyses outside the plan") for k, x in draft_blocks(
              dict(held, genre=held.get("genre") or {"name": "a letter"}, sensitivity_not_preregistered=[{"label": "a window that ends earlier"}]), None, None) if k == "hs"))
    a, b = "b90e8a349acb508d382d40d1cfa393c723bd82ef", "d92a358d24d02f30a0e431a8ac48f1b129e76db9"
    fetched = fetched_at({"tests": {"held-out": {"fetch": ["python", "fetch.py", "--commit", a]}}, "dry_runs": [{"steps": [["python", "fetch.py", "--commit", b]]}]})
    rows = checksum_rows({"open_research": {"study": "S", "data": {"fetched_by_commit": [a, b], "fetched": fetched}}}) if fetched else []
    check(f"0.57.1 T-i: a row of the identifiers says what was fetched and at which commit of its source, not only fetched by the commit ({rows[1:]})",
          fetched == [{"commit": a, "what": "the later data"}, {"commit": b, "what": "the data of a trial run"}]
          and ["the commit of the source at which the later data were fetched", a] in rows
          and ["the commit of the source at which the data of a trial run were fetched", b] in rows and not any(r[0] == "fetched by the commit" for r in rows))
    check("0.57.1 T-e, T-j (in the draft): the request to confirm and complete the contributions is in the notes for the authors, not in the "
          "paper; the Abstract stands before the Plain Language Summary, after the Key Points",
          bool(md) and "Authors confirm and complete this list" not in md and "Confirm and complete the list of Author Contributions" in (out / NOTES_FILE).read_text()
          and [x for k, x in draft_blocks(held, {"plain_summary": "A plain summary of it."}, None) if k == "h"
               and x in ("Key Points", "Abstract", "Plain Language Summary")][-2:] == ["Abstract", "Plain Language Summary"])


def _selftest_0571_statement_and_references(tmp: Path, check) -> None:
    """T-d and T-k (the referee's findings 1b, 1d, 6 and 7): the Use of AI statement gives each role's work in a sentence, says both models
    where the record holds two declarations for a role, says that a review was not independent where the review itself says so, and gives
    the counts of works read as declared; a report or a book chapter is not set as a journal article, and a dataset cited by its page
    carries the date it was read."""
    c = {"ai_agents": {"the analyst agent (m1, as declared)": ["framing the question", "the exploratory analysis", "notes for the group's knowledge base"],
                       "the review agent (m1, as declared)": ["reviewing the analysis"],
                       "the curating agent (m1, as declared)": ["notes for the group's knowledge base"]},
         "people": {"Ada": ["approving the result"]}, "models_at_registration": {"analyst": "m2"}, "review_not_independent": True}
    ai, people = statement_lines({"contributions": c, "figures": []}, "writer")
    check(f"0.57.1 T-d: each role's work is a sentence; a role with two declared models gives both; a review that says of itself that it was not "
          f"independent is said so; no notes for the group's knowledge base ({ai[0]})",
          ai[0] == ("AI agents did much of this work. The analyst agent (m1) framed the question, made the exploratory analysis and recorded what "
                    "the study learned for later work. The review agent (m1) reviewed the analysis; that review was not made in a fresh context "
                    "and was not independent, as the review itself says. The curating agent (m1) recorded what the study learned for later work. "
                    "The models named here are those each step declared; the record of the plan's approval names m2 for the analyst agent. The "
                    "writer agent drafted the text the authors did not write.")
          and people == ["Ada worked on approving the result."])
    study = _paper_study(tmp, "STUDY-ST")
    (study.d / "verdicts").mkdir(exist_ok=True)
    (study.d / "verdicts" / "001-R.md").write_text("# Review\n\nBy agent:review. No fresh context could be started; it is not an independent review.\n")
    (study.d / "verdicts" / "002-R.md").write_text("# Review\n\nBy agent:review, in a fresh context, having done none of the work.\n")
    seen = lambda f: review_independence(study, [{"kind": "review.verdict", "data": {"file": f}}])  # noqa: E731
    asked = type("Asked", (), {"last": lambda self, kind: {"data": {"definition": {"models": {"analyst": {"model": "m2"}, "review": {"model": "m1"}}}}}})()
    check("0.57.1 T-d: the tool reads the first lines of each review the log names: one that says it was not made in a fresh context is not "
          "independent; of one that says nothing of the kind the tool knows nothing; the model the plan's approval names is held where it differs",
          seen("verdicts/001-R.md") == (True, ["verdicts/001-R.md"]) and seen("verdicts/002-R.md") == (None, ["verdicts/002-R.md"])
          and models_at_registration(asked, c["ai_agents"]) == {"analyst": "m2"})
    prov = {"counts": {}, "paragraphs": [{"section": "Results", "origin": "drafted from facts"}], "sentences": [], "checked": 0}
    read = ai_use_from(prov, "writer", None, None, "3 in full and 2 as an abstract, as declared when each work was added")  # since 0.58.0 the clause is read_in_words's
    out = tmp / "paper-drafts" / "STUDY-ST"
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True))
    held = yaml.safe_load((out / FACTS_FILE).read_text()) if not said else {"contributions": {}}
    held["contributions"].update(reviews=["verdicts/002-R.md"], review_not_independent=None, models_at_registration={"analyst": "m2"})
    notes = notes_for_the_authors(held) if not said else ""
    check("0.57.1 T-d: the counts of works read are given as declared when each work was added; where no review says whether it was independent, "
          "the notes for the authors ask them to read its first paragraph, and say that the record holds two declarations of a model"
          + (f" (said: {said[:200]})" if said else ""),
          "the agents read 3 in full and 2 as an abstract, as declared when each work was added." in read
          and "read the first paragraph of verdicts/002-R.md" in notes and "two declarations of a model for the analyst agent" in notes)
    ipcc = {"key": "ipcc2021", "authors": "IPCC", "authors_list": ["IPCC"], "year": 2021, "title": "Summary for Policymakers",
            "where": "Climate Change 2021: The Physical Science Basis. Contribution of Working Group I to the Sixth Assessment Report, Cambridge University Press, pp. 3-32",
            "link": "https://doi.org/10.1017/9781009157896.001"}
    article = dict(ipcc, key="nosek2018", where="Proceedings of the National Academy of Sciences 115(11), 2600-2606")
    check("0.57.1 T-k: a report or a chapter of a book (a publisher, pages marked pp.) is not set as a journal article; an article in a journal "
          "still is, the Proceedings of an academy included",
          bib_entry(ipcc).startswith("@misc{ipcc2021,") and "howpublished = {Climate Change 2021" in bib_entry(ipcc) and "journal =" not in bib_entry(ipcc)
          and bib_entry(article).startswith("@article{nosek2018,") and "journal = {Proceedings of the National Academy of Sciences}" in bib_entry(article))
    page = {"doi": None, "stable_id": "https://data.example.org/toy-record", "found": {"kind": "data"}, "origin": {"at": "2026-12-04T13:54:11Z"}}
    data = {"key": "toy2026", "authors": "Toy Record Team", "authors_list": ["Toy Record Team"], "year": 2026, "title": "The Toy record", "where": "Some Data Centre",
            "link": "https://data.example.org/toy-record", **accessed_of(page)}
    check(f"0.57.1 T-k: a dataset cited by its page carries the date the entry says the page was read, in the reference list and in the BibTeX "
          f"entry; a work with a DOI, or one that is no dataset, carries none ({reference_line(data)})",
          accessed_of(page) == {"accessed": {"date": "2026-12-04", "in_words": "4 December 2026"}} and not accessed_of(dict(page, doi="10.5555/x"))
          and not accessed_of(dict(page, found={"kind": "prior"}))
          and reference_line(data).endswith("Some Data Centre. Accessed 4 December 2026. <https://data.example.org/toy-record>")
          and "note = {Accessed 4 December 2026. \\url{https://data.example.org/toy-record}}" in bib_entry(data))


ROUND_0571 += (_selftest_0571_supplement, _selftest_0571_statement_and_references)


# ---- factory version 0.58.0: the standard paper skills --------------------------------------------------------------------------------
# What the paper rounds did by hand becomes three skills (read-the-works, the referee's two outside checks, answer-the-referee); the tool
# gains only what lets each step be recorded. Each check fails on the tools of 0.57.1 (a name that does not exist there, or another count).
def _selftest_058_library_read(tmp: Path, check) -> None:
    """A later reading of a work (the skill read-the-works): `sf.py library read` records how much was read and where, beside how the work
    was first found; how much of each work was read is then the most any reading declares, and the Use of AI statement says so."""
    study, out = _writer_study(tmp, place=False)
    lib = Library.of_study(study.d)
    before = read_of(lib.find("klemes1986"))
    said = [_refusal(library_read, A(study=str(study.d), by="agent:writer", id="klemes1986", read="skimmed", found_at="https://example.org/klemes")),
            _refusal(library_read, A(study=str(study.d), by="agent:writer", id="klemes1986", read="full text", found_at="from memory")),
            _refusal(library_read, A(study=str(study.d), by="agent:writer", id="nobody1999", read="full text", found_at="https://example.org/n")),
            _refusal(library_read, A(study=None, by="agent:writer", id="klemes1986", read="full text", found_at="https://example.org/klemes"))]
    check("0.58 library read: a reading names how much was read (one of the four), the address it was read at, a work the study's library holds, "
          f"and the study; otherwise nothing is recorded ({[s[:60] for s in said]})",
          "--read says how much" in said[0] and "never read from memory" in said[1] and "has no entry nobody1999" in said[2] and "--study" in said[3]
          and not Library.of_study(study.d).find("klemes1986").get("readings"))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        first = _refusal(library_read, A(study=str(study.d), by="agent:writer", id="klemes1986", read="abstract", found_at="https://example.org/klemes/abs"))
        second = _refusal(library_read, A(study=str(study.d), by="agent:writer", id="klemes1986", read="full text", found_at="https://example.org/klemes.pdf"))
    e = Library.of_study(study.d).find("klemes1986")
    check("0.58 library read: each reading is kept on the entry with who read it, the model and when, and how much of the work was read is the most "
          f"any reading declares; the first finding stays as it was (before {before}, now {read_of(e)})" + (f" (said: {first[:120]} {second[:120]})" if first or second else ""),
          not first and not second and [r["read"] for r in e["readings"]] == ["abstract", "full text"] and read_of(e) == "full text"
          and e["readings"][1]["at"] == "https://example.org/klemes.pdf" and e["readings"][1]["by"] == "agent:writer" and e["readings"][1].get("model")
          and e.get("found") == lib.find("klemes1986").get("found") and "now counts as full text" in buf.getvalue()
          and study.last("library.written") is not None and "a reading of klemes1986" in json.dumps(study.last("library.written")))
    lit = literature_read(Library.of_study(study.d).entries())
    plain = literature_read([dict(x, readings=[], found={**(x.get("found") or {}), "read": "abstract"}) for x in Library.of_study(study.d).entries()])
    prov = {"counts": {}, "paragraphs": [{"section": "Results", "origin": "drafted from facts"}], "sentences": [], "checked": 0}
    check(f"0.58 library read: the Use of AI statement's count of works read says the counts are as declared when each work was added or read again, "
          f"where a reading was recorded, and as before where none was ({read_in_words(lit)} | {read_in_words(plain)})",
          lit.get("read_again") == 1 and read_in_words(lit).endswith(", as declared when each work was added or read again")
          and read_in_words(plain).endswith(", as declared when each work was added") and "read_again" not in plain
          and f"the agents read {read_in_words(lit)}." in ai_use_from(prov, "writer", None, None, read_in_words(lit)))


REPORT_WITH_WORKS = ("# Referee's report\n\nMinor revision. I run on the same model as the writer: a fresh context, not a different mind.\n\n"
                     "### Table of works\n\n| Work | Carries a claim in | **Mark** | How |\n|---|---|---|---|\n"
                     "| Foster and Rahmstorf (2011) | Methods | confirmed | search and fetch; the quotation is not exact |\n"
                     "| Klemes (1986) | Methods | **exists but miscited** | fetch; one half missing |\n"
                     "| The toy record | Data | not checked | |\n\nCounts: 1, 1, 1.\n\n"
                     "```\n| Work | Mark |\n|---|---|\n| inside a code block | fine |\n```\n\n```flags\nnone\n```\n")


def _selftest_058_referee_works(tmp: Path, check) -> None:
    """The referee's table of works (the skill referee-a-paper-draft, outside check a): `sf.py referee` counts its marks into the manuscript
    log, refuses a mark it cannot read, and records a report without such a table as before."""
    study, out = _writer_study(tmp, place=False)
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "w", PAPER_WORDS_GOOD)))
    task, wrote = (out / TASK_FILE).read_text(), Manuscript(out).last("written")
    check("0.58 referee: the referee's task asks for the two outside checks (a table of works headed Mark, the numbers recomputed with code of "
          "the referee's own, the process checked against the logs), names the model the writer declared, and keeps the reading notes away",
          "a column headed Mark" in task and "code of your own" in task and "study log and this draft's manuscript log" in task
          and wrote and f"declared the model {wrote['model']}" in task and "reading-notes.md, the folder reading-notes/" in task  # 0.59.0: the typed notes too
          and "): judge the draft" in task)
    check("0.58 referee, after the trial (notes 1 and 4): the task says which factory version wrote it, for which study and draft, not to run "
          "its command from another repository or version, and that the study does not test the scientist's own claim",
          f"by the tools of factory version {factory_version()} for the study at {study.d} and the draft at {out}" in task
          and factory_version() not in (None, "None") and "do not run the command below" in task
          and "does not test a claim of the scientist's own work" in task)
    report = tmp / "report.md"
    report.write_text(REPORT_WITH_WORKS.replace("| not checked |", "| fine, I think |"))
    bad = _refusal(cmd_referee, study, A(by="agent:review", file=str(report)))
    check("0.58 referee: a row of the table of works whose mark is none of the five is refused, naming it, and nothing is recorded"
          + (f" (said: {said[:200]})" if said else ""),
          not said and "marked \"fine, i think\"" in bad and "could not verify" in bad and not (out / "referee-report.md").is_file()
          and Manuscript(out).last("refereed") is None)
    report.write_text(REPORT_WITH_WORKS)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ok = _refusal(cmd_referee, study, A(by="agent:review", file=str(report)))
    rec = Manuscript(out).last("refereed")
    check("0.58 referee: the marks of the table of works (the column headed Mark, outside code blocks) are counted into the manuscript log "
          "and said when the report is recorded" + (f" (said: {ok[:200]})" if ok else ""),
          not ok and rec and rec["data"].get("works") == {"confirmed": 1, "exists but miscited": 1, "could not verify": 0, "not found": 0, "not checked": 1}
          and "its table of works marks 3: 1 confirmed, 1 exists but miscited, 1 not checked" in buf.getvalue())
    partly = [works_table(REPORT_WITH_WORKS.replace("| confirmed | search", f"| {m} | search", 1)) for m in ("confirmed in part", "confirmed, quotation not exact",
                                                                                                    "Confirmed.", "**Could not verify**")]
    check("0.58 referee, after the trial (note 5): a mark is one of the five and nothing else, so a work confirmed in part is not counted as "
          "confirmed; the refusal says a caveat goes in another column and a claim read only in a preprint is could not verify",
          all(len(q) == 1 and "nothing else" in q[0] and "preprint" in q[0] and "could not verify, the claim named" in q[0] for _, q in partly[:2])
          and partly[2][1] == [] and partly[2][0]["confirmed"] == 1 and partly[3][1] == [] and partly[3][0]["could not verify"] == 1)
    report.write_text("# Referee's report\n\n| Work | Note |\n|---|---|\n| Klemes (1986) | fine |\n\n```flags\nnone\n```\n")
    ok = _refusal(cmd_referee, study, A(by="agent:review", file=str(report)))
    rec = Manuscript(out).last("refereed")
    check("0.58 referee: a report with no table headed Mark is recorded as before, with no count of works",
          not ok and rec["data"]["report"] == "referee-report-2.md" and "works" not in rec["data"] and works_table("no table here") == (None, []))


def _selftest_058_respond(tmp: Path, check) -> None:
    """The response to a referee (the skill answer-the-referee): `sf.py manuscript respond` records the response beside the draft by its
    checksum, with the report it answers; `paper-draft --check` flags a report with no response after it; nothing in a response is judged."""
    study, out = _writer_study(tmp, place=False)
    _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "w", PAPER_WORDS_GOOD)))
    none_yet = _refusal(manuscript_respond, study, A(by="agent:writer"))
    flags_before = check_paper_draft(study, out)
    (tmp / "report.md").write_text("# Referee's report\n\n1. Say what the interval is.\n\n```flags\nnone\n```\n")
    _refusal(cmd_referee, study, A(by="agent:review", file=str(tmp / "report.md")))
    flagged = check_paper_draft(study, out)
    no_file = _refusal(manuscript_respond, study, A(by="agent:writer"))
    (out / "response-to-referee.md").write_text("| No. | Finding | Answer | Where |\n|---|---|---|---|\n| 1 | What the interval is | partly | Results |\n")
    not_writer = _refusal(manuscript_respond, study, A(by="agent:review"))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ok = _refusal(manuscript_respond, study, A(by="agent:writer"))
    rec = Manuscript(out).last("responded")
    check("0.58 respond: the response beside the draft is recorded by its checksum with the report it answers and the draft as it stands, by the "
          "writer only; there is nothing to respond to before a report, and no response before its file is written"
          + (f" (said: {ok[:200]})" if ok else ""),
          "no referee's report" in none_yet and "there is no response at" in no_file and "writer" in not_writer and not ok and rec
          and rec["data"]["report"] == "referee-report.md" and rec["data"]["response"] == "response-to-referee.md"
          and rec["data"]["response_sha"] == sha_file(out / "response-to-referee.md") and rec["data"]["draft_sha"] == sha_file(out / "draft.md")
          and rec["data"]["report_sha"] == sha_file(out / "referee-report.md") and "judges none of it" in buf.getvalue())
    answered = check_paper_draft(study, out)
    (tmp / "report2.md").write_text("# Referee's report, second round\n\n```flags\nnone\n```\n")
    _refusal(cmd_referee, study, A(by="agent:review", file=str(tmp / "report2.md")))
    second = check_paper_draft(study, out)
    wrong = _refusal(manuscript_respond, study, A(by="agent:writer", report="referee-report-9.md"))
    (out / "response-to-referee-2.md").write_text("All taken.\n")
    ok2 = _refusal(manuscript_respond, study, A(by="agent:writer", report="referee-report-2.md"))
    check("0.58 respond: `paper-draft --check` flags a referee's report with no response recorded after it, never refuses for it, and ends the "
          "flag once the response is recorded; a second report has its own response file, and a report the log does not hold is named",
          "has no response" not in flags_before and "flag: the referee's report referee-report.md has no response recorded after it" in flagged
          and "has no response" not in answered and "referee-report-2.md has no response" in second and "referee-report.md has no response" not in second
          and "no referee's report referee-report-9.md" in wrong and not ok2 and "has no response" not in check_paper_draft(study, out)
          and Manuscript(out).last("responded")["data"]["response"] == "response-to-referee-2.md")


ROUND_058 = (_selftest_058_library_read, _selftest_058_referee_works, _selftest_058_respond)


def _selftest_058_exploration_found(tmp: Path, check) -> None:
    """After the trial referee's top finding: a draft gave a number of the plan's own as what prompted the study. The fact sheet carries what
    the exploratory study found, from its preliminary result's own file (its estimate with interval and analysis, and what it set beside it
    for each choice), and each call of the scientist's with what they were shown when they chose; the notes for the authors give both."""
    d = tmp / "studies" / "STUDY-X"
    ex = tmp / "explorations" / "EXPLORATION-9"
    d.mkdir(parents=True)
    ex.mkdir(parents=True)
    (ex / "preliminary-result.json").write_text(json.dumps({
        "estimate": {"value": 0.131, "low": -0.167, "high": 0.428, "level": 0.95, "units": "C per decade (change of the rate at 2010, one continuous line)",
                     "analysis": "A-003"},
        "choices_that_would_change_it": [{"choice": "CHOICE-002", "how": "two separate lines give 0.336, zero still inside (A-009)"}],
        "proposed_plan": {"quantity_estimated": "the rate of the later months alone minus the earlier rate"}}))
    (ex / "exploration-log.jsonl").write_text("\n".join(json.dumps(e) for e in [
        {"kind": "judgement.asked", "data": {"id": "CALL-002", "choices": ["CHOICE-002"], "question": "One continuous line, or two separate lines?",
                                             "why_it_decides": "One line gives 0.131 (A-003); two lines give 0.336 (A-009), interval -0.127 to 0.800."}},
        {"kind": "judgement.answered", "data": {"call": "CALL-002", "chose": "the continuous line", "in_words": "The continuous line: nothing jumps in 2010.",
                                                "told_by": "Ada Scientist"}}]) + "\n")
    fake = type("S", (), {"d": d})()
    ev = [{"kind": "study.started", "data": {"from_exploration": {"id": "EXPLORATION-9", "path_from_study": "../../explorations/EXPLORATION-9"}}}]
    plan = {"estimates": [{"role": "primary", "statement": "The excess rate of the later months over the earlier rate."}]}
    found, calls = exploration_found(fake, ev, plan), handoff_decisions(fake, ev)
    facts = {"question": {}, "results": {}, "method": {}, "exploration_found": found, "decisions_and_judgement_calls": calls}
    nums = fact_numbers(facts)
    intro = evidence_lists(facts)[0]
    check("0.58 after the trial: the fact sheet carries the exploratory study's estimate as its preliminary result recorded it (interval, units, "
          "analysis), what it set beside it, what it proposed to estimate and what the plan estimates, so that the writer may print each",
          found and found["estimate"] == {"value": 0.131, "low": -0.167, "high": 0.428, "level": 0.95, "units": "C per decade (change of the rate at 2010, one continuous line)",
                                         "analysis": "A-003"}
          and found["in_words"].startswith("0.131 (95 percent interval -0.167 to 0.428) C per decade") and found["beside_it"][0]["choice"] == "CHOICE-002"
          and found["the_plan_estimates"] == "The excess rate of the later months over the earlier rate." and "plan departs" in found["say"]
          and all(x in nums for x in ("0.131", "-0.167", "0.428", "0.336", "-0.127", "0.800"))
          and exploration_found(fake, [], plan) is None)
    check("0.58 after the trial: each call of the scientist's carries what they were shown when they chose, and the notes for the authors set "
          "the preliminary result, what it set beside it, the plan's estimate and each call before the Introduction is written",
          calls and calls[0]["what_they_were_shown"].startswith("One line gives 0.131") and calls[0]["call"] == "CALL-002"
          and any(x.startswith("What the exploratory study found, as its preliminary result recorded it: 0.131") and "The plan estimates: The excess rate" in x for x in intro)
          and any("CHOICE-002: two separate lines give 0.336" in x for x in intro)
          and any(x.startswith("Your call before the plan: One continuous line, or two separate lines? You were shown: One line gives 0.131") for x in intro))


ROUND_058 += (_selftest_058_exploration_found,)



def _selftest_058_skill_texts(tmp: Path, check) -> None:
    """After the trial of the referee skill and the first steps of answer-the-referee: what the trial's notes asked the texts to say."""
    ref = " ".join((FACTORY / "agents" / "review" / "skills" / "referee-a-paper-draft" / "SKILL.md").read_text().split())
    ans = " ".join((FACTORY / "agents" / "writer" / "skills" / "answer-the-referee" / "SKILL.md").read_text().split())
    check("0.58 after the trial: the referee's skill reads the exploratory study the study came from, separates what a paper says from what the "
          "draft infers, recomputes by the paper's method and by one defensible alternative, names the headline numbers, says a DOI is not a page, "
          "marks a claim read only in a preprint could not verify, says when no retraction service could be reached, quotes from the source text, "
          "and checks the task's version and place",
          all(x in ref for x in ("its preliminary result and the scientist's calls on the method", "Separate what the paper says from what the draft infers",
                                 "once by the method the paper states", "once by one defensible alternative", "every number in the Key Points and the Abstract",
                                 "a DOI is not a page", "read only in a preprint or another version", "that it was not asked", "Quote from the source",
                                 "do not run its command", "the same number or claim stated in three places")))
    check("0.58 after the trial: answer-the-referee answers a flag that repeats a finding with it, marks where each falls (yours, the "
          "scientist's, the tools'), quotes a passage the referee could not reach from the library's address, answers a fault of the tools as "
          "partly the tools', says which model revised the draft, marks a finding where the referee is mistaken not needed, places answers by "
          "section and paragraph, leaves the scientist's paragraphs to the scientist's own commit, dates a new analysis in Methods, cuts as it adds, "
          "checks each change is in the draft, and never records a report again under the referee's name",
          all(x in ans for x in ("a flag that repeats a finding is answered with it", "your words, the scientist's words, or the text the tools write",
                                 "saying it is the same copy the paper used", "\"partly: the tools'\"", "Say which model revised the draft",
                                 "**not needed** (the referee is mistaken", "by section and paragraph rather than page", "the scientist makes the change and commits it",
                                 "that the referee asked for it", "A revision that adds must also cut", "is in the draft word for word",
                                 "never record it again under the referee's name")))


ROUND_058 += (_selftest_058_skill_texts,)


def _selftest_058_text_layer(tmp: Path, check) -> None:
    """T16, found while the trial's writer checked the referee's finding 8: the PDF was set in bitmap fonts with no Unicode map, so its text
    layer lost the quotation marks and the fi and ff ligatures. The plain article class now loads Latin Modern and a Unicode map where they
    are installed; where pdflatex is, the compiled PDF's text holds the words and the marks as written."""
    blocks = [("stamp", "DRAFT"), ("title", "A paper to read aloud"), ("h1", "Results"),
              ("p", "We fitted two separately fitted lines, and the effect is difficult to find; the authors wrote that “the record is noisy”.")]
    facts = {"study": "STUDY-X", "stamp": "DRAFT", "citations": [], "venue": dict(common.VENUES["plain"], key="plain", class_installed=True)}
    tx = render_tex(blocks, facts)
    lines = tx.splitlines()
    check("0.58 T16: the plain article class loads a Unicode map (before fontenc), Latin Modern and pdfTeX's glyph names, each only where it is "
          "installed, so the draft compiles as before where it is not",
          "\\IfFileExists{cmap.sty}{\\usepackage{cmap}}{}" in lines and "\\IfFileExists{lmodern.sty}{\\usepackage{lmodern}}{}" in lines
          and lines.index("\\IfFileExists{cmap.sty}{\\usepackage{cmap}}{}") < lines.index("\\usepackage[T1]{fontenc}")
          < lines.index("\\IfFileExists{lmodern.sty}{\\usepackage{lmodern}}{}") and any(x.startswith("\\ifdefined\\pdfgentounicode") for x in lines))
    if not (shutil.which("pdflatex") and shutil.which("pdftotext") and shutil.which("pdffonts")):
        return  # compiled only where TeX and poppler are installed; the runners of checks.yml have none
    work = tmp / "text-layer"
    work.mkdir()
    (work / "draft.tex").write_text(tx)
    done = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "draft.tex"], cwd=work, capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=300)
    text = subprocess.run(["pdftotext", "-enc", "UTF-8", "draft.pdf", "-"], cwd=work, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60).stdout
    fonts = subprocess.run(["pdffonts", "draft.pdf"], cwd=work, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60).stdout
    flat = " ".join(text.replace("ﬁ", "fi").replace("ﬀ", "ff").replace("ﬃ", "ffi").split())
    check("0.58 T16, compiled: the PDF's text layer holds \"fitted\", \"separately fitted\", \"difficult\" and the quotation marks as written, "
          "and no font is a bitmap (Type 3)" + ("" if done.returncode == 0 else f" (exit {done.returncode})")
          + (f" (text: {flat[:160]}; fonts: {' '.join(fonts.split())[:200]})" if "separately fitted" not in flat else ""),
          done.returncode == 0 and "We fitted" in flat and "separately fitted" in flat and "difficult" in flat
          and "“the record is noisy”" in flat and "Type 3" not in fonts)


ROUND_058 += (_selftest_058_text_layer,)


def _selftest_058_t20_deleted_elsewhere(tmp: Path, check) -> None:
    """T20, found in a trial run of the revision after the trial referee: `paper-draft --words` withheld every Methods paragraph because the
    new one shared a sentence with a paragraph the scientist had deleted in another section, and said only a count. A deletion is now
    weighed in its own section; elsewhere the writer's paragraph is applied and a flag names it; each change not applied is named with its
    section, its first words and the reason."""
    study, out = _writer_study(tmp, git_repo=True)
    second = "The withheld values were drawn once, from the same generator as the earlier year, and never shown to the analysis."
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "t0", dict(PAPER_WORDS_GOOD, data=PAPER_WORDS_GOOD["data"] + "\n\n" + second))))
    _git_commit(tmp, "The Writer Agent")
    (out / "draft.md").write_text((out / "draft.md").read_text().replace("\n\n" + second, ""))
    _git_commit(tmp, "Ada Scientist")
    revised = ("We estimated the gain with a 95 percent interval, widened for autocorrelation as @foster2011 proposed, in the spirit of the "
               "split-sample test of [@klemes1986]. " + second)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        said = said or _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "t1", dict(PAPER_WORDS_GOOD, methods=revised))))
    md, w = (out / "draft.md").read_text(), last_written(out) or {}
    check("0.58 T20: the writer's revised Methods paragraph, which shares a sentence with a paragraph you deleted from Data, is applied, and a "
          "flag says so; Data does not get the paragraph back" + (f" (said: {said[:200]}; not applied: {w.get('not_applied')})" if said or w.get("not_applied") else ""),
          not said and "widened for autocorrelation as" in md and md.count("The withheld values were drawn once") == 1
          and any(u["section"].endswith("Methods") and "The withheld values" in u["text"] for u in md_units(md)) and not w.get("not_applied")
          and any(f.startswith("Methods: the writer's") and "you deleted from Data" in f for f in w.get("flags") or [])
          and "flag: Methods: the writer's" in buf.getvalue())
    back = dict(PAPER_WORDS_GOOD, methods=revised, data=PAPER_WORDS_GOOD["data"] + " " + second.replace("drawn once", "drawn one time"))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "t2", back)))
    na = (last_written(out) or {}).get("not_applied") or []
    check("0.58 T20: a change not applied is named with its section, its first words and the reason, in the manuscript log and in what the "
          "command prints, never only counted" + (f" (said: {said[:200]}; not applied: {na})" if said or not na else ""),
          not said and na and all(x.startswith("Data: the writer's") and "was not applied: it would put back what you deleted" in x for x in na)
          and "not applied: Data: the writer's" in buf.getvalue() and "each named below" in buf.getvalue() and "drawn one time" not in (out / "draft.md").read_text())


ROUND_058 += (_selftest_058_t20_deleted_elsewhere,)



def _selftest_058_t17_t18_t19(tmp: Path, check) -> None:
    """Three more from the trial run of the revision: T18, a number is matched with its sign (-0.07, an interval's low end, was flagged as
    reading like 0.07 and 0.065); T17, with a genre the Supporting Information's slots are not counted against the letter's words; T19,
    the Use of AI statement names each model the writer declared across the rounds."""
    facts = {"figures": [{"id": "when", "values": [{"record.years": [9, 50, 60, 70], "record.detectable": [0.475, 0.07, 0.065, -0.0738]}]}]}
    low = same_reading_flags({"results": "The lower end of the interval was -0.07 when the window ended in 2022 (Figure 1)."}, facts)
    still = same_reading_flags({"results": "The speed-up detected was still 0.07 with 60 years (Figure 1)."}, facts)
    check(f"0.58 T18: a number is matched with its sign, so -0.07 is no reading of 0.07 or 0.065, while 0.07 still is ({low} | {still})",
          low == [] and len(still) == 1 and "0.065" in still[0] and "-0.0738" not in still[0])
    words = {"data": "One two three four.", "methods": "Five six seven.", "results": "Eight nine (Figure 1).", "conclusions": "Ten.",
             "simulation": " ".join(["word"] * 400), "from_test_to_estimate": " ".join(["word"] * 50), "sensitivity": " ".join(["word"] * 300)}
    check(f"0.58 T17: with a genre the simulation study, how a test became an estimate and the sensitivity analyses are in the Supporting "
          f"Information and not counted against the letter's words; without one they are in the main text and counted "
          f"({body_words(words, {'key': 'trend-detection-letter'})}, {body_words(words)})",
          body_words(words, {"key": "trend-detection-letter"}) == 12 and body_words(words) == 762)
    study, out = _writer_study(tmp, place=False)
    study.model = "model-one-1"
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "w1", PAPER_WORDS_GOOD)))
    study.model = "model-two-2"
    said = said or _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "w2", PAPER_WORDS_GOOD)))
    by = (yaml.safe_load((out / FACTS_FILE).read_text()) or {}).get("drafted_by") or {}
    md = (out / "draft.md").read_text()
    check("0.58 T19: after the writer's model changed between rounds, the fact sheet holds each model it declared, in order, and the Use of AI "
          "statement names both" + (f" (said: {said[:200]}; {by})" if said or by.get("models") != ["model-one-1", "model-two-2"] else ""),
          not said and by.get("models") == ["model-one-1", "model-two-2"] and by.get("model") == "model-two-2"
          and "The writer agent (model-one-1, then model-two-2, as it declared from one round to the next) drafted the text" in " ".join(md.split()))


ROUND_058 += (_selftest_058_t17_t18_t19,)


def _selftest_058_t20_release(tmp: Path, check) -> None:
    """A regression of T20's fix, found by the paper agent's trial run: a Use of AI paragraph the scientist made by editing the tool's
    statement, released with their word (--rewrite-yours), was refused as putting back a deletion, because the tool's earlier statement it
    was made from stayed among the units deleted. On their word the writer's unit it replaced is no longer weighed as a deletion."""
    study, out = _writer_study(tmp, git_repo=True)
    words = dict(PAPER_WORDS_GOOD, methods=PLAN_WORDS_GOOD["methods"])
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "v1", words)))
    _git_commit(tmp, "The Writer Agent")
    md = (out / "draft.md").read_text()
    tools = next(u["text"] for u in md_units(md) if u["section"] == "Use of AI" and u["kind"] == "block")
    yours = tools.replace("AI agents did much of this work.", "AI agents did much of this work, and an AI agent stood in for the scientist.", 1)
    (out / "draft.md").write_text(md.replace(tools, yours, 1))
    _git_commit(tmp, "Ada Scientist")
    study.model = "model-two-2"  # the writer's model changes between rounds, so the tool's statement written again differs from the first (T19)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        said = said or _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "v2", words),
                                                          rewrite_yours=[" ".join(yours.split()[:12])], told_by="Ada Scientist",
                                                          in_words="Yes, write the statement again from the record."))
    md2, na = (out / "draft.md").read_text(), (last_written(out) or {}).get("not_applied") or []
    block = md2.split("## Use of AI")[1].split("## Author Contributions")[0] if "## Use of AI" in md2 else ""
    check("0.58 T20, release: a Use of AI paragraph the scientist made by editing the tool's statement, released on their word, gives way to the "
          "tool's statement written again, and nothing is reported as not applied" + (f" (said: {said[:200]}; not applied: {na})" if said or na else ""),
          not said and yours not in md2 and "AI agents did much of this work." in block and "model-two-2" in block and not na and "not applied:" not in buf.getvalue())
    study.model = "model-three-3"  # T22: one more draft after the release, its statement changed again
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        said3 = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "v3", words)))
    md3, na3 = (out / "draft.md").read_text(), (last_written(out) or {}).get("not_applied") or []
    block3 = md3.split("## Use of AI")[1].split("## Author Contributions")[0] if "## Use of AI" in md3 else ""
    check("0.58 T22: once a release has let the writer's statement back in, the deletion it answered no longer counts: the next draft's "
          "changed statement reaches the paragraph" + (f" (said: {said3[:200]}; not applied: {na3})" if said3 or na3 else ""),
          not said3 and "model-three-3" in block3 and not na3 and "not applied:" not in buf.getvalue()
          and (Manuscript(out).events()[-1]["data"].get("rewrote_yours") is None)
          and any((e["data"].get("rewrote_yours") or {}).get("cleared") for e in Manuscript(out).events() if e["kind"] == "written"))


ROUND_058 += (_selftest_058_t20_release,)


def _selftest_058_review_release(tmp: Path, check) -> None:
    """The review of 0.58.0, H1 and H2: a release (--rewrite-yours) puts back only the writer's unit of the same section that stood in the
    same place or that the released unit is a near copy of, and says what gave way; and it answers every earlier version of it the scientist
    deleted there, so a release after a writer's round with the statement changed writes the statement again."""
    study, out = _writer_study(tmp / "h1", git_repo=True)
    t1 = tmp / "h1"
    p1 = "The withheld values were drawn once, from the same generator as the earlier year, and never shown to the analysis."
    words = dict(PAPER_WORDS_GOOD, data=PAPER_WORDS_GOOD["data"] + "\n\n" + p1)
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(t1, "a0", words)))
    _git_commit(t1, "The Writer Agent")
    md = (out / "draft.md").read_text()
    meth = next(u for u in md_units(md) if u["section"].endswith("Methods") and u["kind"] != "heading")
    y = "We chose this design ourselves, after a long talk about what the earlier years can and cannot tell us about the later ones."
    (out / "draft.md").write_text(md.replace("\n\n" + p1, "").replace(meth["text"], meth["text"] + "\n\n" + y, 1))
    _git_commit(t1, "Ada Scientist")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        said = said or _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(t1, "a1", words),
                                                          rewrite_yours=[" ".join(y.split()[:10])], told_by="Ada Scientist",
                                                          in_words="Yes, you may rewrite my paragraph on the design."))
    md2, w = (out / "draft.md").read_text(), last_written(out) or {}
    _git_commit(t1, "The Writer Agent")
    said3 = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(t1, "a2", words)))
    check("0.58 review H1: a paragraph of yours written from scratch, released on your word, gives way and nothing is put in its place: a "
          "paragraph you deleted in another section does not come back, now or in the next draft, nothing is recorded as cleared, and the output "
          "says what gave way" + (f" (said: {said[:200]} | {said3[:200]}; {w.get('rewrote_yours')})" if said or said3 else ""),
          not said and not said3 and y not in md2 and p1 not in md2 and p1 not in (out / "draft.md").read_text()
          and (w.get("rewrote_yours") or {}).get("cleared") == []
          and "gave way; no paragraph of the writer's was put in its place" in buf.getvalue())
    study, out = _writer_study(tmp / "h2", git_repo=True)
    t2 = tmp / "h2"
    words = dict(PAPER_WORDS_GOOD, methods=PLAN_WORDS_GOOD["methods"])

    def edit_statement(addition):
        md = (out / "draft.md").read_text()
        s = next(u["text"] for u in md_units(md) if u["section"] == "Use of AI" and u["kind"] == "block")
        mine = s.replace("AI agents did much of this work.", f"AI agents did much of this work, {addition}.", 1)
        (out / "draft.md").write_text(md.replace(s, mine, 1))
        _git_commit(t2, "Ada Scientist")
        return mine

    def draft(name, model, release=None):
        study.model = model
        more = dict(rewrite_yours=[" ".join(release.split()[:12])], told_by="Ada Scientist", in_words="Yes, write the statement again from the record.") if release else {}
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            got = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(t2, name, words), **more))
        _git_commit(t2, "The Writer Agent")
        return got, buf.getvalue()
    said = [draft("b0", "model-one-1")[0]]
    y1 = edit_statement("and an AI agent stood in for the scientist")
    said.append(draft("b1", "model-two-2", release=y1)[0])
    y2 = edit_statement("and an AI agent stood in for the scientist throughout")
    said.append(draft("b2", "model-three-3")[0])
    got, printed = draft("b3", "model-four-4", release=y2)
    said.append(got)
    md4, na = (out / "draft.md").read_text(), (last_written(out) or {}).get("not_applied") or []
    block = md4.split("## Use of AI")[1].split("## Author Contributions")[0] if "## Use of AI" in md4 else ""
    check("0.58 review H2: two rounds of your edits to the statement, a writer's round between with the statement changed, then a release: the "
          "statement is written again with this round's model, nothing is reported as not applied, and the output says what gave way"
          + (f" (said: {[x[:120] for x in said if x]}; not applied: {na})" if any(said) or na else ""),
          not any(said) and y2 not in md4 and "model-four-4" in block and not na and "not applied:" not in printed
          and "gave way to the writer's" in printed)


ROUND_058 += (_selftest_058_review_release,)


def _selftest_058_review_m1(tmp: Path, check) -> None:
    """The review of 0.58.0, M1: a deleted unit keeps the section it was deleted from, so T20's rule holds after the writer stops writing it:
    a Methods paragraph holding a sentence of a Data paragraph you deleted two drafts back is applied and flagged, not withheld."""
    study, out = _writer_study(tmp, git_repo=True)
    p1 = "The withheld values were drawn once, from the same generator as the earlier year, and never shown to the analysis."

    def draft(tag, words):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            got = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, tag, words)))
        return got, buf.getvalue()
    said = [draft("c0", dict(PAPER_WORDS_GOOD, data=PAPER_WORDS_GOOD["data"] + "\n\n" + p1))[0]]
    _git_commit(tmp, "The Writer Agent")
    (out / "draft.md").write_text((out / "draft.md").read_text().replace("\n\n" + p1, ""))
    _git_commit(tmp, "Ada Scientist")
    said.append(draft("c1", PAPER_WORDS_GOOD)[0])  # the writer stops writing it
    _git_commit(tmp, "The Writer Agent")
    revised = ("We estimated the gain with a 95 percent interval, widened for autocorrelation as @foster2011 proposed, in the spirit of the "
               "split-sample test of [@klemes1986]. " + p1)
    got, printed = draft("c2", dict(PAPER_WORDS_GOOD, methods=revised))
    said.append(got)
    md, w = (out / "draft.md").read_text(), last_written(out) or {}
    check("0.58 review M1: a deleted unit keeps its section after the writer stops writing it, so the Methods paragraph holding one of its "
          "sentences is applied and flagged, and Data does not get it back" + (f" (said: {[x[:120] for x in said if x]}; not applied: {w.get('not_applied')})"
                                                                                 if any(said) or w.get("not_applied") else ""),
          not any(said) and "widened for autocorrelation as" in md and not w.get("not_applied")
          and any("holds words you deleted from Data" in f for f in w.get("flags") or []))


ROUND_058 += (_selftest_058_review_m1,)


def _selftest_058_review_m2(tmp: Path, check) -> None:
    """The review of 0.58.0, M2: the held-out guard stands in the skill that sends a role to the web first, and covers searching too."""
    known = " ".join((FACTORY / "skills" / "read-what-is-known" / "SKILL.md").read_text().split())
    review = " ".join((FACTORY / "agents" / "review" / "skills" / "review-work" / "SKILL.md").read_text().split())
    role = " ".join((FACTORY / "agents" / "review" / "agent.md").read_text().split())
    check("0.58 review M2: read-what-is-known says, before the unblinding, to search for and open nothing that reports the held-out period "
          "itself; review-work and the review role's file say never search for or fetch such a page",
          "Before the unblinding, search for and open nothing that reports the held-out period itself" in known
          and "never search for or fetch a page that shows values of the held-out data" in review
          and "never search for or fetch a page that shows values of the held-out data" in role)


ROUND_058 += (_selftest_058_review_m2,)


def _selftest_058_review_m3(tmp: Path, check) -> None:
    """The review of 0.58.0, M3: where the counts of works read rest on an agent's declaration, the Use of AI statement says the pages were
    read through a web fetch tool that may hand each page to another model; a count resting only on people's declarations says nothing more."""
    agent = [{"id": "a2020", "origin": {"by": "agent:writer"}, "found": {"read": "full text"}, "retraction": {}},
             {"id": "b2021", "origin": {"by": "human:throwaway-placeholder"}, "found": {"read": "abstract"}, "retraction": {},
              "readings": [{"read": "full text", "by": "agent:writer", "at": "https://example.org/b"}]}]
    person = [{"id": "c2022", "origin": {"by": "human:throwaway-placeholder"}, "found": {"read": "full text"}, "retraction": {}}]
    said, plain = read_in_words(literature_read(agent)), read_in_words(literature_read(person))
    check(f"0.58 review M3: the statement says the agents' pages were read through a fetch tool that may hand them to another model, and says "
          f"nothing of the kind for works only people declared ({said} | {plain})",
          said == "2 in full through a web fetch tool that may hand each page to another model to read, as declared when each work was added or read again"
          and plain == "1 in full, as declared when each work was added")


ROUND_058 += (_selftest_058_review_m3,)



def _selftest_058_review_lows(tmp: Path, check) -> None:
    """The review of 0.58.0, the lows: L4, the exploratory study's numbers pass the prose check where the draft tells what prompted the study,
    not in the Results, the Abstract, the Key Points or the plain summary; L1 to L3, the texts."""
    facts = {"venue": dict(common.VENUES["plain"], key="plain"), "citations": [], "figures": [], "question": {}, "method": {},
             "results": {"estimate": {"value": "0.26", "low": "-0.13", "high": "0.64"}}, "simulation": {"rates": {"coverage": "0.9"}},
             "exploration_found": {"estimate": {"value": 0.131, "low": -0.167, "high": 0.428}, "in_words": "0.131 (95 percent interval -0.167 to 0.428)"},
             "decisions_and_judgement_calls": [{"kind": "a judgement call", "what_they_were_shown": "two separate lines give 0.336 (A-009)"}]}
    told = "The exploratory study found a speed-up of 0.131, and 0.336 with two separate lines."
    in_methods = [q for q in paper_words_problems({"methods": told}, facts, []) if "0.131" in q or "0.336" in q]
    in_results = [q for q in paper_words_problems({"results": told + " (Figure 1)"}, facts, []) if "0.131" in q or "0.336" in q]
    in_key = [q for q in paper_words_problems({"key_points": [told]}, facts, []) if "0.131" in q or "0.336" in q]
    check(f"0.58 review L4: the exploration's numbers pass in Methods and are refused in the Results and the Key Points ({in_results[:1]})",
          not in_methods and in_results and in_key)
    rtw = " ".join((FACTORY / "agents" / "writer" / "skills" / "read-the-works" / "SKILL.md").read_text().split())
    atr = " ".join((FACTORY / "agents" / "writer" / "skills" / "answer-the-referee" / "SKILL.md").read_text().split())
    words_md = " ".join((REPO / "docs" / "WORDS.md").read_text().split())
    writer = " ".join((FACTORY / "agents" / "writer" / "agent.md").read_text().split())
    check("0.58 review L1 to L3: read-the-works says a smaller reading does not lower the count and the scientist is told; answer-the-referee "
          "says a report recorded elsewhere comes in by git and the log is checked after; WORDS.md and the writer's file give the fourth status",
          "does not lower how much the work counts as read" in rtw and "a merge or a cherry-pick of its commit" in atr
          and "`manuscript check-log` passes after" in atr.replace("`uv run tools/sf.py manuscript check-log", "`manuscript check-log")
          and "or not needed (the referee mistaken)" in words_md and "or not needed (the referee mistaken)" in writer)


ROUND_058 += (_selftest_058_review_lows,)


# ---- factory version 0.59.0: the literature read one work at a time, by a routine ---------------------------------------------------------
# A routine is data the tool holds a run of: one reader for each work, a join, the scientist's word. Each check fails on the tools of
# 0.58.0 (a name that does not exist there, or another count).
ROUTINE_SHIPPED = FACTORY / "routines" / "read-the-works.yaml"


def _routine_factory(tmp: Path, change=None) -> Path:
    """A copy of this factory whose routine read-the-works `change` alters (the mapping as read), for a check of what is refused or bounded."""
    f = tmp / f"factory-{len(list(tmp.glob('factory-*')))}"
    shutil.copytree(FACTORY, f)
    spec = yaml.safe_load((f / "routines" / "read-the-works.yaml").read_text())
    if change:
        change(spec)
    (f / "routines" / "read-the-works.yaml").write_text(yaml.safe_dump(spec, sort_keys=False))
    return f


OKAFOR_TEXT = ("Introduction.\nThe gain of the second sensor was 1.03 against the refer-\nence, with degraded readings removed. With every reading kept the gain "
               "was 0.97, and the two do not differ by more than their intervals.\nSection 2. The interval is one standard error, 0.04.\n")


def _routine_study(tmp: Path, git_repo: bool = False) -> tuple:
    """The paper study with three works to read: foster2011 (method) and klemes1986 (context), which your library keeps no text of, and
    okafor2019 (comparison), whose full text your library keeps."""
    study, out = _writer_study(tmp, git_repo=git_repo, place=False)
    if git_repo:  # your library keeps full texts, so it stands outside the repository (`tmp` is then a folder of the test's own)
        os.environ["SCIENCE_FACTORY_HOME"] = str(tmp.parent / "home")
    (tmp.parent / "okafor-2019.txt" if git_repo else tmp / "okafor-2019.txt").write_text(OKAFOR_TEXT)
    library_add(_lib(None, str(tmp.parent / "okafor-2019.txt" if git_repo else tmp / "okafor-2019.txt"), doi="10.5555/gain-2019",
                     title="The gain of a second sensor against a reference", authors="Okafor, Ana; Brandt, Lee", year=2019, no_lookup=True))
    library_add(_lib(study, "10.5555/gain-2019", role="comparison", no_lookup=True, passage_at=["section 1"],
                     passage=["The gain of the second sensor was 1.03 against the reference"]))
    return study, out


def _note(wid: str, **over) -> dict:
    """A reading note that meets its contract, read through a fetch tool; `over` replaces parts of it (evidence=... replaces the header)."""
    n = {"work": wid, "reference": "Foster, G., and Rahmstorf, S. (2011). Global temperature evolution 1979 to 2010. Environmental Research Letters, 6, 044022.",
         "concludes": "The residuals of the temperature records are described better by an ARMA(1,1) model than by AR(1), so that a trend needs a wider "
                      "interval than AR(1) gives it.",
         "second_half": "none", "numbers": [],
         "quotations": [{"text": "the residuals are better approximated by an ARMA(1,1) model than by AR(1)", "at": "section 2"}],
         "use": {"may": "cite it for the ARMA(1,1) widening of a trend's interval", "may_not": "cite it for a rate of warming after 2010"},
         "evidence": {"held": "a fetch tool", "address": "https://example.org/fr2011", "read": "full text",
                      "searched": [{"for": "which noise model the residuals follow", "how": "asked the fetch tool which model the paper fits to the residuals"}],
                      "seen": ["section 2, the paragraph on the residuals"]}}
    n.update(over)
    return n


OKAFOR_NOTE = {"reference": "Okafor, A., and Brandt, L. (2019). The gain of a second sensor against a reference.",
               "concludes": "The second sensor read 1.03 times the reference once degraded readings were removed, and the authors give one standard error for it.",
               "second_half": "With every reading kept the gain was 0.97, and the two values do not differ by more than their intervals.",
               "numbers": [{"value": 1.03, "of": "the gain of the second sensor against the reference", "series": "the paired readings, degraded ones removed",
                            "adjusted": "adjusted", "years": "not said in the text", "plus_minus": "one standard error, 0.04", "at": "Introduction"}],
               "quotations": [{"text": "The gain of the second sensor was 1.03 against the reference, with degraded readings removed.", "at": "Introduction"}],
               "use": {"may": "set 1.03 beside our gain, said as the value with degraded readings removed", "may_not": "give 1.03 without the 0.97 of all readings"},
               "evidence": {"held": "your library", "read": "full text",
                            "searched": [{"for": "gain", "how": "grep -n -i gain on the text file"}, {"for": "standard error", "how": "grep -n 'standard error'"}],
                            "seen": ["Introduction, both sentences", "Section 2"]}}


def _write_note(tmp: Path, name: str, note: dict) -> str:
    f = tmp / f"{name}.yaml"
    f.write_text(yaml.safe_dump(note, sort_keys=False, allow_unicode=True))
    return str(f)


def _stage(study: Study) -> tuple:
    """Where a study stands, as the record alone says it: the stages done, the stage it is in and how its two acts stand."""
    st = stage_of(study, FACTORY)
    return st["done"], st["stage"], json.dumps(st["acts"], sort_keys=True, default=str)


def _routine(study: Study, what: str, **k) -> str:
    """One routine command on read-the-works; the words of its refusal, or nothing."""
    fn = {"start": routine_start, "next": routine_next, "done": routine_done, "status": routine_status}[what]
    return _refusal(fn, study, A(name="read-the-works", **{"by": "agent:coordinating", **k}))


def _selftest_059_routine_form(tmp: Path, check) -> None:
    """A routine's file is refused when it is read for anything a routine is not: a guard, a loop, a vote, a deeper level; a list or a
    contract the tool does not know; a person's step that is not the last; a failure that does not wait for the person; a role or a skill
    that is not this factory's. The validator refuses the same file, and names an added routine with its bounds."""
    def bad(change) -> str:
        return _refusal(load_routine, _routine_factory(tmp, change), "read-the-works")
    shipped = load_routine(FACTORY, "read-the-works")
    said = {
        "guard": bad(lambda r: r["steps"][1].update({"when": "read.verdict == approved"})),
        "loop": bad(lambda r: r["steps"][0].update({"until": "accepted", "max_rounds": 3})),
        "vote": bad(lambda r: r["steps"][0].update({"votes": 3})),
        "deep": bad(lambda r: r["steps"][1].update({"steps": [{"id": "inner", "role": "writer", "skill": "read-the-works", "returns": "reading-note"}]})),
        "two": bad(lambda r: r["steps"][1].update({"for_each": "works-that-carry-a-claim"})),
        "list": bad(lambda r: r["steps"][0].update({"for_each": "every-page-of-the-web"})),
        "contract": bad(lambda r: r["steps"][0].update({"returns": "whatever-comes"})),
        "person": bad(lambda r: r["steps"].insert(0, r["steps"].pop())),
        "records": bad(lambda r: r["steps"][2].update({"role": "writer"})),
        "failure": bad(lambda r: r["bounds"].update({"on_failure": "go-on"})),
        "bounds": bad(lambda r: r["bounds"].update({"at_once": 0, "budget": "2h"})),
        "role": bad(lambda r: r["steps"][0].update({"role": "librarian"})),
        "skill": bad(lambda r: r["steps"][0].update({"skill": "review-work"})),
        "none": _refusal(load_routine, FACTORY, "referee-the-draft"),
    }
    check(f"0.59 routine: the shipped routine read-the-works loads (one step for each work, a join, the scientist's word; bounds {shipped['bounds']}), and a "
          "routine the factory does not have is refused with the ones it has",
          [("for_each" in s, "person" in s) for s in shipped["steps"]] == [(True, False), (False, False), (False, True)]
          and shipped["bounds"] == {"items": 60, "at_once": 6, "on_failure": "wait-for-the-person"} and len(shipped["steps"][0]["asks"]) == 6
          and "has no routine `referee-the-draft`" in said["none"] and "read-the-works" in said["none"])
    check("0.59 routine: a guard, a loop, a vote and a deeper level are each refused when the file is read, by name and with the reason "
          f"({[said[k][:90] for k in ('guard', 'loop', 'vote', 'deep')]})",
          "`when`: a routine has no guards" in said["guard"] and "`until`: a routine has no loops" in said["loop"] and "`max_rounds`" in said["loop"]
          and "`votes`: a routine takes no votes" in said["vote"] and "`steps`: a routine is one level deep" in said["deep"]
          and "each run once for each item of a list, and a routine has one such step" in said["two"])
    check("0.59 routine: a list the tool does not draw, a contract it does not check, a person's step that is not the last or that names a role, a "
          "failure that does not wait for the person and a bound that is no bound are refused"
          f" ({[said[k][:80] for k in ('list', 'contract', 'person', 'records', 'failure', 'bounds')]})",
          "is no list the tool draws" in said["list"] and "is no contract the tool checks" in said["contract"]
          and "a person's step is the last step" in said["person"] and "never by the routine" in said["records"]
          and "`on_failure` is wait-for-the-person" in said["failure"] and "`at_once` is a whole number, one or more" in said["bounds"]
          and "the key `budget` is not one a routine has" in said["bounds"])
    check(f"0.59 routine: a role that is no agent of the factory, and a skill its role may not call, are refused ({said['role'][:90]} | {said['skill'][:90]})",
          "names the role `librarian`, which is not an agent of this factory" in said["role"]
          and "names the skill `review-work`, which the role `writer` may not call" in said["skill"])
    cf = definition_tool()
    ok = cf.validate(FACTORY, REPO)
    broken = cf.validate(_routine_factory(tmp, lambda r: r["steps"][0].update({"when": "ready", "skill": "review-work"})), REPO)[0]
    elsewhere = _routine_factory(tmp)
    (elsewhere / "routines" / "sub").mkdir()
    (elsewhere / "routines" / "sub" / "x.yaml").write_text("description: x\n")
    summary = cf.summary(_routine_factory(tmp, lambda r: r["bounds"].update({"items": 10})), _routine_factory(tmp, lambda r: r["bounds"].update({"items": 200})))
    gone = _routine_factory(tmp)
    (gone / "routines" / "read-the-works.yaml").unlink()
    added = cf.summary(gone, _routine_factory(tmp))
    check("0.59 routine: the validator holds a routine's file to the same form and to the factory's roles and skills, refuses a file under "
          "routines/ at any other place, and its summary names an added routine and a change of its bounds"
          f" ({[q[:80] for q in broken if 'routines/' in q]})",
          ok == ([], []) and any(q.startswith("form: routines/read-the-works.yaml") and "a routine has no guards" in q for q in broken)
          and any(q.startswith("references: routines/read-the-works.yaml") and "may not call" in q for q in broken)
          and any("routines/sub/x.yaml is at no place" in q for q in cf.validate(elsewhere, REPO)[0])
          and any("TAKE NOTE: the routine `read-the-works`: its bounds were" in q and "200" in q for q in summary)
          and any("TAKE NOTE: the routine `read-the-works` is added: one run of it may start up to 60 items, 6 at once" in q for q in added))


def _selftest_059_run(tmp: Path, check) -> None:
    """A run of the routine: start says how many readers it may start and refuses more than the bound, fewer than two, and a second start
    of a live run; next hands out no more than the bound at once, each with its brief; a restart in the middle loses nothing."""
    study, out = _routine_study(tmp)
    two_at_once = _routine_factory(tmp, lambda r: r["bounds"].update({"at_once": 2}))
    two_items = _routine_factory(tmp, lambda r: r["bounds"].update({"items": 2}))
    stage_before = _stage(study)
    log_before = [e["kind"] for e in study.events()]
    said = [_routine(study, "start", factory=str(two_items)), _routine(study, "start", factory=str(two_at_once), works=["foster2011"]),
            _routine(study, "start", factory=str(two_at_once), works=["foster2011,nobody1999"]), _routine(study, "next"), _routine(study, "done", step="read", item="foster2011", file="x")]
    check("0.59 run: a start that would pass the routine's bound on items, that reads fewer than two works or names a work the library lacks is "
          f"refused, and so are next and done before any start; nothing is left behind ({[s[:70] for s in said]})",
          "would start 3 readers, and the routine read-the-works allows 2" in said[0] and "reads two works or more" in said[1]
          and "nobody1999 is not a work of the study's library" in said[2] and "no run of read-the-works has been started" in said[3]
          and "no run of read-the-works has been started" in said[4] and not out.exists())
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        started = _routine(study, "start", factory=str(two_at_once))
    j = Journal(out, "read-the-works")
    first = j.events()[0] if j.log.is_file() else {"data": {}}
    check("0.59 run: start says how many readers the run may start and how many at once, and writes the first line of the run's journal beside "
          f"the draft, the routine and its bounds in it ({buf.getvalue()[:160]})" + (f" (said: {started[:200]})" if started else ""),
          not started and "It may start 3 reader(s), one for each of foster2011, klemes1986, okafor2019; at most 2 at once" in buf.getvalue()
          and j.log == out / "routine-read-the-works.jsonl" and first.get("kind") == "run.started" and first["data"]["items"] == ["foster2011", "klemes1986", "okafor2019"]
          and first["data"]["routine"]["bounds"]["at_once"] == 2 and first["data"]["run"] == 1)
    again = _routine(study, "start", factory=str(two_at_once))
    check(f"0.59 run: a second start of a live run is refused, and says where the run stands ({again[:140]})",
          "a run of read-the-works is live on STUDY-PD (run 1" in again and len(j.events()) == 1)
    unasked = _routine(study, "done", by="agent:writer", step="read", item="foster2011", file=_write_note(tmp, "n-f", _note("foster2011")))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        _routine(study, "next", json=True)
    handed = json.loads(buf.getvalue())
    more = io.StringIO()
    with contextlib.redirect_stdout(more):
        _routine(study, "next")
    brief = Path(handed["hand_out"][0]["brief"]).read_text() if handed["hand_out"] else ""
    check("0.59 run: next hands out no more than the bound at once (two of three), a second next hands out nothing while they are out, and an "
          f"output for an item that was not handed out is refused ({unasked[:90]} | {more.getvalue()[:110]})",
          [x["item"] for x in handed["hand_out"]] == ["foster2011", "klemes1986"] and "Nothing may start now" in more.getvalue()
          and "2 at once is the bound" in more.getvalue() and "foster2011 was not handed out" in unasked
          and [e["kind"] for e in j.events()] == ["run.started", "item.handed-out", "item.handed-out"])
    check("0.59 run: a reader's brief holds the work's library entry, what the paper may rest on it, the routine's pointed questions, where the "
          "note goes, the form of the note and the exact command to end with",
          "Its id: foster2011" in brief and "A passage the library holds, at section 2" in brief and "The analysis plan says of it" in brief
          and "what was removed?" in brief and f"Write it to {out / 'routine-read-the-works' / 'foster2011.note.yaml'}" in brief and "evidence:" in brief
          and f"routine done read-the-works --study {study.d} --step read --item foster2011 --file {out / 'routine-read-the-works' / 'foster2011.note.yaml'} --by agent:writer" in brief
          and "Do not write to the library yourself" in brief and "Your library keeps no text of it" in brief and "with no --study" in brief)
    ok = _routine(study, "done", by="agent:writer", step="read", item="foster2011", file=_write_note(tmp, "n-f", _note("foster2011")))
    # a restart: nothing is kept in memory, so a new command reads the journal and finds the run as it stood
    st = run_state(Journal(out, "read-the-works"), Manuscript(out))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        _routine(study, "next", json=True)
    after = json.loads(buf.getvalue())
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        _routine(study, "next", json=True, resume=["klemes1986"])
    resumed = json.loads(buf.getvalue())
    st2 = run_state(Journal(out, "read-the-works"), Manuscript(out))
    check("0.59 run: after a restart in the middle the journal gives the run as it stood (one note accepted, one reader out, one waiting); next "
          "hands out the one more the bound allows, and with --resume naming it the reader that returned nothing is handed out again; nothing accepted is lost"
          + (f" (said: {ok[:200]})" if ok else ""),
          not ok and {i: x["status"] for i, x in st["items"].items()} == {"foster2011": "accepted", "klemes1986": "out", "okafor2019": "waiting"}
          and [x["item"] for x in after["hand_out"]] == ["okafor2019"] and [x["item"] for x in resumed["hand_out"]] == ["klemes1986"]
          and st2["items"]["foster2011"]["status"] == "accepted" and st2["items"]["klemes1986"]["handed"] == 2
          and any(e["kind"] == "run.resumed" and e["data"]["items"] == ["klemes1986"] for e in Journal(out, "read-the-works").events()))
    buf, as_json = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(buf):
        _routine(study, "status")
    with contextlib.redirect_stdout(as_json):
        _routine(study, "status", json=True)
    got = json.loads(as_json.getvalue())
    check(f"0.59 run: status shows where the run stands as a table and as JSON, and what comes next ({buf.getvalue()[:120]})",
          "| Step | Item | Stands | Read | Held | Refused |" in buf.getvalue() and "| read | foster2011 | accepted | full text | a fetch tool |" in buf.getvalue()
          and "| divide |  | waits for every note (1 of 3 accepted) |" in buf.getvalue() and "which the routine waits for and never records" in buf.getvalue()
          and "Next: 2 out (klemes1986, okafor2019)" in buf.getvalue() and got["items"]["foster2011"]["status"] == "accepted" and got["out"] == ["klemes1986", "okafor2019"]
          and got["finished"] is False and got["next"].startswith("2 out"))
    lines = j.log.read_text().splitlines()
    j.log.write_text("\n".join([lines[0].replace('"run": 1', '"run": 7')] + lines[1:]) + "\n")
    tampered = _routine(study, "status")
    j.log.write_text("\n".join(lines) + "\n")
    check("0.59 run: the journal is chained by hash as the manuscript log is, so a line changed by hand is refused wherever it is read; the "
          f"routine wrote nothing into the study log but the library's own write, and the study's stage is what it was ({tampered[:100]})",
          "routine's journal" in tampered and "does not check out at line 1" in tampered
          and [e["kind"] for e in study.events()][len(log_before):] == ["library.written"] and _stage(study) == stage_before)


def _selftest_059_note(tmp: Path, check) -> None:
    """A reading note is held to its contract and to its evidence header: `read: full text` may be claimed only where the note names what
    was held; a text held in your library is where the tool checks the quotations and the numbers; a note read through a fetch tool says so,
    and its record says the quotations were not checked. A refused note may be sent again once; a second refusal marks the item failed."""
    study, out = _routine_study(tmp)
    _routine(study, "start")
    _routine(study, "next")
    e = Library.of_study(study.d).find("foster2011")
    entries = Library.of_study(study.d).entries()
    probs = lambda note, wid="foster2011": reading_note_problems(Library.of_study(study.d).find(wid), note, entries)[0]  # noqa: E731
    no_held = probs(_note("foster2011", evidence={"read": "full text", "searched": [{"for": "x", "how": "y"}], "seen": ["section 2"]}))
    not_there = probs(_note("foster2011", evidence={**_note("foster2011")["evidence"], "held": "your library"}))
    no_address = probs(_note("foster2011", evidence={**_note("foster2011")["evidence"], "address": "the publisher's page"}))
    check("0.59 evidence: `read: full text` may be claimed only where the note names what was held; a text said to be held in your library that "
          f"your library does not keep is refused, and so is a page read through a fetch tool with no address ({no_held[:1]} | {not_there[:1]})",
          any("`held` says what text was held" in q and "`read: full text` may be claimed only where the note names what was held" in q for q in no_held)
          and any("your library keeps no text of foster2011" in q for q in not_there) and any("`address` is the address of the page" in q for q in no_address))
    thin = probs({**_note("foster2011"), "second_half": "", "concludes": "It is about noise.", "numbers": [{"value": 0.27, "of": "a rate"}],
                  "quotations": [{"text": "a", "at": "b"}] * 3, "use": {"may": "cite"}, "evidence": {"held": "a fetch tool", "address": "https://example.org/x", "read": "skimmed"}})
    check(f"0.59 note: a note without the second half (or the word none), with a conclusion of a few words, a number without what it is a number "
          f"of, three quotations, no line on how the paper may not use it, or a header without what was searched and seen is refused, each named ({len(thin)})",
          any("`second_half`" in q for q in thin) and any("`concludes` says what the work concludes in your own words" in q for q in thin)
          and any("number 1 (0.27) lacks or misnames series, adjusted, years, plus_minus, at" in q for q in thin) and any("holds 3, and a note holds two" in q for q in thin)
          and any("use: `may_not`" in q for q in thin) and any("`searched` lists" in q for q in thin) and any("`seen` lists" in q for q in thin)
          and any("`read` says how much" in q for q in thin) and probs(_note("foster2011")) == [])
    wrong = _routine(study, "done", by="agent:writer", step="read", item="foster2011", file=_write_note(tmp, "n1", _note("foster2011", second_half="")))
    not_writer = _routine(study, "done", by="agent:analyst", step="read", item="foster2011", file=_write_note(tmp, "n1", _note("foster2011")))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        right = _routine(study, "done", by="agent:writer", step="read", item="foster2011", file=_write_note(tmp, "n1", _note("foster2011")))
    e = Library.of_study(study.d).find("foster2011")
    j = Journal(out, "read-the-works")
    kinds = [x["kind"] for x in j.events()]
    check("0.59 note: a note that does not meet its contract is refused with the reason, and the refusal is in the journal; only the step's role "
          f"returns an output; sent again and right, it is accepted and kept beside the draft ({wrong[:120]})" + (f" (said: {right[:200]})" if right else ""),
          "does not meet its contract (reading-note)" in wrong and "`second_half`" in wrong and "it may be sent again once" in wrong
          and "is the writer agent's" in not_writer and not right and kinds.count("output.refused") == 1 and kinds[-1] == "output.accepted"
          and (out / "reading-notes" / "foster2011.yaml").is_file() and sha_file(out / "reading-notes" / "foster2011.yaml") == j.events()[-1]["data"]["sha256"])
    reading = (e.get("readings") or [{}])[-1]
    check("0.59 note: on acceptance the reading is on the work's entry in the study's library (how much, the address, what was held, the note by "
          "its checksum), its quotation is kept as a passage unless the library holds it already, and the record says the quotation was not checked "
          f"against a text because the work was read through a fetch tool ({buf.getvalue()[:140]})",
          reading.get("read") == "full text" and reading.get("held") == "a fetch tool" and reading.get("at") == "https://example.org/fr2011"
          and reading.get("note", {}).get("sha256") == sha_file(out / "reading-notes" / "foster2011.yaml") and reading.get("by") == "agent:writer"
          and j.events()[-1]["data"]["record"]["quotations"][0]["checked"] == "not checked against a text: the work was read through a fetch tool"
          and j.events()[-1]["data"]["record"]["quotations"][0]["passage"] == "already a passage of the library"
          and "not checked against a text" in buf.getvalue() and read_of(e) == "full text" and held_of(e) == "a fetch tool")
    held = dict(OKAFOR_NOTE, work="okafor2019")
    misquoted = probs({**held, "quotations": [{"text": "The gain of the second sensor was 1.30 against the reference.", "at": "Introduction"}]}, "okafor2019")
    misnumbered = probs({**held, "numbers": [dict(held["numbers"][0], value=1.3)]}, "okafor2019")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ok = _routine(study, "done", by="agent:writer", step="read", item="okafor2019", file=_write_note(tmp, "n2", held))
    o = Library.of_study(study.d).find("okafor2019")
    rec = j.events()[-1]["data"].get("record") or {}
    check("0.59 evidence: where your library holds the work's text the tool checks each quotation and each number against it (a word broken at "
          f"a line end read whole) and refuses one that is not there; an accepted note's record says the quotation was found in the held text, and "
          f"it is kept as a passage ({misquoted[:1]} | {misnumbered[:1]})" + (f" (said: {ok[:200]})" if ok else ""),
          any("quotation 1 (Introduction) is not in the text of the work your library holds" in q for q in misquoted)
          and any("number 1 (1.3) is not in the text of the work your library holds" in q for q in misnumbered) and not ok
          and rec.get("held") == "your library" and rec["quotations"][0]["checked"] == "found in the text your library holds"
          and rec["quotations"][0]["passage"] == "kept as a passage of the library" and len(o["passages"]) == 2 and o["passages"][1]["from"] == "a reading note"
          and held_of(o) == "your library" and o["readings"][-1]["at"].startswith("your library (texts/"))
    once = _routine(study, "done", by="agent:writer", step="read", item="klemes1986", file=_write_note(tmp, "n3", _note("klemes1986", use={"may": "cite it"})))
    twice = _routine(study, "done", by="agent:writer", step="read", item="klemes1986", file=_write_note(tmp, "n3", _note("klemes1986", use={"may": "cite it"})))
    third = _routine(study, "done", by="agent:writer", step="read", item="klemes1986", file=_write_note(tmp, "n3", _note("klemes1986")))
    st = run_state(j, Manuscript(out))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        _routine(study, "next")
    early = _routine(study, "done", by="agent:writer", step="divide", file=_write_note(tmp, "d", {}))
    check("0.59 note: after a second refusal the item is marked failed, a third try is refused unread, and the run waits for the scientist: next "
          f"hands out nothing, and the join is not taken ({twice[-150:]} | {buf.getvalue()[:100]})",
          "it may be sent again once" in once and "is marked failed, and the run waits for the scientist" in twice
          and "failed (it was refused twice) and waits for the scientist's word" in third and st["items"]["klemes1986"]["status"] == "failed"
          and "Nothing may start now" in buf.getvalue() and "klemes1986 failed twice and waits for the scientist" in buf.getvalue()
          and "waits for every note: 2 of 3 accepted" in early)


def _selftest_059_join_and_person(tmp: Path, check) -> None:
    """The join waits for every note and is held to the accepted notes; the scientist's word on a failed item and on the notes is recorded
    by the writer in the manuscript log, never by the routine, which only waits for it."""
    study, out = _routine_study(tmp)
    _routine(study, "start")
    _routine(study, "next")
    j, m = Journal(out, "read-the-works"), Manuscript(out)
    done = lambda **k: _routine(study, "done", by="agent:writer", **k)  # noqa: E731
    readings = lambda **k: _refusal(manuscript_readings, study, A(by="agent:writer", **k))  # noqa: E731
    done(step="read", item="foster2011", file=_write_note(tmp, "f", _note("foster2011")))
    done(step="read", item="okafor2019", file=_write_note(tmp, "o", dict(OKAFOR_NOTE, work="okafor2019")))
    bad = _write_note(tmp, "k", _note("klemes1986", second_half=""))
    done(step="read", item="klemes1986", file=bad)
    done(step="read", item="klemes1986", file=bad)
    said = [readings(item="klemes1986", again=True), readings(item="foster2011", again=True, told_by="Ada Scientist", in_words="Read it once more, please."),
            readings(item="klemes1986", again=True, without=True, told_by="Ada Scientist", in_words="Read it once more, please."),
            _refusal(manuscript_readings, study, A(by="agent:coordinating", item="klemes1986", again=True, told_by="Ada Scientist", in_words="Read it once more, please."))]
    journal_before = len(j.events())
    again = readings(item="klemes1986", again=True, told_by="Ada Scientist", in_words="Read it once more, please.")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        _routine(study, "next", json=True)
    handed = json.loads(buf.getvalue())
    told = m.last("readings.told")
    check("0.59 person: what happens to an item that failed twice is the scientist's word, recorded by the writer in the manuscript log as they "
          "gave it (standing: told the agent); without their name and words, for an item that did not fail, or from another role it is refused; "
          f"the routine's journal gains no line from it, and next then hands the item out again ({[s[:60] for s in said]})" + (f" (said: {again[:200]})" if again else ""),
          "--told-by and --in-words" in said[0] and "foster2011 is not an item of run 1 of read-the-works that failed" in said[1] and "say which" in said[2]
          and "is the writer's" in said[3] and not again and told and told["data"]["answer"] == "again" and told["data"]["standing"] == TOLD
          and told["data"]["told_by"] == "Ada Scientist" and len(j.events()) == journal_before + 1 and [x["item"] for x in handed["hand_out"]] == ["klemes1986"]
          and j.events()[-1]["kind"] == "item.handed-out" and j.events()[-1]["data"].get("on_the_word_recorded_as") == told["hash"])
    klemes = _note("klemes1986", reference="Klemes, V. (1986). Operational testing of hydrological simulation models. Hydrological Sciences Journal, 31, 13 to 24.",
                   concludes="A hydrological model should be judged on a period it was not fitted to, and the split-sample test holds part of the record out for that.",
                   quotations=[{"text": "A model is judged on a period it was not fitted to.", "at": "abstract"},
                               {"text": "Operational testing asks whether a model holds outside the period it was fitted to.", "at": "section 1"}],
                   use={"may": "cite it for the split-sample test as a published idea", "may_not": "cite it for any result on temperature records"},
                   evidence={"held": "a fetch tool", "address": "https://example.org/klemes", "read": "abstract",
                             "searched": [{"for": "what the test holds out", "how": "asked the fetch tool what the abstract says is held out"}], "seen": ["the abstract"]})
    early = done(step="divide", file=_write_note(tmp, "d", {}))
    third = done(step="read", item="klemes1986", file=_write_note(tmp, "k", klemes))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        _routine(study, "next", json=True)
    handed = json.loads(buf.getvalue())
    brief = Path(handed["hand_out"][0]["brief"]).read_text() if handed["hand_out"] else ""
    check("0.59 join: the join is not taken while a note is missing, and is handed out once every note is settled, with a brief that names the "
          f"accepted notes and never the works ({early[:110]})" + (f" (said: {third[:200]})" if third else ""),
          "waits for every note: 2 of 3 accepted" in early and not third and [(x["step"], x["item"]) for x in handed["hand_out"]] == [("divide", None)]
          and all(str(out / "reading-notes" / f"{i}.yaml") in brief for i in ("foster2011", "klemes1986", "okafor2019"))
          and "open no work again, search for none and fetch none" in brief and f"--step divide --file {out / 'routine-read-the-works' / 'divide.yaml'} --by agent:writer" in brief)
    para = ("The works read here do not disagree about the method. @foster2011 show that the residuals of temperature records follow an ARMA(1,1) model, so "
            "that an interval built on AR(1) is too narrow, and @okafor2019 report a gain of 1.03 once degraded readings are removed and 0.97 with every "
            "reading kept, two values their intervals do not tell apart. What divides the published results is therefore whether readings were removed "
            "before the gain was estimated, and no work read here tests a gain on a period it was not fitted to.")
    good = {"divides": para, "this_design": "This design estimates the gain once, on a year withheld until the plan was fixed, so it can say how large the gain is "
                                            "on unseen data and cannot say why the two published values differ.",
            "rests_on": ["foster2011", "okafor2019"], "on_no_side": {"klemes1986": "it gives the idea of the test and no result"}}
    probs = [done(step="divide", file=_write_note(tmp, "d", dict(good, on_no_side={}))),
             _refusal(lambda: (_ for _ in ()).throw(Refused("; ".join(divides_problems(dict(good, divides=para.replace("0.97", "0.79")), accepted_notes(out, run_state(j, m))[0],
                                                                                    Library.of_study(study.d).entries())[0])))),
             _refusal(lambda: (_ for _ in ()).throw(Refused("; ".join(divides_problems(dict(good, rests_on=["foster2011", "nobody1999"]), accepted_notes(out, run_state(j, m))[0],
                                                                                    Library.of_study(study.d).entries())[0]))))]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ok = done(step="divide", file=_write_note(tmp, "d", good))
    digest = (out / "reading-notes.md").read_text() if (out / "reading-notes.md").is_file() else ""
    check("0.59 join: a paragraph that leaves an accepted note unread, gives a number no note it rests on holds, or names a work with no accepted "
          f"note is refused; a paragraph that holds is kept beside the draft, and the notes and the paragraph are written as one page for the scientist "
          f"({[q[:70] for q in probs]})" + (f" (said: {ok[:200]})" if ok else ""),
          "every accepted note is read: klemes1986 is neither in `rests_on` nor in `on_no_side`" in probs[0] and "gives 0.79, which neither a note it rests on nor a passage of those works holds" in probs[1]
          and "names nobody1999, which has no accepted note" in probs[2] and "names okafor2019, which is not among the notes it rests on" in probs[2] and not ok
          and yaml.safe_load((out / "how-the-results-divide.yaml").read_text())["rests_on"] == ["foster2011", "okafor2019"]
          and "## How the published results divide, once each is read" in digest and "held: a text saved in your library" in digest
          and "held: a page read through a fetch tool, which hands the page to another model" in digest and "found in the text your library holds" in digest
          and "A preview supports a claim about the preview only" in digest)
    stage_before = _stage(study)
    new_passage = next(x for x in Library.of_study(study.d).find("klemes1986")["passages"] if x.get("from") == "a reading note")
    unverified = passage_standing(Library.of_study(study.d).find("klemes1986"), new_passage, confirmed_passages(m))
    by_routine = _routine(study, "done", by="agent:writer", step="confirm", file=str(out / "reading-notes.md"))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        _routine(study, "next")
    waits = run_state(j, m)
    said = [readings(confirm=True), readings(confirm=True, told_by="human:ada", in_words="Yes, they are right.")]
    done(step="read", item="foster2011", file=_write_note(tmp, "f", _note("foster2011", leaves_open="Whether the noise model holds after 2010.")))
    stale = readings(confirm=True, told_by="Ada Scientist", in_words="Yes, the notes and the paragraph are right.")
    again = run_state(j, m)
    _routine(study, "next")
    done(step="divide", file=_write_note(tmp, "d", good))
    ok = readings(confirm=True, told_by="Ada Scientist", in_words="Yes, the notes and the paragraph are right.")
    st = run_state(j, m)
    conf = m.last("readings.confirmed")
    check("0.59 person: the last step is the scientist's word, which the routine waits for and never records: an output for it is refused, next "
          "says who records it, and the journal gains nothing; a confirmation needs their name in words and what they said"
          f" ({by_routine[:110]} | {buf.getvalue()[:90]})",
          "is the scientist's word, and a routine records no word of a person" in by_routine and "manuscript readings" in by_routine
          and "The run waits for the scientist's word on the notes and the paragraph" in buf.getvalue() and "The routine records no word of a person" in buf.getvalue()
          and waits["person"]["status"] == "waiting" and not waits["finished"] and "--told-by and --in-words" in said[0] and "is no actor's id" in said[1])
    check("0.59 person: a note accepted again after the join sends the join back to be done again, and their word is not taken until it is; then the "
          "writer records their word in the manuscript log (standing: told the agent), the run is finished, the journal holds no word of a person, "
          f"and the study's stage is what it was ({stale[:110]})" + (f" (said: {ok[:200]})" if ok else ""),
          "the run is not yet at the scientist's word" in stale and again["singles"]["divide"].get("stale") and not ok and st["finished"]
          and st["person"]["told"] == {"told_by": "Ada Scientist", "said": "Yes, the notes and the paragraph are right.", "standing": TOLD}
          and conf["data"]["notes"] == st["accepted"] and set(conf["data"]["notes"]) == {"foster2011", "klemes1986", "okafor2019"}
          and not any("told_by" in json.dumps(e) or "Ada" in json.dumps(e) for e in j.events())
          and {e["kind"] for e in j.events()} == {"run.started", "item.handed-out", "output.refused", "output.accepted"} and _stage(study) == stage_before
          and "already has Ada Scientist's word" in readings(confirm=True, told_by="Ada Scientist", in_words="Yes, the notes and the paragraph are right."))
    check("0.59 person: a quotation a note brought into the library for a work whose text your library does not keep is unverified until the "
          f"scientist's word on the notes, which covers the notes' quotations as their word on the roles covers the passages held then ({str(unverified)[:90]})",
          unverified and "is unverified" in unverified and new_passage["sha256"] in conf["data"]["passages_confirmed"]["klemes1986"]
          and passage_standing(Library.of_study(study.d).find("klemes1986"), new_passage, confirmed_passages(m)) is None)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        new = _routine(study, "start", works=["foster2011,okafor2019"])
    got = readings_for_the_paper(out)
    check("0.59 run: once the scientist's word ends a run a new one may start (run 2), and the paper reads the last run alone (the review): "
          "until run 2's own join is accepted it has no readings to draft from" + (f" (said: {new[:200]})" if new else ""),
          not new and "run 2 of the routine read-the-works started" in buf.getvalue() and run_state(j, m)["run"] == 2 and got is None)


def _selftest_059_counts(tmp: Path, check) -> None:
    """The Use of AI statement, the notes for the authors and the referee's task count the works by what each reading note says was held:
    a text saved and searched by code, a page read through a fetch tool, or no reading note; without any note they read as before."""
    study, out = _routine_study(tmp)
    before = literature_read(Library.of_study(study.d).entries())
    _routine(study, "start")
    _routine(study, "next")
    _routine(study, "done", by="agent:writer", step="read", item="foster2011", file=_write_note(tmp, "f", _note("foster2011")))
    _routine(study, "done", by="agent:writer", step="read", item="okafor2019", file=_write_note(tmp, "o", dict(OKAFOR_NOTE, work="okafor2019")))
    lit = literature_read(Library.of_study(study.d).entries())
    words, lines = read_in_words(lit), read_lines(lit)
    check(f"0.59 counts: with no reading note the count of works read is worded as before; with notes it counts by what was held ({words})",
          "by_what_was_held" not in before and "reading note" not in read_in_words(before)
          and lit["by_what_was_held"] == {"fetch": {"full text": 1}, "none": {"not said": 1}, "held": {"full text": 1}}
          and words.startswith("1 from a saved copy of the text, which they searched with code (1 in full) and 1 through a web fetch tool, which hands each page "
                               "to another model to read (1 in full), as the reading note of each says; the other 1 have no reading note"))
    check(f"0.59 counts: the notes for the authors and the referee's task say for how many works a reading note names what was held, which were "
          f"held as a text, which were read through a fetch tool, and which have no note ({lines[0][-200:] if lines else ''})",
          lines and "A reading note says what text was held for 2 of them: 1 a text saved in your library, which the reader searched with code (okafor2019), and 1 "
                    "a page read through a fetch tool, which hands the page to another model" in lines[0] and "1 have no reading note (klemes1986)." in lines[0])
    _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True))
    task, notes = (out / TASK_FILE).read_text(), (out / NOTES_FILE).read_text()
    check("0.59 counts: the referee's task and the notes for the authors written with a draft carry that line, and the task keeps the reading "
          "notes and the routine's briefs away from the referee",
          "A reading note says what text was held for 2 of them" in task and "A reading note says what text was held for 2 of them" in notes
          and "the folder reading-notes/, how-the-results-divide.yaml and a routine's briefs" in task)


ROUND_059 = (_selftest_059_routine_form, _selftest_059_run, _selftest_059_note, _selftest_059_join_and_person, _selftest_059_counts)


TWO_COLUMN_TEX = r"""\documentclass[twocolumn]{article}
\begin{document}
\noindent The gain of the second sensor was 1.03 against the reference, with degraded readings removed, and the gain stayed within one
standard error of that value in every season we examined over the whole record. We repeat this sentence so that the column fills.
\newpage
\noindent In the right column we say something else entirely, about the instruments and their housing, so that a reader of the page by
lines would mix the two columns together when the layout is kept as it is printed.
\end{document}
"""


def _selftest_059_two_columns(tmp: Path, check) -> None:
    """Found while the routine's commands were tried: a PDF your library keeps was read with its layout kept, so a page of two columns
    was read line by line across both, and a quotation that runs over a line end in one column was not found in it. The text is now read
    both ways, by layout and in reading order, and a quotation in either is in the work. Checked where pdflatex and pdftotext are installed."""
    if not (shutil.which("pdflatex") and shutil.which("pdftotext")):
        return  # compiled only where TeX and poppler are installed; the runners of checks.yml have none
    os.environ["SCIENCE_FACTORY_HOME"] = str(tmp / "home")
    work = tmp / "two"
    work.mkdir()
    (work / "okafor-2019.tex").write_text(TWO_COLUMN_TEX)
    done = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "okafor-2019.tex"], cwd=work, capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=300)
    library_add(_lib(None, str(work / "okafor-2019.pdf"), doi="10.5555/gain-2019", title="The gain of a second sensor against a reference",
                     authors="Okafor, Ana; Brandt, Lee", year=2019, no_lookup=True))
    study = _fresh(tmp / "studies", "STUDY-T")
    across = "The gain of the second sensor was 1.03 against the reference, with degraded readings removed"
    said = _refusal(library_add, _lib(study, "10.5555/gain-2019", role="comparison", no_lookup=True, passage_at=["page 1"], passage=[across]))
    other = _refusal(library_passage, A(study=str(study.d), by="agent:analyst", id="okafor2019", at="page 1",
                                        text="The gain of the second sensor was 1.30 against the reference"))
    check("0.59 two columns: a quotation that runs over a line end in one column of a two-column PDF your library keeps is found in it, and "
          "one the work does not hold is still refused" + ("" if done.returncode == 0 else f" (pdflatex exit {done.returncode})") + (f" (said: {said[:160]})" if said else ""),
          done.returncode == 0 and not said and "is not in the text of the work in your library" in other)


ROUND_059 += (_selftest_059_two_columns,)


KLEMES_NOTE = dict(_note("klemes1986"), reference="Klemes, V. (1986). Operational testing of hydrological simulation models. Hydrological Sciences Journal, 31, 13 to 24.",
                   concludes="A hydrological model should be judged on a period it was not fitted to, and the split-sample test holds part of the record out for that.",
                   quotations=[{"text": "A model is judged on a period it was not fitted to.", "at": "abstract"}],
                   use={"may": "cite it for the split-sample test as a published idea", "may_not": "cite it for any result on temperature records"},
                   evidence={"held": "a fetch tool", "address": "https://example.org/klemes", "read": "abstract",
                             "searched": [{"for": "what the test holds out", "how": "asked the fetch tool what the abstract says is held out"}], "seen": ["the abstract"]})
DIVIDES_GOOD = {
    "divides": ("The works read here do not disagree about the method. @foster2011 show that the residuals of temperature records follow an ARMA(1,1) model, so "
                "that an interval built on AR(1) is too narrow, and @okafor2019 report a gain of 1.03 once degraded readings are removed and 0.97 with every "
                "reading kept, two values their intervals do not tell apart. What divides the published results is therefore whether readings were removed "
                "before the gain was estimated, and no work read here tests a gain on a period it was not fitted to."),
    "this_design": ("This design estimates the gain once, on a year withheld until the plan was fixed, so it can say how large the gain is on unseen data and "
                    "cannot say why the two published values differ."),
    "rests_on": ["foster2011", "okafor2019"], "on_no_side": {"klemes1986": "it gives the idea of the test and no result"}}
INTRODUCTION = ("Published estimates of such a gain divide on whether degraded readings were removed before it was estimated. @okafor2019 report a gain of 1.03 with "
                "those readings removed.\n\nThe present design estimates the gain once, on a year that was not read until the analysis was fixed. It can say how "
                "large the gain is on those data, and it cannot say why the published values differ.")
DISCUSSION = "The estimate lies below the gain that @okafor2019 report, and the interval is too wide to tell the two apart."
READINGS_WORDS = dict(PAPER_WORDS_GOOD, introduction=INTRODUCTION, discussion=DISCUSSION)
BESIDE_WORDS = dict(PAPER_WORDS_GOOD, methods=PAPER_WORDS_GOOD["methods"] + " The gain is set beside the one that @okafor2019 report.")


def _read_all(tmp: Path, study: Study, out: Path, confirm: bool = True) -> None:
    """A whole run of the routine: three notes accepted, the paragraph accepted, and (unless asked not to) the scientist's word."""
    _routine(study, "start")
    _routine(study, "next")
    for wid, note in (("foster2011", _note("foster2011")), ("klemes1986", KLEMES_NOTE), ("okafor2019", dict(OKAFOR_NOTE, work="okafor2019"))):
        _routine(study, "done", by="agent:writer", step="read", item=wid, file=_write_note(tmp, f"note-{wid}", note))
    _routine(study, "next")
    _routine(study, "done", by="agent:writer", step="divide", file=_write_note(tmp, "divides", DIVIDES_GOOD))
    if confirm:
        _refusal(manuscript_readings, study, A(by="agent:writer", confirm=True, told_by="Ada Scientist", in_words="Yes, the notes and the paragraph are right."))


def _section(md: str, name: str) -> str:
    """The text of one numbered section of a draft, its heading left off."""
    m = re.search(r"(?ms)^## \d+ " + re.escape(name) + r"\n(.*?)(?=^## )", md)
    return m.group(1).strip() if m else ""


def _selftest_059_drafted(tmp: Path, check) -> None:
    """With the reading notes and the paragraph on how the results divide recorded, the writer drafts the Introduction and the Discussion:
    each such paragraph has the origin drafted from readings, each section opens with one line saying it is a draft for the authors to
    rewrite, and `paper-draft --check` flags it until the scientist edits it or says it stands. Without the readings the writer does not
    draft them and says why; one setting turns it off, and the two sections are then left to the scientist as before."""
    repo = tmp / "repo"
    repo.mkdir()
    study, out = _routine_study(repo, git_repo=True)
    key = "outputs.paper_draft.draft_from_readings"
    check("0.59 drafted: one setting of the writing, on unless a layer turns it off, says whether the writer drafts the Introduction and the Discussion "
          "from the readings", settings_tool().KEYS.get(key, {}).get("default") is True and settings_tool().KEYS[key]["kind"] == "writing"
          and output_settings_of(FACTORY)["paper_draft"].get("draft_from_readings") is True)
    early = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "w0", READINGS_WORDS)))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        plain = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "w1", BESIDE_WORDS)))
    md = (out / "draft.md").read_text() if (out / "draft.md").is_file() else ""
    check("0.59 drafted: without accepted reading notes and the paragraph on how the results divide the writer does not draft the two sections and "
          f"says why; the draft marks them for the scientist with their evidence in the notes, as before ({early[:150]})" + (f" (said: {plain[:200]})" if plain else ""),
          "`introduction`" in early and "no reading notes" in early and "routine start read-the-works" in early and not plain
          and _section(md, "Introduction") == f"*{your_part_placeholder('Introduction')}*" and "no reading notes" in buf.getvalue())
    _git_commit(repo, "The Writer Agent")
    _read_all(tmp, study, out, confirm=False)
    SETTINGS_CLI[:] = [f"{key}=false"]
    off = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "w2", READINGS_WORDS)))
    off_plain = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "w3", BESIDE_WORDS)))
    md_off = (out / "draft.md").read_text()
    SETTINGS_CLI[:] = []
    check("0.59 drafted: with the setting off the two sections are the scientist's as before: words for them are refused, and the draft marks each "
          f"for you to write with the same line ({off[:120]})" + (f" (said: {off_plain[:200]})" if off_plain else ""),
          "`introduction` is the scientist's to write" in off and key in off and not off_plain
          and _section(md_off, "Introduction") == f"*{your_part_placeholder('Introduction')}*" and _section(md_off, "Discussion") == f"*{your_part_placeholder('Discussion')}*")
    copied = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "w4", dict(
        READINGS_WORDS, introduction=INTRODUCTION + " The gain of the second sensor was 1.03 against the reference in the work of @okafor2019."))))
    leaked = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "w5", dict(
        READINGS_WORDS, discussion=DISCUSSION + " The readings are in reading-notes.md, and the held-out data were unblinded once."))))
    check(f"0.59 drafted: the copy check and the checks of a paper's words hold these sections as they hold any of the writer's ({copied[:110]} | {leaked[:110]})",
          "introduction" in copied and "repeats" in copied and "of a passage" in copied and "discussion: \"reading-notes.md\" is a file name" in leaked
          and "is the record's word, not a paper's" in leaked)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "w6", READINGS_WORDS)))
    md, tx = (out / "draft.md").read_text(), (out / "draft.tex").read_text()
    facts = yaml.safe_load((out / FACTS_FILE).read_text())
    prov = provenance_of(out, md, facts)
    got = {p["text"][:40]: p for p in prov["paragraphs"]}
    intro = _section(md, "Introduction").split("\n\n")
    check("0.59 drafted: with the notes and the paragraph recorded the draft holds the writer's Introduction and Discussion, each under one plain line "
          "that says it is a draft for the authors to rewrite, in draft.md and in the LaTeX the PDF is set from" + (f" (said: {said[:300]})" if said else ""),
          not said and len(intro) == 3 and intro[0] == f"*{drafted_mark('Introduction')}*" and "drafted by the writer agent from its reading notes" in intro[0]
          and intro[1].startswith("Published estimates of such a gain divide") and _section(md, "Discussion").split("\n\n")[0] == f"*{drafted_mark('Discussion')}*"
          and tx.count("A draft for the authors to rewrite") == 2 and "For you to write: the Introduction" not in md
          and "The Introduction and Discussion were drafted by the writer from its reading notes" in (out / TASK_FILE).read_text()
          and "an argument or a list of works" in (out / TASK_FILE).read_text())
    check("0.59 drafted: each such paragraph has the origin drafted from readings, never drafted from facts; the counts and the Use of AI statement "
          f"say so, and the Results keep their origin ({prov['counts']})",
          got[intro[1][:40]]["origin"] == DRAFTED_FROM_READINGS == "drafted from readings" and got[intro[2][:40]]["origin"] == DRAFTED_FROM_READINGS
          and got["The estimate lies below the gain that Ok"]["origin"] == DRAFTED_FROM_READINGS and prov["counts"][DRAFTED_FROM_READINGS] == 3
          and got[PAPER_WORDS_GOOD["results"][:40]]["origin"] == DRAFTED
          and "drafted the Introduction and the Discussion from its reading notes" in md.split("## Use of AI")[1].split("##")[0]
          and "3 paragraphs of them stand as drafted" in md.split("## Use of AI")[1].split("##")[0])
    checked = check_paper_draft(study, out)
    wrote = Manuscript(out).last("written")
    check("0.59 drafted: `paper-draft --check` flags each section's paragraphs drafted from the readings, by their first words, and the draft says "
          f"the same when it is written; the scientist's word on the notes, not yet given, is flagged too ({[f[:80] for f in checked.splitlines() if 'drafted from' in f]})",
          "flag: the Introduction holds 2 paragraph(s) drafted from the readings that the authors have not edited (\"Published estimates of such a gain" in checked
          and "flag: the Discussion holds 1 paragraph(s) drafted from the readings" in checked and "sf.py manuscript stands --section" in checked
          and any("the Introduction holds 2 paragraph(s) drafted from the readings" in f for f in wrote["data"]["flags"])
          and any("has not yet given their word on the reading notes" in f for f in wrote["data"]["flags"]) and "flag: the Introduction holds" in buf.getvalue())
    _refusal(manuscript_check_citations, study, A(by="agent:writer", list=True))
    to_check = yaml.safe_load((out / CITATIONS_FILE).read_text())
    notes_md, fact_div = (out / NOTES_FILE).read_text(), (facts.get("literature") or {}).get("how_the_results_divide") or {}
    check("0.59 drafted: the citation check lists the sentences of the drafted sections that credit a work as it lists any other; the fact sheet and "
          "the notes for the authors carry how the published results divide and each note's line on how the paper may and may not use the work",
          any(x.get("section") == "Introduction" and "okafor2019" in x.get("works", []) for x in to_check.get("sentences") or [])
          and any(x.get("section") == "Discussion" for x in to_check.get("sentences") or [])
          and fact_div.get("divides", "").startswith("The works read here do not disagree") and fact_div.get("rests_on") == ["foster2011", "okafor2019"]
          and "## How the published results divide, once each work is read" in notes_md and "This design estimates the gain once" in notes_md
          and "Foster and Rahmstorf (2011) show that the residuals" in notes_md and "@foster2011" not in notes_md
          and "Foster and Rahmstorf (2011) show that the residuals" in (out / "reading-notes.md").read_text()
          and "may not: give 1.03 without the 0.97 of all readings" in notes_md)
    _git_commit(repo, "The Writer Agent")
    said = [_refusal(manuscript_stands, study, A(by="agent:writer", section="Introduction")),
            _refusal(manuscript_stands, study, A(by="agent:writer", section="Results", told_by="Ada Scientist", in_words="The Results stand as they are.")),
            _refusal(manuscript_stands, study, A(by="agent:coordinating", section="Introduction", told_by="Ada Scientist", in_words="The Introduction stands as drafted."))]
    ok = _refusal(manuscript_stands, study, A(by="agent:writer", section="Introduction", told_by="Ada Scientist", in_words="The Introduction stands as drafted."))
    after_word = check_paper_draft(study, out)
    stood = Manuscript(out).last("drafted.stands")
    check("0.59 drafted: the scientist's word that a section stands is theirs, recorded by the writer as they said it (standing: told the agent); it "
          f"ends that section's flag and no other's ({[x[:60] for x in said]})" + (f" (said: {ok[:200]})" if ok else ""),
          "--told-by and --in-words" in said[0] and "Introduction or Discussion" in said[1] and "is the writer's" in said[2] and not ok
          and stood["data"]["told_by"] == "Ada Scientist" and stood["data"]["standing"] == TOLD and len(stood["data"]["units"]) == 2
          and "the Introduction holds" not in after_word and "flag: the Discussion holds 1 paragraph(s) drafted from the readings" in after_word)
    md = (out / "draft.md").read_text()
    mine = "The estimate lies below the gain that Okafor and Brandt (2019) report, though with an interval this wide the two cannot be told apart."
    (out / "draft.md").write_text(md.replace("The estimate lies below the gain that Okafor and Brandt (2019) report, and the interval is too wide to tell the two apart.", mine))
    _git_commit(repo, "Ada Scientist")
    _refusal(manuscript_revise, study, A(by="agent:writer"))
    edited = check_paper_draft(study, out)
    got = {p["text"][:40]: p for p in provenance_of(out, (out / "draft.md").read_text(), facts)["paragraphs"]}
    check("0.59 drafted: a paragraph the scientist edits becomes edited by you from a draft, as today, and is no longer flagged",
          got[mine[:40]]["origin"] == EDITED and "the Discussion holds" not in edited and "the Introduction holds" not in edited)
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "w7", READINGS_WORDS)))
    md = (out / "draft.md").read_text()
    check("0.59 drafted: the next draft leaves the line off a section whose drafted paragraphs all stand on the scientist's word, keeps the scientist's "
          "edit word for word, and keeps the line where a drafted paragraph is still the writer's" + (f" (said: {said[:300]})" if said else ""),
          not said and f"*{drafted_mark('Introduction')}*" not in md and _section(md, "Introduction").startswith("Published estimates of such a gain divide")
          and mine in md and "The estimate lies below the gain that Okafor and Brandt (2019) report, and the interval" not in md)


ROUND_059 += (_selftest_059_drafted,)


def _selftest_059_texts(tmp: Path, check) -> None:
    """The texts of 0.59.0: read-the-works serves one work in a context of its own and the whole list in turn, with the evidence header;
    three skills say what a preview and a search support; the coordinating agent supplies a routine's hands and the writer is the reader;
    draft-from-facts drafts the two sections only from the readings; the setting is in the study's settings file and its page."""
    text = lambda *parts: " ".join(FACTORY.joinpath(*parts).read_text().split())  # noqa: E731
    rtw, ref, rev = (text("agents", "writer", "skills", "read-the-works", "SKILL.md"), text("agents", "review", "skills", "referee-a-paper-draft", "SKILL.md"),
                     text("agents", "review", "skills", "review-work", "SKILL.md"))
    sentence = "A preview supports a claim about the preview only, and a search supports only what it searched for"
    method, tools = rtw.split("## With the factory's tools")[0], rtw.split("## With the factory's tools")[-1]
    check("0.59 texts: read-the-works, the referee's skill and review-work each say that a preview supports a claim about the preview only and a "
          "search only what it searched for", all(sentence in t for t in (rtw, ref, rev)))
    check("0.59 texts: read-the-works serves one work in a context of its own and the whole list in turn; its method (the note, the evidence header "
          "of held, searched and seen, how the results divide from the notes alone) names no command of the factory, which are in its last section",
          "One work in a context of its own" in method and "The whole list in turn" in method and "**held**" in method and "**searched**" in method
          and "**seen**" in method and "written from the notes and the passages already kept of each work" in method and "sf.py" not in method and "uv run" not in method
          and "sf.py routine done read-the-works" in tools and "sf.py routine start read-the-works" in tools and "sf.py manuscript readings" in tools
          and "does not lower how much the work counts as read" in tools
          and "`read` is how much of the work's text was before you or the fetch tool" in method)  # the review's M4
    coord, writer, dff = text("agents", "coordinating", "agent.md"), text("agents", "writer", "agent.md"), text("agents", "writer", "skills", "draft-from-facts", "SKILL.md")
    check("0.59 texts: the coordinating agent asks the tool what is next and starts one writer for each item it hands out, never more, and records no "
          "word of a person; the writer is that reader, ends with the brief's command and records the scientist's word",
          "sf.py routine next read-the-works" in coord and "start one writer for each item it hands out" in coord and "Never start more than it hands out" in coord
          and "a routine records no word of a person" in coord and "A routine never says what stage a study is in" in coord
          and "you are that reader" in writer and "End with the command the brief gives" in writer and "sf.py manuscript readings" in writer
          and "\"tools/sf.py routine\"" in FACTORY.joinpath("agents", "coordinating", "agent.md").read_text()
          and "\"tools/sf.py routine\"" in FACTORY.joinpath("agents", "writer", "agent.md").read_text())
    check("0.59 texts: draft-from-facts drafts the Introduction and the Discussion only from the readings, as a draft for the authors, says what "
          "each is built from, and records the scientist's word that a section stands; the setting is in the study's settings file and on its page",
          "an argument built on how the published results divide" in dff and "ending on what this design can and cannot test" in dff
          and "the limits the record holds" in dff and "sf.py manuscript stands" in dff and "drafted from readings" in dff
          and "draft_from_readings: true" in (FACTORY / "settings.yaml").read_text()
          and "`outputs.paper_draft.draft_from_readings`" in (REPO / "docs" / "SETTINGS.md").read_text())


ROUND_059 += (_selftest_059_texts,)


def _selftest_059_yours_first(tmp: Path, check) -> None:
    """Where the scientist has written the Introduction, it stands: the writer's draft of that section from the readings is not applied, and
    the draft names it and says which sections it did draft. On the scientist's word (--rewrite-yours, each paragraph of theirs by its first
    words) their paragraphs give way to the writer's whole draft of the section, every paragraph of it in order, under the line that marks it."""
    repo = tmp / "repo"
    repo.mkdir()
    study, out = _routine_study(repo, git_repo=True)
    _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "y1", BESIDE_WORDS)))
    _git_commit(repo, "The Writer Agent")
    own = ["Whether a toy method beats its reference is a question every new method meets, and few answer it on data withheld in advance.",
           "We ask it of one method, on one year of synthetic data, and say what that year can show."]
    md = (out / "draft.md").read_text()
    (out / "draft.md").write_text(re.sub(r"\*\[For you to write: the Introduction.*?(?=\n## 2 Data)", "\n\n".join(own) + "\n", md, flags=re.S))
    _git_commit(repo, "Ada Scientist")
    _read_all(tmp, study, out)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "y2", READINGS_WORDS)))
    md = (out / "draft.md").read_text()
    check("0.59 yours first: the scientist's own Introduction stands word for word; the writer's draft of it is not applied and is named, and the "
          "draft says only the Discussion was drafted from the readings" + (f" (said: {said[:200]})" if said else ""),
          not said and _section(md, "Introduction") == "\n\n".join(own) and "not applied: Introduction" in buf.getvalue()
          and "The Discussion is drafted from the readings" in buf.getvalue()
          and yaml.safe_load((out / FACTS_FILE).read_text())["from_readings"]["drafted"] == ["Discussion"])
    _git_commit(repo, "The Writer Agent")
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "y3", READINGS_WORDS),
                                              rewrite_yours=[" ".join(x.split()[:9]) for x in own], told_by="Ada Scientist",
                                              in_words="Yes, replace my Introduction with your draft from the readings."))
    intro = _section((out / "draft.md").read_text(), "Introduction").split("\n\n")
    check("0.59 yours first: on the scientist's word their two paragraphs give way to the writer's whole drafted Introduction, its line and both "
          f"paragraphs in order, none of theirs left ({[x[:30] for x in intro]})" + (f" (said: {said[:200]})" if said else ""),
          not said and intro == [f"*{drafted_mark('Introduction')}*"] + [norm(cite_md(x, {c['key']: c for c in yaml.safe_load((out / FACTS_FILE).read_text())['citations']}))
                                                                          for x in INTRODUCTION.split("\n\n")]
          and not any(o[:30] in "\n".join(intro) for o in own))


ROUND_059 += (_selftest_059_yours_first,)


def _selftest_059_trial_release(tmp: Path, check) -> None:
    """The trial's fault A: the stand-in's Introduction, edited once and then released on their word for the writer's draft from the readings,
    whose sentences are near the stand-in's. Every paragraph the writer put in its place is drafted from readings, by the writer, not the
    scientist's; the flag of unedited drafted paragraphs names each of them; the Use of AI statement does not say the authors wrote it; and
    the flag of the release names the writer's paragraph that landed, not the placeholder put back on the way."""
    repo = tmp / "repo"
    repo.mkdir()
    study, out = _routine_study(repo, git_repo=True)
    _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "r1", BESIDE_WORDS)))
    _git_commit(repo, "The Writer Agent")
    first = ["Published estimates of this gain divide on whether degraded readings were taken out before the gain was estimated. Okafor and Brandt "
             "(2019) report a gain of 1.03 once those readings are removed.",
             "This design estimates the gain once, on one year not read until the analysis was fixed, and it can say how large the gain is there."]
    own = ["Published estimates of this gain divide on whether degraded readings were removed before it was estimated. Okafor and Brandt (2019) "
           "report a gain of 1.03 with the degraded readings removed.",  # near the writer's sentences, none word for word (the review's L5)
           "This design estimates the gain once, on a year that was not read until the analysis was fixed. It can say how large the gain is on "
           "these data, and it cannot say why the published values differ."]
    md = (out / "draft.md").read_text()
    (out / "draft.md").write_text(re.sub(r"\*\[For you to write: the Introduction.*?(?=\n## 2 Data)", "\n\n".join(first) + "\n", md, flags=re.S))
    _git_commit(repo, "Ada Scientist")
    md = (out / "draft.md").read_text()
    for a, b in zip(first, own):
        md = md.replace(a, b)
    (out / "draft.md").write_text(md)
    _git_commit(repo, "Ada Scientist")
    _read_all(tmp, study, out)
    _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "r2", READINGS_WORDS)))
    _git_commit(repo, "The Writer Agent")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "r3", READINGS_WORDS),
                                                  rewrite_yours=[" ".join(x.split()[:9]) for x in own], told_by="Ada Scientist",
                                                  in_words="Yes, replace my Introduction with your draft from the readings."))
        _refusal(manuscript_revise, study, A(by="agent:writer"))
    md, facts = (out / "draft.md").read_text(), yaml.safe_load((out / FACTS_FILE).read_text())
    intro = [p for p in provenance_of(out, md, facts)["paragraphs"] if p["section"] == "Introduction"]
    stmt = md.split("## Use of AI")[1].split("##")[0]
    check("0.59 trial, fault A: after the release every paragraph the writer put in the Introduction is drafted from readings, by the writer, and none "
          f"is the scientist's; the revise counts none as theirs, and the Use of AI statement does not say they wrote it ({[(p['origin'], p.get('author') or p.get('by')) for p in intro]})"
          + (f" (said: {said[:200]})" if said else ""),
          not said and len(intro) == 2 and all(p["origin"] == DRAFTED_FROM_READINGS and p.get("by") == "agent:writer" and not p.get("author") for p in intro)
          and "0 paragraph(s) are yours" in buf.getvalue() and "wrote the Introduction" not in stmt and "edited parts of the Introduction" not in stmt)
    flags = Manuscript(out).last("written")["data"]["flags"]
    check(f"0.59 trial, fault A: the flags name both drafted paragraphs as not yet edited, and each release names the writer's paragraph that landed, "
          f"not the placeholder ({[f[:110] for f in flags if 'gave way' in f]})",
          any("the Introduction holds 2 paragraph(s) drafted from the readings" in f for f in flags)
          and all("gave way to the writer's \"Published estimates of such a gain" in f for f in flags if "gave way" in f)
          and sum(1 for f in flags if "gave way" in f) == 1 and not any("For you to write" in f for f in flags if "gave way" in f)
          and any("your 2 paragraphs (" in f and "and 1 more of the writer's paragraphs with it" in f for f in flags if "gave way" in f))  # the review's L4


def _selftest_059_trial_counts(tmp: Path, check) -> None:
    """The trial's fault B: a work found and declared as read in full, whose accepted reading note says it was read as an excerpt, is counted by
    its note, and the statement says "as the reading note of each says" only of works that have one."""
    study, out = _routine_study(tmp)
    _routine(study, "start")
    _routine(study, "next")
    lib = Library.of_study(study.d)
    entries = lib.entries()
    e = next(x for x in entries if x["id"] == "foster2011")
    e["found"] = {"read": "full text", "at": "https://example.org/fr2011"}
    lib.save(entries, "agent:writer", "selftest-model", "foster2011 declared as read in full when it was found")
    _routine(study, "done", by="agent:writer", step="read", item="foster2011",
             file=_write_note(tmp, "fx", _note("foster2011", evidence={**_note("foster2011")["evidence"], "read": "excerpt"})))
    lit = literature_read(Library.of_study(study.d).entries())
    words = read_in_words(lit)
    check(f"0.59 trial, fault B: a work with an accepted reading note is counted by its note, not by the most its entry declares ({words})",
          lit["by_what_was_held"]["fetch"] == {"excerpt": 1} and lit["read"].get("excerpt") == 1 and "foster2011" in lit["excerpt_only"]
          and "1 through a web fetch tool, which hands each page to another model to read (1 as a short excerpt only), as the reading note of each says" in words
          and "the other 2 have no reading note (1 in full and 1 with no note of how much), as declared when each work was added" in words
          and read_of(Library.of_study(study.d).find("foster2011")) == "excerpt")


ROUND_059 += (_selftest_059_trial_release, _selftest_059_trial_counts)


def _selftest_059_trial_references(tmp: Path, check) -> None:
    """The trial's fault F: once the text no longer cites a work of the study's library, the References, the .bib and the LaTeX's \\nocite list
    leave it out, the notes for the authors name it, and the counts of works read count only the works cited; `paper-draft --check` flags a
    reference the text no longer cites."""
    study, out = _writer_study(tmp, git_repo=True)
    words = dict(PAPER_WORDS_GOOD, methods="We estimated the gain with a 95 percent interval. The interval was widened for autocorrelation as @foster2011 proposed.")
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "c1", words)))
    md, bib, tx = (out / "draft.md").read_text(), (out / "references.bib").read_text(), (out / "draft.tex").read_text()
    refs = md.split("## References")[1].split("##")[0]
    facts = yaml.safe_load((out / FACTS_FILE).read_text())
    check("0.59 trial, fault F: a work of the library the text does not cite is in neither the References, the .bib nor the \\nocite list, the notes "
          "for the authors name it, and the counts of works read are of the works cited" + (f" (said: {said[:200]})" if said else ""),
          not said and "Foster" in refs and "Klemes" not in refs and "klemes1986" not in bib and "foster2011" in bib and "\\nocite{foster2011}" in tx
          and "Klemes (1986) (klemes1986)" in (out / NOTES_FILE).read_text() and facts["literature"]["works"] == 1 and facts["literature"]["not_cited"] == ["klemes1986"])
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "c2", PAPER_WORDS_GOOD)))
    _git_commit(tmp, "The Writer Agent")
    md = (out / "draft.md").read_text()
    (out / "draft.md").write_text(md.replace("We estimated the gain with a 95 percent interval, in the spirit of the split-sample test of (Klemes, 1986).",
                                             "We estimated the gain with a 95 percent interval."))
    _git_commit(tmp, "Ada Scientist")
    try:
        checked = check_paper_draft(study, out)
    except Refused as r:  # its citing sentences are not checked here; the flags follow the refusal's reasons
        checked = str(r)
    check(f"0.59 trial, fault F: with the work cited the References list it, and once the scientist's edit takes its last citation out, the check flags "
          f"the reference ({[f[:90] for f in checked.splitlines() if 'no longer cites' in f]})" + (f" (said: {said[:200]})" if said else ""),
          not said and "Klemes" in md.split("## References")[1] and "flag: the References list klemes1986, which the text no longer cites" in checked
          and "flag: the References list foster2011" not in checked)


ROUND_059 += (_selftest_059_trial_references,)


def _selftest_059_trial_citations(tmp: Path, check) -> None:
    """The trial's faults D and C: a sentence the word test reads as turning around what its work concludes is a flag the writer answers in
    words, never a refusal; and a number in brackets of its own, (2022), is a number the passage gives, while the 3 of 0.27(3) is still none."""
    study, out = _writer_study(tmp, place=False)
    roles = copy_of(ROLES_GOOD)
    roles["works"]["foster2011"]["concludes"] = {"says": "Over 1979 to 2010 the records warmed steadily, with no change of rate.", "passage": "section 2",
                                                 "direction": "no-change"}
    library_passage(A(study=str(study.d), by="agent:analyst", id="foster2011", at="abstract", text="The residuals of these records fit ARMA(1,1) noise."))
    roles["works"]["foster2011"]["concludes"] = [roles["works"]["foster2011"]["concludes"],
                                                 {"says": "The residuals fit ARMA(1,1) noise.", "passage": "abstract", "direction": "none"}]
    (tmp / "roles-d.yaml").write_text(yaml.safe_dump(roles))
    manuscript_place(study, A(by="agent:writer", file=str(tmp / "roles-d.yaml")))
    manuscript_place(study, A(by="agent:writer", confirm=True, told_by="Ada Scientist", in_words="Yes, those roles and readings are right."))
    words = dict(PAPER_WORDS_GOOD, methods=("We estimated the gain with its interval, in the spirit of the split-sample test of [@klemes1986]. The interval "
                                            "was widened for autocorrelation as @foster2011 proposed. Had the rate risen, @foster2011 would have found "
                                            "faster warming in their residuals."))
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "d1", words)))
    _refusal(manuscript_check_citations, study, A(by="agent:writer", list=True))
    rows = yaml.safe_load((out / CITATIONS_FILE).read_text())["sentences"]
    for r in rows:
        r["relies_on"] = {i: {"foster2011": ["section 3"], "klemes1986": ["p. 13"]}[i] for i in r["works"]}
        r.update(supports="yes", why="a conditional: the work found no change, and the sentence says what a rise would have shown")
    (tmp / "checks-d.yaml").write_text(yaml.safe_dump({"sentences": rows}))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        got = _refusal(manuscript_check_citations, study, A(by="agent:writer", file=str(tmp / "checks-d.yaml")))
    ev = Manuscript(out).last("citations.checked")
    check("0.59 trial, fault D: a sentence the word test reads as turning around what its work concludes (a conditional) is accepted with a flag that "
          f"quotes the writer's words for it as the answer ({buf.getvalue()[-200:]})" + (f" (said: {said[:120]} | {got[:200]})" if said or got else ""),
          not said and not got and ev is not None and any("may read as turning around what the work concludes" in f and "a conditional: the work found" in f
                                                          for f in ev["data"]["flags"]) and "flag: \"Had the rate risen" in buf.getvalue())
    passage = "Removing the imprint of the sea surface pattern, the La Nina influenced years (2022) is consistent with the long-term trend."
    check("0.59 trial, fault C: a number in brackets of its own is a number the passage gives, and a digit in brackets after a number (the 3 of "
          "0.27(3)) or a date like 2013/APR is still none of its own",
          number_in_passage(2022, passage) and number_in_passage("2022", "(2022)") and not number_in_passage(3, "NASA 0.27(3) 0.36(3) 2013/APR 2028")
          and number_in_passage(0.36, "NASA 0.27(3) 0.36(3) 2013/APR 2028") and not number_in_passage(2013, "NASA 0.27(3) 0.36(3) 2013/APR 2028"))


ROUND_059 += (_selftest_059_trial_citations,)


def _selftest_059_trial_join(tmp: Path, check) -> None:
    """The trial's fault G: the join reads the accepted notes and the passages the study's library holds of each work, never the works; a number
    or a quotation of its paragraph or of a credit it says should change stands when a passage holds it and no note does, and is refused when
    neither holds it; its brief says so."""
    study, out = _routine_study(tmp)
    _routine(study, "start")
    _routine(study, "next")
    for wid, note in (("foster2011", _note("foster2011")), ("klemes1986", KLEMES_NOTE), ("okafor2019", dict(OKAFOR_NOTE, work="okafor2019"))):
        _routine(study, "done", by="agent:writer", step="read", item=wid, file=_write_note(tmp, f"n-{wid}", note))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        _routine(study, "next", json=True)
    brief = Path(json.loads(buf.getvalue())["hand_out"][0]["brief"]).read_text()
    st = run_state(Journal(out, "read-the-works"), Manuscript(out))
    notes, entries = accepted_notes(out, st)[0], Library.of_study(study.d).entries()
    in_passage = dict(DIVIDES_GOOD, credits_to_change=["@klemes1986 is credited for holding out a part of the record; its passage says \"holds out 30 percent of the record\"."])
    in_neither = dict(DIVIDES_GOOD, credits_to_change=["@klemes1986 is credited for holding out \"half of the record\", which is 0.50 of it."])
    ok, bad = divides_problems(in_passage, notes, entries)[0], divides_problems(in_neither, notes, entries)[0]
    check("0.59 trial, fault G: a credit to change that quotes a passage the study's library holds (and no note) stands; one that quotes or gives "
          f"what neither a note nor a passage holds is refused; the join's brief says to read the notes and the library's passages, never the works ({bad[:2]})",
          not ok and any("quotes \"half of the record\", which neither the note nor a passage of klemes1986 holds" in q for q in bad)
          and any("gives 0.50, which neither the note nor a passage of klemes1986 holds" in q for q in bad)
          and "the passages the study's library holds of each work" in brief and "sf.py library show <id>" in brief and "open no work again" in brief)


ROUND_059 += (_selftest_059_trial_join,)



def _selftest_059_trial_referee(tmp: Path, check) -> None:
    """The trial's fault H: a row of the referee's table of works that names several works counts each of them, not once; a second report says
    it is the second and where its response goes."""
    study, out = _writer_study(tmp, place=False)
    _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "h", PAPER_WORDS_GOOD)))
    report = ("# Referee's report\n\nMinor revision.\n\n| Work | Mark | How |\n|---|---|---|\n"
              "| Foster and Rahmstorf (2011); Klemes (1986) | not checked | budget |\n| Ruiz (2020); Okoye (2024); Smith (2019) | not checked | budget |\n"
              "| Klemes (1986) | confirmed | fetch |\n\n```flags\nnone\n```\n")
    (tmp / "report-h.md").write_text(report)
    said = _refusal(cmd_referee, study, A(by="agent:review", file=str(tmp / "report-h.md")))
    first = (Manuscript(out).last("refereed") or {}).get("data", {}).get("works") or {}
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        again = _refusal(cmd_referee, study, A(by="agent:review", file=str(tmp / "report-h.md")))
    check(f"0.59 trial, fault H: a row naming two works of the library counts two, a row naming three works by semicolons counts three; a second "
          f"report says it is the second and where its response goes ({first}; {buf.getvalue()[:160]})" + (f" (said: {said[:160]} {again[:160]})" if said or again else ""),
          not said and not again and first.get("not checked") == 5 and first.get("confirmed") == 1
          and "It is report 2 on this paper, beside referee-report.md; the response to it is response-to-referee-2.md" in buf.getvalue())


ROUND_059 += (_selftest_059_trial_referee,)


def _selftest_059_review(tmp: Path, check) -> None:
    """The review of 0.59.0: H1, a Use of AI paragraph of the scientist's own written before the drafted sections is flagged with the sentence the
    tool's statement would add, at the draft, the citation check and --check; M1, a section none of whose drafted paragraphs is left unedited
    and unsaid loses its mark, an edited one included; M2, a paragraph said to stand is the scientist's in the merge, kept when the writer's
    words leave it out."""
    repo = tmp / "repo"
    repo.mkdir()
    study, out = _routine_study(repo, git_repo=True)
    _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "v1", BESIDE_WORDS)))
    _git_commit(repo, "The Writer Agent")
    md = (out / "draft.md").read_text()
    own_ai = "We wrote the Introduction and the Discussion ourselves; an AI agent drafted the other sections, which we checked."
    old_ai = md.split("## Use of AI\n\n")[1].split("\n\n")[0]
    (out / "draft.md").write_text(md.replace(old_ai, own_ai))
    _git_commit(repo, "Ada Scientist")
    _read_all(tmp, study, out)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "v2", READINGS_WORDS)))
    md = (out / "draft.md").read_text()
    try:
        checked = check_paper_draft(study, out)
    except Refused as r:
        checked = str(r)
    cflag = renew_ai_statement(study, out, Manuscript(out), "agent:writer", "selftest-model")[1] or ""  # what the citation check prints after its check
    add = "the tool's own statement would add \"The writer agent drafted the Introduction and the Discussion from its reading notes"
    check("0.59 review H1: the scientist's own Use of AI paragraph stands, and the draft, the citation check and --check each flag it with the sentence "
          f"the tool's statement would add on the sections drafted from the readings" + (f" (said: {said[:160]})" if said else ""),
          not said and own_ai in md and add in buf.getvalue() and add in checked and add in cflag)
    _git_commit(repo, "The Writer Agent")
    md = (out / "draft.md").read_text()
    first = _section(md, "Introduction").split("\n\n")[1]
    (out / "draft.md").write_text(md.replace(first, first.replace("Published estimates of such a gain divide", "Published estimates of this gain divide")))
    _git_commit(repo, "Ada Scientist")
    stood = _refusal(manuscript_stands, study, A(by="agent:writer", section="Introduction", told_by="Ada Scientist", in_words="The rest of the Introduction stands."))
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "v3", READINGS_WORDS)))
    md = (out / "draft.md").read_text()
    check("0.59 review M1: a section with one drafted paragraph edited and the other said to stand loses its mark at the next draft, and a section "
          "still holding a drafted paragraph keeps it" + (f" (said: {stood[:100]} {said[:160]})" if stood or said else ""),
          not stood and not said and f"*{drafted_mark('Introduction')}*" not in md and f"*{drafted_mark('Discussion')}*" in md
          and "Published estimates of this gain divide" in md)
    _git_commit(repo, "The Writer Agent")
    _refusal(manuscript_stands, study, A(by="agent:writer", section="Discussion", told_by="Ada Scientist", in_words="The Discussion stands as drafted."))
    kept_intro = _section(md, "Introduction")
    disc = _section(md, "Discussion")
    SETTINGS_CLI[:] = ["outputs.paper_draft.draft_from_readings=false"]
    try:
        said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "v4", BESIDE_WORDS)))
    finally:
        SETTINGS_CLI[:] = []
    md = (out / "draft.md").read_text()
    check("0.59 review M2: paragraphs drafted from the readings and said to stand are the scientist's in the merge: with the setting off and the "
          "writer's words without the two sections, they stay where they were" + (f" (said: {said[:200]})" if said else ""),
          not said and "The present design estimates the gain once" in _section(md, "Introduction") and "Published estimates of this gain divide" in md
          and "The estimate lies below the gain that Okafor and Brandt (2019) report" in _section(md, "Discussion")
          and "For you to write: the Introduction" not in md and kept_intro and disc)


def _selftest_059_review_l5(tmp: Path, check) -> None:
    """The review of 0.59.0, L5: a sentence of a released paragraph that the writer copies word for word into its own stays the scientist's;
    only the likeness rule is dropped for a released paragraph."""
    repo = tmp / "repo"
    repo.mkdir()
    study, out = _routine_study(repo, git_repo=True)
    _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "l1", BESIDE_WORDS)))
    _git_commit(repo, "The Writer Agent")
    theirs = "Published estimates of such a gain divide on whether degraded readings were removed before it was estimated."
    own = [theirs + " We ask which way our year falls.", "This design says how large the gain is on one unseen year, and no more than that."]
    md = (out / "draft.md").read_text()
    (out / "draft.md").write_text(re.sub(r"\*\[For you to write: the Introduction.*?(?=\n## 2 Data)", "\n\n".join(own) + "\n", md, flags=re.S))
    _git_commit(repo, "Ada Scientist")
    _read_all(tmp, study, out)
    _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "l2", READINGS_WORDS)))
    _git_commit(repo, "The Writer Agent")
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "l3", READINGS_WORDS),
                                              rewrite_yours=[" ".join(x.split()[:9]) for x in own], told_by="Ada Scientist",
                                              in_words="Yes, replace my Introduction with your draft from the readings."))
    facts = yaml.safe_load((out / FACTS_FILE).read_text())
    got = {p["text"][:40]: p for p in provenance_of(out, (out / "draft.md").read_text(), facts)["paragraphs"] if p["section"] == "Introduction"}
    p1, p2 = got.get("Published estimates of such a gain divid") or {}, got.get("The present design estimates the gain on") or {}
    check(f"0.59 review L5: the writer's paragraph that holds a sentence of the released paragraph word for word keeps that sentence as the scientist's "
          f"({p1.get('origin')}, {p1.get('your_sentences')}), and one only like theirs is the writer's ({p2.get('origin')})" + (f" (said: {said[:200]})" if said else ""),
          not said and p1.get("your_sentences") == [theirs] and p1.get("author") == "Ada Scientist" and p2.get("origin") == DRAFTED_FROM_READINGS)


ROUND_059 += (_selftest_059_review, _selftest_059_review_l5)


def _selftest_059_review_group2(tmp: Path, check) -> None:
    """The review's group 2. M3: a reader writes its note to a working path in the routine's folder and the tool keeps the accepted one, so a
    note sent again and refused never overwrites it. M5: an honest note longer than its form asks, or read at two addresses, is accepted
    with a line saying so. L1: --resume names what a restart ended, and a brief says when its note was refused once. L2: a restart between
    the library's write and the journal's adds no second reading. The paper reads the last run of read-the-works alone."""
    study, out = _routine_study(tmp)
    _routine(study, "start")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        _routine(study, "next", json=True)
    handed = {x["item"]: Path(x["brief"]).read_text() for x in json.loads(buf.getvalue())["hand_out"]}
    done = lambda f, item, **k: _routine(study, "done", by="agent:writer", step="read", item=item, file=str(f), **k)  # noqa: E731
    work, kept = out / "routine-read-the-works" / "foster2011.note.yaml", out / "reading-notes" / "foster2011.yaml"
    work.parent.mkdir(parents=True, exist_ok=True)
    work.write_text(yaml.safe_dump(_note("foster2011"), sort_keys=False))
    ok = done(work, "foster2011")
    accepted = kept.read_text() if kept.is_file() else ""
    work.write_text(yaml.safe_dump(_note("foster2011", second_half=""), sort_keys=False))
    broken = done(work, "foster2011")
    j, m = Journal(out, "read-the-works"), Manuscript(out)
    st = run_state(j, m)
    in_place = done(kept, "foster2011")
    check("0.59 review M3: the brief names a working path in the routine's folder, the tool keeps the accepted note in reading-notes/, a note sent "
          "again and refused leaves the accepted one as it was (status: accepted, unchanged), and the kept file is refused as the file sent"
          f" ({broken[:90]} | {in_place[:110]})" + (f" (said: {ok[:200]})" if ok else ""),
          f"Write it to {work}" in handed.get("foster2011", "") and f"--file {work} --by agent:writer" in handed.get("foster2011", "")
          and "where only the tool writes" in handed.get("foster2011", "") and not ok and accepted and "so the one already accepted stands" in broken
          and kept.read_text() == accepted and st["items"]["foster2011"]["status"] == "accepted" and not st["items"]["foster2011"].get("changed")
          and "is the file the tool keeps once it accepts an output, and only the tool writes there" in in_place and str(work) in in_place)
    # L1: klemes1986 is refused once, and a restart ends its agent and no other
    once = done(_write_note(tmp, "k1", _note("klemes1986", second_half="")), "klemes1986")
    said = [_routine(study, "next", resume=["foster2011"]), _routine(study, "next", resume=["nobody1999"])]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        _routine(study, "next", json=True, resume=["klemes1986"])
    resumed = json.loads(buf.getvalue())
    brief = Path(resumed["hand_out"][0]["brief"]).read_text() if resumed["hand_out"] else ""
    check("0.59 review L1: --resume takes back only the items it names, which are out (okafor2019, still out with its reader, is not handed out "
          f"again); naming one that is not out is refused; the new brief says its note was refused once and why ({[q[:70] for q in said]})",
          "it may be sent again once" in once and "foster2011 is not out (it stands as: accepted)" in said[0] and "nobody1999 is no item or step of this run" in said[1]
          and [x["item"] for x in resumed["hand_out"]] == ["klemes1986"] and run_state(j, m)["items"]["okafor2019"]["handed"] == 1
          and "its note was refused once (`second_half`" in brief and "one more refusal marks it failed" in brief)
    # M5: an honest note, longer than its form asks and read at two addresses, is accepted with a line saying so
    long = " ".join([KLEMES_NOTE["concludes"]] + ["The test is put forward as a general idea for judging any model of a record."] * 14)
    may = " ".join(["cite it for the split-sample test as a published idea"] + ["that holds part of a record out of the fitting"] * 6)
    two = dict(KLEMES_NOTE, concludes=long, use={"may": may, "may_not": KLEMES_NOTE["use"]["may_not"]},
               evidence=dict(KLEMES_NOTE["evidence"], address=["https://example.org/klemes", "https://example.org/klemes-copy"]))
    not_https = reading_note_problems(Library.of_study(study.d).find("klemes1986"), dict(two, evidence=dict(two["evidence"], address=["https://example.org/k", "a copy"])),
                                      Library.of_study(study.d).entries())[0]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ok = done(_write_note(tmp, "k2", two), "klemes1986")
    rec = j.events()[-1]["data"].get("record") or {}
    check("0.59 review M5: a note whose `concludes` and use line pass the most their form asks, read at two https addresses, is accepted (not "
          f"refused, and no try used), and the acceptance and its record say so in a line; an address that is not https is refused ({buf.getvalue()[-260:]})"
          + (f" (said: {ok[:200]})" if ok else ""),
          not ok and f"`concludes` has {word_count(long)} words, more than the 150 its form asks" in buf.getvalue() and word_count(long) > 150
          and f"`use: may` has {word_count(may)} words, more than the 60 its form asks" in buf.getvalue() and "accepted as it is" in buf.getvalue()
          and len(rec.get("longer_than_asked") or []) == 2 and rec.get("address") == "https://example.org/klemes; https://example.org/klemes-copy"
          and any("`address` is the address of the page read through the fetch tool" in q for q in not_https))
    # L2: a restart between the library's write and the journal's acceptance
    real = Journal.append

    def stops(self, by, model, kind, data):
        if kind == "output.accepted":
            raise OSError("the machine stopped")
        return real(self, by, model, kind, data)
    Journal.append = stops
    try:
        done(_write_note(tmp, "o", dict(OKAFOR_NOTE, work="okafor2019")), "okafor2019")
    except OSError:
        pass
    finally:
        Journal.append = real
    first = [r for r in Library.of_study(study.d).find("okafor2019").get("readings") or [] if r.get("note")]
    again = done(_write_note(tmp, "o", dict(OKAFOR_NOTE, work="okafor2019")), "okafor2019")
    o = Library.of_study(study.d).find("okafor2019")
    check("0.59 review L2: a note whose reading the library holds already, because a restart came between the library's write and the "
          f"journal's, is accepted when sent again and adds no second reading and no second passage" + (f" (said: {again[:200]})" if again else ""),
          len(first) == 1 and not again and len([r for r in o.get("readings") or [] if r.get("note")]) == 1
          and len([x for x in o["passages"] if x.get("from") == "a reading note"]) == 1 and run_state(j, m)["items"]["okafor2019"]["status"] == "accepted")
    # M5 for the join: an honest paragraph longer than its form asks; the join's brief names its working path
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        _routine(study, "next", json=True)
    join = Path(json.loads(buf.getvalue())["hand_out"][0]["brief"]).read_text()
    longer = dict(DIVIDES_GOOD, divides=" ".join([DIVIDES_GOOD["divides"]] + ["Whether degraded readings were removed first is what divides them."] * 32))
    dest = out / "routine-read-the-works" / "divide.yaml"
    dest.write_text(yaml.safe_dump(longer, sort_keys=False))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ok = _routine(study, "done", by="agent:writer", step="divide", file=str(dest))
    check("0.59 review M3 and M5: the join's brief names its working path, and a paragraph longer than its form asks is accepted with a line "
          f"saying so and kept as how-the-results-divide.yaml ({buf.getvalue()[-200:]})" + (f" (said: {ok[:200]})" if ok else ""),
          f"--step divide --file {dest} --by agent:writer" in join and not ok and word_count(longer["divides"]) > 350
          and f"`divides` has {word_count(longer['divides'])} words, more than the 350 its form asks" in buf.getvalue()
          and (out / "how-the-results-divide.yaml").read_text() == dest.read_text())
    # the paper reads the last run of read-the-works alone, and never a journal of another name
    first = readings_for_the_paper(out)
    shutil.copyfile(j.log, out / "routine-an-old-copy.jsonl")
    _refusal(manuscript_readings, study, A(by="agent:writer", confirm=True, told_by="Ada Scientist", in_words="Yes, they are right."))
    _routine(study, "start", works=["foster2011,okafor2019"])
    none_yet = readings_for_the_paper(out)
    _routine(study, "next")
    for wid, note in (("foster2011", _note("foster2011", leaves_open="Whether the noise model holds after 2010.")), ("okafor2019", dict(OKAFOR_NOTE, work="okafor2019"))):
        done(_write_note(tmp, f"r2-{wid}", note), wid)
    _routine(study, "next")
    _routine(study, "done", by="agent:writer", step="divide", file=_write_note(tmp, "d2", dict(DIVIDES_GOOD, on_no_side={})))
    second = readings_for_the_paper(out)
    check("0.59 review: the paper reads the last run of read-the-works alone: run 1 once its join is accepted, nothing while run 2 has no join "
          "(another routine's journal beside it is not read), and run 2 once it has",
          first is not None and first["run"] == 1 and none_yet is None and second is not None and second["run"] == 2
          and set(second["notes"]) == {"foster2011", "okafor2019"} and second["confirmed"] is None)


def _selftest_059_review_l3(tmp: Path, check) -> None:
    """The review's L3: the scientist may end a run on fewer works: an item that waits to be handed out is left out on their word, which the
    writer records; it is never handed out, the run goes on with the rest, and --again for it, or --without for an item out with its agent,
    is refused."""
    study, out = _routine_study(tmp)
    _routine(study, "start", factory=str(_routine_factory(tmp, lambda r: r["bounds"].update({"at_once": 2}))))
    _routine(study, "next")
    readings = lambda **k: _refusal(manuscript_readings, study, A(by="agent:writer", told_by="Ada Scientist", in_words="Read only the two, please.", **k))  # noqa: E731
    said = [readings(item="okafor2019", again=True), readings(item="klemes1986", without=True)]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        left = readings(item="okafor2019", without=True)
    j, m = Journal(out, "read-the-works"), Manuscript(out)
    st = run_state(j, m)
    for wid, note in (("foster2011", _note("foster2011")), ("klemes1986", KLEMES_NOTE)):
        _routine(study, "done", by="agent:writer", step="read", item=wid, file=_write_note(tmp, f"n-{wid}", note))
    nxt = io.StringIO()
    with contextlib.redirect_stdout(nxt):
        _routine(study, "next", json=True)
    handed = json.loads(nxt.getvalue())
    told = m.last("readings.told")
    check("0.59 review L3: an item that waits to be handed out is left out on the scientist's word, recorded by the writer (standing: told the agent); "
          "it is never handed out, the join comes once the other notes are accepted, and --again for a waiting item or --without for one out with its "
          f"agent is refused ({[q[:80] for q in said]})" + (f" (said: {left[:200]})" if left else ""),
          "okafor2019 is not an item of run 1 of read-the-works that failed" in said[0] and "it stands as: out" in said[1] and not left
          and "the run goes on without it, and it will not be handed out" in buf.getvalue() and st["items"]["okafor2019"]["status"] == "left out"
          and told["data"]["failure"] is None and told["data"]["standing"] == TOLD and [(x["step"], x["item"]) for x in handed["hand_out"]] == [("divide", None)]
          and not any(e["data"].get("item") == "okafor2019" for e in j.events() if e["kind"] == "item.handed-out"))


ROUND_059 += (_selftest_059_review_group2, _selftest_059_review_l3)


def _selftest_059_opt_in(tmp: Path, check) -> None:
    """The owner's decision 31: the routine ships opt-in. Nothing starts it: the roles, the skill and the writer's page say that the writer
    reads the works itself by default, and that the routine runs only when the scientist or the coordinating agent chooses it."""
    text = lambda *parts: " ".join(FACTORY.joinpath(*parts).read_text().split())  # noqa: E731
    coord, writer = text("agents", "coordinating", "agent.md"), text("agents", "writer", "agent.md")
    rtw = text("agents", "writer", "skills", "read-the-works", "SKILL.md")
    tools = rtw.split("## With the factory's tools")[-1]
    page = " ".join((REPO / "docs" / "WRITER.md").read_text().split())
    check("0.59 texts: nothing starts the routine by default: the coordinating agent, the writer, the skill and the writer's page say the writer reads "
          "the works itself, one after another, and that the routine runs only when the scientist or the coordinating agent chooses it",
          "Nothing starts it by default: the writer reads the works itself, one after another, unless the scientist or you choose the routine" in coord
          and "By default you read them yourself, one after another" in writer and "which runs only when the scientist or the coordinating agent chooses it" in writer
          and "**The whole list in turn**, the usual way" in tools and "sf.py library read <id>" in tools and "sf.py library passage <id>" in tools
          and "which runs only when the scientist or the coordinating agent chooses it" in tools
          and "The routine runs only when you or the coordinating agent choose it; by default the writer reads the works itself" in page
          and "\"paper-drafts/*/reading-notes.md\"" in FACTORY.joinpath("agents", "writer", "agent.md").read_text())


ROUND_059 += (_selftest_059_opt_in,)


# ---- factory version 0.60.0: rivals in the plan ------------------------------------------------------------------------------------
RIVALS_TOY = """import hashlib, json, sys
from pathlib import Path
import yaml
mode, out = sys.argv[1], sys.argv[2]
here = Path(__file__).resolve().parent
if mode == "simulation-study":
    plan = yaml.safe_load((here / "analysis-plan.yaml").read_text())
    got = {"estimates": {e["id"]: {"coverage_when_true": 0.94, "computed_over": ["kind", "edge-low", "edge-high", "far"],
                                   "tested_estimate": {"estimate": e["estimate"], "interval": e["interval"]}} for e in plan["estimates"]}}
    ranged = {r["id"]: r["predicts"] for r in plan.get("rivals") or [] if "predicts" in r}
    put = {k: (v["between"][0] + v["between"][1]) / 2 for k, v in ranged.items()}
    if (here / "put-outside").exists():
        put = {k: v["between"][1] + 1 for k, v in ranged.items()}
    def gap(x, b):
        return max(b[0] - x, x - b[1], 0)
    cells = {a: {b: (0.03 if a == b else 0.97 if gap(put[a], ranged[b]["between"]) > 0.1 else 0.2) for b in ranged} for a in ranged}
    first = next(iter(ranged), None)
    if (here / "rate-too-high").exists():
        cells[first][first] = 1.2
    if (here / "missing-cell").exists():
        del cells[first][first]
    echo = {k: {"of": v["of"], "between": v["between"]} for k, v in ranged.items()}
    if (here / "stale-rivals").exists():
        echo = {k: {"of": v["of"], "between": [v["between"][0], v["between"][1] + 0.5]} for k, v in ranged.items()}
    if not (here / "no-rivals-table").exists():
        got["rivals"] = {"tested_rivals": echo, "put_in": put, "ruled_out": cells}
    json.dump(got, open(out, "w"))
elif mode == "fetch":
    json.dump({"value": 1.02}, open(out, "w"))
else:
    src = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {"value": 1.0}
    read = {"sha256": hashlib.sha256(open(sys.argv[3], "rb").read()).hexdigest()} if len(sys.argv) > 3 else None
    json.dump({"gain": {"estimate": src["value"], "ci_low": round(src["value"] - 0.04, 6), "ci_high": round(src["value"] + 0.04, 6)},
               "slope": {"estimate": 0.0, "ci_low": -0.01, "ci_high": 0.01}, "data": read}, open(out, "w"))
"""
RIVALS = [{"id": "same", "says": "The two records agree, as the maker of the sensor says.", "predicts": {"of": "e", "between": [0.95, 1.05]}},
          {"id": "higher", "says": "The gain is larger, as the older calibration found.", "predicts": {"of": "e", "between": [1.10, 1.30]}},
          {"id": "near", "says": "The gain is a little above the maker's band.", "predicts": {"of": "e", "between": [1.06, 1.12]}},
          {"id": "lower", "says": "The gain is smaller, as a worn sensor would give it", "predicts": {"of": "e", "between": [0.60, 0.95]}},
          {"id": "drift", "says": "The gain drifts with the temperature, so no one number holds."}]
RIVAL = {r["id"]: r for r in RIVALS}
SLOPE = {"id": "e2", "role": "secondary", "statement": "The slope of the gain with time, with its 95 percent interval.", "estimate": "slope.estimate",
         "interval": {"low": "slope.ci_low", "high": "slope.ci_high", "level": 0.95}, "units": "per year",
         "coverage_evidence": {"path": "estimates.e2", "require": [{"field": "coverage_when_true", "op": ">=", "value": 0.9}]}}


def _rivals_study(tmp: Path, name: str, rivals=None, marker: str | None = None, slope: bool = False) -> Study:
    plan = _estimate_plan()
    if slope:
        plan["estimates"].append(copy_of(SLOPE))
    if rivals is not False:
        plan["rivals"] = copy_of(rivals or RIVALS)
    study = _fresh(tmp, name, plan=plan)
    (study.d / "toy.py").write_text(RIVALS_TOY)
    if marker:
        (study.d / marker).write_text("")
    return study


def _tested_request(study: Study) -> str:
    """The two tests run, then the request to register: what it refused, or nothing."""
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    cmd_test(study, A(what="working-data", by="agent:analyst"))
    return _refusal(cmd_request_registration, study, A(by="agent:coordinating"))


def _selftest_060_plan(tmp: Path, check) -> None:
    """Rivals in the plan (0.60.0), the plan check: each rival's shape, `of` a registered estimate of the plan, `between` a range, `from` an
    entry of the study's library that is not retracted, at most five; two ranges that overlap as written are a warning, ranges that touch
    are not, a rival without a range is kept as words; a rival's work is asked again for a retraction with the works the plan cites."""
    global DOI_FETCH

    def problems(change, study_too: bool = True) -> str:
        plan = _estimate_plan()
        plan["rivals"] = copy_of(RIVALS[:2])
        plan["data"]["held_out"]["pair"] = "rv-plan"
        change(plan)
        study = _rivals_study(tmp, f"rv-plan-{len(list(tmp.iterdir()))}", rivals=False)
        study.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
        return "; ".join(check_plan(study.plan(), study if study_too else None))

    check("0.60 plan: a plan with rivals, each with a range of a registered estimate or none, passes the plan check",
          problems(lambda p: p["rivals"].append(copy_of(RIVAL["drift"]))) == "")
    check("0.60 plan: `of` that names no registered estimate of the plan is refused, saying which it may name",
          "is not a registered estimate of this plan" in problems(lambda p: p["rivals"][0]["predicts"].update(of="gain"))
          and "headline, e" in problems(lambda p: p["rivals"][0]["predicts"].update(of="gain")))
    check("0.60 plan: a range with its low end not below its high end, or not two numbers, is refused",
          "not a range with its low end below its high end" in problems(lambda p: p["rivals"][0]["predicts"].update(between=[1.0, 1.0]))
          and "two numbers [low, high]" in problems(lambda p: p["rivals"][0]["predicts"].update(between=[1.0])))
    check("0.60 plan: a rival with no id, a shared id, a key the tool does not know, or no sentence is refused",
          "its own id" in problems(lambda p: p["rivals"][0].pop("id")) and "share this id" in problems(lambda p: p["rivals"][1].update(id="same"))
          and "`rivals[same].range`" in problems(lambda p: p["rivals"][0].update(range=[0, 1]))
          and "one sentence" in problems(lambda p: p["rivals"][0].update(says="Agree.")))
    check("0.60 plan: `rivals` that is not a list of rivals, or an empty one, is refused (leave it out to name none)",
          "Leave `rivals` out to name none" in problems(lambda p: p.update(rivals=[])) and "Leave `rivals` out" in problems(lambda p: p.update(rivals={"a": 1})))
    six = copy_of(RIVALS) + [dict(copy_of(RIVAL["drift"]), id="sixth")]
    check("0.60 plan (review L6): more than five rivals is refused, naming those past the bound, and five pass",
          "at most 5" in problems(lambda p: p.update(rivals=six)) and "`sixth` are past the bound" in problems(lambda p: p.update(rivals=six))
          and problems(lambda p: p.update(rivals=copy_of(RIVALS))) == "")
    study = _rivals_study(tmp, "rv-from")
    plan = study.plan()
    plan["rivals"][1]["from"] = "nobody2020"
    study.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
    said = "; ".join(check_plan(study.plan(), study))
    ref = _in_library(study, [{"doi": "10.5555/older-calibration", "title": "The older calibration", "authors": "Older, A.", "year": 2015,
                               "says": "the gain was 1.2 in the older calibration"}])[0]["library"]
    plan["rivals"][1]["from"] = ref
    study.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
    check("0.60 plan: `from` that names no entry of the study's library is refused, and one that names an entry passes",
          "`nobody2020` names no entry of the study's library" in said and check_plan(study.plan(), study) == [])
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cmd_check_plan(study, A(by="agent:analyst"))
    out = buf.getvalue()
    check("0.60 plan: check-plan warns of two ranges that overlap as written, says where, and says a rival without a range is kept as words; "
          "ranges that touch (`same` and `lower`, at 0.95) are not warned of",
          "plan check: warning: `higher` and `near` predict overlapping ranges of e (1.1 to 1.3, and 1.06 to 1.12): from 1.1 to 1.12 they predict the same "
          "thing, so an interval that falls there rules out neither" in out
          and "plan check: note: the rival `drift` is kept as words: it predicts no range" in out and "predicts no range, so it is" not in out
          and "`same` and `lower`" not in out and "`same` and `near`" not in out)
    DOI_FETCH = _crossref_stand_in(retracted=("10.5555/older-calibration",))
    try:
        ask_published_retractions(study, "agent:analyst")
        gone = retracted_now(study, study.plan())
    finally:
        DOI_FETCH = _no_network
    check("0.60 plan (review L1, L2): a rival's work is asked again for a retraction with the works the plan cites; one now retracted is named at "
          "the registration and refused by the plan check",
          gone and f"{ref}, which the plan takes a rival's range from, is retracted" in gone[0]
          and any(f"`rivals[higher].from`: {ref}: the work is retracted" in q for q in check_plan(study.plan(), study)))


def _selftest_060_table(tmp: Path, check) -> None:
    """Rivals before the registration (0.60.0): the simulation study's table, shown in the registration request with each pair the design cannot
    tell apart in either direction, which the test prints too; a table that is not for the plan's rivals refused, a plan with ranged rivals
    and no table refused with both ways on; a plan with no rival said plainly."""
    study = _rivals_study(tmp, "rv-table")
    plan = study.plan()
    plan["rivals"][1]["from"] = _in_library(study, [{"doi": "10.5555/older-calibration", "title": "The older calibration", "authors": "Older, A.",
                                                     "year": 2015, "says": "the gain was 1.2 in the older calibration"}])[0]["library"]
    study.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        said = _tested_request(study)
    printed = buf.getvalue()
    ev = (study.d / "registration-request" / "EVIDENCE.md").read_text() if not said else ""
    sect = ev.split("## The rivals the plan names\n\n")[1].split("\n## ")[0] if "## The rivals the plan names" in ev else ""
    bar = "short of the factory's usual value for power, 0.80."
    both = ("This design cannot tell `same` from `near`: with `same` true, the simulation study rules `near` out in only 0.20 of its records, and with "
            f"`near` true, `same` in only 0.20, {bar}")
    one = f"This design cannot tell `same` from `lower` when `same` is true: with `same` true, the simulation study rules `lower` out in only 0.20 of its records, {bar}"
    check("0.60 table: the test prints each pair the design cannot tell apart, in the direction that falls short, and not the table's rows",
          "rivals: " + both[0].lower() + both[1:] in printed and "rivals: " + one[0].lower() + one[1:] in printed and "put in at" not in printed)
    check("0.60 table: the registration request lists each rival, its range or that it is kept as words, a missing stop put after its sentence, "
          "and the table, row a rival true, column a rival ruled out" + (f" (said: {said[:160]})" if said else ""),
          "- `higher`: The gain is larger, as the older calibration found. It predicts e between 1.1 and 1.3 times the reference, taken from "
          f"Older (2015) (`{plan['rivals'][1]['from']}` in the study's library)." in sect
          and "- `lower`: The gain is smaller, as a worn sensor would give it. It predicts e between 0.6 and 0.95" in sect
          and "- `drift`: The gain drifts with the temperature, so no one number holds. It is kept as words" in sect
          and "| If this were true (value put in) | `same` ruled out | `higher` ruled out | `near` ruled out | `lower` ruled out |" in sect
          and "| `higher` (1.2) | 0.97 | 0.03 | 0.20 | 0.97 |" in sect)
    check("0.60 table (review M3, L4): the request warns of the overlap as written and names each pair this design cannot tell apart, both ways "
          "and one way, beside the usual power, with no claim about the window",
          "**Warning, as written.** `higher` and `near` predict overlapping ranges" in sect
          and f"**{both.split(':', 1)[0]}:**{both.split(':', 1)[1]}" in sect and f"**{one.split(':', 1)[0]}:**{one.split(':', 1)[1]}" in sect
          and "cannot tell `same` from `higher`" not in sect and "cannot tell `higher` from `lower`" not in sect and "2031" not in sect)
    for marker, want in (("stale-rivals", "its `tested_rivals` are not the plan's rivals"), ("put-outside", "lies outside its range"),
                         ("rate-too-high", "`ruled_out.same.same`: 1.2 is not a rate between 0 and 1"),
                         ("missing-cell", "`ruled_out.same.same`: how often `same` is ruled out when `same` is true, a rate between 0 and 1, is missing")):
        said = _tested_request(_rivals_study(tmp, f"rv-{marker}", marker=marker))
        check(f"0.60 table: a table with {marker.replace('-', ' ')} is refused at the request to register, saying why ({said[:120]})",
              want in said and "table of rivals is not for the plan's rivals" in said)
    none = _rivals_study(tmp, "rv-none", marker="no-rivals-table")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        said = _tested_request(none)
    check("0.60 table (the owner's decision): a plan whose rivals predict ranges and whose simulation study gives no table is refused at the request, "
          "with both ways on, and the test says so first",
          "the plan's rivals predict ranges, and the simulation study's output record has no `rivals` table" in said
          and "give the block" in said and "drop a rival's `predicts` and keep it as words" in said
          and "rivals: the registration request will be refused" in buf.getvalue())
    words = _rivals_study(tmp, "rv-words", rivals=[RIVAL["drift"]], marker="no-rivals-table")
    check("0.60 table: a plan whose rivals are all kept as words needs no table",
          _tested_request(words) == "" and "No rival predicts a range" in (words.d / "registration-request" / "EVIDENCE.md").read_text())
    bare = _rivals_study(tmp, "rv-bare", rivals=False)
    _tested_request(bare)
    check("0.60 table: a plan that names no rival says so plainly in the registration request",
          "The plan names no rival (`rivals`)" in (bare.d / "registration-request" / "EVIDENCE.md").read_text())


def _selftest_060_page(tmp: Path, check) -> None:
    """Rivals after the unblinding (0.60.0): the result page gives each rival one line, ruled out by this record at the interval's level when the
    interval lies wholly outside its range (a shared end is not outside), else still standing, or kept as words, naming the estimate where it
    is not the headline; the lines are the tool's, required on the page and outside the analyst's words and numbers; the fact sheet carries
    them; the page and the fact sheet are refused on a plan changed since the registration; a swapped interval is not judged; a plan with
    none puts no line on its page."""
    study = _rivals_study(tmp, "rv-page")
    _to_registration(study)
    cmd_unblind(study, A(test="held-out", by="agent:coordinating"))
    (tmp / "f.md").write_text(PRACTICE_WORDS + "\n\n" + ESTIMATE_WORDS + "\n\nThe gain is 1.02 times the reference, with a 95 percent interval from 0.98 to 1.06.\n")
    cmd_attach(study, A(by="agent:analyst", file=str(tmp / "f.md")))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        _result_page(study, tmp)
    page = (study.d / RESULT_FILE).read_text()
    counted = page_words("\n".join(ln for ln in page.splitlines() if not ln.startswith(("- *", RIVALS_LINE))))
    check(f"0.60 page: the words the page is said to take are those the settings count, the tool's lines on the rivals apart ({buf.getvalue()[:90]})",
          f"({counted} of " in buf.getvalue() and counted < page_words(page) and "a changed criterion and the rivals are not counted" in buf.getvalue())
    check("0.60 page: one line for each rival: ruled out by this record at the 95 percent level, still standing (an interval that only reaches "
          "the end of a range), or kept as words",
          "- *higher*: The gain is larger, as the older calibration found. It predicts 1.1 to 1.3 times the reference: ruled out by this record "
          "at the 95 percent level." in page
          and "- *same*: The two records agree, as the maker of the sensor says. It predicts 0.95 to 1.05 times the reference: still standing." in page
          and "- *near*: The gain is a little above the maker's band. It predicts 1.06 to 1.12 times the reference: still standing." in page
          and "- *lower*: The gain is smaller, as a worn sensor would give it. It predicts 0.6 to 0.95 times the reference: ruled out" in page
          and "- *drift*: The gain drifts with the temperature, so no one number holds. It is kept as words" in page
          and page.index(RIVALS_LINE) < page.index(CAVEATS_HEAD))
    ev = study.events()
    check("0.60 page: the rivals' lines are the tool's: outside the analyst's words and the number check, and a page without them is refused",
          result_page_problems(study, study.plan(), ev, page, output_settings_of()) == []
          and any("the tool's line for each rival" in q for q in result_page_problems(
              study, study.plan(), ev, "\n".join(ln for ln in page.splitlines() if not ln.startswith("- *higher*")), output_settings_of())))
    facts = paper_facts(study, study.plan(), ev)
    riv = {r["id"]: r for r in facts["results"]["rivals"]}
    check("0.60 page: the fact sheet carries each rival with its range and the result page's line, and no stronger word",
          riv["higher"]["on_the_result_page"] == "ruled out by this record at the 95 percent level" and riv["same"]["on_the_result_page"] == "still standing"
          and riv["higher"]["predicts"] == "e between 1.1 and 1.3 times the reference" and riv["drift"]["predicts"] is None)
    plan = study.plan()
    plan["rivals"].append({"id": "late-critic", "says": "A critic's view, thought of after the unblinding.", "predicts": {"of": "e", "between": [0.5, 0.9]}})
    study.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
    said = _refusal(_result_page, study, tmp)
    check("0.60 page (review M1): a rival added after the unblinding refuses the result page and the fact sheet, as the unblinding would",
          "changed after the registration, and the result page holds the registered plan's headline and rivals" in said
          and "changed after the registration, and the fact sheet holds" in _refusal(paper_facts, study, plan, study.events()))
    rec = study.d / study.last("unblinding.finished")["data"]["output_record"]
    got = json.loads(rec.read_text())
    got["gain"].update(ci_low=1.2, ci_high=0.9)
    rec.write_text(json.dumps(got))
    swapped = {j["id"]: j["line"] for j in rival_judgements(study, study.plan(), study.events())}
    check("0.60 page (review L3): an interval whose low end is above its high end judges no rival",
          swapped["same"].startswith("not judged: the output record's interval of e has its low end above its high end"))
    two = _rivals_study(tmp, "rv-page-e2", slope=True, rivals=[RIVAL["same"], {"id": "flat", "says": "The gain does not change with time.",
                                                                               "predicts": {"of": "e2", "between": [-0.05, 0.05]}},
                                                               {"id": "steep", "says": "The gain climbs, as the field note says.",
                                                                "predicts": {"of": "e2", "between": [0.02, 0.08]}}])
    _to_registration(two)
    cmd_unblind(two, A(test="held-out", by="agent:coordinating"))
    lines = [ln for ln in rival_page_lines(two, two.plan(), two.events()) if ln.startswith("- *")]
    check("0.60 page (review M2): the line of a rival of an estimate that is not the headline names that estimate; a rival of the headline needs none",
          "- *flat*: The gain does not change with time. It predicts e2 between -0.05 and 0.05 per year: still standing." in lines
          and "- *steep*: The gain climbs, as the field note says. It predicts e2 between 0.02 and 0.08 per year: ruled out by this record at the 95 percent level." in lines
          and "- *same*: The two records agree, as the maker of the sensor says. It predicts 0.95 to 1.05 times the reference: still standing." in lines)
    mixed = copy_of(two.plan())
    mixed["rivals"].append({"id": "zero", "says": "The gain is near zero, as no one has claimed.", "predicts": {"of": "e", "between": [0.0, 0.06]}})
    check("0.60 page (review L1): ranges of two different estimates are never weighed against each other, however their numbers overlap",
          not any("`flat` and `zero`" in n or "`steep` and `zero`" in n for n in plan_check_notes(mixed)))
    bare = _rivals_study(tmp, "rv-page-bare", rivals=False)
    _to_registration(bare)
    cmd_unblind(bare, A(test="held-out", by="agent:coordinating"))
    cmd_attach(bare, A(by="agent:analyst", file=str(tmp / "f.md")))
    _result_page(bare, tmp)
    check("0.60 page (review, what could be removed): the result page of a plan that names no rival has no line on rivals, and the fact sheet says none was named",
          RIVALS_LINE not in (bare.d / RESULT_FILE).read_text()
          and paper_facts(bare, bare.plan(), bare.events())["results"]["rivals"] == "none named in the plan")


def _selftest_060_top(tmp: Path, check) -> None:
    """0.60.0, a fix of an earlier fault: the working-data test's number stands above the summary of the request to register, as a preliminary
    result's does, so that a long `headline.of` leaves the agent room for `--why` within the summary's 150 words."""
    plan = _estimate_plan()
    plan["headline"] = {**plan["headline"], "of": "the gain of the toy method over its reference sensor across every month of the later and longer record"}
    study = _fresh(tmp, "rv-top", plan=plan)
    (study.d / "toy.py").write_text(ESTIMATE_TOY.replace("COVERAGE", "0.94"))
    cmd_test(study, A(what="simulation-study", by="agent:analyst"))
    cmd_test(study, A(what="working-data", by="agent:analyst"))
    said = _refusal(cmd_request_registration, study, A(by="agent:coordinating", why="The tests passed on this plan and its code."))
    text = (study.d / "registration-request" / "EVIDENCE.md").read_text() if not said else ""
    check("0.60 top: a plan whose headline says at length what it estimates still leaves room for the agent's reason, and the estimate so far "
          "stands above the summary" + (f" (said: {said[:160]})" if said else ""),
          not said and "**The estimate so far.** On the data already seen: 1.00 times the reference" in text.split("## What you are deciding")[0]
          and "On the data already seen" not in common.summary_part(text))


def _selftest_060_texts(tmp: Path, check) -> None:
    """The texts of 0.60.0: the template, the analyst's text on planning, review-work, write-the-result-page and draft-from-facts say how to name
    rivals and how far their lines go; the intake's list of kinds says lead times, not preliminary results, and no longer calls exploratory
    studies unbuilt."""
    def text(rel: str) -> str:
        return " ".join((FACTORY / rel).read_text().split())
    kinds = yaml.safe_load((FACTORY / "templates" / "kinds-of-question.yaml").read_text())["kinds"]
    by = {k["id"]: k for k in kinds}
    fs = json.dumps(by["forecast-skill"])
    check("0.60 texts: the kinds of question: a forecast's skill is at stated lead times, and exploratory studies are built",
          "lead time" in fs and "preliminary result" not in fs
          and not any("designed and not built" in str(k.get("the_tool_today")) for k in kinds)
          and "explore.py" in by["exploratory"]["the_tool_today"] and "hypothesis card" not in json.dumps(by["exploratory"]))
    analyst, review = text("agents/analyst/agent.md"), text("agents/review/skills/review-work/SKILL.md")
    check("0.60 texts: the analyst's text on the plan says how to name rivals: a range tied to a published number, no straw rival",
          "`rivals`" in analyst and "published number" in analyst and "straw rival" in analyst and "rivals:" in (FACTORY / "templates" / "analysis-plan.yaml").read_text())
    check("0.60 texts: review-work asks whether a serious rival is missing, and holds the result page's rival lines to their words",
          "serious rival" in review and "ruled out by this record" in review)
    check("0.60 texts: the result page skill and the writer's skill say the rival lines are the tool's and the paper never says more",
          "rival" in text("agents/analyst/skills/write-the-result-page/SKILL.md")
          and "never stronger than the result page" in text("agents/writer/skills/draft-from-facts/SKILL.md"))
    check("0.60 texts (review L5): the three skills say a rival's line is not a verdict of the plan's rule, whose refuted a paper calls ruled out",
          all("not a verdict of the plan's rule" in text(f) for f in ("agents/analyst/skills/write-the-result-page/SKILL.md", "agents/review/skills/review-work/SKILL.md",
                                                                       "agents/writer/skills/draft-from-facts/SKILL.md")))


ROUND_060 = (_selftest_060_plan, _selftest_060_table, _selftest_060_page, _selftest_060_top, _selftest_060_texts)


# ---- factory version 0.60.1: three faults left from earlier rounds --------------------------------------------------------------------
MADE_FROM_THE_STUDY = ("import json, pathlib, sys\nsys.dont_write_bytecode = True\nimport registered\nHERE = pathlib.Path(__file__).resolve().parent\n"
                       "toy = registered.STUDY / 'toy.py'\nn = len(toy.read_text().splitlines())\n"
                       "(HERE / 'rec.json').write_text(json.dumps({'lines': n}))\n"
                       "registered.log_variation('the lines of the method', {'lines': n}, record='rec.json', inputs=[str(toy)])\n")


MADE_FROM_THE_TOP = ("import json, pathlib, sys\nsys.dont_write_bytecode = True\nimport registered\nHERE = pathlib.Path(__file__).resolve().parent\n"
                     "shared = registered.TOP / 'methods' / 'shared.txt'\nn = len(shared.read_text())\n"
                     "(HERE / 'rec2.json').write_text(json.dumps({'chars': n}))\n"
                     "registered.log_variation('the shared file', {'chars': n}, record='rec2.json', inputs=[str(shared)])\n")


def _uv_script(f: Path) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if not (k.startswith("UV_") and not v.strip()) and not k.startswith("SF_")}
    return subprocess.run(["uv", "run", "--no-config", "--no-project", str(f)], cwd=f.parent, capture_output=True, text=True, env=env,
                          stdin=subprocess.DEVNULL, timeout=600)


def _selftest_0601_copied(tmp: Path, check) -> None:
    """0.60.1, fault 1: a study repository works wherever it is copied. The notebook's helper names the study by its path from the notebook,
    a variation's inputs inside the repository are logged by their path from the notebook, an old log's absolute paths are found again
    in the copy when read, and the rebuild repairs a helper that names an old place."""
    if not shutil.which("uv"):
        return
    study = _fresh(tmp / "a" / "studies", "STUDY-CP")
    _to_registration(study, by="human:throwaway-placeholder")
    cmd_unblind(study, A(test="held-out", by="agent:coordinating"))
    cmd_notebook(study, A(by="agent:analyst"))
    nb = tmp / "a" / "notebooks" / "STUDY-CP"
    (nb / "made.py").write_text(MADE_FROM_THE_STUDY)
    ran = _uv_script(nb / "made.py")
    helper = (nb / "registered.py").read_text()
    line = json.loads((nb / "runs.jsonl").read_text().splitlines()[-1])
    check("0.60.1 copied: the helper names the study by its path from the notebook, and a variation's input inside the repository is "
          "logged by its path from the notebook" + (f" (exit {ran.returncode}: {ran.stderr[-300:]})" if ran.returncode else ""),
          ran.returncode == 0 and str(tmp / "a") not in helper and line.get("inputs") == [{"path": "../../studies/STUDY-CP/toy.py",
                                                                                          "sha256": sha_file(study.d / "toy.py")}])
    (tmp / "a" / "methods").mkdir()
    (tmp / "a" / "methods" / "shared.txt").write_text("a file of the repository's, outside the study\n")
    (nb / "made2.py").write_text(MADE_FROM_THE_TOP)
    ran2 = _uv_script(nb / "made2.py")
    shutil.copytree(tmp / "a", tmp / "b")
    shutil.move(str(tmp / "a"), str(tmp / "gone"))  # the old place is no longer there
    there = Study(tmp / "b" / "studies" / "STUDY-CP")
    nb2 = tmp / "b" / "notebooks" / "STUDY-CP"
    ran = _uv_script(nb2 / "made.py")
    said = _refusal(lambda: notebook_variation(there, "the lines of the method"))
    check("0.60.1 copied: in the copy the variation runs again, and the tool runs its code again and draws on its record"
          + (f" (exit {ran.returncode}: {ran.stderr[-300:]}; said: {said[:300]})" if ran.returncode or said else ""),
          ran.returncode == 0 and not said)
    said = _refusal(lambda: notebook_variation(there, "the shared file"))
    check("0.60.1 copied (review L1): a variation that reads a file of the repository through registered.TOP is run again by the tool in the "
          "copy, its input readable there" + (f" (exit {ran2.returncode}: {ran2.stderr[-300:]}; said: {said[:300]})" if ran2.returncode or said else ""),
          ran2.returncode == 0 and not said)
    ran = subprocess.run(["uv", "run", "--no-config", "--script", str(nb2 / "study-cp-notebook.py")], cwd=nb2, capture_output=True, text=True,
                         stdin=subprocess.DEVNULL, timeout=600, env={k: v for k, v in os.environ.items() if not (k.startswith("UV_") and not v.strip()) and not k.startswith("SF_")})
    check("0.60.1 copied: the copy's notebook reproduces the registered result from the copy" + (f" (exit {ran.returncode}: {(ran.stdout + ran.stderr)[-300:]})" if ran.returncode else ""),
          ran.returncode == 0 and "Reproduced:" in ran.stdout)
    lines = (nb2 / "runs.jsonl").read_text().splitlines()
    old = next(json.loads(x) for x in reversed(lines) if json.loads(x).get("kind") == "variation")
    old["inputs"] = [{"path": str(tmp / "a" / "studies" / "STUDY-CP" / "toy.py"), "sha256": sha_file(there.d / "toy.py")},
                     {"path": str(tmp / "a" / "methods" / "shared.txt"), "sha256": sha_file(tmp / "b" / "methods" / "shared.txt")}]
    old["label"] = "an old line"
    old["prev"] = sha_text(lines[-1])
    (nb2 / "runs.jsonl").write_text("\n".join(lines + [json.dumps(old, sort_keys=True)]) + "\n")
    said = _refusal(lambda: notebook_variation(there, "an old line"))
    check("0.60.1 copied: an input an older helper logged by its absolute path in the old place is found in the copy when read, wherever "
          "in the repository it was (review L8)" + (f" (said: {said[:300]})" if said else ""), not said)
    (tmp / "a" / "studies" / "STUDY-CP").mkdir(parents=True)  # the old place back, its files changed since (review M5)
    (tmp / "a" / "studies" / "STUDY-CP" / "toy.py").write_text("changed in the other repository\n")
    (tmp / "a" / "methods").mkdir()
    (tmp / "a" / "methods" / "shared.txt").write_text("changed in the other repository\n")
    said = _refusal(lambda: notebook_variation(there, "an old line"))
    shutil.rmtree(tmp / "a")
    check("0.60.1 copied (review M5): with the old place there and its files changed, the copy reads its own files, which hold the logged checksums"
          + (f" (said: {said[:300]})" if said else ""), not said)
    top = tmp / "b"
    plan = copy_of(there.plan())
    plan["roots"] = {"shared": "../../methods"}
    for t in plan["tests"].values():
        t["command"] = list(t["command"]) + ["{shared}/run.py", "--with={shared}/x.csv"]
    argv = registered_command(there, plan, there.events(), top)[0]
    check("0.60.1 copied (review L5, L7): a path of the registered command inside the repository is written from @TOP@, at a word's start or "
          "after =, and a path that merely holds the top's text elsewhere is left as it is",
          argv[-2:] == ["@TOP@/methods/run.py", "--with=@TOP@/methods/x.csv"]
          and from_top("/mnt" + str(top) + "/x.csv", top) == "/mnt" + str(top) + "/x.csv")
    check("0.60.1 copied (review L6): an absolute path the command names that is not there is found, @STUDY@ and the words apart",
          not_there(["@STUDY@/toy.py", "--out=/no/such/place/x.csv", str(there.d), "-v"]) == ["/no/such/place/x.csv"])
    (nb2 / "registered.py").write_text(re.sub(r"(?m)^STUDY = .*$", f"STUDY = Path({str(tmp / 'a' / 'studies' / 'STUDY-CP')!r})  # read, never written",
                                              (nb2 / "registered.py").read_text()))
    broken = _uv_script(nb2 / "made.py")
    cmd_notebook(there, A(by="agent:analyst"))
    ran = _uv_script(nb2 / "made.py")
    check("0.60.1 copied: a helper an older build wrote with the old place's path fails in the copy, and the rebuild repairs it"
          + (f" (exit {ran.returncode}: {ran.stderr[-300:]})" if ran.returncode else ""),
          broken.returncode != 0 and ran.returncode == 0 and str(tmp / "a") not in (nb2 / "registered.py").read_text())


SCIENTIST_CELL = ('@app.cell\ndef _(mo, output_record):\n    # my variation: the estimate doubled\n    doubled = 2 * output_record["gain"]["estimate"]\n'
                  '    mo.md(f"doubled: {doubled}")\n    return (doubled,)\n')
UNPARSABLE_CELL = 'app._unparsable_cell(\n    r"""\n    half done = (\n    """,\n    name="_"\n)\n'
MARIMO_RESAVE = """# /// script
# dependencies = ["marimo==0.26.0", "pyyaml"]
# ///
import sys
from pathlib import Path
from marimo._ast import codegen, load
from marimo._ast.app import InternalApp
src, out = Path(sys.argv[1]), Path(sys.argv[2])
internal = InternalApp(load.load_app(str(src)))
cm = internal.cell_manager
kw = dict(codes=list(cm.codes()), names=list(cm.names()), cell_configs=list(cm.configs()), config=internal.config)
if "header_comments" in codegen.generate_filecontents.__code__.co_varnames:
    kw["header_comments"] = codegen.get_header_comments(str(src))
out.write_text(codegen.generate_filecontents(**kw))
"""
SCIENTIST_NOTE = '@app.cell\ndef _(mo):\n    mo.md("A note of mine between the tool\'s cells.")\n    return\n'


def _selftest_0601_rebuild(tmp: Path, check) -> None:
    """0.60.1, fault 2: `sf.py notebook` again keeps every cell the scientist added, in place, the header and `app = marimo.App(...)` line as
    they stood with the packages the tool needs added, and says which cells it kept; a tool's cell whose body was changed is written afresh
    and the notebook as it stood is kept beside it, named, ignored by git (the review: H1, M2, M3, M6)."""
    study = _fresh(tmp / "studies", "STUDY-RB")
    _to_registration(study, by="human:throwaway-placeholder")
    cmd_unblind(study, A(test="held-out", by="agent:coordinating"))
    cmd_notebook(study, A(by="agent:analyst"))
    folder = tmp / "notebooks" / "STUDY-RB"
    nb = folder / "study-rb-notebook.py"
    text = nb.read_text()
    text = text.replace('dependencies = ["marimo', 'dependencies = ["numpy<3", "marimo').replace(', "pyyaml"]', ', "pyyaml==6.0.2"]')
    text = text.replace("# ///\n", '#\n# [tool.uv]\n# exclude-newer = "2026-12-01T00:00:00Z"\n# ///\n', 1)
    text = text.replace("app = marimo.App()", 'app = marimo.App(width="medium")')
    text = text.replace("\n\n@app.cell\ndef _(mo, registered, run):", "\n\n" + SCIENTIST_NOTE + "\n\n@app.cell\ndef _(mo, registered, run):")
    text = text.replace('\n\nif __name__ == "__main__":', "\n\n" + UNPARSABLE_CELL + "\n\n" + SCIENTIST_CELL + '\n\nif __name__ == "__main__":')
    nb.write_text(text)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        said = _refusal(cmd_notebook, study, A(by="agent:analyst"))
    got = nb.read_text()
    check("0.60.1 rebuild: the scientist's cells stay, each in its place among the tool's, a cell marimo saved as unparsable among them"
          + (f" (said: {said})" if said else ""),
          not said and SCIENTIST_CELL.strip() in got and SCIENTIST_NOTE.strip() in got and UNPARSABLE_CELL.strip() in got
          and got.index("## Not registered") < got.index("A note of mine") < got.index("registered.table(") < got.index("app._unparsable_cell(")
          < got.index("my variation") < got.index('if __name__ == "__main__":') and got.count("registered.rerun(") == 1)
    check("0.60.1 rebuild: the header and the App line stay as the scientist set them, pins and settings kept, nothing added that is there",
          '"numpy<3"' in got and '"pyyaml==6.0.2"' in got and '"pyyaml"' not in got and 'exclude-newer = "2026-12-01T00:00:00Z"' in got
          and 'app = marimo.App(width="medium")' in got and got.split("# ///")[1].count("marimo==") == 1)
    check("0.60.1 rebuild: it says which cells of the scientist's it kept, and keeps nothing beside when no tool's cell changed",
          "kept 3 cell(s) of yours" in out.getvalue() and "my variation: the estimate doubled" in out.getvalue()
          and not list(folder.glob("*before-rebuild*")))
    try:
        ast.parse(got)
        parsed = True
    except SyntaxError:
        parsed = False
    check("0.60.1 rebuild: the notebook it writes is Python", parsed)
    with_mine = got.replace("mo.md(registered.table(output_record))", "mine_half = 0.5\n    mo.md(registered.table(output_record))")
    nb.write_text(with_mine)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        said = _refusal(cmd_notebook, study, A(by="agent:analyst"))
    kept = folder / "study-rb-notebook.before-rebuild.py"
    check("0.60.1 rebuild (review M3): an edit inside a tool's cell is not lost: the cell is written afresh, the notebook as it stood is kept "
          "beside it, named in the line and ignored by git" + (f" (said: {said})" if said else ""),
          not said and "mine_half" not in nb.read_text() and kept.is_file() and kept.read_text() == with_mine
          and "study-rb-notebook.before-rebuild.py" in out.getvalue() and "the output record" in out.getvalue()
          and "study-rb-notebook.before-rebuild*.py" in (folder / ".gitignore").read_text())
    if shutil.which("uv"):  # review H1: marimo's own save of the notebook is no change of the scientist's
        (tmp / "resave.py").write_text(MARIMO_RESAVE)
        saved = tmp / "saved.py"
        env = {k: v for k, v in os.environ.items() if not (k.startswith("UV_") and not v.strip()) and not k.startswith("SF_")}
        ran = subprocess.run(["uv", "run", "--no-config", "--script", str(tmp / "resave.py"), str(nb), str(saved)], capture_output=True, text=True,
                             env=env, stdin=subprocess.DEVNULL, timeout=600)
        if saved.is_file():
            nb.write_text(saved.read_text())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            said = _refusal(cmd_notebook, study, A(by="agent:analyst"))
        check("0.60.1 rebuild (review H1): after marimo itself saves the notebook, the rebuild sees no change of a tool's cell and keeps the cells"
              + (f" (exit {ran.returncode}: {ran.stderr[-300:]}; said: {said})" if ran.returncode or said else ""),
              ran.returncode == 0 and saved.read_text() != got and not said and "differed" not in out.getvalue()
              and "kept 3 cell(s) of yours" in out.getvalue() and not (folder / "study-rb-notebook.before-rebuild-2.py").exists())



def _selftest_0601_start_again(tmp: Path, check) -> None:
    """0.60.1, fault 3: a paper starts again on the scientist's word, told to the agent; the versions git holds from before it are not read as
    theirs for the new paper, nothing is deleted from history, and a paper folder found gone is said, with what to do (and the review: H2,
    H3, M1, M4, L2, L5)."""
    study, out = _writer_study(tmp, git_repo=True, place=False)
    said = _refusal(manuscript_start_again, study, A(by="agent:writer", told_by="Ada Scientist", in_words="Start the paper again from nothing please."))
    check("0.60.1 start again (review L5): with no earlier draft in git there is nothing to start again from, and nothing is recorded",
          "nothing to start again from" in said and not Manuscript(out).last("started.again"))
    (tmp / "roles-good.yaml").write_text(yaml.safe_dump(ROLES_GOOD))
    manuscript_place(study, A(by="agent:writer", file=str(tmp / "roles-good.yaml")))
    manuscript_place(study, A(by="agent:writer", confirm=True, told_by="Ada Scientist", in_words="Yes, those roles and readings are right."))
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True, words=_paper_words(tmp, "v1", PAPER_WORDS_GOOD)))
    _git_commit(tmp, "The Writer Agent")
    carried = "One synthetic year cannot say whether the toy method helps."
    (out / "draft.md").write_text((out / "draft.md").read_text().replace(carried, "One synthetic year cannot say much at all about the toy method."))
    _git_commit(tmp, "Ada Scientist")
    said = said or _refusal(manuscript_revise, study, A(by="agent:writer"))
    _git_commit(tmp, "The Writer Agent")
    last_state = subprocess.run(["git", "-C", str(tmp), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    early = _refusal(manuscript_start_again, study, A(by="agent:writer", told_by="Ada Scientist", in_words="Start the paper again from nothing please."))
    check("0.60.1 start again: while the paper's folder holds its manuscript log, starting again is refused, saying the scientist deletes it in git"
          + (f" (first: {said})" if said else ""), not said and "the scientist deletes the folder in git" in early and "git rm" not in early)
    shutil.rmtree(out)
    _git_commit(tmp, "Ada Scientist")
    gone = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True))
    check("0.60.1 start again: a paper folder found gone, with versions of its draft in git, is said, with both ways on: put it back as it last "
          "stood (review M1: the commit that holds its last manuscript log), or start again on the scientist's word",
          "was here before" in gone and f"git checkout {last_state[:12]} -- paper-drafts/STUDY-PD" in gone and "manuscript start-again" in gone
          and not out.exists())
    said = _refusal(manuscript_place, study, A(by="agent:writer", file=str(tmp / "roles-good.yaml")))
    check("0.60.1 start again (review H2): the writer's first step of any kind in the gone folder is refused the same way, and writes no log",
          "was here before" in said and not (out / MANUSCRIPT_LOG).exists())
    said = _refusal(manuscript_start_again, study, A(by="agent:writer", in_words="Start the paper again please."))
    check("0.60.1 start again (review L5): the steer needs the scientist's name in words", "--told-by" in said and not (out / MANUSCRIPT_LOG).exists())
    check("0.60.1 start again: the steer is the writer's to record, never typed as a person",
          "agent:writer" in _refusal(manuscript_start_again, study, A(by="human:throwaway-placeholder", told_by="Ada Scientist", in_words="Start the paper again please.")))
    out.mkdir()
    (out / "draft.md").write_text("# My own draft\n\nA paragraph typed this morning and not yet committed.\n")
    said = _refusal(manuscript_start_again, study, A(by="agent:writer", told_by="Ada Scientist", in_words="Start the paper again from my text."))
    check("0.60.1 start again (review H3): refused while a draft.md is in the folder, saying to move it out and paste what they keep into the new draft",
          "move it out" in said and (out / "draft.md").read_text().startswith("# My own draft") and not (out / MANUSCRIPT_LOG).exists())
    shutil.rmtree(out)
    said = _refusal(manuscript_start_again, study, A(by="agent:writer", told_by="Ada Scientist", in_words="Start the paper again from nothing please."))
    e = Manuscript(out).last("started.again") or {}
    check("0.60.1 start again: recorded in the new manuscript log in the scientist's words, with the commit before which git's versions are the "
          "earlier paper's" + (f" (said: {said})" if said else ""),
          not said and e.get("data", {}).get("told_by") == "Ada Scientist" and e["data"].get("said") == "Start the paper again from nothing please."
          and e["data"].get("standing") == TOLD and len(e["data"].get("after_commit") or "") == 40 and e["data"].get("earlier_versions") == 2)
    said = _refusal(cmd_paper_draft, study, A(by="agent:writer", no_compile=True))
    _git_commit(tmp, "The Writer Agent")
    said = said or _refusal(manuscript_revise, study, A(by="agent:writer"))
    yours = [x for x in Manuscript(out).events() if x["kind"] == "version.yours"]
    check("0.60.1 start again: the new paper's skeleton is written and none of the earlier paper's versions is read as the scientist's" + (f" (said: {said[:300]})" if said else ""),
          not said and not yours)
    (out / "draft.md").write_text((out / "draft.md").read_text() + "\n" + carried + "\n\nA line of mine in the new paper, written today for it.\n")
    _git_commit(tmp, "Ada Scientist")
    said = _refusal(manuscript_revise, study, A(by="agent:writer"))
    yours = [x for x in Manuscript(out).events() if x["kind"] == "version.yours"]
    history = subprocess.run(["git", "-C", str(tmp), "log", "--format=%H", "--", "paper-drafts/STUDY-PD/draft.md"], capture_output=True, text=True).stdout.split()
    check("0.60.1 start again: the scientist's edit to the new paper is theirs, and git's history still holds every earlier version" + (f" (said: {said[:300]})" if said else ""),
          not said and len(yours) == 1 and yours[0]["data"]["author"] == "Ada Scientist" and len(history) >= 5)
    prov = (out / PROVENANCE_FILE).read_text() if (out / PROVENANCE_FILE).is_file() else ""
    rows = {ln.split(" | ")[0][2:21]: ln for ln in prov.splitlines() if ln.startswith("| ")}
    check("0.60.1 start again (review M4): a paragraph the writer drafted in the earlier paper, carried into the new one, keeps its origin there "
          "and is named as carried over; the scientist's new line is theirs",
          f"{DRAFTED} (carried over from the earlier paper)" in rows.get(carried[:19], "") and YOURS in rows.get("A line of mine in t", "")
          and "## Started again" in prov and "as Ada Scientist told the agent" in prov)
    _git_commit(tmp, "The Writer Agent")
    shallow = tmp / "shallow"
    subprocess.run(["git", "clone", "-q", "--depth", "1", f"file://{tmp}", str(shallow)], capture_output=True)
    there = Study(shallow / "studies" / "STUDY-PD")
    said = _refusal(manuscript_revise, there, A(by="agent:writer")) if there.d.is_dir() else "no clone"
    check("0.60.1 start again (review L2): in a shallow clone the boundary is not there, and the refusal says to fetch the whole history",
          "git fetch --unshallow" in said)



def _selftest_0601_texts(tmp: Path, check) -> None:
    """The texts of 0.60.1: in the pages a scientist reads, the copy, the rebuild and starting a paper again are said."""
    def text(rel: str) -> str:
        return " ".join((FACTORY.parent / rel).read_text().split())
    writer = text("docs/WRITER.md")
    check("0.60.1 texts: the writer's page says how a paper starts again", "manuscript start-again" in writer)
    check("0.60.1 texts: the scientists' page says the notebook keeps their cells and a copied repository works",
          "keeps the cells you added" in text("docs/FOR-SCIENTISTS.md") and "copied" in text("docs/FOR-SCIENTISTS.md")
          and "kept beside it" in text("docs/FOR-SCIENTISTS.md"))
    check("0.60.1 texts (review L4): the writer's agent text, the skill revise-with-you and the tool's help name start-again, and the help "
          "names readings and stands",
          "manuscript start-again" in text("factory/agents/writer/agent.md") and "start-again" in text("factory/agents/writer/skills/revise-with-you/SKILL.md")
          and all(w in text("tools/sf.py").split("'manuscript':")[1].split("'referee':")[0] for w in ("`start-again`", "`readings`", "`stands`")))


ROUND_0601 = (_selftest_0601_copied, _selftest_0601_rebuild, _selftest_0601_start_again, _selftest_0601_texts)


# ---- factory version 0.61.0: study designs as data ---------------------------------------------------------------------------------
# A fixture design, the only one stage 1 has: the factory ships none yet. It is written into a copy of the factory (designs/trial.yaml),
# or listed under `designs` in a layer of the settings, and a study is pointed at that copy.
TRIAL_DESIGN = {
    "description": "A fixture design for the self-test: a gain checked against a reference record.",
    "study_kinds": ["estimate"],
    "parts": [{"id": "product", "asks": "the product and its version", "missing": "refused"},
              {"id": "reference", "asks": "the reference and its own uncertainty", "missing": "refused"},
              {"id": "conditions", "asks": "the conditions reported separately", "form": "list", "missing": "flagged"},
              {"id": "fixed_on", "asks": "the date the match-up rule was fixed", "form": "date", "missing": "flagged"}],
    "cases": [{"id": "Reference error", "asks": "a known error in the reference put in", "missing": "refused"},
              {"id": "representativeness", "asks": "a point value set against an area's mean", "missing": "flagged"}],
    "words": {"name": "a fixture trial", "request": "A fixture trial checks a gain against a reference record whose own error is known.",
              "result_page": {"estimate": "an estimate against the reference, with no verdict"}}}
DESIGN_TOY = RIVALS_TOY.replace('"computed_over": ["kind", "edge-low", "edge-high", "far"]',
                                '"computed_over": (json.loads((here / "cases.json").read_text()) if (here / "cases.json").exists() else ["kind", "far"])')
DESIGN_PARTS = {"product": "The gain record, version 2.", "reference": "The reference record, with its own error of 0.01.",
                "conditions": ["cold days", "warm days"]}


def _design_factory(tmp: Path, name: str, design=None, where: str = "factory") -> Path:
    """A copy of the factory with the fixture design in its designs/ folder, or listed in the group's or the study's settings."""
    fac = _settings_repo(tmp, name)
    body = copy_of(design or TRIAL_DESIGN)
    if where == "factory":
        (fac / "designs").mkdir(exist_ok=True)
        (fac / "designs" / "trial.yaml").write_text(yaml.safe_dump(body, sort_keys=False))
    elif where == "group":
        _layer(fac.parent / "group-settings.yaml", {"designs": [{"name": "trial", **body}]})
    else:
        _layer(fac / ("settings.local.yaml" if where == "personal" else "settings.yaml"), {"designs": [{"name": "trial", **body}]})
    return fac


def _design_study(tmp: Path, name: str, fac: Path, parts=None, cases=None, design: str | None = "trial") -> Study:
    study = _rivals_study(tmp, name, rivals=False)
    study.factory = fac
    (study.d / "toy.py").write_text(DESIGN_TOY)
    (study.d / "cases.json").write_text(json.dumps(cases if cases is not None else ["kind", "reference error", "Representativeness"]))
    plan = study.plan()
    if design:
        plan["design"] = design
        plan["design_parts"] = copy_of(DESIGN_PARTS if parts is None else parts)
    study.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
    return study


def _selftest_061_plan(tmp: Path, check) -> None:
    """Designs (0.61.0), the plan check: a plan with no design is as before; `design_parts` without a design, an unknown design (with the
    known ones listed), an unknown part, a part of the wrong form, a refused part missing and a kind the design is not for are refused; a
    flagged part missing is a note of check-plan, which names the cases the simulation study should hold; a malformed design is refused
    by the plan check and by the validator."""
    fac = _design_factory(tmp, "ds-plan")

    def problems(change=lambda p: None) -> str:
        study = _design_study(tmp, f"ds-plan-{len(list(tmp.iterdir()))}", fac)
        plan = study.plan()
        change(plan)
        study.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
        return "; ".join(check_plan(study.plan(), study))
    plain = _design_study(tmp, "ds-plain", fac, design=None)
    check("0.61 plan: a plan that names no design passes as before, and check-plan says nothing of designs",
          check_plan(plain.plan(), plain) == [] and design_notes(plain.plan(), plain) == [])
    check("0.61 plan: a plan of the fixture design with its parts passes the plan check", problems() == "")
    check("0.61 plan: `design_parts` without `design` is refused", "it needs `design`" in problems(lambda p: p.pop("design")))
    said = problems(lambda p: p.update(design="no-such-design"))
    check(f"0.61 plan: an unknown design is refused with the list of known ones ({said[:140]})",
          "`no-such-design` is not a design this factory knows" in said and "the known designs are " in said and "`trial` (the factory)" in said)
    check("0.61 plan: a part the design does not have is refused, naming its parts",
          "`design_parts.version`: not a part of the design `trial` (its parts: product, reference, conditions, fixed_on)" in problems(
              lambda p: p["design_parts"].update(version="2")))
    check("0.61 plan: a part of the wrong form is refused (a list given as words, a date that is not one)",
          "`design_parts.conditions`: the conditions reported separately, as a list" in problems(lambda p: p["design_parts"].update(conditions="cold days"))
          and "`design_parts.fixed_on`" in problems(lambda p: p["design_parts"].update(fixed_on="2026-13-40"))
          and problems(lambda p: p["design_parts"].update(fixed_on="2026-12-01")) == "")
    check("0.61 plan: a part the design refuses without is refused when missing; a flagged part is not",
          "`design_parts.reference`: missing; the design `trial` asks for the reference and its own uncertainty" in problems(lambda p: p["design_parts"].pop("reference"))
          and problems(lambda p: p["design_parts"].pop("conditions")) == "")
    check("0.61 plan: a plan of a kind the design is not for is refused",
          "`study_kind`: the design `trial` is for a plan of kind estimate, and this plan's is confirmatory" in "; ".join(
              design_plan_problems(dict(plain.plan(), study_kind="confirmatory", design="trial", design_parts=copy_of(DESIGN_PARTS)), plain)))
    study = _design_study(tmp, "ds-notes", fac, parts={k: v for k, v in DESIGN_PARTS.items() if k != "conditions"})
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cmd_check_plan(study, A(by="agent:analyst"))
    out = buf.getvalue()
    check("0.61 plan: check-plan notes each flagged part not stated and the cases the design expects its simulation study to name",
          "plan check: note: the design `trial` asks for the conditions reported separately (`design_parts.conditions`); the plan does not state it" in out
          and "the request to register will ask the person who approves" in out
          and "plan check: note: the design `trial` expects its simulation study to name these cases in `computed_over`: \"Reference error\"" in out)
    bad = copy_of(TRIAL_DESIGN)
    bad["parts"][0]["missing"] = "sometimes"
    bad["checks"] = ["a"]
    bad["words"]["result_page"] = {"refuted": "fails by 2 mm"}
    bfac = _design_factory(tmp, "ds-bad", design=bad)
    said = "; ".join(check_plan(_design_study(tmp, "ds-bad-study", bfac).plan(), _design_study(tmp, "ds-bad-study-2", bfac)))
    found = definition_tool().validate(bfac)[0]
    check(f"0.61 plan: a malformed design is refused by the plan check and the validator, each problem said ({said[:120]})",
          "the key `checks` is not one a design has" in said and "`missing` is refused" in said and "holds a digit" in said
          and any("designs/trial.yaml: the key `checks` is not one a design has" in q for q in found)
          and not any("designs/trial.yaml" in q for q in definition_tool().validate(fac)[0]))
    check("0.61 plan: the design form's kinds of plan are the study tool's, and the settings' outline of a name is the form's",
          set(common.DESIGN_STUDY_KINDS) == set(STUDY_KINDS) and settings_tool().DESIGN_NAME.pattern == common.DESIGN_NAME.pattern)


def _selftest_061_layers(tmp: Path, check) -> None:
    """Designs (0.61.0) in the settings: the group's layer and the study's add a design (`designs`, a list, each with its name); yours, the
    study's personal layer and `--set` do not; a layer's design may not take a factory design's name; `sf.py settings` names them."""
    st = settings_tool()
    os.environ[st.HOME_VARIABLE] = str(tmp / "home")
    for where in ("group", "study"):
        fac = _design_factory(tmp, f"ds-{where}", where=where)
        s = _design_study(tmp, f"ds-{where}-study", fac)
        check(f"0.61 layers: a design in the {where}'s settings is known to the plan check, and from where it comes",
              check_plan(s.plan(), s) == [] and design_of_plan(s.plan(), s)["from"] == where
              and "designs" in st.listing(st.resolve(fac))[[ln.split()[0] for ln in st.listing(st.resolve(fac))].index("designs")]
              and "[trial]" in next(ln for ln in st.listing(st.resolve(fac)) if ln.startswith("designs")))
    fac = _design_factory(tmp, "ds-personal", where="personal")
    s = _design_study(tmp, "ds-personal-study", fac)
    said = "; ".join(check_plan(s.plan(), s))
    check(f"0.61 layers: a design in the study's personal layer is refused: it is set only in a committed layer ({said[:140]})",
          "is set only in a committed layer" in said and "`designs`" in said)
    both = _design_factory(tmp, "ds-both")
    _layer(both.parent / "group-settings.yaml", {"designs": [{"name": "trial", **copy_of(TRIAL_DESIGN)}]})
    s = _design_study(tmp, "ds-both-study", both)
    check("0.61 layers: a group's design that takes a factory design's name is refused, not an override",
          "which is not a design" not in "; ".join(check_plan(s.plan(), s)) and "is the factory's own: give yours another name" in "; ".join(check_plan(s.plan(), s)))


def _selftest_061_request(tmp: Path, check) -> None:
    """Designs (0.61.0) before the registration: the cases the design expects, by the names in `computed_over`; a refused case missing
    refuses the request, and the test says so first; a flagged one is a line of the request, as a flagged part is; the request shows the
    design's words and the genre it suggests; the manifest binds the design, so a change after the request is named."""
    fac = _design_factory(tmp, "ds-req")
    s = _design_study(tmp, "ds-req-none", fac, cases=["kind", "reference-error", "representativeness"])
    said = _refusal(cmd_test, s, A(what="simulation-study", by="agent:analyst"))
    run = s.last("test.run")
    check(f"0.61 request (the review's M1): a run whose output record misses a case the design refuses without fails before any case is fixed ({said[:100]})",
          "the design `trial` needs these cases" in said and "\"Reference error\"" in said and run["data"]["exit"] == 92
          and not run["data"].get("cases") and cases_fixing_run(s.events()) is None)
    (s.d / "cases.json").write_text(json.dumps(["kind", "reference error", "representativeness"]))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        said = _tested_request(s)
    check(f"0.61 request (M1): the names put right, the next run passes and the request is written, with no change of cases recorded ({said[:100]})",
          said == "" and not any(e["kind"] == "criteria.changed" for e in s.events()) and "Changed after the simulation study" not in
          (s.d / "registration-request" / "EVIDENCE.md").read_text())
    s = _design_study(tmp, "ds-req-flag", fac, cases=["kind", "reference error"])
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cmd_test(s, A(what="simulation-study", by="agent:analyst"))
    check("0.61 request (M7): after a passing run, the test prints each flagged case its record does not name",
          "design: the request to register will ask the person about these cases of the design `trial`" in buf.getvalue()
          and "\"representativeness\"" in buf.getvalue())
    s = _design_study(tmp, "ds-req-some", fac, cases=["kind", "REFERENCE   error"], parts={k: v for k, v in DESIGN_PARTS.items() if k != "conditions"})
    said = _tested_request(s)
    ev = (s.d / "registration-request" / "EVIDENCE.md").read_text() if not said else ""
    sect = ev.split("## The study's design\n\n")[1].split("\n## ")[0] if "## The study's design" in ev else ""
    check(f"0.61 request: the request has a section on the design: its words, each part stated or not, each case found or not ({said[:100]})",
          "**A fixture trial** (`trial`, from the factory, `factory/designs/trial.yaml`)." in sect
          and "A fixture trial checks a gain against a reference record whose own error is known." in sect
          and "- The product and its version (`product`): The gain record, version 2." in sect
          and "- **Not stated:** the conditions reported separately (`conditions`)." in sect
          and "The simulation study names the case \"Reference error\" for its primary item" in sect
          and "- **Not in the simulation study:** the case \"representativeness\"" in sect
          and "an estimate as \"an estimate against the reference, with no verdict\"" in sect and "paper is usually" not in sect)
    m = json.loads((s.d / "registration-request" / "manifest.json").read_text()) if not said else {}
    check("0.61 request: the manifest binds the design by name, where it comes from and checksum",
          (m.get("design") or {}).get("name") == "trial" and (m.get("design") or {}).get("from") == "factory" and len(str((m.get("design") or {}).get("sha256"))) == 64)
    changed = copy_of(TRIAL_DESIGN)
    changed["parts"][2]["missing"] = "refused"
    changed["parts"][2]["missing"] = "flagged"
    changed["words"]["request"] = "A fixture trial, its words changed after the request was written."
    (fac / "designs" / "trial.yaml").write_text(yaml.safe_dump(changed, sort_keys=False))
    differs = request_problems(s, "registration", FACTORY)
    check(f"0.61 request: a design changed after the request is named as a difference ({'; '.join(differs)[:160]})",
          any(q.startswith("the study's design (the request binds `trial` from the factory") for q in differs))
    plain = _design_study(tmp, "ds-req-plain", fac, design=None)
    _tested_request(plain)
    check("0.61 request (the review's removals): a plan that names no design has no section on designs, and its manifest binds none",
          "design" not in (plain.d / "registration-request" / "EVIDENCE.md").read_text().casefold().replace("designs as data", "")
          and json.loads((plain.d / "registration-request" / "manifest.json").read_text()).get("design") is None)


def _selftest_061_page(tmp: Path, check) -> None:
    """Designs (0.61.0) after the registration: it freezes the design with the plan; the result page gives the verdict in the design's
    words, the fact sheet carries the design and the genre it suggests, and a later change to the design in a layer moves nothing."""
    fac = _design_factory(tmp, "ds-page", where="group")
    s = _design_study(tmp, "ds-page-study", fac)
    _to_registration(s)
    reg = s.last("registration.recorded")["data"].get("design") or {}
    check("0.61 page: the registration freezes the design with the plan: its name, where from, checksum and body",
          reg.get("name") == "trial" and reg.get("from") == "group" and reg.get("body", {}).get("words", {}).get("name") == "a fixture trial")
    _layer(fac.parent / "group-settings.yaml", {"designs": []})
    check("0.61 page: once registered, the plan reads the design its registration froze, though the group's layer no longer lists it",
          check_plan(s.plan(), s) == [])
    cmd_unblind(s, A(test="held-out", by="agent:coordinating"))
    (tmp / "f.md").write_text(PRACTICE_WORDS + "\n\n" + ESTIMATE_WORDS + "\n\nThe gain is 1.02 times the reference, with a 95 percent interval from 0.98 to 1.06.\n")
    cmd_attach(s, A(by="agent:analyst", file=str(tmp / "f.md")))
    _result_page(s, tmp)
    page = (s.d / RESULT_FILE).read_text()
    check("0.61 page: the result page gives the estimate in the design's words, and the page passes its check",
          "; an estimate against the reference, with no verdict." in page and "an estimate registered in advance, with no verdict" not in page
          and result_page_problems(s, s.plan(), s.events(), page, output_settings_of()) == [])
    facts = paper_facts(s, s.plan(), s.events())
    d = facts["results"]["design"]
    check("0.61 page: the fact sheet carries the design and its words for the verdict",
          d["name"] == "trial" and d["verdict_words"].get("estimate") and "genre_suggested" not in d)
    plain = _design_study(tmp, "ds-page-plain", fac, design=None)
    _to_registration(plain)
    check("0.61 page: a plan of no design registers no design, and its fact sheet says none was named",
          plain.last("registration.recorded")["data"].get("design") is None and design_facts(plain) == "none named in the plan"
          and design_estimate_words(plain) == "an estimate registered in advance, with no verdict")
    verdict = copy_of(TRIAL_DESIGN)
    verdict["words"]["result_page"] = {"supported": "meets the requirement", "refuted": "does not meet it", "inconclusive": "cannot tell"}
    s2 = _design_study(tmp, "ds-verdict", _design_factory(tmp, "ds-verdict-fac", design=verdict))
    _to_registration(s2)
    check("0.61 page: a rule's outcome reads in the design's words where it gives them, and in the factory's where it does not",
          design_verdict_words(s2, "supported") == "meets the requirement" and design_verdict_words(s2, "refuted") == "does not meet it"
          and design_verdict_words(plain, "refuted") == common.outcome_words("refuted"))


ROUND_061 = (_selftest_061_plan, _selftest_061_layers, _selftest_061_request, _selftest_061_page)


# ---- factory version 0.61.0, stage 2: the validation design --------------------------------------------------------------------------
VALIDATION_PARTS = {"product": "The gain record, version 2.", "reference": "The reference record of the same gain.",
                    "reference_uncertainty": ["the reference's stated error", "the spread between its two calibrations"],
                    "match_up": "Each day of the product paired with the same day of the reference; days the reference flags are screened out.",
                    "primary_metric": "the gain, product over reference", "other_metrics": ["the daily scatter"],
                    "conditions": ["cold days", "warm days"], "tuned_on_reference": "No: the product was calibrated in the laboratory only."}
VALIDATION_CASES = ["kind", "known error", "Reference error", "representativeness"]


def _validation_study(tmp: Path, name: str, kind: str = "estimate", parts=None, cases=None) -> Study:
    """A study of the shipped validation design: an estimate on the rivals' toy, or a confirmatory plan on the gain toy."""
    if kind == "estimate":
        study = _rivals_study(tmp, name, rivals=False)
        (study.d / "toy.py").write_text(DESIGN_TOY)
    else:
        study = _fresh(tmp, name)
        (study.d / "toy.py").write_text(TOY.replace("POWER", "0.9").replace("TESTED", "None").replace(
            '"computed_over": ["kind", "edge-low", "edge-high", "far"]',
            '"computed_over": (json.loads((here / "cases.json").read_text()) if (here / "cases.json").exists() else ["kind"])'))
    (study.d / "cases.json").write_text(json.dumps(VALIDATION_CASES if cases is None else cases))
    plan = study.plan()
    plan["design"] = "validation"
    plan["design_parts"] = copy_of(VALIDATION_PARTS if parts is None else parts)
    if kind != "estimate":
        plan["design_parts"].update(requirement="The gain lies within 0.95 to 1.05 of the reference.", requirement_from="The maker's specification.")
    study.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
    return study


def _selftest_061_validation_plan(tmp: Path, check) -> None:
    """The validation design (0.61.0), the plan check: it ships as a file of the factory and passes the validator; a plan of it states the
    product, the reference and its uncertainty (each term), the match-up rule, one primary metric, the conditions, whether the product was
    tuned on the reference and the reference held out; one that decides names its requirement and where it comes from, an estimate names
    none, and the primary metric is not among the others."""
    v = _validation_study(tmp, "vd-estimate")
    known, _ = designs_known(v)
    check("0.61 validation plan: the validation design ships in the factory, of the design's form",
          known.get("validation", {}).get("from") == "factory" and common.design_problems(known["validation"]["body"]) == []
          and not any("validation" in q for q in definition_tool().validate(FACTORY)[0]))
    check("0.61 validation plan: a validation registered as an estimate, with every part but the requirement, passes", check_plan(v.plan(), v) == [])
    c = _validation_study(tmp, "vd-decides", kind="confirmatory")
    check("0.61 validation plan: a validation that decides, with its requirement and where it comes from, passes", check_plan(c.plan(), c) == [])

    def said(study, change) -> str:
        plan = study.plan()
        change(plan)
        return "; ".join(design_plan_problems(plan, study) + validation_plan_problems(plan, study))
    check("0.61 validation plan: the reference's uncertainty is refused when missing, and taken as a list of terms",
          "`design_parts.reference_uncertainty`: missing" in said(v, lambda p: p["design_parts"].pop("reference_uncertainty"))
          and "as a list" in said(v, lambda p: p["design_parts"].update(reference_uncertainty="the stated error")))
    check("0.61 validation plan: the match-up rule, the primary metric, the conditions and the tuning are each refused when missing",
          all(f"`design_parts.{k}`: missing" in said(v, lambda p, k=k: p["design_parts"].pop(k))
              for k in ("match_up", "primary_metric", "conditions", "tuned_on_reference")))
    check("0.61 validation plan: a validation that decides with no requirement, or no source for it, is refused, pointing to the estimate",
          "a validation that decides names the requirement that counts as success" in said(c, lambda p: p["design_parts"].pop("requirement"))
          and "(`study_kind: estimate`)" in said(c, lambda p: p["design_parts"].pop("requirement_from"))
          and "names where the requirement comes from" in said(c, lambda p: p["design_parts"].pop("requirement_from")))
    check("0.61 validation plan: a validation registered as an estimate that names a requirement is refused",
          "registered as an estimate gives no verdict, so it names no requirement" in said(v, lambda p: p["design_parts"].update(requirement="within 1 percent")))
    check("0.61 validation plan: the primary metric listed again among the others is refused (one primary, fixed first)",
          "holds the primary metric again" in said(v, lambda p: p["design_parts"].update(other_metrics=["the daily scatter", "The gain,  product over reference"])))


def _selftest_061_validation_record(tmp: Path, check) -> None:
    """The validation design (0.61.0) before and after the registration: its three cases (a known error, the reference's error,
    representativeness) refuse the request when one is missing; the request says which way the validation reads; the result page reads
    the estimate with no verdict, or the primary rule's outcome as meets the requirement, does not meet it or cannot tell."""
    for missing in ("known error", "Reference error", "representativeness"):
        s = _validation_study(tmp, f"vd-no-{missing.split()[0].lower()}", cases=[c for c in VALIDATION_CASES if c != missing])
        got = _refusal(cmd_test, s, A(what="simulation-study", by="agent:analyst"))
        check(f"0.61 validation record: a simulation study without the case \"{missing.lower()}\" fails, and so no request is written ({got[:90]})",
              "the design `validation` needs these cases" in got and missing.lower() in got.lower() and not (s.d / "registration-request").exists())
    v = _validation_study(tmp, "vd-est-request")
    got = _tested_request(v)
    sect = (v.d / "registration-request" / "EVIDENCE.md").read_text().split("## The study's design\n\n")[1].split("\n## ")[0] if not got else ""
    check(f"0.61 validation record: the request of an estimate says plainly it has no requirement and so no verdict, and does not ask why ({got[:90]})",
          "**No requirement.** The plan names none, so this validation is an estimate with no verdict" in sect
          and "(`requirement`)" not in sect and "(`requirement_from`)" not in sect
          and "- The reference's own uncertainty, each term of it (the reference is not the truth) (`reference_uncertainty`): the reference's stated error; "
          "the spread between its two calibrations" in sect and "The simulation study names the case \"reference error\" for its primary item" in sect)
    _to_registration(v)
    cmd_unblind(v, A(test="held-out", by="agent:coordinating"))
    line = estimate_sentence(v, v.plan(), v.events())
    check("0.61 validation record: the result page of a validation with no requirement reads an estimate with no verdict, and says why",
          line.endswith("; an estimate with no verdict: no requirement is judged here."))
    c = _validation_study(tmp, "vd-dec-request", kind="confirmatory")
    got = _tested_request(c)
    text = (c.d / "registration-request" / "EVIDENCE.md").read_text() if not got else ""
    check(f"0.61 validation record: the request of a validation that decides names its requirement and its source ({got[:90]})",
          "**The requirement.** The gain lies within 0.95 to 1.05 of the reference (from: The maker's specification)." in text)
    _to_registration(c)
    cmd_unblind(c, A(test="held-out", by="agent:coordinating"))
    outcome = (c.last("unblinding.finished")["data"].get("outcomes") or {}).get("r")
    line = estimate_sentence(c, c.plan(), c.events())
    words = {"supported": "meets the requirement", "refuted": "does not meet it", "inconclusive": "cannot tell"}
    check(f"0.61 validation record: the result page gives the primary rule's outcome ({outcome}) in the design's words",
          outcome in words and line.endswith(f"under the registered rule r: {words[outcome]}.")
          and all(design_verdict_words(c, k) == w for k, w in words.items()))


def _selftest_061_validation_texts(tmp: Path, check) -> None:
    """The validation design (0.61.0) in the texts: the analyst's kinds of question name it, the plan template and the analyst's planning text
    name designs, and the review's skill asks the design's three red-team questions."""
    kinds = yaml.safe_load((FACTORY / "templates" / "kinds-of-question.yaml").read_text())["kinds"]
    text = lambda rel: (FACTORY / rel).read_text()  # noqa: E731
    check("0.61 validation texts: the kinds of question name the validation design where it fits",
          any(k.get("design") == "validation" for k in kinds) and all(k.get("design") in {None} | {f.stem for f in (FACTORY / "designs").glob("*.yaml")} for k in kinds))
    check("0.61 validation texts: the template and the analyst name the design; the review asks of the reference's uncertainty, the tuning and one metric",
          "design: validation" in text("templates/analysis-plan.yaml") and "design: validation" in text("agents/analyst/agent.md")
          and all(w in text("agents/review/skills/review-work/SKILL.md") for w in ("reference is not the truth", "tuned", "one primary metric")))


ROUND_061 += (_selftest_061_validation_plan, _selftest_061_validation_record, _selftest_061_validation_texts)


def _selftest_061_review(tmp: Path, check) -> None:
    """After the review of 0.61.0: the requirement held beside its rule (H1), a validation's page says its requirement (M4), the design's
    verdict words kept out of an estimate (M3), the cases of the primary item only (M2), one primary (M5), and the smaller points."""
    c = _validation_study(tmp, "rv-h1", kind="confirmatory")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cmd_check_plan(c, A(by="agent:analyst"))
    check("0.61 review H1: check-plan notes a requirement whose words name no number the primary rule decides at",
          "plan check: note: the requirement's words name no number the primary rule `r` decides at (it reads meets the requirement when "
          "gain.ci_low >= 0.9 and gain.ci_high <= 1.1)" in buf.getvalue())
    plan = c.plan()
    plan["design_parts"]["requirement"] = "The gain lies within 0.9 to 1.1 of the reference."
    plan["rivals"] = [{"id": "meets", "says": "The product meets its requirement as the maker wrote it.", "predicts": {"of": "headline", "between": [0.95, 1.05]}}]
    c.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
    notes = validation_notes(c.plan(), c)
    check("0.61 review H1: a requirement naming the rule's thresholds is not noted; a rival whose range ends where the rule does not decide is",
          not any("name no number" in n for n in notes) and any("the rival `meets` predicts a range that ends at 0.95 and 1.05" in n for n in notes))
    c = _validation_study(tmp, "rv-h1-request", kind="confirmatory")
    got = _tested_request(c)
    text = (c.d / "registration-request" / "EVIDENCE.md").read_text() if not got else ""
    check(f"0.61 review H1: the request's requirement line says the rule beside the words, and repeats the note ({got[:80]})",
          "The result page reads meets the requirement when gain.ci_low >= 0.9 and gain.ci_high <= 1.1; does not meet it when gain.ci_high < 0.9 "
          "or gain.ci_low > 1.1; and cannot tell otherwise, as the primary rule `r` decides." in text
          and "**Note.** The requirement's words name no number the primary rule `r` decides at" in text)
    _to_registration(c)
    cmd_unblind(c, A(test="held-out", by="agent:coordinating"))
    (tmp / "f-rv.md").write_text(PRACTICE_WORDS + "\n\n" + HS + "\n")
    cmd_attach(c, A(by="agent:analyst", file=str(tmp / "f-rv.md")))
    _result_page(c, tmp)
    page = (c.d / RESULT_FILE).read_text()
    line = "**The requirement.** The gain lies within 0.95 to 1.05 of the reference (from: The maker's specification)."
    check("0.61 review M4: the page of a validation that decides says its requirement and where it comes from, a tool line outside the words and "
          "numbers, and a page without it is refused",
          line in page.splitlines() and result_page_problems(c, c.plan(), c.events(), page, output_settings_of()) == []
          and any("the tool's line on the requirement" in q for q in result_page_problems(
              c, c.plan(), c.events(), "\n".join(ln for ln in page.splitlines() if ln != line), output_settings_of())))
    v = _validation_study(tmp, "rv-m3")
    _to_registration(v)
    cmd_unblind(v, A(test="held-out", by="agent:coordinating"))
    (tmp / "f-m3.md").write_text(PRACTICE_WORDS + "\n\n" + ESTIMATE_WORDS + "\n\nThe gain is 1.02 times the reference, with a 95 percent interval "
                                 "from 0.98 to 1.06.\n\nThe product meets the requirement for regional stability.\n")
    said = _refusal(cmd_attach, v, A(by="agent:analyst", file=str(tmp / "f-m3.md")))
    check(f"0.61 review M3: an estimate's finding that gives a verdict in the design's words is refused ({said[:90]})",
          "uses the words of one" in said and "meets the requirement" in said)
    (tmp / "f-m3.md").write_text(PRACTICE_WORDS + "\n\n" + ESTIMATE_WORDS + "\n\nThe gain is 1.02 times the reference, with a 95 percent interval "
                                 "from 0.98 to 1.06.\n")
    cmd_attach(v, A(by="agent:analyst", file=str(tmp / "f-m3.md")))
    words = copy_of(RESULT_WORDS)
    words["means"] = "Over the held-out days the product does not meet it, as the interval shows plainly."
    said = _refusal(_result_page, v, tmp, words)
    check(f"0.61 review M3: an estimate's page whose words give a verdict in the design's words is refused ({said[:90]})",
          "in the design's words: \"does not meet it\"" in said)
    check("0.61 review M3: the skills that write the page and the paper read the design's words, and give none for an estimate",
          "in the design's words either" in (FACTORY / "agents/analyst/skills/write-the-result-page/SKILL.md").read_text()
          and "`results.design`" in (FACTORY / "agents/writer/skills/draft-from-facts/SKILL.md").read_text())
    two = _validation_study(tmp, "rv-m5", kind="estimate")
    plan = two.plan()
    plan["estimates"].append(dict(copy_of(plan["estimates"][0]), id="e2"))
    check("0.61 review M5: a validation with two items of role primary is refused",
          "a validation has one primary metric, and 2 items are of role primary (e, e2)" in "; ".join(validation_plan_problems(plan, two)))
    plan["estimates"][1]["role"] = "secondary"
    plan["estimates"][1]["coverage_evidence"] = dict(plan["estimates"][1]["coverage_evidence"], path="estimates.e2")
    sec = {"estimates": {"e": {"coverage_when_true": 0.94, "computed_over": ["kind"]},
                         "e2": {"coverage_when_true": 0.94, "computed_over": ["known error", "reference error", "representativeness"]}}}
    rep2 = design_case_report(plan, sec, two)
    check("0.61 review M2: a case only a secondary item's block names is not found; the primary item's block is the one read",
          [c["id"] for c in rep2["refused"]] == ["known error", "reference error", "representativeness"] and not rep2["found"])
    fac = _design_factory(tmp, "rv-l")
    s = _design_study(tmp, "rv-l1", fac)
    plan = s.plan()
    plan["design"] = None
    check("0.61 review L1: `design` left empty says what it takes, not that the plan could not be read",
          "`design`: the design's name; leave the key out" in "; ".join(check_plan(plan, s)))
    bad = copy_of(TRIAL_DESIGN)
    bad["parts"][0]["form"] = ["list"]
    bad["study_kinds"] = [["estimate"]]
    check("0.61 review L2: a design whose form or kinds are lists is refused in words, not with a traceback",
          any("`form` is one of" in q for q in common.design_problems(bad)) and any("`study_kinds`" in q for q in common.design_problems(bad)))
    st = settings_tool()
    os.environ[st.HOME_VARIABLE] = str(tmp / "home-rv")
    g = _design_factory(tmp, "rv-l3", where="group", design=dict(copy_of(TRIAL_DESIGN), words={"name": "x"}))
    found = definition_tool().validate(g)[0]
    check("0.61 review L3: a group's malformed design that no plan names is refused by the validator",
          any(q.startswith("settings: the group layer's design `trial`") and "`request` is a paragraph" in q for q in found))
    g = _design_factory(tmp, "rv-l4", where="group")
    s = _design_study(tmp, "rv-l4-study", g)
    check("0.61 review L4: a layer's design is cited by its file's name in the repository, never a path of this machine",
          design_of_plan(s.plan(), s)["file"] == "group-settings.yaml"
          and _design_factory and design_of_plan(_design_study(tmp, "rv-l4b", _design_factory(tmp, "rv-l4s", where="study")).plan(),
                                                _design_study(tmp, "rv-l4c", _design_factory(tmp, "rv-l4t", where="study")))["file"] == "factory/settings.yaml")
    check("0.61 review L8: `sf.py settings --why designs` names the designs, not their bodies",
          st.why(st.resolve(g), "designs")[0] == "designs = [trial]")
    both = _design_factory(tmp, "rv-m7-twice", where="group")
    other = dict(copy_of(TRIAL_DESIGN), description="Another fixture design of the same name, given by the study.")
    _layer(both / "settings.yaml", {"designs": [{"name": "trial", **other}]})
    check("0.61 review M7: two layers giving different designs of one name are refused",
          any("both give a design named `trial`" in q for q in st.resolve(both)["problems"]))
    yours = _settings_repo(tmp, "rv-m7-yours")
    _layer(tmp / "home-rv" / "settings.yaml", {"designs": [{"name": "trial", **copy_of(TRIAL_DESIGN)}]})
    check("0.61 review M7: `designs` in your own layer and on the command line is refused",
          any("the you layer" in q and "is set only in a committed layer" in q for q in st.resolve(yours)["problems"])
          and any(q.startswith("--set: `designs` is set only in a committed layer") for q in st.resolve(_settings_repo(tmp, "rv-m7-cli"),
                  ["designs=[{name: trial}]"])["problems"]))
    (tmp / "home-rv" / "settings.yaml").unlink()
    est = _validation_study(tmp, "rv-m7-notes")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cmd_check_plan(est, A(by="agent:analyst"))
    check("0.61 review M7: check-plan of a validation registered as an estimate does not ask about the requirement",
          "`design_parts.requirement`" not in buf.getvalue() and "`design_parts.requirement_from`" not in buf.getvalue())
    old, new = _settings_repo(tmp, "rv-sum-a"), _settings_repo(tmp, "rv-sum-b")
    (new / "designs" / "trial.yaml").write_text(yaml.safe_dump(TRIAL_DESIGN, sort_keys=False))
    added = definition_tool().summary(old, new)
    (old / "designs" / "trial.yaml").write_text(yaml.safe_dump(dict(TRIAL_DESIGN, description="A changed fixture design for the self-test here."), sort_keys=False))
    changed = definition_tool().summary(old, new)
    check("0.61 review M7: the validator's summary names a design added and a design changed",
          any("the study design `trial` is added" in q for q in added) and any("the study design `trial` is changed" in q for q in changed))


ROUND_061 += (_selftest_061_review,)
