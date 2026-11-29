# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml", "pystac[validation]", "duckdb"]
# ///
"""A hub for a group that shares one factory, built in a scratch folder, with every step checked.

It makes a hub (`tools/hub.py init`) and two member study repositories,
one public and one private, each a local git repository pushed to a bare
one that stands in for its repository on GitHub. Each member holds its own
copy of tools/ and factory/ and a pin, as a real member does. Then:

  - the members' own workflow steps (the real text of the templates
    report.workflow.yml and waiting.workflow.yml in
    factory/harnesses/github/, run with bash, with a shell function in
    place of `gh`) put report.json and waiting.json on each member's branch
    factory-status;
  - `hub.py check` reads both pins and names the member behind the shared
    version and the member that names only one person;
  - `hub.py gather` reads the public member from a stand-in for GitHub's
    raw files on the loopback address, with no token, and the private one
    from a clone; read without that clone and without a token, the private
    member is listed as not read, with why;
  - `hub.py waiting --person` gives each person what waits on them;
  - a finding goes to the catalog in two forms: a practice finding, which
    the command line refuses; and a signed finding whose lock and signature
    a stand-in for GitHub confirms inside this script's own process, as the
    self-tests do, which enters the catalog on a branch a steward merges.
    The command line's `findings check` then refuses that Item, because a
    stand-in's answer is no verification outside a test: nothing here has
    asked GitHub anything.

No agent and no language model runs here, and nothing reaches the network.
The scratch folder is left in place and its path printed; nothing is
written into the repository.

  uv run examples/hub/run.py            run, check, and print where the output is
  uv run examples/hub/run.py --remove   run, check, and remove the output
"""
import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import contextlib  # noqa: E402
import io  # noqa: E402
import importlib.machinery  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

import yaml  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
MODEL = "hub-example/no-model"  # what this script's agent events carry where a model's name would stand: no model runs in it
PUB, PRIV = "example-org/example-studies", "example-org/example-private-studies"
TOKENS = ("SF_HUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN", "SF_PLATFORM_TOKEN")
# uv refuses a setting of its own that is set and empty before it runs anything: commands get the environment without one
QUIET_ENV = {k: v for k, v in os.environ.items() if not (k.startswith("UV_") and not v.strip()) and k not in TOKENS}


class _SourceOnly(importlib.machinery.SourceFileLoader):
    def get_code(self, fullname):
        return compile(self.get_data(self.path), self.path, "exec", dont_inherit=True)


def load_hub():
    """tools/hub.py, loaded from its source in this process (it loads the study tool and the others beside it)."""
    path = ROOT / "tools" / "hub.py"
    spec = importlib.util.spec_from_file_location("hub", path, loader=_SourceOnly("hub", str(path)))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["hub"] = mod
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    ap.add_argument("--remove", action="store_true", help="remove the scratch folder when the run is over")
    opts = ap.parse_args()
    work = Path(tempfile.mkdtemp(prefix="hub-example-")).resolve()
    steps = []

    def step(name: str, cond) -> None:
        steps.append((name, bool(cond)))
        print(("ok    " if cond else "FAIL  ") + name, flush=True)
        if not cond:
            raise AssertionError(name)

    def ran(command: list, cwd=ROOT, expect: int = 0, env=None) -> subprocess.CompletedProcess:
        done = subprocess.run([str(c) for c in command], cwd=cwd, capture_output=True, text=True, env=env or QUIET_ENV)
        if done.returncode != expect:
            raise AssertionError(f"`{' '.join(str(x) for x in command[:6])} ...` ended {done.returncode}, expected {expect}:\n{(done.stdout + done.stderr)[-1200:]}")
        return done

    def hub_cli(*args, expect: int = 0) -> subprocess.CompletedProcess:
        return ran(["uv", "run", ROOT / "tools" / "hub.py", *args], expect=expect)

    H = load_hub()
    sf = H.sf
    sf.Study.default_model = MODEL
    stop = None
    try:
        # ---- the hub, from the command line
        hub = work / "hub"
        hub_cli("init", "--hub", hub, "--name", "A made-up river group", "--steward", "example-steward",
                "--member", f"{PUB}=public:example-scientist-a,example-steward", "--member", f"{PRIV}=private:example-scientist-b")
        for args in (("init", "-q", "-b", "main"), ("add", "-A"), ("commit", "-q", "-m", "the hub")):
            H._g(hub, *args)
        shared = H.load(hub)["factory"]["version"]
        step("the hub is written into an empty folder: hub.yaml, the group's README, its workflows and CODEOWNERS, the knowledge base, "
             "the registry of openings and the catalog of findings",
             all((hub / f).is_file() for f in ("hub.yaml", "README.md", ".github/workflows/hub.yml", ".github/workflows/hub-check.yml",
                                               ".github/CODEOWNERS", "knowledge/index.md", "openings/catalog.json", "findings/catalog.json")))

        # ---- two members: each a local repository pushed to a bare one standing in for GitHub, with its own tools/ and factory/
        def member(repo: str, version: str, owners: str) -> tuple:
            origin = work / "github" / f"{repo}.git"
            origin.parent.mkdir(parents=True, exist_ok=True)
            H._g(work, "init", "-q", "--bare", "-b", "main", str(origin))
            ws = work / "members" / repo.split("/")[1]
            ws.mkdir(parents=True)
            H._g(ws, "init", "-q", "-b", "main")
            H._g(ws, "remote", "add", "origin", str(origin))
            shutil.copytree(ROOT / "factory", ws / "factory", ignore=shutil.ignore_patterns("__pycache__"))
            (ws / "tools").mkdir()
            for t in sf.definition_tool().TOOL_FILES:
                (ws / "tools" / t).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / "tools" / t, ws / "tools" / t)
            (ws / "studies").mkdir()
            (ws / "factory-pin.yaml").write_text(yaml.safe_dump({"source": "https://github.com/open-science-pillars/science-factory", "version": version,
                                                                 "commit": "0" * 40, "definition_sha256": "0" * 64, "tools_sha256": "0" * 64}))
            (ws / ".github").mkdir()
            (ws / ".github" / "CODEOWNERS").write_text(owners)
            return ws, origin

        a, a_origin = member(PUB, shared, "studies/*/lock-request/       @example-scientist-a @example-steward\n"
                                          "studies/*/signature-request/  @example-steward @example-other-steward\nknowledge-queue/  @example-steward\n")
        b, b_origin = member(PRIV, "0.20.0", "studies/*/lock-request/  @example-scientist-b\n")
        # the work in each, made with the tools in this process: a reviewed lead and a lock request in the public member, a draft
        # for the steward; a lock request in the private one
        quiet = contextlib.redirect_stdout(io.StringIO())  # what the tools print as they run in this process is not shown
        quiet.__enter__()
        H.waiting_tool._exploration_to_review(work, a, "X1")
        (a / "tracking-issues.yaml").write_text("explorations/X1: 14\n")
        lk = sf._fresh(a / "studies", "LOCKING", start=sf.A(id="LOCKING", question=sf.PLAN["question"], by="agent:coordinating"))
        lb = sf._fresh(b / "studies", "B1", start=sf.A(id="B1", question=sf.PLAN["question"], by="agent:coordinating"))
        for s in (lk, lb):
            sf.cmd_test(s, sf.A(what="known-answers", by="agent:analysis"))
            sf.cmd_test(s, sf.A(what="working-data", by="agent:analysis"))
            sf.cmd_request_lock(s, sf.A(by="agent:coordinating"))
        (a / "knowledge-queue" / "pages").mkdir(parents=True)
        (a / "knowledge-queue" / "pages" / "a-pitfall.md").write_text(
            "---\n" + yaml.safe_dump({"type": "pitfall", "title": "The gauge reads high after a flood", "status": "draft",
                                      "generated": {"by": MODEL, "at": "2026-11-20T00:00:00Z"},
                                      "drafted_from": {"exploration": "X1", "notes": ["NOTE-001"], "by": "agent:curating"}}) + "---\n\n# A pitfall\n")
        for ws in (a, b):
            for args in (("add", "-A"), ("commit", "-q", "-m", "the member's work"), ("push", "-q", "origin", "main")):
                H._g(ws, *args)
        quiet.__exit__(None, None, None)

        # ---- each member's own workflow steps, as the templates say them, run with bash
        gh = 'gh() { n="${2##*/}"; printf \'{"%s": ["example-scientist-a"]}\\n\' "$n"; }\n'  # never `gh` itself: this answers for issue 14

        def workflow_steps(ws: Path, repo: str, template: str, names: tuple) -> None:
            spec = yaml.safe_load((ROOT / "factory" / "harnesses" / "github" / template).read_text())
            runs = {s.get("name"): s["run"] for job in spec["jobs"].values() for s in job["steps"] if s.get("run")}
            text = gh + "\n".join(runs[n] for n in names)
            text = text.replace("${{ github.sha }}", H._g(ws, "rev-parse", "HEAD")).replace("${{ github.repository }}", repo)
            tmp = work / "runner" / f"{ws.name}-{template}"
            tmp.mkdir(parents=True)
            env = {k: v for k, v in QUIET_ENV.items() if k in ("PATH", "HOME", "LANG", "TZ") or k.startswith("UV_")}
            env.update(RUNNER_TEMP=str(tmp), GITHUB_STEP_SUMMARY=str(tmp / "summary.md"), GITHUB_REPOSITORY=repo)
            ran(["bash", "-e", "-c", text], cwd=ws, env=env)

        for ws, repo in ((a, PUB), (b, PRIV)):
            workflow_steps(ws, repo, "report.workflow.yml", ("The report as report.json, on the branch factory-status, where a hub reads it",))
            workflow_steps(ws, repo, "waiting.workflow.yml", ("What waits on a person, in plain words, to the job summary",
                                                              "The list as waiting.json, with each tracking issue's assignees, on the branch "
                                                              "factory-status, where a hub reads it"))
        listed = H._g(a_origin, "ls-tree", "--name-only", "factory-status").split()
        wa = json.loads(H._g(a_origin, "show", "factory-status:waiting.json"))
        step("the members' own workflow steps, run as the templates say them, put report.json and waiting.json on the branch factory-status "
             "of the repository standing in for GitHub, the second run adding to what the first pushed, and the tracking issue's assignees in it",
             listed == ["report.json", "waiting.json"] and wa["repository"] == PUB and wa["assignees"] == {"14": ["example-scientist-a"]}
             and H._g(b_origin, "ls-tree", "--name-only", "factory-status").split() == ["report.json", "waiting.json"])

        # ---- the hub reads them: the public member through a stand-in for GitHub's raw files, with no token; the private one from a clone
        b_clone = work / "hub-side" / "private-clone"
        H._g(work, "clone", "-q", str(b_origin), str(b_clone))
        H._g(b_clone, "fetch", "-q", "origin", "factory-status:factory-status")
        url, seen, stop = H._stand_in({PUB: (a_origin, "public")}, "never-used")
        readers = ("--github-at", url, "--member-clone", f"{PRIV}={b_clone}")
        said = hub_cli("check", "--hub", hub, *readers).stdout
        print("\n" + said)
        step("check reads both pins and lists them beside the shared version, naming the private member as behind and as naming only one "
             "person, which can lock nothing for real",
             said.startswith("hub check: VALID") and f"| {PUB} | {shared} |" in said and f"| {PRIV} | 0.20.0 |" in said
             and f"{PRIV} is behind the shared factory" in said and f"{PRIV} names only one person" in said)
        step("the public member was read from the stand-in's raw files, and no request carried a token", seen and all(s["auth"] is None for s in seen))
        hub_cli("check", "--hub", hub, "--github-at", url, expect=2)
        hub_cli("gather", "--hub", hub, "--github-at", url, "--out", work / "view-without-the-clone")
        lone = json.loads((work / "view-without-the-clone" / "report.json").read_text())
        step("without the private member's clone and without a token, check is not validated, and the page lists that member as not read, "
             "with why, rather than leaving it out", [x["member"] for x in lone["not_read"]] == [PRIV]
             and "no token is in the environment" in " ".join(lone["not_read"][0]["why"]))
        hub_cli("gather", "--hub", hub, *readers, "--html", work / "site" / "index.html")
        rep = json.loads((hub / "view" / "report.json").read_text())
        page = (work / "site" / "index.html").read_text()
        step("gather writes one combined report and one combined waiting list; the public page lists the private member as read and does "
             "not show what it holds", [x["member"] for x in rep["read"]] == [PUB, PRIV] and not rep["not_read"]
             and [(x["member"], x["shown"]) for x in rep["members"]] == [(PUB, True), (PRIV, False)]
             and "<script" not in page and "read, not shown" in page)
        steward = json.loads(hub_cli("waiting", "--hub", hub, "--person", "example-steward", "--json").stdout)
        scientist = json.loads(hub_cli("waiting", "--hub", hub, "--person", "example-scientist-a", "--json").stdout)
        print("\n" + hub_cli("waiting", "--hub", hub, "--person", "example-steward").stdout)
        step("waiting, filtered by person: the steward is waited on for the lock request (CODEOWNERS) and the draft; the scientist for the "
             "lock request and the so what (the tracking issue's assignee)",
             sorted(i["what"] for g in steward["groups"] for i in g["items"]) == ["draft-awaiting-the-steward", "lock-request-not-merged"]
             and sorted(i["what"] for g in scientist["groups"] for i in g["items"]) == ["lock-request-not-merged", "so-what-wanted"])
        stop()
        stop = None

        # ---- the catalog of findings: a practice finding, refused; a signed one confirmed by a stand-in in this process
        with contextlib.redirect_stdout(io.StringIO()):
            H._practice_signed(a, work)
        said = hub_cli("add-finding", "--hub", hub, "--member", PUB, "--study", a / "studies" / "PRACTICE", "--by", "platform:github", expect=2).stderr
        step("a practice finding never enters the catalog: the command line refuses it", "a practice finding never enters" in said)
        said = hub_cli("add-finding", "--hub", hub, "--member", PUB, "--study", a / "studies" / "PRACTICE", "--by", "agent:coordinating", expect=2).stderr
        step("and no agent writes into the catalog", "never writes into the catalog" in said)
        signed_at = work / "signed"
        signed_at.mkdir()
        sf.STAND_INS_COUNT = True  # inside this script's process only, as the self-tests do: a stand-in's answer counts here and nowhere else
        with contextlib.redirect_stdout(io.StringIO()):
            made = H._signed_study(signed_at, a, hub)
            sf.PLATFORM_CALL = made["verified"]
            got = H.add_finding(hub, PUB, made["study"].d, "platform:github")
        H._g(hub, "merge", "-q", "--no-ff", "-m", "Merge the finding (a steward's merge, here by git)", got["branch"])
        problems, n = H.catalog_problems(hub)
        step("a signed finding whose lock and signature a stand-in for GitHub confirms, in this process, enters the catalog on a branch a "
             "steward merges, and the catalog checks out here", n == 1 and problems == [])
        sf.PLATFORM_CALL, sf.STAND_INS_COUNT = None, False
        found = json.loads(hub_cli("findings", "list", "--hub", hub, "--data", "gauge-2025", "--json").stdout)
        step("the command line finds it by the data its opening opened", [f["id"] for f in found] == [got["item"]] and found[0]["verdict"] == "supported")
        said = hub_cli("findings", "check", "--hub", hub, expect=1).stdout
        step("and the command line's check refuses it: a stand-in's answer is no verification outside a test, and nothing here asked GitHub",
             "confirmed by a stand-in for GitHub" in said and "findings check: FAIL" in said)
    finally:
        if stop:
            stop()
    print(f"\nhub example: PASS ({len(steps)} steps)")
    if opts.remove:
        shutil.rmtree(work, ignore_errors=True)
    else:
        print(f"The scratch folder is {work}: the hub in hub/, the members in members/, the repositories standing in for GitHub in github/.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
