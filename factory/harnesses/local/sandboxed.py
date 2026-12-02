#!/usr/bin/env -S uv run --no-config --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml"]
# ///
"""sandboxed: start the agent's whole session with the acts ledger denied to it (local mode).

  sandboxed.py [--repo DIR] -- COMMAND [ARGS...]    for example: sandboxed.py -- claude
  sandboxed.py --selftest

It becomes COMMAND with the ledger's guard on (tools/sandbox.py, `ledger_command`: read and run anything, write anything but the
ledger's folder, acts/ at the repository's top), so the session and everything it starts can read the ledger and never write
it. The guard is the kernel's: Landlock on Linux, Seatbelt on macOS (sandbox-exec with a profile that denies writing the
ledger's folder). The act commands (`sf.py register`, `sign-off`, `retry-unblinding` and the long forms) refuse unless they can write the ledger, so none of
them can run inside this session. Where the machine has no kernel backend it says so on standard error and starts the command
all the same: then the rendered Claude Code settings are the only guard, and every local standing says so. Before the guard
goes on it makes the folders the agents write in (harness.yaml, `folders_made_at_start`): nothing new can be made at the
repository's top inside the session.
"""
import sys

sys.dont_write_bytecode = True
# The clean start, the uv configuration guard and the source-only loader, held once in tools/_start.py and run from its
# source text before anything is imported (docs/WHAT-IS-ENFORCED.md, rows 1.19 and 1.34).
_start = __file__.replace("\\", "/").rpartition("/")[0] + "/../../../tools/_start.py"
exec(compile(open(_start, encoding="utf-8").read(), _start, "exec", dont_inherit=True), globals())

import os  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

import yaml  # noqa: E402

HERE = Path(__file__).resolve().parent


def working_folders() -> tuple:
    """The folders at the repository's top that the agents write in, as harness.yaml names them. Inside the session nothing new can
    be made at the top itself (the kernel's guard grants writing below it and never the top, which holds the ledger's folder), so
    the launcher makes them first."""
    return tuple(yaml.safe_load((HERE / "harness.yaml").read_text()).get("folders_made_at_start") or ())


WORKING_FOLDERS = working_folders()


def ledger_dir(repo: Path) -> Path:
    """The folder of the ledger, as this harness names it, from the repository's top."""
    spec = yaml.safe_load((HERE / "harness.yaml").read_text())
    return (Path(repo).resolve() / spec["ledger"]["path"]).parent


def main(argv: list) -> int:
    if argv == ["--selftest"]:
        return selftest()
    repo = Path(".")
    if argv[:1] == ["--repo"] and len(argv) > 1:
        repo, argv = Path(argv[1]), argv[2:]
    if argv[:1] != ["--"] or len(argv) < 2:
        print("usage: sandboxed.py [--repo DIR] -- COMMAND [ARGS...]", file=sys.stderr)
        return 2
    sandbox = neighbour("sandbox")
    made = [f for f in WORKING_FOLDERS if not (Path(repo) / f).exists()]
    for f in made:
        (Path(repo) / f).mkdir()
    print("sandboxed: nothing new can be made at the repository's top inside the session; the agents write in "
          + ", ".join(f"{f}/" for f in WORKING_FOLDERS) + " (the intake files, the request and the fit note, go in intake/)"
          + (f"; made now: {', '.join(made)}" if made else ""), file=sys.stderr)
    command, why = sandbox.ledger_command(ledger_dir(repo), argv[1:])
    print("sandboxed: " + (f"NOT ENFORCED BY THE KERNEL: {why}" if why else sandbox.ledger_guard()["words"]) + f"; the ledger: {ledger_dir(repo)}",
          file=sys.stderr)
    sys.stderr.flush()
    os.execvp(command[0], command)


def selftest() -> int:
    sandbox = neighbour("sandbox")
    results = []
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t).resolve()
        (repo / "acts").mkdir()
        (repo / "studies").mkdir()
        ledger = repo / "acts" / "ledger.jsonl"
        ledger.write_text("")
        probe = ("import sys\nfor p, what in ((sys.argv[1], 'ledger'), (sys.argv[2], 'study')):\n    try:\n        open(p, 'a').close(); print(what, 'written')\n"
                 "    except PermissionError:\n        print(what, 'denied')\n    print(open(sys.argv[1]).read() == '', 'read')\n")
        done = subprocess.run([sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()), "--repo", str(repo), "--", sys.executable, "-I", "-c", probe,
                               str(ledger), str(repo / "studies" / "log.jsonl")], capture_output=True, text=True)
        guard = sandbox.ledger_guard()
        if guard["kernel"]:
            results.append((f"inside the sandbox ({guard['backend']}) the session can read the ledger and cannot write it, and can write a study",
                            "ledger denied" in done.stdout and "study written" in done.stdout and "True read" in done.stdout
                            and guard["words"] in done.stderr))
        else:
            results.append(("with no kernel backend the launcher says so and starts the command, which can write the ledger",
                            "NOT ENFORCED BY THE KERNEL" in done.stderr and "ledger written" in done.stdout))
        with open(ledger, "a"):
            pass
        results.append(("outside the sandbox the same ledger can be written", True))
        results.append(("the launcher refuses to start without a command", main(["--repo", str(repo)]) == 2))
    with tempfile.TemporaryDirectory() as t:  # factory version 0.47.0: the folders the agents write in are made before the guard goes on
        repo = Path(t).resolve()
        (repo / "acts").mkdir()
        probe = ("import sys, os\nfor p in sys.argv[1:]:\n    try:\n        os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').close(); print(p.rsplit('/', 2)[-2], 'made')\n"
                 "    except PermissionError:\n        print(p.rsplit('/', 2)[-2], 'denied')\n")
        done = subprocess.run([sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()), "--repo", str(repo), "--", sys.executable, "-I", "-c", probe,
                               str(repo / "intake" / "request.md"), str(repo / "intake" / "fit.yaml"), str(repo / "studies" / "x.txt")],
                              capture_output=True, text=True)
        made = [f for f in WORKING_FOLDERS if (repo / f).is_dir()]
        results.append(("the launcher makes the folders the agents write in (" + ", ".join(WORKING_FOLDERS) + ") before the guard goes on, and "
                        "says so, so the intake files can be written inside the session in intake/",
                        made == list(WORKING_FOLDERS) and done.stdout.count("intake made") == 2 and "studies made" in done.stdout
                        and "intake/" in done.stderr))
    for name, passed in results:
        print(("PASS  " if passed else "FAIL  ") + name)
    good = all(p for _n, p in results)
    print(f"selftest: {'PASS' if good else 'FAIL'} ({sum(p for _n, p in results)} of {len(results)})")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
