# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml"]
# ///
"""Extensions by reference, end to end in a scratch folder, with every step checked.

It makes a source repository (a local git repository standing in for one on
GitHub) holding a skill and a small knowledge base in the Open Knowledge
Format, and a study repository holding its own copy of tools/ and factory/.
Then, with the study repository's own tools:

  - a reference to the skill (for the analysis agent alone) and one to the
    knowledge base, each pinned to a commit, are fetched into vendored
    copies under factory/vendor/, and the definition is valid;
  - the knowledge tool reads this repository's own base and the referenced
    one together, each page with its base, its commit and who signed it;
  - a study is locked in practice; its lock binds the references;
  - moving the knowledge base's reference to a newer commit is refused while
    the study is locked and not closed; carried on its old version by a
    person, the bump goes through and writes the pull request's description;
  - the opening of the locked study is then refused: the definition changed
    after the lock, and the refusal names the reference that moved.

No agent and no language model runs here, and nothing reaches the network.
The scratch folder is left in place and its path printed; nothing is
written into the repository.

  uv run examples/extensions/run.py            run, check, and print where the output is
  uv run examples/extensions/run.py --remove   run, check, and remove the output
"""
import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import contextlib  # noqa: E402
import importlib.machinery  # noqa: E402
import importlib.util  # noqa: E402
import io  # noqa: E402
import os  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
MODEL = "extensions-example/no-model"  # what this script's agent events carry where a model's name would stand: no model runs in it
TOKENS = ("GH_TOKEN", "GITHUB_TOKEN", "SF_PLATFORM_TOKEN")
# uv refuses a setting of its own that is set and empty before it runs anything: commands get the environment without one
QUIET_ENV = {k: v for k, v in os.environ.items() if not (k.startswith("UV_") and not v.strip()) and k not in TOKENS and not k.startswith("GIT_")}


class _SourceOnly(importlib.machinery.SourceFileLoader):
    def get_code(self, fullname):
        return compile(self.get_data(self.path), self.path, "exec", dont_inherit=True)


def load(name: str, tools: Path):
    """A tool of the study repository, loaded from its source in this process."""
    path = tools / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path, loader=_SourceOnly(name, str(path)))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    ap.add_argument("--remove", action="store_true", help="remove the scratch folder when the run is over")
    opts = ap.parse_args()
    work = Path(tempfile.mkdtemp(prefix="extensions-example-")).resolve()
    steps = []

    def step(name: str, cond) -> None:
        steps.append(name)
        print(("ok    " if cond else "FAIL  ") + name, flush=True)
        if not cond:
            raise AssertionError(name)

    def ran(command: list, cwd: Path, expect: int = 0) -> subprocess.CompletedProcess:
        done = subprocess.run([str(c) for c in command], cwd=cwd, capture_output=True, text=True, env=QUIET_ENV, stdin=subprocess.DEVNULL)
        if done.returncode != expect:
            raise AssertionError(f"`{' '.join(str(x) for x in command[:6])} ...` ended {done.returncode}, expected {expect}:\n{(done.stdout + done.stderr)[-1500:]}")
        return done

    def git(cwd: Path, *args) -> str:
        return ran(["git", "-c", "user.name=example", "-c", "user.email=example@example.org", "-c", "commit.gpgsign=false", *args], cwd).stdout.strip()

    def commit(cwd: Path, msg: str) -> str:
        git(cwd, "add", "-A")
        git(cwd, "commit", "-q", "-m", msg)
        return git(cwd, "rev-parse", "HEAD")

    # ---- a source repository: a skill and a knowledge base, at two commits
    src = work / "source"
    (src / "skills" / "tidy-a-table").mkdir(parents=True)
    (src / "kb" / "gotchas").mkdir(parents=True)
    git(src, "init", "-q", "-b", "main")
    (src / "skills" / "tidy-a-table" / "SKILL.md").write_text(
        "---\nname: tidy-a-table\ndescription: \"Tidy a table of readings before a look: one row per reading, dates as ISO dates.\"\n---\n\n"
        "# Tidy a table\n\nOne row per reading; a date column in ISO form; nothing dropped without a note.\n")
    (src / "kb" / "index.md").write_text('---\nokf_version: "0.2"\n---\n\n# A group\'s base\n')
    page = src / "kb" / "gotchas" / "stage-gauge-datum.md"
    page.write_text("---\ntype: dataset-gotcha\ntitle: The stage gauge datum moved in 2019\n"
                    "verified: { by: human:throwaway-placeholder, at: 2026-03-01T00:00:00Z }\nstatus: stable\n---\n\n"
                    "# The stage gauge datum moved in 2019\n\nCompare changes across the move, never levels.\n")
    first = commit(src, "a skill and a base")
    page.write_text(page.read_text() + "\nThe move was 0.12 m, by the agency's notice.\n")
    second = commit(src, "the base moves on")

    # ---- a study repository with its own copy of the factory
    ws = work / "study-repository"
    for part in ("factory", "tools", "methods", "openwiki"):
        shutil.copytree(ROOT / part, ws / part, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(ROOT / "examples" / "stand-alone" / "system-trial", ws / "examples" / "stand-alone" / "system-trial")
    f = ws / "factory"
    (f / "agents" / "analysis" / "skills" / "borrowed.yaml").write_text(
        f"# One skill of another repository, for the analysis agent alone.\nsource: {{repository: {src.as_uri()}}}\n"
        f"commit: \"{first}\"\ninclude: [tidy-a-table]\nwhy: the group tidies tables one way\n")
    agent = f / "agents" / "analysis" / "agent.md"
    agent.write_text(agent.read_text().replace('  - "skill:write-up-a-lead"\n', '  - "skill:write-up-a-lead"\n  - "skill:tidy-a-table"\n', 1))
    (f / "knowledge").mkdir()
    (f / "knowledge" / "group-base.yaml").write_text(
        f"# The group's knowledge base, read-only.\nsource: {{repository: {src.as_uri()}}}\npath: kb\ncommit: \"{first}\"\n")
    git(ws, "init", "-q", "-b", "main")
    tools = ws / "tools"
    said = ran(["uv", "run", tools / "check_factory.py"], ws, expect=1).stdout
    step("before the fetch, the definition is invalid and says each reference has no vendored copy",
         "borrowed.yaml has no vendored copy" in said and "group-base.yaml has no vendored copy" in said)
    said = ran(["uv", "run", tools / "extensions.py", "fetch"], ws).stdout
    step("the fetch resolves both references into vendored copies under factory/vendor/, each file by checksum",
         (f / "vendor/agents/analysis/skills/borrowed/tidy-a-table/SKILL.md").is_file() and (f / "vendor/knowledge/group-base/VENDORED.json").is_file()
         and said.count("fetched ") == 2)
    said = ran(["uv", "run", tools / "check_factory.py"], ws).stdout
    step("the definition is valid, the referenced skill held to the same checks as a local one", "check-factory: VALID" in said)
    listed = ran(["uv", "run", tools / "extensions.py", "list"], ws).stdout
    step("the list names each reference, its pin, and that its copy is the bytes it records",
         listed.count("fetched, and the bytes match") == 2 and first[:12] in listed)
    said = ran(["uv", "run", tools / "knowledge.py", "about", "--question", "did the stage gauge datum move", "--factory", "factory"], ws).stdout
    step("the knowledge tool reads this repository's base and the group's together; the group's page says its base, its commit and who signed it",
         "SIGNED by human:throwaway-placeholder" in said and "in the base group-base" in said and f"commit {first[:12]}" in said)
    commit(ws, "the factory, with a skill and a knowledge base by reference")

    # ---- a study, locked in practice, then the reference moves
    sf = load("sf", tools)
    sf.Study.default_model, sf.Study.default_route, sf.PLATFORM_CALL = MODEL, sf.PRACTICE, sf._dead_platform
    with contextlib.redirect_stdout(io.StringIO()):
        study = sf._fresh(ws / "studies", "S1", start=sf.A(id="S1", question=sf.PLAN["question"], by="agent:coordinating"))
        sf.cmd_test(study, sf.A(what="known-answers", by="agent:analysis"))
        sf.cmd_test(study, sf.A(what="working-data", by="agent:analysis"))
        sf.cmd_lock(study, sf.A(by="human:throwaway-placeholder", evidence=sf.URL, local_practice=True))
    bound = study.last("lock.recorded")["data"]["definition"]
    step("a study locked in practice binds the definition with both references and the group's base by commit",
         bound["extensions"]["knowledge/group-base.yaml"]["commit"] == first
         and any(b["name"] == "group-base" and b["commit"] == first for b in bound["knowledge"]))
    commit(ws, "a study, locked in practice")
    said = ran(["uv", "run", tools / "extensions.py", "bump", "knowledge/group-base.yaml", "--to", second], ws, expect=2).stderr
    step("moving the base while the study is locked and not closed is refused, and says why", "studies/S1 is locked and not closed" in said)
    fu = load("factory_update", tools)
    (ws / fu.PIN).write_text(fu.pin_text({"source": "https://github.com/example-org/science-factory", "version": str(bound["version"]),
                                          "commit": "a" * 40, "definition_sha256": "b" * 64, "tools_sha256": "c" * 64, "carried_on_old_version": []}))
    commit(ws, "a pin (made up for this example)")
    body = work / "bump-pull-request.md"
    said = ran(["uv", "run", tools / "extensions.py", "bump", "knowledge/group-base.yaml", "--to", second, "--carry-on-old-version", "studies/S1",
                "--body-out", body], ws).stdout
    text = body.read_text()
    step("carried on its old version by a person, the bump goes through, and its pull request names the move and the changed page by title",
         "check_factory: valid" in said and f"moves from {src.as_uri()} at commit {first[:12]}" in text
         and "gotchas/stage-gauge-datum.md (The stage gauge datum moved in 2019)" in text and "`studies/S1`" in text)
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            sf.cmd_open_held_out(study, sf.A(test="held-out", by="agent:coordinating", local_practice=True))
            refusal = ""
        except sf.Refused as r:
            refusal = str(r)
    step("the locked study's opening is refused here: the definition changed after the lock, and the refusal names the reference that moved",
         "definition changed after the lock" in refusal and "knowledge/group-base.yaml" in refusal and not study.last("opening.started"))
    print(f"\nextensions example: PASS ({len(steps)} steps)")
    if opts.remove:
        shutil.rmtree(work, ignore_errors=True)
    else:
        print(f"The scratch folder is {work}: the source in source/, the study repository in study-repository/, the bump's description in "
              "bump-pull-request.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
