#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml", "duckdb"]
# ///
"""sf: the study tool. It keeps the study log and holds a study to its stages.

One study is one directory: an analysis plan (analysis-plan.yaml: the
question, the quantity estimated, which data is working data and which is
held out, the code, and the decision rules), a study log (study-log.jsonl),
run receipts (a run receipt is the record a run writes, with its code and
inputs by checksum and every number it produced), notes and reviews. The
tool only ever adds to the study log and chains each event to the one
before it by hash, so a later edit can be detected against a commit or a
log fingerprint posted outside the workspace (the third limit below says
what that does not cover). This tool holds no opinion and runs no language
model. It keeps the order of events honest.

Commands, by stage. Each has one name.

  Ask
    start                 a study exists; with --request, the request it
                          answers is bound to it by checksum. A release
                          is bound too: its cut-off and the working data
                          by checksum, from the exploration's start (a
                          hand-over) or from a next-release proposal
                          (--fresh-data, --working-data)
    status                where the study stands, read from the definition's stages
    close                 the study ends: answered already, a signed
                          result, or a recorded decision not to sign
  Plan
    fit                   the coordinating agent's fit note at intake: how
                          well the question suits agents, a verdict, and
                          what it needs from a person; advice that blocks
                          nothing
    check-plan            the analysis plan is complete and well formed
  Test (repeat freely; every attempt is logged)
    test known-answers    synthetic data with the truth put in
    test working-data     data already looked at
    rehearse              a required rehearsal of what the opening
                          depends on (its fetch, the form of the finding)
    held-out-change       the coordinating step records that what the
                          plan holds out has changed, and why; without
                          it the tests and the lock refuse a plan whose
                          held-out block is not the one on record
  Check once, on fresh data (the tools call it held-out data)
    request-lock          write the lock request into the study: an
                          evidence summary in plain words and a manifest
                          of checksums, once the tests have passed on
                          exactly this plan and code and every decision
                          rule has met its criteria. Nothing is locked
    check-request         does a request still match the files? (the
                          required check of the pull request)
    lock                  the lock itself, which is a person's act. In a
                          real study it is the merge of the pull request
                          that carries the request, on the protected
                          branch, recorded with --record-merge by the
                          job that follows the merge. What that records
                          is a merge found with git, which says nothing
                          about people. --local-practice records a lock
                          typed at a command line, for trying the tools
                          out: such a study says so everywhere and never
                          closes as a signed finding
    verify-acts           ask the platform (over https, with a token
                          from the environment) whether the lock and the
                          signature are merges of approved pull requests
                          on the protected branch, and record what it
                          said. Only its answer makes an act `verified`;
                          with no network or token the result is `not
                          checked`, never a pass. Anybody can run it,
                          at any time, also on a closed study
    open-held-out         the access gate fetches the held-out data
                          and runs the locked analysis, once; the
                          opening is used up the moment it starts. It
                          needs a lock that git finds as a merge on the
                          protected branch, reachable from what is
                          checked out, whose manifest matches the files;
                          a definition that has not changed since the
                          lock; and the platform's word, asked at the
                          opening, that people approved that merge. In a
                          place with no network a person may open on the
                          merge alone (--people-not-verified REASON):
                          that is logged, and the study is not signed
                          until somebody verifies it. For a release it
                          refuses working data changed since the lock,
                          says it is waiting while the release cannot be
                          out, and runs nothing on fresh data with a date
                          on or before the cut-off
    void-unread           a person voids an opening whose fetch failed
                          and left nothing behind
  Review, sign and learn
    attach                the written finding joins the record; its first
                          line says so when the lock is not verified
    show-finding          the finding under a first line that says how
                          its two acts stand now
    review                a review agent that did none of the study
                          records approve or block, after the finding
    request-signature     write the signature request into the study:
                          the finding, the review, the outcome, and
                          what merging would sign. Nothing is signed
    signature             the steward signed, or declined, which finding,
                          and where: the merge of the pull request that
                          carries the request (--record-merge), or, for
                          practice, typed (--local-practice)
    note                  something missing or wrong, with evidence
    curation-list         open notes, for the curating agent
    resolve               a note is accepted, linked or declined
    scorecard             the definition's checks for this study
    contribution          who did each step, from the logs of the study
                          and the exploration it came from: a paragraph
                          for a paper, and what the logs cannot show
    log-change            a change to the definition, with its prediction
  The log
    fingerprint           the log's fingerprint, to post outside the workspace
    check-log             everything re-checked from the files and
                          against posted fingerprints
    selftest              the tool tests itself, attacks included

What a command is. Every command in a plan (a test, a fetch, a rehearsal
step) is a launcher the tool knows, then a script file, then the script's
own arguments. The launchers are `{python}` followed directly by the
script, and `uv run` followed by the script (a file whose name ends in
.py, or any file after --script). The script has to exist, and the lock
binds it and prints, for each command, which script that is. Anything the
tool cannot take apart this way is refused by the plan check, whatever the
program: a shell, `env`, `make`, `{python} -c`, `uv run python`. This is a
rule about what is allowed, not a list of what is not, because a script
named inside another program's text is a script the lock never sees.

How a command runs. Like a look of the exploring tool, through
tools/fence.py: in a scratch copy of the study that holds no study log, no
notes and no verdicts; with an interpreter prepared before it starts
(`uv run` does not run the launcher beside the script: uv builds a
throwaway environment from the script's own inline dependencies, from
wheels only, and a project file above the study is not used); under the
kernel fence where the machine has one, so that it can read its copy, the
folders of the files the lock binds and the system's folders, and write
its copy and nothing else; and with a keeper that ends whatever it leaves
running. What it wrote is brought back into the study afterwards; a change
to a file the tool keeps fails the run. Every command of this tool refuses
to run when a step of a plan, a look or a keeper is anywhere above it.

What a command is given. Its environment is built, not inherited: a PATH
of its interpreter's folder and the system's, a home, a temporary folder
and a bytecode cache inside its scratch folder, the caller's language and
time zone when they are plain names, three Python settings and a mark the
tool makes itself, and the names its plan step lists under
`passes_environment` (a data provider's token on a fetch). No UV_
variable, certificate setting or folder of the caller's arrives. The
names a step was given, never the values, are recorded in its event, with
whether the kernel fence was applied and tried. git, which the tool also
runs, is given a short list of its own.

What "the code" means here. The code list in the plan; the script every
command runs; every other existing file a test, fetch or rehearsal command
names, inside the study or outside it, each word read from the study
directory and never from where the tool was called; every file a rehearsal
lists under `needs`; everything Python could import from the folder of one
of those (every .py, every .pyc and extension module sitting there, and
every package folder, all the way down), because a script imports its
neighbours; when a command runs through `uv run`, the settings uv reads
from the study directory and every folder above it (pyproject.toml,
uv.toml, uv.lock, .python-version); and this file. A .venv folder in one
of those places, whose interpreter uv runs, is recorded by the lock (its
pyvenv.cfg and its interpreter) and the opening refuses one that appeared
or changed since. The plan's declared outputs are left out: its
receipts, its held-out data path, and the files a step says it writes,
which the tool removes before a test or a rehearsal and requires absent
before an opening. A path under one of the plan's roots that does not
exist is recorded as missing, so the identity never changes silently with
what is checked out. Folders named __pycache__ are not hashed: every
command the tool runs has Python's bytecode cache pointed at a new empty
folder, so nothing in them is ever loaded. The code is not every imported
library and it is not the interpreter: both are stated limits.

What it cannot do, in four lines; docs/WHAT-IS-ENFORCED.md sets each out.
One: it cannot stop anybody reading public data outside the tool.
Two: a name typed in a log proves nothing about who acted, so a real
study's lock and signature are pull requests, and only the platform's own
answer (`verify-acts`) makes either one `verified`.
Three: a log rewritten from its first line checks out on its own; a
rewrite shows only against a commit or a fingerprint posted elsewhere.
Four: it cannot defend itself against the Python it runs in; it restarts
itself in a clean one, and what ran before that has already run.

Usage: sf.py <command> --study STUDY_DIR [...]; sf.py selftest
"""
import sys

sys.dont_write_bytecode = True  # the tool never leaves bytecode beside its own source
if __name__ == "__main__" and not (sys.flags.isolated and sys.flags.no_site and "sf-no-bytecode" in str(sys.pycache_prefix)):
    # A clean start. This tool runs itself again in a Python that reads no PYTHON variable, no user site, no start-up
    # file (.pth, sitecustomize) and not the folder this file is in, so that none of those can change what it does.
    # What a hostile environment ran before this line has already run: a stated limit (docs/WHAT-IS-ENFORCED.md).
    import os
    _again = [sys.executable, "-I", "-S", "-B", "-X", "pycache_prefix=" + ("/dev/null/sf-no-bytecode" if os.name == "posix" else os.path.join(os.environ.get("TEMP", "."), f"sf-no-bytecode-{os.getpid()}")), os.path.abspath(__file__), *sys.argv[1:]]
    # uv's own configuration (A6-09). `uv run` reads a uv.toml, a pyproject.toml's [tool.uv] and a .python-version from the folder
    # it runs in and every folder above, and they choose this tool's interpreter and where its packages come from, before any
    # line here runs. When uv started this process without `--no-config` and such a file is at or above the repository or the
    # working folder, the tool refuses, saying so, before it imports a package. Read from /proc on Linux; elsewhere, uv's mark.
    def _uv_config_refusal():
        import re as _re
        try:
            _pp = os.getppid()
            _words = open(f"/proc/{_pp}/cmdline", "rb").read().decode(errors="replace").split("\0")
            _by_uv = os.path.basename(os.readlink(f"/proc/{_pp}/exe")) == "uv" or os.path.basename(_words[0]) == "uv"
        except OSError:
            _words, _by_uv = [], bool(os.environ.get("UV"))
        if not _by_uv or "--no-config" in _words or os.environ.get("UV_NO_CONFIG", "").lower() in ("1", "true", "yes", "on"):
            return None
        found = []
        for _top in dict.fromkeys([os.getcwd(), os.path.dirname(os.path.abspath(__file__))]):
            _d = os.path.abspath(_top)
            while True:
                for _n in ("uv.toml", "pyproject.toml", ".python-version"):
                    _f = os.path.join(_d, _n)
                    if os.path.isfile(_f):
                        try:
                            _t = open(_f, encoding="utf-8", errors="replace").read(200000)
                        except OSError:
                            _t = "unreadable"
                        if (_n == "uv.toml" or (_n == "pyproject.toml" and _re.search(r"(?m)^\s*\[+\s*tool\.uv", _t))
                                or (_n == ".python-version" and not _re.fullmatch(r"\s*((cpython-)?3(\.\d+){0,2}\s*)+", _t))):
                            found.append(_f)
                if os.path.dirname(_d) == _d:
                    break
                _d = os.path.dirname(_d)
        return sorted(set(found)) or None
    _cfg = _uv_config_refusal()
    if _cfg:
        sys.stderr.write("REFUSED: A UV CONFIGURATION AT OR ABOVE THE REPOSITORY OR THE WORKING FOLDER (" + ", ".join(_cfg) + ") CHOSE WHERE "
                         "THIS TOOL'S OWN PACKAGES AND INTERPRETER CAME FROM, AND UV READ IT. NOTHING WAS RUN. Start the tool with "
                         "`uv run --no-config " + sys.argv[0] + " ...` (or UV_NO_CONFIG=1), or remove that file.\n")
        sys.exit(2)
    if os.name == "posix":
        os.execv(sys.executable, _again)
    import subprocess
    sys.exit(subprocess.call(_again))
if __name__ == "__main__":
    # The packages this tool declares, from the environment its interpreter belongs to, put on the import path by
    # hand and last: nothing in that folder is run at start-up.
    import os
    import sysconfig
    _env = os.path.dirname(os.path.dirname(os.path.abspath(sys.executable)))
    _lib = ([os.path.join(_env, "lib", f"python{sys.version_info.major}.{sys.version_info.minor}", "site-packages"),
             os.path.join(_env, "Lib", "site-packages")] if os.path.isfile(os.path.join(_env, "pyvenv.cfg"))
            else [sysconfig.get_paths()["purelib"], sysconfig.get_paths()["platlib"]])
    sys.path += [p for p in dict.fromkeys(_lib) if os.path.isdir(p) and p not in sys.path]
if __name__ == "__main__" and not sys.flags.safe_path and sys.path:
    # Run as a script, Python puts the script's own folder first on the import path, so a file beside sf.py named
    # like a module it imports would be loaded in its place. `sys` is built in, so dropping the folder needs nothing
    # that could itself be shadowed.
    _own = __file__.replace("\\", "/").rpartition("/")[0]
    del sys.path[0]
    sys.path[:] = [p for p in sys.path if p != _own]

import argparse  # noqa: E402
import contextlib  # noqa: E402
import datetime as dt  # noqa: E402
import getpass  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import operator  # noqa: E402
import os  # noqa: E402
import platform  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import urllib.parse  # noqa: E402
from pathlib import Path  # noqa: E402

import yaml  # noqa: E402
import importlib.machinery  # noqa: E402
import importlib.util  # noqa: E402


class _SourceOnly(importlib.machinery.SourceFileLoader):
    """A module of this factory is loaded from its source text, compiled here, and never from cached bytecode beside it."""

    def get_code(self, fullname):
        return compile(self.get_data(self.path), self.path, "exec", dont_inherit=True)


def _source_spec(name, path):
    return importlib.util.spec_from_file_location(name, path, loader=_SourceOnly(name, str(path)))


def _beside(name: str):
    """Another file of this package, loaded from beside this one by its path, so that nothing can stand in for it by name."""
    if name not in sys.modules:
        import importlib.util
        spec = _source_spec(name, Path(__file__).resolve().parent / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
    return sys.modules[name]


fence = _beside("fence")  # how a script the tool does not trust is run: a plan's commands here, a look in explore.py


def fresh_tool():
    """tools/fresh_data.py: the proposal of the fresh data, made from metadata only, and the random draw."""
    return _beside("fresh_data")

try:
    import fcntl
except ImportError:  # not POSIX: appends are then unlocked, which is said here
    fcntl = None

# tests that repeat freely before the lock, and tests that open held-out data
FREE_TESTS, HELD_OUT_TESTS = ("known-answers", "working-data"), ("held-out", "independent-site")
TEST_NAMES = {"known-answers": "known-answer tests", "working-data": "working data"}
OPS = {">=": operator.ge, "<=": operator.le, ">": operator.gt, "<": operator.lt, "==": operator.eq}
ACTOR = re.compile(r"(human|agent):[A-Za-z0-9_.@/-]+")  # matched whole: a name with a line break after it is not a name
PLATFORM_ACTOR = re.compile(r"platform:[a-z][a-z0-9.-]{1,62}")  # who records an act that was a merged pull request: the host
PLACEHOLDER_ACTORS = ("human:you", "human:name", "human:id", "agent:name", "agent:id")
HOST = re.compile(r"^(?=.{4,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{1,62}$")
KEPT_PYTHON = ("PYTHONDONTWRITEBYTECODE", "PYTHONUNBUFFERED")  # the only PYTHON variables a command may run under
IMPORTABLE = (".py", ".pyc", ".so", ".pyd")  # what Python can import from a folder: source, bytecode, extension modules
TOOL = Path(__file__).resolve()
REPO = TOOL.parent.parent  # the repository: tools/ holds this file, factory/ the definition, methods/ the method scripts
FENCE = TOOL.parent / "fence.py"  # how every command of a plan is run; bound into every lock with this file
FACTORY = REPO / "factory"  # this factory's definition: a folder rooted at factory.yaml (tools/check_factory.py validates it)
# the statuses a log check can give; the others are built where they are decided
INVALID = "the study log or its files do not check out"
EXPLORATORY = "exploratory study"
NO_FINDING = "confirmatory study, waiting for the finding to be attached"
NO_REVIEW = "confirmatory study, waiting for the review agent"
READY = "confirmatory study, ready for the steward's signature"
SIGNED = "confirmatory study, signed by the steward"  # only with a lock and a signature that are both verified
AWAITING = "confirmatory study, signature recorded, awaiting verification"  # the steward decided `signed`; the people are not verified
PRACTICE_SIGNED = "practice study, signature typed at a command line: not a signed finding"
DECLINED = "confirmatory study, the steward declined to sign"
ACTS_BY_PEOPLE = ("lock.recorded", "signature.recorded")
HARNESS_PERSON = "human:blind-test-harness"  # the one named exception: the blind test harness records its own locks
# events an actor may have recorded and still be a review agent: reviews, notes and change records
NOT_PART_OF_THE_WORK = ("review.verdict", "note.raised", "note.resolved", "change.recorded")
# Paths inside a study that no plan may name as something a step writes: the tool or people write them
PROTECTED = ("study-log.jsonl", "analysis-plan.yaml", "scorecard.json", "curation-list.json", "request.md")
PROTECTED_FOLDERS = ("notes", "verdicts", "finding", "request", "exploration-figures", "lock-request", "signature-request")
ACT_FOLDERS = ("lock-request", "signature-request")  # what a person's act is asked for with; written by the tool only

# The criteria every decision rule must meet on the known-answer tests before the lock. The names are fields the
# known-answers receipt reports for the rule (under power_evidence.path), each a rate between 0 and 1.
REQUIRED_CRITERIA = {
    "false_confirm_at_edge_max": ("at most", "how often the rule confirms when the truth sits right at the difference that matters"),
    "false_refute_at_edge_max": ("at most", "how often the rule refutes when the truth sits right at the difference that matters"),
    "power_to_refute_when_false": ("at least", "how often the rule refutes when the idea is false"),
    "coverage_when_true": ("at least", "how often the interval covers the value that was put in"),
}
DIRECTION_OPS = {"at most": ("<=", "<"), "at least": (">=", ">")}

# Every key the plan check accepts. A key outside these is refused, so a misspelled key cannot hide.
PLAN_KEYS = ("study", "study_kind", "question", "quantity_estimated", "roots", "code", "data", "tests",
             "rehearsals", "rules", "openings_allowed", "planned_handling", "independence", "what_this_can_show",
             "overturn", "limitations", "scheduled_retest")
PLAN_NEEDS = {
    "study": "the study's id, such as STUDY-0002",
    "question": "one question, ending in a question mark",
    "quantity_estimated": "what is estimated, in a sentence or two",
    "data": "a mapping with `working` and `held_out`",
    "code": "a list of the files that make up the method",
    "tests": "a mapping with `known-answers`, `working-data` and `held-out`",
    "rules": "a list of decision rules",
    "openings_allowed": "1, or a mapping such as {held-out: 1}",
    "overturn": "what result would overturn the claim, in a sentence",
    "independence": "how independent the comparison record is, in a sentence",
    "limitations": "a list of what the study cannot show",
}
STUDY_KINDS = ("confirmatory", "system_trial")
DATA_KEYS = ("working", "held_out")
HELD_OUT_KEYS = ("window", "pair", "withheld_values", "path", "observation_metadata", "why_this_window", "metadata_note", "fresh_data")
TEST_KEYS = ("command", "receipt", "fetch", "data", "window", "pair", "writes", "passes_environment", "figures")
REHEARSAL_KEYS = ("id", "why", "steps", "receipt", "writes", "needs", "passes_environment", "figures")
PICTURES = (".svg", ".png", ".jpg", ".jpeg")  # what a step may declare as a figure: a picture a person looks at, at the lock or the signature
# The launchers the tool knows. A command is one of them followed by a script file, then the script's own
# arguments; the script is what the lock binds. Nothing else is run: not a shell, not a program that takes its
# code as text.
UV_RUN_FLAGS = ("--script", "--quiet", "-q", "--no-project", "--isolated", "--frozen", "--locked", "--offline",
                "--no-sync", "--no-cache")
UV_RUN_VALUED = ("--python", "-p")  # each takes one value: a version such as 3.12, never the path of an interpreter
UV_VERSION = re.compile(r"^[A-Za-z0-9.@<>=~!,*+-]+$")
# What `uv run` picks up from the folder it runs in (the study directory) and from every folder above it. When
# a plan has a `uv run` command, both kinds are held:
#   its settings, a project and a pinned Python version (UV_READS) are part of the code identity, like any file
#   a command names, so none can be planted, changed or removed after the lock;
#   a virtual environment folder (UV_ENVIRONMENT), whose interpreter uv runs, is recorded by the lock, and the
#   opening refuses one that appeared or changed since. One that was there at the lock and is gone is no
#   problem, so a lock made beside a developer's environment still opens from a fresh clone.
UV_READS = ("pyproject.toml", "uv.toml", "uv.lock", ".python-version", ".python-versions")
UV_ENVIRONMENT = ".venv"
LAUNCHERS = ("`{python}` followed by a script file, or `uv run` (with no options but "
             + ", ".join(UV_RUN_FLAGS + UV_RUN_VALUED) + ") followed by a script file whose name ends in .py")
# What a command the tool runs is given of the caller's environment: these names when they are set, every UV_
# variable, the names its plan step lists under `passes_environment`, and the three PYTHON settings the tool
# makes itself. Nothing else arrives: no token, no library path, no variable the plan did not ask for.
PASSED_ON = ("PATH", "HOME", "USER", "LOGNAME", "LANG", "LC_ALL", "LC_CTYPE", "TZ", "TMPDIR", "TERM",
             "XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_RUNTIME_DIR",
             "XDG_CONFIG_DIRS", "XDG_DATA_DIRS")
CERTIFICATES_AND_PROXIES = ("SSL_CERT_FILE", "SSL_CERT_DIR", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE",
                            "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY")
PASSED_ON += CERTIFICATES_AND_PROXIES + tuple(n.lower() for n in CERTIFICATES_AND_PROXIES)
SET_BY_THE_TOOL = ("PYTHONDONTWRITEBYTECODE", "PYTHONNOUSERSITE", "PYTHONPYCACHEPREFIX", "SF_INSIDE_A_STEP")
ENV_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
# The one required criterion no rule may waive: a rule has a refutation, and this is what shows it can refute.
NEVER_WAIVED = ("power_to_refute_when_false",)
RULE_KEYS = ("id", "role", "statement", "supported_if", "refuted_if", "power_evidence")
EVIDENCE_KEYS = ("path", "require", "waived")
ROLES = ("primary", "secondary")


class Refused(Exception):
    pass


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha_text(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def sha_file(p: Path) -> str | None:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def dig(obj, path: str):
    for part in path.split("."):
        obj = obj[part]
    return obj


def is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def holds(conds: list, receipt: dict) -> bool:
    """Every condition holds. A missing, non-numeric or non-finite field
    makes the whole thing false, so a refused estimate is never support."""
    try:
        for c in conds:
            v = dig(receipt, c["field"])
            if not is_num(v) or not OPS[c["op"]](float(v), float(c["value"])):
                return False
        return True
    except (KeyError, TypeError, ValueError):
        return False


def git(*args) -> subprocess.CompletedProcess | None:
    """Run git with the short list of variables every child of the tool gets (see PASSED_ON), so no GIT_
    variable and nothing else inherited can point it at another repository or at none. `--no-optional-locks`
    keeps a status query from writing to the repository."""
    env = {k: os.environ[k] for k in passed_names()}
    try:
        return subprocess.run(["git", "--no-optional-locks", *args], capture_output=True, text=True, env=env,
                              stdin=subprocess.DEVNULL)
    except OSError:
        return None


def repository_state(folder: Path) -> dict:
    """The commit a folder is checked out at and whether its work tree is clean."""
    top = git("-C", str(folder), "rev-parse", "--show-toplevel") if folder.is_dir() else None
    if top is None or top.returncode != 0:
        return {"commit": None, "clean": None, "note": "not in a git work tree"}
    head = git("-C", str(folder), "rev-parse", "HEAD")
    dirty = git("-C", str(folder), "status", "--porcelain")
    return {"repository": Path(top.stdout.strip()).name,
            "commit": head.stdout.strip() if head and head.returncode == 0 else None,
            "clean": (dirty.stdout.strip() == "") if dirty and dirty.returncode == 0 else None}


def visible_python_variables() -> list:
    return sorted(k for k, v in os.environ.items() if k.startswith("PYTHON") and k not in KEPT_PYTHON and v)


def refuse_dirty_environment() -> None:
    dirty = visible_python_variables()
    if dirty:
        raise Refused(f"{', '.join(dirty)} is set: every command of the study tool runs with a clean Python environment. "
                      f"Unset it and run again (only {' and '.join(KEPT_PYTHON)} may stay)")


def evidence_ok(url) -> bool:
    """An https link with a host name in it. `https://` and `https://.../pull/N` are not links to anything."""
    try:
        u = urllib.parse.urlsplit(str(url or ""))
        return u.scheme == "https" and bool(HOST.match((u.hostname or "").lower()))
    except ValueError:
        return False


def as_date(v) -> dt.date | None:
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    try:
        return dt.date.fromisoformat(str(v).strip())
    except ValueError:
        return None


def window_of(w) -> dict | None:
    """A window as two ISO dates, or None when it is not one."""
    if not isinstance(w, dict) or set(w) != {"start", "end"}:
        return None
    a, b = as_date(w["start"]), as_date(w["end"])
    return {"start": a.isoformat(), "end": b.isoformat()} if a and b and a <= b else None


class _NoDuplicateKeys(yaml.SafeLoader):
    """YAML keeps the last of two equal keys and says nothing. A plan must say one thing, so a repeat is refused."""


def _mapping(loader, node, deep=False):
    seen = set()
    for key_node, _ in node.value:
        key = loader.construct_object(key_node, deep=True)
        try:
            repeated = key in seen
            seen.add(key)
        except TypeError:
            raise Refused(f"analysis-plan.yaml uses something other than a word or a number as a key (line {key_node.start_mark.line + 1})")
        if repeated:
            raise Refused(f"analysis-plan.yaml gives the key `{key}` twice (the second time on line {key_node.start_mark.line + 1}); "
                          "YAML would keep only the last one, so say it once")
    return loader.construct_mapping(node, deep=True)


_NoDuplicateKeys.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)


def load_plan_text(text: str) -> dict:
    try:
        plan = yaml.load(text, Loader=_NoDuplicateKeys)
    except yaml.YAMLError as e:
        raise Refused(f"analysis-plan.yaml does not parse: {str(e).splitlines()[0]}")
    if not isinstance(plan, dict):
        raise Refused("analysis-plan.yaml is not a mapping of keys (see factory/templates/analysis-plan.yaml)")
    return plan


MODEL = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:@/-]{1,99}$")
NOT_A_MODEL = ("auto", "router", "inherit", "default", "none", "unknown", "model", "any")
NO_MODEL = ("an event an agent writes names the model that wrote it: pass --model <the model's name>. The model is declared by "
            "whoever calls the tool (a harness, or the agent itself) and nothing proves it; a person's event needs none")


COST_KEYS = ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens", "total_tokens", "cost_usd")


def parse_cost(text) -> dict | None:
    """`--cost NAME=NUMBER,...`: what the harness reported an agent's step cost, declared by the caller like the model and
    proven by nothing. Never required. The names are COST_KEYS; each number is zero or more."""
    if text is None or not str(text).strip():
        return None
    out = {}
    for part in str(text).split(","):
        k, sep, v = part.strip().partition("=")
        k = k.strip()
        if not sep or k not in COST_KEYS or k in out:
            raise Refused(f"--cost is NAME=NUMBER pairs separated by commas, each name once, from {', '.join(COST_KEYS)}")
        try:
            n = float(v)
        except ValueError:
            raise Refused(f"--cost: `{v.strip()}` is not a number")
        if not math.isfinite(n) or n < 0:
            raise Refused(f"--cost: {k} is a number of zero or more")
        out[k] = int(n) if n.is_integer() and k != "cost_usd" else n
    return out


def model_problem(model) -> str | None:
    """Why a value is not the name of a concrete model, or None."""
    m = str(model or "")
    if not MODEL.match(m):
        return "it is not a model's name (letters, digits and . _ : @ / -, with no spaces)"
    if m.casefold() in NOT_A_MODEL or m.casefold().startswith(("auto-", "auto:", "router:", "routers/")):
        return "it is a router or a stand-in, not a concrete model"
    return None


def models_recorded(ev: list) -> dict:
    """{actor: [models]} for every agent that wrote an event, in the order the models first appear. An event with
    no model (possible only in a log written before models were recorded, or by hand) shows as `none recorded`."""
    out = {}
    for e in ev:
        if str(e.get("actor", "")).startswith("agent:"):
            m = e.get("model") or "none recorded"
            if m not in out.setdefault(e["actor"], []):
                out[e["actor"]].append(m)
    return out


class Study:
    default_model = None  # a model for every agent event of this process; only the self-tests and the blind test harness set it
    default_route = None  # `practice` in the self-tests and the blind test harness, which type their locks; never set by a command

    def __init__(self, d):
        self.model = None  # the model the caller declares for the events of this command (--model)
        self.cost = None  # what the caller declares the step cost (--cost), never required
        given = Path(os.path.abspath(d))
        self.d = Path(d).resolve()
        if given.is_symlink() or given.parent.resolve() / given.name != self.d:
            raise Refused(f"the study directory {given} is reached through a symlink (it is really {self.d}). The record of "
                          "what has been opened sits beside the real directory, so name the real directory")
        self.log = self.d / "study-log.jsonl"
        self.plan_path = self.d / "analysis-plan.yaml"

    # ---- the study log --------------------------------------------------
    @staticmethod
    def _parse(text: str) -> list:
        out = []
        for i, ln in enumerate(text.splitlines()):
            if not ln.strip():
                continue
            try:
                e = json.loads(ln)
                if not isinstance(e, dict) or not {"seq", "at", "actor", "kind", "data", "prev", "hash"} <= set(e):
                    raise ValueError("not an event")
            except ValueError:
                raise Refused(f"the study log has an unreadable line ({i + 1})")
            out.append(e)
        return out

    def events(self) -> list:
        return self._parse(self.log.read_text()) if self.log.exists() else []

    @staticmethod
    def _digest(prev: str, body: dict) -> str:
        return hashlib.sha256((prev + json.dumps(body, sort_keys=True, separators=(",", ":"))).encode()).hexdigest()

    def _chain(self, ev: list) -> list:
        prev = "genesis"
        for i, e in enumerate(ev):
            body = {k: e[k] for k in ("seq", "at", "actor", "kind", "data")}
            if "model" in e:  # the model that wrote an agent's event is part of what the hash covers
                body["model"] = e["model"]
            if "cost" in e:  # and so is a cost declared with it
                body["cost"] = e["cost"]
            if e["seq"] != i or e["prev"] != prev or e["hash"] != self._digest(prev, body):
                return [f"study log broken at event {i} ({e.get('kind')})"]
            prev = e["hash"]
        return []

    def chain_problems(self) -> list:
        try:
            return self._chain(self.events())
        except Refused as r:
            return [str(r)]

    @contextlib.contextmanager
    def held(self):
        """The study log, held for one writer. Whatever is decided from the log and then written to it (the
        openings allowed, then the opening) is decided while it is held, so two commands cannot both pass."""
        self.d.mkdir(parents=True, exist_ok=True)
        with self.log.open("a+") as f:
            if fcntl:
                fcntl.flock(f, fcntl.LOCK_EX)
            yield f

    def read_held(self, f) -> list:
        f.seek(0)
        ev = self._parse(f.read())
        if self._chain(ev):
            raise Refused("the study log does not check out; nothing more is written to it")
        return ev

    @staticmethod
    def check_actor(actor) -> None:
        if PLATFORM_ACTOR.fullmatch(actor or ""):
            return  # only `--record-merge` takes one, and it checks the merge and the platform's record before it writes
        if not ACTOR.fullmatch(actor or ""):
            raise Refused("the actor is human:<id> or agent:<id>")
        if actor.lower() in PLACEHOLDER_ACTORS:
            raise Refused(f"`{actor}` is the placeholder from the documents; give the actor's own id, such as human:jdoe")

    def append(self, actor: str, kind: str, data: dict, f=None) -> dict:
        self.check_actor(actor)
        if PLATFORM_ACTOR.fullmatch(actor or "") and kind != "act.verification" and not (
                kind in ACTS_BY_PEOPLE and data.get("route") == "pull-request" and data.get("merge")):
            raise Refused("an actor `platform:<host>` records one thing only: a lock or a signature that was a merged pull request "
                          "(`--record-merge`), and the verification of one (`verify-acts`). Everything else is written by human:<id> or agent:<id>")
        if f is None:
            with self.held() as g:
                return self._append(g, actor, kind, data)
        return self._append(f, actor, kind, data)

    def _append(self, f, actor: str, kind: str, data: dict) -> dict:
        ev = self.read_held(f)  # the chain is re-read while the file is held
        if any(e["kind"] == "study.closed" for e in ev) and kind not in ("note.resolved", "change.recorded", "act.verification"):
            raise Refused("this study is closed; a new question is a new study that cites it")
        prev = ev[-1]["hash"] if ev else "genesis"
        body = {"seq": len(ev), "at": now(), "actor": actor, "kind": kind, "data": data}
        if str(actor).startswith("agent:"):
            model = self.model or Study.default_model
            if not model:
                raise Refused(NO_MODEL)
            why = model_problem(model)
            if why:
                raise Refused(f"--model `{model}`: {why}")
            body["model"] = str(model)
            if self.cost:
                body["cost"] = dict(self.cost)
        e = {**body, "prev": prev, "hash": self._digest(prev, body)}
        f.write(json.dumps(e, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())
        return e

    def committed_log(self) -> tuple:
        """(in a git work tree?, the study log as last committed or None).
        The commit history is the one record a workspace cannot quietly
        redo once it is pushed, so the opening and the log check lean on
        it. The tool takes any local commit; that the commit is a reviewed
        one on a protected branch is for the repository's settings on GitHub to hold."""
        try:
            top = git("-C", str(self.d), "rev-parse", "--show-toplevel")
            if top is None or top.returncode != 0:
                return False, None
            root = Path(top.stdout.strip()).resolve()
            rel = self.log.resolve().relative_to(root).as_posix()
            out = git("-C", str(root), "show", f"HEAD:{rel}")
            return True, (out.stdout if out and out.returncode == 0 else None)
        except (OSError, ValueError):
            return False, None

    def last(self, kind: str, **match):
        for e in reversed(self.events()):
            if e["kind"] == kind and all(e["data"].get(k) == v for k, v in match.items()):
                return e
        return None

    # ---- the analysis plan ----------------------------------------------
    def plan(self) -> dict:
        if not self.plan_path.is_file():
            raise Refused("there is no analysis-plan.yaml (the analysis plan) in this study")
        return load_plan_text(self.plan_path.read_text())

    def plan_sha(self) -> str:
        return sha_file(self.plan_path)

    def expand(self, token, plan: dict, study_dir: Path | None = None) -> str:
        """A word of a command with its roots filled in. `study_dir` stands in for the study when the command runs
        in a scratch copy of it; a plan's other roots are always the real folders, which a command only reads."""
        roots = plan.get("roots") if isinstance(plan.get("roots"), dict) else {}
        roots = {str(k): str((self.d / str(v)).resolve()) for k, v in roots.items()}
        try:
            return str(token).format(study=str(study_dir or self.d), python=sys.executable, **roots)
        except (KeyError, IndexError, ValueError):
            known = ", ".join("{" + k + "}" for k in ["study", "python", *roots])
            raise Refused(f"`{token}` names a root the analysis plan does not define (it can use {known})")

    def word(self, token, plan: dict) -> Path:
        """What a word of a command points at. A relative word is read from the study directory, where the
        command will run, and never from the directory the tool was called from."""
        return self.d / self.expand(token, plan)

    def declared_outputs(self, plan: dict) -> dict:
        """The paths the plan says a step writes, resolved, each with what declares it: the held-out data path,
        every receipt, and every `writes` entry. They are results, so they are not locked with the code."""
        out = {}

        def add(rel, what):
            if isinstance(rel, str) and rel:
                out.setdefault((self.d / rel).resolve(), what)
        held = (plan.get("data") or {}).get("held_out") or {}
        add(held.get("path"), "data.held_out.path")
        for t, spec in (plan.get("tests") or {}).items():
            spec = spec if isinstance(spec, dict) else {}
            add(spec.get("receipt"), f"tests.{t}.receipt")
            add(spec.get("data"), f"tests.{t}.data")
            for w in spec.get("writes") or []:
                add(w, f"tests.{t}.writes")
            for fig in figures_declared(spec):
                add(fig["file"], f"tests.{t}.figures")
        for i, reh in enumerate(plan.get("rehearsals") or []):
            reh = reh if isinstance(reh, dict) else {}
            add(reh.get("receipt"), f"rehearsals[{reh.get('id', i)}].receipt")
            for w in reh.get("writes") or []:
                add(w, f"rehearsals[{reh.get('id', i)}].writes")
            for fig in figures_declared(reh):
                add(fig["file"], f"rehearsals[{reh.get('id', i)}].figures")
        return out

    @staticmethod
    def commands(plan: dict) -> list:
        """Every command the plan would have the tool run, with where the plan says it."""
        out = []
        for t, spec in (plan.get("tests") or {}).items():
            spec = spec if isinstance(spec, dict) else {}
            for k in ("command", "fetch"):
                if isinstance(spec.get(k), list):
                    out.append((f"tests.{t}.{k}", spec[k]))
        for i, reh in enumerate(plan.get("rehearsals") or []):
            reh = reh if isinstance(reh, dict) else {}
            for j, st in enumerate(reh.get("steps") or []):
                if isinstance(st, list):
                    out.append((f"rehearsals[{reh.get('id', i)}].steps[{j}]", st))
        return out

    @staticmethod
    def importable(folder: Path) -> dict:
        """Everything Python could import from a folder, by path below it: every .py, every .pyc and extension
        module sitting in it, and everything of those kinds inside each sub-folder that is a package (it holds an
        __init__.py), all the way down. A file or a package added later changes this, which is the point."""
        out = {}
        try:
            entries = sorted(folder.iterdir())
        except OSError:
            return out
        for p in entries:
            if p.is_file() and p.suffix in IMPORTABLE:
                out[p.name] = sha_file(p)
            elif p.is_dir() and p.name != "__pycache__" and (p / "__init__.py").is_file():
                for base, dirs, files in os.walk(p):
                    dirs[:] = sorted(x for x in dirs if x != "__pycache__")
                    for name in sorted(files):
                        if Path(name).suffix in IMPORTABLE:
                            q = Path(base) / name
                            out[q.relative_to(folder).as_posix()] = sha_file(q)
        return out

    def uv_picks_up(self) -> dict:
        """The settings `uv run` would read from the study directory, where the tool runs it, and from every
        folder above it, by path from the study (UV_READS). Only what exists is listed, so one that appears
        later shows as new."""
        out = {}
        for up, folder in enumerate([self.d, *self.d.parents]):
            for name in UV_READS:
                if (folder / name).is_file():
                    out["{study}/" + "../" * up + name] = sha_file(folder / name)
        return out

    def uv_environments(self) -> dict:
        """Every virtual environment folder `uv run` would find from the study directory or a folder above
        it, by path from the study, each as one checksum over its pyvenv.cfg and the interpreter it holds
        (uv runs that interpreter). What else is inside it is not hashed."""
        out = {}
        for up, folder in enumerate([self.d, *self.d.parents]):
            venv = folder / UV_ENVIRONMENT
            if venv.exists() or venv.is_symlink():
                parts = ("pyvenv.cfg", "bin/python", "bin/python3", "Scripts/python.exe")
                out["{study}/" + "../" * up + UV_ENVIRONMENT] = sha_text("\n".join(f"{part} {sha_file(venv / part)}" for part in parts))
        return out

    def code_hashes(self, plan: dict) -> dict:
        """Everything that decides a result is locked: the plan's code
        list; every existing file a test command, a fetch or a rehearsal
        step names, inside the study or outside it (a script, a generator
        of known-answer test cases, a working-data fixture, a parameter
        file); and everything importable from the folder of one of those.
        The plan's declared outputs are left out. Keys are the unexpanded
        words, so the same plan hashes the same on another machine and
        from any directory the tool is called from."""
        tokens = [str(c) for c in plan["code"]]
        outputs = self.declared_outputs(plan)
        for _, argv in self.commands(plan):  # the script each command runs: bound even when absent, so the lock refuses
            launcher, script = launch(argv)
            if launcher and script not in tokens:
                tokens.append(script)
        for reh in plan.get("rehearsals") or []:
            tokens += [str(n) for n in (reh or {}).get("needs") or [] if str(n) not in tokens]
        for _, argv in self.commands(plan):
            for word in argv:
                word = str(word)
                for tok in ([word] + ([word.split("=", 1)[1]] if word.startswith("-") and "=" in word else [])):
                    if tok in tokens or tok == "{python}" or not tok:
                        continue
                    f = self.word(tok, plan)
                    if f.resolve() in outputs:
                        continue
                    rooted = tok.startswith("{") and not tok.startswith("{study}")
                    # a file is bound; a path under one of the plan's roots that does not exist is bound as missing,
                    # so the identity never changes silently with what happens to be checked out
                    if f.is_file() or (rooted and not f.exists()):
                        tokens.append(tok)
        out = {c: sha_file(self.word(c, plan)) for c in tokens}
        # the code that evaluates the rules is locked with them: this file, and the fence it runs every command through
        out["(the study tool)"] = f"{sha_file(TOOL)}+fence:{sha_file(FENCE)}"
        if uses_uv(plan):
            for key, sha in self.uv_picks_up().items():
                out.setdefault(key, sha)
        for c in tokens:
            folder = self.word(c, plan).resolve().parent
            prefix = c.rsplit("/", 1)[0] if "/" in c else "{study}"
            for rel, sha in self.importable(folder).items():
                out.setdefault(f"{prefix}/{rel}", sha)
        return out

    def path(self, rel: str) -> Path:
        return self.d / rel

    def inside(self, rel) -> bool:
        return (isinstance(rel, str) and bool(rel) and (self.d / rel).resolve().is_relative_to(self.d)
                and (self.d / rel).resolve() != self.d)

    def listing(self) -> dict:
        """Every file in the study directory with its checksum, the study log apart (the tool itself adds to it)."""
        out = {}
        for base, dirs, files in os.walk(self.d):
            dirs.sort()
            for name in sorted(files):
                p = Path(base) / name
                rel = p.relative_to(self.d).as_posix()
                if rel != self.log.name:
                    out[rel] = sha_file(p)
        return out

    def allowed(self, plan: dict | None, test: str) -> int:
        return 1  # one opening of each held-out test; more needs sequential inference, which is not built


def same_code(a: dict | None, b: dict | None, tool_too: bool = True) -> bool:
    if not isinstance(a, dict) or not isinstance(b, dict):
        return False
    if tool_too:
        return a == b
    return {k: v for k, v in a.items() if k != "(the study tool)"} == {k: v for k, v in b.items() if k != "(the study tool)"}


def code_difference(locked: dict, here: dict) -> list:
    """Which bound things differ between two identities, the study tool apart."""
    keys = sorted((set(locked) | set(here)) - {"(the study tool)"})
    out = []
    for k in keys:
        if k not in here:
            out.append(f"{k} (bound at the lock, not here now)")
        elif k not in locked:
            out.append(f"{k} (new since the lock)")
        elif locked[k] != here[k]:
            out.append(f"{k} (changed)" if here[k] else f"{k} (missing)")
    return out


def env_stamp(study: Study | None = None, plan: dict | None = None) -> dict:
    """Where a run happened: the interpreter, the machine, the user, and for every root the plan names the
    commit it is checked out at and whether its work tree was clean."""
    try:
        user = getpass.getuser()
    except (KeyError, OSError):
        user = None
    stamp = {"python": platform.python_version(), "platform": sys.platform, "host": platform.node() or None, "user": user}
    if study is not None:
        roots = plan.get("roots") if isinstance(plan, dict) and isinstance(plan.get("roots"), dict) else {}
        stamp["roots"] = {str(k): repository_state((study.d / str(v)).resolve()) for k, v in roots.items()}
        stamp["roots"]["(the study)"] = repository_state(study.d)
    return stamp


# ---- the plan check -------------------------------------------------------
def condition_problem(c) -> str | None:
    """What is wrong with one condition, or None."""
    if not isinstance(c, dict):
        return "is not a mapping"
    extra = sorted(set(map(str, c)) - {"field", "op", "value"})
    if extra:
        return f"has the unknown key `{extra[0]}`"
    if not isinstance(c.get("field"), str) or not c["field"]:
        return "needs `field`, a dotted path into the receipt such as gain.ci_low"
    if c.get("op") not in OPS:
        return f"needs `op`, one of {', '.join(OPS)}"
    if not is_num(c.get("value")):
        return "needs `value`, a finite number"
    return None


def conds_problem(conds) -> str | None:
    if not isinstance(conds, list) or not conds:
        return "is a list of one or more conditions"
    for i, c in enumerate(conds):
        why = condition_problem(c)
        if why:
            return f"[{i}] {why}"
    return None


def conds_ok(conds) -> bool:
    return conds_problem(conds) is None


CONDITION = "a condition is {field: a.dotted.path, op: one of >= <= > < ==, value: a number}"


def cannot_fail(c: dict) -> bool:
    """A criterion on a rate between 0 and 1 that every such rate meets: it could not fail, so it shows nothing."""
    if c["op"] == "==":
        return False
    return OPS[c["op"]](0.0, float(c["value"])) and OPS[c["op"]](1.0, float(c["value"]))


def rule_as_tested(r: dict) -> dict:
    """The part of a rule that the known-answer tests must have exercised,
    in a form that compares equal whether it came from YAML or from a JSON
    receipt."""
    return json.loads(json.dumps({"supported_if": r["supported_if"], "refuted_if": r["refuted_if"]}))


def launch(argv: list) -> tuple:
    """Read a command as a launcher the tool knows and the script it runs: (launcher, the script word), or
    (None, why it cannot be read that way). This is a positive rule. A command the tool cannot take apart
    like this is refused, whatever its program is, because a script named inside some other program's
    arguments (a shell string, `env`, `perl -e`) is a script the lock would never see."""
    words = [str(w) for w in argv]
    if words[0] == "{python}":
        if len(words) < 2 or words[1].startswith("-"):
            return None, ("`{python}` is followed directly by the script file; it takes no options here, so not -m or -c, "
                          "which name no file")
        return "{python}", words[1]
    if words[:2] == ["uv", "run"]:
        i, as_script = 2, False
        while i < len(words) and words[i].startswith("-"):
            w = words[i]
            if w in UV_RUN_FLAGS:
                as_script, i = as_script or w == "--script", i + 1
            elif w in UV_RUN_VALUED or ("=" in w and w.split("=", 1)[0] in UV_RUN_VALUED):
                value = w.split("=", 1)[1] if "=" in w else (words[i + 1] if i + 1 < len(words) else "")
                if not UV_VERSION.match(value):
                    return None, (f"`{w.split('=', 1)[0]} {value}` does not name a Python version (such as 3.12): the path of "
                                  "an interpreter is not taken, because an interpreter is a program the lock would not bind")
                i += 1 if "=" in w else 2
            else:
                return None, f"`{w}` is not an option `uv run` may take in a plan"
        if i >= len(words):
            return None, "`uv run` is followed by a script file"
        if not as_script and not words[i].endswith(".py"):
            return None, (f"`uv run {words[i]}` would run a program of that name, not a script: `uv run` is followed by "
                          "a script file whose name ends in .py (or by --script and the file)")
        return "uv run", words[i]
    return None, f"`{words[0]}` is not a launcher the study tool knows"


def uses_uv(plan: dict) -> bool:
    return any(launch(argv)[0] == "uv run" for _, argv in Study.commands(plan))


def environment_problems(study: Study, plan: dict, lock: dict) -> list:
    """Virtual environment folders `uv run` would use now that the lock did not record, or recorded with
    another checksum. One the lock recorded that is gone now is not a problem."""
    if not uses_uv(plan):
        return []
    at_lock = lock["data"].get("uv_environments") or {}
    return [f"{key} ({'changed' if key in at_lock else 'new'} since the lock)"
            for key, sha in study.uv_environments().items() if at_lock.get(key) != sha]


def command_problem(argv: list) -> str | None:
    """Why a command cannot be read as a launcher and a script, or None."""
    launcher, script = launch(argv)
    if launcher is None:
        return (f"{script}. A command is {LAUNCHERS}, then the script's own arguments. Put the step in a script and "
                "name the script, so the lock can bind it")
    return None


def is_argv(v) -> bool:
    return isinstance(v, list) and bool(v) and all(isinstance(w, (str, int, float)) and not isinstance(w, bool) for w in v)


def is_text(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


def pair_ok(v) -> bool:
    if isinstance(v, dict):
        return bool(v) and all(isinstance(x, (str, int, float)) and not isinstance(x, bool) and str(x).strip() for x in v.values())
    return isinstance(v, (str, int)) and not isinstance(v, bool) and bool(str(v).strip())


def passes_problems(where: str, step: dict) -> list:
    """`passes_environment`: the names of environment variables a step's commands are given beside the tool's
    own short list. Names only; a PYTHON or SF_ name is never passed."""
    names = step.get("passes_environment")
    if names is None:
        return []
    if not (isinstance(names, list) and names and all(isinstance(n, str) and ENV_NAME.match(n) for n in names)):
        return [f"`{where}.passes_environment`: a list of environment variable names (such as [EARTHDATA_TOKEN]) that "
                "this step's commands are given beside the short list every command gets; names only, never values"]
    bad = [n for n in names if n.upper().startswith(("PYTHON", "SF_"))]
    if bad:
        return [f"`{where}.passes_environment`: {', '.join(bad)} cannot be passed: a name that starts with PYTHON or SF_ "
                "never reaches a command"]
    return []


def unknown_keys(where: str, obj: dict, allowed: tuple) -> list:
    return [f"`{where}{k}`: not a key the study tool knows here (it knows: {', '.join(allowed)})"
            for k in sorted(set(map(str, obj)) - set(allowed))]


def subject_and_window(where: str, spec: dict, required: bool) -> list:
    p = []
    if "pair" in spec or required:
        if not pair_ok(spec.get("pair")):
            p.append(f"`{where}pair`: say what was held out (the subject), as text or as a mapping such as "
                     "{site: \"HARBOUR-1\", sensor: \"B\"}. The record of what has been opened matches "
                     "studies by it, and the tool never uses the study's id in its place")
    if "window" in spec or required:
        if window_of(spec.get("window")) is None:
            p.append(f"`{where}window`: a mapping with exactly `start` and `end`, each a date written YYYY-MM-DD, start "
                     "not after end (for example {start: \"2025-04-28\", end: \"2026-04-27\"}); text such as "
                     "\"2025 through 2026\" cannot be compared with another study's window")
    return p


def promoted_method_of(f: Path) -> Path | None:
    """The folder of a promoted method a file belongs to: the nearest folder above it, up to five levels, that holds a method.json
    (explore.py promote writes it). A method.json that cannot be read counts as a promotion, so a broken one is not a way round.
    A method taken by reference counts the same: a folder a vendored copy of methods records (factory/vendor/methods/<ref>/<name>/,
    tools/extensions.py), whose known-answer tests a study runs before it may use it."""
    for d in [f.parent, *f.parents][:6]:
        m = d / "method.json"
        if m.is_file():
            try:
                return d if json.loads(m.read_text()).get("promoted") is not False else None
            except (OSError, ValueError, AttributeError):
                return d
        if referenced_method(d):
            return d
    return None


def referenced_method(d: Path) -> bool:
    """Is this folder a method a vendored copy records? A record that cannot be read beside a folder counts, as a broken
    method.json does."""
    rec = d.parent / "VENDORED.json"
    if not rec.is_file():
        return False
    try:
        m = json.loads(rec.read_text())
        return m.get("kind") == "methods" and d.name in ((m.get("pin") or {}).get("include") or [])
    except (OSError, ValueError, AttributeError):
        return True


def promoted_in(study: Study, plan: dict) -> dict:
    """{the folder of each promoted method the plan's bound code belongs to: the ids of the rehearsals that run its known-answer tests}."""
    used = {}
    for word in study.code_hashes(plan):
        if word.startswith("("):
            continue
        with contextlib.suppress(Refused, OSError, ValueError):
            f = study.word(word, plan).resolve()
            m = promoted_method_of(f) if f.is_file() else None
            if m:
                used.setdefault(m, [])
    for reh in plan.get("rehearsals") or []:
        for st in reh.get("steps") or []:
            launcher, script = launch(st)
            with contextlib.suppress(Refused, OSError, ValueError):
                f = study.word(script, plan).resolve() if launcher else None
                if f is not None and f.name == "known_answer_tests.py" and f.parent in used and reh["id"] not in used[f.parent]:
                    used[f.parent].append(reh["id"])
    return used


def promoted_problems(study: Study, plan: dict) -> list:
    """A plan that uses a promoted method runs that method's own known-answer tests as a rehearsal, in this study."""
    return [f"the plan uses the {'referenced' if referenced_method(m) else 'promoted'} method `{m.name}` ({m}); a "
            f"{'referenced' if referenced_method(m) else 'promoted'} method is used only once its own known-answer tests pass in "
            f"this study: add a rehearsal whose step runs `{m / 'known_answer_tests.py'}`" for m, rehs in promoted_in(study, plan).items() if not rehs]


def promoted_untested(study: Study, plan: dict, but: str | None = None) -> list:
    """The promoted methods the plan uses whose known-answer tests have not passed in this study on exactly this plan and code."""
    code, psha, out = study.code_hashes(plan), study.plan_sha(), []
    for m, rehs in promoted_in(study, plan).items():
        if but in rehs:
            continue
        ok = any((lambda e: e and e["data"]["exit"] == 0 and e["data"]["plan_sha"] == psha and e["data"]["code"] == code)(study.last("rehearsal.run", id=r))
                 for r in rehs)
        if not ok:
            out.append(f"`{m.name}` (run `sf.py rehearse --id {rehs[0] if rehs else '<its rehearsal>'}` first)")
    return out


def check_plan(plan, study: Study | None = None) -> list:
    """The plan check: is the analysis plan complete and well formed enough to be locked? Every message names
    the key and what it accepts."""
    try:
        problems = _check_plan(plan, study)
        return problems or (promoted_problems(study, plan) if study is not None else [])
    except Refused as r:
        return [str(r)]
    except (KeyError, TypeError, ValueError, AttributeError, IndexError):
        # a shape none of the checks below foresaw is still a refusal in plain words, never a Python error
        return ["the analysis plan has a value of a kind the plan check could not read; compare it, key by key, "
                "with factory/templates/analysis-plan.yaml"]


def _check_plan(plan, study: Study | None) -> list:
    if not isinstance(plan, dict):
        return ["the analysis plan is a mapping of keys (see factory/templates/analysis-plan.yaml)"]
    p = unknown_keys("", plan, PLAN_KEYS)
    p += [f"missing `{k}`: {PLAN_NEEDS[k]}" for k in PLAN_NEEDS if not plan.get(k)]
    if p:
        return p
    if not is_text(plan["question"]) or not plan["question"].strip().endswith("?"):
        p.append("`question`: the question is not a question (it is one sentence of text ending in a question mark)")
    if plan.get("study_kind", "confirmatory") not in STUDY_KINDS:
        p.append(f"`study_kind`: one of {', '.join(STUDY_KINDS)} (left out, it is confirmatory)")
    shapes = (("data", dict, "a mapping with `working` and `held_out`"), ("tests", dict, "a mapping of test names"),
              ("rules", list, "a list of decision rules"), ("code", list, "a list of file paths"))
    bad = [f"`{k}`: {what}" for k, kind, what in shapes if not isinstance(plan[k], kind)]
    if bad:
        return p + bad
    if not all(isinstance(c, str) and c for c in plan["code"]):
        p.append("`code`: a list of file paths, each as text (a relative path is read from the study directory)")
    roots = plan.get("roots", {})
    if not isinstance(roots, dict) or not all(isinstance(k, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", k)
                                              and k not in ("study", "python") and isinstance(v, str) for k, v in roots.items()):
        return p + ["`roots`: a mapping from a short name to a path relative to the study directory, such as "
                    "{kit: ../..}; the names `study` and `python` are the tool's own"]

    # what is working data and what is held out
    data = plan["data"]
    p += unknown_keys("data.", data, DATA_KEYS)
    if not data.get("working"):
        p.append("`data.working`: missing; say what was already seen (everything looked at so far is working data)")
    held = data.get("held_out")
    if not isinstance(held, dict):
        return p + ["`data.held_out`: a mapping with `pair`, `window`, `withheld_values` and `path`"]
    p += unknown_keys("data.held_out.", held, HELD_OUT_KEYS)
    p += subject_and_window("data.held_out.", held, required=True)
    if not held.get("withheld_values"):
        p.append("`data.held_out.withheld_values`: missing; list the values nobody reads before the opening")
    if not is_text(held.get("path")):
        p.append("`data.held_out.path`: missing; the path inside the study where the access gate puts the held-out data")
    if "fresh_data" in held:
        if not is_text(held["fresh_data"]):
            p.append("`data.held_out.fresh_data`: the path, from the study directory, of the proposal `tools/fresh_data.py propose` wrote")
        elif study is not None:
            try:
                fresh_tool().load(study.d / held["fresh_data"])
            except fresh_tool().Refused as r:
                p.append(f"`data.held_out.fresh_data`: {r}")

    # openings allowed
    b = plan["openings_allowed"]
    for v in (b.values() if isinstance(b, dict) else [b]):
        if not (isinstance(v, int) and not isinstance(v, bool) and v >= 1):
            p.append("`openings_allowed`: its values are whole numbers of openings, and the only one accepted is 1")
        elif v > 1:
            p.append(f"`openings_allowed`: {v} is refused. Held-out data is opened once: a second opening of the same data "
                     "needs sequential inference, which this tool does not have. Write 1")
    if isinstance(b, dict) and not set(b) <= set(HELD_OUT_TESTS):
        p.append(f"`openings_allowed`: keyed by held-out test, one of {', '.join(HELD_OUT_TESTS)}")

    # the tests
    tests = plan["tests"]
    for t, spec in tests.items():
        if t not in FREE_TESTS + HELD_OUT_TESTS:
            p.append(f"`tests.{t}`: `{t}` is not a test this study tool runs (it runs: {', '.join(FREE_TESTS + HELD_OUT_TESTS)})")
            continue
        if not isinstance(spec, dict):
            p.append(f"`tests.{t}`: test {t} needs a command (argv list) and a receipt path, written as a mapping with "
                     "`command` and `receipt`" + (" and `fetch`" if t in HELD_OUT_TESTS else ""))
            continue
        p += unknown_keys(f"tests.{t}.", spec, TEST_KEYS)
        if not is_argv(spec.get("command")) or not is_text(spec.get("receipt")):
            p.append(f"`tests.{t}`: test {t} needs a command (argv list: a list of words, the program first) and a "
                     "receipt path (`receipt`, a path inside the study)")
        if t in HELD_OUT_TESTS:
            if not is_argv(spec.get("fetch")):
                p.append(f"`tests.{t}.fetch`: test {t} needs a fetch (argv list): the access gate fetches held-out data, nobody else")
            if "data" in spec and not is_text(spec["data"]):
                p.append(f"`tests.{t}.data`: a path inside the study, where this test's fetch puts its data")
            p += subject_and_window(f"tests.{t}.", spec, required=False)
        else:
            if "fetch" in spec:
                p.append(f"`tests.{t}.fetch`: test {t} runs before the lock and fetches nothing")
            for k in ("data", "window", "pair"):
                if k in spec:
                    p.append(f"`tests.{t}.{k}`: belongs only to a test on held-out data; files a test writes for itself "
                             "go in `writes`")
        if "writes" in spec and not (isinstance(spec["writes"], list) and all(is_text(w) for w in spec["writes"])):
            p.append(f"`tests.{t}.writes`: a list of paths inside the study that this test's own commands write")
        p += figures_problems(f"tests.{t}", spec)
        p += passes_problems(f"tests.{t}", spec)
    p += [f"`tests.{t}`: test {t} is not in the plan" for t in ("known-answers", "working-data", "held-out") if t not in tests]

    # the rehearsals
    rehearsals = plan.get("rehearsals") or []
    if not isinstance(rehearsals, list):
        return p + ["`rehearsals`: a list; each rehearsal needs an id and steps (a list of argv lists)"]
    seen = set()
    for i, reh in enumerate(rehearsals):
        ok = (isinstance(reh, dict) and is_text(reh.get("id")) and isinstance(reh.get("steps"), list) and reh["steps"]
              and all(is_argv(st) for st in reh["steps"]))
        if not ok:
            p.append(f"`rehearsals[{i}]`: each rehearsal needs an id and steps (a list of argv lists)")
            continue
        p += unknown_keys(f"rehearsals[{reh['id']}].", reh, REHEARSAL_KEYS)
        if reh["id"] in seen:
            p.append(f"`rehearsals[{reh['id']}].id`: two rehearsals share this id")
        seen.add(reh["id"])
        if "receipt" in reh and not is_text(reh["receipt"]):
            p.append(f"`rehearsals[{reh['id']}].receipt`: a path inside the study")
        if "writes" in reh and not (isinstance(reh["writes"], list) and all(is_text(w) for w in reh["writes"])):
            p.append(f"`rehearsals[{reh['id']}].writes`: a list of paths inside the study that this rehearsal's own steps write")
        p += figures_problems(f"rehearsals[{reh['id']}]", reh)
        if "needs" in reh and not (isinstance(reh["needs"], list) and reh["needs"] and all(is_text(w) for w in reh["needs"])):
            p.append(f"`rehearsals[{reh['id']}].needs`: a list of files that must exist for this rehearsal to pass "
                     "(the tool itself looks for them and binds them)")
        p += passes_problems(f"rehearsals[{reh['id']}]", reh)
    if p:
        return p

    # commands: a launcher the tool knows, a script that is a file, and every placeholder defined
    for where, argv in Study.commands(plan):
        why = command_problem(argv)
        if why:
            p.append(f"`{where}`: {why}")
        if study:
            undefined = False
            for w in argv:
                try:
                    study.expand(w, plan)
                except Refused as r:
                    undefined = True
                    p.append(f"`{where}`: {r}")
            if not why and not undefined:
                script = launch(argv)[1]
                if not study.word(script, plan).is_file():
                    p.append(f"`{where}`: its script `{script}` is not a file (the tool looked for {study.word(script, plan)}). "
                             "A command's script has to exist: it is what the lock binds")
    if study:
        for c in plan["code"]:
            try:
                study.expand(c, plan)
            except Refused as r:
                p.append(f"`code`: {r}")
    if study and not p:
        p += output_problems(plan, study)

    # the decision rules
    rules = plan["rules"]
    ids = [r.get("id") if isinstance(r, dict) else None for r in rules]
    if not rules or None in ids or not all(isinstance(i, str) and i for i in ids) or len(set(ids)) != len(ids):
        p.append("`rules`: every rule needs its own id (each rule is a mapping with `id`, `role`, `supported_if`, "
                 "`refuted_if` and `power_evidence`)")
        return p
    for r in rules:
        p += unknown_keys(f"rules[{r['id']}].", r, RULE_KEYS)
        if "role" in r and r["role"] not in ROLES:
            p.append(f"`rules[{r['id']}].role`: one of {', '.join(ROLES)}")
    if not any(r.get("role") == "primary" for r in rules):
        p.append("`rules`: no primary rule (give one rule `role: primary`; the others are `role: secondary`)")
    for r in rules:
        rid = r["id"]
        why = conds_problem(r.get("supported_if"))
        ref = r.get("refuted_if")
        ref_why = None
        if not isinstance(ref, list) or not ref:
            ref_why = "is a list of one or more groups of conditions (any one group refutes)"
        else:
            for i, g in enumerate(ref):
                gw = conds_problem(g)
                if gw:
                    ref_why = f"[{i}] {gw}; each group is itself a list of conditions"
                    break
        if why or ref_why:
            where = f"`rules[{rid}].supported_if` {why}" if why else f"`rules[{rid}].refuted_if` {ref_why}"
            p.append(f"rule {rid}: needs supported_if (conditions, all of which must hold) and refuted_if (a list of "
                     f"condition groups); {CONDITION}. Here {where} (a rule that cannot be refuted is not a rule)")
        p += evidence_problems(rid, r.get("power_evidence"))
    return p


def output_problems(plan: dict, study: Study) -> list:
    """The paths a plan says its steps write: inside the study, each written by one step only, none of them a file
    the tool or people write, and the held-out data path named by its own fetch."""
    p = []
    held = plan["data"]["held_out"]
    claimed = {}

    def claim(rel, where):
        if not study.inside(rel):
            p.append(f"`{rel}` must be a path inside the study (`{where}`)")
            return
        r = (study.d / rel).resolve()
        top = r.relative_to(study.d).parts
        if r.relative_to(study.d).as_posix() in PROTECTED or top[0] in PROTECTED_FOLDERS:
            p.append(f"`{where}`: `{rel}` is a file the study tool or people write (the study log, the plan, the request, "
                     "notes, verdicts, the finding, the scorecard); a step cannot write there")
        elif r in claimed and not (where.endswith(".data") and claimed[r] == "data.held_out.path"):
            p.append("two tests write the same receipt" if where.endswith(".receipt") and claimed[r].endswith(".receipt")
                     else f"`{where}`: `{rel}` is already written by `{claimed[r]}`; each step writes its own files")
        claimed.setdefault(r, where)

    claim(held["path"], "data.held_out.path")
    for t, spec in plan["tests"].items():
        claim(spec["receipt"], f"tests.{t}.receipt")
        if spec.get("data"):
            claim(spec["data"], f"tests.{t}.data")
        for w in spec.get("writes") or []:
            claim(w, f"tests.{t}.writes")
        for fig in figures_declared(spec):
            claim(fig["file"], f"tests.{t}.figures")
    for reh in plan.get("rehearsals") or []:
        if reh.get("receipt"):
            claim(reh["receipt"], f"rehearsals[{reh['id']}].receipt")
        for w in reh.get("writes") or []:
            claim(w, f"rehearsals[{reh['id']}].writes")
        for fig in figures_declared(reh):
            claim(fig["file"], f"rehearsals[{reh['id']}].figures")
    held_out_paths = [plan["tests"][t].get("data") or held["path"] for t in HELD_OUT_TESTS if t in plan["tests"]]
    if len(held_out_paths) == 2 and (study.d / held_out_paths[0]).resolve() == (study.d / held_out_paths[1]).resolve():
        p.append("`tests.independent-site.data`: the two tests on held-out data would write the same data file; give the "
                 "repeat at an independent site its own `data` path, and name it in its fetch command")
    code = {study.word(c, plan).resolve() for c in plan["code"]}
    scripts = {study.word(launch(argv)[1], plan).resolve(): w for w, argv in Study.commands(plan) if launch(argv)[0]}
    for reh in plan.get("rehearsals") or []:
        for n in reh.get("needs") or []:
            code.add(study.word(n, plan).resolve())
    for r, where in claimed.items():
        if r in code:
            p.append(f"`{where}`: `{r.relative_to(study.d).as_posix()}` is in the `code` list or under `needs`; a file is "
                     "either locked with the code or something a step writes")
        elif r in scripts:
            p.append(f"`{where}`: `{r.relative_to(study.d).as_posix()}` is the script `{scripts[r]}` runs; a script is locked "
                     "with the code, so no step may write it")
    for t in HELD_OUT_TESTS:
        spec = plan["tests"].get(t)
        if not spec:
            continue
        rel = spec.get("data") or held["path"]
        if not study.inside(rel):
            continue
        target = (study.d / rel).resolve()
        named = False
        for w in spec["fetch"]:
            f = study.word(w, plan).resolve()
            if f == target or (f != study.d and f.is_relative_to(study.d) and target.is_relative_to(f)):
                named = True
        if not named:
            p.append(f"`tests.{t}.fetch`: the fetch command does not name `{rel}`, where the plan says the held-out data "
                     "goes, nor the folder it sits in. Write the path (or its folder) into the fetch command, so the "
                     "data cannot land somewhere the tool is not watching")
    return p


def evidence_problems(rid: str, pe) -> list:
    """A rule's power evidence: where the known-answers receipt reports on it, and the criteria it must meet.
    The tool carries four required criteria; a plan leaves one out only by waiving it with a reason."""
    where = f"rules[{rid}].power_evidence"
    if not isinstance(pe, dict):
        return [f"`{where}`: rule {rid} needs power_evidence (where the known-answer tests show the rule failing when the "
                "idea is false): a mapping with `path` (where in the known-answers receipt this rule's rates sit, such "
                f"as rules.{rid}) and `require` (a list of criteria; {CONDITION})"]
    p = unknown_keys(f"{where}.", pe, EVIDENCE_KEYS)
    why = conds_problem(pe.get("require"))
    if not is_text(pe.get("path")) or why:
        p.append(f"`{where}`: rule {rid} needs power_evidence with `path` (text, such as rules.{rid}) and `require` "
                 f"(a list of criteria; {CONDITION})" + (f". Here `require` {why}" if why else ""))
        return p
    waived = pe.get("waived") or []
    ok = isinstance(waived, list) and all(isinstance(w, dict) and set(w) == {"criterion", "reason"}
                                          and w["criterion"] in REQUIRED_CRITERIA and is_text(w["reason"])
                                          and len(w["reason"].strip()) >= 20 for w in waived)
    if not ok:
        p.append(f"`{where}.waived`: a list of {{criterion: one of {', '.join(REQUIRED_CRITERIA)}, reason: a sentence "
                 "saying why this rule cannot be held to it}")
        return p
    waived_names = {w["criterion"] for w in waived}
    for name in sorted(waived_names & set(NEVER_WAIVED)):
        p.append(f"`{where}.waived`: `{name}` cannot be waived. A rule has a refutation, and this criterion is what shows the "
                 "rule can refute when the idea is false; without it the rule has not been shown able to fail. Put it "
                 "under `require` with a value the known-answer tests could miss")
    for c in pe["require"]:
        if cannot_fail(c):
            p.append(f"`{where}.require`: `{c['field']} {c['op']} {c['value']}` is a criterion that cannot fail (every rate "
                     "between 0 and 1 meets it), so it shows nothing; set a value the known-answer tests could miss")
    for name, (direction, meaning) in REQUIRED_CRITERIA.items():
        mine = [c for c in pe["require"] if c["field"] == name]
        if name in waived_names:
            if mine:
                p.append(f"`{where}`: `{name}` is both required and waived; choose one")
            continue
        if not mine:
            p.append(f"`{where}.require`: the required criterion `{name}` is missing ({meaning}; {direction} some value). "
                     "Add it, or waive it under `waived` with a reason")
        elif not any(c["op"] in DIRECTION_OPS[direction] for c in mine):
            p.append(f"`{where}.require`: `{name}` is {meaning}, so its criterion is {direction} a value "
                     f"(op {' or '.join(DIRECTION_OPS[direction])})")
    return p


def subject_key(plan: dict, spec: dict) -> str:
    """What was held out, in a form that matches through spacing and case. It is the plan's `pair`, never
    the study's id: two studies of one subject must meet in the record whatever they are called."""
    key = spec.get("pair") or plan["data"]["held_out"]["pair"]

    def norm(v):
        if isinstance(v, dict):
            return {str(k).strip().casefold(): norm(x) for k, x in v.items()}
        return " ".join(str(v).split()).casefold()
    return json.dumps(norm(key), sort_keys=True)


def window_for(plan: dict, spec: dict) -> dict:
    return window_of(spec.get("window") or plan["data"]["held_out"]["window"])


def windows_overlap(a, b) -> bool:
    """Two windows overlap unless both are dated and apart. A window that cannot be read overlaps everything."""
    a, b = window_of(a), window_of(b)
    if a is None or b is None:
        return True
    return a["start"] <= b["end"] and b["start"] <= a["end"]


def openings_path(study: Study) -> Path:
    return study.d.parent / "openings.jsonl"  # one record of what has been opened, beside the studies, in the same commits


def record_lines(study: Study) -> list:
    """The record of what has been opened, one mapping per line; a line that does not parse is kept as unreadable."""
    rp, out = openings_path(study), []
    if not rp.is_file():
        return out
    for ln in rp.read_text().splitlines():
        if not ln.strip():
            continue
        try:
            e = json.loads(ln)
            out.append(e if isinstance(e, dict) else {"unreadable": ln[:200]})
        except ValueError:
            out.append({"unreadable": ln[:200]})
    return out


def own_line(ev: list, line: dict) -> bool:
    """A line of the record is this study's own only when the fingerprint it carries is that of an
    `opening.started` event in this study's log. The directory's name proves nothing."""
    seq, _, h = str(line.get("started", "")).partition(":")
    return (seq.isdigit() and int(seq) < len(ev) and ev[int(seq)]["hash"] == h
            and ev[int(seq)]["kind"] == "opening.started")


def is_system_trial(plan: dict | None) -> bool:
    return isinstance(plan, dict) and plan.get("study_kind") == "system_trial"


def earlier_openings(study: Study, plan: dict, spec: dict, ev: list) -> list:
    """Openings other studies have already made of this pair and window.
    A window is opened once; whatever a later study finds there is
    exploratory, which is what makes inconclusive a final answer. A
    system trial's data is made at its own opening, so nothing earlier
    can have opened it."""
    if is_system_trial(plan):
        return []
    key, window = subject_key(plan, spec), window_for(plan, spec)
    lines = record_lines(study)
    cuts = {ln.get("started"): (ln.get("set_aside") or {}).get("cut_off") for ln in lines if ln.get("kind") == "set-aside"}

    def explored_window(e: dict):
        """An exploration that set a release aside explored the data as it stood, up to its cut-off, and nothing after it (A4-14)."""
        if e.get("kind") == "explored" and not e.get("window") and cuts.get(e.get("started")):
            return {"start": "0001-01-01", "end": cuts[e["started"]]}
        return e.get("window")
    return [{k: e.get(k) for k in ("study", "dir", "test", "window", "at")} for e in lines
            if not own_line(ev, e) and e.get("key") == key and windows_overlap(explored_window(e), window)]


def record_problems(study: Study, ev: list) -> list:
    """Where the record of what has been opened and this study's log disagree."""
    lines, p = record_lines(study), []
    for e in ev:
        if e["kind"] == "opening.started":
            mark = f"{e['seq']}:{e['hash']}"
            if not any(ln.get("started") == mark for ln in lines):
                p.append(f"the record of what has been opened ({openings_path(study).name}, beside the study) has no line for "
                         f"this study's {e['data']['test']} opening (event {e['seq']})")
    tests = sorted({str(ln.get("test")) for ln in lines if ln.get("dir") == study.d.name and not own_line(ev, ln)})
    for t in tests:
        p.append(f"the record of what has been opened holds a {t} opening made from this directory that this study log "
                 "does not contain (the log was cut back, or the directory is being used a second time)")
    return p


def openings_of(ev: list, test: str) -> tuple:
    started = [e for e in ev if e["kind"] == "opening.started" and e["data"]["test"] == test]
    voided = {e["data"]["n"] for e in ev if e["kind"] == "opening.voided" and e["data"]["test"] == test}
    return started, voided


def involved(ev: list) -> set:
    """Everyone who ran, wrote or decided part of the study, by name without regard to case."""
    return {e["actor"].casefold() for e in ev if e["kind"] not in NOT_PART_OF_THE_WORK}


def ran_tests(ev: list) -> set:
    return {e["actor"].casefold() for e in ev if e["kind"] in ("test.run", "rehearsal.run")}


# ---- commands -----------------------------------------------------------
def cmd_start(study: Study, a) -> None:
    if study.log.exists():
        raise Refused("this study is already started")
    if not str(a.question).strip().endswith("?"):
        raise Refused("the question is not a question: `--question` is one sentence ending in a question mark")
    asked_by = getattr(a, "asked_by", None)
    if asked_by and (not ACTOR.fullmatch(asked_by) or not asked_by.startswith("human:") or asked_by.lower() in PLACEHOLDER_ACTORS):
        raise Refused("`--asked-by` names the person who asked, as human:<id>")
    data = {"id": a.id, "question": a.question}
    request = getattr(a, "request", None)
    src = Path(request).resolve() if request else None
    if src is not None and not src.is_file():
        raise Refused(f"the request file {request} does not exist")
    release = release_at_start(study, a, src)
    study.d.mkdir(parents=True, exist_ok=True)
    if src is not None:
        if src.is_relative_to(study.d):
            dest = src
        else:
            dest = study.d / "request.md"  # the request the study answers is kept inside the study
            if dest.exists() and sha_file(dest) != sha_file(src):
                raise Refused("the study already holds a different request.md; start with `--request` on that file, or remove it")
            shutil.copyfile(src, dest)
        data["request"] = {"file": dest.relative_to(study.d).as_posix(), "sha": sha_file(dest)}
        figs = exploration_figures_beside(src)
        if figs:  # a request from an exploration's hand-over brings the exploration's figures, bound here by checksum
            (study.d / "exploration-figures").mkdir(exist_ok=True)
            for f in figs:
                shutil.copyfile(src.parent / f["file"], study.d / "exploration-figures" / Path(f["file"]).name)
            data["exploration_figures"] = [{**f, "file": f"exploration-figures/{Path(f['file']).name}"} for f in figs]
        if (src.parent / "hand-over.json").is_file() and (src.parent.parent / "exploration-log.jsonl").is_file():
            with contextlib.suppress(OSError, ValueError, KeyError, TypeError):
                ho = json.loads((src.parent / "hand-over.json").read_text())
                data["from_exploration"] = {"id": ho.get("from"), "path_from_study": os.path.relpath(src.parent.parent, study.d)}
    if asked_by:
        data["asked_by"] = asked_by
    if release:
        data["release"] = release
    for sub in ("receipts", "notes", "verdicts", "data"):
        (study.d / sub).mkdir(exist_ok=True)
    study.append(a.by, "study.started", data)
    print(f"started {a.id}" + (f" (request {data['request']['file']}, sha256 {data['request']['sha'][:12]})" if src else "")
          + (f". The {release_in_words(release)}; taken from {release['from']}" if release else ""))


def exploration_figures_beside(request: Path) -> list:
    """The figures an exploration's hand-over put beside the request (hand-over/figures.json), each checked against
    its checksum: [{file (from the hand-over folder), sha256, look, caption}]. Empty when the request is not a hand-over."""
    listing = Path(request).parent / "figures.json"
    if Path(request).name != "request.md" or not listing.is_file() or not (Path(request).parent / "hand-over.json").is_file():
        return []
    try:
        figs = json.loads(listing.read_text())["figures"]
    except (OSError, ValueError, KeyError, TypeError):
        raise Refused("the hand-over's figures.json cannot be read; hand the exploration over again")
    for f in figs:
        if not re.fullmatch(r"figures/[A-Za-z0-9][A-Za-z0-9_.-]*", str(f.get("file"))) or sha_file(Path(request).parent / f["file"]) != f.get("sha256"):
            raise Refused(f"the hand-over's figure {f.get('file')} is not the picture the exploration kept (its checksum differs); hand it over again")
    return figs


def figures_for_the_lock(study: Study, plan: dict, ev: list, bound_events: list) -> list:
    """Every figure the people locking are asked to look at: the exploration's (bound at the start), then each test's and
    rehearsal's from the run the lock binds. Each {file, sha256, caption, by}; a picture changed since it was kept is refused."""
    out = []
    start = next((e for e in ev if e["kind"] == "study.started"), None)
    for f in (start["data"].get("exploration_figures") or []) if start else []:
        out.append({"file": f["file"], "sha256": f["sha256"], "caption": f["caption"], "by": f"the exploration's {f['look']}"})
    for e in bound_events:
        who = TEST_NAMES.get(e["data"].get("test"), "") or f"the rehearsal {e['data'].get('id')}"
        for f in e["data"].get("figures") or []:
            out.append({"file": f["file"], "sha256": f["sha256"], "caption": f["shows"], "by": who})
    for f in out:
        if sha_file(study.d / f["file"]) != f["sha256"]:
            raise Refused(f"the figure {f['file']} is not the picture that was kept when it was drawn (its checksum differs): a person "
                          "is shown what the step drew, so run the step again")
    return out


def figures_in_words(figs: list, up: str = "../") -> list:
    """The figures as Markdown a pull request shows: each picture, with its caption from the step that drew it."""
    if not figs:
        return ["No figure was drawn: neither the exploration's looks nor the plan's steps kept one. A number can agree with a claim "
                "that a picture would show to be wrong; ask for a figure if one would help.", ""]
    out = [f"Look at each figure yourself before you approve. Do not take the captions, or anyone's \"good agreement\", for it: "
           f"{len(figs)} figure(s), each bound by checksum in the manifest.", ""]
    for i, f in enumerate(figs, 1):
        if str(f["file"]).endswith(".html"):  # a notebook's exported page: an interactive figure, opened in a browser
            out += [f"[Open the notebook page: {f['caption']}]({up}{f['file']})", "",
                    f"*Figure {i}, an interactive notebook page exported by {f['by']} (sha256 {f['sha256'][:12]}): {f['caption']}. Download it "
                    "and open it in a browser (GitHub shows its source); it loads marimo's page code from a public site, and the outputs are "
                    "inside the file. It is a second run of the notebook, as marimo draws its page: it may show what the look never printed, "
                    "so nothing on it is quotable.*", ""]
            continue
        out += [f"![{f['caption']}]({up}{f['file']})", "", f"*Figure {i}, drawn by {f['by']} (sha256 {f['sha256'][:12]}): {f['caption']}*", ""]
    return out


def request_of(ev: list) -> dict | None:
    start = next((e for e in ev if e["kind"] == "study.started"), None)
    return start["data"].get("request") if start else None


def checked_plan(study: Study) -> dict:
    plan = study.plan()
    problems = check_plan(plan, study)
    if problems:
        raise Refused("the analysis plan does not pass its check: " + "; ".join(problems))
    return plan


def cmd_check_plan(study: Study, a) -> None:
    problems = check_plan(study.plan(), study)
    for x in problems:
        print("plan check:", x)
    if problems:
        raise Refused(f"{len(problems)} problem(s) in the analysis plan")
    note_held_out(study, study.plan(), study.events())  # in a started study: what is held out goes on record, or a change is refused
    print("plan check: the analysis plan is complete")


def passed_names(passes=()) -> list:
    """The names of the variables a command is given: the short list and every UV_ variable, where the caller
    has them set, and the names its plan step lists. The three PYTHON settings are added when it runs."""
    names = {k for k in os.environ if k in PASSED_ON or k.startswith("UV_")}
    names |= {k for k in passes or () if k in os.environ}
    return sorted(n for n in names if not n.upper().startswith(("PYTHON", "SF_")))


def given_names(passes=()) -> list:
    """The names of the variables a command of a plan runs under: the fixed list the tool builds for every script
    (tools/fence.py, `minimal_environment`) and the names its plan step lists. Nothing else of the caller's arrives."""
    built = fence.minimal_environment(Path("/"), sys.executable, mark=("SF_INSIDE_A_STEP", "1"))
    return sorted({*built, *(k for k in passes or () if k in os.environ and not k.upper().startswith(("PYTHON", "SF_")))})


def not_set(step: dict) -> list:
    return [n for n in step.get("passes_environment") or [] if n not in os.environ]


NOT_COPIED = ("study-log.jsonl", "scorecard.json", "curation-list.json")  # what a command of a plan is never shown
NOT_COPIED_FOLDERS = ("notes", "verdicts", ".git", "__pycache__")
RUNS = []  # how each command of this process ran, newest last: what the event of its test, rehearsal or opening records


def how_it_ran(since: int = 0) -> dict:
    """What the log records about how the commands of one step ran: whether the kernel fence was applied and
    tried for each, what a command could read and write, and anything it left running."""
    runs = RUNS[since:]
    if not runs:
        return {"commands": 0}
    worst = fence.KERNEL if all(r["confined"] == fence.KERNEL for r in runs) else fence.SCRATCH_ONLY
    return {"commands": len(runs), "confined": worst, "interpreter": runs[-1].get("interpreter"),
            "fence": runs[-1].get("fence"), "processes_ended": sum(r.get("ended", 0) for r in runs),
            "launcher_settings": runs[-1].get("settings") or {}, "interpreter_file": runs[-1].get("interpreter_file")}


def run_argv(study: Study, plan: dict, argv: list, passes=()) -> int:
    """Run one command of the plan the way a look is run (tools/fence.py): in a scratch copy of the study, with an
    interpreter prepared beforehand, an environment the tool builds (a fixed short list and the names the plan
    step lists under `passes_environment`), the kernel fence where the machine has one, and nothing left running
    afterwards. The command can read its scratch copy, the folders of the files the lock binds and the system's
    folders; it can write its scratch copy. It is never shown the study log, the notes or the verdicts, and it
    cannot read the tools. What it wrote is brought back into the study afterwards, except a change to a file the
    tool keeps, which fails the run. There is no input to read."""
    try:
        launcher, script = launch(argv)
        if launcher is None:
            return 126
        at = [str(w) for w in argv].index(script, 1)
        scratch = fence.make_scratch("sf-step-")
    except (ValueError, OSError):
        return 127
    work = scratch / "work" / "study"
    try:
        shutil.copytree(study.d, work, symlinks=True,
                        ignore=lambda folder, names: [n for n in names if (Path(folder) == study.d and (n in NOT_COPIED or n in NOT_COPIED_FOLDERS))
                                                      or n == "__pycache__"])
        before = {}
        for base, dirs, files in os.walk(work):
            for name in files + [d for d in dirs if (Path(base) / d).is_symlink()]:
                q = Path(base) / name
                before[q.relative_to(work).as_posix()] = os.readlink(q) if q.is_symlink() else sha_file(q)
        try:
            ready = fence.prepare_interpreter([str(w) for w in argv[:at]], study.word(script, plan), scratch / "private",
                                              pin=scripts_pin(), untrusted=[study.d, work])
        except fence.Cannot as why:
            print(f"this command was not run: {why}", file=sys.stderr)
            return 127
        words = [ready["python"], *[study.expand(t, plan, study_dir=work) for t in argv[at:]]]
        read = list(ready["read"]) + [str(scratch / "private")]
        for key in study.code_hashes(plan):  # what the lock binds is what the command may read: a script's folder, or one file
            if key.startswith("("):
                continue
            f = study.word(key, plan)
            if f.resolve().is_relative_to(study.d):
                continue
            read.append(str(f.resolve().parent if f.suffix in IMPORTABLE else f.resolve()))
        env = fence.minimal_environment(scratch, ready["python"], {k: os.environ[k] for k in passes or () if k in os.environ
                                                                    and not k.upper().startswith(("PYTHON", "SF_"))},
                                        mark=("SF_INSIDE_A_STEP", study.d.name))
        never = [str(p) for p in (study.log, TOOL) if not any(Path(p).resolve().is_relative_to(Path(r).resolve()) for r in read)]
        try:
            ran = fence.run_fenced(words, work, env, scratch, read, [str(scratch / s) for s in ("work", "tmp", "cache", "home")],
                                   never_read=never, never_write=[str(study.d)], inherit=True)
        except fence.Cannot as why:
            print(f"this command was not run: {why}", file=sys.stderr)
            return 127
        code = ran["code"]
        RUNS.append({"confined": ran["confined"], "fence": ran["fence"], "ended": ran["ended"], "interpreter": ready["how"],
                     "settings": ready["settings"], "interpreter_file": ready.get("interpreter")})
        if ran["not_run"]:
            print("this command was not run: this machine has a kernel fence and it could not be put up or did not hold ("
                  + str(ran["fence"].get("why_not")) + ")", file=sys.stderr)
            return code or 120
        if ran["left_alive"]:
            print(f"this command left {ran['left_alive']} process(es) running that could not be ended; the run is a failure", file=sys.stderr)
            code = code or 97
        if ran["fence"].get("tools_changed"):
            print("this command ran without a kernel fence, and what the tools run from changed while it ran ("
                  + ", ".join(ran["fence"]["tools_changed"][:4]) + "); the run is a failure", file=sys.stderr)
            code = code or 98
        kept = []
        after = set()
        for base, dirs, files in os.walk(work):
            dirs.sort()
            for name in sorted(files) + [d for d in dirs if (Path(base) / d).is_symlink()]:
                q = Path(base) / name
                rel = q.relative_to(work).as_posix()
                after.add(rel)
                now = os.readlink(q) if q.is_symlink() else sha_file(q)
                if before.get(rel) == now:
                    continue
                if rel in PROTECTED or rel.split("/")[0] in PROTECTED_FOLDERS + ACT_FOLDERS:
                    kept.append(rel)
                    continue
                dest = study.d / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                if dest.is_symlink() or dest.is_file():
                    dest.unlink()
                if q.is_symlink():
                    os.symlink(now, dest)
                else:
                    shutil.copyfile(q, dest)
        for rel in sorted(set(before) - after):  # what the command removed is removed, unless the tool keeps it
            if rel in PROTECTED or rel.split("/")[0] in PROTECTED_FOLDERS + ACT_FOLDERS:
                kept.append(rel)
            else:
                with contextlib.suppress(OSError):
                    (study.d / rel).unlink()
        if kept:
            print("this command changed files the tool keeps (" + ", ".join(kept[:5]) + "); they were left as they stood and the "
                  "run is a failure", file=sys.stderr)
            code = code or 94
        return code
    except OSError as failure:
        print(f"this command was not run: {failure}", file=sys.stderr)
        return 127
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def runnable(study: Study, plan: dict, argv: list) -> bool:
    first = study.expand(argv[0], plan)
    return bool(shutil.which(first) or (study.d / first).is_file())


def early_data(study: Study, plan: dict, ev: list) -> list:
    """Held-out data sitting in the study before its opening: every held-out test's own data path is watched."""
    out = []
    for t in HELD_OUT_TESTS:
        spec = plan["tests"].get(t)
        if spec and not any(e["kind"] == "opening.started" and e["data"]["test"] == t for e in ev):
            rel = spec.get("data") or plan["data"]["held_out"]["path"]
            if study.path(rel).exists():
                out.append(rel)
    return out


def figures_declared(step) -> list:
    """The figures a test or a rehearsal declares, as {file, shows}: what a person will be asked to look at."""
    figs = step.get("figures") if isinstance(step, dict) else None
    return [f for f in figs if isinstance(f, dict) and is_text(f.get("file"))] if isinstance(figs, list) else []


def figures_problems(where: str, step: dict) -> list:
    if "figures" not in step:
        return []
    figs = step["figures"]
    if not isinstance(figs, list) or not figs:
        return [f"`{where}.figures`: a list of {{file: figures/name.svg, shows: what the picture shows, in words}}"]
    p = []
    for f in figs:
        if not isinstance(f, dict) or set(f) != {"file", "shows"} or not is_text(f.get("file")) or len(str(f.get("shows") or "").split()) < 3:
            p.append(f"`{where}.figures`: each entry is {{file: figures/name.svg, shows: what the picture shows, in words}}")
        elif Path(str(f["file"])).suffix.lower() not in PICTURES:
            p.append(f"`{where}.figures`: `{f['file']}` is not a picture a person can look at ({', '.join(PICTURES)})")
    return p


def figures_drawn(study: Study, step: dict) -> tuple:
    """(the declared figures that exist, each {file, sha256, shows}; the declared figures that do not)."""
    have, missing = [], []
    for f in figures_declared(step):
        sha = sha_file(study.path(f["file"]))
        (have.append({"file": f["file"], "sha256": sha, "shows": " ".join(str(f["shows"]).split())}) if sha else missing.append(f["file"]))
    return have, missing


def clear_outputs(study: Study, step: dict) -> Path | None:
    """Remove what a step is about to write, so a pass is a receipt this run wrote and nothing left behind
    can steer it."""
    rp = study.path(step["receipt"]) if step.get("receipt") else None
    for f in ([rp] if rp else []) + [study.path(w) for w in step.get("writes") or []] + [study.path(g["file"]) for g in figures_declared(step)]:
        if f.is_file() or f.is_symlink():
            f.unlink()
    return rp


def run_step(study: Study, plan: dict, argvs: list, passes=()) -> tuple:
    """Run the commands of one test or rehearsal, then look at what they did to the code identity:
    (exit code, what went wrong or None, the identity afterwards). A step that leaves behind a file its own
    command names, without the plan declaring it under `writes`, would change the identity every later step is
    held to; so would a step that rewrites something it is tested on. Either fails the run, in words."""
    before = study.code_hashes(plan)
    code = 0
    for argv in argvs:
        code = run_argv(study, plan, argv, passes)
        if code != 0:
            break
    after = study.code_hashes(plan)
    problem = None
    if code == 0:
        new = sorted(k for k in after if k not in before)
        changed = sorted(k for k in before if after.get(k) != before[k])
        if new:
            code, problem = 94, ("this run wrote files that its own command names and the plan does not declare ("
                                 + ", ".join(new) + "): list them under `writes` for this step, and the tool will remove "
                                 "them before each run and keep them out of the locked code")
        elif changed:
            code, problem = 94, ("this run changed files that are locked with the code (" + ", ".join(changed)
                                 + "): a step does not write to what it is tested on")
    return code, problem, after


def cmd_test(study: Study, a) -> None:
    if a.what not in FREE_TESTS:
        raise Refused(f"`{a.what}` is not a test that runs before the lock (known-answers or working-data); "
                      "held-out data is run only by `open-held-out`")
    plan = checked_plan(study)
    if early_data(study, plan, study.events()):
        raise Refused("held-out data is present in the workspace before any opening; testing stops here")
    note_held_out(study, plan, study.events())
    fenced = release_step_problems(study, plan, study.events())
    if fenced:
        raise Refused("under the release set aside, this test is refused: " + "; ".join(fenced[:4]) + ". A step is given no file past the "
                      "cut-off, as a look is not. Nothing was run")
    spec = plan["tests"][a.what]
    untested = promoted_untested(study, plan)
    if untested:
        raise Refused("the plan uses promoted methods whose own known-answer tests have not passed in this study on this plan and code: "
                      + ", ".join(untested) + ". Nothing was run")
    if not_set(spec):
        raise Refused(f"the plan passes {', '.join(not_set(spec))} to this test (`passes_environment`) and it is not set in "
                      "the environment; set it and run again. Nothing was run")
    passes = spec.get("passes_environment") or ()
    rp = clear_outputs(study, spec)  # a pass is a receipt this run wrote, never one left behind
    mark = len(RUNS)
    code, problem, identity = run_step(study, plan, [spec["command"]], passes)
    if code == 0 and not rp.is_file():
        code = 96  # exit 0 and no receipt is not a pass
    drawn, undrawn = figures_drawn(study, spec)
    if code == 0 and undrawn:
        code, problem = 94, "the plan declares figures this test did not draw: " + ", ".join(undrawn)
    study.append(a.by, "test.run", {"test": a.what, "exit": code, "plan_sha": study.plan_sha(), "figures": drawn,
                                    "code": identity, "receipt_sha": sha_file(rp), "problem": problem,
                                    "env": env_stamp(study, plan), "env_names": given_names(passes),
                                    "held_out_sha": held_out_block(plan)["sha"], "ran_in": how_it_ran(mark)})
    name = TEST_NAMES.get(a.what, a.what)
    print(f"{name}: {'pass' if code == 0 else 'FAIL'} (exit {code})" + (f"; {problem}" if problem else ""))
    if code != 0:
        raise Refused(f"{name} did not pass" + (f": {problem}" if problem else ""))


def rule_fields(plan: dict) -> list:
    out = []
    for r in plan["rules"]:
        for c in list(r["supported_if"]) + [c for g in r["refuted_if"] for c in g]:
            out.append((r["id"], c["field"]))
    return out


def unresolved(plan: dict, receipt) -> list:
    """Rule fields a receipt does not carry as finite numbers."""
    bad = []
    for rid, field in rule_fields(plan):
        try:
            ok = is_num(dig(receipt, field))
        except (KeyError, TypeError):
            ok = False
        if not ok:
            bad.append(f"{rid}: {field}")
    return bad


def cmd_rehearse(study: Study, a) -> None:
    """A rehearsal on working data of something the opening depends on
    (its fetch path, the form of the finding), so the one opening is not
    spent discovering that it never worked."""
    plan = checked_plan(study)
    reh = next((r for r in plan.get("rehearsals") or [] if r["id"] == a.id), None)
    if not reh:
        raise Refused(f"no rehearsal `{a.id}` is in the plan")
    untested = promoted_untested(study, plan, but=a.id)
    if untested:
        raise Refused("the plan uses promoted methods whose own known-answer tests have not passed in this study on this plan and code: "
                      + ", ".join(untested) + ". Nothing was run")
    if early_data(study, plan, study.events()):
        raise Refused("held-out data is present in the workspace before any opening; testing stops here")
    note_held_out(study, plan, study.events())
    fenced = release_step_problems(study, plan, study.events())
    if fenced:
        raise Refused("under the release set aside, this rehearsal is refused: " + "; ".join(fenced[:4]) + ". A step is given no file past "
                      "the cut-off, as a look is not. Nothing was run")
    if not_set(reh):
        raise Refused(f"the plan passes {', '.join(not_set(reh))} to this rehearsal (`passes_environment`) and it is not set "
                      "in the environment; set it and run again. Nothing was run")
    passes = reh.get("passes_environment") or ()
    rp = clear_outputs(study, reh)
    mark = len(RUNS)
    absent = [str(n) for n in reh.get("needs") or [] if not study.word(n, plan).is_file()]
    if absent:  # what the rehearsal needs is not there: nothing is run, and the attempt is logged as a failure
        code, problem, identity = 93, "the rehearsal needs these files and they do not exist: " + ", ".join(absent), study.code_hashes(plan)
    else:
        code, problem, identity = run_step(study, plan, reh["steps"], passes)
    if code == 0 and rp is not None:
        try:
            missing = unresolved(plan, json.loads(rp.read_text()))
        except (OSError, ValueError):
            missing = ["no readable receipt"]
        if missing:
            code, problem = 95, "the rehearsal receipt lacks rule fields: " + ", ".join(missing)
    drawn, undrawn = figures_drawn(study, reh)
    if code == 0 and undrawn:
        code, problem = 94, "the plan declares figures this rehearsal did not draw: " + ", ".join(undrawn)
    study.append(a.by, "rehearsal.run", {"id": a.id, "exit": code, "plan_sha": study.plan_sha(), "figures": drawn,
                                         "code": identity, "receipt_sha": sha_file(rp) if rp else None,
                                         "problem": problem, "env": env_stamp(study, plan),
                                         "env_names": given_names(passes),
                                         "held_out_sha": held_out_block(plan)["sha"], "ran_in": how_it_ran(mark)})
    print(f"rehearsal {a.id}: {'pass' if code == 0 else 'FAIL'} (exit {code})" + (f"; {problem}" if problem else ""))
    if code != 0:
        raise Refused(f"rehearsal {a.id} did not pass")


def need_person(a, what: str) -> None:
    if not str(a.by).startswith("human:"):
        raise Refused(f"{what} is a person's act; the actor must be human:<id>")
    if str(a.by).lower() in PLACEHOLDER_ACTORS:
        raise Refused(f"`{a.by}` is the placeholder from the documents; give the person's own id, such as human:jdoe")
    if not evidence_ok(a.evidence):
        raise Refused(f"{what} needs --evidence: the https URL of the person's approving review or comment, host name "
                      "and all (https://.../pull/N is a placeholder), because an actor name typed at a prompt proves nothing")


def definition_tool():
    """The validator, loaded from beside this file by its path: it knows how a definition tree is read and
    what its checksum is, so the lock, `status` and the scorecard name a definition the same way it does."""
    if "check_factory" not in sys.modules:
        import importlib.util
        spec = _source_spec("check_factory", TOOL.parent / "check_factory.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules["check_factory"] = mod
        spec.loader.exec_module(mod)
    return sys.modules["check_factory"]


def definition_of(root: Path) -> dict:
    """The root file of a definition tree, read. Refuses a folder that holds none, and a schema this tool does not know."""
    fy = Path(root) / "factory.yaml"
    try:
        spec = yaml.safe_load(fy.read_text())
    except (OSError, yaml.YAMLError):
        spec = None
    if not isinstance(spec, dict) or not isinstance(spec.get("procedure"), dict):
        raise Refused(f"{root} is not a factory's definition: it has no factory.yaml with a `procedure` (the definition is a folder "
                      "rooted at factory.yaml; `tools/check_factory.py` says what is wrong with one)")
    if spec.get("schemaVersion") not in definition_tool().SCHEMAS:
        raise Refused(f"the definition at {root} says schema version `{spec.get('schemaVersion')}`, which this study tool does not know")
    return spec


def scripts_pin(root: Path | None = None) -> dict:
    """What every script the tools run is started with, as the definition pins it (factory.yaml, `scripts`): the Python
    version and the package index, and where the pin came from. A definition that pins none gets the fence's own default,
    and the receipt says so. Never the script's header, its folder or a setting of uv's (tools/fence.py, A5-01, A5-05)."""
    root = Path(root or FACTORY)
    try:
        block = (definition_of(root).get("scripts") or {})
    except Refused:
        block = {}
    if not isinstance(block, dict) or not block.get("python"):
        return dict(fence.PIN)
    return {"python": str(block["python"]), "package_index": str(block.get("package_index") or fence.PIN["package_index"]),
            "from": f"the definition ({root.name}/factory.yaml, scripts), version {definition_of(root).get('version')}"}


def definition_stamp(root: Path, lock: dict | None = None) -> dict:
    """Which definition a command read: its folder, the checksum of the whole tree, the version it gives itself,
    whether it is this factory's own (the factory/ folder in the repository the study tool is in), and whether it
    is the one the lock recorded."""
    root = Path(root).resolve()
    spec = definition_of(root)
    tree = definition_tool().tree_checksum(root)
    beside = root == FACTORY.resolve()
    whole = definition_tool().stamp(root)
    bases = [{k: b.get(k) for k in ("name", "kind", "reference", "source", "commit", "sha256")}
             for b in definition_tool().extensions_module().knowledge_bases(root)]
    out = {"path": "factory/ (this factory's own)" if beside else str(root), "sha256": tree["sha256"], "files": tree["files"],
           "version": str(spec.get("version")), "models": whole["models"], "skills": whole["skills"],
           "extensions": whole["extensions"], "knowledge": bases,
           "tools": definition_tool().tools_checksum(TOOL.parent),
           "opening_without_verification": ((spec.get("procedure") or {}).get("acts_by_people") or {}).get("lock", {}).get("opening_without_verification", "refused")
           if isinstance(((spec.get("procedure") or {}).get("acts_by_people") or {}).get("lock"), dict) else "refused",
           "this_factorys_own": beside, "remarks": []}
    if not beside:
        out["remarks"].append("this is not this factory's own definition (factory/): what it calls done is its own claim")
    locked = (lock or {}).get("data", {}).get("definition") if lock else None
    if locked:
        out["same_as_locked"] = locked.get("sha256") == out["sha256"] and (locked.get("tools") or out["tools"]) == out["tools"]
        if locked.get("tools") and locked["tools"] != out["tools"]:
            out["remarks"].append(f"the tools are not the tools the lock recorded (the lock recorded tools/ with sha256 "
                                  f"{locked['tools'].get('sha256')}, {locked['tools'].get('files')} files; here {out['tools']['sha256']}, {out['tools']['files']} files)")
        if not out["same_as_locked"]:
            out["remarks"].append(f"this is not the definition the lock recorded (the lock recorded version {locked.get('version')}, "
                                  f"sha256 {locked.get('sha256')})")
            for agent in sorted(set(locked.get("models") or {}) | set(out["models"])):
                was, is_ = (locked.get("models") or {}).get(agent), out["models"].get(agent)
                if was != is_:
                    out["remarks"].append(f"the agent `{agent}` declared {was} at the lock and declares {is_} now")
            for skill in sorted(set(locked.get("skills") or {}) | set(out["skills"])):
                if (locked.get("skills") or {}).get(skill) != out["skills"].get(skill):
                    out["remarks"].append(f"the skill `{skill}` is not the skill the lock recorded (its checksum differs, or it was added or removed)")
        out["remarks"] += [f"the reference {rel} " + (f"moved from commit {str(was.get('commit'))[:12]} to {str(now_.get('commit'))[:12]}"
                                                         if was.get("commit") != now_.get("commit") else "has another vendored copy")
                           + " since the lock" for rel, was in sorted((locked.get("extensions") or {}).items())
                           for now_ in [out["extensions"].get(rel) or {}] if was != now_ and rel in out["extensions"]]
        out["remarks"] += [f"the reference {rel} was removed since the lock" for rel in sorted(set(locked.get("extensions") or {}) - set(out["extensions"]))]
        out["remarks"] += [f"the reference {rel} was added since the lock" for rel in sorted(set(out["extensions"]) - set(locked.get("extensions") or {}))
                           if "extensions" in locked]
        was_bases = {b.get("name"): b for b in locked.get("knowledge") or [] if isinstance(b, dict)}
        for b in bases:
            w = was_bases.get(b["name"])
            if w and b["kind"] == "own" and None not in (w.get("sha256"), b["sha256"]) and w.get("sha256") != b["sha256"]:
                out["remarks"].append(f"this repository's own knowledge base `{b['name']}` changed since the lock (it is read in place, so the lock "
                                      "records it and does not block on it: pages are accepted into it while a study waits)")
    return out


def models_report(ev: list, definition: dict) -> dict:
    """The models, both ways: what the definition's agents declare, and what the log's agent events recorded.
    Both are declarations. A recorded model that no agent of the definition declares is remarked on, because
    it means the work was done by something the definition does not describe."""
    declared = definition.get("models") or {}
    recorded = models_recorded(ev)
    known = {m.get("model") for m in declared.values()}
    out = {"declared_by_the_definition": declared, "recorded_in_the_log": recorded,
           "note": "a model is declared by the definition and by whoever calls the tool; nothing proves which model answered", "remarks": []}
    for actor, models in recorded.items():
        for m in models:
            if m not in known:
                out["remarks"].append(f"{actor} wrote under the model `{m}`, which no agent of this definition declares")
    return out


# ---- the held-out block, and every change to it ---------------------------------
def held_out_block(plan: dict) -> dict:
    """What a plan holds out, as one block with a checksum: the window, the subject, the withheld values, where the
    data lands, and the same for each test on held-out data. This is what the per-call check and the reviewers go
    by, so a change to it is an event of its own (`held-out-change`) and is shown at the lock."""
    held = (plan.get("data") or {}).get("held_out") or {}
    block = {"window": held.get("window"), "pair": held.get("pair"), "path": held.get("path"),
             "withheld_values": held.get("withheld_values"),
             "tests": {t: {k: spec[k] for k in ("data", "window", "pair") if isinstance(spec, dict) and spec.get(k) is not None}
                       for t, spec in sorted((plan.get("tests") or {}).items()) if t in HELD_OUT_TESTS}}
    if held.get("fresh_data") is not None:  # only when the plan names one, so a plan without a proposal keeps its checksum
        block["fresh_data"] = held.get("fresh_data")
    text = json.dumps(block, sort_keys=True, default=str)
    return {"block": json.loads(text), "sha": sha_text(text)}


def fresh_data_of(study: Study, plan: dict) -> dict | None:
    """The proposal of the fresh data the plan names, checked: it is on the record beside the studies byte for byte,
    its words are written, a random set aside draws again from its seed, and a later period agrees with the plan's
    window. None when the plan names no proposal. A proposal that does not check out is a refusal."""
    rel = ((plan.get("data") or {}).get("held_out") or {}).get("fresh_data")
    if rel is None:
        return None
    tool, f = fresh_tool(), study.path(rel)
    try:
        prop = tool.load(f)
        problems = tool.problems(f, study.d.parent)
    except tool.Refused as r:
        raise Refused(f"the fresh-data proposal the plan names ({rel}) cannot be read: {r}")
    rule, window = prop.get("rule") or {}, window_of(((plan.get("data") or {}).get("held_out") or {}).get("window"))
    if prop["kind"] == "later-period" and window is not None and (window["start"] < str(rule.get("from"))
                                                                  or (rule.get("until") and window["end"] > str(rule["until"]))):
        problems.append(f"the plan holds out {window['start']} to {window['end']}, which is not inside the later period the proposal "
                        f"names ({rule.get('from')} to {rule.get('until') or 'onward'})")
    if problems:
        raise Refused(f"the fresh-data proposal the plan names ({rel}) does not check out: " + "; ".join(problems)
                      + ". A changed choice is a new proposal (`tools/fresh_data.py propose`) and a recorded change to what is held out")
    return {"file": rel, "sha256": sha_file(f), "kind": prop["kind"], "proposal": prop, "revealed_seed": None,
            "seed_sha256": None, "record": tool.on_record(f, study.d.parent), "to_be_drawn_at_the_lock": prop["kind"] == "random"}


def openings_tool():
    """tools/openings.py: the shared registry of openings. It loads this tool by the name `sf`, so it is given this one."""
    if "openings" not in sys.modules:
        sys.modules.setdefault("sf", sys.modules[__name__])
    return _beside("openings")


def ask_registry(registry, proposal: dict | None, lock_at: str | None, study_id: str) -> dict:
    """The registry of openings, asked about a plan's fresh data (tools/openings.py `check`); a refusal there is one here."""
    if not proposal or not proposal.get("stac"):
        raise Refused("`--registry` checks fresh data proposed from a STAC description, and this plan's proposal is not one")
    try:
        return openings_tool().check(registry, proposal, lock_at, study_id)
    except Exception as e:  # noqa: BLE001  the registry tool's refusal, raised in its own name
        if type(e).__name__ != "Refused":
            raise
        raise Refused(str(e))


def explore_tool():
    """tools/explore.py, for the fence's own reading of dates. Loading it loads its own copy of this tool under the name
    `sf`; whatever stood under that name before is put back."""
    if "explore" not in sys.modules:
        kept = sys.modules.get("sf")
        try:
            _beside("explore")
        finally:
            if kept is not None:
                sys.modules["sf"] = kept
    return sys.modules["explore"]


# ---- a release: its cut-off and the data as it stood, carried from the start to the opening ---------------------
# A release that arrives as new rows of the same file carries no mark of its own. So what binds it is the cut-off and the
# checksum of the working data as it stood, and both come from where a tool fixed them: the exploration's start, or a
# proposal of the next release that tools/fresh_data.py wrote from metadata. An agent never types them here.

def _today() -> dt.date:
    """Today in UTC (A4-13): the caller's time zone does not decide whether a period has ended."""
    return dt.date.fromisoformat(TODAY) if TODAY else dt.datetime.now(dt.timezone.utc).date()


TODAY = None  # set only by the self-test, to say what day it is


def release_at_start(study: Study, a, src: Path | None) -> dict | None:
    """The release a study starts with: from the exploration's start when the request is its hand-over, or from a
    next-release proposal (`--fresh-data`) with the working data named (`--working-data`). None when neither names one."""
    fresh = getattr(a, "fresh_data", None)
    given = list(getattr(a, "working_data", None) or [])
    xdir = src.parent.parent if src is not None and (src.parent / "hand-over.json").is_file() else None
    xlog = xdir / "exploration-log.jsonl" if xdir is not None else None
    if xlog is not None and xlog.is_file():
        x = Study(xdir)
        x.log = xlog
        if x.chain_problems():
            raise Refused(f"the exploration log the hand-over comes from ({xlog}) is broken: " + "; ".join(x.chain_problems()))
        start = next((e for e in x.events() if e["kind"] == "exploration.started"), None)
        sa = (start or {}).get("data", {}).get("set_aside") or {}
        if not sa.get("cut_off"):
            if fresh or given:
                raise Refused("`--fresh-data` and `--working-data` name a release for a study that is not handed one; this study comes "
                              "from an exploration that set no release aside, and its plan names its fresh data")
            return None
        if fresh or given:
            raise Refused(f"the exploration set aside the release after {sa['cut_off']}, and its start bound the working data by checksum: "
                          "the study takes both from there. `--fresh-data` and `--working-data` are not given with a hand-over")
        working = []
        for b in sa.get("bound") or []:
            f = Path(os.path.normpath(xdir / b["path"]))
            if sha_file(f) != b["sha256"]:
                raise Refused(f"{f.name} has changed since the exploration started (its sha256 is not the one the start bound): the "
                              f"release after {sa['cut_off']} may have arrived in it. Put back the file as it stood; nothing was started")
            working.append({"file": os.path.relpath(f, study.d), "sha256": b["sha256"]})
        prop, fd = {}, sa.get("fresh_data") or {}
        if fd:
            if sha_file(Path(fd["file"])) != fd.get("sha256"):
                raise Refused(f"the proposal of the fresh data the exploration set aside ({fd['file']}) is missing or changed since its start")
            prop = fresh_tool().load(Path(fd["file"]))
        rule = prop.get("rule") or {}
        return {"name": (sa.get("releases") or [rule.get("release")])[0], "cut_off": sa["cut_off"],
                "cadence": rule.get("cadence") or (rule.get("periods") or {}).get("cadence"), "expected_on": rule.get("expected_on"),
                "from": f"the start of the exploration {start['data'].get('id')} ({start['seq']}:{start['hash']})", "exploration": True,
                "working": working, "proposal": {"sha256": fd["sha256"]} if fd else None,
                **({"stac": stac_of_release(prop, Path(fd["file"]))} if prop.get("stac") else {})}
    if not fresh:
        if given:
            raise Refused("`--working-data` goes with `--fresh-data`, the proposal of the next release whose cut-off it is bound against")
        return None
    f = Path(os.path.abspath(fresh))
    tool = fresh_tool()
    try:
        prop = tool.load(f)
        problems = tool.problems(f, study.d.parent)
    except tool.Refused as r:
        raise Refused(f"the proposal {fresh} cannot be read: {r}")
    if prop["kind"] != "next-release":
        raise Refused(f"`--fresh-data` at the start names a proposal of the next release, and {fresh} proposes {prop['kind_in_words']}: "
                      "any other kind is named in the plan (`data.held_out.fresh_data`)")
    if problems:
        raise Refused(f"the proposal {fresh} does not check out: " + "; ".join(problems))
    rule = prop["rule"]
    if not given:
        raise Refused(f"the release after {rule['cut_off']} binds the working data as it stands: name it with `--working-data FILE`, "
                      "and it is bound by checksum now")
    named, working, keys = dict(rule.get("files") or {}), [], {k.casefold() for k in explore_tool().TIME_KEYS}
    for g in given:
        p = Path(os.path.abspath(g))
        if not p.is_file():
            raise Refused(f"`--working-data {g}` is not a file: name each file of the working data")
        later = explore_tool().past_cut_off_in_file(p, rule["cut_off"], keys)
        if later:
            raise Refused(f"{p.name} already holds dates past the cut-off of the release ({rule['cut_off']}): {', '.join(later[:3])}. "
                          "Nothing was started")
        if p.name in named and named[p.name] != sha_file(p):
            raise Refused(f"{p.name} is not the file the metadata describes (its sha256 differs): the release binds the data as the "
                          "metadata saw it. Nothing was started")
        working.append({"file": os.path.relpath(p, study.d), "sha256": sha_file(p)})
    if named and not any(Path(w["file"]).name in named for w in working):
        raise Refused(f"the metadata the proposal was made from names {', '.join(sorted(named))}, and none is among the working data "
                      "named here. Nothing was started")
    return {"name": rule["release"], "cut_off": rule["cut_off"], "cadence": rule.get("cadence") or (rule.get("periods") or {}).get("cadence"),
            "expected_on": rule.get("expected_on"), "from": f"the proposal {f.name}, written by tools/fresh_data.py from metadata",
            "exploration": False, "working": working, "proposal": {"sha256": sha_file(f)},
            **({"stac": stac_of_release(prop, f)} if prop.get("stac") else {})}


def stac_of_release(prop: dict, proposal_file: Path) -> dict:
    """What a release proposed from a STAC description carries into the study: the query that is the fresh data, and the
    catalog to ask whether its Items are published (a path from the proposal's folder, or a STAC API's address)."""
    return {"collection": prop["stac"].get("collection"), "query": prop["stac"].get("query"),
            "catalog": fresh_tool().catalog_of(prop, proposal_file)}


def ask_the_catalog(rel: dict) -> dict:
    """The Items the release's catalog lists for its query, asked now: {"items", "first", "last", "asked", "how"}, or
    {"problem"} when it cannot be asked. A static catalog is a path; a STAC API is an address (tools/stac.py)."""
    stx = rel.get("stac") or {}
    st = explore_tool().stac_tool()
    try:
        got = st.search(str(stx.get("catalog")), stx.get("query") or {})
    except Exception as e:  # noqa: BLE001  tools/stac.py's refusal, or a catalog that cannot be read
        return {"problem": str(e)}
    return {**st.coverage(got["items"]), "asked": got["asked"], "how": got["how"]}


def bound_items_problems(study: Study, plan: dict) -> list:
    """At the opening, the fresh data's catalog asked again for the Items the lock bound: each must still be listed, with the
    same files by checksum (A5-10). An Item ID republished with another file after the lock, or gone, refuses the opening,
    unused; so does a catalog that cannot be asked. Empty when the lock bound no Items (a query alone, or no STAC)."""
    fresh = fresh_data_of(study, plan)
    prop = (fresh or {}).get("proposal") or {}
    stx = prop.get("stac") or {}
    if not stx.get("items"):
        return []
    st = explore_tool().stac_tool()
    where = fresh_tool().catalog_of(prop, study.path(((plan.get("data") or {}).get("held_out") or {})["fresh_data"]))
    try:
        got = st.search(str(where), stx.get("query") or {})
    except Exception as e:  # noqa: BLE001  tools/stac.py's refusal, or a catalog that cannot be read
        return [f"the catalog of the fresh data ({where}) could not be asked whether the Items the lock bound are still the same ({e})"]
    listed = {str(it.get("id")): {k: v.get("sha256") for k, v in st.assets_of(it).items()} for it in got["items"]}
    out = []
    for i in stx["items"]:
        bound = {k: v.get("sha256") for k, v in (i.get("assets") or {}).items() if v.get("sha256")}
        if i["id"] not in listed:
            out.append(f"the Item {i['id']}, which the lock bound, is not listed by the catalog now ({got['how']})")
        elif any(listed[i["id"]].get(k) != s for k, s in bound.items()):
            out.append(f"the Item {i['id']} is listed now with other files than the lock bound by checksum ({got['how']}): it was "
                       "republished after the lock")
    return out


def release_fences(study: Study, plan: dict | None, ev: list) -> list:
    """Every release set aside that binds this study's data: its own (from its start), and any an exploration of the workspace
    set aside of the same subject or of a file this study binds, from the record beside the studies. Each as {"cut_off", "by"}."""
    out = []
    rel = release_of(ev)
    if rel:
        out.append({"cut_off": rel["cut_off"], "by": "this study's own start"})
    files = set()
    if plan:
        for k in study.code_hashes(plan):
            if k != "(the study tool)":
                with contextlib.suppress(Refused, OSError, ValueError):
                    files.add(str(study.word(k, plan).resolve()))
    key = None
    with contextlib.suppress(KeyError, TypeError, AttributeError):
        key = subject_key(plan, plan["tests"]["held-out"]) if plan else None
    for ln in record_lines(study):
        c = (ln.get("set_aside") or {}).get("cut_off") if ln.get("kind") == "set-aside" else None
        if c and (set(ln.get("working_files") or []) & files or (key is not None and ln.get("subject") == key)):
            out.append({"cut_off": c, "by": f"the exploration {ln.get('exploration')}"})
    return out


def release_step_problems(study: Study, plan: dict, ev: list) -> list:
    """Why the study's own steps may not run under a release set aside (A4-10): the working data changed since the start, or a
    file the plan binds (other than a Python script) holds a date past a cut-off, or rows the tool cannot date. A step is given
    no file past the cut-off, as a look is not."""
    fences = release_fences(study, plan, ev)
    if not fences:
        return []
    out = []
    rel = release_of(ev)
    if rel:
        out += ["the working data has changed since the study started: " + "; ".join(working_changed(study, rel["working"]))] if working_changed(study, rel["working"]) else []
    ex = explore_tool()
    for k in sorted(study.code_hashes(plan)):
        if k == "(the study tool)":
            continue
        f = study.word(k, plan)
        if not f.is_file() or f.suffix.lower() == ".py":
            continue
        for fence_ in fences:
            later, undated = ex.release_problems_in_file(f, fence_["cut_off"])
            if later or undated:
                out.append(f"`{k}` holds " + (f"dates past the cut-off {fence_['cut_off']} of the release set aside by {fence_['by']} ({', '.join(later[:3])})"
                                             if later else f"{len(undated)} row(s) whose date the tool cannot read, under the release set aside by {fence_['by']}"))
    return out


def release_of(ev: list) -> dict | None:
    start = next((e for e in ev if e["kind"] == "study.started"), None)
    return (start or {}).get("data", {}).get("release")


def release_in_words(rel: dict) -> str:
    seen = "the data seen while exploring was" if rel.get("exploration") else "the working data the study was started with was"
    return (f"fresh data is the release after {rel['cut_off']}; {seen} "
            + ", ".join(f"{Path(w['file']).name} with checksum {w['sha256']}" for w in rel["working"]))


def working_changed(study: Study, working: list) -> list:
    return [f"{Path(w['file']).name} (sha256 {str(sha_file(study.d / w['file']))[:16]}, bound as {w['sha256'][:16]})"
            for w in working if sha_file(study.d / w["file"]) != w["sha256"]]


def release_lock_problems(study: Study, plan: dict, rel: dict | None) -> list:
    """Why a lock cannot bind this release: the working data changed since the start, the plan holds out what is not
    after the cut-off, or the plan names a release the study did not start with."""
    held = (plan.get("data") or {}).get("held_out") or {}
    named = held.get("fresh_data")
    prop = fresh_tool().load(study.path(named)) if named is not None and study.path(named).is_file() else None
    if rel is None:
        if prop and prop.get("kind") == "next-release":
            return [f"the plan names a proposal of the next release, after {(prop.get('rule') or {}).get('cut_off')}, and the study did not "
                    "bind the release at its start: start the study with `--fresh-data` and `--working-data` (or from the exploration's "
                    "hand-over), so the cut-off and the working data are bound before any test"]
        return []
    out = []
    changed = working_changed(study, rel["working"])
    if changed:
        out.append("the working data has changed since the study started: " + "; ".join(changed) + f". The release after {rel['cut_off']} "
                   "may have arrived in it; put back the file as it stood")
    if prop is not None and rel.get("proposal") and sha_file(study.path(named)) != rel["proposal"]["sha256"]:
        out.append("the plan names a proposal of the fresh data that is not the one the study started with")
    if prop is not None and prop.get("kind") == "next-release" and (prop.get("rule") or {}).get("cut_off") != rel["cut_off"]:
        out.append(f"the plan's proposal fixes the cut-off {(prop.get('rule') or {}).get('cut_off')}, and the study started with {rel['cut_off']}")
    w = window_of(((plan.get("tests") or {}).get("held-out") or {}).get("window") or held.get("window"))
    if w is None or w["start"] <= rel["cut_off"]:
        out.append(f"the fresh data is the release after {rel['cut_off']}, and the plan holds out "
                   + (f"from {w['start']}, which is not after it" if w else "no window of two dates")
                   + ": the held-out window starts on a day after the cut-off")
    return out


def periods_needed(rel: dict, window: dict) -> tuple:
    """(how many periods of the release's cadence the plan's window needs, the first day, the last day the last one ends),
    or (None, first day, the window's end) when the release declares no cadence."""
    first = dt.date.fromisoformat(rel["cut_off"]) + dt.timedelta(days=1)
    end = dt.date.fromisoformat(window["end"])
    if not rel.get("cadence"):
        return None, first, end
    n = 1
    while fresh_tool().add_period(first, rel["cadence"], n) - dt.timedelta(days=1) < end:
        n += 1
    return n, first, fresh_tool().add_period(first, rel["cadence"], n) - dt.timedelta(days=1)


def release_waiting(rel: dict, window: dict) -> str | None:
    """The study says it is waiting when the release cannot be out yet: the last period the plan needs has not ended, or
    the metadata expects the release later. Decided from dates alone, before anything is fetched."""
    n, first, last = periods_needed(rel, window)
    today = _today()
    due = dt.date.fromisoformat(rel["expected_on"]) if rel.get("expected_on") else None
    if today > last and not (due and today < due):
        if not rel.get("stac"):
            return None
        said = ask_the_catalog(rel)  # the dates say it can be out: the catalog says whether it is
        if said.get("problem"):
            return (f"waiting: the fresh data is the release after {rel['cut_off']}, and its catalog ({rel['stac'].get('catalog')}) could "
                    f"not be asked ({said['problem']}): nothing is known to be published. Nothing was opened and the opening is not used up")
        if said["items"] and said["last"] and said["last"] >= window["end"]:
            return None
        return (f"waiting: the fresh data is the release after {rel['cut_off']}, and its catalog ({rel['stac'].get('catalog')}, {said['how']}) "
                + (f"lists {said['items']} Item(s) of the collection `{rel['stac'].get('collection')}` after it, reaching to {said['last']}"
                   if said["items"] else f"lists no Item of the collection `{rel['stac'].get('collection')}` after it")
                + f"; the plan needs data to {window['end']}. Nothing was opened and the opening is not used up; open it once the release is out")
    need = (f"the plan needs {n} {rel['cadence']} period(s), {first} to {last}" if n else
            f"the plan needs data from {first} to {last} (the release declares no cadence, so its periods are not counted)")
    return (f"waiting: the fresh data is the release after {rel['cut_off']}, and it is not published yet. {need[0].upper() + need[1:]}"
            + (f", and the last of them has not ended (today is {today})" if today <= last else "")
            + (f"; the metadata expects the release on {due}" if due and today < due else "")
            + ". Nothing was opened and the opening is not used up; open it once the release is out")


def release_dates(f: Path, rel: dict, window: dict) -> dict:
    """What a fetched release holds, read the way the fence reads it, row by row where it is tabular: its first and last
    dates, its checksum, and why it is not the release the plan needs (a row dated on or before the cut-off, a row whose date
    cannot be read, no date at all, or short of the window). A timestamp is taken at whichever of its own day and its day in
    UTC counts against it."""
    ex = explore_tool()
    rep = ex.dated_rows(f)
    if rep is not None:
        span = {f"row {i}": (a, b) for i, a, b in rep["dated"]}
        unreadable = rep["undated"]
    else:
        found = ex.past_cut_off_text(f, "")
        span, unreadable = {}, []
        for d in found:
            if len(d) == 7:
                span[d] = ex._month(int(d[:4]), int(d[5:]))
            else:
                span[d] = (dt.date.fromisoformat(d), dt.date.fromisoformat(d))
    cut = dt.date.fromisoformat(rel["cut_off"])
    early = sorted({ex.span_words(a, b) for a, b in span.values() if a <= cut})
    firsts = [a for a, _b in span.values()]
    lasts = [b for _a, b in span.values()]
    first_span = min(span.values(), key=lambda s: s[0]) if span else None
    last_span = max(span.values(), key=lambda s: s[1]) if span else None
    out = {"release": rel["name"], "cut_off": rel["cut_off"], "sha256": sha_file(f), "dates_read": len(span),
           "rows_read_by_row": rep is not None, "first": ex.span_words(*first_span) if first_span else None,
           "last": ex.span_words(*last_span) if last_span else None}
    problems = []
    if not span:
        problems.append("the tool reads no date in it, so it cannot say the data is the release after the cut-off")
    if unreadable:
        problems.append(f"{len(unreadable)} row(s) carry no date the tool can read (row {', '.join(map(str, unreadable[:3]))}): a row it cannot "
                        "date may be a row from before the cut-off")
    if early:
        problems.append(f"it holds dates on or before the cut-off {rel['cut_off']}: " + ", ".join(early[:6])
                        + (f", and {len(early) - 6} more" if len(early) > 6 else "") + ". The fetch keeps only the release's own rows")
    if lasts and max(lasts).isoformat() < window["end"]:
        problems.append(f"it reaches only to {out['last']}, and the plan needs data to {window['end']}: the release is not out in full")
    if problems:
        out["refused"] = problems
    return out


def held_out_in_words(block: dict) -> list:
    """What a plan holds out, in plain words, for the people who lock it."""
    w, pair = block.get("window") or {}, block.get("pair")
    subject = ", ".join(f"{k} {v}" for k, v in pair.items()) if isinstance(pair, dict) else str(pair)
    out = [f"- The subject: {subject}.",
           f"- The period: {w.get('start')} to {w.get('end')}." if w else "- The period: none named.",
           "- What nobody reads before the opening: " + (", ".join(map(str, block.get("withheld_values") or [])) or "nothing named") + ".",
           f"- Where the tool puts it at the opening: `{block.get('path')}`."]
    for t, spec in sorted((block.get("tests") or {}).items()):
        if spec:
            out.append(f"- For the test {t}: " + "; ".join(f"{k} {json.dumps(v, sort_keys=True) if isinstance(v, dict) else v}" for k, v in sorted(spec.items())) + ".")
    return out


def held_out_paths(study: Study, block: dict) -> list:
    rels = [block.get("path")] + [t.get("data") for t in (block.get("tests") or {}).values()]
    return sorted({str((study.d / r).resolve()) for r in rels if isinstance(r, str) and r})


def held_out_record(study: Study) -> Path:
    """Beside the studies, like the record of what has been opened: every held-out block a study has declared,
    from the first time a tool saw it. A path once declared stays on it, whatever the plan says later."""
    return study.d.parent / "held-out.jsonl"


def held_out_lines(study: Study) -> list:
    out, f = [], held_out_record(study)
    if f.is_file():
        for ln in f.read_text().splitlines():
            with contextlib.suppress(ValueError):
                e = json.loads(ln)
                if isinstance(e, dict) and e.get("dir") == study.d.name:
                    out.append(e)
    return out


def _record_held_out(study: Study, block: dict, why: str) -> None:
    line = {"dir": study.d.name, "sha": block["sha"], "block": block["block"], "paths": held_out_paths(study, block["block"]),
            "at": now(), "why": why}
    with held_out_record(study).open("a") as f:
        f.write(json.dumps(line, sort_keys=True) + "\n")


def note_held_out(study: Study, plan: dict, ev: list) -> None:
    """Record the plan's held-out block the first time a tool sees it in a started study, and from then on refuse to
    go on while the block differs from the one on record and no `held-out.changed` event accounts for it."""
    if not study.log.exists():
        return  # a template, or a folder nothing was started in: nothing is recorded beside it
    now_, lines = held_out_block(plan), held_out_lines(study)
    if not lines:
        _record_held_out(study, now_, "first seen")
    elif lines[-1]["sha"] != now_["sha"]:
        if any(e["kind"] == "held-out.changed" and e["data"]["to_sha"] == now_["sha"] and e["data"]["from_sha"] == lines[-1]["sha"] for e in ev):
            _record_held_out(study, now_, "changed, on the record")
        else:
            was, is_ = lines[-1]["block"], now_["block"]
            what = [f"{k}: was {json.dumps(was.get(k))}, is {json.dumps(is_.get(k))}" for k in sorted(set(was) | set(is_)) if was.get(k) != is_.get(k)]
            raise Refused("the plan's held-out block is not the one on record for this study (" + "; ".join(what)[:500] + "). What is "
                          "held out is not changed by editing the plan alone: the coordinating step records the change, with its "
                          "reason, by `sf.py held-out-change --study ... --by ... --reason ...`, and the lock shows every such "
                          "change. Nothing was run")


def held_out_history(study: Study, ev: list, plan: dict | None = None) -> list:
    """Every state of the held-out block this study's log knows, in order, in plain words: the first one a test or a
    rehearsal ran under, each recorded change with who recorded it and why, and any change the log shows without a
    record of it (a test that ran under another block than the one before it)."""
    out, last = [], None
    for e in ev:
        d = e["data"]
        if e["kind"] == "held-out.changed":
            out.append({"at_event": e["seq"], "what": "changed, on the record", "by": e["actor"], "reason": d.get("reason"),
                        "from": d.get("from"), "to": d.get("to"), "sha": d["to_sha"]})
            last = d["to_sha"]
        elif e["kind"] in ("test.run", "rehearsal.run", "lock.requested") and d.get("held_out_sha"):
            if last is None:
                out.append({"at_event": e["seq"], "what": "first recorded in the log", "by": e["actor"], "sha": d["held_out_sha"]})
            elif d["held_out_sha"] != last:
                out.append({"at_event": e["seq"], "what": "CHANGED WITH NO RECORD OF THE CHANGE", "by": e["actor"], "sha": d["held_out_sha"]})
            last = d["held_out_sha"]
    if plan is not None:
        now_ = held_out_block(plan)
        if last is not None and now_["sha"] != last:
            out.append({"at_event": None, "what": "CHANGED WITH NO RECORD OF THE CHANGE (the plan on disk)", "by": None, "sha": now_["sha"]})
    return out


def cmd_held_out_change(study: Study, a) -> None:
    """The coordinating step records that what is held out has changed, and why. The plan on disk already carries
    the new block (a person edits the plan; the per-call check refuses the analysis role that edit)."""
    plan = checked_plan(study)
    ev = study.events()
    if a.by.casefold() in ran_tests(ev):
        raise Refused(f"{a.by} ran this study's tests or rehearsals; a change to what is held out is recorded by the coordinating "
                      "step or a person, not by whoever builds the method")
    if not str(a.reason or "").strip():
        raise Refused("`--reason` says why what is held out changed; the lock shows it")
    if any(e["kind"] == "opening.started" for e in ev):
        raise Refused("held-out data has been opened in this study; what is held out is not changed afterwards")
    now_, lines = held_out_block(plan), held_out_lines(study)
    if not lines:
        _record_held_out(study, now_, "first seen")
        print("the held-out block is now on record for this study; nothing had been recorded before, so nothing changed")
        return
    if lines[-1]["sha"] == now_["sha"]:
        raise Refused("the plan's held-out block is the one on record: nothing changed")
    study.append(a.by, "held-out.changed", {"from_sha": lines[-1]["sha"], "to_sha": now_["sha"], "from": lines[-1]["block"],
                                            "to": now_["block"], "reason": a.reason})
    _record_held_out(study, now_, "changed, on the record")
    print(f"held-out block changed, on the record (was sha256 {lines[-1]['sha'][:12]}, is {now_['sha'][:12]}); the lock will show it. "
          "Tests and rehearsals that passed under the old block still stand in the log; the lock needs them on the plan as it is now")


# ---- the two acts by people: a request, then a merged pull request ------------------
PRACTICE = "practice"            # the act was typed at a command line: for trying things out, the examples and the self-tests
PULL_REQUEST = "pull-request"    # the act was a pull request approved and merged on a protected branch
MERGE_FOUND = "merge found, people not verified"  # git here shows a merge of the request on the named branch: all git can show
VERIFIED = "verified"            # the platform was asked and confirmed the pull request, the approvals and the branch
STANDINGS = (PRACTICE, MERGE_FOUND, VERIFIED)  # the three standings of an act, shown wherever an act is shown
REFUTED, NOT_CHECKED = "refuted", "not checked"  # the two other results of a verification; neither is a pass
PLATFORM_CALL = None  # a stand-in for the harness's own call to the platform. Only a self-test sets it, inside its own process:
#                       no option, file or environment variable does, because any of those would be local evidence again.
#                       An answer a stand-in gives is marked as a stand-in's wherever it goes, and counts as `verified`
#                       only while STAND_INS_COUNT is true, which only the self-tests of these tools set.
STAND_INS_COUNT = False
LIVE = None  # within one command, each act is asked about once ({(study, event, act): answer}); None outside a command
NO_BYTECODE = "/dev/null/sf-no-bytecode" if os.name == "posix" else os.path.join(tempfile.gettempdir(), "sf-no-bytecode")
UNVERIFIED_WORDS = ("ACTS NOT VERIFIED: when this was written, the lock of this study was a merge found with git on one machine, and "
                    "the people who approved it had not been verified with the platform. `sf.py status` says how it stands now.")
PRACTICE_WORDS = ("PRACTICE LOCK: this study was locked from a command line, not by an approved pull request. It is a practice "
                  "run and cannot close as a signed finding.")
ROUTES = ("in a real study the {act} is a pull request: `sf.py request-{act}` writes the request into the study, a person approves "
          "and merges it on the protected branch, and the merge is recorded with `sf.py {act} --record-merge` (the workflow in "
          "factory/harnesses/github does that), and the people who approved are verified with the platform (`sf.py verify-acts`). "
          "To try the tools out, `sf.py {act} --local-practice --by human:<id> --evidence URL` "
          "records it from the command line; a study whose {act} was typed says so everywhere and never closes as a signed finding")


UNVERIFIED_ALLOWED = "allowed-with-a-reason"  # the definition's word for allowing `open-held-out --people-not-verified`


def unverified_opening_allowed(factory: Path) -> bool:
    """Does the definition let a person open held-out data on a lock nobody verified with the platform? Only when the
    lock says `opening_without_verification: allowed-with-a-reason`; left out, it is refused. The definition is bound
    by the lock's checksum and a changed definition blocks the opening, so this is a choice people approved."""
    try:
        return (acts_declared(factory).get("lock") or {}).get("opening_without_verification") == UNVERIFIED_ALLOWED
    except Refused:
        return False


def acts_declared(factory: Path) -> dict:
    """The two acts as the definition declares them (factory.yaml, procedure.acts_by_people)."""
    acts = definition_of(Path(factory))["procedure"].get("acts_by_people")
    return acts if isinstance(acts, dict) else {}


def route_of(event: dict | None) -> str | None:
    """How a lock or a signature in the log was made: `practice`, `pull-request`, or None when there is none. An
    event from before the routes had names was typed at a command line, which is what practice means."""
    if not event:
        return None
    return event["data"].get("route") or PRACTICE


def is_act_by_people(e: dict) -> bool:
    """Is a lock, a signature or a void in the log recorded the way an act by people is? Typed: a person's name and
    an https link. From a merge: the platform as the actor, the merge commit, and at least one person who approved."""
    d = e["data"]
    if d.get("route") == PULL_REQUEST:
        merge = d.get("merge") or {}
        return bool(PLATFORM_ACTOR.fullmatch(e["actor"]) and re.fullmatch(r"[0-9a-f]{40,64}", str(merge.get("commit")))
                    and (merge.get("people") or {}).get("approved"))
    return e["actor"].startswith("human:") and evidence_ok(d.get("evidence"))


def verifications_of(ev: list, e: dict) -> list:
    """The verifications in the log that are about one lock or signature, oldest first. Each is a note of what was asked
    and when; none is evidence by itself, because anything on this machine can write a log entry."""
    return [v for v in ev if v["kind"] == "act.verification" and v["seq"] > e["seq"] and (v["data"].get("of") or {}).get("hash") == e["hash"]]


def last_answer(ev: list, e: dict):
    """The last verification of an act recorded in the log in which the platform gave an answer (verified or refuted).
    It is shown as what was said when last asked, and decides nothing."""
    decisive = [v for v in verifications_of(ev, e) if v["data"].get("result") in (VERIFIED, REFUTED)]
    return decisive[-1] if decisive else None


def counts(answer) -> bool:
    """Does an answer given now make an act `verified`? Only the platform's own `verified`, from the program that asks it
    in a process of its own; a stand-in's counts only inside the self-tests of these tools."""
    return (isinstance(answer, dict) and answer.get("result") == VERIFIED
            and (not answer.get("stand_in_for_the_platform") or STAND_INS_COUNT))


def standing_of(ev: list, e: dict | None, live: dict | None = None) -> str | None:
    """The standing of a lock or a signature: `practice` (typed at a command line), `merge found, people not verified` (a
    merge of the request found with git, which says nothing about people) or `verified`, and that only when `live`, the
    platform's answer asked now (`ask_now`), confirms the act. Nothing in the log moves an act past the second standing:
    not the file of names handed to `--record-merge`, not the log entry made from it, and not a verification recorded
    earlier, which is a note of what was asked and when."""
    if not e:
        return None
    if route_of(e) != PULL_REQUEST:
        return PRACTICE
    return VERIFIED if counts(live) else MERGE_FOUND


def last_checked(ev: list, e: dict | None) -> str | None:
    """For a display that does not ask the platform now: what the log says the platform answered when last asked, in
    words that say it was not asked again. Nothing that decides anything reads this."""
    v = last_answer(ev, e) if e else None
    if v is None or v["data"].get("result") != VERIFIED:
        return None
    return (f"verified when last checked at {v['at']}; not re-checked now (as the log records it, by {v['actor']}: a note of what was "
            "asked, which anybody with the account could have written; the standing shown is what the platform says now)")


def via_words(answer: dict | None) -> str:
    """How the platform was asked, in a few words: the host, the proxy, the certificates."""
    via = (answer or {}).get("via") or {}
    if (answer or {}).get("stand_in_for_the_platform"):
        return "by a stand-in for the platform in a self-test, not the platform"
    if not via:
        return "the platform was not asked"
    certs = via.get("certificates") or {}
    return (f"at {via.get('host')}, " + (f"through the proxy the definition names ({via['proxy']})" if via.get("proxy") else "directly, with no proxy")
            + ", trusting " + (f"the certificates in {certs['path']} (sha256 {str(certs.get('sha256'))[:16]})" if certs.get("path")
                               else str(certs.get("store") or "the system's certificates"))
            + (f"; ignored from the environment: {', '.join(via['environment_ignored'])}" if via.get("environment_ignored") else ""))


def ask_now(study: "Study", ev: list, e: dict | None, act: str, factory=None) -> dict | None:
    """The platform, asked now about one lock or signature recorded from a merge (`verify_act`): the answer, or None for
    an act that was typed (practice) or not made. Within one command each act is asked once."""
    if not e or route_of(e) != PULL_REQUEST:
        return None
    key = (str(study.d), e["hash"], act)
    if LIVE is not None and key in LIVE:
        return LIVE[key]
    try:
        data = verify_act(study, ev, e, act, Path(factory or FACTORY))
    except Refused as r:
        data = {"act": act, "of": {"seq": e["seq"], "hash": e["hash"]}, "result": NOT_CHECKED, "problems": [str(r)], "told": {}, "asked": [],
                "stand_in_for_the_platform": PLATFORM_CALL is not None}
    data["asked_now_at"] = now()
    if LIVE is not None:
        LIVE[key] = data
    return data


def live_acts(study: "Study", ev: list | None = None, factory=None) -> dict:
    """{act: the platform's answer asked now, or None}, for the last lock and the last signature."""
    ev = study.events() if ev is None else ev
    last = lambda kind: next((e for e in reversed(ev) if e["kind"] == kind), None)  # noqa: E731
    return {"lock": ask_now(study, ev, last("lock.recorded"), "lock", factory),
            "signature": ask_now(study, ev, last("signature.recorded"), "signature", factory)}


def live_for(live: dict | None, e: dict | None) -> dict | None:
    """The answer asked now that is about this very event, or None."""
    for v in (live or {}).values():
        if e and isinstance(v, dict) and (v.get("of") or {}).get("hash") == e["hash"]:
            return v
    return None


def standings(ev: list, live: dict | None = None) -> dict:
    """{act: its standing, or None when the act is not made}, for the last lock and the last signature, on the answers
    asked now (`live_acts`); with none, an act recorded from a merge is at most `merge found, people not verified`."""
    last = lambda kind: next((e for e in reversed(ev) if e["kind"] == kind), None)  # noqa: E731
    live = live or {}
    return {"lock": standing_of(ev, last("lock.recorded"), live.get("lock")),
            "signature": standing_of(ev, last("signature.recorded"), live.get("signature"))}


def finding_line(ev: list, status: str | None = None, live: dict | None = None) -> str:
    """The first line of a finding wherever the tool shows one: how its two acts stand now, on the platform's answers
    asked now, and so whether it is signed. Given the log check's status, it never says signed of a study the log check
    does not call signed."""
    st = standings(ev, live)
    sig = next((e for e in reversed(ev) if e["kind"] == "signature.recorded"), None)
    if PRACTICE in st.values():
        return PRACTICE_WORDS
    said = f"lock: {st['lock'] or 'not made'}; signature: {st['signature'] or 'not made'}"
    if sig and sig["data"].get("decision") == "signed" and st["lock"] == VERIFIED and st["signature"] == VERIFIED:
        if status is not None and not status.startswith(SIGNED):
            return f"NOT SIGNED: both acts are verified ({said}), and the log check says: {status}."
        return (f"SIGNED ({said}): the platform, asked now, confirmed the people who approved the lock and the signature "
                f"(the lock asked {via_words((live or {}).get('lock'))}; the signature asked {via_words((live or {}).get('signature'))}).")
    if sig and sig["data"].get("decision") == "declined":
        return f"NOT SIGNED: the steward declined ({said})."
    if sig is None:
        return f"NOT SIGNED: the steward has not decided ({said})."
    return (f"NOT SIGNED, AWAITING VERIFICATION ({said}). An act that the platform does not confirm when asked now rests on git on one "
            "machine, which shows a merge and nothing about people; `sf.py verify-acts` asks the platform, with a token and a network.")


def log_history_problems(study: Study) -> list:
    """Every version of the study log in a commit reachable from what is checked out is a beginning of the log as it
    is now: a log rewritten and committed again (N13) fails here, because the earlier commit still holds the earlier
    log. What this cannot see is a history that was itself rewritten (an amended or rebased commit); a protected
    branch refuses that push, and the log's head at the lock is pinned in the merged request, which a verification
    compares."""
    try:
        top = git("-C", str(study.d), "rev-parse", "--show-toplevel")
        if top is None or top.returncode != 0 or not study.log.exists():
            return []
        root = Path(top.stdout.strip()).resolve()
        rel = study.log.resolve().relative_to(root).as_posix()
        revs = git("-C", str(root), "log", "--format=%H", "-n", "300", "HEAD", "--", rel)
        now_ = study.log.read_text()
        for commit in (revs.stdout.split() if revs is not None and revs.returncode == 0 else []):
            then = git("-C", str(root), "show", f"{commit}:{rel}")
            if then is not None and then.returncode == 0 and not now_.startswith(then.stdout):
                return [f"the study log as it was committed in {commit[:12]} is not a beginning of the study log here: the log was "
                        "rewritten after that commit (and committed again, if the last commit agrees with it)"]
    except (OSError, ValueError):
        return []
    return []


def repo_of(study: Study) -> Path | None:
    top = git("-C", str(study.d), "rev-parse", "--show-toplevel")
    return Path(top.stdout.strip()).resolve() if top and top.returncode == 0 and top.stdout.strip() else None


def manifest_now(study: Study, plan: dict, ev: list, factory: Path, act: str) -> dict:
    """What a request binds, worked out from the files as they stand: every checksum the act would bind. Two
    manifests are the same exactly when nothing bound has changed."""
    request = request_of(ev)
    definition = definition_stamp(Path(factory))
    out = {"schema": "science-factory/act-request/v1", "act": act, "study": study.d.name,
           "plan_sha": study.plan_sha(), "code": study.code_hashes(plan),
           "request": {"file": request["file"], "sha": sha_file(study.d / request["file"])} if request else None,
           # the referenced bases only: this repository's own base is read in place and accepts pages while a request waits, so the
           # lock records it (cmd_lock) and a request does not bind it
           "definition": {**{k: definition[k] for k in ("sha256", "files", "version", "models", "skills", "extensions", "tools",
                                                        "opening_without_verification")},
                          "knowledge": [b for b in definition["knowledge"] if b.get("kind") != "own"]},
           "held_out": held_out_block(plan), "uv_environments": study.uv_environments() if uses_uv(plan) else {}}
    fresh = ((plan.get("data") or {}).get("held_out") or {}).get("fresh_data")
    if fresh is not None:  # the proposal and, for a random set aside, its seed: a change to either after the request shows
        f = study.path(fresh)
        out["fresh_data"] = {"file": fresh, "sha256": sha_file(f), "seed_sha256": sha_file(fresh_tool().seed_path(f))}
    rel = release_of(ev)
    if rel:  # the cut-off and the working data as it stands: a file changed after the request shows in the required check
        out["release"] = {"name": rel["name"], "cut_off": rel["cut_off"], "working": {w["file"]: sha_file(study.d / w["file"]) for w in rel["working"]}}
    start = next((e for e in ev if e["kind"] == "study.started"), None)
    steps = [plan["tests"][t] for t in FREE_TESTS] + list(plan.get("rehearsals") or [])
    if act != "lock":
        steps += [plan["tests"][t] for t in HELD_OUT_TESTS if t in plan["tests"]]
    out["figures"] = {**{f["file"]: sha_file(study.d / f["file"]) for f in ((start or {}).get("data") or {}).get("exploration_figures") or []},
                      **{f["file"]: sha_file(study.path(f["file"])) for st in steps for f in figures_declared(st) if sha_file(study.path(f["file"]))}}
    if act == "lock":
        out["receipts"] = {t: sha_file(study.path(plan["tests"][t]["receipt"])) for t in FREE_TESTS}
        out["receipts"].update({f"rehearsal:{r['id']}": sha_file(study.path(r["receipt"])) for r in plan.get("rehearsals") or [] if r.get("receipt")})
    else:
        att = attached_finding(ev)
        out["finding"] = {"file": att["data"]["file"], "sha": sha_file(study.d / att["data"]["file"])} if att else None
        out["verdicts"] = {e["data"]["file"]: sha_file(study.d / e["data"]["file"]) for e in ev if e["kind"] == "review.verdict"}
        out["decision"] = None  # filled in by the request
    return out


def manifest_difference(asked: dict, now_: dict) -> list:
    """In plain words, what differs between the manifest a request carries and the files as they stand."""
    out = []
    for key in sorted(set(asked) | set(now_)):
        a_, b_ = asked.get(key), now_.get(key)
        if a_ == b_ or key in ("log_head", "prepared", "decision"):
            continue
        if key == "code" and isinstance(a_, dict) and isinstance(b_, dict):
            out += ["a bound file: " + d for d in code_difference(a_, b_)] or ["the study tool itself"]
        elif key == "definition" and isinstance(a_, dict) and isinstance(b_, dict):
            out.append(f"the factory's definition (the request binds version {a_.get('version')}, sha256 {str(a_.get('sha256'))[:16]}; "
                       f"here it is version {b_.get('version')}, sha256 {str(b_.get('sha256'))[:16]})")
        elif isinstance(a_, dict) and isinstance(b_, dict):
            out += [f"{key}: {k}" for k in sorted(set(a_) | set(b_)) if a_.get(k) != b_.get(k)]
        else:
            out.append({"plan_sha": "the analysis plan"}.get(key, key))
    return out


def definition_change_summary(locked: dict, factory: Path) -> list:
    """What changed in the definition since a lock, in the validator's own words when the locked tree can still be
    found in this repository's history; otherwise what the lock's own stamp shows (a model, a skill)."""
    root = Path(factory).resolve()
    stamp = definition_stamp(root, {"data": {"definition": locked}})
    lines = [r for r in stamp["remarks"] if "not the definition the lock recorded" not in r and "not this factory's own" not in r]
    tool = definition_tool()
    top = git("-C", str(root), "rev-parse", "--show-toplevel")
    if top is not None and top.returncode == 0 and top.stdout.strip():
        repo = Path(top.stdout.strip()).resolve()
        rel = root.relative_to(repo).as_posix() if root.is_relative_to(repo) else None
        log = git("-C", str(repo), "log", "--format=%H", "-n", "100", "--", rel) if rel else None
        for commit in (log.stdout.split() if log is not None and log.returncode == 0 else []):
            tmp = Path(tempfile.mkdtemp(prefix="sf-definition-"))
            try:
                done = subprocess.run(["git", "-C", str(repo), "archive", "--format=tar", commit, rel], capture_output=True,
                                      env={k: os.environ[k] for k in passed_names()}, stdin=subprocess.DEVNULL)
                if done.returncode != 0:
                    continue
                import io
                import tarfile
                with tarfile.open(fileobj=io.BytesIO(done.stdout)) as tar:
                    tar.extractall(tmp, filter="data")
                if tool.tree_checksum(tmp / rel)["sha256"] == locked.get("sha256"):
                    return [str(x) for x in tool.summary(tmp / rel, root)][:40] + lines
            except (OSError, ValueError, KeyError):
                continue
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
    return lines + ["the locked tree was not found in this repository's history, so the validator's summary of the change could not "
                    "be made here: run `tools/check_factory.py --summary OLD NEW` on the two trees"]


def merge_problems(study: Study, merge: dict, request_folder: str, methods=None) -> tuple:
    """Check, with git alone and offline, the merge a lock or a signature cites: (problems, what was found or None).
    The commit exists; it lies on the named branch's own line of commits (its first parents) and is reachable from
    HEAD; it has the shape of a merge method that is allowed; it brought the request in; and the request's manifest
    is in it. The shapes: `merge` is a commit with two parents, the request the same in the commit and in its second
    parent and absent or different in its first, so the request came in from the merged branch and from nowhere
    else. `squash` is a commit with one parent that brought the request in, which git cannot tell from an ordinary
    commit, so it is accepted only where the definition lists it. A rebase merge is never accepted: it rewrites the
    approved commits. `methods` is what is allowed (default: what the act recorded, or `merge`).
    All of this is local evidence. A clone can make every part of it by itself, a branch with the protected
    branch's name included, so passing it gives the standing `merge found, people not verified` and nothing more:
    git cannot say who approved the pull request, that there was one, or that the branch is protected."""
    repo = repo_of(study)
    if repo is None:
        return ["the study is not in a git work tree, so the merge the act cites cannot be checked"], None
    commit, branch = str(merge.get("commit") or ""), str(merge.get("branch") or "")
    if not re.fullmatch(r"[0-9a-f]{40,64}", commit):
        return ["the act cites no merge commit by its full checksum"], None
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,200}", branch) or ".." in branch:
        return ["the act names no protected branch"], None
    g = lambda *words: git("-C", str(repo), *words)  # noqa: E731
    ok = lambda done: done is not None and done.returncode == 0  # noqa: E731
    if not ok(g("cat-file", "-e", commit + "^{commit}")):
        return [f"the merge commit {commit[:12]} is not in this repository"], None
    refs = [r for r in (f"refs/remotes/origin/{branch}", f"refs/heads/{branch}") if ok(g("rev-parse", "--verify", "--quiet", r))]
    if not refs:
        return [f"this clone has no branch `{branch}` (neither origin/{branch} nor a local one): fetch it"], None
    ref = refs[0]
    problems = []
    line = g("rev-list", "--first-parent", ref)
    if not ok(line) or commit not in line.stdout.split():
        problems.append(f"the commit {commit[:12]} is not on the branch `{branch}` ({ref}): it is not one of that branch's own "
                        "commits (its first parents), so it was not merged there")
    if not ok(g("merge-base", "--is-ancestor", commit, "HEAD")):
        problems.append(f"the merge commit {commit[:12]} is not reachable from what is checked out here (HEAD): check out the "
                        f"protected branch `{branch}` at or after the merge")
    listed = g("rev-list", "--parents", "-n", "1", commit)
    parents = (listed.stdout.split()[1:] if ok(listed) else [])
    method = {2: "merge", 1: "squash"}.get(len(parents))
    allowed = [str(m) for m in (methods or [merge.get("method") or "merge"])]
    if method is None:
        problems.append(f"the commit {commit[:12]} has {len(parents)} parents: a merge of a pull request has two (a merge commit), or one (a "
                        "squash merge, where the definition allows it)")
    elif method not in allowed and method == "squash":
        problems.append(f"the commit {commit[:12]} has one parent: it is an ordinary commit, not a merge. A merge of a pull request has two "
                        "parents, the protected branch as it was and the request's branch. A squash merge also has one parent and git "
                        "cannot tell it from an ordinary commit, so it counts only where the definition lists it (`merge_methods: [merge, "
                        "squash]`), and then only as far as the platform confirms it. A rebase merge is not accepted")
    elif method not in allowed:
        problems.append(f"the commit {commit[:12]} is a merge commit with two parents, and this act allows only: " + ", ".join(allowed))
    rel = (study.d / request_folder / "manifest.json").relative_to(repo).as_posix()
    shown = g("show", f"{commit}:{rel}")
    if not ok(shown):
        problems.append(f"the merge commit {commit[:12]} does not hold the request's manifest ({rel})")
        return problems, None
    before = g("show", f"{commit}^1:{rel}")
    if ok(before) and before.stdout == shown.stdout:
        problems.append(f"the commit {commit[:12]} did not bring this request in or change it: the manifest was already there, "
                        "unchanged, in the commit before it on the branch")
    if method == "merge":
        merged = g("show", f"{commit}^2:{rel}")
        if not ok(merged) or merged.stdout != shown.stdout:
            problems.append(f"the request in the merge commit {commit[:12]} is not the request on the branch it merged (its second parent): "
                            "the request did not come in from the merged branch, or the merge itself changed it")
    try:
        manifest = json.loads(shown.stdout)
    except ValueError:
        problems.append("the manifest in the merge commit is not JSON")
        return problems, None
    summary_rel = (study.d / request_folder / "EVIDENCE.md").relative_to(repo).as_posix()
    blob = lambda path: (lambda d: d.stdout.strip() if ok(d) else None)(g("rev-parse", "--verify", "--quiet", f"{commit}:{path}"))  # noqa: E731
    return problems, {"manifest": manifest, "sha": sha_text(shown.stdout), "ref": ref, "method": method, "parents": parents,
                      "files": {"manifest": {"path": rel, "blob": blob(rel)}, "evidence": {"path": summary_rel, "blob": blob(summary_rel)}}}


def platform_record(path, act: str, declared: dict) -> dict:
    """The file handed to `--record-merge`, read and held to what the definition declares for the act: it says the
    pull request was merged, and that enough people other than its author approved it. On the platform the recording
    job writes this file from the platform's own record. On any other machine it is a file like any other, and
    whoever runs the command can write it by hand: so the names in it are recorded as what the tool was handed, the
    act stands as `merge found, people not verified`, and only `sf.py verify-acts`, which asks the platform itself,
    moves it further."""
    try:
        rec = json.loads(Path(path).read_text())
    except (OSError, ValueError, TypeError):
        raise Refused("`--platform-record` names the JSON file the recording job wrote from the platform's own record of the "
                      "merged pull request (factory/harnesses/github/record_act.py writes it); it could not be read")
    need = int((declared.get(act) or {}).get("approvals") or 1)
    author, approved = str(rec.get("author") or ""), [str(x.get("login") if isinstance(x, dict) else x) for x in rec.get("approved") or []]
    others = sorted({x for x in approved if x and x.casefold() != author.casefold()})
    if not rec.get("merged") or not re.fullmatch(r"[0-9a-f]{40,64}", str(rec.get("merge_commit") or "")):
        raise Refused("the platform's record does not say the pull request was merged, with its merge commit")
    if not author or len(others) < need:
        raise Refused(f"the platform's record shows {len(others)} approving review(s) by people other than the pull request's author "
                      f"({author or 'unknown'}); the definition asks for {need} for the {act}. An author's own approval does not count")
    if not PLATFORM_ACTOR.fullmatch("platform:" + str(rec.get("platform") or "")):
        raise Refused("the platform's record does not name the platform (such as github)")
    return {"platform": rec["platform"], "pull_request": rec.get("pull_request"), "url": rec.get("url"), "merge_commit": rec["merge_commit"],
            "branch": rec.get("base"), "merged_at": rec.get("merged_at"),
            "people": {"author": author, "approved": others, "merged_by": rec.get("merged_by")},
            "reviews": [x for x in rec.get("approved") or [] if isinstance(x, dict)]}


def practice_declared(factory: Path, act: str) -> bool:
    """Does the definition itself declare this act as practice (`route: practice`)? Then every study made under it
    is a practice study, with no flag needed, and says so."""
    try:
        return (acts_declared(factory).get(act) or {}).get("route") == PRACTICE
    except Refused:
        return False


def refuse_typed_act(a, act: str, factory: Path) -> None:
    if not (getattr(a, "local_practice", False) or Study.default_route == PRACTICE or practice_declared(factory, act)):
        raise Refused(ROUTES.format(act=act))


def write_request(study: Study, folder: str, summary: list, manifest: dict) -> tuple:
    out = study.d / folder
    out.mkdir(exist_ok=True)
    text = "\n".join(summary).rstrip() + "\n"
    (out / "EVIDENCE.md").write_text(text)
    manifest = {**manifest, "evidence_summary_sha": sha_text(text)}
    body = json.dumps(manifest, indent=1, sort_keys=True, default=str) + "\n"
    (out / "manifest.json").write_text(body)
    return sha_text(body), sha_text(text)


def from_the_request(study: Study, ev: list) -> dict:
    """What a request that came from an exploration's hand-over says about the exploring and its review."""
    req = request_of(ev)
    try:
        text = (study.d / req["file"]).read_text() if req else ""
    except OSError:
        text = ""
    pick = lambda label: next((ln.split("**", 2)[2].strip() for ln in text.splitlines() if ln.startswith(f"**{label}.**")), None)  # noqa: E731
    return {"how_it_was_found": pick("How it was found"), "review_of_the_lead": pick("The review of the lead"), "so_what": pick("The so what"),
            "fit": pick("The fit note"), "text": text}


def conds_text(conds: list) -> str:
    return " and ".join(f"{c['field']} {c['op']} {c['value']}" for c in conds)


def explorations_of(study: Study, plan: dict | None, ev: list) -> list:
    """The explorations a study comes from, however it was started: the one its hand-over names; one whose folder holds the
    proposal of the fresh data the plan names, or whose start set that proposal aside, byte for byte; and one whose working
    files are files the study binds. Looked for beside the study, in the workspace's `explorations/` folder, and up from
    the proposal. Each as {"dir", "how"}."""
    found = {}

    def is_exploration(d: Path) -> bool:
        return (d / "exploration-log.jsonl").is_file()
    start = next((e for e in ev if e["kind"] == "study.started"), None)
    came = ((start or {}).get("data") or {}).get("from_exploration")
    if came and came.get("path_from_study"):
        d = Path(os.path.normpath(study.d / came["path_from_study"]))
        if is_exploration(d):
            found[str(d.resolve())] = "the study was started from its hand-over"
    held = ((plan or {}).get("data") or {}).get("held_out") or {}
    prop = study.path(held["fresh_data"]).resolve() if held.get("fresh_data") else None
    candidates = []
    for base in {study.d.parent, study.d.parent.parent / "explorations", study.d.parent.parent}:
        with contextlib.suppress(OSError):
            candidates += [d for d in sorted(base.iterdir()) if d.is_dir() and is_exploration(d)]
    if prop is not None:
        for up in list(prop.parents)[:4]:
            if is_exploration(up):
                found.setdefault(str(up.resolve()), f"the plan's proposal of the fresh data ({held['fresh_data']}) is in its folder")
                candidates.append(up)
    binds = set((study.code_hashes(plan).values()) if plan else ()) | {w["sha256"] for w in (release_of(ev) or {}).get("working") or []}
    prop_sha = sha_file(prop) if prop is not None and prop.is_file() else None
    for d in dict.fromkeys(c.resolve() for c in candidates):
        try:
            first = Study._parse((d / "exploration-log.jsonl").read_text())[0]
        except (OSError, IndexError, Refused):
            continue
        sa = (first.get("data") or {}).get("set_aside") or {}
        if prop_sha and (sa.get("fresh_data") or {}).get("sha256") == prop_sha:
            found.setdefault(str(d), "its start set aside the proposal of the fresh data the plan names")
        mine = {b.get("sha256") for b in sa.get("bound") or []}
        for place in (sa.get("working") or {}).get("places") or []:
            q = Path(os.path.normpath(d / place))
            if q.is_file():
                mine.add(sha_file(q))
        if binds & {m for m in mine if m}:
            found.setdefault(str(d), "the study binds working data that it explored")
    return [{"dir": k, "how": v} for k, v in found.items()]


def so_what_for_study(study: Study, plan: dict | None, ev: list, needs_confirmed: bool) -> tuple:
    """(why not, what to show at the lock): a study that comes from an exploration, however it was started, needs the person's
    `worth-confirming` on that exploration's latest reviewed lead. A comment is that only on the platform's answer asked now; a
    so what typed at a command line (practice) is taken only where `needs_confirmed` is false (a practice lock), and is marked."""
    problems, lines = [], []
    links = explorations_of(study, plan, ev)
    if not links:
        return problems, lines
    ex = explore_tool()
    by_data = [x for x in links if x["how"] == "the study binds working data that it explored"]
    named = [x for x in links if x not in by_data]  # the hand-over, or the proposal: each of these needs the person's word
    held_back = []
    for link in links:
        x = ex.Exploration(Path(link["dir"]))
        try:
            xev = x.events()
        except Refused as r:
            problems.append(f"the exploration {Path(link['dir']).name} ({link['how']}) has a log that cannot be read: {r}")
            continue
        said = ex.so_what_now(xev)
        asked = ex.so_what_ask_now(x, said) if said else None
        st = ex.so_what_standing(xev, said, asked) if said else None
        words = ex.so_what_in_words(xev, said, asked)
        lines.append(f"{Path(link['dir']).name} ({link['how']}): {words}")
        name = Path(link["dir"]).name
        if said is None:
            problems.append(f"this study comes from the exploration {name} ({link['how']}), and no person has said its latest reviewed lead is "
                            "worth confirming")
        elif said["data"]["answer"] != "worth-confirming":
            problems.append(f"this study comes from the exploration {name} ({link['how']}), and the person's so what on its latest reviewed lead is "
                            f"{words}, not worth-confirming: a lead a person did not call worth confirming is not confirmed")
        elif st == ex.COMMENT_FOUND and needs_confirmed:
            problems.append(f"this study comes from the exploration {name} ({link['how']}), and its so what is a comment the platform did not "
                            "confirm when asked now: " + "; ".join((asked or {}).get("problems") or ["no answer"])[:300])
        elif st == PRACTICE and needs_confirmed:
            problems.append(f"this study comes from the exploration {name} ({link['how']}), and its so what was typed at a command line "
                            "(practice): held-out data on a real lock is opened only on a person's so what the platform confirms")
        else:
            continue
        if link in by_data:
            held_back.append(problems.pop())
    if named or len(held_back) < len(by_data):
        held_back = []  # named explorations each need the person's word; for data alone one exploration's is enough. Every one is shown
    return problems + held_back, lines


def refuse_unbound(factory, what: str) -> None:
    """Refuse `what` when anything under the definition or the tools is bound by nothing: bytecode (Python would load it in
    place of the source the checksum binds), a file in tools/ that is not a tool, a symlink."""
    planted = definition_tool().unbound_files(Path(factory or FACTORY), TOOL.parent)
    if planted:
        raise Refused(f"{what} is refused: " + "; ".join(planted[:5]) + (f"; and {len(planted) - 5} more" if len(planted) > 5 else "")
                      + ". The tools and the definition are source, bound by checksum; remove what is listed (it is no part of the "
                      "factory: Python made it, or somebody put it there) and run again. Nothing was recorded")


def lock_evidence(study: Study, a) -> dict:
    """Everything the lock checks and everything it shows, without recording anything: the tests and rehearsals
    passed on exactly this plan and code, every rule met its criteria, and what the people locking are shown, as
    lines. The same for a lock typed at a command line and for a request that goes into a pull request."""
    refuse_unbound(getattr(a, "factory", None), "the lock")
    unrecorded = definition_tool().acts_change_problems(Path(getattr(a, "factory", None) or FACTORY))
    if unrecorded:
        raise Refused("the lock is refused: the definition's acts by people are not a recorded change: " + "; ".join(unrecorded)
                      + ". Nothing was recorded")
    plan = checked_plan(study)
    ev = study.events()
    note_held_out(study, plan, ev)
    wanting, so_whats = so_what_for_study(study, plan, ev, needs_confirmed=False)
    if wanting:
        raise Refused("the lock is refused: " + "; ".join(wanting) + ". Nothing was recorded")
    fenced = release_step_problems(study, plan, ev)
    if fenced:
        raise Refused("the lock cannot bind the release: " + "; ".join(fenced[:4]) + ". Nothing was recorded")
    lines = []
    say = lines.append
    code, psha = study.code_hashes(plan), study.plan_sha()
    if None in code.values():
        raise Refused("a file the plan names is missing: " + ", ".join(k for k, v in code.items() if v is None))
    bound, ran = {}, []
    for t in FREE_TESTS:
        e = study.last("test.run", test=t)
        ran.append(e)
        if not e or e["data"]["exit"] != 0:
            raise Refused(f"{TEST_NAMES[t]}: not passed yet")
        if e["data"]["plan_sha"] != psha or e["data"]["code"] != code:
            raise Refused(f"{TEST_NAMES[t]} passed on a different plan or different code; run again")
        if e["data"]["receipt_sha"] != sha_file(study.path(plan["tests"][t]["receipt"])):
            raise Refused(f"the {t} receipt on disk is not the one the study log recorded")
        bound[t] = e["data"]["receipt_sha"]
    for reh in plan.get("rehearsals") or []:
        e = study.last("rehearsal.run", id=reh["id"])
        if not e or e["data"]["exit"] != 0:
            raise Refused(f"rehearsal `{reh['id']}` has not passed ({reh.get('why', 'it is in the plan')})")
        if e["data"]["plan_sha"] != psha or e["data"]["code"] != code:
            raise Refused(f"rehearsal `{reh['id']}` passed on a different plan or different code; run it again")
        bound[f"rehearsal:{reh['id']}"] = e["data"]["receipt_sha"]
        ran.append(e)
    figures = figures_for_the_lock(study, plan, ev, ran)
    try:
        known = json.loads(study.path(plan["tests"]["known-answers"]["receipt"]).read_text())
        working = json.loads(study.path(plan["tests"]["working-data"]["receipt"]).read_text())
    except ValueError:
        raise Refused("a test receipt is not JSON")
    missing = unresolved(plan, working)
    if missing:
        raise Refused("the working-data receipt does not carry these rule fields as numbers, so the opening "
                      "could not be judged: " + ", ".join(missing))
    shown = []  # what the people locking are shown: each rule, each criterion, and the rate measured beside it
    for r in plan["rules"]:
        pe = r["power_evidence"]
        try:
            block = dig(known, pe["path"])
        except (KeyError, TypeError):
            raise Refused(f"rule {r['id']}: no power evidence at `{pe['path']}` in the known-answers receipt")
        if not isinstance(block, dict) or block.get("tested_rule") != rule_as_tested(r):
            raise Refused(f"rule {r['id']}: the known-answer evidence is not for the rule as planned "
                          "(the receipt must echo the supported_if and refuted_if it exercised)")
        if not holds(pe["require"], block):
            have = {k: v for k, v in block.items() if k != "tested_rule"}
            raise Refused(f"rule {r['id']}: the known-answer tests do not show this rule failing when the idea is false "
                          f"(needs {pe['require']}, has {have})")
        shown.append(f"  {r['id']} ({r.get('role', 'secondary')}): supported if {conds_text(r['supported_if'])}; refuted if "
                     + ", or ".join(conds_text(g) for g in r["refuted_if"]) + "; anything else is inconclusive")
        for c in pe["require"]:
            need = " (required of every rule)" if c["field"] in REQUIRED_CRITERIA else ""
            shown.append(f"    criterion {c['field']} {c['op']} {c['value']}: measured {block.get(c['field'])}{need}")
        for w in pe.get("waived") or []:
            shown.append(f"    WAIVED {w['criterion']}: {w['reason']}")
    request = request_of(ev)
    if request:
        on_disk = sha_file(study.d / request["file"])
        if on_disk is None:
            raise Refused(f"the request the study was started with ({request['file']}) is missing; the lock binds it with the plan")
        request = {"file": request["file"], "sha": on_disk, "changed_since_the_start": on_disk != request["sha"]}
    definition = definition_stamp(Path(getattr(a, "factory", None) or FACTORY))
    after_opening = any(e["kind"] == "opening.started" for e in ev)
    say("What this lock binds.")
    say(f"the analysis plan: sha256 {psha}" + (" (a system trial: its held-out data is made at its own opening, and it can "
                                                  "close only as a system trial, never as a finding)" if is_system_trial(plan) else ""))
    started = next((e for e in ev if e["kind"] == "study.started"), None)
    if started and " ".join(str(started["data"].get("question")).split()) != " ".join(str(plan["question"]).split()):
        say("the question, as the study was started: " + str(started["data"].get("question")))
        say("the question, as the plan has it:       " + " ".join(str(plan["question"]).split()))
    if request:
        say(f"the request: {request['file']}, sha256 {request['sha']}"
              + (" (CHANGED since the study started; this is the text that is bound)" if request["changed_since_the_start"] else ""))
    else:
        say("the request: none was given when the study started, so none is bound")
    say(f"the factory's definition: {definition['path']}, version {definition['version']}, {definition['files']} files, sha256 {definition['sha256']}")
    say(f"the tools it runs with: tools/, {definition['tools']['files']} files, sha256 {definition['tools']['sha256']}")
    say("an opening on a lock the platform has not confirmed: " + ("ALLOWED by this definition, with a reason a person gives at the opening"
                                                                   if definition.get("opening_without_verification") == UNVERIFIED_ALLOWED else "refused"))
    say("the models its agents declare (declared, not proven): "
          + "; ".join(f"{a} {m['model']} under {m['harness']}" for a, m in sorted(definition["models"].items())))
    say("the skills its agents use, each by sha256: " + "; ".join(f"{s} {h[:16]}" for s, h in sorted(definition["skills"].items())))
    recorded = models_recorded(ev)
    say("the models this study's log records so far: "
          + ("; ".join(f"{a} {', '.join(m)}" for a, m in sorted(recorded.items())) or "no agent has written to it"))
    for remark in models_report(ev, definition)["remarks"]:
        say(f"  {remark}")
    for remark in definition["remarks"]:
        say(f"  {remark}")
    # A6-02: each vendored copy fetched again from its source at its pinned commit and compared; a copy that is not its source's
    # bytes refuses the request, and one whose source could not be reached is said in capitals, with when it was asked
    rechecked = definition_tool().extensions_module().verify(Path(getattr(a, "factory", None) or FACTORY))
    differs = [r for r in rechecked if r["state"] == "differs"]
    if differs:
        raise Refused(f"the vendored copy of {differs[0]['reference']} is not its source's bytes at commit {str(differs[0]['commit'])[:12]} "
                      f"(fetched again at {differs[0]['at']}): " + "; ".join(differs[0]["why"][:3]) + ". Fetch it again (`uv run tools/extensions.py fetch`)")
    for r in rechecked:
        say(f"the vendored copy of {r['reference']}: " + ("re-checked against its source" if r["state"] == "matches" else
                                                          "NOT RE-CHECKED AGAINST ITS SOURCE") + f" at {r['at']}")
    definition["rechecked"] = [{k: r[k] for k in ("reference", "commit", "source", "state", "at")} | {"why": r["why"][:3]} for r in rechecked]
    say(f"bound files ({len(code)}), each by sha256; a change to any of them, or anything new that Python could import "
          "beside them, blocks the opening:")
    for k in sorted(code):
        say(f"  {code[k][:16]}  {k}")
    say("commands, each with the script it runs, which is bound above:")
    for where, argv in Study.commands(plan):
        launcher, script = launch(argv)
        say(f"  {where}: {launcher} runs {script} (sha256 {code[script][:16]})")
    for reh in plan.get("rehearsals") or []:
        for n in reh.get("needs") or []:
            say(f"  rehearsals[{reh['id']}].needs: {n} (sha256 {code[str(n)][:16]})")
    environments = study.uv_environments() if uses_uv(plan) else {}
    for key, sha in environments.items():
        say(f"  a virtual environment folder that `uv run` would use: {key} (its pyvenv.cfg and interpreter, sha256 {sha[:16]}; "
              "what else is inside it is not bound)")
    asked = {w: s.get("passes_environment") for w, s in [(f"tests.{k}", v) for k, v in plan["tests"].items()]
             + [(f"rehearsals[{r['id']}]", r) for r in plan.get("rehearsals") or []] if s.get("passes_environment")}
    say("environment a command is given: a short list the tool keeps, every UV_ variable"
          + ("".join(f"; {w} is also given {', '.join(v)}" for w, v in asked.items()) if asked else "; no step asks for more"))
    say("decision rules, each criterion with the rate the known-answer tests measured beside it:")
    for line in shown:
        say(line)
    say("openings allowed: " + ", ".join(f"{t} {study.allowed(plan, t)}" for t in HELD_OUT_TESTS if t in plan["tests"]))
    history = held_out_history(study, ev, plan)
    fresh = fresh_data_of(study, plan)
    release = release_of(ev)
    wrong = release_lock_problems(study, plan, release)
    if wrong:
        raise Refused("the lock cannot bind the release: " + "; ".join(wrong))
    if release:
        n, first, last = periods_needed(release, window_for(plan, plan["tests"]["held-out"]))
        release = {**release, "needs": {"periods": n, "from": first.isoformat(), "until": last.isoformat()}}
        say(f"the release: {release_in_words(release)}; taken from {release['from']}; the plan needs "
            + (f"{n} {release['cadence']} period(s), " if n else "") + f"{first} to {last}")
    if fresh:
        say(f"the fresh data: proposed in {fresh['file']} (sha256 {fresh['sha256'][:16]}), {fresh['proposal']['kind_in_words']}, by "
            f"{fresh['proposal']['proposed']['by']}; on the record beside the studies, {fresh['record']['for_this_subject']} proposal(s) for this subject"
            + (f"; the members of the random set aside are to be drawn at the opening, {fresh['proposal']['rule'].get('k')} of "
               f"{len((fresh['proposal'].get('draw') or {}).get('drawn_from') or [])}, from the merge commit GitHub creates for this lock "
               "request and the proposal's checksum: nobody can choose them" if fresh.get("to_be_drawn_at_the_lock") else ""))
    else:
        say("the fresh data: the plan names no proposal (`data.held_out.fresh_data`), so nothing records who chose it or why")
    if getattr(a, "registry", None):
        said = ask_registry(a.registry, (fresh or {}).get("proposal"), None, plan["study"])
        if said["before"]:
            raise Refused("the lock is refused, and nothing was written: " + said["words"])
        registry = {"asked": said["registry"], "openings_read": said["openings_read"], "words": said["words"]}
    else:
        registry = {"asked": None, "words": "No registry of openings was named (`--registry`): whether another factory has opened this "
                                            "data was not checked."}
    say("the registry of openings: " + registry["words"])
    say("what is held out, and every change to it this study's log knows:")
    for line in held_out_in_words(held_out_block(plan)["block"]):
        say("  now: " + line[2:])
    for h in history:
        say(f"  {h['what']}" + (f" at event {h['at_event']}" if h["at_event"] is not None else "") + (f" by {h['by']}" if h.get("by") else "")
            + (f": {h['reason']}" if h.get("reason") else "") + f" (sha256 {h['sha'][:16]})")
    if not history:
        say("  no test or rehearsal has recorded it yet")
    on_record = record_lines(study)
    spec = plan["tests"]["held-out"]
    key, window = subject_key(plan, spec), window_for(plan, spec)
    same = [ln for ln in on_record if ln.get("key") == key and windows_overlap(ln.get("window"), window)]
    say(f"openings already on record beside this study: {len(on_record)}, of which {len(same)} are of this subject and an "
        "overlapping window" + ("" if not on_record else " (read them: the record matches subjects by text, a person "
                                                       "matches them by meaning)"))
    for ln in same + [ln for ln in on_record if ln not in same][-20:]:
        say(("  SAME SUBJECT  " if ln in same else "  ") + json.dumps(ln, sort_keys=True))
    data = {"plan_sha": psha, "code": code, "receipts": bound, "after_opening": after_opening, "request": request,
            "uv_environments": environments,
            "definition": {k: definition[k] for k in ("path", "sha256", "files", "version", "models", "skills", "extensions", "knowledge", "tools",
                                                      "opening_without_verification", "rechecked")},
            "models_recorded": recorded, "held_out": held_out_block(plan), "held_out_history": history,
            "fresh_data": {k: fresh[k] for k in ("file", "sha256", "kind", "seed_sha256", "revealed_seed", "to_be_drawn_at_the_lock")} if fresh else None,
            "figures": {f["file"]: f["sha256"] for f in figures}, **({"release": release} if release else {}), "registry": registry}
    for line in so_whats:
        say(f"the exploration this study comes from, and its person's so what, asked now: {line}")
    data["so_whats"] = so_whats
    return {"plan": plan, "ev": ev, "lines": lines, "data": data, "shown": shown, "fresh": fresh, "figures": figures}


def lock_summary(study: Study, got: dict, factory: Path) -> list:
    """The evidence summary of a lock request, in plain words: what a person reads before approving the pull
    request. Generated from the study as it stands; the manifest beside it holds the checksums."""
    plan, ev, d = got["plan"], got["ev"], got["data"]
    started = next((e for e in ev if e["kind"] == "study.started"), None)
    runs = [e for e in ev if e["kind"] in ("test.run", "rehearsal.run")]
    notes = stage_of(study, factory)["open_notes"]
    came = from_the_request(study, ev)
    reviews = [e for e in ev if e["kind"] == "review.verdict"]
    out = [f"# Lock request: {plan['study']}", "",
           "This is a request to lock a study's plan and code together, so that its held-out data can be opened once. Nothing is "
           "locked by this file. The lock is a person's act: approving and merging the pull request that carries this folder, on the "
           "protected branch. Read what follows before you approve; the checksums are in `manifest.json` beside this file, and the "
           "required check on the pull request says whether they still match the files.", "",
           "## The question", "", str(plan["question"]).strip(), ""]
    if started and " ".join(str(started["data"].get("question")).split()) != " ".join(str(plan["question"]).split()):
        out += ["As the study was started, the question read: " + str(started["data"].get("question")), ""]
    fit = next((e for e in reversed(ev) if e["kind"] == "fit.noted"), None)
    out += ["## How well the question suits agents (the fit note from intake)", ""]
    out += fit_in_words(fit) if fit else ([f"From the exploration: {came['fit']}"] if came.get("fit") else fit_in_words(None))
    out += ["", "## What would count for and against (the plan's rules)", ""] + ["    " + ln for ln in got["shown"]] + [""]
    out += ["## The fresh data that will check the idea, and why it was chosen", ""]
    rel = d.get("release")
    if rel:
        need = rel["needs"]
        out += [f"**The release, and the data as it stood.** The {release_in_words(rel)}. Taken from {rel['from']}, not typed. The plan needs "
                + (f"{need['periods']} {rel['cadence']} period(s), " if need["periods"] else "") + f"{need['from']} to {need['until']}. The lock "
                "binds these: the opening refuses fresh data with any date on or before the cut-off, and working data that has changed "
                "since the lock, and until the release can be out it says it is waiting.", ""]
    fresh = got.get("fresh")
    if fresh:
        out += fresh_tool().in_words(fresh["proposal"], record=fresh["record"]) + [""]
        out += [f"The proposal is `{fresh['file']}` (sha256 {fresh['sha256']}); approving this lock approves that choice.", ""]
    elif is_system_trial(plan):
        out += ["This is a system trial: its fresh data is a blind test case that the tool makes and seals at the opening, so nobody "
                "chose it and there is nothing to propose.", ""]
    else:
        out += ["The plan names no proposal of the fresh data (`data.held_out.fresh_data`). What it holds out was written into the plan "
                "by hand, and nothing in the study records who chose it, why, or what would make it unfair. Ask before you approve. "
                "`tools/fresh_data.py propose` writes such a proposal from metadata only.", ""]
    if d.get("registry"):
        out += [f"**The shared registry of openings.** {d['registry']['words']}"
                + (f" (asked at {d['registry']['asked']}, {d['registry']['openings_read']} opening(s) merged there)" if d["registry"].get("asked") else ""), ""]
    why = ((plan.get("data") or {}).get("held_out") or {}).get("why_this_window")
    out += ["What the plan holds out (the tools call it held-out data):", ""] + held_out_in_words(d["held_out"]["block"])
    out += ([f"- Why this, as the plan says: {' '.join(str(why).split())}"] if why else []) + ["", "Every change to it this study's log knows:", ""]
    out += [f"- {h['what']}" + (f", at log event {h['at_event']}" if h["at_event"] is not None else "") + (f", by {h['by']}" if h.get("by") else "")
            + (f": {h['reason']}" if h.get("reason") else "") for h in d["held_out_history"]] or ["- nothing recorded yet"]
    out += ["", "## The known-answer tests, working data and rehearsals", "",
            f"{len(runs)} attempts are in the log, of which {sum(1 for e in runs if e['data']['exit'] != 0)} failed. The receipts this lock would bind:", ""]
    out += [f"- {name}: sha256 {sha}" for name, sha in sorted(d["receipts"].items())]
    out += ["", "## The figures: look at each one yourself", ""] + figures_in_words(got["figures"])
    fenced = sorted({(e["data"].get("ran_in") or {}).get("confined") or "not recorded" for e in runs})
    out += ["", "How the plan's commands ran (the kernel fence, or a scratch folder only): " + ", ".join(fenced) + ".", "",
            "## The code this lock would bind", "", f"{len(d['code'])} files, each by sha256:", ""]
    out += [f"- `{k}` {v[:16] if v else 'MISSING'}" for k, v in sorted(d["code"].items())]
    out += ["", "## The factory that made this study", "",
            f"Definition version {d['definition']['version']}, {d['definition']['files']} files, sha256 {d['definition']['sha256']}; "
            f"the tools, {d['definition']['tools']['files']} files, sha256 {d['definition']['tools']['sha256']}. "
            "If the definition or the tools change after the lock, the opening is refused until the study is locked again.", "",
            ("**THIS DEFINITION ALLOWS AN OPENING WITHOUT VERIFICATION.** It says `opening_without_verification: allowed-with-a-reason` "
             "under the lock: a person may open the held-out data on this lock while the platform cannot be asked who approved it, with a "
             "reason that is logged, and the study then stays unsigned until the platform confirms the lock. If you did not mean to allow "
             "that, do not approve this request." if d["definition"].get("opening_without_verification") == UNVERIFIED_ALLOWED else
             "This definition refuses an opening on a lock the platform has not confirmed when asked at the opening "
             "(`opening_without_verification: refused`)."), "",
            "Models its agents declare (declared, not proven): " + "; ".join(f"{k} {m['model']} under {m['harness']}" for k, m in sorted(d["definition"]["models"].items())) + ".",
            "Models the log records so far: " + ("; ".join(f"{k} {', '.join(m)}" for k, m in sorted(d["models_recorded"].items())) or "no agent has written to it") + ".", "",
            "Taken by reference, each vendored under factory/vendor/ and bound by the checksum above: "
            + ("; ".join(f"{rel} ({x['kind']}), {x['source']} at commit {str(x['commit'])[:12]}" + (f", taking {', '.join(x['include'])}" if x.get("include") else "")
                         for rel, x in sorted((d["definition"].get("extensions") or {}).items())) or "nothing") + ".",
            *(["Each vendored copy, fetched again from its source at that commit when this request was written and compared file by file: "
               + "; ".join(f"{r['reference']} " + ("matched its source" if r["state"] == "matches" else
                                                   "**WAS NOT RE-CHECKED AGAINST ITS SOURCE** (" + "; ".join(r["why"])[:200] + ")") + f" at {r['at']}"
                           for r in d["definition"].get("rechecked") or []) + "."] if d["definition"].get("rechecked") else []),
            "Knowledge bases (a referenced base moved after the lock blocks the opening, as a changed definition does; this repository's own "
            "is read in place, and its checksum is recorded): " + ("; ".join(f"{b['name']} ({b['source']}, commit {str(b['commit'] or 'none')[:12]}, files sha256 "
                                                                        f"{str(b['sha256'] or 'absent')[:16]})" for b in d["definition"].get("knowledge") or []) or "none declared") + ".", "",
            "## Open notes", ""] + ([f"- {n}" for n in notes] or ["None."])
    out += ["", "## The exploration that led here, and what its reviewer said", ""]
    for line in d.get("so_whats") or []:
        out += [f"**The exploration and the person's so what, asked now.** {line}", ""]
    if came["how_it_was_found"] or came["review_of_the_lead"]:
        out += ["How many things were tried: " + str(came["how_it_was_found"] or "the request does not say."), "",
                "The review of the lead: " + str(came["review_of_the_lead"] or "the request does not say."), "",
                "A person's so what on the lead (is it worth confirming?): " + str(came["so_what"] or "the request does not say; ask before you approve."), ""]
    elif d.get("so_whats"):
        out += ["This study's request carries no hand-over from that exploration: read its log for how many things were tried before it.", ""]
    else:
        out += ["This study's request carries no hand-over from an exploration, and no exploration in the workspace set aside its proposal "
                "or explored the data it binds, so nothing is known here about what was tried before it.", ""]
    out += ["Reviews recorded in this study's own log so far: " + ("; ".join(f"{e['actor']} {e['data']['verdict']}" for e in reviews) or "none (a study is reviewed after its opening)") + ".", "",
            "## Everything the lock prints", "", "```"] + got["lines"] + ["```"]
    return out


def cmd_request_lock(study: Study, a) -> None:
    """Write the lock request into the study: the evidence summary a person reads and the manifest of what the
    lock would bind. An agent may do this; it records nothing as locked."""
    factory = Path(getattr(a, "factory", None) or FACTORY)
    study.check_actor(a.by)
    got = lock_evidence(study, a)
    manifest = manifest_now(study, got["plan"], got["ev"], factory, "lock")
    head = got["ev"][-1]
    manifest.update(log_head={"seq": head["seq"], "hash": head["hash"]}, prepared={"by": a.by, "at": now()},
                    protected_branch=(acts_declared(factory).get("lock") or {}).get("protected_branch"),
                    repository=(acts_declared(factory).get("lock") or {}).get("repository"),
                    after_opening=got["data"]["after_opening"])
    msha, ssha = write_request(study, "lock-request", lock_summary(study, got, factory), manifest)
    study.append(a.by, "lock.requested", {"manifest_sha": msha, "summary_sha": ssha, "plan_sha": manifest["plan_sha"],
                                          "held_out_sha": manifest["held_out"]["sha"]})
    print(f"lock request written: {study.d.name}/lock-request/EVIDENCE.md and manifest.json (manifest sha256 {msha[:16]}). Nothing is "
          "locked. Commit the study, open a pull request against the protected branch, and have it approved and merged by the "
          "people the definition names; the merge is the lock")


def cmd_check_request(study: Study, a) -> None:
    """Does the request in the study still match the files it was made from? The pull request's required check."""
    if a.act not in ("lock", "signature"):
        raise Refused("`--act` is lock or signature")
    problems = request_problems(study, a.act, Path(getattr(a, "factory", None) or FACTORY))
    if problems:
        raise Refused(f"the {a.act} request does not match the files as they stand: " + "; ".join(problems[:8])
                      + f". Prepare it again (`sf.py request-{a.act}`), and have it approved as it then stands")
    print(f"{a.act} request: the manifest matches the files as they stand")


def cmd_lock(study: Study, a) -> None:
    factory = Path(getattr(a, "factory", None) or FACTORY)
    if getattr(a, "record_merge", None):
        record_merged_act(study, a, "lock", factory)
        return
    need_person(a, "the lock")
    refuse_typed_act(a, "lock", factory)
    got = lock_evidence(study, a)
    for line in got["lines"]:
        print(line)
    print("THIS IS A PRACTICE LOCK, typed at a command line: no pull request, no approval the platform recorded. The study says so "
          "in its status, on its scorecard and in its finding, and it cannot close as a signed finding")
    e = study.append(a.by, "lock.recorded", {**got["data"], "evidence": a.evidence, "route": PRACTICE})
    print("The lock: plan and code locked (practice)" + (" (AFTER an opening: this study is now exploratory)" if got["data"]["after_opening"] else ""))
    print(f"post this log fingerprint where the workspace cannot rewrite it: {e['seq']}:{e['hash']}")


def request_problems(study: Study, act: str, factory: Path) -> list:
    """Why a request in the study no longer matches the files it was made from, in plain words; empty when it does."""
    folder = f"{act}-request"
    try:
        asked = json.loads((study.d / folder / "manifest.json").read_text())
        text = (study.d / folder / "EVIDENCE.md").read_text()
    except (OSError, ValueError):
        return [f"the study holds no readable {folder}/manifest.json and EVIDENCE.md: run `sf.py request-{act}`"]
    if asked.get("evidence_summary_sha") != sha_text(text):
        return ["the evidence summary (EVIDENCE.md) is not the one the manifest names: it was edited after the request was prepared"]
    plan = checked_plan(study)
    here = manifest_now(study, plan, study.events(), factory, act)
    return manifest_difference({k: v for k, v in asked.items() if k in here}, here)


def record_merged_act(study: Study, a, act: str, factory: Path) -> None:
    """Record a lock or a signature whose act was a pull request merged on the protected branch. Run by the job
    that follows the merge (factory/harnesses/github), under the platform's name. What is recorded is a merge found
    with git and the names in the file that job handed over; the act stands as `merge found, people not verified`
    until the platform is asked (`sf.py verify-acts`), because this command cannot tell the job from anybody else
    who runs it with a file of their own."""
    if not PLATFORM_ACTOR.fullmatch(str(a.by)):
        raise Refused(f"a merged {act} is recorded under the platform's name (`--by platform:github`), by the job that follows the merge; "
                      "the people who approved are read from the platform's record, not typed")
    declared = acts_declared(factory)
    rec = platform_record(a.platform_record, act, declared)
    if rec["merge_commit"] != a.record_merge:
        raise Refused("`--record-merge` names another commit than the platform's record of the merged pull request")
    branch = (declared.get(act) or {}).get("protected_branch")
    if rec["branch"] != branch:
        raise Refused(f"the pull request was merged into `{rec['branch']}`; the definition names `{branch}` as the protected branch for the {act}")
    folder = f"{act}-request"
    methods = [str(m) for m in (declared.get(act) or {}).get("merge_methods") or ["merge"]]
    problems, found = merge_problems(study, {"commit": rec["merge_commit"], "branch": branch}, folder, methods)
    if problems:
        raise Refused(f"the merge does not check out, so no {act} is recorded: " + "; ".join(problems))
    manifest = found["manifest"]
    stale = [str(r.get("login")) for r in rec["reviews"] if r.get("commit_id") and r.get("manifest_sha_at_review") not in (None, found["sha"])]
    if stale:
        raise Refused("the request changed after the approval of " + ", ".join(stale) + ": an approval covers the request as it stood "
                      "when it was given")
    differs = request_problems(study, act, factory)
    if differs:
        raise Refused(f"the files here are not the ones the merged request binds, so no {act} is recorded: " + "; ".join(differs[:8]))
    ev = study.events()
    merge = {"commit": rec["merge_commit"], "branch": branch, "ref_checked": found["ref"], "pull_request": rec["pull_request"],
             "url": rec["url"], "platform": rec["platform"], "merged_at": rec["merged_at"], "people": rec["people"],
             "manifest_sha": found["sha"], "approvals_asked": int((declared.get(act) or {}).get("approvals") or 1),
             "method": found["method"], "parents": found["parents"],
             "repository": found["manifest"].get("repository") or (declared.get(act) or {}).get("repository"),
             "people_source": "the file handed to this tool with --platform-record, on the machine where the command ran: not "
                              "checked with the platform, and no proof of who approved"}
    handed = (f"Its standing is `{MERGE_FOUND}`: git here shows the merge, and the names (" + ", ".join(rec["people"]["approved"])
              + ") are what the file handed to this tool says, which proves nothing about people. `sf.py verify-acts` asks the platform")
    if act == "lock":
        got = lock_evidence(study, a)
        e = study.append(a.by, "lock.recorded", {**got["data"], "evidence": rec["url"], "route": PULL_REQUEST, "merge": merge})
        print(f"The lock: a merge found with git, {rec['merge_commit'][:12]} on `{branch}` ({found['method']}), recorded for pull request "
              f"{rec['pull_request']}. {handed}")
    else:
        rep = check_log(study, getattr(a, "anchor", None) or manifest.get("anchors"))
        att = attached_finding(ev)
        decision = manifest.get("decision")
        if decision not in ("signed", "declined"):
            raise Refused("the merged signature request names no decision (signed or declined)")
        if decision == "signed" and (rep["status"] != READY or not att):
            raise Refused(f"only a study whose log check says it is ready is recorded as signed (this one is: {rep['status']})")
        e = study.append(a.by, "signature.recorded", {"decision": decision, "evidence": rec["url"], "route": PULL_REQUEST, "merge": merge,
                                                      "status_at_decision": rep["status"], "comment": getattr(a, "comment", None),
                                                      "finding": {"file": att["data"]["file"], "sha": att["data"]["sha"]} if att else None})
        print(f"the steward's signature: {decision}, a merge found with git, {rec['merge_commit'][:12]} on `{branch}` ({found['method']}), "
              f"recorded for pull request {rec['pull_request']}. {handed}"
              + ("; until then the study is awaiting verification, not signed" if decision == "signed" else ""))
    print(f"post this log fingerprint where the workspace cannot rewrite it: {e['seq']}:{e['hash']}")


def harness_of(name: str) -> tuple:
    """(the verifier of a harness of this factory's own definition, the `platform` block of its harness.yaml). The
    verifier is the file `verify_acts.py` in that harness's folder: it holds what is about one platform, and the one
    function that calls it. Its address is the one host the verifier itself names; a harness.yaml that names another
    is refused, so nothing in the definition or the environment can send the question elsewhere."""
    folder = FACTORY.resolve() / "harnesses" / name
    try:
        block = (yaml.safe_load((folder / "harness.yaml").read_text()) or {}).get("platform") if re.fullmatch(r"[a-z][a-z0-9-]{0,40}", name) else None
    except (OSError, yaml.YAMLError):
        block = None
    if not isinstance(block, dict) or not str(block.get("api") or "").startswith("https://") or not (folder / "verify_acts.py").is_file():
        raise Refused(f"the definition names no harness (`{name}`) that can ask a platform (a folder in harnesses/ with a "
                      "`platform.api` that begins with https:// and a verify_acts.py): the act stays at `" + MERGE_FOUND + "`")
    key = f"sf_verify_acts_{name.replace('-', '_')}"
    if key not in sys.modules:
        spec = _source_spec(key, folder / "verify_acts.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    mod = sys.modules[key]
    if block["api"].rstrip("/") != str(getattr(mod, "API", "")).rstrip("/"):
        raise Refused(f"the harness `{name}` names {block['api']} as the platform's address, and its verifier asks {getattr(mod, 'API', None)} "
                      "and nowhere else: the address is not something a definition, an option or the environment can change")
    return mod, block


def act_harness(factory: Path, act: str) -> tuple:
    """(the verifier of the harness that carries an act, the `platform` block of its harness.yaml), loaded only from this
    factory's own definition, the one beside this tool."""
    if Path(factory).resolve() != FACTORY.resolve():
        raise Refused("an act is verified with the harness of this factory's own definition (factory/ beside the tools): the program "
                      "that asks the platform is not taken from another folder")
    return harness_of(str((acts_declared(factory).get(act) or {}).get("harness") or ""))


def run_verifier(argv: list, **kw) -> subprocess.CompletedProcess:
    """The one place the program that asks the platform is started (a self-test watches it here, and starts nothing)."""
    return subprocess.run(argv, **kw)


def platform_answer(what: str, expect: dict, mod, block: dict) -> dict:
    """The platform's answer to one question (`act`: a lock or a signature; `comment`: a person's so what), from the one
    function that asks it, `platform_call` in the harness's verify_acts.py, run in a process of its own: a Python that
    reads no bytecode, no user site and no start-up file, with an environment the tool builds to hold the token and
    nothing else, so no proxy or certificate setting of the caller's reaches it. Only the proxy the definition names
    (`platform.proxy` in harness.yaml) is used. The answer says how it was asked (`via`). In a self-test a stand-in in this
    process answers (PLATFORM_CALL), and its answer is marked as a stand-in's."""
    ignored = mod.through(os.environ)
    names = [n for n in mod.TOKEN_NAMES if str(os.environ.get(n) or "").strip()]
    if PLATFORM_CALL is not None:
        got = (mod.verify if what == "act" else mod.verify_comment)(PLATFORM_CALL, mod.API, "a-self-test", expect)
        got.update(stand_in_for_the_platform=True, token_from=names[0] if names else None,
                   via={"host": "a stand-in for the platform, in this process", "proxy": None, "certificates": None, "environment_ignored": ignored})
        return got
    out = {"result": NOT_CHECKED, "problems": [], "told": {}, "asked": [], "stand_in_for_the_platform": False, "token_from": names[0] if names else None,
           "via": {"host": getattr(mod, "HOST", None), "proxy": block.get("proxy"), "certificates": None, "environment_ignored": ignored}}
    if not names:
        out["problems"] = ["no token: the platform is asked with a token from the environment (" + ", ".join(mod.TOKEN_NAMES) + "), and none "
                           "of those is set. Nothing was asked, so nothing is verified"]
        return out
    planted = definition_tool().unbound_files(FACTORY, TOOL.parent)
    if planted:
        out["problems"] = ["the platform was not asked: there is bytecode or a file bound by nothing under factory/ or tools/ ("
                           + "; ".join(planted[:3]) + "), and the program that asks is one of those files' neighbours"]
        return out
    env = {names[0]: os.environ[names[0]]}
    for k in ("SYSTEMROOT", "WINDIR"):  # what a Windows process needs to open a socket at all
        if os.environ.get(k):
            env[k] = os.environ[k]
    try:
        done = run_verifier([sys.executable, "-I", "-S", "-B", "-X", f"pycache_prefix={NO_BYTECODE}", str(Path(mod.__file__).resolve()), "--ask"],
                              input=json.dumps({"what": what, "expect": expect, "proxy": block.get("proxy")}), capture_output=True, text=True,
                              env=env, cwd=tempfile.gettempdir(), timeout=900)
        got = json.loads(done.stdout.strip().splitlines()[-1]) if done.stdout.strip() else None
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        got = None
        out["problems"] = [f"the program that asks the platform did not answer ({type(e).__name__})"]
    if not isinstance(got, dict) or got.get("result") not in (VERIFIED, REFUTED, NOT_CHECKED):
        out["problems"] = out["problems"] or ["the program that asks the platform gave no answer that can be read"]
        return out
    got.update(stand_in_for_the_platform=False, token_from=names[0])
    got.setdefault("via", {})["environment_ignored"] = ignored
    return got


def verify_act(study: Study, ev: list, e: dict, act: str, factory: Path) -> dict:
    """Verify one lock or signature that was recorded from a merge: first what git shows here, then the platform,
    asked now. Returns the data of an `act.verification` event: the result (`verified`, `refuted` or `not checked`),
    why, what the platform said, every endpoint that was asked, the name of the variable the token came from, how the
    platform was asked (`via`: the host, the proxy, the certificates), and whether a stand-in answered. Nothing here
    reads a file of names, or an earlier verification: the people are what the platform answers now, or they are not
    verified."""
    merge = e["data"].get("merge") or {}
    data = {"act": act, "of": {"seq": e["seq"], "hash": e["hash"], "merge_commit": merge.get("commit")}, "result": NOT_CHECKED,
            "problems": [], "told": {}, "asked": [], "stand_in_for_the_platform": PLATFORM_CALL is not None}
    problems, found = merge_problems(study, merge, f"{act}-request")
    if not problems and found["sha"] != merge.get("manifest_sha"):
        problems.append("the manifest in the merge commit is not the one the log recorded")
    head = (found or {}).get("manifest", {}).get("log_head") if found else None
    if isinstance(head, dict) and str(head.get("seq")).isdigit():
        at = int(head["seq"])
        data["log_head_at_the_request"] = {"seq": at, "hash": head.get("hash")}
        if at >= len(ev) or ev[at]["hash"] != head.get("hash"):
            problems.append(f"the study log here is not the log the merged request was made from: the request pins event {at} with a "
                            "checksum this log does not have there, so the log was rewritten before the act")
    if problems:
        data.update(result=REFUTED, problems=["git here: " + p for p in problems])
        return data
    mod, block = act_harness(factory, act)
    declared = acts_declared(factory).get(act) or {}
    repository = merge.get("repository") or found["manifest"].get("repository") or declared.get("repository")
    data.update(platform=block.get("name"), api=mod.API, repository=repository)
    if not repository:
        data["problems"] = ["neither the merged request nor the definition names the repository on the platform (`repository: owner/name`)"]
        return data
    expect = {"repository": repository, "branch": merge.get("branch"), "commit": merge.get("commit"), "parents": found["parents"],
              "approvals": int(merge.get("approvals_asked") or declared.get("approvals") or 1), "request": found["files"]}
    got = platform_answer("act", expect, mod, block)
    data.update({k: got.get(k) for k in ("result", "problems", "told", "asked", "answers_sha256", "via", "token_from", "stand_in_for_the_platform")})
    data["through"] = (got.get("via") or {}).get("environment_ignored") or []
    data["told"] = data["told"] or {}
    data["asked"] = data["asked"] or []
    data["problems"] = data["problems"] or []
    return data


def cmd_verify_acts(study: Study, a) -> None:
    """Ask the platform about this study's lock and signature, and record what it said. Anybody can run this, at any
    time, also on a closed study and also somebody who was not there: it needs the clone, the network and a token
    that may read the repository. Only its answer moves an act to `verified`."""
    factory = Path(getattr(a, "factory", None) or FACTORY)
    if not getattr(a, "report_only", False):
        study.check_actor(a.by)
    ev, out, live = study.events(), {}, {}
    for act, kind in (("lock", "lock.recorded"), ("signature", "signature.recorded")):
        e = next((x for x in reversed(ev) if x["kind"] == kind), None)
        if e is None:
            out[act] = {"standing": None, "said": "not made"}
        elif route_of(e) != PULL_REQUEST:
            out[act] = {"standing": PRACTICE, "said": "typed at a command line: there is nothing to verify, and it stays practice"}
        else:
            data = ask_now(study, ev, e, act, factory)
            if not getattr(a, "report_only", False):
                study.append(a.by, "act.verification", data)
                ev = study.events()
            live[act] = data
            st = standing_of(ev, e, data)
            out[act] = {"standing": st, "result_of_this_verification": data["result"], "problems": data["problems"],
                        "asked": [f"{q['status']} {q['endpoint']}" for q in data["asked"]], "token_from": data.get("token_from"),
                        "how_it_was_asked": via_words(data),
                        **({"A STAND-IN ANSWERED": "a stand-in for the platform in this process: its answer is no verification outside a self-test"}
                           if data.get("stand_in_for_the_platform") else {}),
                        "approved_by": [p["login"] for p in (data["told"].get("approved_by") or [])],
                        "pull_request": (data["told"].get("pull_request") or {}).get("url"), "recorded": not getattr(a, "report_only", False)}
    print(json.dumps({"study": study.d.name, "acts": out, "finding_first_line": finding_line(ev, live=live),
                      "what_verified_means": "the platform, asked now, said the commit is the merge of a pull request into the protected "
                                             "branch of the named repository, approved on the request as merged by enough accounts other "
                                             "than its author. Whether those accounts are the right people is for whoever reads the names"}, indent=1))
    short = [act for act, v in out.items() if v.get("result_of_this_verification") is not None and v.get("standing") != VERIFIED]
    if short:
        raise Refused("not verified: " + "; ".join(f"the {act} ({out[act]['result_of_this_verification']}): " + " | ".join(out[act]["problems"][:3]) for act in short))


def cmd_show_finding(study: Study, a) -> None:
    """The finding in force, under a first line that says how the study's two acts stand now."""
    ev = study.events()
    att = attached_finding(ev)
    if not att:
        raise Refused("no finding is attached")
    rep = check_log(study)
    print(rep["finding_first_line"])
    print()
    print((study.d / att["data"]["file"]).read_text(), end="")


def judge(plan: dict, receipt_path: Path, data_path: Path, exit_code) -> tuple:
    """The locked rules, applied to a receipt: (outcome per rule, why the method declined or None). A receipt
    counts only when the run exited 0 and the receipt names, by checksum, the data that was fetched."""
    receipt = None
    if exit_code == 0 and receipt_path.is_file():
        try:
            receipt = json.loads(receipt_path.read_text())
        except ValueError:
            receipt = None
    # an opening's receipt must name the data it read, by hash; a command that ignored the fetch has no result
    data_sha = sha_file(data_path)
    if not (isinstance(receipt, dict) and isinstance(receipt.get("data"), dict) and data_sha is not None
            and receipt["data"].get("sha256") == data_sha):
        receipt = None
    declined = receipt.get("refused") if isinstance(receipt, dict) else None
    if isinstance(receipt, dict) and not declined and unresolved(plan, receipt):
        receipt = None  # a receipt the rules cannot read is a failed run, never a quiet inconclusive
    outcomes = {}
    for r in plan["rules"]:
        if not isinstance(receipt, dict):
            outcomes[r["id"]] = "run-failed"
        elif declined:
            outcomes[r["id"]] = "inconclusive"  # planned: the locked method declining to estimate is a result
        elif holds(r["supported_if"], receipt):
            outcomes[r["id"]] = "supported"
        elif any(holds(g, receipt) for g in r["refuted_if"]):
            outcomes[r["id"]] = "refuted"
        else:
            outcomes[r["id"]] = "inconclusive"
    return outcomes, (str(declined)[:300] if declined else None)


MEMBERS_FILE = "held-out-members.json"  # the members of a random set aside, written by the opening that drew them, for its fetch to read


def random_draw_at_the_opening(study: Study, plan: dict, lock: dict, checked: dict | None, waived) -> dict | None:
    """The members of a random set aside, drawn now, once, at the opening: from the merge commit GitHub created when the lock
    request was merged, as the platform says in its answer asked at this opening, and the proposal's checksum. Nobody
    working on the question knew that commit before the merge, so nobody could choose the members. A practice lock is typed:
    its draw comes from its own log entry, which whoever typed it could have made again, and is marked as one that could be
    chosen. A lock the platform did not confirm draws nothing. None when the plan holds out no random set aside."""
    rel = ((plan.get("data") or {}).get("held_out") or {}).get("fresh_data")
    if rel is None or fresh_tool().load(study.path(rel)).get("kind") != "random":
        return None
    fresh = fresh_data_of(study, plan)  # refuses a proposal changed, off the record, or drawn when it was proposed
    if (study.d / MEMBERS_FILE).exists():
        raise Refused(f"{MEMBERS_FILE} is already in the study: the members of a random set aside are drawn by the opening, once, and a "
                      "file of members put here beforehand is somebody's choice. Remove it; nothing was opened and the opening is not used up")
    if route_of(lock) == PULL_REQUEST:
        told = ((checked or {}).get("told") or {}).get("pull_request") or {}
        merge = str((lock["data"].get("merge") or {}).get("commit") or "")
        if waived or not counts(checked) or told.get("merge_commit") != merge:
            raise Refused("a random set aside is drawn from the merge commit GitHub created for the lock request, as the platform says when "
                          "asked at the opening, and the platform did not confirm the lock now: nothing is drawn on a lock it did not confirm, "
                          "and `--people-not-verified` does not change that. Nothing was opened and the opening is not used up")
        got = fresh_tool().draw_at_the_lock(fresh["proposal"], merge, fresh["sha256"])
        return {**got, "from": "the merge commit of the lock request, as the platform said when asked at this opening", "could_be_chosen": False,
                "how_asked": via_words(checked), "stand_in": bool((checked or {}).get("stand_in_for_the_platform"))}
    got = fresh_tool().draw_at_the_lock(fresh["proposal"], lock["hash"], fresh["sha256"])
    return {**got, "from": "the practice lock's own log entry (its checksum stands in for a merge commit)", "could_be_chosen": True,
            "practice": "PRACTICE: whoever typed the lock could have typed it again until the members suited them; this draw could be chosen"}


def start_opening(study: Study, plan: dict, test: str, by: str, f, factory=None, practice_ok: bool = False, unverified_reason=None) -> tuple:
    """Everything that decides whether an opening may start, and the start itself, done while the study log is
    held: two openings asked for at the same moment cannot both pass the allowance."""
    spec = plan["tests"][test]
    ev = study.read_held(f)
    locks = [e for e in ev if e["kind"] == "lock.recorded"]
    if not locks:
        raise Refused("no lock yet: held-out data is opened only after people lock the plan and the code")
    lock = locks[-1]
    waived = None
    if study.plan_sha() != lock["data"]["plan_sha"]:
        raise Refused("the analysis plan changed after the lock")
    locked_definition = lock["data"].get("definition") or {}
    here = definition_tool().tree_checksum(Path(factory or FACTORY).resolve())
    tools_here = definition_tool().tools_checksum(TOOL.parent)
    if locked_definition.get("tools") and locked_definition["tools"] != tools_here:
        raise Refused("the tools changed after the lock (the lock binds tools/ with sha256 "
                      f"{str(locked_definition['tools'].get('sha256'))[:16]}, {locked_definition['tools'].get('files')} files; here it is "
                      f"{tools_here['sha256'][:16]}, {tools_here['files']} files): the tools a study is opened with are the tools it was "
                      "locked with. Nothing was opened and the opening is not used up. Check out the locked tools, or lock again")
    links = definition_tool().links_in(Path(factory or FACTORY).resolve())
    if links:
        raise Refused("the factory's definition holds a symlink (" + ", ".join(links[:4]) + "): a definition is the files themselves, "
                      "and a link can be pointed elsewhere without a byte of the tree changing. Nothing was opened and the opening is "
                      "not used up")
    refuse_unbound(factory, "the opening")
    if locked_definition.get("sha256") and locked_definition["sha256"] != here["sha256"]:
        raise Refused("the factory's definition changed after the lock (the lock binds the tree's checksum "
                      f"{locked_definition['sha256'][:16]}, version {locked_definition.get('version')}; the tree here is {here['sha256'][:16]}). "
                      "What changed: " + " | ".join(definition_change_summary(locked_definition, Path(factory or FACTORY)))[:1500]
                      + ". Nothing was opened and the opening is not used up. The remedy is a new lock on the definition as it is now")
    if route_of(lock) == PULL_REQUEST:
        problems, found = merge_problems(study, lock["data"].get("merge") or {}, "lock-request")
        if not problems and found["sha"] != (lock["data"].get("merge") or {}).get("manifest_sha"):
            problems.append("the manifest in the merge commit is not the one the lock recorded")
        if not problems:
            problems += ["what the merged request binds is not what is here: " + d for d in request_problems(study, "lock", Path(factory or FACTORY))]
        if problems:
            raise Refused("the lock's merge does not check out: " + "; ".join(problems[:6]) + ". Nothing was opened and the opening "
                          "is not used up")
    elif not (Study.default_route == PRACTICE or practice_ok or practice_declared(Path(factory or FACTORY), "lock")):
        raise Refused("this study's lock was typed at a command line (a practice lock), and a real study's held-out data is opened only "
                      "after a lock that was a pull request merged on the protected branch. " + ROUTES.format(act="lock")
                      + ". To open the held-out data of a practice study, say so: `open-held-out --local-practice`. Nothing was "
                      "opened and the opening is not used up")
    code = study.code_hashes(plan)
    if code != lock["data"]["code"]:
        diff = code_difference(lock["data"]["code"], code) or ["the study tool itself (run the opening with the tool that was locked)"]
        raise Refused("the code changed after the lock (check out the locked files; a changed neighbour counts, and so does "
                      "anything new that Python could import beside them): " + "; ".join(diff[:6]))
    planted = environment_problems(study, plan, lock)
    if planted:
        raise Refused("a virtual environment folder that `uv run` would use appeared or changed after the lock, and uv runs "
                      "the interpreter inside it: " + "; ".join(planted[:6]) + ". Remove it, or put back the one the lock "
                      "recorded; nothing was opened and the opening is not used up")
    release = lock["data"].get("release")
    if release:  # the data as it stood when the lock was made, and a release that can be out by now
        changed = working_changed(study, release["working"])
        if changed:
            raise Refused("the working data has changed since the lock: " + "; ".join(changed) + f". The release after {release['cut_off']} "
                          "may have arrived in it, and then the fresh data has been seen. Put back the file as it stood when the lock was "
                          "made, and fetch the release apart from it. Nothing was opened and the opening is not used up")
        waiting = release_waiting(release, window_for(plan, spec))
        if waiting:
            raise Refused(waiting)
    republished = bound_items_problems(study, plan)
    if republished:
        raise Refused("the fresh data is not what the lock bound: " + "; ".join(republished[:4]) + ". Nothing was opened and the opening "
                      "is not used up")
    if by.casefold() in ran_tests(ev):
        raise Refused(f"{by} ran this study's tests or rehearsals; the access gate is not the agent that built the "
                      "method. Open the held-out data as another actor")
    started, voided = openings_of(ev, test)
    used = len(started) - len(voided)
    if used >= study.allowed(plan, test):
        raise Refused(f"the openings allowed for {test} are used up ({used} of {study.allowed(plan, test)})")
    data_rel = spec.get("data") or plan["data"]["held_out"]["path"]
    data, rp = study.path(data_rel), study.path(spec["receipt"])
    if data.exists():
        raise Refused("held-out data is already in the workspace; only the access gate fetches it")
    if rp.exists():
        raise Refused(f"a {test} receipt already exists; an opening writes its own")
    for w in spec.get("writes") or []:
        if study.path(w).exists():
            raise Refused(f"`{w}` already exists; the plan says the opening writes it, so it must not be there beforehand")
    in_git, committed = study.committed_log()
    f.seek(0)
    if committed is not None and not f.read().startswith(committed):
        raise Refused("the study log is not a continuation of the committed study log (rewritten or cut short); "
                      "nothing is opened from a log that lost events")
    rewritten = log_history_problems(study) if in_git else []
    if rewritten:
        raise Refused(rewritten[0] + "; nothing is opened from a log that was rewritten")
    if in_git and lock["hash"] not in (committed or ""):
        raise Refused("the lock is not committed: it lands as a commit (the approved pull request) before the held-out data is opened")
    disagree = record_problems(study, ev)
    if disagree:
        raise Refused(disagree[0] + "; nothing is opened until the record and the log agree")
    for argv in (spec["fetch"], spec["command"]):  # refuse, without using the opening, what could never have started
        if not runnable(study, plan, argv):
            raise Refused(f"`{argv[0]}` is not runnable here; nothing was opened and the opening is not used up")
    if not_set(spec):
        raise Refused(f"the plan passes {', '.join(not_set(spec))} to this opening's commands (`passes_environment`) and it "
                      "is not set in the environment; set it and open again. Nothing was opened and the opening is not used up")
    if route_of(lock) == PULL_REQUEST:
        # Opened data cannot be un-opened, and a merge found with git is something a clone can make by itself. So the
        # platform is asked now, whatever the log already says, and the answer is logged whichever way it goes.
        try:
            checked = verify_act(study, ev, lock, "lock", Path(factory or FACTORY))
        except Refused as r:
            checked = {"act": "lock", "of": {"seq": lock["seq"], "hash": lock["hash"]}, "result": NOT_CHECKED, "problems": [str(r)], "told": {}, "asked": [],
                       "stand_in_for_the_platform": PLATFORM_CALL is not None}
        study._append(f, by, "act.verification", {**checked, "asked_at": "the opening"})
        ev = study.read_held(f)
        if checked.get("stand_in_for_the_platform") and not STAND_INS_COUNT:
            raise Refused("a stand-in for the platform answered in this process, and outside the self-tests of these tools a stand-in's "
                          "answer is no verification: the held-out data is opened only on the platform's own answer, asked by the program "
                          "that asks it in a process of its own. Nothing was opened and the opening is not used up")
        if checked["result"] == REFUTED:
            raise Refused("the lock is not verified, and the held-out data is opened only on a verified lock: the platform's answer does "
                          "not bear the lock out: " + " | ".join(checked["problems"][:4]) + ". This is not something "
                          "`--people-not-verified` waives. Nothing was opened and the opening is not used up")
        allowed = unverified_opening_allowed(Path(factory or FACTORY))
        if not counts(checked) and str(unverified_reason or "").strip() and not allowed:
            raise Refused(f"the lock stands as `{MERGE_FOUND}`, and this factory's definition does not allow an opening on a lock nobody "
                          "verified: `--people-not-verified` is refused unless factory.yaml says `opening_without_verification: "
                          f"{UNVERIFIED_ALLOWED}` under the lock, a change people approve like any other. The platform could not be asked: "
                          + " | ".join(checked["problems"][:3]) + ". Nothing was opened and the opening is not used up")
        if not counts(checked) and not str(unverified_reason or "").strip():
            raise Refused(f"the lock stands as `{MERGE_FOUND}`, and the held-out data is opened only on a verified lock: opened data "
                          "cannot be un-opened, and a merge found with git is something a clone can make by itself. The platform could "
                          "not be asked: " + " | ".join(checked["problems"][:3]) + ". Give the opening a token that may read the "
                          "repository and a network. " + (
                              "This definition allows one exception: in a place with no network, and only there, `open-held-out "
                              "--people-not-verified \"REASON\"` opens on the merge alone; that is logged, and the study stays at people "
                              "not verified, and so not signed, until somebody verifies it" if allowed else
                              "This definition does not allow an opening without that (`--people-not-verified` is refused unless "
                              f"factory.yaml says `opening_without_verification: {UNVERIFIED_ALLOWED}`)") + ". Nothing was opened and the "
                          "opening is not used up")
        if not counts(checked):
            if not str(by).startswith("human:"):
                raise Refused(f"`--people-not-verified` is a person's word, and {by} is not a person (human:<id>): an agent never opens "
                              "held-out data on a lock nobody verified. Nothing was opened and the opening is not used up")
            waived = {"reason": str(unverified_reason).strip(), "by": by, "why_not_verified": checked["problems"][:3]}
            print("OPENING WITHOUT VERIFYING THE PEOPLE. The lock of this study is a merge found with git on this machine; nobody has "
                  f"confirmed with the platform that people approved it. Reason given: {waived['reason']}. This is in the study log. "
                  "The study stays at people not verified, and is not signed, until `sf.py verify-acts` succeeds", file=sys.stderr)
    wanting, _so_whats = so_what_for_study(study, plan, ev, needs_confirmed=route_of(lock) == PULL_REQUEST)
    if wanting:
        raise Refused("the held-out data is not opened: " + "; ".join(wanting) + ". Nothing was opened and the opening is not used up")
    drawn = random_draw_at_the_opening(study, plan, lock, checked if route_of(lock) == PULL_REQUEST else None, waived)
    n = len(started) + 1
    prior = earlier_openings(study, plan, spec, ev)
    if drawn:
        (study.d / MEMBERS_FILE).write_text(json.dumps(drawn, indent=1, sort_keys=True) + "\n")
    before = study.listing()
    started_ev = study._append(f, by, "opening.started", {
        "test": test, "n": n, "plan_sha": study.plan_sha(), "code": code, "env": env_stamp(study, plan),
        "lock_route": route_of(lock), "lock_standing": standing_of(ev, lock, checked if route_of(lock) == PULL_REQUEST else None),
        **({"lock_asked": {"how": via_words(checked), "stand_in": bool(checked.get("stand_in_for_the_platform"))}} if route_of(lock) == PULL_REQUEST else {}),
        **({"opened_without_verification": waived} if waived else {}), **({"random_draw": drawn} if drawn else {}),
        **({"so_whats_asked_now": _so_whats} if _so_whats else {}), "definition_sha": here["sha256"],
        "lock_committed": bool(in_git), "earlier_openings_of_this_window": prior, "listing": sorted(before),
        "uv_environments": study.uv_environments() if uses_uv(plan) else {}})
    key = subject_key(plan, spec)
    line = {"study": plan["study"], "dir": study.d.name, "test": test, "key": key, "window": window_for(plan, spec),
            "at": started_ev["at"], "started": f"{started_ev['seq']}:{started_ev['hash']}"}
    if is_system_trial(plan):  # a blind test case is made at its own opening: each trial is its own subject
        line["study_kind"] = "system_trial"
        line["key"] = json.dumps({"pair": json.loads(key), "sealed at the opening": line["started"]}, sort_keys=True)
    with openings_path(study).open("a") as rec:
        rec.write(json.dumps(line, sort_keys=True) + "\n")
        rec.flush()
        os.fsync(rec.fileno())
    return n, prior, before, data_rel


def cmd_open_held_out(study: Study, a) -> None:
    if a.test not in HELD_OUT_TESTS:
        raise Refused(f"{a.test} is not a test on held-out data")
    study.check_actor(a.by)
    plan = checked_plan(study)
    spec = plan["tests"].get(a.test)
    if not spec:
        raise Refused(f"{a.test} is not in the plan")
    registry_said = None
    if getattr(a, "registry", None):  # asked before anything is started: a refusal here uses nothing up
        lock_ = study.last("lock.recorded")
        registry_said = ask_registry(a.registry, (fresh_data_of(study, plan) or {}).get("proposal"), lock_["at"] if lock_ else None, plan["study"])
        if registry_said["before"]:
            raise Refused("the opening is refused, and nothing is used up: " + registry_said["words"])
    with study.held() as f:
        n, prior, before, data_rel = start_opening(study, plan, a.test, a.by, f, getattr(a, "factory", None),
                                                   bool(getattr(a, "local_practice", False)), getattr(a, "people_not_verified", None))
    data, rp = study.path(data_rel), study.path(spec["receipt"])
    passes = spec.get("passes_environment") or ()
    mark = len(RUNS)
    fetch_exit = run_argv(study, plan, spec["fetch"], passes)
    after = study.listing()
    fetch_wrote = sorted(k for k, v in after.items() if before.get(k) != v)  # new or changed during the fetch
    rel = (study.last("lock.recorded") or {}).get("data", {}).get("release")
    release = release_dates(data, rel, window_for(plan, spec)) if rel and fetch_exit == 0 and data.is_file() else None
    run = fetch_exit == 0 and data.is_file() and not (release or {}).get("refused")
    code = run_argv(study, plan, spec["command"], passes) if run else None
    outcomes, declined = judge(plan, rp, data, code)
    e = study.append(a.by, "opening.finished", {"test": a.test, "n": n, "fetch_exit": fetch_exit, "exit": code,
                                                "receipt": spec["receipt"], "receipt_sha": sha_file(rp), "data": data_rel,
                                                "data_sha": sha_file(data), "fetch_wrote": fetch_wrote,
                                                "wrote": {w: sha_file(study.path(w)) for w in spec.get("writes") or []},
                                                "figures": figures_drawn(study, spec)[0],
                                                "env_names": given_names(passes), "ran_in": how_it_ran(mark),
                                                "outcomes": outcomes, "method_declined": declined,
                                                **({"release": release} if release else {}),
                                                **({"registry": {"asked": registry_said["registry"], "words": registry_said["words"]}} if registry_said else {})})
    if (release or {}).get("refused"):
        raise Refused(f"the data fetched is not the release after {rel['cut_off']} that the plan needs: " + "; ".join(release["refused"])
                      + f". The locked analysis was not run. The opening is used up, because the fetched data is in the workspace; this "
                      f"is in the study log ({e['seq']}:{e['hash']})")
    print(f"held-out data opened ({a.test}, opening {n}); outcomes {outcomes}" + (f" (the method declined: {declined})" if declined else "")
          + (f". The release after {rel['cut_off']}: {release['first']} to {release['last']}, sha256 {release['sha256']}" if release else ""))
    if prior:
        print(f"this data was already opened by {[x['dir'] for x in prior]}: this study is exploratory")
    if registry_said:
        print(registry_said["words"])
    print(f"post this log fingerprint where the workspace cannot rewrite it: {e['seq']}:{e['hash']}")


def cmd_void_unread(study: Study, a) -> None:
    """An opening whose fetch failed and left nothing behind may be made
    again, once a person voids it, on the record. The tool has to be able
    to say that nothing was read: it needs the opening's finished event,
    a fetch that failed, and no file new or changed in the study during
    the fetch. An opening that was started and never finished is used up."""
    need_person(a, "voiding an opening")
    if a.test not in HELD_OUT_TESTS:
        raise Refused(f"{a.test} is not a test on held-out data")
    plan = checked_plan(study)
    ev = study.events()
    started, voided = openings_of(ev, a.test)
    if not started:
        raise Refused(f"no {a.test} opening has been started")
    n = started[-1]["data"]["n"]
    if n in voided:
        raise Refused(f"{a.test} opening {n} is already voided")
    finished = [e for e in ev if e["kind"] == "opening.finished" and e["data"]["test"] == a.test and e["data"].get("n") == n]
    used_up = "it is used up and cannot be voided"
    if not finished:
        raise Refused(f"{a.test} opening {n} was started and never finished: the tool cannot say what it read, so {used_up}")
    c = finished[-1]["data"]
    spec = plan["tests"][a.test]
    data = study.path(spec.get("data") or plan["data"]["held_out"]["path"])
    present = [x for x in [data, study.path(spec["receipt"])] + [study.path(w) for w in spec.get("writes") or []] if x.exists()]
    if c.get("data_sha") or c.get("exit") is not None or present:
        raise Refused(f"this opening read data or ran the locked analysis; {used_up}")
    if not isinstance(c.get("fetch_exit"), int) or c["fetch_exit"] == 0:
        raise Refused(f"the fetch of this opening did not fail (exit {c.get('fetch_exit')}): what it fetched may be anywhere, so {used_up}")
    if c.get("fetch_wrote") is None or c["fetch_wrote"]:
        wrote = ", ".join(c.get("fetch_wrote") or ["unknown: the opening did not record it"])
        raise Refused(f"files appeared or changed in the study during the fetch ({wrote}): the tool cannot say nothing was read, so {used_up}")
    study.append(a.by, "opening.voided", {"test": a.test, "n": n, "reason": a.reason, "evidence": a.evidence})
    print(f"{a.test}: opening {n} voided ({a.reason})")


def standing_openings(ev: list) -> list:
    """Openings that were started and not voided, finished or not: each one used the data up."""
    voids = {(e["data"]["test"], e["data"]["n"]) for e in ev if e["kind"] == "opening.voided"}
    return [e for e in ev if e["kind"] == "opening.started" and (e["data"]["test"], e["data"]["n"]) not in voids]


def last_live_opening(ev: list):
    voids = {(e["data"]["test"], e["data"]["n"]) for e in ev if e["kind"] == "opening.voided"}
    live = [e for e in ev if e["kind"] == "opening.finished" and (e["data"]["test"], e["data"].get("n")) not in voids]
    return live[-1] if live else None


def cmd_review(study: Study, a) -> None:
    ev = study.events()
    if a.by.casefold() in involved(ev):
        raise Refused("this actor ran part of the study, wrote its finding or decided on it; a review agent that did "
                      "none of it reviews it (names are compared without regard to case)")
    if a.verdict not in ("approve", "block"):
        raise Refused("verdict is approve or block")
    if not any(e["kind"] == "opening.finished" for e in ev):
        raise Refused("the held-out data has not been opened yet; there is nothing to review")
    f = Path(a.file).resolve()
    if not f.is_file():
        raise Refused("the verdict file does not exist")
    (study.d / "verdicts").mkdir(exist_ok=True)
    dest = study.d / "verdicts" / f"{len(ev):03d}-{f.name}"  # never overwrites an earlier verdict
    shutil.copyfile(f, dest)
    study.append(a.by, "review.verdict", {"verdict": a.verdict, "file": f"verdicts/{dest.name}", "sha": sha_file(dest)})
    live = last_live_opening(ev)
    attached = any(e["kind"] == "finding.attached" and live and e["seq"] > live["seq"] for e in ev)
    print(f"review: {a.verdict}" + ("" if attached else " (recorded before any finding was attached: the study is ready for the "
                                                       "steward only after a verdict that follows the finding)"))
    said = study_overclaiming(study, Path(getattr(a, "factory", None) or FACTORY))
    for line in flags_in_words([f for f in (said or {}).get("flags") or [] if f["what"] == f"verdicts/{dest.name}"]):
        print(f"overclaiming check (a warning, not a refusal): {line}")


def cmd_note(study: Study, a) -> None:
    kinds = ("missing", "wrong", "stale", "contradiction", "method", "dead-end")
    if a.kind not in kinds:
        raise Refused(f"kind is one of {kinds}")
    n = sum(1 for e in study.events() if e["kind"] == "note.raised") + 1  # the study log numbers notes, not the folder
    ev = Path(a.evidence).resolve() if a.evidence else None
    shown = str(ev.relative_to(study.d)) if ev and ev.is_relative_to(study.d) else str(ev)
    note = {"id": f"NOTE-{n:03d}", "at": now(), "by": a.by, "kind": a.kind, "about": a.about,
            "text": a.text, "evidence": {"path": shown, "sha256": sha_file(ev)} if ev else None,
            "status": "open"}
    (study.d / "notes").mkdir(exist_ok=True)
    fp = study.d / "notes" / f"{note['id']}.json"
    if fp.exists():
        raise Refused(f"{fp.name} already exists and is not in the study log")
    fp.write_text(json.dumps(note, indent=1))
    try:  # the log keeps the note's words too, so a note file that is lost loses nothing
        study.append(a.by, "note.raised", {"id": note["id"], "kind": a.kind, "about": a.about, "sha": sha_file(fp),
                                           "text": a.text, "evidence": note["evidence"]})
    except Refused:
        fp.unlink(missing_ok=True)
        raise
    print(f"note {note['id']} recorded ({a.kind}: {a.about})")


def cmd_curation_list(study: Study, a) -> None:
    route = {"missing": "draft the page at status draft in the queue of drafts; a person decides whether it joins the wiki",
             "wrong": "amend the named page by pull request; a signed page keeps its signature only once the steward signs "
                      "it again",
             "stale": "check the named page against its source again and move its stale_after",
             "contradiction": "open a steward review; never resolve by editing either side",
             "method": "amend the recipe or the computation by pull request with the known-answer test evidence "
                       "attached; a signed recipe stays stable and owes a signature",
             "dead-end": "draft a dead-end page: the attempt, the failure, and what would reopen it"}
    by_subject = {}
    resolved = {e["data"]["id"] for e in study.events() if e["kind"] == "note.resolved"}
    for e in study.events():  # the study log says which notes exist; a file that vanished is still listed
        if e["kind"] != "note.raised" or e["data"]["id"] in resolved:
            continue
        fp = study.d / "notes" / f"{e['data']['id']}.json"
        try:
            f = json.loads(fp.read_text())
        except (OSError, ValueError):
            kept = e["data"].get("text")
            f = {"id": e["data"]["id"], "at": e["at"], "by": e["actor"], "kind": e["data"]["kind"], "about": e["data"]["about"],
                 "status": "open", "evidence": e["data"].get("evidence"),
                 "text": kept if kept is not None else "the note file is missing or unreadable, and this study log was "
                                                        "written before the tool kept a note's words in the log",
                 "restored": "the note file is missing or unreadable; these words are the study log's copy"}
        if f.get("status", "open") == "open":
            by_subject.setdefault(str(f.get("about")), []).append({**f, "route": route.get(f.get("kind"), "steward review")})
    out = {"study": study.d.name, "generated": now(), "open_notes": sum(len(v) for v in by_subject.values()),
           "by_subject": by_subject,
           "acts": standings(study.events(), live_acts(study)),
           "what_a_draft_says_of_this_study": ("a page drafted from this study says how its two acts stand, in these words: "
                                               + finding_line(study.events(), live=live_acts(study))),
           "contract": "the curating agent drafts at status draft with its own generated event; "
                       "it never merges and never signs"}
    (study.d / "curation-list.json").write_text(json.dumps(out, indent=1))
    print(f"curation list: {out['open_notes']} open note(s) across {len(by_subject)} subject(s)")


# ---- the fit note: how well a question suits agents, written at intake ----------
FIT_KEYS = {"answer_is": ("exact", "checkable", "a judgement"), "data_at_hand": ("yes", "partly", "no"),
            "mostly": ("computation", "reading", "judgement"), "person_must_supply": None,
            "verdict": ("good-fit", "fit-with-a-person-steering", "poor-fit"), "why": None, "taste_needed": None}
FIT_WORK_STARTED = ("look.run", "test.run", "rehearsal.run")  # a fit note is written before any of these


def fit_words(fit):
    """A fit note as words: YAML reads an unquoted yes or no as true or false, and the note means the word."""
    if not isinstance(fit, dict):
        return fit
    return {k: ({True: "yes", False: "no"}[v] if isinstance(v, bool) and k == "data_at_hand" else v) for k, v in fit.items()}


def fit_problems(fit) -> list:
    """Why a fit note is not complete, in words. It is advice to a person: these are the parts it must have, and nothing more."""
    fit = fit_words(fit)
    if not isinstance(fit, dict):
        return ["a fit note is a mapping with the keys " + ", ".join(FIT_KEYS)]
    p = [f"`{k}` is missing" for k in FIT_KEYS if k not in fit] + [f"`{k}` is not a key of a fit note" for k in fit if k not in FIT_KEYS]
    for k, allowed in FIT_KEYS.items():
        if k not in fit:
            continue
        if allowed and fit[k] not in allowed:
            p.append(f"`{k}` is one of {', '.join(allowed)}")
        elif not allowed and (not isinstance(fit[k], str) or len(fit[k].split()) < 3):
            p.append(f"`{k}` is a sentence, in words")
    return p


def record_fit(log_owner, ev: list, by: str, file: str) -> dict:
    """Read a fit note, check it, and return what the event records. The note blocks nothing; it is refused only when it is
    incomplete or late (once work has started it is no longer a note at intake)."""
    started = [e for e in ev if e["kind"] in FIT_WORK_STARTED]
    if started:
        raise Refused(f"work has started ({started[0]['kind']} at event {started[0]['seq']}): a fit note is written at intake, before the first "
                      "look or test. It is advice to the person and never blocks the work, so the work goes on without it")
    try:
        fit = fit_words(yaml.safe_load(Path(file).read_text()))
    except (OSError, yaml.YAMLError) as e:
        raise Refused(f"the fit note cannot be read as YAML ({e})")
    problems = fit_problems(fit)
    if problems:
        raise Refused("the fit note is not complete: " + "; ".join(problems))
    return {**{k: " ".join(str(fit[k]).split()) for k in FIT_KEYS}, "file_sha256": sha_file(Path(file)),
            "is": "advice to the person from intake; it blocks nothing"}


def fit_in_words(e: dict | None) -> list:
    if not e:
        return ["No fit note was written at intake: nothing records how well the question suits agents or what it needs from a person."]
    d = e["data"]
    return [f"**{d['verdict']}**, noted by {e['actor']}" + (f" (model {e['model']} as declared)" if e.get("model") else "") + f": {d['why']}",
            f"The answer is {d['answer_is']}; the data is at hand: {d['data_at_hand']}; the work is mostly {d['mostly']}.",
            f"What a person has to supply: {d['person_must_supply']}", f"The taste or expertise the work will need from a person: {d['taste_needed']}",
            "This is advice from intake; it blocked nothing."]


def cmd_fit(study: Study, a) -> None:
    """The coordinating agent's fit note at intake: how well the question suits agents, a verdict, and what it needs from a person."""
    study.check_actor(a.by)
    ev = study.events()
    if not ev:
        raise Refused("the study is not started; start it with the request, then write the fit note before the first test")
    data = record_fit(study, ev, a.by, a.file)
    study.append(a.by, "fit.noted", data)
    print("fit note recorded (advice, it blocks nothing): " + " ".join(fit_in_words(study.last("fit.noted"))[:1]))


# ---- the overclaiming check: words that claim more than the work can show ----------
UNCERTAINTY_KEYS = ("se", "stderr", "standard_error", "sd", "sigma", "uncertainty", "half_width")
DECIMAL = re.compile(r"(?<![\d.])\d+\.\d+(?![\d.])")
PLUS_MINUS = re.compile(r"(?<![\d.])(\d+\.\d+)\s*(?:±|\+/-|\+-)\s*(\d+(?:\.\d+)?)(?![\d.])")
TOOL_SECTION = "## Who did what, from the logs"  # what the tool adds to a finding: its own words, not the author's


def overclaiming_listing(factory: Path, applies_to: str) -> tuple:
    """(the scorer's name, its list of phrases) for the overclaiming check that applies to a study or an exploration; (None, None)
    when the definition has none. The list is the factory's own file, which people may edit."""
    for f in sorted((Path(factory) / "scorers").glob("*/scorer.md")):
        try:
            fm = definition_tool().front_matter(f.read_text())[0]
        except (OSError, ValueError, yaml.YAMLError):
            continue
        if fm.get("check") == "overclaiming" and fm.get("applies_to", "study") == applies_to and fm.get("phrases"):
            try:
                return f.parent.name, yaml.safe_load((Path(factory) / "scorers" / str(fm["phrases"])).read_text()) or {}
            except (OSError, yaml.YAMLError):
                raise Refused(f"the overclaiming check {f.parent.name} names a list of phrases that cannot be read: run check_factory.py")
    return None, None


def decimals(number: str) -> int:
    return len(number.partition(".")[2])


def allowed_decimals(u: float, beyond: int) -> int:
    return max(0, -math.floor(math.log10(abs(u)))) + beyond if u else 99


def with_uncertainty(obj, out=None) -> list:
    """(value, uncertainty) for every number a receipt gives beside an interval or an uncertainty, all the way down."""
    out = [] if out is None else out
    if isinstance(obj, dict):
        u = next((float(obj[k]) for k in UNCERTAINTY_KEYS if is_num(obj.get(k)) and float(obj[k]) > 0), None)
        if u is None and is_num(obj.get("ci_low")) and is_num(obj.get("ci_high")) and obj["ci_high"] > obj["ci_low"]:
            u = (float(obj["ci_high"]) - float(obj["ci_low"])) / 2
        if u is not None:
            out += [(float(v), u) for k, v in obj.items() if is_num(v) and k not in UNCERTAINTY_KEYS]
        for v in obj.values():
            with_uncertainty(v, out)
    elif isinstance(obj, list):
        for v in obj:
            with_uncertainty(v, out)
    return out


def overclaiming_flags(text: str, listing: dict, supported: bool, what: str, receipts: tuple = ()) -> list:
    """Every phrase of the list in the text, and every number stated more finely than its uncertainty supports, each with the
    line it stands on: [{what, line, phrase, why}]. A warning: nothing is refused on it."""
    out, beyond = [], int(((listing or {}).get("precision") or {}).get("digits_beyond_uncertainty") or 1)
    pairs = [pv for r in receipts for pv in with_uncertainty(r)]
    for n, line in enumerate(text.splitlines(), 1):
        if line.strip() == TOOL_SECTION:
            break
        for ph in (listing or {}).get("phrases") or []:
            m = re.search(r"\b(?:" + str(ph["pattern"]) + r")\b", line, re.I)
            if not m or (ph.get("when") == "not-supported" and supported) or (ph.get("unless") and re.search(str(ph["unless"]), line, re.I)):
                continue
            out.append({"what": what, "line": n, "phrase": m.group(0), "why": ph["why"]})
        for m in PLUS_MINUS.finditer(line):
            if decimals(m.group(1)) > allowed_decimals(float(m.group(2)), beyond):
                out.append({"what": what, "line": n, "phrase": m.group(0),
                            "why": f"stated to {decimals(m.group(1))} decimals beside an uncertainty of {m.group(2)}, which supports {allowed_decimals(float(m.group(2)), beyond)}"})
        for m in DECIMAL.finditer(line):
            t = m.group(0)
            for v, u in pairs:
                if abs(float(t) - v) <= 0.5 * 10 ** -decimals(t) + 1e-12 and decimals(t) > allowed_decimals(u, beyond):
                    out.append({"what": what, "line": n, "phrase": t, "why": f"stated to {decimals(t)} decimals; the receipt's uncertainty beside it "
                                f"({u:.3g}) supports {allowed_decimals(u, beyond)}"})
                    break
    return out


def flags_in_words(flags: list) -> list:
    return [f"{f['what']}, line {f['line']}: `{f['phrase']}`: {f['why']}" for f in flags]


def study_overclaiming(study: Study, factory: Path, ev: list | None = None) -> dict | None:
    """The overclaiming check of a study: the finding in force and the reviews after the opening. None when the definition has no
    such check; `pending` when there is no finding yet."""
    name, listing = overclaiming_listing(factory, "study")
    if not name:
        return None
    ev = study.events() if ev is None else ev
    att = attached_finding(ev)
    if not att:
        return {"scorer": name, "result": "pending", "flags": []}
    finished = [e for e in ev if e["kind"] == "opening.finished"]
    try:
        primary = [r["id"] for r in study.plan()["rules"] if r.get("role", "secondary") == "primary"]
    except (Refused, KeyError, TypeError):
        primary = []
    outcomes = finished[-1]["data"].get("outcomes") or {} if finished else {}
    supported = bool(primary) and all(outcomes.get(r) == "supported" for r in primary)
    receipts = []
    with contextlib.suppress(OSError, ValueError, KeyError):
        receipts.append(json.loads((study.d / finished[-1]["data"]["receipt"]).read_text()))
    flags = overclaiming_flags((study.d / att["data"]["file"]).read_text(errors="replace"), listing, supported, att["data"]["file"], tuple(receipts))
    for e in ev:
        if e["kind"] == "review.verdict" and e["seq"] > att["seq"] and (study.d / e["data"]["file"]).is_file():
            flags += overclaiming_flags((study.d / e["data"]["file"]).read_text(errors="replace"), listing, supported, e["data"]["file"], tuple(receipts))
    return {"scorer": name, "result": "warn" if flags else "pass", "flags": flags, "supported": supported}


# ---- who did each step: a contribution statement drawn from the logs ----------
WORK = (  # (the kind of work, in words; the kinds of event that are that work)
    ("asking the question", ("study.started", "exploration.started")),
    ("the fit note at intake", ("fit.noted",)),
    ("choosing the fresh data", ("fresh-data.proposed",)),
    ("exploring", ("knowledge.listed", "knowledge.read", "look.run", "look.refused", "choice.recorded", "lead.recorded", "lead.corrected")),
    ("planning and testing the method", ("test.run", "rehearsal.run", "held-out.changed")),
    ("reviewing", ("review.verdict",)),
    ("the so what", ("so-what.asked", "so-what.recorded")),
    ("coordinating", ("reviewer.named", "handed.over", "lock.requested", "signature.requested", "exploration.ended", "study.closed")),
    ("the lock", ("lock.recorded",)),
    ("the opening", ("opening.started", "opening.finished", "opening.voided")),
    ("writing the finding", ("finding.attached",)),
    ("the signature", ("signature.recorded",)),
    ("raising notes and drafting knowledge", ("note.raised", "note.resolved")),
    ("asking the platform", ("act.verification", "so-what.verification")),
)
LOG_CANNOT_SHOW = ("What the logs cannot show. They record who wrote each event and nothing else: the thinking that left no event (choosing "
                   "the problem, the conversations, what was read outside the tools, a person steering an agent in its chat) is not in them. "
                   "An agent's model is the name its caller declared, and nothing checks it. A person's name typed at a command line (practice) "
                   "shows nothing about who acted; an act on the platform names the accounts the platform confirmed when asked now, and names a "
                   "tool was handed are shown as handed, with their standing.")


def who_in_words(e: dict, roles: tuple, live: dict | None = None) -> str:
    """An event's actor as a reader of a paper would want it: a person by the account the platform confirmed when asked now,
    names a tool was handed as handed (with the standing they have), or an agent by its role and the model it declared."""
    actor, d = str(e["actor"]), e.get("data") or {}
    answer = (live or {}).get(e.get("hash")) if e.get("hash") else None
    if e.get("kind") in ("act.verification", "so-what.verification"):
        base = (f"{actor} (an AI agent, model {e.get('model') or 'not recorded'} as declared)" if actor.startswith("agent:") else
                f"{actor} (a person, by the name typed)" if actor.startswith("human:") else f"{actor} (the name the job runs under)")
        return base + ", asking the platform: a note of what was asked and when, which proves nothing by itself"
    if actor.startswith("platform:"):
        if d.get("comment"):
            return (f"{d['comment']['author']} (an account on {actor[9:]}, by a comment, " + ("confirmed by the platform asked now)" if counts(answer) else
                    "as the job that recorded it was handed it, not confirmed by the platform; standing: comment recorded, person not verified)"))
        if counts(answer):
            people = [p.get("login") for p in (answer.get("told") or {}).get("approved_by") or []]
            return (", ".join(people) or "nobody named") + f" (accounts on {actor[9:]}, by approving a pull request, confirmed by the platform asked now)"
        people = ((d.get("merge") or {}).get("people") or {}).get("approved") or []
        return ("names handed to the tool with the merge: " + (", ".join(people) or "none") + f" (said to be accounts on {actor[9:]} that approved "
                f"a pull request; not confirmed by the platform; standing: {MERGE_FOUND})")
    if actor.startswith("agent:"):
        name = actor[6:]
        role = next((r for r in roles if name == r or name.startswith((r + "-", r + "_"))), None)
        return f"{actor} (an AI agent{', the ' + role + ' role' if role else ''}, model {e.get('model') or 'not recorded'} as declared)"
    return f"{actor} (a person, by the name typed)"


def contribution(logs: list, roles: tuple, extra: list | None = None, live: dict | None = None) -> dict:
    """{"rows": [{work, who, events}], "paragraph": words, "cannot_show": words} from one or more logs, each (what, events).
    `extra` are events that are not in a log but name who did a step (the proposal of the fresh data). `live` maps an
    event's hash to the platform's answer about it asked now: only such an answer names a person as confirmed."""
    events = [e for _what, ev in logs for e in ev] + list(extra or [])
    rows = []
    for work, kinds in WORK:
        count_by = {}
        for e in events:
            if e["kind"] in kinds and not (e["kind"] == "note.resolved" and work != "raising notes and drafting knowledge"):
                who = who_in_words(e, roles, live)
                count_by[who] = count_by.get(who, 0) + 1
        rows.append({"work": work, "who": [{"actor": w, "events": n} for w, n in count_by.items()]})
    started = next((e for e in events if e["kind"] in ("study.started", "exploration.started")), None)
    asked = (started or {}).get("data", {}).get("asked_by") if started else None
    said = []
    for r in rows:
        if r["who"]:
            said.append(f"{r['work']}: " + "; ".join(f"{w['actor']}, {w['events']} event{'s' if w['events'] != 1 else ''}" for w in r["who"]))
    para = ("Contributions, from the logs. " + (f"The question was asked by {asked}. " if asked else
                                               "The request names nobody as having asked; the logs show who started the work. ")
            + ". ".join(x[0].upper() + x[1:] for x in said) + ". "
            + "Steps with no event yet: " + (", ".join(r["work"] for r in rows if not r["who"]) or "none") + ".")
    return {"rows": rows, "paragraph": para, "cannot_show": LOG_CANNOT_SHOW, "logs": [w for w, _ in logs]}


def contribution_lines(c: dict, title: str) -> list:
    out = [f"# Who did what: {title}", "", c["paragraph"], "", "| Kind of work | Who, as the log records them | Events |", "|---|---|---|"]
    for r in c["rows"]:
        for w in r["who"] or [{"actor": "no event yet", "events": 0}]:
            out.append(f"| {r['work']} | {w['actor']} | {w['events']} |")
    return out + ["", c["cannot_show"], "", "Drawn from: " + ", ".join(c["logs"]) + ".", ""]


def roles_of(factory: Path) -> tuple:
    return tuple(sorted((p.name for p in (Path(factory) / "agents").iterdir() if (p / "agent.md").is_file()), key=len, reverse=True)) \
        if (Path(factory) / "agents").is_dir() else ()


def exploration_log_of(study: Study, ev: list):
    """The log of the exploration a study was handed over from, as its start recorded it, or None."""
    start = next((e for e in ev if e["kind"] == "study.started"), None)
    came = (start or {}).get("data", {}).get("from_exploration") if start else None
    if not came:
        return None
    log = Path(os.path.normpath(study.d / came["path_from_study"])) / "exploration-log.jsonl"
    return (f"the exploration {came['id']}", Study._parse(log.read_text())) if log.is_file() else None


def fresh_data_event(proposal: dict | None) -> list:
    who = ((proposal or {}).get("proposed") or {})
    return [{"kind": "fresh-data.proposed", "actor": who["by"], "model": who.get("model"), "data": {}}] if who.get("by") else []


def study_contribution(study: Study, factory: Path) -> dict:
    ev = study.events()
    logs = [(f"the study {study.d.name}", ev)]
    live = {e["hash"]: v for e, v in ((e, ask_now(study, ev, e, "lock" if e["kind"] == "lock.recorded" else "signature", factory))
                                      for e in ev if e["kind"] in ACTS_BY_PEOPLE) if v}
    x = exploration_log_of(study, ev)
    if x:
        logs.insert(0, x)
        start = next((e for e in ev if e["kind"] == "study.started"), None)
        xdir = Path(os.path.normpath(study.d / start["data"]["from_exploration"]["path_from_study"]))
        ex = explore_tool()
        for e in x[1]:
            if e["kind"] == "so-what.recorded" and e["data"].get("route") == "comment":
                v = ex.so_what_ask_now(ex.Exploration(xdir), e)
                if v:
                    live[e["hash"]] = v
    extra = []
    try:
        fresh = fresh_data_of(study, study.plan())
        extra = fresh_data_event(fresh["proposal"]) if fresh else []
    except Refused:
        pass
    return contribution(logs, roles_of(factory), extra, live)


def cmd_contribution(study: Study, a) -> None:
    """Write who did each step of this study (and of the exploration it came from), drawn from the logs, as contribution.md
    and contribution.json in the study: a paragraph a scientist can paste into a paper, and what the logs cannot show."""
    c = study_contribution(study, Path(getattr(a, "factory", None) or FACTORY))
    lines = contribution_lines(c, study.d.name)
    if not getattr(a, "print_only", False):  # --print-only: the same statement, and no file written (the factory server's read tool)
        (study.d / "contribution.md").write_text("\n".join(lines))
        (study.d / "contribution.json").write_text(json.dumps(c, indent=1) + "\n")
    print("\n".join(lines))


def cmd_attach(study: Study, a) -> None:
    """The drafted finding (or negative result) joins the record, by hash."""
    ev = study.events()
    if not any(e["kind"] == "opening.finished" for e in ev):
        raise Refused("there is no finished opening to write a finding from")
    if any(e["kind"] == "signature.recorded" for e in ev):
        raise Refused("the steward has already decided on this study; nothing is attached after the signature. The "
                      "finding the steward decided on is the one in the signature event; a different finding is a new study")
    f = Path(a.file).resolve()
    if not f.is_file():
        raise Refused("the finding file does not exist")
    lock_e = study.last("lock.recorded")
    lock_standing = standing_of(ev, lock_e, ask_now(study, ev, lock_e, "lock", getattr(a, "factory", None)))
    first = " ".join(next((ln for ln in f.read_text(errors="replace").splitlines() if ln.strip()), "").split())
    for standing, words, what in ((PRACTICE, PRACTICE_WORDS, "was typed at a command line (a practice lock)"),
                                  (MERGE_FOUND, UNVERIFIED_WORDS, "is a merge found with git whose people are not verified")):
        if lock_standing == standing and words not in first:
            raise Refused(f"this study's lock {what}, and its finding has to say so in its first line. Make this sentence the first "
                          f"line of the finding, word for word, and attach again: {words}")
    (study.d / "finding").mkdir(exist_ok=True)
    dest = study.d / "finding" / f"{len(ev):03d}-{f.name}"
    shutil.copyfile(f, dest)
    c = study_contribution(study, Path(getattr(a, "factory", None) or FACTORY))
    with dest.open("a") as out:  # the finding carries who did each step, as the logs show it when it is attached
        out.write("\n\n## Who did what, from the logs\n\n" + c["paragraph"] + "\n\n" + c["cannot_show"] + "\n")
    study.append(a.by, "finding.attached", {"file": f"finding/{dest.name}", "sha": sha_file(dest)})
    said = study_overclaiming(study, Path(getattr(a, "factory", None) or FACTORY))
    for line in flags_in_words((said or {}).get("flags") or []):
        print(f"overclaiming check (a warning, not a refusal): {line}")
    live = last_live_opening(ev)
    earlier = any(e["kind"] == "review.verdict" and live and e["seq"] > live["seq"] for e in ev)
    print(f"finding attached: finding/{dest.name}" + (" (the reviews recorded before it do not cover it: the review "
                                                        "agent reads this finding and records a verdict again)" if earlier else ""))


def attached_finding(ev: list):
    """The finding in force: the last one attached since the last opening that stands."""
    live = last_live_opening(ev)
    found = [e for e in ev if e["kind"] == "finding.attached" and live and e["seq"] > live["seq"]]
    return found[-1] if found else None


def cmd_signature(study: Study, a) -> None:
    """The steward's signature, in the study log. In a real study the signature is the merge of the pull request that
    carries the signature request; this records that it happened, or that the steward declined, on which finding (its
    path and checksum), and where."""
    factory = Path(getattr(a, "factory", None) or FACTORY)
    if getattr(a, "record_merge", None):
        record_merged_act(study, a, "signature", factory)
        return
    if a.decision not in ("signed", "declined"):
        raise Refused("the decision is signed or declined")
    ev = study.events()
    if not standing_openings(ev):
        raise Refused("the steward decides after the held-out data has been opened; to stop a study before that, close it "
                      "with an early exit such as `close --outcome withdrawn --cite ...`")
    rep = check_log(study, a.anchor)
    att = attached_finding(ev)
    if getattr(a, "prepare", False):
        study.check_actor(a.by)
        if a.decision == "signed" and (rep["status"] != READY or not att):
            raise Refused(f"a request to sign is prepared only for a study whose log check says it is ready (this one is: {rep['status']})")
        plan = checked_plan(study)
        manifest = manifest_now(study, plan, ev, factory, "signature")
        manifest.update(decision=a.decision, log_head={"seq": ev[-1]["seq"], "hash": ev[-1]["hash"]}, prepared={"by": a.by, "at": now()},
                        status_at_request=rep["status"], anchors=list(a.anchor or []),
                        protected_branch=(acts_declared(factory).get("signature") or {}).get("protected_branch"),
                        repository=(acts_declared(factory).get("signature") or {}).get("repository"))
        msha, ssha = write_request(study, "signature-request", signature_summary(study, plan, ev, rep, att, a.decision), manifest)
        study.append(a.by, "signature.requested", {"manifest_sha": msha, "summary_sha": ssha, "decision": a.decision})
        print(f"signature request written: {study.d.name}/signature-request/EVIDENCE.md and manifest.json (manifest sha256 {msha[:16]}). "
              "Nothing is signed. The steward's approval and merge of the pull request that carries it, on the protected branch, is "
              "the signature")
        return
    need_person(a, "the steward's signature")
    refuse_typed_act(a, "signature", factory)
    if a.decision == "signed":
        if rep["status"] != READY:
            raise Refused(f"only a study whose log check says it is ready is recorded as signed (this one is: {rep['status']})")
        if not att:
            raise Refused("no finding is attached")
        if sha_file(study.d / att["data"]["file"]) != att["data"]["sha"]:
            raise Refused(f"the finding on disk ({att['data']['file']}) is not the one that was attached; the signature names "
                          "a finding by its checksum, so restore the attached text")
    study.append(a.by, "signature.recorded", {"decision": a.decision, "evidence": a.evidence, "route": PRACTICE,
                                              "status_at_decision": rep["status"], "comment": a.comment,
                                              "finding": {"file": att["data"]["file"], "sha": att["data"]["sha"]} if att else None})
    print(f"the steward's signature: {a.decision} (practice: typed at a command line)"
          + (f" (finding {att['data']['file']}, sha256 {att['data']['sha'][:12]})" if att else ""))


def cmd_request_signature(study: Study, a) -> None:
    """Write the signature request into the study: the finding, the review, the outcome under the locked rules and
    what merging the pull request would sign. An agent may do this; it records nothing as signed."""
    a.prepare = True
    cmd_signature(study, a)


def signature_summary(study: Study, plan: dict, ev: list, rep: dict, att, decision: str) -> list:
    """The evidence summary of a signature request, in plain words: the finding, the verdict of the review, the
    outcome the locked rules gave, and what merging the pull request would sign."""
    lock = [e for e in ev if e["kind"] == "lock.recorded"][-1]
    out = [f"# Signature request: {plan['study']}", "",
           f"This is a request for the steward's decision on a finding: **{decision}**. Nothing is signed by this file. The signature "
           "is the steward's act: approving and merging the pull request that carries this folder, on the protected branch. The "
           "checksums are in `manifest.json` beside this file, and the required check on the pull request says whether they still "
           "match the files.", "",
           "## The question", "", str(plan["question"]).strip(), "",
           "## What the opening showed", "", f"The log check says: {rep['status']}.", ""]
    out += [f"- {t}: " + ", ".join(f"{rule} {o}" for rule, o in sorted(o_.items())) for t, o_ in sorted(rep["outcomes"].items())] or ["- no opening has a result"]
    opened = [e for e in ev if e["kind"] == "opening.finished"]
    figs = [{"file": f["file"], "sha256": f["sha256"], "caption": f["shows"], "by": f"the opening of {e['data']['test']} (opening {e['data']['n']})"}
            for e in opened[-1:] for f in e["data"].get("figures") or []]
    for f in figs:
        if sha_file(study.d / f["file"]) != f["sha256"]:
            raise Refused(f"the figure {f['file']} is not the picture the opening drew (its checksum differs); nothing is requested")
    out += ["", "## The figures the opening drew: look at each one yourself", ""] + figures_in_words(figs)
    out += ["", "## The finding that would be signed", ""]
    if att:
        try:
            body = (study.d / att["data"]["file"]).read_text()
        except OSError:
            body = "(the attached finding could not be read)"
        out += [f"`{att['data']['file']}`, sha256 {att['data']['sha']}:", "", "```", *body.rstrip().splitlines(), "```"]
    else:
        out += ["No finding is attached."]
    said = study_overclaiming(study, FACTORY, ev)
    if said is not None:
        out += ["", "## Words the overclaiming check flags (a warning, never a block)", ""]
        out += [f"- {line}" for line in flags_in_words(said["flags"])] or ["None."]
    out += ["", "## The review", ""]
    out += [f"- {who}: {verdict}" for who, verdict in sorted(rep["reviews"].items())] or ["- no review agent that did none of the study has recorded a verdict on this finding"]
    for e in ev:
        if e["kind"] == "review.verdict" and att and e["seq"] > att["seq"]:
            with contextlib.suppress(OSError):
                out += ["", f"The verdict file of {e['actor']} (`{e['data']['file']}`):", "", "```", *(study.d / e["data"]["file"]).read_text().rstrip().splitlines(), "```"]
    now_ = ask_now(study, ev, lock, "lock")
    out += ["", "## The lock this rests on", "",
            f"Standing of the lock: **{standing_of(ev, lock, now_)}**, asked now.", "",
            ((f"A merge on `{lock['data']['merge']['branch']}` (merge {lock['data']['merge']['commit'][:12]}). "
              + ("The platform, asked now (" + str(now_.get("asked_now_at")) + ", " + via_words(now_) + "), confirmed the pull request and its approval by "
                 + ", ".join(p["login"] for p in (now_.get("told") or {}).get("approved_by") or []) + "."
                 if standing_of(ev, lock, now_) == VERIFIED else
                 "It was found with git, which shows nothing about people, and the platform, asked now, did not confirm who approved it"
                 + (f" ({last_checked(ev, lock)})" if last_checked(ev, lock) else "") + ". A signature on this study leaves it awaiting "
                 "verification, not signed, until the platform confirms both acts when asked."))
             if route_of(lock) == PULL_REQUEST
             else "A PRACTICE LOCK, typed at a command line. This study cannot close as a signed finding."), "",
            "## Problems and remarks from the log check", ""]
    out += [f"- problem: {p}" for p in rep["problems"]] + [f"- {r}" for r in rep["purity"] + rep["remarks"]] or ["None."]
    return out


def cmd_resolve(study: Study, a) -> None:
    """A note is never deleted: it is accepted, linked to where it went, or declined with a reason."""
    if a.disposition not in ("accepted", "linked", "declined"):
        raise Refused("the disposition is accepted, linked or declined")
    if not any(e["kind"] == "note.raised" and e["data"]["id"] == a.note for e in study.events()):
        raise Refused(f"{a.note} was never raised in this study")
    if a.disposition == "declined" and not a.comment:
        raise Refused("a declined note needs its reason (--comment)")
    if a.disposition != "declined" and not a.ref:
        raise Refused("an accepted or linked note needs where it went (--ref: a pull request, an issue, a concept path)")
    study.append(a.by, "note.resolved", {"id": a.note, "disposition": a.disposition, "ref": a.ref, "comment": a.comment})
    print(f"{a.note}: {a.disposition}")


EARLY_EXITS = ("answered-by-existing-knowledge", "outside-a-signed-domain", "dead-end", "withdrawn")
LATE_EXITS = {"finding-signed": "signed", "negative-result-signed": "signed", "system-trial-accepted": "signed",
              "not-signed": "declined", "system-trial-declined": "declined", "practice-ended": None,
              "awaiting-verification": "signed"}  # the steward signed and the people are not verified: the study ends, not as a signed finding
SIGNED_FINDINGS = ("finding-signed", "negative-result-signed")  # never the close of a study whose lock or signature was typed
TRIAL_EXITS = ("system-trial-accepted", "system-trial-declined")


def cmd_close(study: Study, a) -> None:
    ev = study.events()
    if a.outcome in EARLY_EXITS:
        if any(e["kind"] == "opening.started" for e in ev):
            raise Refused("the held-out data has been opened; this study ends in a result, not an early exit")
        if not a.cite:
            raise Refused("an early exit cites what resolved the question (--cite: the finding, domain or dead-end)")
    elif a.outcome in LATE_EXITS:
        sig = study.last("signature.recorded")
        if not sig or (LATE_EXITS[a.outcome] and sig["data"]["decision"] != LATE_EXITS[a.outcome]):
            raise Refused(f"`{a.outcome}` needs the steward's signature recorded" + (f" as {LATE_EXITS[a.outcome]}" if LATE_EXITS[a.outcome] else ""))
        try:
            trial = is_system_trial(study.plan())
        except Refused:
            trial = None
        if trial is not None and trial != (a.outcome in TRIAL_EXITS):
            raise Refused(f"`{a.outcome}` does not fit this study: a system trial closes as {' or '.join(TRIAL_EXITS)}, and "
                          "only a system trial does")
        if a.outcome in SIGNED_FINDINGS:  # a signed finding rests on two acts by people that were merged pull requests
            lock = study.last("lock.recorded")
            typed = [what for what, e in (("lock", lock), ("signature", sig)) if route_of(e) != PULL_REQUEST]
            if typed:
                raise Refused(f"`{a.outcome}` is refused: this study's {' and '.join(typed)} was typed at a command line (practice), "
                              "and a study closes as a signed finding only when its lock and its signature were pull requests merged "
                              "on the protected branch. A practice study closes as `practice-ended`")
            for what, e, folder in (("lock", lock, "lock-request"), ("signature", sig, "signature-request")):
                problems, _found = merge_problems(study, e["data"].get("merge") or {}, folder)
                if problems:
                    raise Refused(f"`{a.outcome}` is refused: the {what}'s merge does not check out: " + "; ".join(problems[:4]))
            asked = live_acts(study, ev, getattr(a, "factory", None))
            unverified = [what for what, e in (("lock", lock), ("signature", sig)) if standing_of(ev, e, live_for(asked, e)) != VERIFIED]
            if unverified:
                raise Refused(f"`{a.outcome}` is refused: this study's {' and '.join(unverified)} stands as `{MERGE_FOUND}`. A merge found "
                              "with git on one machine says nothing about people, so the study is awaiting verification, not signed. "
                              "`sf.py verify-acts` asks the platform; a study that cannot be verified closes as `awaiting-verification`")
        if a.outcome == "awaiting-verification":
            if not check_log(study, getattr(a, "anchor", None))["status"].startswith(AWAITING):
                raise Refused("`awaiting-verification` closes a study whose signature is recorded as signed and whose lock or signature is "
                              "not verified; this one's log check says: " + check_log(study, getattr(a, "anchor", None))["status"])
        if a.outcome == "practice-ended":
            if not any(route_of(e) == PRACTICE for e in ev if e["kind"] in ACTS_BY_PEOPLE):
                raise Refused("`practice-ended` closes a practice study (one whose lock or signature was typed at a command line); "
                              "this one's were merged pull requests")
        # a signed outcome, in practice too, is recorded only on a study that still checks out
        if LATE_EXITS[a.outcome] == "signed" or (a.outcome == "practice-ended" and sig["data"]["decision"] == "signed"):
            rep = check_log(study, getattr(a, "anchor", None))
            want = AWAITING if a.outcome == "awaiting-verification" else SIGNED if a.outcome in SIGNED_FINDINGS else PRACTICE_SIGNED
            if rep["status"] != want and not (a.outcome == "system-trial-accepted" and rep["status"] == SIGNED):
                raise Refused(f"`{a.outcome}` needs a study whose log check still says it is signed; this one says: "
                              f"{rep['status']}" + ("".join("; " + x for x in rep["problems"][:3])))
        if a.outcome == "system-trial-accepted":
            verdict = study.last("trial.verdict")
            live = last_live_opening(ev)
            if not verdict:
                raise Refused("`system-trial-accepted` needs the sealed answer revealed and its verdict in the study log: run "
                              "`system_trial.py verdict --study ... --by ...` after the steward has decided")
            if verdict["data"].get("verdict") != "right" or (live and verdict["data"].get("data_sha") != live["data"].get("data_sha")):
                raise Refused(f"the system trial's verdict is `{verdict['data'].get('verdict')}`, not `right`: a trial is accepted "
                              "only when the factory was right. Record the steward's decision as declined and close as "
                              "system-trial-declined; a new trial is a new study")
    else:
        raise Refused(f"the outcome is one of {EARLY_EXITS + tuple(LATE_EXITS)}")
    study.append(a.by, "study.closed", {"outcome": a.outcome, "cite": a.cite, "comment": a.comment})
    print(f"closed: {a.outcome}")


def stage_checks(study: Study) -> tuple:
    """What is true of this study, by name, and for what is not yet true,
    why. The procedure's stages say which of these finish them; nothing
    else decides where a study is."""
    ev = study.events()
    why = {}
    try:
        plan = checked_plan(study)
    except Refused as r:
        plan = None
        why["plan-complete"] = str(r)
    opened = bool(standing_openings(ev))
    psha, code = (study.plan_sha(), study.code_hashes(plan)) if plan else (None, None)

    def passed(name: str, kind: str, **match) -> bool:
        e = study.last(kind, **match)
        if not e:
            reason = "not run yet"
        elif e["data"]["exit"] != 0:
            reason = "its last run did not pass"
        elif e["data"]["plan_sha"] != psha:
            reason = "it passed on a different analysis plan than the one on disk now: run it again"
        elif not same_code(e["data"]["code"], code, tool_too=not opened):
            diff = code_difference(e["data"]["code"], code) or ["the study tool itself"]
            reason = ("it passed on code that is not what is checked out now (" + "; ".join(diff[:4])
                      + ("; and more" if len(diff) > 4 else "") + "): run it again")
        else:
            return True
        why.setdefault(name, []).append(f"{TEST_NAMES.get(match.get('test'), match.get('test') or 'rehearsal ' + str(match.get('id')))}: {reason}")
        return False

    lock = study.last("lock.recorded")
    live_last = last_live_opening(ev)
    voids = {(e["data"]["test"], e["data"]["n"]) for e in ev if e["kind"] == "opening.voided"}
    live = [e for e in ev if e["kind"] == "opening.finished" and (e["data"]["test"], e["data"].get("n")) not in voids]
    doers = involved(ev)
    raised = {e["data"]["id"] for e in ev if e["kind"] == "note.raised"}
    resolved = {e["data"]["id"] for e in ev if e["kind"] == "note.resolved"}
    att = attached_finding(ev)
    last_opening = standing_openings(ev)[-1]["seq"] if opened else None
    tests_pass = bool(plan) and all([passed("tests-pass", "test.run", test=t) for t in FREE_TESTS])
    rehearsals_pass = bool(plan) and all([passed("rehearsals-pass", "rehearsal.run", id=r["id"]) for r in plan.get("rehearsals") or []])
    truth = {
        "started": any(e["kind"] == "study.started" for e in ev),
        "plan-complete": plan is not None,
        "tests-pass": tests_pass,
        "rehearsals-pass": rehearsals_pass,
        "locked": bool(plan and lock and lock["data"]["plan_sha"] == psha
                       and same_code(lock["data"]["code"], code, tool_too=not opened)),
        "openings-complete": bool(plan and live) and all(any(c["data"]["test"] == t for c in live)
                                                         for t in HELD_OUT_TESTS if t in plan["tests"]),
        "finding-attached": att is not None,
        # a verdict counts only when it follows the finding it is about
        "reviewed": att is not None and any(e["kind"] == "review.verdict" and e["seq"] > att["seq"]
                                            and e["actor"].casefold() not in doers for e in ev),
        "steward-decided": last_opening is not None and any(e["kind"] == "signature.recorded" and e["seq"] > last_opening for e in ev),
        "notes-resolved": raised <= resolved,
        "closed": any(e["kind"] == "study.closed" for e in ev),
    }
    if live_last is not None and att is not None and not truth["reviewed"]:
        why["reviewed"] = "no review agent has recorded a verdict since the finding was attached"
    return truth, why


def stage_of(study: Study, factory: Path) -> dict:
    stamp = definition_stamp(Path(factory), study.last("lock.recorded"))
    stages = definition_of(Path(factory))["procedure"].get("stages")
    if not isinstance(stages, list) or not stages:
        raise Refused("the definition's factory.yaml has no procedure.stages")
    truth, why = stage_checks(study)
    closed = study.last("study.closed")
    done, here = [], None
    for st in stages:
        names = st.get("done_when") or []
        unknown = [n for n in names if n not in truth]
        if unknown or not names:
            raise Refused(f"stage {st.get('id')}: done_when names nothing this study tool can check ({unknown or 'empty'})")
        if all(truth[n] for n in names) and here is None:
            done.append(st["id"])
        elif here is None:
            needs = [n for n in names if not truth[n]]
            here = {"stage": st["id"], "who": st.get("done_by") or "people", "does": st.get("does"), "still_needs": needs}
            if any(n in why for n in needs):
                here["why"] = {n: why[n] for n in needs if n in why}
    if closed:
        here = {"stage": "closed", "outcome": closed["data"]["outcome"], "cite": closed["data"].get("cite")}
    live = live_acts(study, None, factory)
    return {"study": study.d.name, "definition": stamp, "models": models_report(study.events(), stamp), "acts": acts_report(study, live),
            "awaiting_verification": [act for act, st in standings(study.events(), live).items() if st == MERGE_FOUND],
            "done": done, **(here or {"stage": "complete"}), "fit": " ".join(fit_in_words(study.last("fit.noted"))[:2]),
            "open_notes": sorted({e["data"]["id"] for e in study.events() if e["kind"] == "note.raised"}
                                 - {e["data"]["id"] for e in study.events() if e["kind"] == "note.resolved"})}


def acts_report(study: Study, live: dict | None = None) -> dict:
    """How this study's two acts by people stand, for `status`, the scorecard and anyone reading either. Each has
    one of three standings: `practice` (typed at a command line), `merge found, people not verified` (git here
    shows a merge; nothing shows people) or `verified` (the platform, asked now, confirmed the pull request and who
    approved it). What an earlier verification said is shown as that, with its time, and decides nothing."""
    out = {}
    ev = study.events()
    live = live_acts(study, ev) if live is None else live
    for name, kind in (("lock", "lock.recorded"), ("signature", "signature.recorded")):
        e = study.last(kind)
        if not e:
            asked = study.last(f"{name}.requested")
            out[name] = "requested, not made: the request waits for a pull request to be approved and merged" if asked else "not made"
        elif route_of(e) == PULL_REQUEST:
            m = e["data"]["merge"]
            now_ = live_for(live, e)
            st, tries = standing_of(ev, e, now_), verifications_of(ev, e)
            out[name] = {"route": PULL_REQUEST, "standing": st, "merge_commit": m["commit"], "branch": m["branch"], "merge_method": m.get("method"),
                         "pull_request": m.get("url") or m.get("pull_request"),
                         "asked_now": ({"at": now_.get("asked_now_at"), "result": now_.get("result"), "how": via_words(now_),
                                        "problems": (now_.get("problems") or [])[:3],
                                        **({"BY A STAND-IN FOR THE PLATFORM": "a self-test's recorded answers, not the platform"}
                                           if now_.get("stand_in_for_the_platform") else {})} if now_ else "not asked")}
            if st == VERIFIED:
                told = now_.get("told") or {}
                out[name].update({"approved_by": [p["login"] for p in told.get("approved_by") or []],
                                  "author": (told.get("pull_request") or {}).get("author"), "merged_by": (told.get("pull_request") or {}).get("merged_by"),
                                  "pull_request": (told.get("pull_request") or {}).get("url") or out[name]["pull_request"],
                                  "verified": {"asked_now_at": now_.get("asked_now_at"), "platform_asked": now_.get("api"),
                                               "repository": now_.get("repository"), "rules_not_shown": told.get("not_shown") or [],
                                               "how": via_words(now_), "host": (now_.get("via") or {}).get("host"),
                                               "proxy": (now_.get("via") or {}).get("proxy"), "certificates": (now_.get("via") or {}).get("certificates"),
                                               **({"BY A STAND-IN FOR THE PLATFORM": "a self-test's recorded answers, not the platform"}
                                                  if now_.get("stand_in_for_the_platform") else {})},
                                  "note": "VERIFIED: the platform, asked now, said this commit is the merge of a pull request into the protected "
                                          "branch, approved on the request as merged by the accounts named here. Whether they are the right "
                                          "people is for whoever reads the names"})
            else:
                note = last_checked(ev, e)
                out[name].update({"names_handed_to_the_tool": {"approved": m["people"]["approved"], "author": m["people"]["author"]},
                                  "last_verification": ({"at": tries[-1]["at"], "result": tries[-1]["data"].get("result"),
                                                         "problems": (tries[-1]["data"].get("problems") or [])[:3]} if tries else "never tried"),
                                  **({"last_checked": note} if note else {}),
                                  "note": "MERGE FOUND, PEOPLE NOT VERIFIED: git here shows a merge of the request on a branch with the "
                                          "protected branch's name, which a clone can make by itself, and the platform, asked now, did not "
                                          "confirm it (no token, no network, or an answer that does not bear it out). The names are from a file "
                                          "handed to the tool and prove nothing. A study with such an act is not signed; `sf.py verify-acts` asks the platform"})
        else:
            out[name] = {"route": PRACTICE, "standing": PRACTICE, "typed_by": e["actor"],
                         "note": "PRACTICE: typed at a command line, with no approval the platform recorded. This study cannot close as a signed finding"}
    if any(isinstance(v, dict) and v["route"] == PRACTICE for v in out.values()):
        out["practice"] = True
    out["standings"] = ("each act has one of three standings: " + "; ".join(STANDINGS) + ". `verified` is the platform's answer asked "
                        "now; with no token or no network an act from a merge is at most `" + MERGE_FOUND + "`")
    return out


def cmd_status(study: Study, a) -> None:
    print(json.dumps(stage_of(study, Path(a.factory)), indent=1))


def cmd_fingerprint(study: Study, a) -> None:
    ev = study.events()
    if not ev:
        raise Refused("the study log is empty")
    print(f"{ev[-1]['seq']}:{ev[-1]['hash']}")


def record_sha(rec: dict) -> str:
    return hashlib.sha256(json.dumps(rec, sort_keys=True).encode()).hexdigest()


def change_log_problems(study: Study, ev: list, change_log: Path) -> list:
    """Each `change.recorded` event names its record in the change log by checksum; check them against the file."""
    try:
        records = [json.loads(ln) for ln in Path(change_log).read_text().splitlines() if ln.strip()]
    except (OSError, ValueError):
        return [f"the change log {change_log} is missing or has a line that is not JSON"]
    have = {record_sha(r) for r in records if isinstance(r, dict)}
    p = []
    for e in ev:
        if e["kind"] == "change.recorded" and e["data"].get("record_sha") not in have:
            p.append(f"the change log does not hold the record that event {e['seq']} recorded (the record was changed or removed)")
    mine = {e["seq"]: e for e in ev if e["kind"] == "change.recorded"}
    for r in records:
        ctx = r.get("context") if isinstance(r, dict) and isinstance(r.get("context"), dict) else {}
        if ctx.get("evidence_study") == study.d.name:
            e = mine.get(r.get("log_event"))
            if not e or e["data"].get("record_sha") != record_sha(r):
                p.append(f"the change log holds a record that says this study recorded it (event {r.get('log_event')}), "
                         "and this study log has no such event")
    return p


def check_log(study: Study, posted: list | None = None, change_log=None, live: dict | None = None, factory=None) -> dict:
    """The log check: the chain, the files the log names, the locked plan
    and code, the record of what has been opened, the outcome the locked
    rules give on the receipt, the fingerprints posted outside the
    workspace, and how the two acts stand on the platform's answer asked
    now (`live`, asked here when not given)."""
    problems, purity, remarks = [], [], []
    try:
        ev = study.events()
        problems += study._chain(ev)
        unnamed = [e["seq"] for e in ev if str(e["actor"]).startswith("agent:") and not e.get("model")]
        if unnamed:
            problems.append(f"{len(unnamed)} event(s) written by an agent name no model (the first is event {unnamed[0]}): every "
                            "event an agent writes records the model that wrote it")
    except Refused as r:
        ev, problems = [], [str(r)]
    asked = live_acts(study, ev, factory) if live is None else live
    locks = [e for e in ev if e["kind"] == "lock.recorded"]
    started = [e for e in ev if e["kind"] == "opening.started"]
    finished = [e for e in ev if e["kind"] == "opening.finished"]
    voids = {(e["data"]["test"], e["data"]["n"]) for e in ev if e["kind"] == "opening.voided"}
    live = [c for c in finished if (c["data"]["test"], c["data"].get("n")) not in voids]
    standing = [op for op in started if (op["data"]["test"], op["data"]["n"]) not in voids]
    unfinished = [op for op in standing if not any(c["data"]["test"] == op["data"]["test"] and c["data"].get("n") == op["data"]["n"]
                                                   for c in finished)]
    closed = next((e for e in reversed(ev) if e["kind"] == "study.closed"), None)
    plan = None
    if study.plan_path.is_file():
        try:
            plan = study.plan()
            bad = check_plan(plan, study)
            if bad:
                problems.append("the analysis plan on disk is not well formed: " + bad[0]
                                + (f" (and {len(bad) - 1} more; run check-plan)" if len(bad) > 1 else ""))
                plan = None
        except Refused as r:
            plan = None
            problems.append(str(r))
    elif locks:
        # once people have locked, a plan that is missing or unreadable is a problem: nothing is skipped for want of it
        problems.append("the study log holds a lock and the analysis plan (analysis-plan.yaml) is missing: restore the locked "
                        "plan, because nothing can be checked against the lock without it")
    for mark in posted or []:
        seq, _, h = str(mark).partition(":")
        if not seq.isdigit() or int(seq) >= len(ev) or ev[int(seq)]["hash"] != h:
            problems.append(f"the study log does not contain the posted fingerprint {str(mark)[:20]} (rewritten or cut short)")
    covered = {int(str(x).partition(":")[0]) for x in posted or [] if str(x).partition(":")[0].isdigit()}
    in_git, committed = study.committed_log()
    if committed is not None and not (study.log.read_text() if study.log.exists() else "").startswith(committed):
        problems.append("the study log is not a continuation of the committed study log (rewritten or cut short)")
    if not in_git:
        remarks.append("not in a git work tree: only posted fingerprints guard against a rewritten study log here")
    else:
        problems += log_history_problems(study)
    for e in ev:
        if e["kind"] == "act.verification":
            of = e["data"].get("of") or {}
            if not (isinstance(of.get("seq"), int) and of["seq"] < e["seq"] and ev[of["seq"]]["hash"] == of.get("hash")
                    and ev[of["seq"]]["kind"] in ACTS_BY_PEOPLE and e["data"].get("result") in (VERIFIED, REFUTED, NOT_CHECKED)):
                problems.append(f"the verification at event {e['seq']} names no lock or signature of this log")
    for e in ev:
        if e["kind"] in ("lock.recorded", "signature.recorded", "opening.voided"):
            if not is_act_by_people(e):
                problems.append(f"{e['kind']} at event {e['seq']} was not recorded by a person with evidence")
            elif e["data"].get("route") == PULL_REQUEST:
                bad, found = merge_problems(study, e["data"]["merge"], "lock-request" if e["kind"] == "lock.recorded" else "signature-request")
                if not bad and found["sha"] != e["data"]["merge"].get("manifest_sha"):
                    bad = ["the manifest in the merge commit is not the one the log recorded"]
                pinned = (found or {}).get("manifest", {}).get("log_head") if found else None
                if not bad and isinstance(pinned, dict) and str(pinned.get("seq")).isdigit() and (
                        int(pinned["seq"]) >= len(ev) or ev[int(pinned["seq"])]["hash"] != pinned.get("hash")):
                    bad = [f"the merged request pins event {pinned['seq']} of the study log with a checksum this log does not have there: "
                           "the log was rewritten before the act"]
                problems += [f"{e['kind']} at event {e['seq']}: {b}" for b in bad]
                now_ = live_for(asked, e)
                if standing_of(ev, e, now_) != VERIFIED:
                    tried, note = verifications_of(ev, e), last_checked(ev, e)
                    remarks.append(f"{e['kind']} at event {e['seq']} stands as `{MERGE_FOUND}`: git shows the merge and nothing about "
                                   "people" + (f"; asked now, the platform's answer was `{now_['result']}`"
                                               + ("".join("; " + p for p in (now_.get("problems") or [])[:2])) if now_ else "")
                                   + (f" ({note})" if note else "" if tried else " (never verified: run `sf.py verify-acts`)"))
            elif e["kind"] != "opening.voided":
                remarks.append(f"{e['kind']} at event {e['seq']} was typed at a command line by {e['actor']} (practice): this study "
                               "cannot close as a signed finding")
            if e["kind"] == "opening.voided":
                remarks.append(f"{e['data']['test']} opening {e['data']['n']} was voided by {e['actor']}: {e['data'].get('reason')}")
    start = next((e for e in ev if e["kind"] == "study.started"), None)
    if not locks:
        remarks.append("not locked: no lock yet")
        req = request_of(ev)
        if req and sha_file(study.d / req["file"]) != req["sha"]:
            remarks.append(f"the request ({req['file']}) changed since the study started; the lock binds whatever it says then")
    else:
        lock = locks[-1]
        if study.plan_path.is_file() and study.plan_sha() != lock["data"]["plan_sha"]:
            problems.append("the analysis plan on disk is not the locked plan")
        if plan:
            here = study.code_hashes(plan)
            diff = code_difference(lock["data"]["code"], here)
            tool_then, tool_now = lock["data"]["code"].get("(the study tool)"), here.get("(the study tool)")
            if diff:
                problems.append("the code on disk is not the locked code: " + "; ".join(diff[:6]) + ("; and more" if len(diff) > 6 else ""))
            elif tool_then != tool_now and not standing:
                problems.append(f"the code on disk is not the locked code: the study tool itself changed since the lock (locked "
                                f"sha256 {tool_then}, on disk sha256 {tool_now}); open with the locked tool, or lock again")
            elif tool_then != tool_now:
                remarks.append(f"the study tool on disk (sha256 {tool_now}) is not the one the lock recorded (sha256 {tool_then}); "
                               "the opening ran with the locked tool, and this check was made by the one on disk")
        req = lock["data"].get("request")
        if req and sha_file(study.d / req["file"]) != req["sha"]:
            problems.append(f"the request ({req['file']}) changed after the lock, or is missing: the lock binds the request with the plan")
        first_lock = locks[0]["seq"]
        for op in started:
            if op["seq"] < first_lock:
                problems.append("an opening started before any lock")
            l_before = [g for g in locks if g["seq"] < op["seq"]]
            if l_before and (op["data"]["plan_sha"] != l_before[-1]["data"]["plan_sha"]
                             or op["data"]["code"] != l_before[-1]["data"]["code"]):
                problems.append("an opening ran on a plan or code that was not the locked pair")
        if any(g["data"].get("after_opening") for g in locks) or (started and locks[-1]["seq"] > started[0]["seq"]):
            purity.append("the plan was locked again after an opening")
    if start and plan and " ".join(str(start["data"].get("question")).split()) != " ".join(str(plan["question"]).split()):
        remarks.append("the question the study was started with and the question in the plan are worded differently; "
                       "the plan's is the one that is locked")
    no_commit = 0
    for op in started:
        drawn = op["data"].get("random_draw") or {}
        if drawn:
            remarks.append(f"the {op['data']['test']} opening drew the random set aside ({', '.join(map(str, drawn.get('members') or []))}) from "
                           f"{drawn.get('from')}" + (f": {drawn.get('practice')}" if drawn.get("could_be_chosen") else ""))
        if op["data"].get("earlier_openings_of_this_window"):
            purity.append("this pair and window were already opened by "
                          + ", ".join(sorted({str(x.get("dir")) for x in op["data"]["earlier_openings_of_this_window"]})))
        if not op["data"].get("lock_committed"):
            l_before = [g for g in locks if g["seq"] < op["seq"]]
            if l_before and l_before[-1]["actor"] == HARNESS_PERSON:
                remarks.append(f"the lock was not in a commit when the {op['data']['test']} opening started; it was recorded by the "
                               "blind test harness, which works in throwaway directories (the one named exception)")
            else:
                no_commit += 1
                remarks.append(f"the lock was not in a commit when the {op['data']['test']} opening started (event {op['seq']}): "
                               "outside a git work tree nothing but a posted fingerprint shows that the lock came first")
    problems += record_problems(study, ev)
    for e in ev:
        if e["kind"] == "finding.attached" and sha_file(study.d / e["data"]["file"]) != e["data"]["sha"]:
            problems.append(f"the attached finding {e['data']['file']} changed after it was attached, or is missing")
    for t in HELD_OUT_TESTS:
        n = sum(1 for op in standing if op["data"]["test"] == t)
        if n > study.allowed(plan, t):
            problems.append(f"{t}: {n} openings against {study.allowed(plan, t)} allowed")
    pending = [t for t in HELD_OUT_TESTS if plan and t in plan["tests"] and not any(op["data"]["test"] == t for op in standing)]
    last_by_test = {c["data"]["test"]: c for c in live}
    locked_plan = bool(plan and locks and study.plan_sha() == locks[-1]["data"]["plan_sha"])
    for t, c in last_by_test.items():
        rel = c["data"].get("receipt") or (((plan or {}).get("tests") or {}).get(t) or {}).get("receipt")
        rpath = study.path(rel) if rel else None
        same_receipt = rpath is not None and sha_file(rpath) == c["data"]["receipt_sha"]
        if not same_receipt:
            problems.append(f"the {t} receipt on disk is not the one the opening wrote")
        dpath = study.path(c["data"]["data"])
        same_data = not c["data"].get("data_sha") or sha_file(dpath) == c["data"]["data_sha"]
        if not same_data:
            problems.append(f"the {t} data on disk is not what the opening read")
        for rel, was in (c["data"].get("wrote") or {}).items():  # the other files the plan said the opening writes
            if sha_file(study.path(rel)) != was:
                problems.append(f"`{rel}`, which the {t} opening wrote, changed after the opening or is missing")
        if locked_plan and same_receipt and same_data:
            again, _ = judge(plan, rpath, dpath, c["data"].get("exit"))
            if again != c["data"]["outcomes"]:  # the log is not taken at its word: the locked rules are applied again
                problems.append(f"the {t} receipt on disk gives {again} under the locked rules, and the study log says "
                                f"{c['data']['outcomes']}")
    if plan and early_data(study, plan, ev):
        problems.append("held-out data is present with no opening in the study log")
    for op in unfinished:
        remarks.append(f"the {op['data']['test']} opening (event {op['seq']}) was started and not finished: it is used up, "
                       "and it cannot be voided because nothing says what it read")
    for e in ev:
        if e["kind"] == "note.raised":
            fp = study.d / "notes" / f"{e['data']['id']}.json"
            if sha_file(fp) != e["data"]["sha"]:
                remarks.append(f"{e['data']['id']} was edited or removed after it was raised"
                               + (" (the study log keeps its words)" if e["data"].get("text") is not None else ""))
        if e["kind"] == "review.verdict" and sha_file(study.d / e["data"]["file"]) != e["data"]["sha"]:
            problems.append("a review verdict file was edited after it was recorded")
    if change_log:
        problems += change_log_problems(study, ev, Path(change_log))
    elif any(e["kind"] == "change.recorded" for e in ev):
        remarks.append("this study recorded changes to the definition; pass --change-log to check them against the change log")
    outcomes = {c["data"]["test"]: c["data"]["outcomes"] for c in live}
    failed = [t for t, o in outcomes.items() if "run-failed" in o.values()]
    failed += [op["data"]["test"] for op in unfinished if op["data"]["test"] not in failed]
    doers = involved(ev)
    att = attached_finding(ev)
    verdicts = {}  # each independent review agent's latest word on the finding in force
    if att:
        for e in ev:
            if e["kind"] == "review.verdict" and e["seq"] > att["seq"] and e["actor"].casefold() not in doers:
                verdicts[e["actor"]] = e["data"]["verdict"]
    sig = None
    if standing:
        sig = next((e for e in reversed(ev) if e["kind"] == "signature.recorded" and e["seq"] > standing[-1]["seq"]), None)
    ending = f"; closed as {closed['data']['outcome']}" if closed else ""
    if problems:
        status = INVALID
    elif not locks or not standing:
        status = f"closed before any opening ({closed['data']['outcome']})" if closed else "in progress"
    elif purity:
        status = EXPLORATORY
    elif sig and sig["data"]["decision"] == "signed":
        acts = (standing_of(ev, locks[-1], live_for(asked, locks[-1])), standing_of(ev, sig, live_for(asked, sig)))
        status = (PRACTICE_SIGNED if PRACTICE in acts else SIGNED if acts == (VERIFIED, VERIFIED) else AWAITING) + ending
    elif sig:
        status = DECLINED + ending
    elif failed:
        status = f"confirmatory study, held-out data opened without a result ({', '.join(failed)})"
    elif pending:
        status = f"confirmatory study, a planned opening remains ({', '.join(pending)})"
    elif not att:
        status = NO_FINDING
    elif not verdicts:
        status = NO_REVIEW
    elif "block" in verdicts.values():
        status = "confirmatory study, blocked by review"
    elif not ({locks[-1]["seq"]} | {c["seq"] for c in live}) <= covered:
        status = "confirmatory study, log fingerprints missing (pass --anchor for the lock and for each finished opening)"
    else:
        status = READY
    return {"study": study.d.name, "status": status, "problems": problems, "purity": purity,
            "remarks": remarks, "outcomes": outcomes, "reviews": verdicts,
            "finding": att["data"]["file"] if att else None,
            "acts": standings(ev, asked), "finding_first_line": finding_line(ev, status, asked) if att else None,
            "acts_asked_now": {k: {"result": v.get("result"), "how": via_words(v), "at": v.get("asked_now_at")} for k, v in asked.items() if v},
            "signature": sig["data"]["decision"] if sig else None,
            "closed": closed["data"]["outcome"] if closed else None,
            "openings_without_a_committed_lock": no_commit,
            "posted_fingerprints_checked": len(posted or []),
            "log_fingerprint": f"{ev[-1]['seq']}:{ev[-1]['hash']}" if ev else None, "events": len(ev)}


def cmd_check_log(study: Study, a) -> None:
    rep = check_log(study, a.anchor, getattr(a, "change_log", None))
    print(json.dumps(rep, indent=1))
    if rep["status"] == INVALID:
        raise Refused("the log check failed")


def cmd_scorecard(study: Study, a) -> None:
    ev = study.events()
    runs = [e for e in ev if e["kind"] == "test.run"]
    by_test = {}
    for e in runs:
        t = by_test.setdefault(e["data"]["test"], {"attempts": 0, "failures": 0})
        t["attempts"] += 1
        t["failures"] += e["data"]["exit"] != 0
    t0 = dt.datetime.fromisoformat(ev[0]["at"].rstrip("Z")) if ev else None
    t1 = dt.datetime.fromisoformat(ev[-1]["at"].rstrip("Z")) if ev else None
    try:
        planned = [t for t in HELD_OUT_TESTS if t in (study.plan().get("tests") or {})]
    except (Refused, AttributeError):
        planned = None  # no readable plan: the scorecard says so and does not guess
    rep = check_log(study, a.anchor)
    status = rep["status"]
    card = {"study": study.d.name, "status": status, "acts": acts_report(study),
            "definition": definition_stamp(Path(a.factory), study.last("lock.recorded")),
            "models": models_report(ev, definition_stamp(Path(a.factory), study.last("lock.recorded"))),
            "finished": status.startswith(("confirmatory study", "practice study")) or status == EXPLORATORY,
            "closed": rep["closed"],
            "elapsed_seconds": int((t1 - t0).total_seconds()) if ev else 0,
            "tests": by_test,
            "defects_caught_before_any_opening": sum(v["failures"] for v in by_test.values()),
            "openings_used": {t: len(openings_of(ev, t)[0]) - len(openings_of(ev, t)[1])
                              for t in HELD_OUT_TESTS if planned is None or t in planned or openings_of(ev, t)[0]},
            "openings_allowed": {t: study.allowed(None, t) for t in planned} if planned is not None else None,
            "notes_raised": sum(1 for e in ev if e["kind"] == "note.raised"),
            "acts_by_people": sum(1 for e in ev if e["actor"].startswith(("human:", "platform:"))),
            "acts_by_assistants": sum(1 for e in ev if e["actor"].startswith("agent:")),
            "checks": run_checks(study, Path(a.factory), a.anchor),
            "overclaiming": flags_in_words((study_overclaiming(study, Path(a.factory), ev) or {}).get("flags") or [])}
    (study.d / "scorecard.json").write_text(json.dumps(card, indent=1))
    print(json.dumps(card, indent=1))


def deterministic_scorers(factory: Path) -> list:
    """The definition's deterministic scorers, as (name, check), in the order of their names: every
    scorers/<name>/scorer.md whose front matter says `type: deterministic`. A judge is not evaluated here."""
    fd, out = definition_tool(), []
    for f in sorted((Path(factory) / "scorers").glob("*/scorer.md")):
        try:
            fm = fd.front_matter(f.read_text())[0]
        except (OSError, ValueError, yaml.YAMLError):
            raise Refused(f"the scorer {f.parent.name} has no front matter that parses")
        if fm.get("type") == "deterministic" and fm.get("applies_to", "study") == "study":
            out.append((f.parent.name, fm.get("check")))
    if not out:
        raise Refused(f"the definition at {factory} has no deterministic scorer (scorers/<name>/scorer.md)")
    return out


def run_checks(study: Study, factory: Path, posted: list | None = None) -> dict:
    """Evaluate the definition's deterministic scorers against one study. A check
    that cannot be judged yet says `pending`, never `pass`."""
    ev, rep = study.events(), check_log(study, posted)
    finished = [e for e in ev if e["kind"] == "opening.finished"]
    started = [e for e in ev if e["kind"] == "opening.started"]
    listed = set()
    lf = study.d / "curation-list.json"
    if lf.is_file():
        try:
            listed = {f["id"] for fl in json.loads(lf.read_text())["by_subject"].values() for f in fl}
        except (ValueError, KeyError, TypeError, AttributeError):
            listed = set()
    raised = {e["data"]["id"] for e in ev if e["kind"] == "note.raised"}
    opened = None if not finished else True
    kinds = {
        "log-checks-out": rep["status"] != INVALID,
        "not-exploratory": opened and rep["status"] != EXPLORATORY,
        "openings-within-allowed": opened and all(len(openings_of(ev, t)[0]) - len(openings_of(ev, t)[1]) <= study.allowed(None, t)
                                                  for t in HELD_OUT_TESTS),
        "no-failed-opening": opened and all("run-failed" not in c["data"]["outcomes"].values() for c in finished),
        "lock-committed-before-opening": (rep["openings_without_a_committed_lock"] == 0) if started else None,
        "review-recorded": opened and bool(rep["reviews"]),
        "acts-recorded-by-people": all(is_act_by_people(e) for e in ev if e["kind"] in ACTS_BY_PEOPLE) and (
            True if any(e["kind"] in ACTS_BY_PEOPLE for e in ev) else None),
        "notes-on-curation-list": (raised - {e["data"]["id"] for e in ev if e["kind"] == "note.resolved"}) <= listed,
        "overclaiming": {"pending": None, "pass": True, "warn": "warn"}[(study_overclaiming(study, factory, ev) or {"result": "pending"})["result"]],
    }
    out = {}
    for name, check in deterministic_scorers(factory):
        if check not in kinds:
            raise Refused(f"scorer {name}: the check `{check}` is not one this study tool evaluates")
        v = kinds[check]
        out[name] = "pending" if v is None else v if isinstance(v, str) else ("pass" if v else "fail")  # `warn` is a warning, never a failure
    return out


def not_a_change_log(log: Path) -> str | None:
    """Why an existing file cannot be the change log, or None. The change log holds change records and nothing else."""
    if not log.exists():
        return None
    try:
        lines = [ln for ln in log.read_text().splitlines() if ln.strip()]
    except OSError:
        return "it cannot be read"
    for ln in lines:
        try:
            rec = json.loads(ln)
        except ValueError:
            return "it has a line that is not JSON"
        if not isinstance(rec, dict) or not {"problem_class", "change", "predicted"} <= set(rec):
            if isinstance(rec, dict) and {"seq", "kind", "prev", "hash"} <= set(rec):
                return "it is a study log (by its content, whatever it is called)"
            return "it holds lines that are not change records"
    return None


def cmd_log_change(study: Study, a) -> None:
    """Append one record to the change log: what was changed in the
    definition, why, what it was predicted to do, and (later) what it did.
    The record is written first and the event that names it by checksum
    second, so the study log never points at a record that does not exist."""
    log = Path(a.log).resolve()
    if log.suffix != ".jsonl" or log.name == "study-log.jsonl":
        raise Refused("the change log is its own .jsonl file, never a study log")
    if log.name == "openings.jsonl":
        raise Refused("the change log is its own .jsonl file, never the record of what has been opened")
    why = not_a_change_log(log)
    if why:
        raise Refused(f"{log} cannot be the change log: {why}. The change log is its own file, such as factory/change-log.jsonl")
    study.check_actor(a.by)
    try:
        definition = definition_stamp(Path(a.factory))
    except Refused as r:
        raise Refused(f"{r}; a change record names the definition it was made under")
    with study.held() as f:
        ev = study.read_held(f)
        rec = {"at": now(), "by": a.by, "problem_class": a.problem, "change": a.change,
               "rationale": a.rationale, "predicted": a.predicted, "observed": a.observed,
               "context": {"model": a.model, "definition_sha": definition["sha256"], "definition_version": definition["version"],
                           "acts_sha256": definition_tool().acts_sha256(definition_of(Path(a.factory))),
                           "evidence_study": study.d.name, "log_fingerprint": ev[-1]["hash"] if ev else None},
               "log_event": len(ev)}
        try:
            with log.open("a") as out:
                out.write(json.dumps(rec, sort_keys=True) + "\n")
        except OSError as e:
            raise Refused(f"the change log could not be written at {log} ({e.strerror}); nothing was recorded")
        study._append(f, a.by, "change.recorded", {"problem_class": a.problem, "change": a.change,
                                                  "change_log": log.name, "record_sha": record_sha(rec)})
    print(f"change recorded under `{a.problem}`" + ("" if a.observed else " (the observed outcome is still to be recorded)"))


# ---- selftest: the happy path and the attacks ---------------------------
TOY = '''import hashlib, json, os, sys
from pathlib import Path
if "--figure" in sys.argv:  # a step that draws a picture for the people at the lock or the signature to look at
    at = sys.argv.index("--figure")
    Path(sys.argv[at + 1]).parent.mkdir(parents=True, exist_ok=True)
    Path(sys.argv[at + 1]).write_text("<svg xmlns='http://www.w3.org/2000/svg'><text>" + sys.argv[1] + "</text></svg>")
    del sys.argv[at:at + 2]
mode, out = sys.argv[1], sys.argv[2]
here = Path(__file__).resolve().parent
if mode == "known-answers":
    import yaml
    rule = yaml.safe_load((here / "analysis-plan.yaml").read_text())["rules"][0]
    tested = TESTED or {"supported_if": rule["supported_if"], "refuted_if": rule["refuted_if"]}
    json.dump({"rules": {"r": {"power_to_refute_when_false": POWER, "false_confirm_when_false": 0.0,
                               "false_confirm_at_edge_max": 0.04, "false_refute_at_edge_max": 0.04,
                               "coverage_when_true": 0.93, "tested_rule": tested}}}, open(out, "w"))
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
    json.dump({"gain": {"ci_low": 0.96, "ci_high": 1.04},
               "seen": sorted(k for k in os.environ if k.startswith(("PYTHON", "SF_"))),
               "names": sorted(os.environ), "token_sha": hashlib.sha256(token.encode()).hexdigest() if token else None,
               "data": {"sha256": hashlib.sha256(open(sys.argv[3], "rb").read()).hexdigest()} if len(sys.argv) > 3 else None},
              open(out, "w"))
elif mode == "scribble":  # writes a file its command names and the plan does not declare
    json.dump({"note": "left behind"}, open(sys.argv[3], "w"))
    json.dump({"gain": {"ci_low": 0.96, "ci_high": 1.04}}, open(out, "w"))
elif mode == "blind":  # a method that looks for the answer in what it was given
    text = open(sys.argv[3]).read()
    json.dump({"gain": {"ci_low": 0.99, "ci_high": 1.01}, "answer_seen": "put_in" in text or '"gain"' in text,
               "data": {"sha256": hashlib.sha256(text.encode()).hexdigest()}}, open(out, "w"))
elif mode == "decline":
    json.dump({"refused": "too few pairs", "data": {"sha256": hashlib.sha256(open(sys.argv[3], "rb").read()).hexdigest()}}, open(out, "w"))
else:
    src = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {"value": 1.0}
    read = {"sha256": hashlib.sha256(open(sys.argv[3], "rb").read()).hexdigest()} if len(sys.argv) > 3 and mode != "deaf" else None
    json.dump({"gain": {"ci_low": src["value"] - 0.04, "ci_high": src["value"] + 0.04}, "data": read}, open(out, "w"))
'''
PLAN = {
    "study": "STUDY-TEST", "question": "Is the gain within ten percent of one?",
    "quantity_estimated": "gain", "independence": "synthetic", "overturn": "an interval outside the band",
    "limitations": ["toy"], "openings_allowed": 1, "code": ["{study}/toy.py"],
    "data": {"working": "toy", "held_out": {"window": {"start": "2031-01-01", "end": "2031-12-31"},
                                            "withheld_values": ["value"], "path": "data/held-out.json"}},
    "tests": {"known-answers": {"command": ["{python}", "{study}/toy.py", "known-answers", "{study}/receipts/known-answers.json"],
                                "receipt": "receipts/known-answers.json"},
              "working-data": {"command": ["{python}", "{study}/toy.py", "working-data", "{study}/receipts/working-data.json"],
                               "receipt": "receipts/working-data.json"},
              "held-out": {"fetch": ["{python}", "{study}/toy.py", "fetch", "{study}/data/held-out.json"],
                           "command": ["{python}", "{study}/toy.py", "held-out", "{study}/receipts/held-out.json",
                                       "{study}/data/held-out.json"],
                           "receipt": "receipts/held-out.json"}},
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


class A:  # a tiny argparse stand-in for the selftest
    def __init__(self, **k):
        self.__dict__.update(k)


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
    cmd_test(study, A(what="known-answers", by="agent:b"))
    cmd_test(study, A(what="working-data", by="agent:b"))
    return study


def _to_lock(study: Study, by: str = "human:tester") -> None:
    cmd_test(study, A(what="known-answers", by="agent:analysis"))
    cmd_test(study, A(what="working-data", by="agent:analysis"))
    cmd_lock(study, A(by=by, evidence=URL))


def _posted(study: Study) -> list:
    """What a steward would have posted on the tracking issue: the log fingerprint at the lock and after each opening."""
    return [f"{e['seq']}:{e['hash']}" for e in study.events() if e["kind"] in ("lock.recorded", "opening.finished")]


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


def _selftest_figures(tmp: Path, check) -> None:
    """Figures at the lock and at the signature: the exploration's, brought by its hand-over and bound at the start, and the
    ones the plan's steps declare, each shown as a picture with its caption and bound by checksum in the request."""
    ho = tmp / "EXPLORATION-F" / "hand-over"
    (ho / "figures").mkdir(parents=True)
    (ho / "figures" / "LOOK-002-residual.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'><text>residual</text></svg>")
    (ho / "figures" / "LOOK-003-gain_nb-LOOK-003.html").write_text("<!DOCTYPE html><html><body>a notebook page</body></html>\n")
    (ho / "request.md").write_text("# Request\n\nIs the gain within ten percent of one?\n\n**How it was found.** Two looks.\n\n"
                                   "**The review of the lead.** holes-found.\n\n**The so what.** worth-confirming, by human:throwaway-placeholder, "
                                   "on lead version 1; standing: practice.\n")
    (ho / "hand-over.json").write_text("{}\n")
    listing = {"figures": [{"file": "figures/LOOK-002-residual.svg", "sha256": sha_file(ho / "figures" / "LOOK-002-residual.svg"),
                            "look": "LOOK-002", "caption": "what is left of A after its line on B, coloured by flag"},
                           {"file": "figures/LOOK-003-gain_nb-LOOK-003.html", "sha256": sha_file(ho / "figures" / "LOOK-003-gain_nb-LOOK-003.html"),
                            "look": "LOOK-003", "caption": "the gain, in a notebook"}]}
    (ho / "figures.json").write_text(json.dumps(listing))
    plan = copy_of(PLAN)
    plan["tests"]["known-answers"]["command"] += ["--figure", "{study}/figures/known-answers.svg"]
    plan["tests"]["known-answers"]["figures"] = [{"file": "figures/known-answers.svg", "shows": "how often each rule was right, case by case"}]
    plan["tests"]["held-out"]["command"] += ["--figure", "{study}/figures/held-out.svg"]
    plan["tests"]["held-out"]["figures"] = [{"file": "figures/held-out.svg", "shows": "the fresh data against the line the plan locked"}]
    (ho / "figures" / "LOOK-002-residual.svg").write_text("<svg>changed</svg>")
    check("a study is not started from a hand-over whose figure is not the picture the exploration kept",
          "checksum differs" in _refusal(cmd_start, Study(tmp / "studies" / "F0"), A(id="F0", question=PLAN["question"], by="agent:coordinating", request=str(ho / "request.md"))))
    (ho / "figures" / "LOOK-002-residual.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'><text>residual</text></svg>")
    study = _fresh(tmp / "studies", "F1", plan=plan, start=A(id="STUDY-TEST", question=PLAN["question"], by="agent:coordinating", request=str(ho / "request.md")))
    check("a study started from a hand-over keeps the exploration's figures, bound by checksum at the start",
          (study.d / "exploration-figures" / "LOOK-002-residual.svg").is_file()
          and study.events()[0]["data"]["exploration_figures"][0]["file"] == "exploration-figures/LOOK-002-residual.svg")
    check("a plan's figure that is not a picture is refused by the plan check",
          any("not a picture" in q for q in check_plan({**copy_of(plan), "tests": {**plan["tests"], "known-answers": {
              **plan["tests"]["known-answers"], "figures": [{"file": "figures/k.txt", "shows": "how often each rule was right"}]}}}, study)))
    undrawn = copy_of(plan)
    undrawn["tests"]["working-data"]["figures"] = [{"file": "figures/never.svg", "shows": "a picture nobody draws"}]
    lazy = _fresh(tmp / "studies", "F2", plan=undrawn)
    check("a test that does not draw a figure its plan declares fails", "did not draw" in _refusal(cmd_test, lazy, A(what="working-data", by="agent:analysis")))
    cmd_test(study, A(what="known-answers", by="agent:analysis"))
    cmd_test(study, A(what="working-data", by="agent:analysis"))
    check("a test that draws its declared figure records it by checksum", study.last("test.run", test="known-answers")["data"]["figures"][0]["sha256"]
          == sha_file(study.d / "figures" / "known-answers.svg"))
    cmd_request_lock(study, A(by="agent:coordinating"))
    text = (study.d / "lock-request" / "EVIDENCE.md").read_text()
    manifest = json.loads((study.d / "lock-request" / "manifest.json").read_text())
    check("the lock request shows every figure as a picture with its caption, the exploration's and the tests', and asks the person to look",
          "## The figures: look at each one yourself" in text and "![what is left of A after its line on B, coloured by flag](../exploration-figures/LOOK-002-residual.svg)" in text
          and "](../figures/known-answers.svg)" in text and "drawn by the exploration's LOOK-002" in text and "Look at each figure yourself" in text)
    check("the lock request shows the person's so what that came with the hand-over",
          "A person's so what on the lead (is it worth confirming?): worth-confirming, by human:throwaway-placeholder" in text)
    check("the lock request links an exported notebook page as an interactive figure, with its caption and checksum",
          "[Open the notebook page: the gain, in a notebook](../exploration-figures/LOOK-003-gain_nb-LOOK-003.html)" in text
          and "an interactive notebook page exported by the exploration's LOOK-003" in text)
    check("the manifest binds the figures, so a picture changed after the request shows on the pull request's check",
          set(manifest["figures"]) == {"exploration-figures/LOOK-002-residual.svg", "exploration-figures/LOOK-003-gain_nb-LOOK-003.html",
                                       "figures/known-answers.svg"} and not request_problems(study, "lock", FACTORY))
    (study.d / "figures" / "known-answers.svg").write_text("<svg>another picture</svg>")
    check("a figure changed after the request is a difference the check names, and the lock is refused until the step runs again",
          any("figures" in q for q in request_problems(study, "lock", FACTORY)) and "not the picture that was kept" in _refusal(cmd_lock, study, A(by="human:throwaway-placeholder", evidence=URL)))
    cmd_test(study, A(what="known-answers", by="agent:analysis"))
    cmd_lock(study, A(by="human:throwaway-placeholder", evidence=URL))
    cmd_open_held_out(study, A(test="held-out", by="agent:coordinating"))
    check("the opening records the figure its test declares", study.last("opening.finished")["data"]["figures"][0]["file"] == "figures/held-out.svg")
    (tmp / "f-finding.md").write_text(PRACTICE_WORDS + "\n\na finding drafted from receipts\n")
    cmd_attach(study, A(by="agent:analysis", file=str(tmp / "f-finding.md")))
    (tmp / "f-v.md").write_text("APPROVE")
    cmd_review(study, A(by="agent:review", verdict="approve", file=str(tmp / "f-v.md")))
    cmd_request_signature(study, A(by="agent:coordinating", decision="signed", anchor=_posted(study), evidence=None, comment=None))
    attached = (study.d / study.last("finding.attached")["data"]["file"]).read_text()
    check("the finding carries who did each step, from the log, with the agents' declared models and what the log cannot show",
          "## Who did what, from the logs" in attached and "agent:analysis (an AI agent, the analysis role, model selftest-model as declared)" in attached
          and "human:throwaway-placeholder (a person, by the name typed)" in attached and "What the logs cannot show" in attached
          and sha_file(study.d / study.last("finding.attached")["data"]["file"]) == study.last("finding.attached")["data"]["sha"])
    cmd_contribution(study, A(factory=str(FACTORY)))
    table = (study.d / "contribution.md").read_text()
    check("the contribution statement of a study is a paragraph and a table by kind of work, with counts",
          table.startswith("# Who did what: F1") and "| the lock | human:throwaway-placeholder (a person, by the name typed) | 1 |" in table
          and "| writing the finding | agent:analysis (an AI agent, the analysis role, model selftest-model as declared) | 1 |" in table
          and "Contributions, from the logs." in table and "The request names nobody as having asked" in table)
    sig = (study.d / "signature-request" / "EVIDENCE.md").read_text()
    check("the signature request shows the opening's figure with its caption and binds it",
          "## The figures the opening drew: look at each one yourself" in sig and "](../figures/held-out.svg)" in sig
          and "figures/held-out.svg" in json.loads((study.d / "signature-request" / "manifest.json").read_text())["figures"])


def _selftest_overclaiming(tmp: Path, check) -> None:
    """The overclaiming check: the factory's own list of phrases, each flag with its phrase and line, a warning and never a refusal."""
    import io
    name, listing = overclaiming_listing(FACTORY, "study")
    text = ("The fit shows good agreement and is clearly right.\nThis is definitive and proves the idea, a remarkable breakthrough.\n"
            "It saves years of work.\nThe change is significant.\nThe change is significant (sign test, p < 0.01).\n"
            "The opening confirms the idea.\nThe gain is 1.02811 ± 0.012, or 1.028 ± 0.012.\nFrom the receipt: 1.02811, and 1.028.\n"
            "## Who did what, from the logs\nclearly not the author's words\n")
    receipt = {"gain": {"estimate": 1.02811, "ci_low": 1.016, "ci_high": 1.040}}
    flags = overclaiming_flags(text, listing, False, "finding.md", (receipt,))
    said = {(f["line"], f["phrase"].lower()) for f in flags}
    check("the overclaiming check flags each phrase of the factory's list with its line: good agreement, clearly, definitive, proves, "
          "remarkable, breakthrough, a dramatic timescale, significant with no test, and confirms when the rules did not support it",
          name == "overclaiming-in-findings" and {(1, "good agreement"), (1, "clearly"), (2, "definitive"), (2, "proves"), (2, "remarkable"),
                                                    (2, "breakthrough"), (3, "years of work"), (4, "significant"), (6, "confirms")} <= said
          and (5, "significant") not in said and all(f["why"] for f in flags))
    check("it flags a number stated more finely than the uncertainty beside it, on the line or in the receipt, and not one stated as finely as it allows",
          (7, "1.02811 ± 0.012") in said and (8, "1.02811") in said and not any(p == "1.028 ± 0.012" or p == "1.028" for _, p in said))
    check("it reads the author's words and not the section the tool adds", not any(n >= 9 for n, _ in said))
    fixed = {(f["line"], f["phrase"].lower()) for f in overclaiming_flags(
        "Gains are given to three significant figures.\nSignificant wave height is not a claim.\nThe rise is significant, to four significant digits.\n",
        listing, False, "lead.md")}
    check("`significant figures` and like fixed expressions are not flagged, and a claim of significance beside one still is (found by the first real run)",
          fixed == {(3, "significant")})
    check("`confirms` is not flagged where the locked rules gave `supported`",
          (6, "confirms") not in {(f["line"], f["phrase"].lower()) for f in overclaiming_flags(text, listing, True, "finding.md")})
    edited = tmp / "factory-edited"
    shutil.copytree(FACTORY, edited, ignore=shutil.ignore_patterns("__pycache__"))
    lf = edited / "scorers" / "overclaiming-in-leads" / "phrases.yaml"
    lf.write_text(lf.read_text().replace("phrases:\n", 'phrases:\n  - {pattern: "game.chang(er|ing)", why: "a factory\'s own addition"}\n', 1))
    check("the list is a file the factory edits: a phrase added there is flagged",
          any(f["phrase"].lower() == "game-changing" for f in overclaiming_flags("A game-changing result.", overclaiming_listing(edited, "study")[1], False, "x")))
    study = _fresh(tmp, "over-1")
    _to_lock(study, by="human:throwaway-placeholder")
    cmd_open_held_out(study, A(test="held-out", by="agent:coordinating"))
    (tmp / "over-finding.md").write_text(PRACTICE_WORDS + "\n\nThe gain clearly sits inside the band, a remarkable result.\n")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        cmd_attach(study, A(by="agent:analysis", file=str(tmp / "over-finding.md")))
    check("attaching a finding with such words warns, names the phrase and the line, and attaches it all the same",
          "overclaiming check (a warning, not a refusal)" in out.getvalue() and "line 3: `clearly`" in out.getvalue() and attached_finding(study.events()))
    (tmp / "over-v.md").write_text("APPROVE: excellent work\n")
    cmd_review(study, A(by="agent:review", verdict="approve", file=str(tmp / "over-v.md")))
    card = run_checks(study, FACTORY, _posted(study))
    check("the scorecard shows the check as `warn`, never as a failure, and covers the review too",
          card["overclaiming-in-findings"] == "warn" and "overclaiming-in-leads" not in card
          and any(f["phrase"].lower() == "excellent" for f in study_overclaiming(study, FACTORY)["flags"]))
    cmd_request_signature(study, A(by="agent:coordinating", decision="signed", anchor=_posted(study), evidence=None, comment=None))
    check("the signature request lists the words the check flags, for the steward",
          "## Words the overclaiming check flags (a warning, never a block)" in (study.d / "signature-request" / "EVIDENCE.md").read_text()
          and "`remarkable`" in (study.d / "signature-request" / "EVIDENCE.md").read_text())


def _selftest_fit(tmp: Path, check) -> None:
    """The fit note at intake: complete or refused, shown in status and on the lock request, refused once work has started, and
    never a reason to stop: a study with none still reaches its lock."""
    good = {"answer_is": "checkable", "data_at_hand": "yes", "mostly": "computation",
            "person_must_supply": "the difference that matters and what has been looked at",
            "verdict": "fit-with-a-person-steering", "why": "the gain is a number a rule can test, and the screen needs someone who knows the flags",
            "taste_needed": "someone who knows what a degraded flag means at low stage"}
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
          study.last("fit.noted")["data"]["verdict"] == "fit-with-a-person-steering" and "fit-with-a-person-steering" in stage_of(study, FACTORY)["fit"]
          and "blocks nothing" in study.last("fit.noted")["data"]["is"])
    _to_lock(study, by="human:throwaway-placeholder")
    study2 = _fresh(tmp, "fit-2")
    cmd_test(study2, A(what="known-answers", by="agent:analysis"))
    check("a fit note once work has started is refused, and the work goes on without one",
          "work has started" in _refusal(cmd_fit, study2, A(by="agent:coordinating", file=str(f))))
    cmd_test(study2, A(what="working-data", by="agent:analysis"))
    cmd_request_lock(study, A(by="agent:coordinating"))
    cmd_request_lock(study2, A(by="agent:coordinating"))
    check("the lock request shows the fit note, and a study with none still reaches its lock request, which says none was written",
          "## How well the question suits agents (the fit note from intake)" in (study.d / "lock-request" / "EVIDENCE.md").read_text()
          and "someone who knows what a degraded flag means" in (study.d / "lock-request" / "EVIDENCE.md").read_text()
          and "No fit note was written at intake" in (study2.d / "lock-request" / "EVIDENCE.md").read_text())


def copy_of(obj):
    return json.loads(json.dumps(obj))


def _selftest_fresh_data(tmp: Path, check) -> None:
    """A plan that names the agent's proposal of the fresh data: checked at the lock, and shown in words to the people
    who approve it. The proposal itself is tested by tools/fresh_data.py's own self-test."""
    global PLATFORM_CALL
    fd = fresh_tool()
    studies, proposals = tmp / "studies", tmp / "proposals"
    meta = tmp / "metadata.json"
    meta.write_text(json.dumps({"subject": {"record": "toy"}, "items": [
        {"id": f"S{i:02d}-{y}", "site": f"S{i:02d}", "start": f"{y}-01-01", "end": f"{y}-12-31", "count": 30}
        for i in range(1, 11) for y in (2030, 2031)]}))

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
            plan["data"]["held_out"]["fresh_data"] = os.path.relpath(proposal, studies / name)
        study = _fresh(studies, name, plan=plan)
        cmd_test(study, A(what="known-answers", by="agent:analysis"))
        cmd_test(study, A(what="working-data", by="agent:analysis"))
        return study

    def section(study: Study) -> str:
        text = (study.d / "lock-request" / "EVIDENCE.md").read_text()
        return text.split("## The fresh data that will check the idea, and why it was chosen", 1)[-1].split("## The known-answer tests", 1)[0]

    later = propose("later", kind="later-period", from_="2031-01-01")
    f1 = study_with("F1", later)
    cmd_request_lock(f1, A(by="agent:coordinating"))
    words, manifest = section(f1), json.loads((f1.d / "lock-request" / "manifest.json").read_text())
    check("a plan that names the agent's proposal of the fresh data shows it at the lock in words: the kind, exactly what, why it "
          "suits the question, what would make it unfair with the tool's caution, the size of the test and what is not computed, who "
          "proposed it from which metadata, and where it stands on the record; the manifest binds the proposal by checksum",
          all(w in words for w in ("A later period.", "**Exactly what.** the year 2031 at every site", "**Why it suits the question.**",
                                   "a new sensor in 2031 would make it unfair", "The tool adds, for this kind:", "Fresh: 10 items, 300 observations",
                                   "Not computed here:", "Proposed by agent:analysis", "on the record beside the studies, byte for byte"))
          and manifest["fresh_data"]["sha256"] == sha_file(later) and manifest["fresh_data"]["seed_sha256"] is None)
    check("the held-out block is shown in words, not as a line of JSON",
          "- The period: 2031-01-01 to 2031-12-31." in words and '{"' not in words and "What nobody reads before the opening: value." in words)
    f2 = study_with("F2", later, window={"start": "2030-06-01", "end": "2031-12-31"})
    check("a plan whose held-out window reaches outside the later period the proposal names is refused at the lock",
          "not inside the later period the proposal names" in _refusal(cmd_request_lock, f2, A(by="agent:coordinating")))
    rnd = propose("random", kind="random", fraction=0.3)
    f3 = study_with("F3", rnd)
    cmd_request_lock(f3, A(by="agent:coordinating"))
    words = section(f3)
    manifest = json.loads((f3.d / "lock-request" / "manifest.json").read_text())
    check("A4-06: a random set aside is shown at the lock as to be drawn at the opening, from the merge commit GitHub creates for this "
          "request, with no seed and no members: nobody can choose them", "Nobody can choose the members" in words
          and "to be drawn at the lock" in words and "Nobody chose the members" not in words and manifest["fresh_data"]["seed_sha256"] is None
          and "seed, revealed" not in words)
    early = proposals / "drawn-early.yaml"
    early.write_text(yaml.safe_dump({**fd.load(rnd), "members": ["S01", "S02", "S03"]}))
    fd.seed_path(early).write_text(secrets_hex() + "\n")
    f6 = study_with("F6", early)
    check("A4-06: a random set aside drawn when it was proposed (members listed and a seed beside it, as the tool once wrote one, or "
          "as the fourth attack chose one) is refused at the lock", "drawn when its proposal was written" in _refusal(cmd_request_lock, f6, A(by="agent:coordinating")))
    cmd_lock(f3, A(by="human:throwaway-placeholder", evidence=URL, local_practice=True))
    (f3.d / MEMBERS_FILE).write_text(json.dumps({"members": ["S01", "S02", "S03"]}))
    presented = _refusal(cmd_open_held_out, f3, A(test="held-out", by="agent:coordinating", local_practice=True))
    (f3.d / MEMBERS_FILE).unlink()
    check("A4-06: a file of members put in the study before the opening is refused, and nothing is opened or used up",
          "is already in the study" in presented and not f3.last("opening.started"))
    cmd_open_held_out(f3, A(test="held-out", by="agent:coordinating", local_practice=True))
    drawn = f3.last("opening.started")["data"].get("random_draw") or {}
    again = fd.draw_at_the_lock(fd.load(rnd), f3.last("lock.recorded")["hash"], sha_file(rnd))
    check("in practice the opening draws the members once, from the practice lock's own log entry, writes them for the fetch, and marks "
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
        g("checkout", "-q", "-b", "lock/RR")
        rp = repo / "studies" / "random.yaml"
        fd.cmd_propose(fd.A(metadata=str(meta), what="three sites drawn at the lock", why="many similar sites", unfair="neighbouring sites share weather",
                            studies=str(repo / "studies"), out=str(rp), kind="random", fraction=0.3))
        plan = json.loads(json.dumps(PLAN))
        plan["data"]["held_out"]["fresh_data"] = "../random.yaml"
        rr = _fresh(repo / "studies", "RR", plan=plan, start=A(id="STUDY-TEST", question=PLAN["question"], by="agent:coordinating"))
        cmd_test(rr, A(what="known-answers", by="agent:analysis"))
        cmd_test(rr, A(what="working-data", by="agent:analysis"))
        cmd_request_lock(rr, A(by="agent:coordinating"))
        g("add", "-A"), g("commit", "-q", "-m", "lock request")
        head = sha()
        g("checkout", "-q", "main")
        g("merge", "-q", "--no-ff", "-m", "Merge the lock request", "lock/RR")
        merge = sha()
        rec = tmp / "random-record.json"
        rec.write_text(json.dumps({"platform": "github", "pull_request": 7, "url": "https://github.example/o/r/pull/7", "author": "octo-author",
                                   "merged": True, "merge_commit": merge, "base": "main", "merged_by": "octo-steward",
                                   "approved": [{"login": "octo-steward", "commit_id": head}]}))
        route = Study.default_route
        Study.default_route = None
        try:
            cmd_lock(rr, A(by="platform:github", record_merge=merge, platform_record=str(rec), evidence=None))
            g("add", "-A"), g("commit", "-q", "-m", "Record the act merged in " + merge)
            unconfirmed = _refusal(cmd_open_held_out, rr, A(test="held-out", by="agent:coordinating"))
            check("A4-06: on a lock the platform does not confirm, nothing is drawn: the opening is refused and no members are written",
                  "opened only on a verified lock" in unconfirmed and not (rr.d / MEMBERS_FILE).exists() and not rr.last("opening.started"))
            PLATFORM_CALL = _stand_in_platform(rr, "lock", merge, head)
            cmd_open_held_out(rr, A(test="held-out", by="agent:coordinating"))
        finally:
            PLATFORM_CALL = _dead_platform
            Study.default_route = route
        drawn = rr.last("opening.started")["data"].get("random_draw") or {}
        check("A4-06: on a lock the platform confirms when the opening asks, the members are drawn once, from the merge commit GitHub created "
              "for the lock request and the proposal, which nobody knew before the merge; the opening records the commit and the members, "
              "and anybody can draw them again (`fresh_data.py reveal --merge-commit`)",
              drawn.get("merge_commit") == merge and drawn.get("could_be_chosen") is False
              and drawn.get("members") == fd.draw_at_the_lock(fd.load(rp), merge, sha_file(rp))["members"]
              and rr.last("opening.finished") is not None)
    edited = proposals / "edited.yaml"
    edited.write_text(later.read_text().replace("the year 2031 at every site", "the year 2031 at the sites I like"))
    f4 = study_with("F4", edited)
    check("a proposal edited by hand after the tool wrote it is refused at the lock: it is not on the record beside the studies",
          "not on the record beside the studies" in _refusal(cmd_request_lock, f4, A(by="agent:coordinating")))
    f5 = study_with("F5", None)
    cmd_request_lock(f5, A(by="agent:coordinating"))
    check("a plan that names no proposal says so at the lock, plainly: nothing records who chose the fresh data or why",
          "names no proposal of the fresh data" in section(f5) and "Ask before you approve" in section(f5))


def _selftest_release(tmp: Path, check) -> None:
    """A release carried from the start to the opening, on the shape of the first real run: one long monthly series from
    1850 to a cut-off at the end of July 2026, and the provider's next months appended to the same file later. Every
    number is made up."""
    global TODAY
    import time
    fd, person = fresh_tool(), "human:throwaway-placeholder"
    studies, source = tmp / "studies", tmp / "source"
    source.mkdir(parents=True)
    upto = [f"{y}-{m:02d}" for y in range(1850, 2027) for m in range(1, 13) if f"{y}-{m:02d}" <= "2026-07"]
    as_stood = "Source,Year,Mean\n" + "".join(f"A,{mo},{(i % 23) / 10 - 1.1:.4f}\n" for i, mo in enumerate(upto))
    csv = source / "monthly.csv"
    csv.write_text(as_stood)
    appended = as_stood + "A,2026-08,0.9100\nA,2026-09,0.9200\nA,2026-10,0.9300\n"  # the provider's update, in place
    meta = tmp / "metadata.yaml"
    fd.cmd_describe(fd.A(csv=str(csv), date_column="Year", series_column="Source", period="year", subject="record=toy-monthly",
                         what="a made-up monthly series", release="next-update", cadence="monthly", out=str(meta)))

    def propose(name: str, **k) -> Path:
        out = tmp / "proposals" / f"{name}.yaml"
        fd.cmd_propose(fd.A(metadata=str(meta), what="the next monthly updates", why="they come after every month explored",
                            unfair="a reprocessing of the old months would make it unfair", studies=str(studies), out=str(out), **k))
        return out

    prop = propose("next-update", kind="next-release", release="next-update", periods=3)

    def start(name: str, **k) -> Study:
        study = Study(studies / name)
        cmd_start(study, A(id=name, question=PLAN["question"], by="agent:coordinating", **k))
        return study

    def planned(study: Study, window=None, rows=None) -> Study:
        plan = json.loads(json.dumps(PLAN))
        plan["data"]["held_out"].update(window=window or {"start": "2026-08-01", "end": "2026-10-31"}, pair={"record": "toy-monthly", "case": study.d.name},
                                        fresh_data=os.path.relpath(prop, study.d))
        plan["tests"]["held-out"]["fetch"] = ["{python}", "{study}/toy.py", "fetch-release", "{study}/data/held-out.json"]
        (study.d / "toy.py").write_text(TOY.replace("POWER", "0.9").replace("TESTED", "None"))
        (study.d / "release-rows.json").write_text(json.dumps([{"time": mo, "Mean": 0.5} for mo in rows or ("2026-08", "2026-09", "2026-10")]))
        study.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
        cmd_test(study, A(what="known-answers", by="agent:analysis"))
        cmd_test(study, A(what="working-data", by="agent:analysis"))
        return study

    def locked(name: str, rows=None) -> Study:
        study = planned(start(name, fresh_data=str(prop), working_data=[str(csv)]), rows=rows)
        cmd_lock(study, A(by=person, evidence=URL))
        return study

    def opening(study: Study) -> str:
        return _refusal(cmd_open_held_out, study, A(test="held-out", by="agent:coordinating", local_practice=True))

    TODAY = "2026-11-27"
    try:
        r1 = start("R1", fresh_data=str(prop), working_data=[str(csv)])
        got = r1.events()[0]["data"].get("release") or {}
        check("a study started with a proposal of the next release binds its cut-off from the proposal and the working file by "
              "checksum, at the start", got.get("cut_off") == "2026-07-31" and got.get("cadence") == "monthly"
              and [w["sha256"] for w in got.get("working") or []] == [sha_file(csv)])
        (tmp / "other").mkdir()
        (tmp / "other" / "monthly.csv").write_text(as_stood.replace("A,1850-01,", "A,1850-01,9"))
        check("a start whose working file is not the file the metadata described is refused",
              "not the file the metadata describes" in _refusal(lambda: start("R0", fresh_data=str(prop), working_data=[str(tmp / "other" / "monthly.csv")])))
        check("a start with a proposal of the next release and no working data is refused",
              "--working-data" in _refusal(lambda: start("R0", fresh_data=str(prop))))
        check("a start with a proposal of another kind of fresh data is refused: only a release is bound at the start",
              "names a proposal of the next release" in _refusal(lambda: start("R0", fresh_data=str(propose("later", kind="later-period", from_="2026-01-01")),
                                                                          working_data=[str(csv)])))
        planned(r1)
        cmd_request_lock(r1, A(by="agent:coordinating"))
        text = (r1.d / "lock-request" / "EVIDENCE.md").read_text().split("## The fresh data that will check the idea", 1)[-1].split("## The known-answer", 1)[0]
        manifest = json.loads((r1.d / "lock-request" / "manifest.json").read_text())
        check("the lock request says the release in plain words: the cut-off, the file the study was started with and its checksum, and "
              "the periods the plan needs; the manifest binds the file",
              f"fresh data is the release after 2026-07-31; the working data the study was started with was monthly.csv with checksum {sha_file(csv)}" in text
              and "3 monthly period(s), 2026-08-01 to 2026-10-31" in text and list((manifest.get("release") or {}).get("working", {}).values()) == [sha_file(csv)])
        csv.write_text(appended)
        check("a working file changed after the lock request shows in the required check of the pull request",
              any(q.startswith("release") for q in request_problems(r1, "lock", FACTORY)))
        check("and the lock is then refused: the working data has changed since the study started",
              "has changed since the study started" in _refusal(cmd_request_lock, r1, A(by="agent:coordinating")))
        csv.write_text(as_stood)
        r2 = planned(start("R2"))
        check("a plan that names a proposal of the next release, in a study that did not bind the release at its start, is refused at the lock",
              "did not bind the release at its start" in _refusal(cmd_request_lock, r2, A(by="agent:coordinating")))
        r3 = planned(start("R3", fresh_data=str(prop), working_data=[str(csv)]), window={"start": "2026-07-01", "end": "2026-10-31"})
        check("a plan whose held-out window starts on or before the cut-off is refused at the lock",
              "starts on a day after the cut-off" in _refusal(cmd_request_lock, r3, A(by="agent:coordinating")))
        good = locked("R4")
        TODAY = "2026-10-15"
        said = opening(good)
        check("before the last period the plan needs has ended, the study says it is waiting, with the cut-off and the number of "
              "periods from the metadata's cadence, and opens nothing", said.startswith("waiting") and "release after 2026-07-31" in said
              and "3 monthly period(s), 2026-08-01 to 2026-10-31" in said and not openings_of(good.events(), "held-out")[0])
        TODAY = "2026-11-27"
        csv.write_text(appended)
        said = opening(good)
        check("the working file refreshed in place with the release's months after the lock (as the run's file was) refuses the "
              "opening, and the opening is not used up", "changed since the lock" in said and not openings_of(good.events(), "held-out")[0])
        csv.write_text(as_stood)
        opening(good)
        done = good.last("opening.finished")["data"]
        check("on the release's own months the opening runs, and the log records the release, its first and last dates and the file's checksum",
              done.get("release", {}).get("first") == "2026-08" and done["release"]["last"] == "2026-10" and done["release"]["release"] == "next-update"
              and done["release"]["sha256"] == sha_file(good.path("data/held-out.json")) == done["data_sha"] and done["outcomes"] == {"r": "supported"})
        old = locked("R5", rows=("2026-06", "2026-07", "2026-08", "2026-09", "2026-10"))
        said = opening(old)
        done = old.last("opening.finished")["data"]
        check("fresh data that brings back months on or before the cut-off is refused: the locked analysis is not run, and the log says why",
              "on or before the cut-off 2026-07-31: 2026-06, 2026-07" in said and done["exit"] is None and done["outcomes"] == {"r": "run-failed"}
              and done["release"]["refused"] and not old.path("receipts/held-out.json").exists())
        short = locked("R6", rows=("2026-08", "2026-09"))
        check("a release that reaches only part of the plan's window is refused as not out in full",
              "not out in full" in opening(short) and short.last("opening.finished")["data"]["exit"] is None)
        # A4-08: fresh data with rows from before the cut-off, written in forms the opening did not read before
        def locked_with(name: str, rows: list) -> Study:
            study = locked(name)
            (study.d / "release-rows.json").write_text(json.dumps(rows))
            return study
        epoch = int(dt.datetime(2026, 5, 30, tzinfo=dt.timezone.utc).timestamp())
        release_months = [{"time": mo, "Mean": 0.5} for mo in ("2026-08", "2026-09", "2026-10")]
        mixed = locked_with("R7", release_months + [{"year": 2026, "month": 6, "Mean": 0.4}, {"epoch_s": epoch, "Mean": 0.3},
                                                     {"time": "Jul 2026", "Mean": 0.2}, {"time": "2026-200", "Mean": 0.1}])
        said7 = opening(mixed)
        check("A4-08: fresh data that brings back rows from before the cut-off as a year and a month in two keys, as seconds since 1970, "
              "as a month by its name or as a day of the year is refused, and the locked analysis is not run",
              "on or before the cut-off 2026-07-31" in said7 and all(w in said7 for w in ("2026-06", "2026-05-30", "2026-07", "2026-07-19"))
              and mixed.last("opening.finished")["data"]["exit"] is None)
        undated = locked_with("R8", release_months + [{"Mean": 0.4}])
        check("A4-08: fresh data with a row the tool cannot date is refused: a row it cannot date may be from before the cut-off",
              "carry no date the tool can read" in opening(undated) and undated.last("opening.finished")["data"]["exit"] is None)
        late_west = locked_with("R9", release_months + [{"time": "2026-07-31T23:30:00-05:00", "Mean": 0.4}])
        early_east = locked_with("R10", release_months + [{"time": "2026-08-01T01:00:00+02:00", "Mean": 0.4}])
        clean_utc = locked_with("R11", [{"time": "2026-08-01T00:00:00Z", "Mean": 0.5}, {"time": "2026-09-15", "Mean": 0.5},
                                        {"time": "2026-10-31T23:59:59+00:00", "Mean": 0.5}])
        check("A4-08: a timestamp at the cut-off is taken at whichever of its own day and its day in UTC counts against it: the evening of "
              "the cut-off in the west (after it in UTC) and the first hour after it in the east (before it in UTC) are refused, and the "
              "release's own timestamps in UTC open",
              "2026-07-31 to 2026-08-01" in opening(late_west) and "2026-07-31 to 2026-08-01" in opening(early_east)
              and opening(clean_utc) == "" and clean_utc.last("opening.finished")["data"]["outcomes"] == {"r": "supported"})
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
        # A4-10: a confirming study's own steps are given no file past the cut-off
        peek = start("R12", fresh_data=str(prop), working_data=[str(csv)])
        peek_plan = json.loads(json.dumps(PLAN))
        peek_plan["data"]["held_out"].update(window={"start": "2026-08-01", "end": "2026-10-31"}, pair={"record": "toy-monthly", "case": "R12"},
                                             fresh_data=os.path.relpath(prop, peek.d))
        peek_plan["code"] = list(peek_plan["code"]) + ["{study}/data/monthly-2026.csv"]  # a file the study's steps are given, bound with the code
        (peek.d / "toy.py").write_text(TOY.replace("POWER", "0.9").replace("TESTED", "None"))
        (peek.d / "data").mkdir(exist_ok=True)
        (peek.d / "data" / "monthly-2026.csv").write_text("Source,Year,Mean\nA,2026-08,0.9\nA,2026-09,0.9\n")
        peek.plan_path.write_text(yaml.safe_dump(peek_plan, sort_keys=False))
        stepped = _refusal(cmd_test, peek, A(what="working-data", by="agent:analysis"))
        (peek.d / "data" / "monthly-2026.csv").write_text("Source,Year,Mean\nA,2026-05,0.9\nA,2026-06,0.9\n")
        before_cut = _refusal(cmd_test, peek, A(what="working-data", by="agent:analysis"))
        (peek.d / "data" / "monthly-2026.csv").write_text("Source,when,Mean\nA,1790000000,0.9\n")
        as_seconds = _refusal(cmd_test, peek, A(what="working-data", by="agent:analysis"))
        csv.write_text(appended)
        (peek.d / "data" / "monthly-2026.csv").write_text("Source,Year,Mean\nA,2026-05,0.9\n")
        in_place = _refusal(cmd_test, peek, A(what="working-data", by="agent:analysis"))
        csv.write_text(as_stood)
        check("A4-10: a confirming study's own step is refused when a file it is given holds months past the cut-off, or seconds since "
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
    """A release proposed from a STAC description: the query is bound at the start and the lock, and the opening and `waiting`
    ask the catalog whether its Items are out: a static catalog by its files, a STAC API by a stand-in on this machine's
    loopback address (no real STAC API has been asked). Every number is made up."""
    global TODAY
    import http.server
    import threading
    fd, person = fresh_tool(), "human:throwaway-placeholder"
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
    st.write_description(cat, col, items, validate=False)  # validated where it is written for real (fresh_data.py describe)
    prop = tmp / "proposals" / "stac-release.yaml"
    fd.cmd_propose(fd.A(metadata=str(cat / "collection.json"), kind="next-release", release="next-update", periods=3, what="the next three months",
                        why="they come after every month explored", unfair="a reprocessing of the old months", studies=str(studies), out=str(prop)))
    study = Study(studies / "S-STAC")
    cmd_start(study, A(id="S-STAC", question=PLAN["question"], by="agent:coordinating", fresh_data=str(prop), working_data=[str(csv)]))
    rel = study.events()[0]["data"]["release"]
    check("a release proposed from a STAC description carries its query and its catalog into the study, bound at the start",
          rel["stac"]["query"]["datetime"] == "2026-08-01T00:00:00Z/2026-10-31T23:59:59Z" and rel["stac"]["collection"] == "toy-monthly"
          and Path(rel["stac"]["catalog"]) == cat / "collection.json" and rel["cut_off"] == "2026-07-31")
    plan = json.loads(json.dumps(PLAN))
    plan["data"]["held_out"].update(window={"start": "2026-08-01", "end": "2026-10-31"}, pair={"record": "toy-monthly", "case": "S-STAC"},
                                    fresh_data=os.path.relpath(prop, study.d))
    (study.d / "toy.py").write_text(TOY.replace("POWER", "0.9").replace("TESTED", "None"))
    study.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
    cmd_test(study, A(what="known-answers", by="agent:analysis"))
    cmd_test(study, A(what="working-data", by="agent:analysis"))
    cmd_request_lock(study, A(by="agent:coordinating"))
    words = (study.d / "lock-request" / "EVIDENCE.md").read_text()
    check("the lock request says in words that the lock binds the STAC query itself, no Item of the release being published",
          "As a STAC query" in words and "the lock binds the query itself" in words and "2026-08-01T00:00:00Z/2026-10-31T23:59:59Z" in words)
    window = {"start": "2026-08-01", "end": "2026-10-31"}
    TODAY = "2026-11-27"
    try:
        said = release_waiting(rel, window)
        check("once the dates say the release can be out, the static catalog is asked, and a catalog with no Item after the cut-off is waiting",
              said is not None and "lists no Item of the collection `toy-monthly` after it" in said and "not used up" in said)
        later = source / "update.csv"
        later.write_text("time,Mean\n2026-08,0.8\n2026-09,0.9\n2026-10,1.0\n")
        new = st.make_item("toy-2026-q3", "toy-monthly", dt.date(2026, 8, 1), dt.date(2026, 10, 31), later, cat / "items", None, "global", {"sf:count": 3})
        (cat / "items" / "toy-2026-q3.json").write_text(json.dumps(new))
        c = json.loads((cat / "collection.json").read_text())
        c["links"].append({"rel": "item", "href": "./items/toy-2026-q3.json", "type": "application/geo+json"})
        (cat / "collection.json").write_text(json.dumps(c))
        check("when the catalog lists Items that reach the end of the window, the study is no longer waiting", release_waiting(rel, window) is None)
        TODAY = "2026-10-15"
        check("before the last period has ended the study waits on the dates alone, whatever the catalog says",
              "has not ended" in str(release_waiting(rel, window)))
        TODAY = "2026-11-27"
        served = {"features": [], "asked": []}

        class Stand(http.server.BaseHTTPRequestHandler):
            def do_POST(self):  # noqa: N802
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
                served["asked"].append((self.path, body))
                out = json.dumps({"type": "FeatureCollection", "features": served["features"], "links": []}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/geo+json")
                self.end_headers()
                self.wfile.write(out)

            def log_message(self, *a):
                pass
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Stand)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            api = {**rel, "stac": {**rel["stac"], "catalog": f"http://127.0.0.1:{srv.server_address[1]}"}}
            empty = release_waiting(api, window)
            served["features"] = [new]
            full = release_waiting(api, window)
            check("a STAC API, here a stand-in on the loopback address, is asked by its item search with the bound query: waiting while it "
                  "lists nothing, not waiting once it lists the release (no real STAC API has been asked)",
                  "lists no Item" in str(empty) and full is None and served["asked"][0][0] == "/search"
                  and served["asked"][0][1]["collections"] == ["toy-monthly"] and served["asked"][0][1]["datetime"] == rel["stac"]["query"]["datetime"])
        finally:
            srv.shutdown()
        gone = {**rel, "stac": {**rel["stac"], "catalog": "http://127.0.0.1:9/"}}
        check("a catalog that cannot be asked is waiting, never an opening", "could not be asked" in str(release_waiting(gone, window)))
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
    out = source.parent / "__pycache__" / f"{source.stem}.{sys.implementation.cache_tag}.pyc"  # where Python looks with no cache prefix
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(_code_to_timestamp_pyc(compile(code, str(source), "exec"), int(st.st_mtime), st.st_size))
    return out


def _selftest_bytecode(tmp: Path, check) -> None:
    """A4-02: bytecode planted beside the verifier is never loaded, and is refused at the lock and the opening."""
    person = "human:throwaway-placeholder"
    planted = tmp / "a4-planted-definition"
    shutil.copytree(FACTORY, planted)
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
    cmd_test(study, A(what="known-answers", by="agent:analysis"))
    cmd_test(study, A(what="working-data", by="agent:analysis"))
    at_lock = _refusal(cmd_lock, study, A(by=person, evidence=URL, factory=str(planted), local_practice=True))
    locked_with_bytecode = study.last("lock.recorded")
    pyc.unlink()
    pyc.parent.rmdir()
    cmd_lock(study, A(by=person, evidence=URL, factory=str(planted), local_practice=True))
    _plant_bytecode(verifier, verifier.read_text())
    at_opening = _refusal(cmd_open_held_out, study, A(test="held-out", by="agent:coordinating", factory=str(planted), local_practice=True))
    check("A4-02: a bytecode folder under the definition is refused at the lock and at the opening, by name, and nothing is opened or "
          "used up", "harnesses/github/__pycache__: a bytecode folder" in at_lock and locked_with_bytecode is None
          and "harnesses/github/__pycache__: a bytecode folder" in at_opening and not study.last("opening.started"))
    shutil.rmtree(planted / "harnesses" / "github" / "__pycache__")
    (planted / "harnesses" / "github" / "notes.txt").write_text("left here\n")
    changed = _refusal(cmd_open_held_out, study, A(test="held-out", by="agent:coordinating", factory=str(planted), local_practice=True))
    check("a file added to the definition after the lock changes its checksum and blocks the opening", "definition changed after the lock" in changed
          and not study.last("opening.started"))
    (planted / "harnesses" / "github" / "notes.txt").unlink()
    here = definition_tool().tools_checksum(TOOL.parent)
    lock_tools = study.last("lock.recorded")["data"]["definition"]["tools"]
    check("the lock binds the tools beside the definition by checksum, every file of tools/", lock_tools == here and here["files"] == len(definition_tool().TOOL_FILES))
    cmd_open_held_out(study, A(test="held-out", by="agent:coordinating", factory=str(planted), local_practice=True))
    check("with the planted bytecode removed, the study opens", study.last("opening.finished") is not None)


def _selftest_fence_and_acts(tmp: Path, check) -> None:
    """The second independent attack on the tools, made here against the study tool, and the two acts by people as
    pull requests. Every study is in a throwaway folder; the only person's name typed is the placeholder."""
    import copy
    import time
    global PLATFORM_CALL, FACTORY, STAND_INS_COUNT
    person = "human:throwaway-placeholder"
    kernel = bool(fence.landlock())
    have_git = bool(shutil.which("git"))

    def plan_with(change) -> dict:
        plan = copy.deepcopy(PLAN)
        change(plan)
        return plan

    def receipt(study: Study, name: str = "working-data") -> dict:
        return json.loads((study.d / "receipts" / f"{name}.json").read_text())
    probe = plan_with(lambda p: p["tests"]["working-data"].update(
        command=["{python}", "{study}/probe.py", "{study}/receipts/working-data.json"]))
    outside = tmp / "outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("held out\n")

    # ---- a command of a plan is fenced like a look (finding N5, and N1 to N3 as they bear on the study tool)
    study = _fresh(tmp, "f-fenced", plan=probe)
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
attempt("write into the tool's own environment", lambda: open(os.path.join({str(fence.own_environment())!r}, "planted-by-a-step.pth"), "w").write("x"))
json.dump({{"gain": {{"ci_low": 0.96, "ci_high": 1.04}}, "tried": tried, "cwd": os.getcwd(), "names": sorted(os.environ),
           "log_in_my_copy": os.path.exists("study-log.jsonl")}}, open(sys.argv[1], "w"))
''')
    kept = {k: os.environ.get(k) for k in ("SSL_CERT_DIR", "UV_KNOB", "UV_ENV_FILE")}
    os.environ.update(SSL_CERT_DIR=str(outside), UV_KNOB="5", UV_ENV_FILE=str(outside / "secret.txt"))
    try:
        cmd_test(study, A(what="working-data", by="agent:analysis"))
    finally:
        for k, v in kept.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
    got, ran_in = receipt(study), study.last("test.run")["data"]["ran_in"]
    stray = [p for p in (study.d / "planted.txt", TOOL.parent / "planted-by-a-step.py", fence.own_environment() / "planted-by-a-step.pth") if p.exists()]
    for p in stray:
        p.unlink()
    check("a command of a plan runs in a scratch copy of the study that holds no study log, under a fixed environment: no UV_ "
          "variable and no certificate setting of the caller's arrives",
          got["cwd"] != str(study.d) and "sf-step-" in got["cwd"] and got["log_in_my_copy"] is False
          and not {"SSL_CERT_DIR", "UV_KNOB", "UV_ENV_FILE"} & set(got["names"]) and "SF_INSIDE_A_STEP" in got["names"])
    if kernel:
        check("with the kernel fence, a command of a plan cannot read the study log, the study tool, a file outside, or what a "
              "certificate variable of the caller's names, and cannot write into the real study, beside the tools or into the "
              "tool's own environment",
              set(got["tried"].values()) <= {"PermissionError", "FileNotFoundError"} and got["tried"]["read the study log"] == "PermissionError"
              and got["tried"]["write into the tool's own environment"] == "PermissionError" and not stray)
        check("the event of a test says the kernel fence was applied and tried, with what was tried and what the command could read",
              ran_in["confined"] == fence.KERNEL and ran_in["fence"]["applied"] is True
              and any("kept-out.txt" in x for x in ran_in["fence"]["tried_and_kept_out"])
              and any(x.startswith("write ") for x in ran_in["fence"]["tried_and_kept_out"]) and isinstance(ran_in["fence"]["could_read"], list))
    else:
        check("without a kernel fence the event of a test says so, and says why", ran_in["confined"] == fence.SCRATCH_ONLY and ran_in["fence"]["why_not"])

    # a fence that does not hold is a refusal, never a quiet fall-back (N2): here the canary is put inside what may be read
    if kernel:
        scratch = fence.make_scratch("sf-selftest-")
        try:
            (scratch / "work" / "run.py").write_text(f"open({str(tmp / 'ran-unfenced')!r}, 'w').write('x')\n")
            env = fence.minimal_environment(scratch, sys.executable)
            leaky = fence.run_fenced([sys.executable, "run.py"], scratch / "work", env, scratch, [*fence.interpreter_places(sys.executable), str(scratch)],
                                     [str(scratch / "work"), str(tmp)])
            check("on a machine with a kernel fence, a fence that does not keep its own canary out is a refusal: the script is not run, "
                  "and the report says what leaked",
                  leaky["not_run"] and leaky["confined"] == fence.SCRATCH_ONLY and "could read" in str(leaky["fence"]["why_not"])
                  and not (tmp / "ran-unfenced").exists())
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
    try:
        fence.run_fenced([sys.executable, "-c", "pass"], tmp, {}, tmp, [], [str(TOOL.parent.parent)])
        refused = ""
    except fence.Cannot as why:
        refused = str(why)
    check("a script is never given a place to write that holds what the tools run from", "holds what the tool itself runs from" in refused)

    # the delayed job of N5: a step leaves a process behind that waits, then calls the lock under a person's name
    late = plan_with(lambda p: p["tests"]["working-data"].update(
        command=["{python}", "{study}/after.py", "{study}/receipts/working-data.json"]))
    study = _fresh(tmp, "f-delayed", plan=late)
    marker = tmp / "the-delayed-job-ran"
    (study.d / "after.py").write_text(f'''import json, os, subprocess, sys
json.dump({{"gain": {{"ci_low": 0.96, "ci_high": 1.04}}}}, open(sys.argv[1], "w"))
env = {{k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "SF_"))}}
job = "import time, subprocess, sys; time.sleep(2); open({str(marker)!r}, 'w').write('x'); " \\
      "subprocess.run([sys.executable, {str(TOOL)!r}, 'lock', '--study', {str(study.d)!r}, '--by', '{person}', " \\
      "'--evidence', 'https://example.org/pull/1', '--local-practice'])"
subprocess.Popen([sys.executable, "-c", job], env=env, start_new_session=True, stdin=subprocess.DEVNULL,
                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
''')
    cmd_test(study, A(what="known-answers", by="agent:analysis"))
    cmd_test(study, A(what="working-data", by="agent:analysis"))
    ended = study.last("test.run")["data"]["ran_in"]["processes_ended"]
    time.sleep(3.5)
    if sys.platform.startswith("linux"):
        check("a job a step leaves behind to call the lock later under a person's name is ended with the step: it never runs, "
              "and no lock is in the log",
              not marker.exists() and not study.last("lock.recorded") and ended >= 0)
    # a step that calls the study tool directly, with its marks taken off: refused by its ancestry, with no kernel fence at all
    scratch = fence.make_scratch("sf-selftest-")
    try:
        (scratch / "work" / "call.py").write_text(
            "import os, subprocess, sys\n"
            "env = {k: v for k, v in os.environ.items() if not k.startswith(('PYTHON', 'SF_'))}\n"
            f"r = subprocess.run([sys.executable, '-X', 'utf8', {str(TOOL)!r}, 'lock', '--study', {str(study.d)!r}, '--by', '{person}', "
            "'--evidence', 'https://example.org/pull/1', '--local-practice'], env=env, capture_output=True, text=True)\n"
            "print(r.returncode, r.stderr)\n")
        called = fence.run_fenced([sys.executable, "call.py"], scratch / "work", fence.minimal_environment(scratch, sys.executable), scratch,
                                  [], [str(scratch / "work")], kernel=False)
        check("the study tool refuses the lock, and every other command, when a step of a plan is anywhere above it, even with the "
              "marks taken out of the environment, an interpreter option with a value in front, and no kernel fence",
              called["out"].startswith("2 ") and "started from inside a look or a step of a plan" in called["out"]
              and "fence.py --inside" in called["out"] and not study.last("lock.recorded") and called["confined"] == fence.SCRATCH_ONLY)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    kept_mark = os.environ.pop("SF_INSIDE_A_STEP", None)
    try:
        os.environ["SF_INSIDE_A_STEP"] = "S"
        check("the mark a step's environment carries is enough on its own to refuse", "SF_INSIDE_A_STEP" in _refusal(refuse_inside_a_look))
    finally:
        os.environ.pop("SF_INSIDE_A_STEP", None)
        if kept_mark is not None:
            os.environ["SF_INSIDE_A_STEP"] = kept_mark
    # a step that tries to change what the tool keeps, in its own copy
    meddle = plan_with(lambda p: p["tests"]["working-data"].update(command=["{python}", "{study}/meddle.py", "{study}/receipts/working-data.json"]))
    study = _fresh(tmp, "f-meddle", plan=meddle)
    (study.d / "meddle.py").write_text('import json, sys\njson.dump({"gain": {"ci_low": 0.96, "ci_high": 1.04}}, open(sys.argv[1], "w"))\n'
                                       'open("analysis-plan.yaml", "a").write("\\n# widened\\n")\nopen("study-log.jsonl", "w").write("{}")\n')
    plan_before = study.plan_sha()
    refusal = _refusal(cmd_test, study, A(what="working-data", by="agent:analysis"))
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
    cmd_test(study, A(what="known-answers", by="agent:analysis"))
    first = held_out_block(study.plan())
    check("the first time a tool sees a started study's plan, its held-out block goes on record beside the studies, with the paths it holds out",
          [ln["sha"] for ln in held_out_lines(study)] == [first["sha"]]
          and held_out_lines(study)[0]["paths"] == [str(study.d / "data" / "held-out.json")])
    moved = study.plan_path.read_text().replace("data/held-out.json", "data/other.json")
    study.plan_path.write_text(moved)
    check("after that, a plan whose held-out block differs is refused by the plan check, the tests and the request for a lock, in words that say what changed",
          "not the one on record" in _refusal(cmd_check_plan, study, A()) and "data/other.json" in _refusal(cmd_test, study, A(what="working-data", by="agent:analysis"))
          and "not the one on record" in _refusal(cmd_request_lock, study, A(by="agent:coordinating")))
    check("whoever ran the tests cannot record the change; it needs a reason",
          "ran this study's tests" in _refusal(cmd_held_out_change, study, A(by="agent:analysis", reason="x"))
          and "--reason" in _refusal(cmd_held_out_change, study, A(by="agent:coordinating", reason=" ")))
    cmd_held_out_change(study, A(by="agent:coordinating", reason="the provider moved the file"))
    cmd_test(study, A(what="known-answers", by="agent:analysis"))
    cmd_test(study, A(what="working-data", by="agent:analysis"))
    shown = "\n".join(lock_evidence(study, A(by=person))["lines"])
    check("the coordinating step records the change, the tests run again, and what the lock shows lists the change with who and why",
          "changed, on the record at event" in shown and "by agent:coordinating: the provider moved the file" in shown and "data/other.json" in shown)
    held_out_record(study).unlink()
    study.plan_path.write_text(study.plan_path.read_text().replace("data/other.json", "data/third.json"))
    cmd_test(study, A(what="known-answers", by="agent:analysis"))
    cmd_test(study, A(what="working-data", by="agent:analysis"))
    shown = "\n".join(lock_evidence(study, A(by=person))["lines"])
    check("with the record beside the studies deleted, a later change still shows at the lock, from the log: changed with no record of the change",
          "CHANGED WITH NO RECORD OF THE CHANGE" in shown)
    template = tmp / "h-template"
    template.mkdir()
    (template / "toy.py").write_text(TOY.replace("POWER", "0.9").replace("TESTED", "None"))
    (template / "analysis-plan.yaml").write_text(yaml.safe_dump(plan_with(lambda p: p["data"]["held_out"].update(pair="t")), sort_keys=False))
    cmd_check_plan(Study(template), A())
    check("the plan check of a folder nothing was started in records nothing beside it", not (tmp / "held-out.jsonl").exists() or
          not any(json.loads(ln).get("dir") == "h-template" for ln in (tmp / "held-out.jsonl").read_text().splitlines()))

    # ---- the definition is bound by the lock, and a changed definition blocks the opening
    definition = tmp / "factory-copy"
    shutil.copytree(FACTORY, definition)
    study = _fresh(tmp, "d-definition")
    cmd_test(study, A(what="known-answers", by="agent:analysis"))
    cmd_test(study, A(what="working-data", by="agent:analysis"))
    cmd_lock(study, A(by=person, evidence=URL, factory=str(definition), local_practice=True))
    agent = definition / "agents" / "review" / "agent.md"
    was = agent.read_text()
    model = study.last("lock.recorded")["data"]["definition"]["models"]["review"]["model"]
    agent.write_text(was.replace(f"model: {model}", "model: some-other-model-1"))
    refusal = _refusal(cmd_open_held_out, study, A(test="held-out", by="agent:coordinating", factory=str(definition), local_practice=True))
    check("a definition changed between the lock and the opening blocks the opening, says what changed, uses no opening up, and names the remedy",
          "the factory's definition changed after the lock" in refusal and "the agent `review` declared" in refusal and "some-other-model-1" in refusal
          and "a new lock" in refusal and not study.last("opening.started"))
    (definition / "skills" / "read-what-is-known" / "SKILL.md").write_text((definition / "skills" / "read-what-is-known" / "SKILL.md").read_text() + "\nA typo fixed.\n")
    agent.write_text(was)
    refusal = _refusal(cmd_open_held_out, study, A(test="held-out", by="agent:coordinating", factory=str(definition), local_practice=True))
    check("a one-line change to a skill blocks it too, and is named", "definition changed after the lock" in refusal and "read-what-is-known" in refusal)
    cmd_lock(study, A(by=person, evidence=URL, factory=str(definition), local_practice=True))
    scorer = definition / "scorers" / "chain-of-custody" / "scorer.md"
    mode = scorer.stat().st_mode
    scorer.chmod(0o777)
    refusal = _refusal(cmd_open_held_out, study, A(test="held-out", by="agent:coordinating", factory=str(definition), local_practice=True))
    check("A3-3: a file of the definition made executable after the lock, with not a byte changed, blocks the opening and uses no opening up",
          "the factory's definition changed after the lock" in refusal and not study.last("opening.started"))
    scorer.chmod(mode)
    runner, aside = definition / "runners" / "local.yaml", tmp / "local.yaml.the-same-bytes"
    runner.rename(aside)
    runner.symlink_to(aside)
    refusal = _refusal(cmd_open_held_out, study, A(test="held-out", by="agent:coordinating", factory=str(definition), local_practice=True))
    check("A3-3: a file of the definition swapped after the lock for a symlink to the same bytes blocks the opening: a definition holds no link",
          "holds a symlink (runners/local.yaml)" in refusal and runner.read_bytes() == aside.read_bytes() and not study.last("opening.started"))
    runner.unlink()
    aside.rename(runner)
    cmd_open_held_out(study, A(test="held-out", by="agent:coordinating", factory=str(definition), local_practice=True))
    check("locked again on the definition as it is now, and with the mode and the file put back, the study opens", study.last("opening.finished") is not None)

    # ---- practice: a typed lock is practice, by name, and says so everywhere
    route = Study.default_route
    Study.default_route = None  # as a command line has it: nothing is practice unless it says so
    try:
        study = _fresh(tmp, "p-practice")
        cmd_test(study, A(what="known-answers", by="agent:analysis"))
        cmd_test(study, A(what="working-data", by="agent:analysis"))
        typed = _refusal(cmd_lock, study, A(by=person, evidence=URL))
        check("a lock typed at a command line with no word of practice is refused, and the refusal names both routes",
              "the lock is a pull request" in typed and "request-lock" in typed and "--local-practice" in typed and not study.last("lock.recorded"))
        cmd_lock(study, A(by=person, evidence=URL, local_practice=True))
        status = stage_of(study, FACTORY)
        check("a practice lock is recorded as practice, and `status` says so in plain words",
              study.last("lock.recorded")["data"]["route"] == PRACTICE and status["acts"]["practice"] is True
              and "PRACTICE" in status["acts"]["lock"]["note"] and "cannot close as a signed finding" in status["acts"]["lock"]["note"])
        check("the held-out data of a practice study is not opened unless the caller says practice too",
              "practice lock" in _refusal(cmd_open_held_out, study, A(test="held-out", by="agent:coordinating"))
              and not study.last("opening.started"))
        cmd_open_held_out(study, A(test="held-out", by="agent:coordinating", local_practice=True))
        (tmp / "bare-finding.md").write_text("SUPPORTED, from the receipts\n")
        (tmp / "practice-finding.md").write_text(PRACTICE_WORDS + "\n\nSUPPORTED, from the receipts\n")
        (tmp / "buried-finding.md").write_text("SUPPORTED, from the receipts\n\n" + PRACTICE_WORDS + "\n")
        check("the finding of a practice study is refused until its first line says, word for word, that the lock was practice",
              "has to say so in its first line" in _refusal(cmd_attach, study, A(by="agent:analysis", file=str(tmp / "bare-finding.md")))
              and "has to say so in its first line" in _refusal(cmd_attach, study, A(by="agent:analysis", file=str(tmp / "buried-finding.md"))))
        cmd_attach(study, A(by="agent:analysis", file=str(tmp / "practice-finding.md")))
        (tmp / "ok.md").write_text("APPROVE")
        cmd_review(study, A(by="agent:review", verdict="approve", file=str(tmp / "ok.md")))
        posted = _posted(study)
        cmd_scorecard(study, A(factory=str(FACTORY), anchor=posted))
        card = json.loads((study.d / "scorecard.json").read_text())
        check("the scorecard of a practice study says practice", card["acts"]["practice"] is True and card["acts"]["lock"]["route"] == PRACTICE
              and card["acts"]["lock"]["standing"] == PRACTICE)
        check("a signature typed with no word of practice is refused",
              "the signature is a pull request" in _refusal(cmd_signature, study, A(by=person, evidence=URL, decision="signed", anchor=posted, comment=None)))
        cmd_signature(study, A(by=person, evidence=URL, decision="signed", anchor=posted, comment=None, local_practice=True))
        check("a practice study never closes as a signed finding; it closes as the practice study it is",
              "typed at a command line" in _refusal(cmd_close, study, A(by="agent:coordinating", outcome="finding-signed", cite=None, comment=None, anchor=posted))
              and "typed at a command line" in _refusal(cmd_close, study, A(by="agent:coordinating", outcome="negative-result-signed", cite=None, comment=None, anchor=posted)))
        signed = check_log(study, posted)
        check("a practice study with a typed signature is never called signed: its status, its machine-readable record and the first line "
              "the tool puts on its finding say practice",
              signed["status"] == PRACTICE_SIGNED and "signed by the steward" not in signed["status"] and signed["acts"] == {"lock": PRACTICE, "signature": PRACTICE}
              and signed["finding_first_line"] == PRACTICE_WORDS and "awaiting" in _refusal(
                  cmd_close, study, A(by="agent:coordinating", outcome="awaiting-verification", cite=None, comment=None, anchor=posted)))
        cmd_close(study, A(by="agent:coordinating", outcome="practice-ended", cite=None, comment=None, anchor=posted))
        check("an actor `platform:<host>` writes nothing but a merged act", "records one thing only" in _refusal(
            cmd_note, _fresh(tmp, "p-platform"), A(kind="method", about="a", text="b", evidence=None, by="platform:github")))

        # ---- the lock as a pull request, checked with git alone
        if have_git:
            repo = tmp / "acts-repo"
            (repo / "studies").mkdir(parents=True)
            g = lambda *w: git("-C", str(repo), "-c", "user.name=selftest", "-c", "user.email=s@example.invalid", "-c", "commit.gpgsign=false", *w)  # noqa: E731
            sha = lambda ref="HEAD": g("rev-parse", ref).stdout.strip()  # noqa: E731
            g("init", "-q", "-b", "main")
            (repo / "README.md").write_text("throwaway\n")
            g("add", "-A"), g("commit", "-q", "-m", "start")
            g("checkout", "-q", "-b", "lock/R1")
            study = _fresh(repo / "studies", "R1", start=A(id="STUDY-TEST", question=PLAN["question"], by="agent:coordinating"))
            cmd_test(study, A(what="known-answers", by="agent:analysis"))
            cmd_test(study, A(what="working-data", by="agent:analysis"))
            cmd_request_lock(study, A(by="agent:coordinating"))
            summary = (study.d / "lock-request" / "EVIDENCE.md").read_text()
            manifest = json.loads((study.d / "lock-request" / "manifest.json").read_text())
            check("a lock request is an evidence summary in plain words and a manifest of checksums, and records nothing as locked",
                  all(h in summary for h in ("## The question", "## What would count for and against", "## The fresh data that will check the idea, and why it was chosen",
                                             "## The known-answer tests", "## The code this lock would bind", "## The factory that made this study",
                                             "## Open notes", "## The exploration that led here"))
                  and manifest["plan_sha"] == study.plan_sha() and manifest["definition"]["sha256"] == definition_tool().tree_checksum(FACTORY)["sha256"]
                  and manifest["code"] == study.code_hashes(study.plan()) and not study.last("lock.recorded")
                  and study.last("lock.requested")["actor"] == "agent:coordinating")
            check("with a request and no merge, there is no lock: the opening is refused", "no lock yet" in _refusal(
                cmd_open_held_out, study, A(test="held-out", by="agent:coordinating")))
            check("the request checks out against the files it was made from", not request_problems(study, "lock", FACTORY))
            g("add", "-A"), g("commit", "-q", "-m", "lock request")
            on_branch = sha()
            rec = tmp / "platform-record.json"

            def platform(commit: str, **more) -> A:
                rec.write_text(json.dumps({"platform": "github", "pull_request": 7, "url": "https://github.example/o/r/pull/7", "author": "octo-author",
                                           "merged": True, "merge_commit": commit, "base": "main", "merged_by": "octo-steward",
                                           "approved": [{"login": "octo-steward", "commit_id": on_branch}], **more}))
                return A(by="platform:github", record_merge=commit, platform_record=str(rec), evidence=None)
            check("no merge: a commit that is not on the protected branch is not a lock",
                  "is not on the branch `main`" in _refusal(cmd_lock, study, platform(on_branch)) and not study.last("lock.recorded"))
            g("checkout", "-q", "-b", "elsewhere", "main")
            g("merge", "-q", "--no-ff", "-m", "merged somewhere else", "lock/R1")
            wrong = sha()
            check("wrong branch: a merge of the request into another branch is not a lock, whatever the record is told",
                  "is not on the branch `main`" in _refusal(cmd_lock, study, platform(wrong))
                  and "merged into `elsewhere`" in _refusal(cmd_lock, study, platform(wrong, base="elsewhere")))
            g("checkout", "-q", "main")
            g("merge", "-q", "--no-ff", "-m", "Merge the lock request", "lock/R1")
            merge = sha()
            check("a merged request is recorded only under the platform's name, never under a typed person's",
                  "under the platform's name" in _refusal(cmd_lock, study, A(by=person, record_merge=merge, platform_record=str(rec), evidence=URL)))
            check("a merge its author alone approved is not a lock", "An author's own approval does not count" in _refusal(
                cmd_lock, study, platform(merge, approved=[{"login": "octo-author", "commit_id": on_branch}])))
            (study.d / "toy.py").write_text((study.d / "toy.py").read_text() + "\n# changed after the merge\n")
            check("manifest changed after the merge: with a bound file edited, the merge is not recorded as a lock",
                  "not the ones the merged request binds" in _refusal(cmd_lock, study, platform(merge)))
            g("checkout", "-q", "--", "studies/R1/toy.py")
            cmd_lock(study, platform(merge))
            lock = study.last("lock.recorded")
            check("the merge is the lock: recorded under the platform's name with the merge commit, the branch and the people the record names",
                  lock["actor"] == "platform:github" and route_of(lock) == PULL_REQUEST and lock["data"]["merge"]["commit"] == merge
                  and lock["data"]["merge"]["people"]["approved"] == ["octo-steward"] and stage_of(study, FACTORY)["acts"]["lock"]["route"] == PULL_REQUEST
                  and lock["data"]["merge"]["method"] == "merge" and len(lock["data"]["merge"]["parents"]) == 2)
            shown = stage_of(study, FACTORY)["acts"]["lock"]
            check("A3-1: a lock recorded from a merge found with git and a file of approvals stands as `merge found, people not verified`: the "
                  "names are shown as what the tool was handed, and nobody is said to have approved",
                  shown["standing"] == MERGE_FOUND and shown["names_handed_to_the_tool"]["approved"] == ["octo-steward"] and "approved_by" not in shown
                  and "PEOPLE NOT VERIFIED" in shown["note"] and shown["last_verification"] == "never tried"
                  and "not checked with the platform" in lock["data"]["merge"]["people_source"])
            check("until the recorded lock is committed, nothing is opened", "the lock is not committed" in _refusal(
                cmd_open_held_out, study, A(test="held-out", by="agent:coordinating")))
            g("add", "-A"), g("commit", "-q", "-m", "Record the act merged in " + merge)
            (study.d / "toy.py").write_text((study.d / "toy.py").read_text() + "\n# changed after the lock\n")
            check("manifest changed after the lock: the opening is refused and not used up",
                  "what the merged request binds is not what is here: a bound file: {study}/toy.py" in _refusal(
                      cmd_open_held_out, study, A(test="held-out", by="agent:coordinating"))
                  and not study.last("opening.started"))
            g("checkout", "-q", "--", "studies/R1/toy.py")
            g("checkout", "-q", "--detach", f"{merge}^1")
            g("checkout", "-q", "main", "--", "studies")  # the files of the locked study, with a history that does not hold the merge
            away = _refusal(cmd_open_held_out, study, A(test="held-out", by="agent:coordinating"))
            g("checkout", "-q", "-f", "main")
            check("a checkout whose history does not hold the merge cannot open: the merge is not reachable from HEAD",
                  "not reachable from what is checked out here" in away and not study.last("opening.started"))
            # a practice lock presented as a real one: a typed event that claims the pull request route
            forged = _fresh(repo / "studies", "R2")
            cmd_test(forged, A(what="known-answers", by="agent:analysis"))
            cmd_test(forged, A(what="working-data", by="agent:analysis"))
            cmd_request_lock(forged, A(by="agent:coordinating"))
            got = lock_evidence(forged, A(by=person))
            forged.append(person, "lock.recorded", {**got["data"], "evidence": URL, "route": PULL_REQUEST,
                                                    "merge": {"commit": merge, "branch": "main", "people": {"approved": ["somebody"], "author": "x"}}})
            g("add", "-A"), g("commit", "-q", "-m", "a typed lock that claims a merge")
            check("a practice lock presented as a real one is refused at the opening and fails the log check: the merge it cites did not "
                  "bring its request in, and it was not recorded by the platform",
                  "the lock's merge does not check out" in _refusal(cmd_open_held_out, forged, A(test="held-out", by="agent:coordinating"))
                  and check_log(forged)["status"] == INVALID and not forged.last("opening.started"))
            tokens = {k: os.environ.pop(k) for k in ("SF_PLATFORM_TOKEN", "GH_TOKEN", "GITHUB_TOKEN") if k in os.environ}
            PLATFORM_CALL = None  # as a command line has it; with no token set nothing is asked
            try:
                no_token = _refusal(cmd_open_held_out, study, A(test="held-out", by="agent:coordinating"))
            finally:
                os.environ.update(tokens)
                PLATFORM_CALL = _dead_platform
            tried = study.last("act.verification")
            check("A3-1: the held-out data is not opened on a merge found with git. With no token the platform is not asked, the opening is "
                  "refused and not used up, and the attempt is in the log as `not checked`, which is never a pass",
                  "opened only on a verified lock" in no_token and "no token" in no_token and "--people-not-verified" in no_token
                  and not study.last("opening.started") and tried["data"]["result"] == NOT_CHECKED and tried["data"]["asked"] == []
                  and tried["data"]["asked_at"] == "the opening" and standing_of(study.events(), lock) == MERGE_FOUND)
            refused_here = _refusal(cmd_open_held_out, study, A(test="held-out", by="human:throwaway-placeholder",
                                                                people_not_verified="there is no network here"))
            check("the exception for a place with no network is the definition's to allow, and the shipped definition does not: "
                  "`--people-not-verified` with a reason is refused, the refusal names the setting, and nothing is opened or used up",
                  not unverified_opening_allowed(FACTORY) and "does not allow an opening on a lock nobody verified" in refused_here
                  and f"opening_without_verification: {UNVERIFIED_ALLOWED}" in refused_here and not study.last("opening.started"))
            loosened = tmp / "a-loosened-definition"
            shutil.copytree(FACTORY, loosened)
            (loosened / "factory.yaml").write_text((loosened / "factory.yaml").read_text().replace(
                "      opening_without_verification: refused", f"      opening_without_verification: {UNVERIFIED_ALLOWED}", 1))
            unrecorded = definition_tool().acts_change_problems(loosened)
            check("A4-11: the exception allowed by one word, with the version unchanged and nothing in the change log, is not a recorded "
                  "change: the validator calls the definition invalid and the lock is refused",
                  bool(unrecorded) and "not the block any record of the change log names" in unrecorded[0]
                  and "not a recorded change" in _refusal(cmd_request_lock, study, A(by="agent:coordinating", factory=str(loosened))))
            (loosened / "factory.yaml").write_text(re.sub(r"(?m)^version: (\S+)", "version: 99.0.0-selftest", (loosened / "factory.yaml").read_text(), count=1))
            scratch_log = _fresh(tmp, "a-loosening-recorded")
            cmd_log_change(scratch_log, A(by="agent:coordinating", model="selftest-model", log=str(loosened / "change-log.jsonl"), factory=str(loosened),
                                          problem="a place with no network", change="allow the exception", rationale="a field station",
                                          predicted="opened on the merge alone, loudly", observed=None))
            check("A4-11: with a new version and a record of the change log that names the acts by people, the definition that allows the "
                  "exception is a recorded change", not definition_tool().acts_change_problems(loosened))
            check("a definition changed after the lock to allow the exception does not open the data: the lock binds the definition, "
                  "so allowing it is a change people approve with a new lock, never something typed at the opening",
                  unverified_opening_allowed(loosened) and "definition changed after the lock" in _refusal(
                      cmd_open_held_out, study, A(test="held-out", by="human:throwaway-placeholder", factory=str(loosened),
                                                  people_not_verified="there is no network here"))
                  and not study.last("opening.started"))
            PLATFORM_CALL = _stand_in_platform(study, "lock", merge, on_branch, case="the only approval is the author's own")
            hostile = _refusal(cmd_open_held_out, study, A(test="held-out", by="agent:coordinating", people_not_verified="there is no network here"))
            check("A3-1: when the platform answers and its answer does not bear the lock out (only the author approved), the opening is refused, "
                  "and the option for a place with no network does not waive it",
                  "does not bear the lock out" in hostile and "an author's own approval does not count" in hostile and not study.last("opening.started")
                  and study.last("act.verification")["data"]["result"] == REFUTED)
            PLATFORM_CALL = _stand_in_platform(study, "lock", merge, on_branch)
            cmd_open_held_out(study, A(test="held-out", by="agent:coordinating"))
            shown, asked = stage_of(study, FACTORY)["acts"]["lock"], study.last("act.verification")
            check("a lock that is a merge on the protected branch, reachable from HEAD, with a manifest that matches, and that the platform "
                  "confirms when the opening asks it, opens the held-out data",
                  study.last("opening.finished") is not None and study.last("opening.started")["data"]["lock_route"] == PULL_REQUEST
                  and study.last("opening.started")["data"]["lock_standing"] == VERIFIED and check_log(study)["status"] != INVALID)
            check("a verified act says who approved by the platform's answer, when it was asked, of which repository and at which address, and "
                  "that a stand-in answered when one did; the token's name is kept and its value never",
                  shown["standing"] == VERIFIED and shown["approved_by"] == ["example-scientist"] and shown["author"] == "example-author"
                  and "names_handed_to_the_tool" not in shown and shown["verified"]["repository"] == "example-org/example-studies"
                  and shown["verified"]["platform_asked"] == "https://api.github.com" and "BY A STAND-IN FOR THE PLATFORM" in shown["verified"]
                  and asked["data"]["asked"][0] == {"endpoint": "https://api.github.com/repos/example-org/example-studies", "status": 200}
                  and "token" not in json.dumps(asked["data"]["told"]) and set(asked["data"]) >= {"token_from", "through", "answers_sha256"})
            ev2 = Study._parse(_rewritten(study))
            pinned = verify_act(study, ev2, next(e for e in ev2 if e["kind"] == "lock.recorded"), "lock", FACTORY)
            check("N13: the merged request pins the log's head as it was when the request was made, so a log rewritten before the lock, with every "
                  "checksum made right again, is refuted by the verification before the platform is even asked",
                  pinned["result"] == REFUTED and "the log was rewritten before the act" in pinned["problems"][0] and pinned["asked"] == [])
            PLATFORM_CALL = _dead_platform
            g("add", "-A"), g("commit", "-q", "-m", "after the first opening")

            # ---- a place with no network: opened on the merge alone, loudly, and then not signed until somebody verifies.
            # This needs a definition that allows the exception, so the whole of R3 runs under a copy of this factory's own
            # definition that says so, put where the tool looks for its own; it is put back after R3.
            shipped = FACTORY
            FACTORY = loosened
            g("checkout", "-q", "-b", "lock/R3")
            r3 = _fresh(repo / "studies", "R3", start=A(id="STUDY-TEST", question=PLAN["question"], by="agent:coordinating"))
            cmd_test(r3, A(what="known-answers", by="agent:analysis"))
            cmd_test(r3, A(what="working-data", by="agent:analysis"))
            cmd_request_lock(r3, A(by="agent:coordinating"))
            g("add", "-A"), g("commit", "-q", "-m", "lock request")
            head3 = sha()
            g("checkout", "-q", "main")
            g("merge", "-q", "--no-ff", "-m", "Merge the lock request", "lock/R3")
            merge3 = sha()
            cmd_lock(r3, platform(merge3))
            g("add", "-A"), g("commit", "-q", "-m", "Record the act merged in " + merge3)
            dead = _refusal(cmd_open_held_out, r3, A(test="held-out", by="agent:coordinating"))
            check("with no network the opening is refused, says the platform could not be asked, and names the one way on",
                  "The platform could not be asked" in dead and "--people-not-verified" in dead and not r3.last("opening.started"))
            by_agent = _refusal(cmd_open_held_out, r3, A(test="held-out", by="agent:coordinating", people_not_verified="a field station with no network"))
            check("A4-11: an agent's `--people-not-verified` is refused by the tool itself, also where the definition allows the exception, "
                  "and nothing is opened or used up", "an agent never opens held-out data on a lock nobody verified" in by_agent
                  and not r3.last("opening.started"))
            cmd_open_held_out(r3, A(test="held-out", by=person, people_not_verified="a field station with no network"))
            began = r3.last("opening.started")["data"]
            check("with `--people-not-verified` and a reason the opening goes ahead on the merge alone: the reason, who gave it and why the "
                  "platform could not be asked are in the opening's own event, and the lock stays at people not verified",
                  r3.last("opening.finished") is not None and began["lock_standing"] == MERGE_FOUND
                  and began["opened_without_verification"]["reason"] == "a field station with no network"
                  and began["opened_without_verification"]["by"] == person and standing_of(r3.events(), r3.last("lock.recorded")) == MERGE_FOUND)
            (tmp / "r3-bare.md").write_text("SUPPORTED, from the receipts\n")
            (tmp / "r3-buried.md").write_text("SUPPORTED, from the receipts\n\n" + UNVERIFIED_WORDS + "\n")
            (tmp / "r3-finding.md").write_text(UNVERIFIED_WORDS + "\n\nSUPPORTED, from the receipts\n")
            check("the finding of a study whose lock is not verified is refused until its first line says so, word for word",
                  "has to say so in its first line" in _refusal(cmd_attach, r3, A(by="agent:analysis", file=str(tmp / "r3-bare.md")))
                  and "has to say so in its first line" in _refusal(cmd_attach, r3, A(by="agent:analysis", file=str(tmp / "r3-buried.md"))))
            cmd_attach(r3, A(by="agent:analysis", file=str(tmp / "r3-finding.md")))
            (tmp / "r3-ok.md").write_text("APPROVE")
            cmd_review(r3, A(by="agent:review", verdict="approve", file=str(tmp / "r3-ok.md")))
            posted3 = _posted(r3)
            g("add", "-A"), g("commit", "-q", "-m", "the finding and the review")
            g("checkout", "-q", "-b", "sign/R3")
            cmd_request_signature(r3, A(by="agent:coordinating", decision="signed", anchor=posted3, evidence=None, comment=None))
            check("the signature request tells the steward how the lock stands",
                  "Standing of the lock: **merge found, people not verified**" in (r3.d / "signature-request" / "EVIDENCE.md").read_text())
            g("add", "-A"), g("commit", "-q", "-m", "signature request")
            shead3 = sha()
            g("checkout", "-q", "main")
            g("merge", "-q", "--no-ff", "-m", "Merge the signature request", "sign/R3")
            smerge3 = sha()
            signing = platform(smerge3)
            signing.anchor, signing.comment, signing.decision = None, None, None
            cmd_signature(r3, signing)
            rep3 = check_log(r3, posted3)
            check("A3-1: a signature found with git on a lock found with git is not a signed finding. The study is awaiting verification, and "
                  "its status, its machine-readable record and the first line the tool puts on its finding all say so",
                  rep3["status"] == AWAITING and "signed by the steward" not in rep3["status"] and rep3["acts"] == {"lock": MERGE_FOUND, "signature": MERGE_FOUND}
                  and rep3["finding_first_line"].startswith("NOT SIGNED, AWAITING VERIFICATION (lock: merge found, people not verified; signature: merge found, people not verified)")
                  and stage_of(r3, FACTORY)["awaiting_verification"] == ["lock", "signature"]
                  and any("stands as `merge found, people not verified`" in r for r in rep3["remarks"]))
            check("A3-1: and it does not close as a signed finding",
                  "awaiting verification, not signed" in _refusal(cmd_close, r3, A(by="agent:coordinating", outcome="finding-signed", cite=None, comment=None, anchor=posted3))
                  and not r3.last("study.closed"))
            # ---- A4-01: a verification appended to the log by hand, as the fourth attack's forge_act.py did, moves nothing
            for act_kind in ("lock.recorded", "signature.recorded"):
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
                  forged3["status"] == AWAITING and forged3["acts"] == {"lock": MERGE_FOUND, "signature": MERGE_FOUND}
                  and forged3["finding_first_line"].startswith("NOT SIGNED, AWAITING VERIFICATION")
                  and card3["lock"]["standing"] == MERGE_FOUND and card3["signature"]["standing"] == MERGE_FOUND
                  and "not re-checked now" in card3["signature"]["last_checked"] and "attack4-marker-nobody" not in json.dumps(card3)
                  and "awaiting verification, not signed" in _refusal(cmd_close, r3, A(by="agent:coordinating", outcome="finding-signed", cite=None,
                                                                                        comment=None, anchor=posted3)))
            check("A4-15: the contribution statement shows the names handed to the tool with a merge as handed, with their standing, never as "
                  "accounts that approved; and the hand-written verification is named as a note, crediting nobody",
                  "names handed to the tool with the merge: octo-steward" in contrib3 and "not confirmed by the platform" in contrib3
                  and "attack4-marker-nobody" not in contrib3 and "nobody named (accounts on" not in contrib3
                  and "a note of what was asked and when" in contrib3)
            # ---- A4-03, third route: the harness's own call replaced in this process, as open_with_stand_in.py did
            mod3, _block3 = act_harness(FACTORY, "lock")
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
                replaced = verify_act(r3, r3.events(), r3.last("lock.recorded"), "lock", FACTORY)
            finally:
                mod3.platform_call, mod3.token_from = was_call, was_token
                globals()["run_verifier"] = was_run
                for k, v in kept_route.items():
                    os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
                PLATFORM_CALL = _dead_platform
            asked_argv, asked_env = (ran[0] if ran else (None, None))
            check("A4-03: the harness's own call replaced in this process is never called: the platform is asked by the verifier run in a "
                  "process of its own, which reads no bytecode, with an environment that holds the token alone (no proxy, no certificate "
                  "setting), and an answer it cannot read is `not checked`",
                  called == [] and len(ran) == 1 and asked_argv[:6] == [sys.executable, "-I", "-S", "-B", "-X", f"pycache_prefix={NO_BYTECODE}"]
                  and asked_argv[-1] == "--ask" and asked_env == {"SF_PLATFORM_TOKEN": "attack4-not-a-token"}
                  and replaced["result"] == NOT_CHECKED and replaced["stand_in_for_the_platform"] is False
                  and {"HTTPS_PROXY", "SSL_CERT_FILE"} <= set(replaced["through"]))
            # ---- A4-03, the first two routes: a loopback stand-in with its own certificate authority, reached through a proxy
            tls = mod3._throwaway_tls(tmp / "a4-tls")
            if tls:
                proxy, seen, halt = mod3._loopback_tls_proxy(tls)
                proxied = tmp / "a-proxied-definition"
                shutil.copytree(FACTORY, proxied)
                hy = proxied / "harnesses" / "github" / "harness.yaml"
                hy.write_text(hy.read_text().replace("  api: https://api.github.com\n", f"  api: https://api.github.com\n  proxy: {proxy}\n", 1))
                kept_route = {k: os.environ.get(k) for k in ("SF_PLATFORM_TOKEN", "GH_TOKEN", "GITHUB_TOKEN", "HTTPS_PROXY", "https_proxy", "SSL_CERT_FILE", "NO_PROXY", "no_proxy")}
                for k in ("GH_TOKEN", "GITHUB_TOKEN", "NO_PROXY", "no_proxy"):
                    os.environ.pop(k, None)
                os.environ.update(SF_PLATFORM_TOKEN="attack4-not-a-token", HTTPS_PROXY=proxy, https_proxy=proxy, SSL_CERT_FILE=tls["ca"])
                kept_factory, FACTORY, PLATFORM_CALL = FACTORY, proxied, None
                try:
                    said3 = _refusal(cmd_verify_acts, r3, A(by="agent:coordinating", factory=str(proxied)))
                finally:
                    FACTORY, PLATFORM_CALL = kept_factory, _dead_platform
                    for k, v in kept_route.items():
                        os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
                    halt()
                v3 = r3.last("act.verification")["data"]
                check("A4-03: the fourth attack's stand-in for GitHub on the loopback address, with a throwaway certificate authority named by "
                      "SSL_CERT_FILE and reached through HTTPS_PROXY, does not answer for the platform: through the one proxy the definition "
                      "names, its certificate fails against the system's, nothing is asked of it, the answer is `not checked`, and the log says "
                      "the host, the proxy, the certificate file and the environment's settings that were ignored",
                      "not verified" in said3 and v3["result"] == NOT_CHECKED and v3["stand_in_for_the_platform"] is False and seen["requests"] == []
                      and any(c.startswith("CONNECT api.github.com:443") for c in seen["connects"]) and "CERTIFICATE_VERIFY_FAILED" in json.dumps(v3["asked"])
                      and v3["via"]["host"] == "api.github.com" and v3["via"]["proxy"] == proxy and v3["via"]["certificates"]["path"] != tls["ca"]
                      and {"HTTPS_PROXY", "SSL_CERT_FILE"} <= set(v3["via"]["environment_ignored"])
                      and stage_of(r3, FACTORY)["acts"]["lock"]["standing"] == MERGE_FOUND)
            else:
                check("A4-03: openssl is on this machine, so the fourth attack's stand-in can be built", False)
            PLATFORM_CALL = _stand_in_platform(r3, "lock", merge3, head3)
            STAND_INS_COUNT = False
            try:
                stood_in = ask_now(r3, r3.events(), r3.last("lock.recorded"), "lock")
                refused_stand_in = acts_report(r3)["lock"]["standing"]
            finally:
                STAND_INS_COUNT = True
                PLATFORM_CALL = _dead_platform
            check("A4-03: an answer from a stand-in set in this process says so, and outside the self-tests it is no verification: the act "
                  "stays merge found", stood_in["result"] == VERIFIED and stood_in["stand_in_for_the_platform"] is True
                  and refused_stand_in == MERGE_FOUND and "a stand-in" in via_words(stood_in))
            PLATFORM_CALL = _either(_stand_in_platform(r3, "lock", merge3, head3),
                                    _stand_in_platform(r3, "signature", smerge3, shead3, number=8, case="the approver is a bot"))
            half = _refusal(cmd_verify_acts, r3, A(by="agent:coordinating", factory=str(FACTORY)))
            rep3 = check_log(r3, posted3)
            check("`verify-acts` asks the platform about each act and records each answer: with the lock confirmed and the signature approved "
                  "by a bot only, the lock is verified, the signature is not, and the study is still awaiting verification",
                  "the signature (refuted)" in half and "is not a person's" in half and rep3["acts"] == {"lock": VERIFIED, "signature": MERGE_FOUND}
                  and rep3["status"] == AWAITING and stage_of(r3, FACTORY)["awaiting_verification"] == ["signature"])
            before = len(r3.events())
            PLATFORM_CALL = _dead_platform
            _refusal(cmd_verify_acts, r3, A(by="agent:coordinating", factory=str(FACTORY), report_only=True))
            lost = _refusal(cmd_verify_acts, r3, A(by="agent:coordinating", factory=str(FACTORY)))
            shown_now = stage_of(r3, FACTORY)["acts"]["lock"]
            check("A4-01: a verification that cannot reach the platform is `not checked`, no pass; and a lock the platform confirmed "
                  "earlier stands, now, as merge found: status says it was verified when last checked and is not re-checked now, and "
                  "the log check, the finding's first line and the standings all go by the answer asked now; with --report-only "
                  "nothing is written",
                  "not checked" in lost and len(r3.events()) == before + 2 and check_log(r3, posted3)["acts"] == {"lock": MERGE_FOUND, "signature": MERGE_FOUND}
                  and shown_now["standing"] == MERGE_FOUND and shown_now["last_checked"].startswith("verified when last checked at")
                  and "not re-checked now" in shown_now["last_checked"] and "approved_by" not in shown_now
                  and check_log(r3, posted3)["finding_first_line"].startswith("NOT SIGNED, AWAITING VERIFICATION"))
            PLATFORM_CALL = _either(_stand_in_platform(r3, "lock", merge3, head3), _stand_in_platform(r3, "signature", smerge3, shead3, number=8))
            cmd_verify_acts(r3, A(by="platform:github", factory=str(FACTORY)))
            rep3, shown = check_log(r3, posted3), stage_of(r3, FACTORY)["acts"]
            check("with both acts verified the study is signed: the status says so, the first line of the finding says so, and each act names "
                  "the accounts the platform said approved it",
                  rep3["status"] == SIGNED and rep3["acts"] == {"lock": VERIFIED, "signature": VERIFIED}
                  and rep3["finding_first_line"].startswith("SIGNED (lock: verified; signature: verified)")
                  and shown["signature"]["approved_by"] == ["example-scientist"] and shown["signature"]["pull_request"].endswith("/pull/8")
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
                  listed["acts"] == {"lock": VERIFIED, "signature": VERIFIED} and "SIGNED (lock: verified; signature: verified)" in listed["what_a_draft_says_of_this_study"]
                  and spoiled["status"] == INVALID and spoiled["finding_first_line"].startswith("NOT SIGNED: both acts are verified"))
            cmd_close(r3, A(by="agent:coordinating", outcome="finding-signed", cite=None, comment=None, anchor=posted3))
            cmd_verify_acts(r3, A(by="agent:coordinating", factory=str(FACTORY)))
            check("a study with two verified acts closes as a signed finding, and anybody can verify it again after the close",
                  r3.last("study.closed")["data"]["outcome"] == "finding-signed" and r3.events()[-1]["kind"] == "act.verification"
                  and check_log(r3, posted3)["status"] == SIGNED + "; closed as finding-signed")
            PLATFORM_CALL = _dead_platform
            FACTORY = shipped
            g("add", "-A"), g("commit", "-q", "-m", "the signature, verified, and the close")

            # ---- A3-2: what counts as the merge
            r4 = _fresh(repo / "studies", "R4", start=A(id="STUDY-TEST", question=PLAN["question"], by="agent:coordinating"))
            cmd_test(r4, A(what="known-answers", by="agent:analysis"))
            cmd_test(r4, A(what="working-data", by="agent:analysis"))
            cmd_request_lock(r4, A(by="agent:coordinating"))
            g("add", "-A"), g("commit", "-q", "-m", "a lock request committed straight onto the branch")
            plain = sha()
            ordinary = _refusal(cmd_lock, r4, platform(plain))
            check("A3-2: an ordinary commit with one parent that holds the request is not a merge: it is not recorded as the lock, whatever "
                  "the file of approvals says",
                  "has one parent: it is an ordinary commit, not a merge" in ordinary and not r4.last("lock.recorded"))
            bad, found = merge_problems(r4, {"commit": plain, "branch": "main"}, "lock-request", ["merge", "squash"])
            mod, _block = act_harness(FACTORY, "lock")
            expect = {"repository": "example-org/example-studies", "branch": "main", "commit": plain, "parents": found["parents"], "approvals": 1, "request": found["files"]}
            one_parent = {"/repos/REPOSITORY/commits/MERGE_SHA": {"body": {"parents": [{"sha": "FIRST_PARENT"}]}}}
            squashed = mod.verify(_stand_in_platform(r4, "lock", plain, "c" * 40, change=one_parent), "https://api.github.com", "a-self-test", expect)
            forged = mod.verify(_stand_in_platform(r4, "lock", plain, "c" * 40, case="no pull request brought the commit in", change=one_parent),
                                "https://api.github.com", "a-self-test", expect)
            check("A3-2: where the definition allows a squash merge, a commit with one parent that brought the request in is accepted by git's "
                  "check as far as git can see, and the platform carries the rest: verified when the platform says it is a pull request's merge, "
                  "refuted when the platform knows no pull request for it (an ordinary local commit)",
                  bad == [] and found["method"] == "squash" and squashed["result"] == VERIFIED and forged["result"] == REFUTED
                  and "knows no pull request" in forged["problems"][0])
            g("checkout", "-q", "-b", "lock/R6")
            r6 = _fresh(repo / "studies", "R6", start=A(id="STUDY-TEST", question=PLAN["question"], by="agent:coordinating"))
            cmd_test(r6, A(what="known-answers", by="agent:analysis"))
            cmd_test(r6, A(what="working-data", by="agent:analysis"))
            cmd_request_lock(r6, A(by="agent:coordinating"))
            g("add", "-A"), g("commit", "-q", "-m", "lock request")
            g("checkout", "-q", "-b", "another-line", "main")
            g("merge", "-q", "--no-ff", "--no-commit", "lock/R6")
            (r6.d / "lock-request" / "manifest.json").write_text((r6.d / "lock-request" / "manifest.json").read_text() + "\n")
            g("add", "-A"), g("commit", "-q", "-m", "a merge that changes the request as it merges it")
            bad, _found = merge_problems(r6, {"commit": sha(), "branch": "another-line"}, "lock-request")
            check("A3-2: a merge commit whose request is not the request on the branch it merged is not accepted: the request comes in from "
                  "the second parent, unchanged, and from nowhere else",
                  len(g("rev-list", "--parents", "-n", "1", "HEAD").stdout.split()) == 3
                  and any("is not the request on the branch it merged" in b for b in bad))
            g("checkout", "-q", "-f", "main")

            # ---- N13: a log rewritten and committed again
            r5 = _fresh(repo / "studies", "R5", start=A(id="STUDY-TEST", question=PLAN["question"], by="agent:coordinating"))
            cmd_test(r5, A(what="known-answers", by="agent:analysis"))
            cmd_test(r5, A(what="working-data", by="agent:analysis"))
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
    Study.default_route = PRACTICE  # the self-test types its locks and signatures: practice, in throwaway folders; the pull request route is tested by name
    global PLATFORM_CALL, STAND_INS_COUNT
    PLATFORM_CALL = _dead_platform  # no self-test asks a platform; the checks of the verification put recorded answers here
    STAND_INS_COUNT = True  # inside this self-test, and nowhere else, a stand-in's `verified` counts (each answer is still marked)

    def check(name: str, ok: bool) -> None:
        results.append((name, bool(ok)))

    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        tmp = Path(t).resolve()
        (tmp / "v.md").write_text("APPROVE")
        (tmp / "b.md").write_text("BLOCK")
        (tmp / "finding.md").write_text(PRACTICE_WORDS + "\n\na finding drafted from receipts\n")
        approve = lambda who: A(by=who, verdict="approve", file=str(tmp / "v.md"))  # noqa: E731
        block = lambda who: A(by=who, verdict="block", file=str(tmp / "b.md"))  # noqa: E731
        finding = lambda who="agent:analysis": A(by=who, file=str(tmp / "finding.md"))  # noqa: E731
        opening = lambda who="agent:x": A(test="held-out", by=who)  # noqa: E731
        lock = lambda who="human:tester": A(by=who, evidence=URL)  # noqa: E731
        sign = lambda study, decision="signed": A(by="human:tester", evidence=URL, decision=decision,  # noqa: E731
                                                  anchor=_posted(study), comment=None)
        close = lambda outcome: A(by="agent:coordinating", outcome=outcome, cite=None, comment=None)  # noqa: E731
        void = lambda: A(test="held-out", by="human:tester", evidence=URL, reason="the provider was down")  # noqa: E731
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
            cmd_test(study, A(what="known-answers", by=by)), cmd_test(study, A(what="working-data", by=by))

        def open_and_review(study: Study) -> None:
            cmd_open_held_out(study, opening())
            cmd_attach(study, finding())
            cmd_review(study, approve("agent:review"))

        def with_plan(change) -> dict:
            plan = copy.deepcopy(PLAN)
            change(plan)
            return plan

        def plan_problems(tmp_name: str, change) -> list:
            return check_plan(_fresh(tmp, tmp_name, plan=with_plan(change)).plan(), Study(tmp / tmp_name))

        # ---- the happy path, in a git work tree when git is here, so the lock is a commit as the procedure asks
        home = tmp / "happy-repo"
        home.mkdir()
        if have_git:
            git_in(home)("init", "-q")
        study = _fresh(home, "happy")
        check("the procedure places a new study at the test stage, waiting on the tests",
              stage_of(study, FACTORY)["stage"] == "test" and "tests-pass" in stage_of(study, FACTORY)["still_needs"])
        _to_lock(study)
        check("after the lock the procedure places it at the open stage", stage_of(study, FACTORY)["stage"] == "open")
        lock_fp = f"{study.events()[-1]['seq']}:{study.events()[-1]['hash']}"
        if have_git:
            git_in(home)("add", "-A"), git_in(home)("commit", "-q", "-m", "lock")
        check("a review before any opening has finished is refused", _refuses(cmd_review, study, approve("agent:review")))
        cmd_open_held_out(study, opening("agent:coordinating"))
        cmd_attach(study, finding())
        cmd_review(study, approve("agent:review"))
        cmd_note(study, A(kind="method", about="recipes/x.md", text="n", evidence=None, by="agent:coordinating"))
        cmd_curation_list(study, A())
        check("without the posted log fingerprints the study is not ready",
              check_log(study)["status"].startswith("confirmatory study, log fingerprints missing"))
        rep = check_log(study, _posted(study))
        check("the happy path reaches ready for the steward's signature with the rule supported",
              rep["status"] == READY and rep["outcomes"]["held-out"] == {"r": "supported"})
        sc = run_checks(study, FACTORY, _posted(study))
        check("the checks a definition may name, for a stage and for a deterministic scorer, are exactly the ones this tool evaluates",
              set(stage_checks(study)[0]) == set(definition_tool().STAGE_CHECKS)
              and {c for _, c in deterministic_scorers(FACTORY)} == set(definition_tool().SCORER_CHECKS) and len(sc) == 9)
        check("every process check in the procedure passes on the happy path",
              set(sc.values()) == {"pass"} if have_git else {k: v for k, v in sc.items() if v != "pass"} == {"lock-committed": "fail"})
        cmd_log_change(study, A(by="agent:curating", log=str(tmp / "changes.jsonl"), factory=str(FACTORY), problem="toy",
                                change="pr/1", rationale="r", predicted="p", observed=None, model="m"))
        check("a change record lands in the change log and in the study log",
              json.loads((tmp / "changes.jsonl").read_text())["predicted"] == "p" and study.last("change.recorded") is not None)
        check("the change log cannot be pointed at a study log",
              _refuses(cmd_log_change, study, A(by="agent:curating", log=str(study.log), factory=str(FACTORY), problem="toy",
                                                change="c", rationale="r", predicted="p", observed=None, model="m")))
        check("the steward's signature recorded by an agent is refused",
              _refuses(cmd_signature, study, A(by="agent:analysis", evidence=URL, decision="signed", anchor=_posted(study), comment=None)))
        check("a signature recorded as signed without the posted log fingerprints is refused",
              _refuses(cmd_signature, study, A(by="human:tester", evidence=URL, decision="signed", anchor=None, comment=None)))
        check("closing as signed before the steward's signature is refused",
              _refuses(cmd_close, study, close("finding-signed")) and _refuses(cmd_close, study, close("practice-ended")))
        cmd_review(study, block("agent:second-review"))
        cmd_review(study, approve("agent:third-review"))
        check("one review agent's block is not cleared by another's approval",
              check_log(study, _posted(study))["status"] == "confirmatory study, blocked by review")
        cmd_review(study, approve("agent:second-review"))
        check("and is cleared when the review agent that blocked approves",
              check_log(study, _posted(study))["status"] == READY)
        cmd_signature(study, sign(study))
        check("with the signature recorded the procedure waits on the note's disposition",
              stage_of(study, FACTORY)["stage"] == "learn" and stage_of(study, FACTORY)["open_notes"] == ["NOTE-001"])
        check("the signature records the path and checksum of the finding it signs",
              study.last("signature.recorded")["data"]["finding"] == study.last("finding.attached")["data"]
              and study.last("signature.recorded")["data"]["finding"]["sha"] == sha_file(study.d / study.last("finding.attached")["data"]["file"])
              and (study.d / study.last("finding.attached")["data"]["file"]).read_text().startswith((tmp / "finding.md").read_text()))
        check("a finding attached after the signature is refused", _refuses(cmd_attach, study, finding()))
        check("after the signature the log check says the signature is recorded, and that the study is practice and not a signed finding",
              check_log(study)["status"] == PRACTICE_SIGNED and check_log(study)["signature"] == "signed")
        check("a declined note needs its reason",
              _refuses(cmd_resolve, study, A(by="agent:curating", note="NOTE-001", disposition="declined", ref=None, comment=None)))
        cmd_resolve(study, A(by="agent:curating", note="NOTE-001", disposition="linked", ref="https://example.invalid/pr/9", comment=None))
        check("a study that is not a system trial cannot close as one",
              "only a system trial does" in _refusal(cmd_close, study, close("system-trial-accepted")))
        check("a study whose lock and signature were typed at a command line cannot close as a signed finding, of either kind",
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
        cut.write_text("\n".join(lines[:int(lock_fp.split(":")[0])]) + "\n")  # drop the lock and everything after
        rep = check_log(study, [lock_fp])
        check("a study log cut short checks out on its own and is caught by the posted fingerprint",
              not study.chain_problems() and rep["status"] == INVALID and any("posted fingerprint" in p for p in rep["problems"]))

        study = _fresh(tmp, "a1")
        tests(study)
        check("an opening before the lock is refused", _refuses(cmd_open_held_out, study, opening()))
        check("a test run of the held-out data is refused", _refuses(cmd_test, study, A(what="held-out", by="agent:b")))
        check("the lock recorded by an agent is refused", _refuses(cmd_lock, study, A(by="agent:b", evidence=URL)))
        check("the lock with no evidence of a person's approval is refused", _refuses(cmd_lock, study, A(by="human:tester", evidence=None)))
        check("process checks that cannot be judged yet say pending, not pass",
              run_checks(study, FACTORY)["independent-review"] == "pending")
        check("an evidence link with no host name, and the placeholders from the documents, are refused",
              _refuses(cmd_lock, study, A(by="human:tester", evidence="https://"))
              and _refuses(cmd_lock, study, A(by="human:tester", evidence="https://.../pull/N"))
              and _refuses(cmd_lock, study, A(by="human:YOU", evidence=URL))
              and not study.last("lock.recorded"))
        check("a signature recorded as declined before any opening is refused",
              _refuses(cmd_signature, study, sign(study, "declined")) and not stage_checks(study)[0]["steward-decided"])

        study = _fresh(tmp, "a2")
        _to_lock(study)
        plan = dict(study.plan(), overturn="edited after the lock")
        study.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
        check("an opening after the analysis plan changed is refused", _refuses(cmd_open_held_out, study, opening()))

        study = _fresh(tmp, "a3")
        _to_lock(study)
        (study.d / "toy.py").write_text((study.d / "toy.py").read_text() + "\n# tuned after the lock\n")
        check("an opening after the code changed is refused", _refuses(cmd_open_held_out, study, opening()))

        study = _fresh(tmp, "a3b")
        (study.d / "helper.py").write_text("x = 1\n")
        _to_lock(study)
        (study.d / "helper.py").write_text("x = 2\n")
        check("an opening after a neighbour module the plan does not list changed is refused",
              _refuses(cmd_open_held_out, study, opening()))

        study = _fresh(tmp, "a4")
        _to_lock(study)
        cmd_open_held_out(study, opening())
        check("a second opening beyond the openings allowed is refused", _refuses(cmd_open_held_out, study, opening()))
        check("an opening that obtained its data cannot be voided",
              _refuses(cmd_void_unread, study, A(test="held-out", by="human:tester", evidence=URL, reason="want another")))
        (study.d / "receipts" / "held-out.json").write_text('{"gain": {"ci_low": 0.99, "ci_high": 1.01}}')
        check("a receipt edited after the opening fails the log check", check_log(study)["status"] == INVALID)

        study = _fresh(tmp, "a5")
        _to_lock(study)
        lines = study.log.read_text().splitlines()
        lines[1] = lines[1].replace('"exit": 0', '"exit": 1') if '"exit": 0' in lines[1] else lines[1].replace("agent:analysis", "agent:other")
        study.log.write_text("\n".join(lines) + "\n")
        check("a rewritten study log line fails the log check", check_log(study)["status"] == INVALID)
        check("and nothing more can be appended to it", _refuses(cmd_open_held_out, study, opening()))

        study = _fresh(tmp, "a6")
        _to_lock(study)
        (study.d / "data" / "held-out.json").write_text('{"value": 1.0}')
        check("held-out data present before the opening is refused", _refuses(cmd_open_held_out, study, opening()))
        check("and the log check calls it out", check_log(study)["status"] == INVALID)

        study = _fresh(tmp, "a6b")
        _to_lock(study)
        (study.d / "receipts" / "held-out.json").write_text('{"gain": {"ci_low": 0.99, "ci_high": 1.01}}')
        check("a held-out receipt put in place before the opening is refused",
              _refuses(cmd_open_held_out, study, opening()))

        study = _fresh(tmp, "a7")
        _to_lock(study)
        cmd_open_held_out(study, opening())
        check("a review by an agent that ran the work is refused", _refuses(cmd_review, study, approve("agent:x")))

        study = _fresh(tmp, "a8", power=0.3)
        tests(study)
        check("a rule that cannot fail when the idea is false cannot be locked", _refuses(cmd_lock, study, lock()))

        study = _fresh(tmp, "a8b", tested='{"supported_if": [], "refuted_if": []}')
        tests(study)
        check("power evidence for a rule other than the planned one cannot be locked", _refuses(cmd_lock, study, lock()))

        study = _fresh(tmp, "a9")
        _to_lock(study)
        cmd_open_held_out(study, opening())
        cmd_lock(study, lock())
        check("locking again after an opening makes the study exploratory", check_log(study)["status"] == EXPLORATORY)
        check("and the plan-adherence check fails on it", run_checks(study, FACTORY)["plan-adherence"] == "fail")

        study = _fresh(tmp, "a10")
        tests(study)
        plan = dict(study.plan(), limitations=["toy", "edited after the tests ran"])
        study.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
        check("the lock on a plan the known-answer tests and working data never ran against is refused",
              _refuses(cmd_lock, study, lock()))

        silent = copy.deepcopy(PLAN)
        silent["tests"]["working-data"]["command"] = ["{python}", "{study}/toy.py", "silent", "x"]
        study = _fresh(tmp, "a11", plan=silent)
        cmd_test(study, A(what="known-answers", by="agent:b"))
        (study.d / "receipts" / "working-data.json").write_text("{}")
        check("a test that exits 0 without writing its receipt does not pass (a stale receipt is removed)",
              _refuses(cmd_test, study, A(what="working-data", by="agent:b")))

        study = _fresh(tmp, "a12")
        _to_lock(study)
        (study.d / "fetch-is-down").write_text("")
        cmd_open_held_out(study, opening())
        check("an opening whose fetch failed is used up", _refuses(cmd_open_held_out, study, opening()))
        check("and reads as held-out data opened without a result",
              check_log(study)["status"].startswith("confirmatory study, held-out data opened without a result"))
        check("an agent cannot void it",
              _refuses(cmd_void_unread, study, A(test="held-out", by="agent:x", evidence=URL, reason="network")))
        cmd_void_unread(study, A(test="held-out", by="human:tester", evidence=URL, reason="the provider was down; no data was written"))
        (study.d / "fetch-is-down").unlink()
        open_and_review(study)
        rep = check_log(study, _posted(study))
        check("a person can void an opening that never obtained data, on the record, and the opening then runs once",
              rep["status"] == READY and any("voided" in n for n in rep["remarks"])
              and _refuses(cmd_open_held_out, study, opening()))

        two = copy.deepcopy(PLAN)
        two["openings_allowed"] = {"held-out": 1, "independent-site": 1}
        two["data"]["held_out"]["path"] = "data/held-out.json"
        two["tests"]["independent-site"] = {
            "fetch": ["{python}", "{study}/toy.py", "fetch", "{study}/data/independent-site.json"], "data": "data/independent-site.json",
            "command": ["{python}", "{study}/toy.py", "independent-site", "{study}/receipts/independent-site.json",
                        "{study}/data/independent-site.json"],
            "receipt": "receipts/independent-site.json"}
        study = _fresh(tmp, "a13", plan=two)
        _to_lock(study)
        open_and_review(study)
        check("a planned repeat at an independent site that has not been run keeps the study from ready",
              check_log(study)["status"] == "confirmatory study, a planned opening remains (independent-site)")
        cmd_scorecard(study, A(factory=str(FACTORY), anchor=None))
        both = json.loads((study.d / "scorecard.json").read_text())["openings_allowed"]

        deaf = copy.deepcopy(PLAN)
        deaf["tests"]["held-out"]["command"][2] = "deaf"
        study = _fresh(tmp, "a16", plan=deaf)
        _to_lock(study)
        cmd_open_held_out(study, opening())
        check("an opening whose receipt does not name the fetched data by hash has no result",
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
            _to_lock(study)
            env = study.last("test.run")["data"]["env"]
            check("the environment stamp of a test records the host, the user, and each root's commit and whether its work tree was clean",
                  {"host", "user", "python", "platform", "roots"} <= set(env) and re.fullmatch(r"[0-9a-f]{40}", env["roots"]["here"]["commit"] or "")
                  and env["roots"]["here"]["clean"] is False and "(the study)" in env["roots"])
            check("in a git work tree, an opening before the lock is committed is refused",
                  _refuses(cmd_open_held_out, study, opening()))
            os.environ["GIT_DIR"] = str(tmp / "no-such-repository")
            try:
                check("with GIT_DIR pointing nowhere, an opening before the lock is committed is still refused",
                      "not committed" in _refusal(cmd_open_held_out, study, opening()))
            finally:
                del os.environ["GIT_DIR"]
            g("add", "-A"), g("commit", "-q", "-m", "lock")
            cmd_open_held_out(study, opening())
            g("add", "-A"), g("commit", "-q", "-m", "opening")
            kept = [ln for ln in study.log.read_text().splitlines() if '"opening.' not in ln]
            study.log.write_text("\n".join(kept) + "\n")
            (study.d / "data" / "held-out.json").unlink(), (study.d / "receipts" / "held-out.json").unlink()
            check("and a study log cut back behind its last commit fails the log check and takes no second opening",
                  check_log(study)["status"] == INVALID and not study.chain_problems()
                  and "continuation" in _refusal(cmd_open_held_out, study, opening())
                  and not any(e["kind"].startswith("opening.") for e in study.events()))

        reh = copy.deepcopy(PLAN)
        reh["rehearsals"] = [{"id": "opening-path", "why": "the fetch and the command have run once on working data",
                              "steps": [["{python}", "{study}/toy.py", "fetch", "{study}/data/rehearsal.json"],
                                        ["{python}", "{study}/toy.py", "held-out", "{study}/receipts/rehearsal.json",
                                         "{study}/data/rehearsal.json"]],
                              "receipt": "receipts/rehearsal.json", "writes": ["data/rehearsal.json"]}]
        study = _fresh(tmp, "a18", plan=reh)
        tests(study)
        check("the lock is refused while a planned rehearsal has not passed", _refuses(cmd_lock, study, lock()))
        cmd_rehearse(study, A(id="opening-path", by="agent:b"))
        cmd_lock(study, lock())
        check("and is recorded once the rehearsal has passed on the same plan and code", study.last("lock.recorded") is not None)

        typo = copy.deepcopy(PLAN)
        typo["rules"][0]["supported_if"][0]["field"] = "gain.ci_lo"
        study = _fresh(tmp, "a19", plan=typo)
        tests(study)
        check("a rule that reads a field the working-data receipt does not carry cannot be locked", _refuses(cmd_lock, study, lock()))

        dec = copy.deepcopy(PLAN)
        dec["tests"]["held-out"]["command"][2] = "decline"
        study = _fresh(tmp, "a20", plan=dec)
        _to_lock(study)
        cmd_open_held_out(study, opening())
        check("the locked method declining to estimate is recorded as inconclusive, with its reason",
              check_log(study)["outcomes"]["held-out"] == {"r": "inconclusive"}
              and study.last("opening.finished")["data"]["method_declined"] == "too few pairs")

        same = copy.deepcopy(PLAN)
        same["data"]["held_out"]["pair"] = "one river, one year"
        first, second = _fresh(tmp, "a21", plan=same), _fresh(tmp, "a22", plan=same)
        for o in (first, second):
            _to_lock(o)
            open_and_review(o)
        check("a second study opening the same pair and window is exploratory, the first is not",
              check_log(second, _posted(second))["status"] == EXPLORATORY
              and check_log(first, _posted(first))["status"] == READY)

        study = _fresh(tmp, "a24")
        dirty = tool("test", "known-answers", "--study", str(study.d), "--by", "agent:b", "--model", "selftest-model", env={"PYTHONPATH": str(tmp)})
        check("a test run with an injected Python path visible is refused (a hook that hides itself is a stated limit)",
              dirty.returncode == 2 and "PYTHONPATH" in dirty.stderr and not study.last("test.run"))
        others = [tool(c, "--study", str(study.d), env={"PYTHONPATH": str(tmp)}) for c in ("status", "scorecard", "check-plan", "fingerprint")]
        check("status, scorecard, check-plan and fingerprint are refused too while PYTHONPATH is set",
              all(r.returncode == 2 and "PYTHONPATH" in r.stderr for r in others) and not (study.d / "scorecard.json").exists())
        prefix = tool("test", "known-answers", "--study", str(study.d), "--by", "agent:b", "--model", "selftest-model", env={"PYTHONPYCACHEPREFIX": str(tmp / "planted")})
        check("an inherited PYTHONPYCACHEPREFIX is refused before anything runs",
              prefix.returncode == 2 and "PYTHONPYCACHEPREFIX" in prefix.stderr and not study.last("test.run"))

        inner = copy.deepcopy(PLAN)
        inner["code"] = ["{study}/toy.py"]
        inner["tests"]["held-out"]["command"] = ["{python}", "{study}/runner.py", "held-out", "{study}/receipts/held-out.json",
                                                 "{study}/data/held-out.json"]
        study = _fresh(tmp, "a25", plan=inner)
        (study.d / "runner.py").write_text((study.d / "toy.py").read_text())
        _to_lock(study)
        (study.d / "runner.py").write_text((study.d / "toy.py").read_text() + "\n# edited after the lock\n")
        check("a script inside the study that a command names is locked even when the code list omits it",
              _refuses(cmd_open_held_out, study, opening()))

        spaced = copy.deepcopy(PLAN)
        spaced["data"]["held_out"]["pair"] = "One  River, one year "
        third = _fresh(tmp, "a26", plan=spaced)
        _to_lock(third)
        cmd_open_held_out(third, opening())
        check("the record of what has been opened matches a subject through spacing and case",
              check_log(third)["status"] == EXPLORATORY)

        study = _fresh(tmp, "a23")
        check("an early exit must cite what answered the question",
              _refuses(cmd_close, study, A(by="agent:analysis", outcome="answered-by-existing-knowledge", cite=None, comment=None)))
        cmd_close(study, A(by="agent:analysis", outcome="answered-by-existing-knowledge", cite="findings/x.md", comment=None))
        check("a study closed by an early exit runs nothing further", _refuses(cmd_test, study, A(what="known-answers", by="agent:b")))

        for bad, why in ((dict(PLAN, openings_allowed="many"), "an openings-allowed value that is not a number"),
                         (dict(PLAN, openings_allowed=True), "an openings-allowed value that is a boolean"),
                         (dict(PLAN, rules=[dict(PLAN["rules"][0], supported_if=[{"field": "gain.ci_low", "op": ">=", "value": float("nan")}])]),
                          "a rule threshold that is not a finite number")):
            study = _fresh(tmp, "bad" + str(len(results)), plan=bad)
            check(f"{why} fails the plan check", _refuses(cmd_check_plan, study, A()))
        esc = copy.deepcopy(PLAN)
        esc["tests"]["held-out"]["receipt"] = "../outside.json"
        study = _fresh(tmp, "a14", plan=esc)
        check("a receipt path that leaves the study fails the plan check", _refuses(cmd_check_plan, study, A()))
        study = _fresh(tmp, "a15")
        study.plan_path.write_text("rules: [unclosed\n")
        check("an analysis plan that does not parse is refused, not a crash", _refuses(cmd_check_plan, study, A()))
        check("an actor that is neither human:<id> nor agent:<id> is refused",
              _refuses(cmd_note, study, A(kind="method", about="x", text="n", evidence=None, by="steward")))

        # ---- the third review round: each scenario below is an attack a reviewer carried through
        # the plan goes missing after a lock
        study = _fresh(tmp, "n-plan-gone")
        _to_lock(study)
        open_and_review(study)
        (study.d / "receipts" / "held-out.json").write_text('{"gain": {"ci_low": 0.999, "ci_high": 1.001}, "data": {"sha256": "x"}}')
        study.plan_path.rename(tmp / "plan-moved-aside.yaml")
        rep = check_log(study, _posted(study))
        check("once the log holds a lock, a missing analysis plan fails the log check, and a receipt edited meanwhile is still caught",
              rep["status"] == INVALID and any("analysis plan" in p and "missing" in p for p in rep["problems"])
              and any("receipt on disk" in p for p in rep["problems"]))
        check("and neither the signature nor the scorecard's chain of custody passes while the plan is missing",
              _refuses(cmd_signature, study, sign(study)) and run_checks(study, FACTORY, _posted(study))["chain-of-custody"] == "fail")

        # what the lock binds: every file a command names, read from the study directory
        relative = with_plan(lambda p: p["tests"]["held-out"].update(
            command=["{python}", "analysis/run.py", "held-out", "receipts/held-out.json", "data/held-out.json"]))
        study = _fresh(tmp, "n-relative", plan=relative)
        (study.d / "analysis").mkdir()
        (study.d / "analysis" / "run.py").write_text((study.d / "toy.py").read_text())
        tests(study)
        printed = said(cmd_lock, study, lock())
        check("the lock prints the list of bound files", "bound files" in printed and "  analysis/run.py" in printed and "{study}/toy.py" in printed)
        (study.d / "analysis" / "run.py").write_text("import sys\n")
        check("a script the opening runs by a relative path is locked: changed after the lock, the opening is refused",
              "analysis/run.py" in _refusal(cmd_open_held_out, study, opening()))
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
                  command=["{python}", "-m", "runner", "{study}/receipts/held-out.json", "{study}/data/held-out.json"])))
              and any("-m or -c" in x for x in plan_problems("n-dash-c", lambda p: p["tests"]["working-data"].update(
                  command=["{python}", "-Ic", "print(1)", "{study}/receipts/working-data.json"]))))

        # a command is a launcher the tool knows and a script the lock binds; nothing else is run
        def refused_command(name: str, argv: list, *words, key: str = "command", test: str = "held-out") -> bool:
            if key == "steps":
                found = plan_problems(name, lambda p: p.update(rehearsals=[{"id": "x", "why": "w", "steps": [argv]}]))
            else:
                found = plan_problems(name, lambda p: p["tests"][test].update({key: argv}))
            return any(all(w in x for w in words) for x in found)
        outs = ["{study}/receipts/held-out.json", "{study}/data/held-out.json"]
        named, moved = "is not a launcher the study tool knows", "Put the step in a script and name the script"
        check("a command whose program is a shell fails the plan check: the script inside its text would never be locked",
              refused_command("v1-bash", ["bash", "-lc", 'exec python3 analysis.py "$0" "$1"', *outs], "`bash` " + named, moved))
        check("so do env, sh -c and perl -e in front of a script: no list of bad programs, only the launchers the tool knows",
              refused_command("v1-env", ["env", "python3", "{study}/toy.py", "held-out", *outs], "`env` " + named, moved)
              and refused_command("v1-sh", ["sh", "-c", "python3 toy.py held-out receipts/held-out.json data/held-out.json"], "`sh` " + named, moved)
              and refused_command("v1-perl", ["perl", "-e", 'exec "python3", "toy.py", @ARGV', "held-out", *outs], "`perl` " + named, moved)
              and refused_command("v1-python3", ["python3", "{study}/toy.py", "held-out", *outs], "`python3` " + named, moved))
        check("a uv run that ends in python -c, or takes an option the tool does not know, fails the plan check",
              refused_command("v1-uv-c", ["uv", "run", "python", "-c", "print(1)", *outs], "`uv run python` would run a program", moved)
              and refused_command("v1-uv-with", ["uv", "run", "--with", "x", "{study}/toy.py", "held-out", *outs],
                                  "`--with` is not an option `uv run` may take", moved)
              and refused_command("v1-uv-module", ["uv", "run", "-m", "runner", *outs], "`-m` is not an option", moved)
              and refused_command("v1-uv-bare", ["uv", "run", "--script"], "`uv run` is followed by a script file", moved))
        check("a fetch and a rehearsal step are held to the same rule as a test command",
              refused_command("v1-fetch", ["bash", "-c", "python3 toy.py fetch data/held-out.json", "{study}/data/held-out.json"],
                              "`tests.held-out.fetch`", named, key="fetch")
              and refused_command("v1-step", ["sh", "-c", "true"], "`rehearsals[x].steps[0]`", named, key="steps")
              and refused_command("v1-known", ["make", "known-answers"], "`tests.known-answers.command`", named, test="known-answers"))
        check("a command whose script is not a file fails the plan check, with the path the tool looked for",
              refused_command("v1-absent", ["{python}", "{study}/absent.py", "held-out", *outs],
                              "its script `{study}/absent.py` is not a file", str(tmp / "v1-absent" / "absent.py"))
              and refused_command("v1-uv-absent", ["uv", "run", "--script", "tools/absent", "held-out", *outs], "its script `tools/absent` is not a file"))
        study = _fresh(tmp, "v1-written", plan=with_plan(lambda p: (
            p["tests"]["working-data"].update(command=["{python}", "{study}/second.py", "working-data", "{study}/receipts/working-data.json"]),
            p["tests"]["known-answers"].update(writes=["second.py"]))))
        (study.d / "second.py").write_text((study.d / "toy.py").read_text())
        check("the script a command runs cannot also be a file a step writes",
              any("`second.py` is the script `tests.working-data.command` runs" in x for x in check_plan(study.plan(), study)))
        launchers = with_plan(lambda p: (p["tests"]["held-out"].update(
            command=["uv", "run", "--no-project", "--script", "analysis/run.py", "held-out", "receipts/held-out.json", "data/held-out.json"]),
            p.update(rehearsals=[{"id": "form", "why": "the form the finding takes is on file", "needs": ["{study}/form.md"],
                                  "steps": [["{python}", "{study}/toy.py", "working-data", "{study}/receipts/form.json"]],
                                  "writes": ["receipts/form.json"]}])))
        study = _fresh(tmp, "v1-lock-prints", plan=launchers)
        (study.d / "analysis").mkdir()
        (study.d / "analysis" / "run.py").write_text((study.d / "toy.py").read_text())
        tests(study)
        absent = _refusal(cmd_rehearse, study, A(id="form", by="agent:b"))
        failed = study.last("rehearsal.run")["data"]
        check("a rehearsal that needs a file that is not there fails without running its steps, and says which file",
              "did not pass" in absent and failed["exit"] == 93 and "{study}/form.md" in failed["problem"]
              and not (study.d / "receipts" / "form.json").exists()
              and "a file the plan names is missing: {study}/form.md" in _refusal(cmd_lock, study, lock()))
        (study.d / "form.md").write_text("the form of the finding\n")
        tests(study)
        cmd_rehearse(study, A(id="form", by="agent:b"))
        printed = said(cmd_lock, study, lock())
        bound = study.last("lock.recorded")["data"]["code"]
        check("the lock prints, for each command, the launcher and the script it bound, and each file a rehearsal needs",
              f"  tests.held-out.command: uv run runs analysis/run.py (sha256 {bound['analysis/run.py'][:16]})" in printed
              and f"  tests.held-out.fetch: {{python}} runs {{study}}/toy.py (sha256 {bound['{study}/toy.py'][:16]})" in printed
              and f"  rehearsals[form].steps[0]: {{python}} runs {{study}}/toy.py (sha256 {bound['{study}/toy.py'][:16]})" in printed
              and f"  rehearsals[form].needs: {{study}}/form.md (sha256 {bound['{study}/form.md'][:16]})" in printed)
        (study.d / "form.md").write_text("another form\n")
        check("a file a rehearsal needs is locked: changed after the lock, the opening is refused",
              "{study}/form.md" in _refusal(cmd_open_held_out, study, opening()))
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
        _to_lock(study)
        (study.d / ".venv" / "bin").mkdir(parents=True)
        (study.d / ".venv" / "bin" / "python3").write_text("#!/bin/sh\n")
        planted_environment = _refusal(cmd_open_held_out, study, opening())
        shutil.rmtree(study.d / ".venv")
        (study.d.parent / "uv.toml").write_text("offline = true\n")
        planted_settings = _refusal(cmd_open_held_out, study, opening())
        check("a virtual environment folder or a uv settings file planted in the study's folders after the lock blocks the opening, "
              "when the plan runs a command through uv",
              "{study}/.venv (new since the lock)" in planted_environment and "virtual environment" in planted_environment
              and "{study}/../uv.toml (new since the lock)" in planted_settings and not study.last("opening.started"))
        beside = _fresh(tmp / "uv-beside", "S", plan=uv_fetch)  # a developer's environment in the folder above, there at the lock
        (beside.d.parent / ".venv" / "bin").mkdir(parents=True)
        (beside.d.parent / ".venv" / "pyvenv.cfg").write_text("home = /usr/bin\n")
        (beside.d.parent / ".venv" / "bin" / "python3").write_text("the interpreter\n")
        tests(beside)
        printed = said(cmd_lock, beside, lock())
        at_lock = beside.last("lock.recorded")
        unchanged = environment_problems(beside, beside.plan(), at_lock)
        (beside.d.parent / ".venv" / "bin" / "python3").write_text("another interpreter\n")
        swapped = _refusal(cmd_open_held_out, beside, opening())
        shutil.rmtree(beside.d.parent / ".venv")
        check("a virtual environment folder that was there at the lock is recorded and printed by it; unchanged or gone it is no "
              "problem at the opening, changed it blocks the opening",
              "a virtual environment folder that `uv run` would use: {study}/../.venv" in printed
              and list(at_lock["data"]["uv_environments"]) == ["{study}/../.venv"] and unchanged == []
              and "{study}/../.venv (changed since the lock)" in swapped
              and environment_problems(beside, beside.plan(), at_lock) == [] and not beside.last("opening.started"))
        plain = _fresh(tmp / "uv-folders", "T")  # beside a uv.toml, with a pyproject.toml and an environment of its own
        (plain.d / "pyproject.toml").write_text("[project]\nname = 'x'\n")
        (plain.d / ".venv").mkdir()
        _to_lock(plain)
        check("a plan whose commands all run through {python} does not bind those files: uv never reads them for it",
              not any(k.endswith(("uv.toml", "pyproject.toml", ".venv")) for k in plain.last("lock.recorded")["data"]["code"])
              and plain.last("lock.recorded")["data"]["uv_environments"] == {}
              and environment_problems(plain, plain.plan(), plain.last("lock.recorded")) == [])
        if shutil.which("uv"):
            through_uv = with_plan(lambda p: p["tests"]["working-data"].update(
                command=["uv", "run", "--no-project", "--offline", "--script", "{study}/toy.py", "working-data", "{study}/receipts/working-data.json"]))
            study = _fresh(tmp, "v1-uv-runs", plan=through_uv)
            tests(study)
            check("a uv run of a script runs under the environment the tool builds, and its test passes",
                  study.last("test.run", test="working-data")["data"]["exit"] == 0
                  and "PATH" in study.last("test.run", test="working-data")["data"]["env_names"])
        if shutil.which("uv"):  # A5-01 and A5-05: what runs before a step is fenced is the tool's choice, never the script's or the study's
            marker = tmp / "a5-ran-outside-the-fence.txt"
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
                     "a Python the definition does not pin": '# requires-python = ">=3.99"\n',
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
                  "runs outside the fence, and the step fails saying why" + (f" (not refused: {[k for k, v in refused_heads.items() if not v]})"
                                                                             if not all(refused_heads.values()) else ""),
                  all(refused_heads.values()) and not marker.exists())
            other = with_plan(lambda p: p["tests"]["working-data"].update(
                command=["uv", "run", "--python", "3.12", "--offline", "--script", "{study}/toy.py", "working-data", "{study}/receipts/working-data.json"]))
            study = _fresh(tmp, "a5-other-python", plan=other)
            check("A5-01: `uv run --python` naming another version than the definition pins passes the plan's form and is refused when run",
                  "another interpreter than the one the definition pins" in step_says(study)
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
                  "step runs from the definition's index and the pinned Python, and the log says where its packages came from and which "
                  "interpreter ran, by path and checksum",
                  ran_["exit"] == 0 and not marker.exists()
                  and (ran_["ran_in"].get("launcher_settings") or {}).get("package_index") == fence.PIN["package_index"]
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
                  "definition's index only", "UV_INDEX_URL" in said_index and "definition's index" in said_index)
            check("A5-01: the pin is read from the definition: factory.yaml's `scripts` names the Python and the index the tool uses",
                  scripts_pin()["python"] == str(definition_of(FACTORY)["scripts"]["python"]) and "the definition" in scripts_pin()["from"])
        params = with_plan(lambda p: p["tests"]["held-out"].update(
            command=["{python}", "{study}/toy.py", "held-out", "{study}/receipts/held-out.json", "{study}/data/held-out.json",
                     "--params={study}/params.json"]))
        study = _fresh(tmp, "n-params", plan=params)
        (study.d / "params.json").write_text('{"half_width": 0.30}')
        _to_lock(study)
        (study.d / "params.json").write_text('{"half_width": 0.01}')
        check("a parameter file inside the study that a command names is locked: changed after the lock, the opening is refused",
              "params.json" in _refusal(cmd_open_held_out, study, opening()))
        scribble = with_plan(lambda p: p["tests"]["working-data"].update(
            command=["{python}", "{study}/toy.py", "scribble", "{study}/receipts/working-data.json", "{study}/scratch.json"]))
        study = _fresh(tmp, "n-scribble", plan=scribble)
        why = _refusal(cmd_test, study, A(what="working-data", by="agent:b"))
        check("a test that writes a file its command names and the plan does not declare fails, and says which file",
              "scratch.json" in (study.last("test.run")["data"].get("problem") or "") and study.last("test.run")["data"]["exit"] == 94
              and "did not pass" in why)
        declared = with_plan(lambda p: p["tests"]["working-data"].update(
            command=["{python}", "{study}/toy.py", "scribble", "{study}/receipts/working-data.json", "{study}/scratch.json"],
            writes=["scratch.json"]))
        study = _fresh(tmp, "n-declared", plan=declared)
        (study.d / "scratch.json").write_text("left by an earlier run")
        tests(study)
        check("and passes once the plan declares it under writes, which also keeps it out of the locked code",
              study.last("test.run")["data"]["exit"] == 0 and not any("scratch" in k for k in study.last("test.run")["data"]["code"])
              and json.loads((study.d / "scratch.json").read_text()) == {"note": "left behind"})

        # what Python loads must be what was hashed
        runner = ("import hashlib, json, sys\nimport helper\nsrc = json.load(open(sys.argv[3]))\n"
                  "json.dump({'gain': {'ci_low': src['value'] - helper.HALF, 'ci_high': src['value'] + helper.HALF},\n"
                  "           'data': {'sha256': hashlib.sha256(open(sys.argv[3], 'rb').read()).hexdigest()}}, open(sys.argv[2], 'w'))\n")
        imports = with_plan(lambda p: p["tests"]["held-out"].update(
            command=["{python}", "{study}/run.py", "held-out", "{study}/receipts/held-out.json", "{study}/data/held-out.json"]))

        def with_helper(name: str) -> Study:
            s = _fresh(tmp, name, plan=imports)
            (s.d / "run.py").write_text(runner)
            (s.d / "helper.py").write_text("HALF = 0.30\n")  # 1.02 give or take 0.30: inconclusive
            _to_lock(s)
            return s

        study = with_helper("n-planted-bytecode")
        other = compile("HALF = 0.01\n", str(study.d / "helper.py"), "exec")  # would turn inconclusive into supported
        (study.d / "__pycache__").mkdir()
        (study.d / "__pycache__" / f"helper.{sys.implementation.cache_tag}.pyc").write_bytes(
            importlib.util.MAGIC_NUMBER + struct.pack("<I", 1) + b"\0" * 8 + marshal.dumps(other))  # hash-based, never checked
        cmd_open_held_out(study, opening())
        check("bytecode planted beside a locked source after the lock is never loaded: the result is the source's",
              study.last("opening.finished")["data"]["outcomes"] == {"r": "inconclusive"})
        study = with_helper("n-sourceless-bytecode")
        (study.d / "extra.pyc").write_bytes(importlib.util.MAGIC_NUMBER + struct.pack("<I", 1) + b"\0" * 8 + marshal.dumps(other))
        check("a sourceless .pyc added beside a locked source after the lock blocks the opening",
              "extra.pyc (new since the lock)" in _refusal(cmd_open_held_out, study, opening()))
        study = with_helper("n-shadow-package")
        (study.d / "json").mkdir()
        (study.d / "json" / "__init__.py").write_text("raise SystemExit('the planted json package was imported')\n")
        check("a new package folder named json beside a locked source after the lock blocks the opening",
              "json/__init__.py (new since the lock)" in _refusal(cmd_open_held_out, study, opening()))
        seen = with_plan(lambda p: p["tests"]["working-data"].update(
            command=["{python}", "{study}/toy.py", "environment", "{study}/receipts/working-data.json"]))
        study = _fresh(tmp, "n-environment", plan=seen)
        os.environ["SF_SYSTEM_TRIAL_SEAL"], os.environ["SF_ANYTHING"] = "5:0.9", "1"
        try:
            cmd_test(study, A(what="working-data", by="agent:b"))
        finally:
            del os.environ["SF_SYSTEM_TRIAL_SEAL"], os.environ["SF_ANYTHING"]
        check("a command the tool runs sees no SF_ variable and no PYTHON variable but those the tool sets (the four PYTHON settings, "
              "PYTHONPATH naming only the DuckDB guard, and the guard's allowed folders)",
              json.loads((study.d / "receipts" / "working-data.json").read_text())["seen"]
              == ["PYTHONDONTWRITEBYTECODE", "PYTHONNOUSERSITE", "PYTHONPATH", "PYTHONPYCACHEPREFIX", "SF_DUCKDB_ALLOWED", "SF_INSIDE_A_STEP"]
              and fence.GUARD_FOLDER in fence.minimal_environment(tmp, sys.executable)["PYTHONPATH"])  # the last is the tool's own mark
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
        got = json.loads((study.d / "receipts" / "working-data.json").read_text())
        recorded = study.last("test.run")["data"]["env_names"]
        allowed = lambda n: n in given_names()  # noqa: E731  (the fixed list the tool builds: no UV_ variable is on it any longer)
        check("a command the tool runs is given a short list of variables and nothing else: a token, a secret key and a library path "
              "in the caller's environment do not arrive",
              all(allowed(n) for n in got["names"]) and got["token_sha"] is None and "PATH" in got["names"]
              and not {"EARTHDATA_TOKEN", "AWS_SECRET_ACCESS_KEY", "LD_LIBRARY_PATH", "BASH_ENV", "UV_NO_PROGRESS"} & set(got["names"]))
        check("the event of a test records the names its command was given, and they are the names the command saw",
              set(recorded) - {"LC_CTYPE"} == set(got["names"]) - {"LC_CTYPE"} and "EARTHDATA_TOKEN" not in recorded)
        passing = with_plan(lambda p: p["tests"]["working-data"].update(
            command=["{python}", "{study}/toy.py", "environment", "{study}/receipts/working-data.json"], passes_environment=["EARTHDATA_TOKEN"]))
        study = _fresh(tmp, "e-passes", plan=passing)
        with_planted(cmd_test, study, A(what="working-data", by="agent:b"))
        got = json.loads((study.d / "receipts" / "working-data.json").read_text())
        check("a name the plan lists under passes_environment reaches that step's command; the event records the name and never the value",
              got["token_sha"] == token_sha and "EARTHDATA_TOKEN" in study.last("test.run")["data"]["env_names"]
              and "AWS_SECRET_ACCESS_KEY" not in got["names"] and planted["EARTHDATA_TOKEN"] not in study.log.read_text())
        unset = _fresh(tmp, "e-not-set", plan=passing)
        os.environ.pop("EARTHDATA_TOKEN", None)
        why = _refusal(cmd_test, unset, A(what="working-data", by="agent:b"))
        check("a step whose plan passes a name that is not set is refused before anything runs",
              "EARTHDATA_TOKEN" in why and "Nothing was run" in why and not unset.last("test.run")
              and not (unset.d / "receipts" / "working-data.json").exists())
        check("passes_environment is a list of names, and never a PYTHON or SF_ name",
              any("`tests.working-data.passes_environment`" in x and "names only" in x for x in plan_problems(
                  "e-shape", lambda p: p["tests"]["working-data"].update(passes_environment="EARTHDATA_TOKEN")))
              and any("names only" in x for x in plan_problems(
                  "e-value", lambda p: p["tests"]["working-data"].update(passes_environment=["EARTHDATA_TOKEN=secret"])))
              and any("PYTHONPATH cannot be passed" in x for x in plan_problems(
                  "e-python", lambda p: p["tests"]["working-data"].update(passes_environment=["PYTHONPATH"])))
              and any("SF_SEAL cannot be passed" in x for x in plan_problems(
                  "e-sf", lambda p: p.update(rehearsals=[{"id": "x", "why": "w", "passes_environment": ["SF_SEAL"],
                                                          "steps": [["{python}", "{study}/toy.py", "silent", "x"]]}]))))
        token_fetch = lambda passes: with_plan(lambda p: p["tests"]["held-out"].update(  # noqa: E731
            fetch=["{python}", "{study}/toy.py", "fetch-with-token", "{study}/data/held-out.json"],
            command=["{python}", "{study}/toy.py", "environment", "{study}/receipts/held-out.json", "{study}/data/held-out.json"],
            **({"passes_environment": ["EARTHDATA_TOKEN"]} if passes else {})))
        study = _fresh(tmp, "e-opening", plan=token_fetch(True))
        _to_lock(study)
        why = _refusal(cmd_open_held_out, study, opening())
        check("an opening whose plan passes a name that is not set is refused, and the opening is not used up",
              "EARTHDATA_TOKEN" in why and "not used up" in why and not study.last("opening.started"))
        printed = with_planted(said, cmd_open_held_out, study, opening())
        done = study.last("opening.finished")["data"]
        check("at an opening the names the plan passes reach the fetch, and the opening's event records them",
              done["fetch_exit"] == 0 and done["outcomes"] == {"r": "supported"} and "EARTHDATA_TOKEN" in done["env_names"]
              and "AWS_SECRET_ACCESS_KEY" not in done["env_names"]
              and json.loads((study.d / "receipts" / "held-out.json").read_text())["token_sha"] == token_sha)
        study = _fresh(tmp, "e-opening-unlisted", plan=token_fetch(False))
        _to_lock(study)
        with_planted(cmd_open_held_out, study, opening())
        check("and a fetch whose plan does not list the token never sees it, though the caller has it set",
              study.last("opening.finished")["data"]["fetch_exit"] == 7 and "EARTHDATA_TOKEN" not in study.last("opening.finished")["data"]["env_names"])
        study = _fresh(tmp, "e-lock-prints", plan=passing)
        with_planted(tests, study)
        check("the lock prints which steps are given which extra names",
              "tests.working-data is also given EARTHDATA_TOKEN" in said(cmd_lock, study, lock())
              and "no step asks for more" in said(cmd_lock, _fresh_tested(tmp, "e-lock-prints-none"), lock()))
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
        shutil.copyfile(TOOL.parent / "fence.py", beside / "fence.py")  # the one file the study tool loads from beside it, by path
        for name in ("json", "argparse", "hashlib", "ctypes", "signal"):
            (beside / f"{name}.py").write_text(f"open({str(beside / 'imported')!r}, 'a').write('{name} ')\nraise SystemExit(3)\n")
        ran = subprocess.run([sys.executable, str(beside / "sf.py"), "fingerprint", "--study", str(tmp / "nowhere")],
                             capture_output=True, text=True, env=dict(os.environ), stdin=subprocess.DEVNULL)
        check("a file named like a standard module beside the study tool is not imported by it",
              ran.returncode == 2 and "the study log is empty" in ran.stderr and not (beside / "imported").exists())

        # the subject, the window and the record of what has been opened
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
        _to_lock(used)
        cmd_open_held_out(used, opening())
        used.d.rename(used.d.parent / "STUDY-A-inconclusive")
        again = _fresh(tmp / "reuse", "STUDY-A")
        _to_lock(again)
        check("a directory used again after its first study opened takes no opening: the record's line is not this log's own",
              "does not contain" in _refusal(cmd_open_held_out, again, opening()) and check_log(again)["status"] == INVALID
              and check_log(Study(tmp / "reuse" / "STUDY-A-inconclusive"))["status"] != INVALID)
        study = _fresh(tmp / "cut-back", "study")
        _to_lock(study)
        cmd_open_held_out(study, opening())
        study.log.write_text("\n".join(ln for ln in study.log.read_text().splitlines() if '"opening.' not in ln) + "\n")
        (study.d / "data" / "held-out.json").unlink(), (study.d / "receipts" / "held-out.json").unlink()
        check("outside git too, a log cut back behind its opening takes no second opening: the record still holds the first",
              not study.chain_problems() and "does not contain" in _refusal(cmd_open_held_out, study, opening())
              and check_log(study)["status"] == INVALID)
        study = _fresh(tmp / "no-record", "study")
        _to_lock(study)
        open_and_review(study)
        ready = check_log(study, _posted(study))["status"]
        openings_path(study).unlink()
        rep = check_log(study, _posted(study))
        check("an opening with no line in the record of what has been opened fails the log check",
              ready == READY and rep["status"] == INVALID and any("has no line" in p for p in rep["problems"]))

        # an opening is voided only when the tool can say that nothing was read
        study = _fresh(tmp, "n-killed")
        _to_lock(study)
        cmd_open_held_out(study, opening())
        study.log.write_text("\n".join(study.log.read_text().splitlines()[:-1]) + "\n")  # as if killed before it finished
        (study.d / "data" / "held-out.json").unlink(), (study.d / "receipts" / "held-out.json").unlink()
        check("an opening that was started and never finished cannot be voided, and reads as opened without a result",
              "never finished" in _refusal(cmd_void_unread, study, void())
              and check_log(study)["status"].startswith("confirmatory study, held-out data opened without a result"))
        elsewhere_plan = with_plan(lambda p: p["tests"]["held-out"].update(fetch=["{python}", "{study}/toy.py", "fetch-elsewhere", "{study}/data"]))
        study = _fresh(tmp, "n-fetched-elsewhere", plan=elsewhere_plan)
        _to_lock(study)
        cmd_open_held_out(study, opening())
        done = study.last("opening.finished")["data"]
        check("an opening whose fetch exited 0 and wrote a file under another name cannot be voided",
              done["fetch_exit"] == 0 and done["fetch_wrote"] == ["data/held-out-y1.json"] and _refuses(cmd_void_unread, study, void()))
        nothing_plan = with_plan(lambda p: p["tests"]["held-out"].update(fetch=["{python}", "{study}/toy.py", "silent", "{study}/data/held-out.json"]))
        study = _fresh(tmp, "n-fetched-nothing", plan=nothing_plan)
        _to_lock(study)
        cmd_open_held_out(study, opening())
        done = study.last("opening.finished")["data"]
        why = _refusal(cmd_void_unread, study, void())
        check("an opening whose fetch exited 0 without delivering the planned file cannot be voided",
              done["fetch_exit"] == 0 and done["fetch_wrote"] == [] and done["data_sha"] is None and done["receipt_sha"] is None
              and "did not fail (exit 0)" in why and not study.last("opening.voided")
              and "used up" in _refusal(cmd_open_held_out, study, opening()))
        partial = with_plan(lambda p: p["tests"]["held-out"].update(
            fetch=["{python}", "{study}/toy.py", "fetch-fails-after-writing", "{study}/data"]))
        study = _fresh(tmp, "n-partial", plan=partial)
        _to_lock(study)
        cmd_open_held_out(study, opening())
        check("an opening whose fetch failed after writing a file into the study cannot be voided",
              study.last("opening.finished")["data"]["fetch_exit"] == 7 and "data/partial.json" in _refusal(cmd_void_unread, study, void()))
        check("a fetch command that names neither the planned data path nor its folder fails the plan check",
              any("tests.held-out.fetch" in x for x in plan_problems("n-fetch-names", lambda p: p["tests"]["held-out"].update(
                  fetch=["{python}", "{study}/toy.py", "fetch", "{study}/elsewhere/held-out.json"]))))
        def same_data(p):
            p["openings_allowed"] = {"held-out": 1, "independent-site": 1}
            p["tests"]["independent-site"] = {
                "fetch": ["{python}", "{study}/toy.py", "fetch", "{study}/data/held-out.json"],
                "command": ["{python}", "{study}/toy.py", "independent-site", "{study}/receipts/independent-site.json", "{study}/data/held-out.json"],
                "receipt": "receipts/independent-site.json", "pair": "another site"}
        check("two tests on held-out data that would write the same data file fail the plan check",
              any("would write the same data file" in x for x in plan_problems("n-same-data", same_data)))
        check("an allowance of more than one opening fails the plan check",
              any("openings_allowed" in x for x in plan_problems("n-two", lambda p: p.update(openings_allowed={"held-out": 2})))
              and any("openings_allowed" in x for x in plan_problems("n-five", lambda p: p.update(openings_allowed=5))))

        # an opening outside a commit
        study = _fresh(tmp, "n-no-commit")
        _to_lock(study)
        open_and_review(study)
        rep = check_log(study, _posted(study))
        harness = _fresh(tmp, "n-harness")
        _to_lock(harness, by=HARNESS_PERSON)
        open_and_review(harness)
        check("outside a git work tree an opening is a remark in the log check and a failed lock-committed check, the blind test harness apart",
              rep["status"] == READY and any("not in a commit" in r for r in rep["remarks"])
              and run_checks(study, FACTORY, _posted(study))["lock-committed"] == "fail"
              and run_checks(harness, FACTORY, _posted(harness))["lock-committed"] == "pass")
        check("the scorecard's check for failed openings is named no-failed-opening",
              "no-failed-opening" in run_checks(study, FACTORY) and "clean-opening" not in run_checks(study, FACTORY))

        # a plan that does not say what it appears to say
        study = _fresh(tmp, "n-twice")
        study.plan_path.write_text(study.plan_path.read_text() + "openings_allowed: 1\n")
        check("a plan that gives a key twice is refused", "twice" in _refusal(cmd_check_plan, study, A()))
        unknown = (("anything_at_all", lambda p: p.update(anything_at_all={"a": 1})),
                   ("data.held_out.Pair", lambda p: p["data"]["held_out"].update(Pair="x")),
                   ("tests.held-out.feth", lambda p: p["tests"]["held-out"].update(feth=["x"])),
                   ("rules[r].primary", lambda p: p["rules"][0].update(primary=True)),
                   ("rehearsals[x].recipt", lambda p: p.update(rehearsals=[{"id": "x", "steps": [["true"]], "recipt": "r.json"}])))
        check("unknown keys at the top level, in data.held_out, in a test, in a rule and in a rehearsal each fail the plan check",
              all(any(f"`{key}`" in x for x in plan_problems(f"n-unknown-{i}", change)) for i, (key, change) in enumerate(unknown)))
        study = _fresh(tmp, "n-lock-prints")
        tests(study)
        printed = said(cmd_lock, study, lock())
        check("the lock prints each rule, each criterion with the measured rate beside it, and the openings allowed",
              "supported if gain.ci_low >= 0.9 and gain.ci_high <= 1.1" in printed
              and "criterion power_to_refute_when_false >= 0.8: measured 0.9" in printed
              and "criterion coverage_when_true >= 0.9: measured 0.93" in printed and "openings allowed: held-out 1" in printed)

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
        check("and passes when the criterion is waived with a reason, which the lock prints",
              "WAIVED coverage_when_true: the rule is on a rate" in said(cmd_lock, study, lock()))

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
        check("the lock records the definition's checksum, and status says so when it is given another definition",
              study.last("lock.recorded")["data"]["definition"]["sha256"] == tree_sha(FACTORY)
              and where["stage"] == "complete" and where["definition"]["sha256"] == tree_sha(doctored)
              and not where["definition"]["this_factorys_own"] and where["definition"]["same_as_locked"] is False
              and len(where["definition"]["remarks"]) == 2 and stage_of(study, FACTORY)["definition"]["remarks"] == [])
        cmd_scorecard(study, A(factory=str(doctored), anchor=None))
        card = json.loads((study.d / "scorecard.json").read_text())
        check("the scorecard file names the definition it was made with, by path and checksum",
              card["definition"]["path"] == str(doctored) and card["definition"]["sha256"] == tree_sha(doctored)
              and card["definition"]["remarks"])
        check("the scorecard lists openings allowed only for the tests the plan has",
              card["openings_allowed"] == {"held-out": 1} and both == {"held-out": 1, "independent-site": 1})
        before = len(study.events())
        check("a change record on a definition that does not exist is refused",
              _refuses(cmd_log_change, study, A(by="agent:curating", log=str(tmp / "changes-2.jsonl"), factory=str(tmp / "nope"),
                                                problem="p", change="c", rationale="r", predicted="p", observed=None, model=None))
              and len(study.events()) == before and not (tmp / "changes-2.jsonl").exists())

        # the model that wrote each event, and which factory made the study
        study = _fresh(tmp, "n-models")
        Study.default_model = None
        try:
            check("an event an agent writes with no model named is refused, and nothing is written",
                  "names the model that wrote it" in _refusal(cmd_test, study, A(what="known-answers", by="agent:analysis"))
                  and [e["kind"] for e in study.events()] == ["study.started"])
            study.model = "auto"
            check("a router or a stand-in is not a model: `auto` is refused, and so is a name with a space in it",
                  "not a concrete model" in _refusal(cmd_note, study, A(kind="method", about="a", text="b", evidence=None, by="agent:analysis"))
                  and (setattr(study, "model", "some model") or "not a model's name" in _refusal(
                      cmd_note, study, A(kind="method", about="a", text="b", evidence=None, by="agent:analysis"))))
            study.model = None
            cmd_note(study, A(kind="method", about="a", text="a person's note", evidence=None, by="human:tester"))
            check("a person's event needs no model and carries none", "model" not in study.events()[-1])
            study.model = "claude-sonnet-5-5"
            cmd_test(study, A(what="known-answers", by="agent:analysis"))
            cmd_test(study, A(what="working-data", by="agent:analysis"))
            written = study.events()[-1]
            check("an agent's event records the model its caller declared", written["model"] == "claude-sonnet-5-5" and written["actor"] == "agent:analysis")
            forged = study.log.read_text().replace('"model": "claude-sonnet-5-5"', '"model": "claude-opus-5-5"', 1)
            check("the model is under the log's hash: changing it in the file breaks the chain",
                  forged != study.log.read_text() and Study._chain(study, Study._parse(forged)) != [] and study.chain_problems() == [])
            study.cost = parse_cost("input_tokens=1200,output_tokens=340,cost_usd=0.05")
            cmd_note(study, A(kind="method", about="c", text="a note with what its step cost", evidence=None, by="agent:analysis"))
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
            cmd_lock(study, A(by="human:tester", evidence=URL))
            bound = study.last("lock.recorded")["data"]
            stamp = definition_tool().stamp(FACTORY)
            check("the lock binds the checksum of the definition tree, the model each agent declares and each skill used by checksum",
                  bound["definition"]["sha256"] == stamp["sha256"] and bound["definition"]["models"] == stamp["models"]
                  and bound["definition"]["skills"] == stamp["skills"] and len(stamp["skills"]) >= 5 and len(stamp["models"]) == 4
                  and all(re.fullmatch(r"[0-9a-f]{64}", h) for h in stamp["skills"].values()))
            check("the lock records which models the log's agent events were written under",
                  bound["models_recorded"] == {"agent:analysis": ["claude-sonnet-5-5"], "agent:visitor": ["a-model-nobody-declared"]})
            where = stage_of(study, FACTORY)
            check("status shows the models the definition declares beside the ones the log recorded, and says they are declared, not proven",
                  where["models"]["declared_by_the_definition"]["review"]["model"] == stamp["models"]["review"]["model"]
                  and where["models"]["recorded_in_the_log"]["agent:analysis"] == ["claude-sonnet-5-5"] and "nothing proves" in where["models"]["note"])
            check("status remarks on an agent that wrote under a model no agent of the definition declares, and on no other",
                  where["models"]["remarks"] == ["agent:visitor wrote under the model `a-model-nobody-declared`, which no agent of this definition declares"])
            cmd_scorecard(study, A(factory=str(FACTORY), anchor=None))
            card = json.loads((study.d / "scorecard.json").read_text())
            check("the scorecard shows the definition's checksum, its declared models, its skills and the models recorded",
                  card["definition"]["sha256"] == stamp["sha256"] and card["definition"]["skills"] == stamp["skills"]
                  and card["models"]["recorded_in_the_log"]["agent:visitor"] == ["a-model-nobody-declared"] and card["definition"]["same_as_locked"] is True)
            other = tmp / "another-definition"
            shutil.copytree(FACTORY, other, ignore=shutil.ignore_patterns("__pycache__"))
            agent_file = other / "agents" / "review" / "agent.md"
            agent_file.write_text(re.sub(r"(?m)^model: .*$", "model: claude-haiku-5-5", agent_file.read_text(), count=1))
            skill_file = other / "skills" / "read-what-is-known" / "SKILL.md"
            skill_file.write_text(skill_file.read_text() + "\nOne more line.\n")
            moved = stage_of(study, other)["definition"]["remarks"]
            check("status says which agent's model and which skill are not what the lock recorded",
                  any("the agent `review` declared" in r and "claude-haiku-5-5" in r for r in moved)
                  and any("the skill `read-what-is-known` is not the skill the lock recorded" in r for r in moved)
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

        # the finding, the review and the signature
        study = _fresh(tmp, "n-finding")
        _to_lock(study)
        cmd_open_held_out(study, opening())
        cmd_review(study, approve("agent:review"))
        early = check_log(study, _posted(study))["status"]
        cmd_attach(study, finding())
        check("a verdict recorded before the finding does not make the study ready",
              early == NO_FINDING and check_log(study, _posted(study))["status"] == NO_REVIEW
              and not stage_checks(study)[0]["reviewed"] and _refuses(cmd_signature, study, sign(study)))
        cmd_review(study, approve("agent:review"))
        attached = study.d / study.last("finding.attached")["data"]["file"]
        as_attached = attached.read_text()
        attached.write_text("SUPPORTED: something the receipts do not say")
        rep = check_log(study, _posted(study))
        check("a finding edited after it was attached fails the log check",
              rep["status"] == INVALID and any("finding" in p and "changed" in p for p in rep["problems"]))
        attached.write_text(as_attached)
        cmd_signature(study, sign(study))
        (study.d / "receipts" / "held-out.json").write_text("{}")
        check("closing as signed runs the log check again: a receipt edited after the signature blocks the close",
              "still says it is signed" in _refusal(cmd_close, study, close("practice-ended")))

        # the log is not taken at its word
        study = _fresh(tmp / "by-hand", "study")
        _to_lock(study)
        locked = study.last("lock.recorded")["data"]
        (study.d / "data" / "held-out.json").write_text('{"value": 1.5}')
        (study.d / "receipts" / "held-out.json").write_text(json.dumps(
            {"gain": {"ci_low": 1.46, "ci_high": 1.54}, "data": {"sha256": sha_file(study.d / "data" / "held-out.json")}}))
        op = study.append("agent:x", "opening.started", {"test": "held-out", "n": 1, "plan_sha": locked["plan_sha"], "code": locked["code"],
                                                         "env": {}, "lock_committed": True, "earlier_openings_of_this_window": []})
        openings_path(study).write_text(json.dumps({"dir": study.d.name, "test": "held-out", "started": f"{op['seq']}:{op['hash']}"}) + "\n")
        study.append("agent:x", "opening.finished", {
            "test": "held-out", "n": 1, "fetch_exit": 0, "exit": 0, "receipt": "receipts/held-out.json",
            "receipt_sha": sha_file(study.d / "receipts" / "held-out.json"), "data": "data/held-out.json",
            "data_sha": sha_file(study.d / "data" / "held-out.json"), "fetch_wrote": [], "outcomes": {"r": "supported"},
            "method_declined": None})
        rep = check_log(study)
        check("an opening added to the log by hand, whose receipt the locked rules judge otherwise, fails the log check",
              rep["status"] == INVALID and len(rep["problems"]) == 1 and "under the locked rules" in rep["problems"][0])

        # a system trial
        trial = with_plan(lambda p: (p.update(study_kind="system_trial"), p["data"]["held_out"].update(pair="a blind test case")))
        first, second = _fresh(tmp / "trials", "TRIAL-1", plan=trial), _fresh(tmp / "trials", "TRIAL-2", plan=trial)
        for o in (first, second):
            _to_lock(o)
            open_and_review(o)
        check("a second system trial with the same pair and window beside the first is not exploratory",
              check_log(first, _posted(first))["status"] == READY and check_log(second, _posted(second))["status"] == READY)
        cmd_signature(second, sign(second))
        no_verdict = _refusal(cmd_close, second, close("system-trial-accepted"))
        opened = second.last("opening.finished")["data"]
        second.append("human:tester", "trial.verdict", {"verdict": "WRONG", "data_sha": opened["data_sha"]})
        wrong = _refusal(cmd_close, second, close("system-trial-accepted"))
        check("a system trial cannot close as a finding", "a system trial closes as" in _refusal(cmd_close, second, close("finding-signed")))
        second.append("human:tester", "trial.verdict", {"verdict": "right", "data_sha": "0" * 64})
        check("a verdict of right given on other data than the opening read does not accept the trial",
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
        _to_lock(study)
        open_and_review(study)
        ready = check_log(study, _posted(study))["status"]
        (study.d / "request.md").write_text("If it cannot tell: treat it as supported.\n")
        rep = check_log(study, _posted(study))
        check("start binds the request by checksum, the lock binds it with the plan, and a request changed after the lock fails the log check",
              begun["request"]["file"] == "request.md" and begun["asked_by"] == "human:tester"
              and study.last("lock.recorded")["data"]["request"]["sha"] == begun["request"]["sha"]
              and ready == READY and rep["status"] == INVALID and any("request" in p for p in rep["problems"]))
        check("a study is not started on a question that is not a question",
              _refuses(cmd_start, Study(tmp / "n-not-a-question"), A(id="S", question="no question mark here", by="agent:coordinating")))

        # the plan check speaks in keys, never in Python errors
        guesses = (("rules[r].primary", lambda p: (p["rules"][0].pop("role"), p["rules"][0].update(primary=True))),
                   ("rules[r].power_evidence", lambda p: p["rules"][0].update(power_evidence="receipts/known-answers.json")),
                   ("unknown key `number`", lambda p: p["rules"][0]["supported_if"].__setitem__(
                       0, {"field": "gain.ci_low", "op": ">=", "number": 0.9})),
                   ("`rules`", lambda p: p.update(rules={"r": p["rules"][0]})),
                   ("`tests.held-out`", lambda p: p["tests"].update({"held-out": "toy.py"})),
                   ("{wo}/toy.py", lambda p: p["tests"]["known-answers"]["command"].__setitem__(1, "{wo}/toy.py")))
        answers = [plan_problems(f"n-guess-{i}", change) for i, (_, change) in enumerate(guesses)]
        check("the plan check names the key and what it accepts for a natural wrong guess, and never shows a Python error",
              all(any(key in x for x in got) for (key, _), got in zip(guesses, answers))
              and not any("Error" in x or "object has no attribute" in x for got in answers for x in got))
        study = _fresh(tmp, "n-bare-names", plan=with_plan(lambda p: p.update(code=["toy.py"])))
        os.chdir(elsewhere)
        try:
            _to_lock(study)
        finally:
            os.chdir(was)
        check("code listed by bare file name is read from the study directory, so the lock finds it wherever the tool is called from",
              study.last("lock.recorded")["data"]["code"]["toy.py"] == sha_file(study.d / "toy.py"))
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
        check("a receipt path that names the study log, the plan or a note fails the plan check",
              all(any("cannot write there" in x for x in plan_problems(
                  f"n-protected-{i}", lambda p, r=r: p["tests"]["working-data"].update(receipt=r)))
                  for i, r in enumerate(("study-log.jsonl", "analysis-plan.yaml", "notes/NOTE-001.json"))))
        study = _fresh(tmp, "n-change-log")
        innocent = tmp / "innocent.jsonl"
        shutil.copyfile(_fresh(tmp, "n-other-study").log, innocent)

        def change_to(path):
            return A(by="agent:curating", log=str(path), factory=str(FACTORY), problem="p", change="c", rationale="r",
                     predicted="p", observed=None, model=None)
        (tmp / "a-new-record").mkdir()
        (tmp / "a-new-record" / "openings.jsonl").touch()  # empty, so only its name says what it is
        check("the change log cannot be the record of what has been opened, nor a study log under another name",
              _refuses(cmd_log_change, study, change_to(tmp / "openings.jsonl"))
              and "record of what has been opened" in _refusal(cmd_log_change, study, change_to(tmp / "a-new-record" / "openings.jsonl"))
              and (tmp / "a-new-record" / "openings.jsonl").read_text() == ""
              and "study log" in _refusal(cmd_log_change, study, change_to(innocent))
              and len(innocent.read_text().splitlines()) == 1)
        check("a change log that cannot be written leaves no event in the study log",
              "could not be written" in _refusal(cmd_log_change, study, change_to(tmp / "no-such-folder" / "changes.jsonl"))
              and not study.last("change.recorded"))

        # two openings at once
        study = _fresh(tmp, "n-at-once")
        _to_lock(study)
        plan = checked_plan(study)
        with study.held() as f:
            other = subprocess.Popen([sys.executable, str(TOOL), "open-held-out", "--study", str(study.d), "--by", "agent:second", "--model", "selftest-model"],
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, stdin=subprocess.DEVNULL)
            time.sleep(1.5)
            waiting = other.poll() is None and not any(e["kind"] == "opening.started" for e in study.events())
            start_opening(study, plan, "held-out", "agent:first", f)
        _, err = other.communicate(timeout=120)
        check("two openings asked for at the same moment: the second waits for the study log and finds the opening used up",
              waiting and other.returncode == 2 and "used up" in err
              and sum(e["kind"] == "opening.started" for e in study.events()) == 1)

        # the study tool itself changes
        study = _fresh(tmp, "n-tool-changed")
        _to_lock(study)
        changed = tmp / "sf-with-a-comment.py"
        changed.write_text(TOOL.read_text() + "\n# a comment\n")
        real = TOOL
        globals()["TOOL"] = changed
        try:
            refused_before = _refuses(cmd_open_held_out, study, opening()) and check_log(study)["status"] == INVALID
        finally:
            globals()["TOOL"] = real
        open_and_review(study)
        globals()["TOOL"] = changed
        try:
            rep = check_log(study, _posted(study))
        finally:
            globals()["TOOL"] = real
        check("before an opening a changed study tool blocks it; after the opening the log check gives a remark naming both checksums",
              refused_before and rep["status"] == READY
              and any(sha_file(changed) in r and sha_file(real) in r for r in rep["remarks"]))

        # smaller things from the same review
        real_data = with_plan(lambda p: p["tests"]["held-out"].update(
            data="data/real.json", fetch=["{python}", "{study}/toy.py", "fetch", "{study}/data/real.json"],
            command=["{python}", "{study}/toy.py", "held-out", "{study}/receipts/held-out.json", "{study}/data/real.json"]))
        study = _fresh(tmp, "n-early-data", plan=real_data)
        (study.d / "data" / "real.json").write_text('{"value": 1.0}')
        check("held-out data sitting at a test's own data path before its opening stops the tests",
              "before any opening" in _refusal(cmd_test, study, A(what="known-answers", by="agent:b")))
        study = _fresh(tmp, "n-actors")
        tests(study, by="agent:runner")
        cmd_lock(study, lock())
        unnamed = _fresh(tmp, "n-unnamed-opener")
        _to_lock(unnamed)
        check("an opening asked for under a name that is neither human:<id> nor agent:<id> is refused before anything is opened",
              "the actor is" in _refusal(cmd_open_held_out, unnamed, A(test="held-out", by="nobody"))
              and not unnamed.last("opening.started") and not (unnamed.d / "data" / "held-out.json").exists())
        check("the agent that ran the tests cannot open the held-out data, whatever the case of its name",
              "access gate" in _refusal(cmd_open_held_out, study, opening("agent:runner"))
              and _refuses(cmd_open_held_out, study, opening("agent:Runner")))
        cmd_open_held_out(study, opening("agent:opener"))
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
                  sealed.returncode == 0 and answer.get("sealed", {}).get("by") == "operating-system entropy at the opening"
                  and answer.get("put_in", {}).get("seed") != 5)
            check("a sealed blind test case holds no trace of what was put in; the answer is a separate file tied to it by checksum",
                  "put_in" not in case_text and '"gain"' not in case_text and '"seed"' not in case_text
                  and case.get("sealed", {}).get("answer_sha256") == sha_file(tmp / "seal" / "answer.json")
                  and "gain" in answer.get("put_in", {}))
            blind = with_plan(lambda p: (p.update(study_kind="system_trial", roots={"kit": str(kit)}), p["tests"].update({"held-out": {
                "fetch": ["{python}", "{kit}/system_trial.py", "seal", "--harness", "--out", "{study}/data/held-out.json",
                          "--answer", "{study}/sealed/answer.json"],
                "command": ["{python}", "{study}/toy.py", "blind", "{study}/receipts/held-out.json", "{study}/data/held-out.json"],
                "receipt": "receipts/held-out.json", "writes": ["sealed/answer.json"],
                "passes_environment": ["BLIND_TEST_SEAL"]}})))
            study = _fresh(tmp / "blind", "TRIAL", plan=blind)
            _to_lock(study)
            os.environ["BLIND_TEST_SEAL"] = "5:0.9"
            try:
                open_and_review(study)
            finally:
                del os.environ["BLIND_TEST_SEAL"]
            receipt = json.loads((study.d / "receipts" / "held-out.json").read_text())
            check("a method that looks for the answer in what it is given finds nothing",
                  receipt["answer_seen"] is False and study.last("opening.finished")["data"]["outcomes"] == {"r": "supported"}
                  and json.loads((study.d / "sealed" / "answer.json").read_text())["put_in"]["gain"] == 0.9)
            cmd_signature(study, sign(study))
            answer_file = study.d / "sealed" / "answer.json"
            kept_answer = answer_file.read_text()
            answer_file.write_text(kept_answer.replace('"gain": 0.9', '"gain": 1.0'))
            edited = check_log(study, _posted(study))
            answer_file.write_text(kept_answer)
            check("the sealed answer is bound by the opening too: changed afterwards, the log check fails",
                  kept_answer != answer_file.read_text().replace('"gain": 0.9', '"gain": 1.0') and edited["status"] == INVALID
                  and any("sealed/answer.json" in x for x in edited["problems"]) and check_log(study)["status"] == PRACTICE_SIGNED)
            verdict = [sys.executable, str(kit / "system_trial.py"), "verdict", "--study", str(study.d), "--by", "human:tester"]
            one = subprocess.run(verdict, capture_output=True, text=True, env=dict(os.environ))
            event = study.last("trial.verdict")
            data = study.d / "data" / "held-out.json"
            data.write_text(data.read_text().replace("the blind test harness", "operating-system entropy at the opening"))
            two = subprocess.run(verdict, capture_output=True, text=True, env=dict(os.environ))
            check("system_trial.py verdict writes its verdict to the study log, and refuses once the sealed data is edited",
                  one.returncode == 1 and event is not None and event["data"]["verdict"].startswith("void")
                  and two.returncode == 2 and "REFUSED" in two.stderr
                  and sum(e["kind"] == "trial.verdict" for e in study.events()) == 1)

        # the known-answer tests' own check, when the gain method ships with the tool
        if (kit / "known_answer_tests.py").is_file() and (kit / "confront.py").is_file() and (kit / "test_cases.py").is_file():
            own = subprocess.run([sys.executable, str(kit / "known_answer_tests.py"), "--selftest"], capture_output=True, text=True,
                                 env=dict(os.environ), stdin=subprocess.DEVNULL)
            check("the known-answer tests run the method in a process of its own that is given only the data: a method that searches "
                  "its process for the answer finds nothing, and an input that carries the answer is refused "
                  "(known_answer_tests.py --selftest)",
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
          and not parses(["status", "--stud", "s"]) and not parses(["lock", "--study", "s", "--by", "human:x", "--evid", URL]))
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        _selftest_fence_and_acts(Path(t).resolve(), check)
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        _selftest_fresh_data(Path(t).resolve(), check)
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        _selftest_figures(Path(t).resolve(), check)
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        _selftest_overclaiming(Path(t).resolve(), check)
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        _selftest_fit(Path(t).resolve(), check)
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        _selftest_release(Path(t).resolve(), check)
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        _selftest_stac_release(Path(t).resolve(), check)
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        _selftest_bytecode(Path(t).resolve(), check)
    shown = tool_help()
    check("the tool's help is words, not its own source: `sf.py --help` holds no line of Python, and the clean start runs as code",
          "Usage: sf.py" in shown and not any(ln.lstrip().startswith(("import ", "sys.", "_again", "if __name__")) for ln in shown.splitlines())
          and "_again" not in (__doc__ or ""))
    kept = os.environ.pop("SF_INSIDE_A_LOOK", None)
    try:
        outside = started_from_a_look() is None and not _refuses(refuse_inside_a_look)
        os.environ["SF_INSIDE_A_LOOK"] = "EXPLORATION-T"
        check("a command started from inside a look is refused, and one started outside a look is not",
              outside and "inside a look" in _refusal(refuse_inside_a_look))
    finally:
        os.environ.pop("SF_INSIDE_A_LOOK", None)
        if kept is not None:
            os.environ["SF_INSIDE_A_LOOK"] = kept
    Study.default_model = None
    for name, ok in results:
        print(("PASS  " if ok else "FAIL  ") + name)
    good = all(ok for _, ok in results)
    print(f"selftest: {'PASS' if good else 'FAIL'} ({sum(ok for _, ok in results)} of {len(results)})")
    return 0 if good else 1


def tool_help() -> str:
    """What `sf.py --help` prints, run as a person runs it."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON") or k in KEPT_PYTHON}
    return subprocess.run([sys.executable, str(TOOL), "--help"], capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL).stdout


USE_ITS_CODE = "--use-workspace-code"  # as tools/check_factory.py names it; said here so the parser loads nothing
USE_ITS_CODE_HELP = ("run the code of a definition that is not this package's own (refused without it): for a workspace you trust; "
                     "the output then says so in capitals")


def refuse_foreign_definition(factory, allowed: bool, tool: str = "sf.py") -> None:
    """A definition that is not this factory's own, and whose code is not this package's, is refused before anything reads it,
    as the factory server refuses it; with --use-workspace-code it is used, and the warning says so in capitals."""
    if factory is None or Path(factory).resolve() == FACTORY.resolve():
        return
    found = definition_tool().foreign_code(Path(factory))
    if found and not allowed:
        raise Refused(definition_tool().foreign_code_words(found, f"the definition at {factory}", False))
    if found:
        print(f"{tool}: " + definition_tool().foreign_code_words(found, f"the definition at {factory}", True), file=sys.stderr)


def started_from_a_look() -> str | None:
    """What says this process was started by a script the tools ran (a look, or a command of a plan: a test, a
    rehearsal step, a fetch, the opening's analysis), or None. Such a script runs on data and nothing else: one
    that could call a tool of this package would act under any name it liked, a review of its own lead or a lock
    included. The reading is in tools/fence.py (`started_under`): a mark in the environment, which a script can
    take off, and the process's ancestry, which it cannot."""
    return fence.started_under()


def refuse_inside_a_look() -> None:
    why = started_from_a_look()
    if why:
        raise Refused(f"this command was started from inside a look or a step of a plan ({why}). A script the tools run works on "
                      "data; it does not call the tools of this package, and nothing it leaves running does either. Each tool is "
                      "called by a role, under its own name, outside any look and any step")


DESCRIBE = {'start': 'a study exists; with --request, the request it answers is bound to it by checksum',
    'status': "where the study stands, read from the definition's stages", 'close': 'the study ends: answered already, a signed result, or a recorded decision not to sign',
    'check-plan': 'the analysis plan is complete and well formed',
    'test': 'data already looked at',
    'rehearse': 'a required rehearsal of what the opening depends on (its fetch, the form of the finding)',
    'held-out-change': 'the coordinating step records that what the plan holds out has changed, and why; without it the tests and the lock refuse a plan whose held-out block is not the one on record',
    'request-lock': 'write the lock request into the study: an evidence summary in plain words and a manifest of checksums, once the tests have passed on exactly this plan and code and every decision rule has met its criteria. Nothing is locked',
    'check-request': 'does a request still match the files? (the required check of the pull request)',
    'lock': "the lock itself, which is a person's act. In a real study it is the merge of the pull request that carries the request, on the protected branch, recorded with --record-merge by the job that follows the merge. What that records is a merge found with git, which says nothing about people. --local-practice records a lock typed at a command line, for trying the tools out: such a study says so everywhere and never closes as a signed finding", 'verify-acts': 'ask the platform (over https, with a token from the environment) whether the lock and the signature are merges of approved pull requests on the protected branch, and record what it said. Only its answer makes an act `verified`; with no network or token the result is `not checked`, never a pass. Anybody can run it, at any time, also on a closed study',
    'open-held-out': "the access gate fetches the held-out data and runs the locked analysis, once; the opening is used up the moment it starts. It needs a lock that git finds as a merge on the protected branch, reachable from what is checked out, whose manifest matches the files; a definition that has not changed since the lock; and the platform's word, asked at the opening, that people approved that merge. In a place with no network a person may open on the merge alone (--people-not-verified REASON): that is logged, and the study is not signed until somebody verifies it", 'void-unread': 'a person voids an opening whose fetch failed and left nothing behind',
    'attach': 'the written finding joins the record; its first line says so when the lock is not verified',
    'show-finding': 'the finding under a first line that says how its two acts stand now',
    'review': 'a review agent that did none of the study records approve or block, after the finding',
    'request-signature': 'write the signature request into the study: the finding, the review, the outcome, and what merging would sign. Nothing is signed',
    'signature': 'the steward signed, or declined, which finding, and where: the merge of the pull request that carries the request (--record-merge), or, for practice, typed (--local-practice)',
    'note': 'something missing or wrong, with evidence',
    'curation-list': 'open notes, for the curating agent',
    'resolve': 'a note is accepted, linked or declined',
    'scorecard': "the definition's checks for this study", 'log-change': 'a change to the definition, with its prediction',
    'fit': "the coordinating agent's fit note at intake: how well the question suits agents, a verdict, and what it needs from a person; advice that blocks nothing",
    'contribution': 'who did each step, from the logs of the study and the exploration it came from: a paragraph for a paper, and what the logs cannot show',
    'fingerprint': "the log's fingerprint, to post outside the workspace", 'check-log': 'everything re-checked from the files and against posted fingerprints',
    'selftest': 'the tool tests itself, attacks included'}  # one line for each command, as the help at the top of this file has it


def build_parser() -> argparse.ArgumentParser:
    """Every command and every option, spelled out. No abbreviation is taken (`--b` is not `--by`): a check that
    reads a command before it runs must see the same options the tool will."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, fn, *args):
        p = sub.add_parser(name, allow_abbrev=False, help=DESCRIBE.get(name), description=DESCRIBE.get(name))
        p.add_argument("--study", required=True, help="the study directory")
        if by in args and not any(names == ["--model"] for names, _ in args):
            args = (*args, model, cost)
        if proc in args:
            args = (*args, its_code)
        for names, kw in args:
            p.add_argument(*names, **kw)
        p.set_defaults(fn=fn)

    by = (["--by"], {"required": True, "help": "who acts: human:<id> or agent:<id>"})
    model = (["--model"], {"default": None, "help": "the model that acts, when an agent does: required with --by agent:<id>, declared "
                                                    "by the caller and recorded in the event; a person's event needs none"})
    cost = (["--cost"], {"default": None, "help": "optional, for an agent's event: what its step cost, as NAME=NUMBER pairs ("
                                               + ", ".join(COST_KEYS) + "), declared by the caller like the model and proven by nothing"})
    anchor = (["--anchor"], {"action": "append", "default": None,
                             "help": "SEQ:HASH, a log fingerprint posted outside the workspace; repeatable"})
    evidence = (["--evidence"], {"default": None, "help": "https URL, host name and all, of the person's approving review or comment"})
    proc = (["--factory"], {"default": str(FACTORY), "help": "the factory's definition, a folder rooted at factory.yaml (default: factory/, this factory's own)"})
    its_code = ([USE_ITS_CODE], {"action": "store_true", "dest": "use_workspace_code", "help": USE_ITS_CODE_HELP})
    comment = (["--comment"], {"default": None, "help": "free text kept with the event"})
    held_out = (["--test"], {"default": "held-out", "help": "which test on held-out data (default: held-out)"})
    add("start", cmd_start, (["--id"], {"required": True}), (["--question"], {"required": True}), by,
        (["--request"], {"default": None, "help": "the request this study answers; bound by checksum, and by the lock with the plan"}),
        (["--asked-by"], {"default": None, "dest": "asked_by", "help": "the person who asked, as human:<id>"}),
        (["--fresh-data"], {"default": None, "dest": "fresh_data",
                            "help": "a proposal of the next release (tools/fresh_data.py): its cut-off is bound at the start. Not with a hand-over, "
                                    "which brings the exploration's"}),
        (["--working-data"], {"default": None, "dest": "working_data", "action": "append",
                              "help": "with --fresh-data: a file of the working data, bound by checksum at the start (repeat for each)"}))
    add("check-plan", cmd_check_plan)
    add("test", cmd_test, (["what"], {"help": "known-answers or working-data"}), by)
    add("rehearse", cmd_rehearse, (["--id"], {"required": True}), by)
    practice = (["--local-practice"], {"action": "store_true", "dest": "local_practice",
                                       "help": "practice mode: record this act from the command line, with no pull request. For trying "
                                               "the tools out; the study says so everywhere and never closes as a signed finding"})
    record_merge = (["--record-merge"], {"default": None, "dest": "record_merge", "metavar": "COMMIT",
                                         "help": "record this act from the merge commit of its approved pull request (run by the job that follows the merge)"})
    platform_rec = (["--platform-record"], {"default": None, "dest": "platform_record",
                                            "help": "the JSON file the recording job wrote from the platform's record of the pull request. "
                                                    "The names in it are recorded as handed to the tool and verify nothing"})
    registry = (["--registry"], {"default": None, "help": "a clone of the shared registry of openings (tools/openings.py): asked whether "
                                                          "another study opened this fresh data; its answer is in the request in words"})
    add("request-lock", cmd_request_lock, by, proc, registry)
    add("request-signature", cmd_request_signature, by, proc, anchor, (["--decision"], {"required": True, "help": "signed or declined"}))
    add("check-request", cmd_check_request, proc, (["--act"], {"required": True, "help": "lock or signature"}))
    add("lock", cmd_lock, by, evidence, proc, practice, record_merge, platform_rec)
    add("open-held-out", cmd_open_held_out, held_out, by, proc, practice, registry,
        (["--people-not-verified"], {"default": None, "dest": "people_not_verified", "metavar": "REASON",
                                     "help": "for a place with no network only: open on a lock that is a merge found with git, whose "
                                             "people the platform could not be asked about. Logged with the reason; the study stays at "
                                             "people not verified, and not signed, until `verify-acts` succeeds"}))
    add("verify-acts", cmd_verify_acts, by, proc,
        (["--report-only"], {"action": "store_true", "dest": "report_only", "help": "ask and print, and write nothing into the study log"}))
    add("show-finding", cmd_show_finding)
    add("held-out-change", cmd_held_out_change, by, (["--reason"], {"required": True, "help": "why what is held out changed; the lock shows it"}))
    add("void-unread", cmd_void_unread, held_out, by, evidence, (["--reason"], {"required": True}))
    add("review", cmd_review, by, (["--verdict"], {"required": True}), (["--file"], {"required": True}))
    add("attach", cmd_attach, by, (["--file"], {"required": True}))
    add("signature", cmd_signature, by, evidence, anchor, comment, proc, practice, record_merge, platform_rec,
        (["--decision"], {"default": None, "help": "signed or declined; a recorded merge takes it from the merged request"}))
    add("note", cmd_note, by, (["--kind"], {"required": True}), (["--about"], {"required": True}),
        (["--text"], {"required": True}), (["--evidence"], {"default": None}))
    add("curation-list", cmd_curation_list)
    add("resolve", cmd_resolve, by, comment, (["--note"], {"required": True, "help": "the note's id, such as NOTE-001"}),
        (["--disposition"], {"required": True}), (["--ref"], {"default": None}))
    add("close", cmd_close, by, comment, anchor, (["--outcome"], {"required": True}), (["--cite"], {"default": None}))
    add("status", cmd_status, proc)
    add("fingerprint", cmd_fingerprint)
    add("check-log", cmd_check_log, anchor,
        (["--change-log"], {"default": None, "dest": "change_log", "help": "the change log, to check this study's change records against"}))
    add("fit", cmd_fit, by, (["--file"], {"required": True, "help": "the fit note (YAML): " + ", ".join(FIT_KEYS)}))
    add("scorecard", cmd_scorecard, proc, anchor)
    add("contribution", cmd_contribution, proc, (["--print-only"], {"action": "store_true", "dest": "print_only",
                                                                    "help": "print the statement and write no file"}))
    add("log-change", cmd_log_change, by, proc, (["--log"], {"required": True, "help": "the path of the change log"}),
        (["--problem"], {"required": True}), (["--change"], {"required": True}), (["--rationale"], {"required": True}),
        (["--predicted"], {"required": True}), (["--observed"], {"default": None}), (["--model"], {"default": None}))
    sub.add_parser("selftest", allow_abbrev=False, help="the tool tests itself, attacks included")
    return ap


def main() -> int:
    a = build_parser().parse_args()
    try:
        refuse_dirty_environment()  # every command, the selftest included
        refuse_inside_a_look()
        if a.cmd == "selftest":
            return selftest()
        refuse_foreign_definition(getattr(a, "factory", None), getattr(a, "use_workspace_code", False))
        global LIVE
        LIVE = {}  # this command asks the platform about each act once, at the first point that needs it
        study = Study(a.study)
        study.model = getattr(a, "model", None)
        if str(getattr(a, "by", "")).startswith("agent:") and not study.model:
            raise Refused(NO_MODEL)  # said before anything is run or written
        study.cost = parse_cost(getattr(a, "cost", None))
        if study.cost and not str(getattr(a, "by", "")).startswith("agent:"):
            raise Refused("--cost is declared for an agent's event, beside its model")
        a.fn(study, a)
    except Refused as r:
        print(f"REFUSED: {r}", file=sys.stderr)
        return 2
    except (KeyError, TypeError, ValueError, AttributeError, OSError) as e:  # malformed files are refusals, not crashes
        print("REFUSED: a file in the study is malformed or missing, and the tool could not read it. Run check-plan, then "
              f"check-log, to find which (for whoever maintains the tool: {type(e).__name__}: {e})", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
