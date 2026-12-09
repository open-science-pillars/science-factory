#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml", "duckdb"]
# ///
"""sf: the study tool. It keeps the study log and holds a study to its stages.

One study is one directory: an analysis plan (analysis-plan.yaml: the
question, the quantity estimated, which data is working data and which is
held out, the code, and the decision rules), a study log (study-log.jsonl),
output records (an output record is the record a run writes, with its code and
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
                          by checksum, from the exploratory study's start (a
                          hand-over) or from a next-release proposal
                          (--held-out-data, --working-data)
    status                where the study stands, read from the
                          factory's stages
    close                 the study ends: answered already, a signed
                          result, or a recorded decision not to sign
  Plan
    fit                   the coordinating agent's fit note at intake:
                          how well the question suits agents, a verdict,
                          and what it needs from a person; advice that
                          blocks nothing
    check-plan            the analysis plan is complete and well formed
  Test (repeat freely; every attempt is logged)
    test simulation-study
                          synthetic data with the truth put in
    test working-data     data already looked at
    dry-run               a required dry run of what the unblinding
                          depends on (its fetch, the form of the
                          finding)
    held-out-change       the coordinating step records that what the
                          plan holds out has changed, and why; without
                          it the tests and the registration refuse a
                          plan whose held-out block is not the one on
                          record
    criteria-change       a person's change to the plan's criteria after
                          the simulation study first ran (when they were
                          fixed), recorded with the old and new values
                          and the reason; without it the tests and the
                          registration refuse the changed plan
  Register, then unblind once
    request-registration  write the registration request into the study:
                          an evidence summary in plain words and a
                          manifest of checksums, once the tests have
                          passed on exactly this plan and code and every
                          decision rule has met its criteria. Nothing is
                          registered
    check-request         does a request still match the files? (the
                          required check of the pull request)
    record-registration   the registration itself, which is a person's
                          act. In a real study it is the merge of the
                          pull request that carries the request, on the
                          protected branch, recorded with --record-merge
                          by the job that follows the merge. What that
                          records is a merge found with git, which says
                          nothing about people. In local mode it is
                          --local, run by the person in a terminal of
                          their own, outside the agent's sandbox, and
                          kept in the acts ledger. --local-practice
                          records a registration typed at a command
                          line, for trying the tools out: such a study
                          says so everywhere and never closes as a
                          signed finding
    unblinding-report     what came out of the last unblinding, for the
                          person
    verify-acts           ask the platform (over https, with a token
                          from the environment) whether the registration
                          and the sign-off are merges of approved pull
                          requests on the protected branch, and record
                          what it said. Only its answer makes an act
                          `verified`; with no network or token the
                          result is `not checked`, never a pass. Anybody
                          can run it, at any time, also on a closed
                          study
    unblind               the access gate fetches the held-out data and
                          runs the registered analysis, once; the
                          unblinding is used up the moment it starts. It
                          needs a registration that git finds as a merge
                          on the protected branch, reachable from what
                          is checked out, whose manifest matches the
                          files; a factory that has not changed since
                          the registration; and the platform's word,
                          asked at the unblinding, that people approved
                          that merge. For a release it refuses working
                          data changed since the registration, says it
                          is waiting while the release cannot be out,
                          and runs nothing on held-out data with a date
                          on or before the cut-off
    request-retry         write the request to retry an unblinding whose
                          fetch failed and left nothing behind
    record-retry          the retry itself, a person's act: the merge of
                          that request (--record-merge), made on this
                          machine in local mode (--local), or typed for
                          practice (--local-practice)
  Local mode, for the person (one short command each, in the repository,
  in a terminal of their own; each finds the request that waits, takes
  the name from git's settings, shows the summary and asks y/N)
    register              the registration
    sign-off              the sign-off, or the decision not to sign
    retry-unblinding      the retry of an unblinding whose fetch failed
                          and read nothing, so it may be tried once more
  Review, sign off and learn
    attach                the written finding joins the record; its
                          first line says so when the registration is
                          not verified
    result                the result page (RESULT.md), one phone screen:
                          the numbers the tool's, the plain words the
                          agent's
    notebook              after the unblinding: a marimo notebook
                          outside the study that reproduces the
                          registered result first
    paper-draft           the fact sheet and the whole outline of a
                          paper, beside the studies; with --words, the
                          agent's prose checked and the draft in full,
                          as Markdown and LaTeX, stamped as a draft;
                          never the finding
    manuscript            the writer's steps, outside the record, each in
                          the manuscript log beside the draft: `place`
                          (a role for every work of the library,
                          confirmed in one pass), `figures` (three or four,
                          each a one-sentence message drawn only from
                          output records, approved), `draw`,
                          `check-citations` (each sentence that credits
                          a work, against its passage), `revise` (your
                          edits from git, and the origin of every
                          paragraph), `respond` (the response to a
                          referee's report), `readings` and `stands`
                          (the scientist's word on the readings and on a
                          drafted section), `start-again` (their word
                          that the paper starts again), `check-log`
                          (docs/WRITER.md)
    referee               a referee's report on the paper draft, from a
                          fresh context, recorded beside the draft, with
                          the marks of its table of works counted
    routine               a routine of the factory, held by the tool
                          between two acts of people (read-the-works: one
                          reader for each work that carries a claim, then
                          how the published results divide, then the
                          scientist's word). `start` says how many
                          readers the run may start and writes its
                          journal beside the draft; `next` hands out
                          what may start now, each with its brief;
                          `done` checks one output against its step's
                          contract and accepts or refuses it; `status`
                          says where the run stands. It records no word
                          of a person and decides no stage
    review                a review agent that did none of the study
                          records approve or block, after the finding
    request-sign-off      write the sign-off request into the study: the
                          finding, the review, the outcome, and what
                          merging would sign. Nothing is signed
    record-sign-off       the responsible scientist signed, or declined,
                          which finding, and where: the merge of the
                          pull request that carries the request
                          (--record-merge), made on this machine in
                          local mode (--local), or, for practice, typed
                          (--local-practice)
    note                  something missing or wrong, with evidence
    curation-list         open notes, for the curating agent
    resolve               a note is drafted, linked or declined
    scorecard             the factory's checks for this study
    contribution          who did each step, from the logs of the study
                          and the exploratory study it came from: a
                          paragraph for a paper, and what the logs
                          cannot show
    log-change            a change to the factory, with its prediction
  The log
    fingerprint           the log's fingerprint, to post outside the
                          workspace
    check-log             everything re-checked from the files and
                          against posted fingerprints
    selftest              the tool tests itself, attacks included
  Settings
    settings              the settings in force, in layers (the factory's
                          floors, the group, the command line, the study
                          for you alone, the study, you), each with the
                          layer that set it: --why KEY for one, --json.
                          Every command takes --set KEY=VALUE, the
                          command line's layer. What touches the science
                          is frozen at the registration (docs/SETTINGS.md)
    library               the library: yours (~/.science-factory/library,
                          where full texts stay on your machine) and each
                          study's (library.yaml). `library add <doi|pdf|
                          path>` is the only way in; `list`, `show`,
                          `role` (proposed, or confirmed as the scientist
                          told the agent), `passage`, `read` (a later
                          reading of a work: how much, where), `check`.
                          A plan's
                          `published` and a paper draft's citations name
                          its entries (docs/LIBRARY.md)

What a command is. Every command in a plan (a test, a fetch, a dry run
step) is a launcher the tool knows, then a script file, then the script's
own arguments. The launchers are `{python}` followed directly by the
script, and `uv run` followed by the script (a file whose name ends in
.py, or any file after --script). The script has to exist, and the registration
binds it and prints, for each command, which script that is. Anything the
tool cannot take apart this way is refused by the plan check, whatever the
program: a shell, `env`, `make`, `{python} -c`, `uv run python`. This is a
rule about what is allowed, not a list of what is not, because a script
named inside another program's text is a script the registration never sees.

How a command runs. Like an analysis of the exploring tool, through
tools/sandbox.py: in a scratch copy of the study that holds no study log, no
notes and no verdicts; with an interpreter prepared before it starts
(`uv run` does not run the launcher beside the script: uv builds a
throwaway environment from the script's own inline dependencies, from
wheels only, and a project file above the study is not used); under the
kernel sandbox where the machine has one, so that it can read its copy, the
folders of the files the registration binds and the system's folders, and write
its copy and nothing else; and with a keeper that ends whatever it leaves
running. What it wrote is brought back into the study afterwards; a change
to a file the tool keeps fails the run. Every command of this tool refuses
to run when a step of a plan, an analysis or a keeper is anywhere above it.

What a command is given. Its environment is built, not inherited: a PATH
of its interpreter's folder and the system's, a home, a temporary folder
and a bytecode cache inside its scratch folder, the caller's language and
time zone when they are plain names, three Python settings and a mark the
tool makes itself, and the names its plan step lists under
`passes_environment` (a data provider's token on a fetch). No UV_
variable, certificate setting or folder of the caller's arrives. The
names a step was given, never the values, are recorded in its event, with
whether the kernel sandbox was applied and tried. git, which the tool also
runs, is given a short list of its own.

What "the code" means here. The code list in the plan; the script every
command runs; every other existing file a test, fetch or dry run command
names, inside the study or outside it, each word read from the study
directory and never from where the tool was called; every file a dry run
lists under `needs`; everything Python could import from the folder of one
of those (every .py, every .pyc and extension module sitting there, and
every package folder, all the way down), because a script imports its
neighbours; when a command runs through `uv run`, the settings uv reads
from the study directory and every folder above it (pyproject.toml,
uv.toml, uv.lock, .python-version); and this file. A .venv folder in one
of those places, whose interpreter uv runs, is recorded by the registration (its
pyvenv.cfg and its interpreter) and the unblinding refuses one that appeared
or changed since. The plan's declared outputs are left out: its
output records, its held-out data path, and the files a step says it writes,
which the tool removes before a test or a dry run and requires absent
before an unblinding. A path under one of the plan's roots that does not
exist is recorded as missing, so the identity never changes silently with
what is checked out. Folders named __pycache__ are not hashed: every
command the tool runs has Python's bytecode cache pointed at a new empty
folder, so nothing in them is ever loaded. The code is not every imported
library and it is not the interpreter: both are stated limits.

What it cannot do, in four lines; docs/WHAT-IS-ENFORCED.md sets each out.
One: it cannot stop anybody reading public data outside the tool.
Two: a name typed in a log proves nothing about who acted, so a real
study's registration and sign-off are pull requests, and only the platform's own
answer (`verify-acts`) makes either one `approved and checked`.
Three: a log rewritten from its first line checks out on its own; a
rewrite shows only against a commit or a fingerprint posted elsewhere.
Four: it cannot defend itself against the Python it runs in; it restarts
itself in a clean one, and what ran before that has already run.

Usage: sf.py <command> --study STUDY_DIR [...]; sf.py selftest
"""
import sys

sys.dont_write_bytecode = True
# The clean start, the uv configuration guard and the source-only loader, held once in tools/_start.py and run from its
# source text before anything is imported (docs/WHAT-IS-ENFORCED.md, rows 1.19 and 1.34).
_start = __file__.replace("\\", "/").rpartition("/")[0] + "/_start.py"
exec(compile(open(_start, encoding="utf-8").read(), _start, "exec", dont_inherit=True), globals())

import argparse  # noqa: E402
import ast  # noqa: E402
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
import secrets  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import urllib.parse  # noqa: E402
from pathlib import Path  # noqa: E402

import yaml  # noqa: E402
import importlib.util  # noqa: E402


sandbox = neighbour("sandbox")  # how a script the tool does not trust is run: a plan's commands here, an analysis in explore.py
common = neighbour("common")  # what the tools share: checksums, the time, YAML read once a key, records, git by policy


def held_out_tool():
    """tools/held_out.py: the proposal of the held-out data, made from metadata only, and the random draw."""
    return neighbour("held_out")

try:
    import fcntl
except ImportError:  # not POSIX: appends are then not registered, which is said here
    fcntl = None

# tests that repeat freely before the registration, and tests that unblind held-out data
FREE_TESTS, HELD_OUT_TESTS = ("simulation-study", "working-data"), ("held-out", "independent-site")
TEST_NAMES = {"simulation-study": "simulation study", "working-data": "working data"}
OPS = {">=": operator.ge, "<=": operator.le, ">": operator.gt, "<": operator.lt, "==": operator.eq}
ACTOR = re.compile(r"(human|agent):[A-Za-z0-9_.@/-]+")  # matched whole: a name with a line break after it is not a name
PLATFORM_ACTOR = re.compile(r"platform:[a-z][a-z0-9.-]{1,62}")  # who records an act that was a merged pull request: the host
PLACEHOLDER_ACTORS = ("human:you", "human:name", "human:id", "agent:name", "agent:id")
HOST = re.compile(r"^(?=.{4,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{1,62}$")
KEPT_PYTHON = ("PYTHONDONTWRITEBYTECODE", "PYTHONUNBUFFERED")  # the only PYTHON variables a command may run under
IMPORTABLE = (".py", ".pyc", ".so", ".pyd")  # what Python can import from a folder: source, bytecode, extension modules
TOOL = Path(__file__).resolve()
REPO = TOOL.parent.parent  # the repository: tools/ holds this file, factory/ the factory, methods/ the method scripts
SANDBOX = TOOL.parent / "sandbox.py"  # how every command of a plan is run; bound into every registration with this file
FACTORY = REPO / "factory"  # this factory: a folder rooted at factory.yaml (tools/check_factory.py validates it)
# the statuses a log check can give; the others are built where they are decided
INVALID = "the study log or its files do not check out"
EXPLORATORY = "exploratory study"
NO_FINDING = "confirmatory study, waiting for the finding to be attached"
NO_REVIEW = "confirmatory study, waiting for the review agent"
READY = "confirmatory study, ready for the responsible scientist's sign-off"
SIGNED = "confirmatory study, signed by the responsible scientist"  # only with a registration and a sign-off that are both verified
LOCAL_SIGNED = "confirmatory study, signed by the responsible scientist on this machine (local: nobody else verified it)"  # both acts approved on this machine
AWAITING = "confirmatory study, sign-off recorded, awaiting verification"  # the responsible scientist decided `signed`; the people are not verified
PRACTICE_SIGNED = "practice study, sign-off typed at a command line: not a signed finding"
DECLINED = "confirmatory study, the responsible scientist declined to sign"
# The statuses above, and those built where they are decided, in the scientist's words (factory version 0.48.0). The constants stay the
# record's and the --json output's, which other tools compare; a person reads `status_in_words` of them.
STATUS_WORDS = (("ready for the responsible scientist's sign-off", "ready for sign-off"), ("signed by the responsible scientist", "signed off"),
                ("the responsible scientist declined to sign", "the scientist declined to sign off"), ("sign-off recorded", "sign-off recorded"),
                ("sign-off typed", "sign-off typed"), ("held-out data unblinded", "held-out data unblinded"),
                ("a planned unblinding remains", "a planned unblinding remains"), ("closed before any unblinding", "closed before any unblinding"),
                ("log fingerprints missing (pass --anchor for the registration and for each finished unblinding)",
                 "log fingerprints missing (the registration's and each finished unblinding's)"),
                ("the responsible scientist's sign-off", "the sign-off"), ("the responsible scientist", "the scientist who signs off"))


def status_in_words(status) -> str:
    """A study's status as a person reads it: the factory's words for the acts and the unblinding said in the scientist's."""
    out = str(status)
    for factory_words, science in STATUS_WORDS:
        out = out.replace(factory_words, science)
    return out


ACTS_BY_PEOPLE = ("registration.recorded", "sign-off.recorded")
HARNESS_PERSON = "human:blind-test-harness"  # the one named exception: the blind test harness records its own registrations
# events an actor may have recorded and still be a review agent: reviews, notes and change records
NOT_PART_OF_THE_WORK = ("review.verdict", "note.raised", "note.resolved", "change.recorded")
# Paths inside a study that no plan may name as something a step writes: the tool or people write them
PROTECTED = ("study-log.jsonl", "analysis-plan.yaml", "scorecard.json", "curation-list.json", "request.md")
PROTECTED_FOLDERS = ("notes", "verdicts", "finding", "request", "exploration-figures", "registration-request", "sign-off-request")
ACT_FOLDERS = ("registration-request", "sign-off-request")  # what a person's act is asked for with; written by the tool only

# The criteria every decision rule must meet on the simulation study before the registration. The names are fields the
# simulation-study output record reports for the rule (under power_evidence.path), each a rate between 0 and 1.
REQUIRED_CRITERIA = {
    "false_confirm_at_edge_max": ("at most", "how often the rule confirms when the truth sits right at the difference that matters"),
    "false_refute_at_edge_max": ("at most", "how often the rule refutes when the truth sits right at the difference that matters"),
    "power_to_refute_when_false": ("at least", "how often the rule refutes when the idea is false"),
    "coverage_when_true": ("at least", "how often the interval covers the value that was put in"),
}
DIRECTION_OPS = {"at most": ("<=", "<"), "at least": (">=", ">")}
# The factory's usual value of each required criterion, shown beside the plan's own in the registration request and the finding. A plan's
# criteria are fixed at the first run of its simulation study (factory version 0.45.0); a value away from the usual one after that is a
# recorded change (`sf.py criteria-change`), never a quiet edit.
USUAL_CRITERIA = {"false_confirm_at_edge_max": ("<=", 0.05), "false_refute_at_edge_max": ("<=", 0.05),
                  "power_to_refute_when_false": (">=", 0.80), "coverage_when_true": (">=", 0.90)}
USUAL_ESTIMATE_CRITERIA = {"coverage_when_true": (">=", 0.90)}

# A registered estimate (factory version 0.45.0): a plan of kind `estimate` fixes in advance what is estimated on the held-out
# data, how, and how it is reported (the estimate and its interval at a stated level), and gives no verdict. Its one required
# criterion is the interval's coverage on the simulation study, which cannot be waived: an interval shown to cover the value
# put in is what makes the estimate worth reporting.
ESTIMATE_CRITERIA = {"coverage_when_true": ("at least", "how often the interval covers the value that was put in")}
ESTIMATE_WORDS = ("This is an estimate registered in advance: the plan fixed what would be estimated, how, and how it would be "
                  "reported before the held-out data was unblinded, and it gives no verdict.")
# the sentence as factory version 0.48.0 and before asked for it: since 0.51.0, in one vocabulary, it is the same sentence
ESTIMATE_WORDS_BEFORE = ESTIMATE_WORDS
VERDICT_WORDS = re.compile(r"\b(supported|supports the idea|refuted|refutes|inconclusive|the idea is (?:true|false))\b", re.I)

# Every key the plan check accepts. A key outside these is refused, so a misspelled key cannot hide.
PLAN_KEYS = ("study", "study_kind", "question", "quantity_estimated", "roots", "code", "data", "tests",
             "dry_runs", "rules", "estimates", "unblindings_allowed", "planned_handling", "independence", "what_this_can_show",
             "overturn", "limitations", "scheduled_retest", "published", "headline", "model_may_already_know", "rivals",
             "design", "design_parts")
PLAN_NEEDS = {
    "study": "the study's id, such as STUDY-0002",
    "question": "one question, ending in a question mark",
    "quantity_estimated": "what is estimated, in a sentence or two",
    "data": "a mapping with `working` and `held_out`",
    "code": "a list of the files that make up the method",
    "tests": "a mapping with `simulation-study`, `working-data` and `held-out`",
    "rules": "a list of decision rules",
    "unblindings_allowed": "1, or a mapping such as {held-out: 1}",
    "overturn": "what result would overturn the claim, in a sentence",
    "independence": "how independent the comparison record is, in a sentence",
    "limitations": "a list of what the study cannot show",
}
STUDY_KINDS = ("confirmatory", "system_trial", "estimate")
DATA_KEYS = ("working", "held_out")
HELD_OUT_KEYS = ("window", "pair", "withheld_values", "path", "observation_metadata", "why_this_window", "metadata_note", "held_out_data")
TEST_KEYS = ("command", "output_record", "fetch", "data", "window", "pair", "writes", "passes_environment", "figures")
DRY_RUN_KEYS = ("id", "why", "steps", "output_record", "writes", "needs", "passes_environment", "figures")
PICTURES = (".svg", ".png", ".jpg", ".jpeg")  # what a step may declare as a figure: a picture a person looks at, at the registration or the sign-off
# The launchers the tool knows. A command is one of them followed by a script file, then the script's own
# arguments; the script is what the registration binds. Nothing else is run: not a shell, not a program that takes its
# code as text.
UV_RUN_FLAGS = ("--script", "--quiet", "-q", "--no-project", "--isolated", "--frozen", "--locked", "--offline",
                "--no-sync", "--no-cache")
UV_RUN_VALUED = ("--python", "-p")  # each takes one value: a version such as 3.12, never the path of an interpreter
UV_VERSION = re.compile(r"^[A-Za-z0-9.@<>=~!,*+-]+$")
# What `uv run` picks up from the folder it runs in (the study directory) and from every folder above it. When
# a plan has a `uv run` command, both kinds are held:
#   its settings, a project and a pinned Python version (UV_READS) are part of the code identity, like any file
#   a command names, so none can be planted, changed or removed after the registration;
#   a virtual environment folder (UV_ENVIRONMENT), whose interpreter uv runs, is recorded by the registration, and the
#   unblinding refuses one that appeared or changed since. One that was there at the registration and is gone is no
#   problem, so a registration made beside a developer's environment still opens from a fresh clone.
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
ESTIMATE_KEYS = ("id", "role", "statement", "estimate", "interval", "units", "coverage_evidence")
INTERVAL_KEYS = ("low", "high", "level")
EVIDENCE_KEYS = ("path", "require", "waived")
ROLES = ("primary", "secondary")


class Refused(Exception):
    pass


now, sha_text, sha_file, sha_bytes = common.now, common.sha_text, common.sha_file, common.sha_bytes


def dig(obj, path: str):
    for part in path.split("."):
        obj = obj[part]
    return obj


def is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def holds(conds: list, output_record: dict) -> bool:
    """Every condition holds. A missing, non-numeric or non-finite field
    makes the whole thing false, so a refused estimate is never support."""
    try:
        for c in conds:
            v = dig(output_record, c["field"])
            if not is_num(v) or not OPS[c["op"]](float(v), float(c["value"])):
                return False
        return True
    except (KeyError, TypeError, ValueError):
        return False


def git(*args) -> subprocess.CompletedProcess | None:
    """Run git with the short list of variables every child of the tool gets (see PASSED_ON), so no GIT_
    variable and nothing else inherited can point it at another repository or at none. `--no-optional-locks`
    keeps a status query from writing to the repository."""
    try:
        return common.git("--no-optional-locks", *args, policy="names", names=passed_names(), text=True, stdin=subprocess.DEVNULL)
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


# YAML keeps the last of two equal keys and says nothing. A plan must say one thing, so a repeat is refused.
_NoDuplicateKeys = common.loader_refusing_repeats(
    lambda key, line: Refused(f"analysis-plan.yaml gives the key `{key}` twice (the second time on line {line}); "
                              "YAML would keep only the last one, so say it once"),
    lambda line: Refused(f"analysis-plan.yaml uses something other than a word or a number as a key (line {line})"), deep=True)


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


_part("log")  # tools/parts/sf/log.py: the study log: the Study, its hash chain, appends under a registration, held writes, the committed log


_part("plan")  # tools/parts/sf/plan.py: the plan check, the outputs a plan declares, and the record of what has been unblinded


_part("steps")  # tools/parts/sf/steps.py: the start, a plan's steps run sandboxed, the tests and dry runs, the factory's stamp


_part("release")  # tools/parts/sf/release.py: the held-out block and every change to it; a release, its cut-off and the data as it stood


_part("acts")  # tools/parts/sf/acts.py: the two acts by people: standings, requests, the registration's evidence, a merge recorded, verification, the unblinding


_part("shared")  # tools/parts/sf/shared.py: what explore.py uses too: the fit note, the overclaiming check, the contribution statement


_part("outputs")  # tools/parts/sf/outputs.py: the final outputs: the result page, the notebook after the unblinding
_part("paper")  # tools/parts/sf/paper.py: the paper draft: the fact sheet, the agent's prose checked, the whole outline, the referee pass
_part("library")  # tools/parts/sf/library.py: the library, yours and the study's: the one way in, roles, passages, retractions
_part("writer")  # tools/parts/sf/writer.py: the writer: the manuscript log, the literature placed, the figure plan, provenance, the citation checks
_part("routine")  # tools/parts/sf/routine.py: routines (0.59.0): a run's journal, the briefs, the reading note's contract with its evidence header, the join
_part("rivals")  # tools/parts/sf/rivals.py: rivals in the plan (0.60.0): their check, the table from the simulation study, a line each on the result page
_part("designs")  # tools/parts/sf/designs.py: study designs as data (0.61.0): the parts a plan states, the cases its simulation study holds, the words
_part("validation")  # tools/parts/sf/validation.py: the validation design (0.61.0): a requirement with its source beside its rule, or an estimate with none; one primary
_part("forecast")  # tools/parts/sf/forecast.py: the forecast design (0.62.0): issued at the registration, scored after its date, a hindcast refused


def cmd_attach(study: Study, a) -> None:
    """The drafted finding (or negative result) joins the record, by hash."""
    ev = study.events()
    if not any(e["kind"] == "unblinding.finished" for e in ev):
        raise Refused("there is no finished unblinding to write a finding from")
    if any(e["kind"] == "sign-off.recorded" for e in ev):
        raise Refused("the scientist who signs off has already decided on this study; nothing is attached after the sign-off. The "
                      "finding the responsible scientist decided on is the one in the sign-off event; a different finding is a new study")
    f = Path(a.file).resolve()
    if not f.is_file():
        raise Refused("the finding file does not exist")
    registration_e = study.last("registration.recorded")
    registration_standing = standing_of(ev, registration_e, ask_now(study, ev, registration_e, "registration", getattr(a, "factory", None)))
    first = " ".join(next((ln for ln in f.read_text(errors="replace").splitlines() if ln.strip()), "").split())
    for standing, words, what in ((PRACTICE, PRACTICE_WORDS, "was typed at a command line (a practice registration)"),
                                  (MERGE_FOUND, UNVERIFIED_WORDS, "is a merge found with git whose people are not verified"),
                                  (CONFIRMED_HERE, LOCAL_WORDS, "was made on this machine (local mode)"),
                                  (CONFIRMED_NO_KERNEL, LOCAL_WORDS, "was made on this machine (local mode)")):
        if registration_standing == standing and words not in first:
            raise Refused(f"the registration of this study's plan {what}, and its finding has to say so in its first line. Make this sentence the first "
                          f"line of the finding, word for word, and attach again: {words}")
    plan = study.plan()
    finished = [e for e in ev if e["kind"] == "unblinding.finished"]
    if is_estimate(plan):  # an estimate registered in advance says so, and carries no verdict
        text = f.read_text(errors="replace")
        if not any(w in " ".join(text.split()) for w in (ESTIMATE_WORDS, ESTIMATE_WORDS_BEFORE)):
            raise Refused("this study is an estimate registered in advance, and its finding has to say so plainly. Put this sentence in the "
                          f"finding, word for word, and attach again: {ESTIMATE_WORDS}")
        said = sorted({m.group(1).lower() for m in VERDICT_WORDS.finditer(text)} | set(design_verdict_found(study, text)))  # the design's too (0.61.0)
        if said:
            raise Refused("this study is an estimate registered in advance, which gives no verdict, and its finding uses the words of one: "
                          + ", ".join(f"`{w}`" for w in said) + ". Report the estimate and its interval, and what they mean, without a "
                          "verdict; nothing was attached")
    headline_first(study, plan, finished, f.read_text(errors="replace"))
    beyond_the_output_record(plan, finished, f.read_text(errors="replace"), Path(getattr(a, "factory", None) or FACTORY))
    (study.d / "finding").mkdir(exist_ok=True)
    dest = study.d / "finding" / f"{len(ev):03d}-{f.name}"
    shutil.copyfile(f, dest)
    c = study_contribution(study, Path(getattr(a, "factory", None) or FACTORY))
    with dest.open("a") as out:  # the finding carries who did each step, as the logs show it when it is attached
        if is_estimate(plan) and finished:
            got = finished[-1]["data"].get("estimates") or {}
            out.write("\n\n## The estimate registered in advance, from the output record\n\n" + ESTIMATE_WORDS + "\n\n"
                      + "\n".join("- " + re.sub(r"^(\S+) (\S+) \((.*)\)$", r"\1: \2, \3", estimates_in_words({k: v}))  # 0.49.1: at the page's digits
                                  for k, v in sorted(got.items())) + ("" if got else "- no estimate was reported") + "\n")
        head = ("the factory's usual values" if all(usual_label_of(study, f) == "the factory's usual value" for f in usual_for(plan))
                else "the usual values in force")
        out.write(f"\n\n## The criteria, beside {head}\n\n" + "\n".join(criteria_in_the_finding(plan, ev, study)) + "\n")
        out.write("\n\n## Who did what, from the logs\n\n" + c["paragraph"] + "\n\n" + c["cannot_show"] + "\n")
    study.append(a.by, "finding.attached", {"file": f"finding/{dest.name}", "sha": sha_file(dest)})
    said = study_overclaiming(study, Path(getattr(a, "factory", None) or FACTORY))
    for line in flags_in_words((said or {}).get("flags") or []):
        print(f"overclaiming check (a warning, not a refusal): {line}")
    live = last_live_unblinding(ev)
    earlier = any(e["kind"] == "review.verdict" and live and e["seq"] > live["seq"] for e in ev)
    print(f"finding attached: finding/{dest.name}" + (" (the reviews recorded before it do not cover it: the review "
                                                        "agent reads this finding and records a verdict again)" if earlier else ""))


def unblinding_headline(study: Study, plan: dict, finished: list) -> dict | None:
    """The estimate and its interval, in the plan's units, as the last finished unblinding's output record gives them; None when the plan has no
    headline or the output record does not carry it (a method that declined to estimate)."""
    if not finished:
        return None
    try:
        output_record = json.loads((study.d / finished[-1]["data"]["output_record"]).read_text())
    except (OSError, ValueError, KeyError):
        return None
    return headline_values(plan, output_record)


def beyond_the_output_record(plan: dict, finished: list, text: str, factory: Path) -> None:
    """Refuse a finding that claims more than the output record shows: a confirmation where the registered rules did not give `supported`.
    Every other word the overclaiming check takes is a suggestion, printed after the attach."""
    _name, listing = overclaiming_listing(factory, "study")
    if not listing:
        return
    outcomes = (finished[-1]["data"].get("outcomes") or {}) if finished else {}
    primary = [r["id"] for r in items_of(plan) if r.get("role", "secondary") == "primary"]
    supported = bool(primary) and all(outcomes.get(r) == "supported" for r in primary)
    blocks = [f for f in overclaiming_flags(text, listing, supported, "the finding") if f.get("blocks")]
    if blocks:
        raise Refused("the finding claims more than the output record shows: " + "; ".join(flags_in_words(blocks)[:4])
                      + ". The registered rules gave " + (", ".join(f"{k} {v}" for k, v in sorted(outcomes.items())) or "no outcome")
                      + "; say what the output record shows. Nothing was attached")


def headline_first(study: Study, plan: dict, finished: list, text: str) -> None:
    """Refuse a finding whose first sentence does not lead with the estimate and its interval in the plan's units, then the verdict."""
    hv = unblinding_headline(study, plan, finished)
    if not hv:
        return
    first = first_sentence(text, (PRACTICE_WORDS, UNVERIFIED_WORDS, LOCAL_WORDS, ESTIMATE_WORDS, ESTIMATE_WORDS_BEFORE))
    lacks = leads_with_estimate(first, hv)
    if lacks:
        outcomes = (finished[-1]["data"].get("outcomes") or {}) if finished else {}
        primary = next((r["id"] for r in items_of(plan) if r.get("role") == "primary"), None)
        then = ("an estimate registered in advance, with no verdict." if is_estimate(plan) else
                f"under the registered rule {primary} the result is {outcomes.get(primary, 'as the unblinding gave it')}.")
        raise Refused("a finding leads with the estimate and its interval in the plan's units, then the verdict; its first sentence (\""
                      + (first[:200] or "none") + "\") does not carry " + ", ".join(lacks) + ". Begin it, after any sentence the tool "
                      f"requires, for example: The estimate is {headline_words(hv)}; {then} Nothing was attached")


def criteria_in_the_finding(plan: dict, ev: list, study=None) -> list:
    """The plan's criteria for the finding: each beside the factory's usual value, when they were fixed, and every change recorded
    after the simulation study first ran, with when, by whom and why."""
    usual, out = usual_for(plan, study), []

    def bound(op, value) -> str:  # ">= 0.8" as a person reads it: "at least 0.80"
        return f"{'at least' if op in ('>=', '>') else 'at most' if op in ('<=', '<') else 'exactly'} {float(value):.2f}"
    for r in items_of(plan):
        for c in evidence_of(r).get("require") or []:
            u = usual.get(c["field"])
            out.append(f"- {r['id']}: {common.rate_name(c['field'])} {bound(c['op'], c['value'])} (" + (f"{usual_label_of(study, c['field'])}: {bound(*u)}" if u else
                                                                                                    "the plan's own criterion") + ")")
        for w in evidence_of(r).get("waived") or []:
            out.append(f"- {r['id']}: {common.rate_name(w['criterion'])} WAIVED: {' '.join(str(w['reason']).split())}")
    fixed = criteria_fixed_event(ev)
    out.append("" if not out else "")
    out.append(f"They were fixed when the simulation study first ran ({fixed['at'][:10]}), before the simulation." if fixed else
               "The log records no fixing of the criteria (a study begun before factory version 0.45.0).")
    for e, c in criteria_changes(ev):
        out.append(f"- Changed after the simulation study first ran: {c['item']}: {common.rate_name(c['field'])} from {c['was']} to {c['now']}" + ("" if c.get("cases") else f" (usual {c['usual']})")
                   + f", on {e['at'][:10]} by {e['actor']}" + (f", asked by {e['data']['told_by']}" if e["data"].get("told_by") else "")
                   + f", because {e['data']['reason']}")
    if not criteria_changes(ev) and fixed:
        out.append("No criterion was changed after that.")
    return out


def attached_finding(ev: list):
    """The finding in force: the last one attached since the last unblinding that stands."""
    live = last_live_unblinding(ev)
    found = [e for e in ev if e["kind"] == "finding.attached" and live and e["seq"] > live["seq"]]
    return found[-1] if found else None


def local_fingerprints(ev: list) -> list:
    """In local mode, the log fingerprints a sign-off is checked against, found by the tool: the last registration's (which the ledger
    keeps by sequence and hash, so a log rewritten before it no longer matches the ledger) and each finished unblinding's that stands.
    The committed log guards the rest, as `check-log` says."""
    retries = {(e["data"]["test"], e["data"]["n"]) for e in ev if e["kind"] == "retry.recorded"}
    registrations = [e for e in ev if e["kind"] == "registration.recorded"]
    live = [e for e in ev if e["kind"] == "unblinding.finished" and (e["data"]["test"], e["data"].get("n")) not in retries]
    return [f"{e['seq']}:{e['hash']}" for e in registrations[-1:] + live]


def cmd_sign_off(study: Study, a) -> None:
    """The responsible scientist's sign-off, in the study log. In a real study the sign-off is the merge of the pull request that
    carries the sign-off request; this records that it happened, or that the responsible scientist declined, on which finding (its
    path and checksum), and where."""
    factory = Path(getattr(a, "factory", None) or FACTORY)
    if getattr(a, "record_merge", None):
        record_merged_act(study, a, "sign-off", factory)
        after_the_sign_off(study, factory)
        return
    if a.decision not in ("signed", "declined"):
        raise Refused("the decision is signed or declined")
    ev = study.events()
    if local_declared(factory) and not getattr(a, "anchor", None):
        a.anchor = local_fingerprints(ev)  # local mode: nobody types the fingerprints; the tool finds them (factory version 0.47.0)
    if not standing_unblindings(ev):
        raise Refused("the sign-off comes after the held-out data is unblinded; to stop a study before that, close it "
                      "with an early exit such as `close --outcome withdrawn --cite ...`")
    rep = check_log(study, a.anchor)
    att = attached_finding(ev)
    if getattr(a, "prepare", False):
        study.check_actor(a.by)
        if a.decision == "signed" and (rep["status"] != READY or not att):
            raise Refused(f"a request to sign off is prepared only for a study whose log check says it is ready (this one is: {status_in_words(rep['status'])})")
        recommend, why, asked = recommendation_of(a)
        plan = checked_plan(study)
        if a.decision == "signed" and page_needed(plan):  # the result page, reviewed with the finding, comes first (factory version 0.49.0)
            problem = result_in_force_problem(study, plan, ev, factory)
            page = result_written(ev)
            if not problem and not any(e["kind"] == "review.verdict" and e["data"].get("verdict") == "approve" and e["seq"] > page["seq"]
                                       and e["data"].get("result_sha") == page["data"]["sha"] for e in ev):
                problem = ("the review agent has not approved the result page as it was written: it reads the page with the finding "
                           "and records its verdict again")
            if problem:
                raise Refused(problem + ". A request to sign off shows the result page first; nothing was written")
        manifest = manifest_now(study, plan, ev, factory, "sign-off")
        manifest.update(decision=a.decision, log_head={"seq": ev[-1]["seq"], "hash": ev[-1]["hash"]}, prepared={"by": a.by, "at": now()},
                        status_at_request=rep["status"], anchors=list(a.anchor or []),
                        protected_branch=(acts_declared(factory).get("sign-off") or {}).get("protected_branch"),
                        repository=(acts_declared(factory).get("sign-off") or {}).get("repository"))
        manifest.update(recommendation={"recommend": recommend, "why": why}, asked=[{"question": q, "answer": x} for q, x in asked])
        body = sign_off_summary(study, plan, ev, rep, att, a.decision, local_declared(factory))
        top = readable_top(sign_off_top(study, plan, ev, rep, att, a.decision, recommend, why, asked, local_declared(factory)), why)
        if (study.d / RESULT_FILE).is_file() and result_written(ev):
            top = top[:2] + result_for_the_request(study) + top[2:]
        msha, ssha = write_request(study, "sign-off-request", top + body[2:], manifest, a.by)
        study.append(a.by, "sign-off.requested", {"manifest_sha": msha, "summary_sha": ssha, "decision": a.decision})
        print(f"sign-off request written: {study.d.name}/sign-off-request/EVIDENCE.md and manifest.json (manifest sha256 {msha[:16]}). "
              "Nothing is signed. " + ("The scientist who signs off reads it and signs off on this machine" if local_declared(factory) else
                                       "The approval and merge of the pull request that carries it, by the scientist who signs off, on "
                                       "the protected branch, is the sign-off"))
        for line in request_commands(study, "sign-off", manifest.get("protected_branch"), factory):
            print(line)
        return
    local = bool(getattr(a, "local", False))
    if local:
        problems = request_problems(study, "sign-off", factory)
        if problems:
            raise Refused("the sign-off is made on the sign-off request as it stands, and it does not match the files: "
                          + "; ".join(problems[:6]) + ". The agent writes it again (`sf.py request-sign-off`); nothing was recorded")
        asked = json.loads((study.d / "sign-off-request" / "manifest.json").read_text())
        if asked.get("decision") != a.decision:
            raise Refused(f"the sign-off request asks you to decide `{asked.get('decision')}`, and `--decision` says {a.decision}: the act is "
                          "made on the request you read; the agent writes another for the other decision")
    else:
        need_person(a, "the responsible scientist's sign-off")
        refuse_typed_act(a, "sign-off", factory)
    if a.decision == "signed":
        if rep["status"] != READY:
            raise Refused(f"only a study whose log check says it is ready is recorded as signed off (this one is: {status_in_words(rep['status'])})")
        if not att:
            raise Refused("no finding is attached")
        if sha_file(study.d / att["data"]["file"]) != att["data"]["sha"]:
            raise Refused(f"the finding on disk ({att['data']['file']}) is not the one that was attached; the sign-off names "
                          "a finding by its checksum, so restore the attached text")
    data = {"decision": a.decision, "evidence": None if local else a.evidence, "status_at_decision": rep["status"], "comment": a.comment,
            "finding": {"file": att["data"]["file"], "sha": att["data"]["sha"]} if att else None}
    if local:
        record_local_act(study, a, "sign-off.recorded", data, factory)
        after_the_sign_off(study, factory)
        print((f"Signed off on this machine: the finding {att['data']['file']}." if a.decision == "signed" and att else
               "Your decision not to sign off is recorded on this machine." if a.decision == "declined" else f"Recorded on this machine: {a.decision}."))
        return
    study.append(a.by, "sign-off.recorded", {**data, "route": PRACTICE})
    after_the_sign_off(study, factory)
    print(f"The sign-off: {a.decision} (practice: typed at a command line)" + (f", on the finding {att['data']['file']}." if att else "."))


def cmd_request_sign_off(study: Study, a) -> None:
    """Write the sign-off request into the study: the finding, the review, the outcome under the registered rules and
    what merging the pull request would sign. An agent may do this; it records nothing as signed."""
    a.prepare = True
    cmd_sign_off(study, a)


def unblinding_figures(study: Study, ev: list) -> list:
    """The figures the last finished unblinding drew, each {file, sha256, caption, by}; one changed since it was drawn is refused."""
    opened = [e for e in ev if e["kind"] == "unblinding.finished"]
    figs = [{"file": f["file"], "sha256": f["sha256"], "caption": f["shows"], "by": f"the unblinding of {e['data']['test']} (unblinding {e['data']['n']})"}
            for e in opened[-1:] for f in e["data"].get("figures") or []]
    for f in figs:
        if sha_file(study.d / f["file"]) != f["sha256"]:
            raise Refused(f"the figure {f['file']} is not the picture the unblinding drew (its checksum differs); nothing is requested")
    return figs


def outcomes_in_words(rep: dict) -> str:
    if rep.get("estimates"):  # an estimate registered in advance: the value and its interval, never a verdict
        return ", ".join(estimates_in_words(e) for _, e in sorted(rep["estimates"].items()) if e) or "no estimate was reported"
    said = [f"{rule} {o}" for t, o_ in sorted(rep["outcomes"].items()) for rule, o in sorted(o_.items())]
    return ", ".join(said) or "no result"


def sign_off_deciding(plan: dict, rep: dict, hv: dict | None, signs: bool) -> str:
    """The first part of a sign-off request: the unblinding's estimate and its interval in the plan's units, then the verdict (none for
    an estimate registered in advance), then what the responsible scientist decides."""
    head, of = "", estimate_of(plan)
    if hv:
        head = (f"The unblinding's estimate{' of ' + of[0].lower() + of[1:] if of else ''} is {headline_words(hv)}"
                + ("; an estimate registered in advance, with no verdict. " if is_estimate(plan) else
                   f"; under the registered rule: {words_of(outcomes_in_words(rep), 8)} "))
    gave = "" if hv else (" The unblinding gave: " + (f"{words_of(outcomes_in_words(rep), 14)} It is an estimate registered in advance, with no verdict."
                                                   if is_estimate(plan) else words_of(outcomes_in_words(rep), 8)))
    return (head + f"Whether to {'sign off' if signs else 'decline to sign off'} the finding of {plan['study']}"
            + ("." if hv and of else f": {words_of(plan['question'], 12)}") + gave)


def sign_off_top(study: Study, plan: dict, ev: list, rep: dict, att, decision: str, recommend: str, why: str, asked: list, local: bool = False) -> list:
    """The layered top of a sign-off request (common.layered_summary)."""
    registration = [e for e in ev if e["kind"] == "registration.recorded"][-1]
    standing = standing_of(ev, registration, ask_now(study, ev, registration, "registration"))
    reviews = "; ".join(f"{who}: {verdict}" for who, verdict in sorted(rep["reviews"].items()))
    runs = [e for e in ev if e["kind"] in ("test.run", "dry-run.run")]
    signs = decision == "signed"
    hv = unblinding_headline(study, plan, [e for e in ev if e["kind"] == "unblinding.finished"])
    return common.layered_summary(local=("sign-off" if signs else "decline") if local else False,
        title=f"Request to sign off: {plan['study']}",
        deciding=sign_off_deciding(plan, rep, hv, signs),
        alert=" ".join(x for x in (criteria_alert(ev), own_claim_alert(ev)) if x), recommend=recommend, why=why,
        leads_to={"merge": (("Signed off on this machine, labelled local; the study can close as a local signed finding." if local else
                             f"Signed off, {common.approved_phrase(one_scientist(study))}; the study can close as signed.") if signs else
                            "Your decision not to sign off is recorded; the study closes unsigned."),
                  "change": "Nothing is recorded; the agent revises the finding and asks again.",
                  "close": "Nothing is recorded; the study waits for you."},
        wrong=("A wrong finding signed carries your name into later work; only a new study undoes it." if signs else
               "A sound finding declined stays out of the knowledge base until another study."),
        asked=asked, figures=[{"file": f["file"], "caption": f["caption"]} for f in unblinding_figures(study, ev)], up="../",
        verdict=(f"{reviews}. By the log's names the reviewer did none of the study; that it worked in a fresh context is declared, not verified." if reviews else "No review agent that did none of the study has recorded a verdict."),
        tried=(f"Before the registration, {len(runs)} runs of the plan's simulation study, working-data test and dry runs; then "
               f"{len(standing_unblindings(ev))} unblinding(s) of the held-out data, which the plan allows once."),
        depends_on=(f"The registration of the plan, whose standing is {standing}; {rule_in_words(plan)}; and the finding as attached"
                    + (f", `{att['data']['file']}`" if att else ", which is missing") + "."),
        record=([("The finding", f"../{att['data']['file']}")] if att else []) + [("The analysis plan", "../analysis-plan.yaml"),
                ("What signing off binds, by checksum" if local else "What merging signs off, by checksum", "manifest.json"),
                ("The study log", "../study-log.jsonl")])


def sign_off_summary(study: Study, plan: dict, ev: list, rep: dict, att, decision: str, local: bool = False) -> list:
    """The evidence summary of a sign-off request, in plain words: the finding, the verdict of the review, the
    outcome the registered rules gave, and what merging the pull request would sign."""
    registration = [e for e in ev if e["kind"] == "registration.recorded"][-1]
    out = [f"# Request to sign off: {plan['study']}", "",
           f"This is a request for the sign-off on a finding, by the scientist who signs off: **{decision}**. Nothing is signed by this "
           "file. Signing off is that person's act: " + ("`uv run tools/sf.py sign-off`, run on this machine in a terminal of their own, which checks that the "
                                       "checksums in `manifest.json` beside this file still match the files." if local else
                                       "approving and merging the pull request that carries this folder, on the protected branch. The "
                                       "checksums are in `manifest.json` beside this file, and the required check on the pull request "
                                       "says whether they still match the files."), "",
           "## The question", "", str(plan["question"]).strip(), "",
           "## What the unblinding showed", "", f"The log check says: {status_in_words(rep['status'])}.", ""]
    out += [f"- {t}: " + (estimates_in_words((rep.get("estimates") or {}).get(t) or {}) + ", an estimate registered in advance, with no verdict"
                          if is_estimate(plan) else ", ".join(f"{rule} {o}" for rule, o in sorted(o_.items())))
            for t, o_ in sorted(rep["outcomes"].items())] or ["- no unblinding has a result"]
    figs = unblinding_figures(study, ev)
    out += ["", "## The figures the unblinding drew: look at each one yourself", ""] + figures_in_words(figs)
    out += ["", "## The finding that would be signed", ""]
    if att:
        try:
            body = (study.d / att["data"]["file"]).read_text()
        except OSError:
            body = "(the attached finding could not be read)"
        out += [f"`{att['data']['file']}` (its checksum is in the manifest):", "", "```", *body.rstrip().splitlines(), "```"]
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
    out += ["", "## The study's library", ""] + library_since_registration(study, ev)
    now_ = ask_now(study, ev, registration, "registration")
    out += ["", "## The registration this rests on", "",
            f"Standing of the registration: **{standing_of(ev, registration, now_)}**, asked now.", "",
            ((f"A merge on `{registration['data']['merge']['branch']}`. "
              + ("The platform, asked now (" + str(now_.get("asked_now_at")) + ", " + via_words(now_) + "), confirmed the pull request and its approval by "
                 + ", ".join(p["login"] for p in (now_.get("told") or {}).get("approved_by") or []) + "."
                 if standing_of(ev, registration, now_) == APPROVED_CHECKED else
                 "It was found with git, which shows nothing about people, and the platform, asked now, did not confirm who approved it"
                 + (f" ({last_checked(ev, registration)})" if last_checked(ev, registration) else "") + ". A sign-off on this study leaves it awaiting "
                 "verification, not signed, until the platform confirms both acts when asked."))
             if route_of(registration) == PULL_REQUEST else
             "Registered on this machine, outside the agent's sandbox, and kept in this machine's record of approvals; nobody else has "
             "verified it." if route_of(registration) == LOCAL
             else "A PRACTICE REGISTRATION, typed at a command line. This study cannot close as a signed finding."), "",
            "## Problems and remarks from the log check", ""]
    out += [f"- problem: {p}" for p in rep["problems"]] + [f"- {r}" for r in rep["purity"] + rep["remarks"]] or ["None."]
    return out


def cmd_resolve(study: Study, a) -> None:
    """A note is never deleted: it is drafted, linked to where it already is, or declined with a reason (tools/parts/sf/shared.py)."""
    resolve_note(study, study.events(), a, study.append, "study")
    print(f"{a.note}: {a.disposition}")


EARLY_EXITS = ("answered-by-existing-knowledge", "outside-a-signed-domain", "dead-end", "withdrawn")
LATE_EXITS = {"finding-signed": "signed", "negative-result-signed": "signed", "system-trial-accepted": "signed",
              "not-signed": "declined", "system-trial-declined": "declined", "practice-ended": None,
              "awaiting-verification": "signed"}  # the responsible scientist signed and the people are not verified: the study ends, not as a signed finding
SIGNED_FINDINGS = ("finding-signed", "negative-result-signed")  # never the close of a study whose registration or sign-off was typed
TRIAL_EXITS = ("system-trial-accepted", "system-trial-declined")


def cmd_close(study: Study, a) -> None:
    ev = study.events()
    if a.outcome in EARLY_EXITS:
        if any(e["kind"] == "unblinding.started" for e in ev):
            raise Refused("the held-out data has been unblinded; this study ends in a result, not an early exit")
        if not a.cite:
            raise Refused("an early exit cites what resolved the question (--cite: the finding, domain or dead-end)")
    elif a.outcome in LATE_EXITS:
        sig = study.last("sign-off.recorded")
        if not sig or (LATE_EXITS[a.outcome] and sig["data"]["decision"] != LATE_EXITS[a.outcome]):
            raise Refused(f"`{a.outcome}` needs the sign-off recorded" + (f" as {LATE_EXITS[a.outcome]}" if LATE_EXITS[a.outcome] else ""))
        try:
            trial = is_system_trial(study.plan())
        except Refused:
            trial = None
        if trial is not None and trial != (a.outcome in TRIAL_EXITS):
            raise Refused(f"`{a.outcome}` does not fit this study: a system trial closes as {' or '.join(TRIAL_EXITS)}, and "
                          "only a system trial does")
        if a.outcome in SIGNED_FINDINGS:  # a signed finding rests on two acts by people that were merged pull requests
            registration = study.last("registration.recorded")
            local = [route_of(e) == LOCAL for e in (registration, sig)]
            typed = [what for what, e in (("registration", registration), ("sign-off", sig)) if route_of(e) not in (PULL_REQUEST, LOCAL)]
            if any(local) and not typed:  # local mode: a signed local finding, labelled so, on two acts the ledger holds
                if not all(local):
                    raise Refused(f"`{a.outcome}` is refused: one of this study's acts was made on this machine and the other on the platform; "
                                  "a study closes as a signed finding on two acts made the same way")
                rep_ = check_log(study, getattr(a, "anchor", None))
                if rep_["status"] != LOCAL_SIGNED:
                    raise Refused(f"`{a.outcome}` needs a study whose log check says `{LOCAL_SIGNED}`; this one says: {rep_['status']}"
                                  + "".join("; " + x for x in rep_["problems"][:3]))
                study.append(a.by, "study.closed", {"outcome": a.outcome, "cite": a.cite, "comment": a.comment, "local": True})
                print(f"closed: {a.outcome} (local: signed on this machine, nobody else verified it)")
                return
            if typed:
                raise Refused(f"`{a.outcome}` is refused: this study's {' and '.join(typed)} was typed at a command line (practice), "
                              "and a study closes as a signed finding only when its registration and its sign-off were pull requests merged "
                              "on the protected branch. A practice study closes as `practice-ended`")
            for what, e, folder in (("registration", registration, "registration-request"), ("sign-off", sig, "sign-off-request")):
                problems, _found = merge_problems(study, e["data"].get("merge") or {}, folder)
                if problems:
                    raise Refused(f"`{a.outcome}` is refused: the {what}'s merge does not check out: " + "; ".join(problems[:4]))
            asked = live_acts(study, ev, getattr(a, "factory", None))
            unverified = [what for what, e in (("registration", registration), ("sign-off", sig)) if standing_of(ev, e, live_for(asked, e)) != APPROVED_CHECKED]
            if unverified:
                raise Refused(f"`{a.outcome}` is refused: this study's {' and '.join(unverified)} stands as `{MERGE_FOUND}`. A merge found "
                              "with git on one machine says nothing about people, so the study is awaiting verification, not signed. "
                              "`sf.py verify-acts` asks the platform; a study that cannot be verified closes as `awaiting-verification`")
        if a.outcome == "awaiting-verification":
            if not check_log(study, getattr(a, "anchor", None))["status"].startswith(AWAITING):
                raise Refused("`awaiting-verification` closes a study whose sign-off is recorded as signed and whose registration or sign-off is "
                              "not verified; this one's log check says: " + check_log(study, getattr(a, "anchor", None))["status"])
        if a.outcome == "practice-ended":
            if not any(route_of(e) == PRACTICE for e in ev if e["kind"] in ACTS_BY_PEOPLE):
                raise Refused("`practice-ended` closes a practice study (one whose registration or sign-off was typed at a command line); "
                              "this one's were merged pull requests")
        # a signed outcome, in practice too, is recorded only on a study that still checks out
        if LATE_EXITS[a.outcome] == "signed" or (a.outcome == "practice-ended" and sig["data"]["decision"] == "signed"):
            rep = check_log(study, getattr(a, "anchor", None))
            want = AWAITING if a.outcome == "awaiting-verification" else SIGNED if a.outcome in SIGNED_FINDINGS else PRACTICE_SIGNED
            if rep["status"] != want and not (a.outcome == "system-trial-accepted" and rep["status"] in (SIGNED, LOCAL_SIGNED)):
                raise Refused(f"`{a.outcome}` needs a study whose log check still says it is signed; this one says: "
                              f"{rep['status']}" + ("".join("; " + x for x in rep["problems"][:3])))
        if a.outcome == "system-trial-accepted":
            verdict = study.last("trial.verdict")
            live = last_live_unblinding(ev)
            if not verdict:
                raise Refused("`system-trial-accepted` needs the sealed answer revealed and its verdict in the study log: run "
                              "`system_trial.py verdict --study ... --by ...` after the responsible scientist has decided")
            if verdict["data"].get("verdict") != "right" or (live and verdict["data"].get("data_sha") != live["data"].get("data_sha")):
                raise Refused(f"the system trial's verdict is `{verdict['data'].get('verdict')}`, not `right`: a trial is accepted "
                              "only when the factory was right. Record the responsible scientist's decision as declined and close as "
                              "system-trial-declined; a new trial is a new study")
            if rep["status"] == LOCAL_SIGNED:  # local mode: both acts approved on this machine, labelled so
                study.append(a.by, "study.closed", {"outcome": a.outcome, "cite": a.cite, "comment": a.comment, "local": True})
                print(f"closed: {a.outcome} (local: both acts approved on this machine, nobody else verified them)")
                return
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
    opened = bool(standing_unblindings(ev))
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
        why.setdefault(name, []).append(f"{TEST_NAMES.get(match.get('test'), match.get('test') or 'dry run ' + str(match.get('id')))}: {reason}")
        return False

    registration = study.last("registration.recorded")
    live_last = last_live_unblinding(ev)
    retries = {(e["data"]["test"], e["data"]["n"]) for e in ev if e["kind"] == "retry.recorded"}
    live = [e for e in ev if e["kind"] == "unblinding.finished" and (e["data"]["test"], e["data"].get("n")) not in retries]
    doers = involved(ev)
    raised = {e["data"]["id"] for e in ev if e["kind"] == "note.raised"}
    resolved = {e["data"]["id"] for e in ev if e["kind"] == "note.resolved"}
    att = attached_finding(ev)
    last_unblinding = standing_unblindings(ev)[-1]["seq"] if opened else None
    tests_pass = bool(plan) and all([passed("tests-pass", "test.run", test=t) for t in FREE_TESTS])
    dry_runs_pass = bool(plan) and all([passed("dry-runs-pass", "dry-run.run", id=r["id"]) for r in plan.get("dry_runs") or []])
    truth = {
        "started": any(e["kind"] == "study.started" for e in ev),
        "plan-complete": plan is not None,
        "tests-pass": tests_pass,
        "dry-runs-pass": dry_runs_pass,
        "registered": bool(plan and registration and registration["data"]["plan_sha"] == psha
                       and same_code(registration["data"]["code"], code, tool_too=not opened)),
        "unblindings-complete": bool(plan and live) and all(any(c["data"]["test"] == t for c in live)
                                                         for t in HELD_OUT_TESTS if t in plan["tests"]),
        "finding-attached": att is not None,
        # a verdict counts only when it follows the finding it is about
        "reviewed": att is not None and any(e["kind"] == "review.verdict" and e["seq"] > att["seq"]
                                            and e["actor"].casefold() not in doers for e in ev),
        "responsible-scientist-decided": last_unblinding is not None and any(e["kind"] == "sign-off.recorded" and e["seq"] > last_unblinding for e in ev),
        "notes-resolved": raised <= resolved,
        "closed": any(e["kind"] == "study.closed" for e in ev),
    }
    if live_last is not None and att is not None and not truth["reviewed"]:
        why["reviewed"] = "no review agent has recorded a verdict since the finding was attached"
    return truth, why


# In local mode the factory's words for the two acts' stages, which speak of pull requests, are said for this machine
LOCAL_DOES = {"register": "the scientist and the responsible scientist register the plan and the code together on this machine: `sf.py request-registration` writes the "
                      "request, and the person runs `uv run tools/sf.py register` in a terminal of their own, which is the registration",
              "sign-off": "the responsible scientist signs the finding, or records the decision not to, on this machine: `sf.py request-sign-off` writes "
                           "the request, and the responsible scientist runs `uv run tools/sf.py sign-off` in a terminal of their own"}


def stage_of(study: Study, factory: Path) -> dict:
    stamp = definition_stamp(Path(factory), study.last("registration.recorded"))
    stages = definition_of(Path(factory))["procedure"].get("stages")
    if not isinstance(stages, list) or not stages:
        raise Refused("the factory's factory.yaml has no procedure.stages")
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
            here = {"stage": st["id"], "who": st.get("done_by") or "people", "does": LOCAL_DOES.get(st["id"]) if st["id"] in LOCAL_DOES
                    and local_declared(factory) else st.get("does"), "still_needs": needs}
            if any(n in why for n in needs):
                here["why"] = {n: why[n] for n in needs if n in why}
    if closed:
        here = {"stage": "closed", "outcome": closed["data"]["outcome"], "cite": closed["data"].get("cite")}
    live = live_acts(study, None, factory)
    acts, one = acts_report(study, live, factory), one_scientist(study, factory)
    named = {"registration": "the registration of the plan", "sign-off": "the sign-off"}  # the acts in the scientist's words (0.48.0)
    plain = [common.plain_standing(named[n], acts[n].get("standing"), one, acts[n].get("approved_by") or ()) if isinstance(acts[n], dict)
             else f"{named[n]}: {acts[n]}" for n in ("registration", "sign-off")]
    return {"study": study.d.name, "definition": stamp, "models": models_report(study.events(), stamp), "acts": acts,
            "audience": "one-scientist" if one else "group", "in_plain_words": plain, "settings": settings_standing(study),
            "awaiting_verification": [act for act, st in standings(study.events(), live).items() if st == MERGE_FOUND],
            "done": done, **(here or {"stage": "complete"}), "fit": fit_of_the_study(study), **own_claim_status(study.events()), **result_page_status(study),
            **forecast_status(study),
            "open_notes": sorted(e["data"]["id"] for e in open_notes(study.events()))}


def acts_report(study: Study, live: dict | None = None, factory=None) -> dict:
    """How this study's two acts by people stand, for `status`, the scorecard and anyone reading either. Of the five
    standings an act can have, a registration or a sign-off has one of four: `practice` (typed at a command line), `approved on
    GitHub, not checked` (git here shows a merge; nothing shows people), `approved and checked` (the platform, asked now, confirmed
    the pull request and who approved it) or, in local mode, `approved on this machine` (the ledger holds it). What an
    earlier verification said is shown as that, with its time, and decides nothing."""
    out = {}
    ev = study.events()
    live = live_acts(study, ev) if live is None else live
    for name, kind in (("registration", "registration.recorded"), ("sign-off", "sign-off.recorded")):
        e = study.last(kind)
        if not e:
            asked = study.last(f"{name}.requested")
            out[name] = (("requested, not made: the request waits for the person, who runs `uv run tools/sf.py "
                          + ("register" if name == "registration" else "sign-off") + "` in a terminal of their own" if local_declared(factory) else
                          "requested, not made: the request waits for a pull request to be approved and merged") if asked else "not made")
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
            if st == APPROVED_CHECKED:
                told = now_.get("told") or {}
                out[name].update({"approved_by": [p["login"] for p in told.get("approved_by") or []],
                                  "author": (told.get("pull_request") or {}).get("author"), "merged_by": (told.get("pull_request") or {}).get("merged_by"),
                                  "pull_request": (told.get("pull_request") or {}).get("url") or out[name]["pull_request"],
                                  "verified": {"asked_now_at": now_.get("asked_now_at"), "platform_asked": now_.get("api"),
                                               "repository": now_.get("repository"), "rules_not_shown": told.get("not_shown") or [],
                                               "how": via_words(now_), "host": (now_.get("via") or {}).get("host"),
                                               **({"BY A STAND-IN FOR THE PLATFORM": "a self-test's recorded answers, not the platform"}
                                                  if now_.get("stand_in_for_the_platform") else {})},
                                  "note": "APPROVED AND CHECKED: the platform, asked now, said this commit is the merge of a pull request into the protected "
                                          "branch, approved on the request as merged by the accounts named here. Whether they are the right "
                                          "people is for whoever reads the names"})
            else:
                note = last_checked(ev, e)
                out[name].update({"names_handed_to_the_tool": {"approved": m["people"]["approved"], "author": m["people"]["author"]},
                                  "last_verification": ({"at": tries[-1]["at"], "result": tries[-1]["data"].get("result"),
                                                         "problems": (tries[-1]["data"].get("problems") or [])[:3]} if tries else "never tried"),
                                  **({"last_checked": note} if note else {}),
                                  "note": "APPROVED ON GITHUB, NOT CHECKED: git here shows a merge of the request on a branch with the "
                                          "protected branch's name, which a clone can make by itself, and the platform, asked now, did not "
                                          "confirm it (no token, no network, or an answer that does not bear it out). The names are from a file "
                                          "handed to the tool and prove nothing. A study with such an act is not signed; `sf.py verify-acts` asks the platform"})
        elif route_of(e) == LOCAL:
            now_ = live_for(live, e) or local_answer(study, e)
            out[name] = {"route": LOCAL, "standing": now_["standing"], "made_by": e["actor"], "ledger": now_["ledger"],
                         "approved_by": [e["actor"].partition(":")[2]], "problems": now_["problems"],
                         "sandbox": now_.get("sandbox"),
                         "note": ("LOCAL: made on this machine by a process that could write the acts ledger, outside the agent's sandbox"
                                  + (f" (kept by the kernel: {now_['sandbox']})" if now_.get("sandbox") else "") + "; "
                                  "it unblinds held-out data and signs a local finding here, and claims nothing about anyone else verifying it"
                                  if now_["standing"] in LOCAL_CONFIRMED else
                                  "LOCAL, NOT IN THE LEDGER: the study log says this act was made here, and this machine's ledger does not hold "
                                  "it, so it counts for nothing")}
        else:
            out[name] = {"route": PRACTICE, "standing": PRACTICE, "typed_by": e["actor"],
                         "note": "PRACTICE: typed at a command line, with no approval the platform recorded. This study cannot close as a signed finding"}
    if any(isinstance(v, dict) and v["route"] == PRACTICE for v in out.values()):
        out["practice"] = True
    out["standings"] = ("each act has one of five standings: " + "; ".join(ALL_STANDINGS) + ". A registration, a sign-off or a retry is never "
                        f"`{TOLD}`, which is a steer's (the decision) or a knowledge acceptance's. `approved and checked` is the platform's answer asked "
                        "now; with no token or no network an act from a merge is at most `" + MERGE_FOUND + "`. In local mode an act made on "
                        f"this machine stands `{CONFIRMED_HERE}` while the ledger holds it")
    return out


# The stages and what a stage still needs, in the scientist's words (factory version 0.48.0); the ids stay the factory's and the --json's
STAGE_WORDS = {"ask": "asking the question", "plan": "writing the analysis plan", "test": "testing the plan (the simulation study, "
               "the working data and the dry runs)", "register": "registering the plan (it waits on you)", "unblind": "unblinding the held-out data",
               "review": "writing and reviewing the finding", "sign-off": "sign-off (it waits on the scientist who signs off)",
               "learn": "learning from it (notes, the scorecard)", "close": "closing", "closed": "closed", "complete": "complete"}
NEEDS_WORDS = {"started": "the study to start", "plan-complete": "a complete analysis plan", "tests-pass": "the simulation study and the "
               "working-data test to pass", "dry-runs-pass": "the dry runs to pass", "registered": "the plan to be registered",
               "unblindings-complete": "the held-out data to be unblinded", "finding-attached": "the finding to be attached",
               "reviewed": "a review of the finding", "responsible-scientist-decided": "the sign-off", "notes-resolved": "every open note to be resolved",
               "closed": "the close"}


def status_in_plain_words(st: dict) -> list:
    """`sf.py status` for a person at a terminal: short sentences, the stage and what it still needs, how the two acts stand, the fit
    note; no JSON (--json, and any output that is not a terminal, gives the JSON as it was)."""
    out = [f"{st['study']}: " + (f"closed, as {str(st.get('outcome')).replace('-', ' ')}." if st.get("stage") == "closed" else
                                 STAGE_WORDS.get(st.get("stage"), str(st.get("stage"))) + ".")]
    needs = [NEEDS_WORDS.get(n, n) for n in st.get("still_needs") or []]
    if needs:
        out.append("It still needs " + ", and ".join(needs) + ".")
    for n, why in (st.get("why") or {}).items():
        out.append(f"  Why not yet ({NEEDS_WORDS.get(n, n)}): " + ("; ".join(why) if isinstance(why, list) else str(why)))
    if st.get("waiting"):  # a forecast before its scoring date (0.62.0)
        out.append(st["waiting"][0].upper() + st["waiting"][1:] + ".")
    if st.get("forecast_changed"):
        out.append(st["forecast_changed"][0].upper() + st["forecast_changed"][1:] + ".")
    for line in st.get("in_plain_words") or []:
        out.append(status_in_words(line[0].upper() + line[1:]).rstrip(".") + ".")
    if st.get("settings"):
        out.append(str(st["settings"]))
    if st.get("fit"):
        out.append("Fit note: " + str(st["fit"]).replace("**", ""))
    if st.get("result_page"):
        out.append("The result page: " + re.sub(r"\s*\([^)]*\)", "", str(st["result_page"])).replace("`", "").rstrip(".") + ".")
    out.append("Open notes: " + (", ".join(st.get("open_notes") or []) or "none") + ".")
    return out


def settings_standing(study: Study) -> str | None:
    """How the study's science settings stand, in a sentence (factory version 0.52.0): frozen at its registration, or, for a study
    registered before 0.52.0, not frozen at all; nothing before a registration."""
    reg = study.last("registration.recorded")
    if not reg:
        return None
    if "settings" not in (reg.get("data") or {}):
        return ("Its science settings were not frozen: it was registered before factory version 0.52.0, which froze none, so the usual "
                "criteria it shows are read from the settings as they stand now (docs/SETTINGS.md).")
    return "Its science settings are frozen as its registration recorded them; sf.py settings --study shows each."


def fit_of_the_study(study: Study) -> str:
    """The fit note as status says it: the study's own, or, for a study handed over from an exploratory study, the one its hand-over
    carries from the exploratory study's intake, as the registration request shows it (0.48.1)."""
    fit = study.last("fit.noted")
    if fit:
        return " ".join(fit_in_words(fit)[:2])
    came = from_the_request(study, study.events()).get("fit")
    return f"From the exploratory study: {came}" if came else " ".join(fit_in_words(None)[:2])


def cmd_status(study: Study, a) -> None:
    if getattr(a, "finding", False):
        return cmd_show_finding(study, a)  # what `show-finding` printed, before it became this option
    st = stage_of(study, Path(a.factory))
    if sys.stdout.isatty() and not getattr(a, "json", False):  # a person at a terminal reads sentences; a script or an agent the JSON
        print("\n".join(status_in_plain_words(st)))
        return
    print(json.dumps(st, indent=1))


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
    """The log check: the chain, the files the log names, the registered plan
    and code, the record of what has been unblinded, the outcome the registered
    rules give on the output record, the fingerprints posted outside the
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
    registrations = [e for e in ev if e["kind"] == "registration.recorded"]
    started = [e for e in ev if e["kind"] == "unblinding.started"]
    finished = [e for e in ev if e["kind"] == "unblinding.finished"]
    retries = {(e["data"]["test"], e["data"]["n"]) for e in ev if e["kind"] == "retry.recorded"}
    live = [c for c in finished if (c["data"]["test"], c["data"].get("n")) not in retries]
    standing = [op for op in started if (op["data"]["test"], op["data"]["n"]) not in retries]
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
    elif registrations:
        # once people have registered, a plan that is missing or unreadable is a problem: nothing is skipped for want of it
        problems.append("the study log holds a registration and the analysis plan (analysis-plan.yaml) is missing: restore the registered "
                        "plan, because nothing can be checked against the registration without it")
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
                problems.append(f"the verification at event {e['seq']} names no registration or sign-off of this log")
    for e in ev:
        if e["kind"] in ("registration.recorded", "sign-off.recorded", "retry.recorded"):
            if not is_act_by_people(e):
                problems.append(f"{e['kind']} at event {e['seq']} was not recorded by a person with evidence")
            elif e["data"].get("route") == PULL_REQUEST:
                bad, found = merge_problems(study, e["data"]["merge"], "registration-request" if e["kind"] == "registration.recorded" else "sign-off-request")
                if not bad and found["sha"] != e["data"]["merge"].get("manifest_sha"):
                    bad = ["the manifest in the merge commit is not the one the log recorded"]
                pinned = (found or {}).get("manifest", {}).get("log_head") if found else None
                if not bad and isinstance(pinned, dict) and str(pinned.get("seq")).isdigit() and (
                        int(pinned["seq"]) >= len(ev) or ev[int(pinned["seq"])]["hash"] != pinned.get("hash")):
                    bad = [f"the merged request pins event {pinned['seq']} of the study log with a checksum this log does not have there: "
                           "the log was rewritten before the act"]
                problems += [f"{e['kind']} at event {e['seq']}: {b}" for b in bad]
                now_ = live_for(asked, e)
                if standing_of(ev, e, now_) != APPROVED_CHECKED:
                    tried, note = verifications_of(ev, e), last_checked(ev, e)
                    remarks.append(f"{e['kind']} at event {e['seq']} stands as `{MERGE_FOUND}`: git shows the merge and nothing about "
                                   "people" + (f"; asked now, the platform's answer was `{now_['result']}`"
                                               + ("".join("; " + p for p in (now_.get("problems") or [])[:2])) if now_ else "")
                                   + (f" ({note})" if note else "" if tried else " (never verified: run `sf.py verify-acts`)"))
            elif e["data"].get("route") == LOCAL:  # local mode: made on this machine; the ledger, read now, gives its standing
                remarks.append(f"{e['kind']} at event {e['seq']} was made on this machine by {e['actor']} (local mode), standing "
                               f"`{standing_of(ev, e, live_for(asked, e) or local_answer(study, e, factory))}`")
            elif e["kind"] != "retry.recorded":
                remarks.append(f"{e['kind']} at event {e['seq']} was typed at a command line by {e['actor']} (practice): this study "
                               "cannot close as a signed finding")
            if e["kind"] == "retry.recorded":
                remarks.append(f"{e['data']['test']} unblinding {e['data']['n']} was retried by {e['actor']}: {e['data'].get('reason')}")
    start = next((e for e in ev if e["kind"] == "study.started"), None)
    if not registrations:
        remarks.append("not registered: no registration yet")
        req = request_of(ev)
        if req and sha_file(study.d / req["file"]) != req["sha"]:
            remarks.append(f"the request ({req['file']}) changed since the study started; the registration binds whatever it says then")
    else:
        registration = registrations[-1]
        if study.plan_path.is_file() and study.plan_sha() != registration["data"]["plan_sha"]:
            problems.append("the analysis plan on disk is not the registered plan")
        if plan:
            here = study.code_hashes(plan)
            diff = code_difference(registration["data"]["code"], here)
            tool_then, tool_now = registration["data"]["code"].get("(the study tool)"), here.get("(the study tool)")
            if diff:
                problems.append("the code on disk is not the registered code: " + "; ".join(diff[:6]) + ("; and more" if len(diff) > 6 else ""))
            elif tool_then != tool_now and not standing:
                problems.append(f"the code on disk is not the registered code: the study tool itself changed since the registration (registered "
                                f"sha256 {tool_then}, on disk sha256 {tool_now}); open with the registered tool, or registration again")
            elif tool_then != tool_now:
                remarks.append(f"the study tool on disk (sha256 {tool_now}) is not the one the registration recorded (sha256 {tool_then}); "
                               "the unblinding ran with the registered tool, and this check was made by the one on disk")
        req = registration["data"].get("request")
        if req and sha_file(study.d / req["file"]) != req["sha"]:
            problems.append(f"the request ({req['file']}) changed after the registration, or is missing: the registration binds the request with the plan")
        first_registration = registrations[0]["seq"]
        for op in started:
            if op["seq"] < first_registration:
                problems.append("an unblinding started before any registration")
            l_before = [g for g in registrations if g["seq"] < op["seq"]]
            if l_before and (op["data"]["plan_sha"] != l_before[-1]["data"]["plan_sha"]
                             or op["data"]["code"] != l_before[-1]["data"]["code"]):
                problems.append("an unblinding ran on a plan or code that was not the registered pair")
        if any(g["data"].get("after_unblinding") for g in registrations) or (started and registrations[-1]["seq"] > started[0]["seq"]):
            purity.append("the plan was registered again after an unblinding")
    if start and plan and " ".join(str(start["data"].get("question")).split()) != " ".join(str(plan["question"]).split()):
        remarks.append("the question the study was started with and the question in the plan are worded differently; "
                       "the plan's is the one that is registered")
    no_commit = 0
    for op in started:
        drawn = op["data"].get("random_draw") or {}
        if drawn:
            remarks.append(f"the {op['data']['test']} unblinding drew the random hold-out ({', '.join(map(str, drawn.get('members') or []))}) from "
                           f"{drawn.get('from')}" + (f": {drawn.get('practice')}" if drawn.get("could_be_chosen") else "")
                           + (f"; standing `{drawn['standing']}`" if drawn.get("standing") else "")
                           + (f"; the ledger holds {drawn['local_registrations_of_this_study']} local registrations of this study, and the draw is the first's"
                              if (drawn.get("local_registrations_of_this_study") or 0) > 1 else "")
                           + ("; the proposal changed after that registration, so these members are not the ones it would have drawn"
                              if drawn.get("proposal_changed_since_that_registration") else ""))
        if op["data"].get("earlier_unblindings_of_this_window"):
            purity.append("this pair and window were already opened by "
                          + ", ".join(sorted({str(x.get("dir")) for x in op["data"]["earlier_unblindings_of_this_window"]})))
        if not op["data"].get("registration_committed"):
            l_before = [g for g in registrations if g["seq"] < op["seq"]]
            if l_before and l_before[-1]["actor"] == HARNESS_PERSON:
                remarks.append(f"the registration was not in a commit when the {op['data']['test']} unblinding started; it was recorded by the "
                               "blind test harness, which works in throwaway directories (the one named exception)")
            else:
                no_commit += 1
                remarks.append(f"the registration was not in a commit when the {op['data']['test']} unblinding started (event {op['seq']}): "
                               "outside a git work tree nothing but a posted fingerprint shows that the registration came first")
    problems += record_problems(study, ev)
    for e in ev:
        if e["kind"] == "finding.attached" and sha_file(study.d / e["data"]["file"]) != e["data"]["sha"]:
            problems.append(f"the attached finding {e['data']['file']} changed after it was attached, or is missing")
    for t in HELD_OUT_TESTS:
        n = sum(1 for op in standing if op["data"]["test"] == t)
        if n > study.allowed(plan, t):
            problems.append(f"{t}: {n} unblindings against {study.allowed(plan, t)} allowed")
    pending = [t for t in HELD_OUT_TESTS if plan and t in plan["tests"] and not any(op["data"]["test"] == t for op in standing)]
    last_by_test = {c["data"]["test"]: c for c in live}
    registered_plan = bool(plan and registrations and study.plan_sha() == registrations[-1]["data"]["plan_sha"])
    for t, c in last_by_test.items():
        rel = c["data"].get("output_record") or (((plan or {}).get("tests") or {}).get(t) or {}).get("output_record")
        rpath = study.path(rel) if rel else None
        same_output_record = rpath is not None and sha_file(rpath) == c["data"]["output_record_sha"]
        if not same_output_record:
            problems.append(f"the {t} output record on disk is not the one the unblinding wrote")
        dpath = study.path(c["data"]["data"])
        same_data = not c["data"].get("data_sha") or sha_file(dpath) == c["data"]["data_sha"]
        if not same_data:
            problems.append(f"the {t} data on disk is not what the unblinding read")
        for rel, was in (c["data"].get("wrote") or {}).items():  # the other files the plan said the unblinding writes
            if sha_file(study.path(rel)) != was:
                problems.append(f"`{rel}`, which the {t} unblinding wrote, changed after the unblinding or is missing")
        if registered_plan and same_output_record and same_data:
            again, _ = judge(plan, rpath, dpath, c["data"].get("exit"))
            if again != c["data"]["outcomes"]:  # the log is not taken at its word: the registered rules are applied again
                problems.append(f"the {t} output record on disk gives {again} under the registered rules, and the study log says "
                                f"{c['data']['outcomes']}")
            elif is_estimate(plan) and reported_estimates(plan, rpath, again) != c["data"].get("estimates"):
                problems.append(f"the {t} output record on disk reports {reported_estimates(plan, rpath, again)} under the registered plan, and "
                                f"the study log says {c['data'].get('estimates')}")
    if plan and early_data(study, plan, ev):
        problems.append("held-out data is present with no unblinding in the study log")
    for op in unfinished:
        remarks.append(f"the {op['data']['test']} unblinding (event {op['seq']}) was started and not finished: it is used up, "
                       "and it cannot be retried because nothing says what it read")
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
        remarks.append("this study recorded changes to the factory; pass --change-log to check them against the change log")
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
        sig = next((e for e in reversed(ev) if e["kind"] == "sign-off.recorded" and e["seq"] > standing[-1]["seq"]), None)
    ending = f"; closed as {closed['data']['outcome']}" if closed else ""
    if problems:
        status = INVALID
    elif not registrations or not standing:
        status = f"closed before any unblinding ({closed['data']['outcome']})" if closed else "in progress"
    elif purity:
        status = EXPLORATORY
    elif sig and sig["data"]["decision"] == "signed":
        acts = (standing_of(ev, registrations[-1], live_for(asked, registrations[-1])), standing_of(ev, sig, live_for(asked, sig)))
        status = (PRACTICE_SIGNED if PRACTICE in acts else SIGNED if acts == (APPROVED_CHECKED, APPROVED_CHECKED)
                  else LOCAL_SIGNED if all(x in LOCAL_CONFIRMED for x in acts) else AWAITING) + ending
    elif sig:
        status = DECLINED + ending
    elif failed:
        status = f"confirmatory study, held-out data unblinded without a result ({', '.join(failed)})"
    elif pending:
        status = f"confirmatory study, a planned unblinding remains ({', '.join(pending)})"
    elif not att:
        status = NO_FINDING
    elif not verdicts:
        status = NO_REVIEW
    elif "block" in verdicts.values():
        status = "confirmatory study, blocked by review"
    elif not ({registrations[-1]["seq"]} | {c["seq"] for c in live}) <= covered:
        status = "confirmatory study, log fingerprints missing (pass --anchor for the registration and for each finished unblinding)"
    else:
        status = READY
    return {"study": study.d.name, "status": status, "problems": problems, "purity": purity,
            "remarks": remarks, "outcomes": outcomes, "reviews": verdicts,
            "estimates": {c["data"]["test"]: c["data"]["estimates"] for c in live if "estimates" in c["data"]},
            "finding": att["data"]["file"] if att else None,
            "acts": standings(ev, asked), "finding_first_line": finding_line(ev, status, asked) if att else None,
            "acts_asked_now": {k: {"result": v.get("result"), "how": via_words(v), "at": v.get("asked_now_at")} for k, v in asked.items() if v},
            "sign-off": sig["data"]["decision"] if sig else None,
            "closed": closed["data"]["outcome"] if closed else None,
            "unblindings_without_a_committed_registration": no_commit,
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
            "definition": definition_stamp(Path(a.factory), study.last("registration.recorded")),
            "models": models_report(ev, definition_stamp(Path(a.factory), study.last("registration.recorded"))),
            "finished": status.startswith(("confirmatory study", "practice study")) or status == EXPLORATORY,
            "closed": rep["closed"],
            "elapsed_seconds": int((t1 - t0).total_seconds()) if ev else 0,
            "tests": by_test,
            "defects_caught_before_any_unblinding": sum(v["failures"] for v in by_test.values()),
            "unblindings_used": {t: len(unblindings_of(ev, t)[0]) - len(unblindings_of(ev, t)[1])
                              for t in HELD_OUT_TESTS if planned is None or t in planned or unblindings_of(ev, t)[0]},
            "unblindings_allowed": {t: study.allowed(None, t) for t in planned} if planned is not None else None,
            "notes_raised": sum(1 for e in ev if e["kind"] == "note.raised"),
            "acts_by_people": sum(1 for e in ev if e["actor"].startswith(("human:", "platform:"))),
            "acts_by_assistants": sum(1 for e in ev if e["actor"].startswith("agent:")),
            "checks": run_checks(study, Path(a.factory), a.anchor),
            "overclaiming": flags_in_words((study_overclaiming(study, Path(a.factory), ev) or {}).get("flags") or [])}
    (study.d / "scorecard.json").write_text(json.dumps(card, indent=1))
    print(json.dumps(card, indent=1))


def deterministic_scorers(factory: Path) -> list:
    """The factory's deterministic scorers, as (name, check), in the order of their names: every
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
        raise Refused(f"the factory at {factory} has no deterministic scorer (scorers/<name>/scorer.md)")
    return out


REVIEW_BY_NAMES = "declared in a fresh context, not verified"  # the scorecard's word for a review the log shows by names alone


def run_checks(study: Study, factory: Path, posted: list | None = None) -> dict:
    """Evaluate the factory's deterministic scorers against one study. A check
    that cannot be judged yet says `pending`, never `pass`."""
    ev, rep = study.events(), check_log(study, posted)
    finished = [e for e in ev if e["kind"] == "unblinding.finished"]
    started = [e for e in ev if e["kind"] == "unblinding.started"]
    listed = set()
    lf = study.d / "curation-list.json"
    if lf.is_file():
        try:
            listed = {f["id"] for fl in json.loads(lf.read_text())["by_subject"].values() for f in fl}
        except (ValueError, KeyError, TypeError, AttributeError):
            listed = set()
    opened = None if not finished else True
    kinds = {
        "log-checks-out": rep["status"] != INVALID,
        "not-exploratory": opened and rep["status"] != EXPLORATORY,
        "unblindings-within-allowed": opened and all(len(unblindings_of(ev, t)[0]) - len(unblindings_of(ev, t)[1]) <= study.allowed(None, t)
                                                  for t in HELD_OUT_TESTS),
        "no-failed-unblinding": opened and all("run-failed" not in c["data"]["outcomes"].values() for c in finished),
        "registration-committed-before-unblinding": (rep["unblindings_without_a_committed_registration"] == 0) if started else None,
        # factory version 0.49.1: the log shows a verdict by a name that did none of the study; nothing here can show a fresh context
        "review-recorded": (REVIEW_BY_NAMES if rep["reviews"] else False) if opened else None,
        "acts-recorded-by-people": all(is_act_by_people(e) for e in ev if e["kind"] in ACTS_BY_PEOPLE) and (
            True if any(e["kind"] in ACTS_BY_PEOPLE for e in ev) else None),
        "notes-on-curation-list": {e["data"]["id"] for e in open_notes(ev)} <= listed,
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
    if log.name == "unblindings.jsonl":
        raise Refused("the change log is its own .jsonl file, never the record of what has been unblinded")
    why = not_a_change_log(log)
    if why:
        raise Refused(f"{log} cannot be the change log: {why}. The change log is its own file, such as factory/change-log.jsonl")
    study.check_actor(a.by)
    try:
        definition = definition_stamp(Path(a.factory))
    except Refused as r:
        raise Refused(f"{r}; a change record names the factory it was made under")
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


def selftest(*args, **kwargs) -> int:
    """The tool tests itself: tools/selftests/sf.py, run from its source text in this tool's own globals."""
    return _selftests()["selftest"](*args, **kwargs)


def tool_help() -> str:
    """What `sf.py --help` prints, run as a person runs it."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON") or k in KEPT_PYTHON}
    return subprocess.run([sys.executable, str(TOOL), "--help"], capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL).stdout


def started_from_an_analysis() -> str | None:
    """What says this process was started by a script the tools ran (an analysis, or a command of a plan: a test, a
    dry run step, a fetch, the unblinding's analysis), or None. Such a script runs on data and nothing else: one
    that could call a tool of this package would act under any name it liked, a review of its own preliminary result or a registration
    included. The reading is in tools/sandbox.py (`started_under`): a mark in the environment, which a script can
    take off, and the process's ancestry, which it cannot."""
    return sandbox.started_under()


def refuse_inside_an_analysis() -> None:
    why = common.inside_an_analysis(sandbox, ". A script the tools run works on data; it does not call the tools of this package, and nothing it "
                               "leaves running does either. Each tool is called by a role, under its own name, outside any analysis and any step")
    if why:
        raise Refused(why)


DESCRIBE = {'start': 'a study exists; with --request, the request it answers is bound to it by checksum',
    'status': "where the study stands, read from the factory's stages", 'close': 'the study ends: answered already, a signed result, or a recorded decision not to sign',
    'check-plan': 'the analysis plan is complete and well formed',
    'test': 'data already looked at',
    'dry-run': 'a required dry run of what the unblinding depends on (its fetch, the form of the finding)',
    'held-out-change': 'the coordinating step records that what the plan holds out has changed, and why; without it the tests and the registration refuse a plan whose held-out block is not the one on record',
    'criteria-change': "a person's change to the plan's criteria after the simulation study first ran (when they were fixed), recorded with the old and new values and the reason; without it the tests and the registration refuse the changed plan",
    'request-registration': 'write the registration request into the study: an evidence summary in plain words and a manifest of checksums, once the tests have passed on exactly this plan and code and every decision rule has met its criteria. Nothing is registered',
    'check-request': 'does a request still match the files? (the required check of the pull request)',
    'record-registration': "the registration itself, which is a person's act. In a real study it is the merge of the pull request that carries the request, on the protected branch, recorded with --record-merge by the job that follows the merge. What that records is a merge found with git, which says nothing about people. In local mode it is --local, run by the person in a terminal of their own, outside the agent's sandbox, which records it in the acts ledger, standing `approved on this machine`. --local-practice records a registration typed at a command line, for trying the tools out: such a study says so everywhere and never closes as a signed finding", 'verify-acts': 'ask the platform (over https, with a token from the environment) whether the registration and the sign-off are merges of approved pull requests on the protected branch, and record what it said. Only its answer makes an act `approved and checked`; with no network or token the result is `not checked`, never a pass. Anybody can run it, at any time, also on a closed study',
    'unblind': "the access gate fetches the held-out data and runs the registered analysis, once; the unblinding is used up the moment it starts. It needs a registration that git finds as a merge on the protected branch, reachable from what is checked out, whose manifest matches the files; a factory that has not changed since the registration; and the platform's word, asked at the unblinding, that people approved that merge.", 'record-retry': 'a person retries an unblinding whose fetch failed and left nothing behind: the merge of a retry request (--record-merge), in local mode made on this machine (--local), or, for practice, typed (--local-practice)',
    'request-retry': 'write the retry request into the study: the failed unblinding and what the tool checked. Nothing is retried',
    'attach': 'the written finding joins the record; its first line says so when the registration is not verified',
    'review': 'a review agent that did none of the study records approve or block, after the finding',
    'request-sign-off': 'write the sign-off request into the study: the finding, the review, the outcome, and what merging would sign. Nothing is signed',
    'record-sign-off': 'the responsible scientist signed, or declined, which finding, and where: the merge of the pull request that carries the request (--record-merge), in local mode made on this machine (--local), or, for practice, typed (--local-practice)',
    'note': 'something missing or wrong, with evidence',
    'curation-list': 'open notes, for the curating agent',
    'resolve': 'a note is drafted, linked or declined',
    'scorecard': "the factory's checks for this study", 'log-change': 'a change to the factory, with its prediction',
    'fit': "the coordinating agent's fit note at intake: how well the question suits agents, a verdict, and what it needs from a person; advice that blocks nothing",
    'contribution': 'who did each step, from the logs of the study and the exploratory study it came from: a paragraph for a paper, and what the logs cannot show',
    'fingerprint': "the log's fingerprint, to post outside the workspace", 'check-log': 'everything re-checked from the files and against posted fingerprints',
    'unblinding-report': 'what came out of the last unblinding, in the layered shape, for the person',
    'register': "the registration, in local mode, made by the person in a terminal of their own in the repository; it finds the registration request that waits, shows its summary and asks `Approve? [y/N]`",
    'sign-off': "the sign-off, in local mode, made by the person in a terminal of their own; it finds the sign-off request that waits, shows its summary and asks `Sign off? [y/N]`",
    'retry-unblinding': "the retry of an unblinding whose fetch failed and read nothing, in local mode, made by the person; it finds the retry request, shows its summary and asks, and the unblinding may then be tried once more",
    'result': "the result page, RESULT.md, at the finding step: one phone screen, every number and figure filled by the tool from the output record, the agent's plain words in its slots (--file), refused over the scientist's settings or without the number with its interval, the standing or the caveat that changes the conclusion",
    'notebook': 'after the unblinding, on demand: a marimo notebook outside the study whose first cell, "Reproduce the registered result", runs the registered analysis and stops if the number differs, then a section headed "not registered"; it never writes into the study, and its runs are logged beside it',
    'paper-draft': "the writer's only, on demand (or at the sign-off, when the scientist's setting says so): the fact sheet (facts.yaml, every number at the page's digits) and the whole outline beside the studies; with --words, the writer's prose, checked for words a journal does not use, numbers the fact sheet lacks, identifiers, labels, colon chains, repetition and the venue's and genre's lengths, and the draft in full as Markdown and LaTeX (.tex and .bib), merged into your latest version so every unit of yours stands, citations only from the study's library, stamped as a draft with its standing in the header; with --check (the writer's or yours), the draft held to the library; it never edits the finding",
    'manuscript': "the writer's steps, outside the record, each recorded in the manuscript log beside the draft (manuscript-log.jsonl, chained by hash): `place` the literature (a role for every work of the study's library, confirmed in one pass as the scientist told the agent), plan the `figures` (three or four, each a one-sentence message drawn only from output records, approved as told the agent), `draw` them in the sandbox from their data alone, `check-citations` (each sentence that credits a work, against the passage it relies on), `revise` (your edits and the co-authors', from git, and the origin of every paragraph from the differences), `respond` (the response to a referee's report, beside the draft, by its checksum), `readings` and `stands` (the scientist's word on the reading notes and that a drafted section stands, told the agent), `start-again` (their word that the paper starts again, after they deleted its folder in git), `check-log`; it never edits the finding (docs/WRITER.md)",
    'referee': "the referee pass on the paper draft: the review agent's report from a fresh context, each flag quoting a line of the draft, recorded beside it with the draft's checksum, and the marks of its table of works counted into the manuscript log; refused from the name that wrote the draft's words; it changes nothing",
    'routine': "a routine of the factory (factory/routines/), held by the tool between two acts of people: `start` says how many readers the run may start and writes its journal beside the draft (refused while a run is live); `next` hands out what may start now, never more than the bound at once, each with the brief its agent needs; `done` checks one output against its step's contract (a reading note with its evidence header; how the published results divide) and accepts it or refuses it with the reason, a second refusal marking the item failed until the scientist says what to do; `status` says where the run stands, as a table or as JSON. A routine records no word of a person and never decides a study's stage",
    'settings': "the settings in force, every layer read (the factory's floors, the group, the command line, the study for you alone, the study, you), each with the layer that set it; --why KEY for one, --json for all; with --study, a registered study's science settings as its registration froze them",
    'library': "the library, yours (~/.science-factory/library, where full texts stay) and each study's (library.yaml): `add` a work by its DOI or a file, the only way in, with its origin, passages and proposed role; `list` both, `show` one, `role` proposed or confirmed as the scientist told the agent, `passage`, `read` (a later reading of a work: how much was read, and where), `check` (passages and retractions, asked again)",
    'selftest': 'the tool tests itself, attacks included'}  # one line for each command, as the help at the top of this file has it


class _Parser(argparse.ArgumentParser):
    """argparse, with a plain word where a person is likely to slip: `--local` given to a request (factory version 0.47.0)."""

    def error(self, message):
        if "--local" in message and any(str(w).startswith("request-") for w in sys.argv[1:2]):
            message += (". A request takes no `--local`: the factory says the mode. In local mode the person then makes the act with "
                        "one short command, `uv run tools/sf.py register`, `sign-off` or `retry-unblinding`")
        super().error(message)


def build_parser() -> argparse.ArgumentParser:
    """Every command and every option, spelled out. No abbreviation is taken (`--b` is not `--by`): a check that
    reads a command before it runs must see the same options the tool will."""
    ap = _Parser(description=_grouped_help("sf.py", "sf: the study tool. It keeps the order of a confirmatory study's events "
                                                          "in a hash-chained log, runs a plan's steps sandboxed, and holds the two acts by people.", [
        ("For agents:", ["start", "check-plan", "test", "dry-run", "request-registration", "request-sign-off", "request-retry", "unblind", "verify-acts",
                         "held-out-change", "criteria-change", "review", "attach", "result", "notebook", "paper-draft", "manuscript", "routine", "referee", "note", "curation-list", "resolve", "close", "fit", "status",
                         "fingerprint", "check-log", "scorecard", "contribution", "unblinding-report"]),
        ("For people (an agent may not): in local mode one short command each, in your own terminal", ["register", "sign-off", "retry-unblinding"]),
        ("For people, the long forms: --local in local mode, --local-practice to try the tools out", ["record-registration --local", "record-sign-off --local",
                                                                                                    "record-retry --local", "record-registration --local-practice",
                                                                                                    "record-sign-off --local-practice", "record-retry --local-practice"]),
        ("For workflows (the jobs that follow a merged pull request):", ["check-request", "record-registration --record-merge", "record-sign-off --record-merge",
                                                                          "record-retry --record-merge"]),
        ("For anyone:", ["settings", "library"]),
        ("For maintainers:", ["log-change", "selftest"])], DESCRIBE),
        formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    sub = ap.add_subparsers(dest="cmd", required=True, metavar="<command>", parser_class=_Parser)

    def add(name, fn, *args):
        p = sub.add_parser(name, allow_abbrev=False, description=DESCRIBE.get(name))
        p.add_argument("--study", required=True, help="the study directory")
        if by in args and not any(names == ["--model"] for names, _ in args):
            args = (*args, model, cost)
        for names, kw in args:
            p.add_argument(*names, **kw)
        p.add_argument(*settings_set[0], **settings_set[1])
        p.set_defaults(fn=fn)

    settings_set = (["--set"], {"action": "append", "default": None, "dest": "set", "metavar": "KEY=VALUE",
                                "help": "a setting for this one command, the command line's layer (docs/SETTINGS.md): above the study's and "
                                        "yours, below the group's and the floors; repeatable"})

    by = (["--by"], {"required": True, "help": "who acts: human:<id> or agent:<id>"})
    model = (["--model"], {"default": None, "help": "the model that acts, when an agent does: required with --by agent:<id>, declared "
                                                    "by the caller and recorded in the event; a person's event needs none"})
    cost = (["--cost"], {"default": None, "help": "optional, for an agent's event: what its step cost, as NAME=NUMBER pairs ("
                                               + ", ".join(COST_KEYS) + "), declared by the caller like the model and proven by nothing"})
    anchor = (["--anchor"], {"action": "append", "default": None,
                             "help": "SEQ:HASH, a log fingerprint posted outside the workspace; repeatable"})
    evidence = (["--evidence"], {"default": None, "help": "https URL, host name and all, of the person's approving review or comment"})
    proc = (["--factory"], {"default": str(FACTORY), "help": "the factory, a folder rooted at factory.yaml (default: factory/, this factory's own)"})
    comment = (["--comment"], {"default": None, "help": "free text kept with the event"})
    held_out = (["--test"], {"default": "held-out", "help": "which test on held-out data (default: held-out)"})
    add("start", cmd_start, (["--id"], {"required": True}), (["--question"], {"required": True}), by,
        (["--request"], {"default": None, "help": "the request this study answers; bound by checksum, and by the registration with the plan"}),
        (["--from-own-claim"], {"default": None, "dest": "from_own_claim", "metavar": "ENTRY:CANDIDATE",
                                "help": "the question tests a claim of your own work, confirmed in your library (`library confirm`): the request and the "
                                        "start record it, and the result page, the request to sign off and the reviews say so"}),
        (["--asked-by"], {"default": None, "dest": "asked_by", "help": "the person who asked, as human:<id>"}),
        (["--held-out-data"], {"default": None, "dest": "held_out_data",
                            "help": "a proposal of the next release (tools/held_out.py): its cut-off is bound at the start. Not with a hand-over, "
                                    "which brings the exploratory study's"}),
        (["--working-data"], {"default": None, "dest": "working_data", "action": "append",
                              "help": "with --held-out-data: a file of the working data, bound by checksum at the start (repeat for each)"}))
    add("check-plan", cmd_check_plan)
    add("test", cmd_test, (["what"], {"help": "simulation-study or working-data"}), by)
    add("dry-run", cmd_dry_run, (["--id"], {"required": True}), by)
    practice = (["--local-practice"], {"action": "store_true", "dest": "local_practice",
                                       "help": "practice mode: record this act from the command line, with no pull request. For trying "
                                               "the tools out; the study says so everywhere and never closes as a signed finding"})
    local = (["--local"], {"action": "store_true", "dest": "local",
                           "help": "local mode: the person makes this act on this machine, in a terminal of their own, outside the agent's "
                                   "sandbox; refused unless it can write the acts ledger, which that sandbox cannot"})
    record_merge = (["--record-merge"], {"default": None, "dest": "record_merge", "metavar": "COMMIT",
                                         "help": "record this act from the merge commit of its approved pull request (run by the job that follows the merge)"})
    platform_rec = (["--platform-record"], {"default": None, "dest": "platform_record",
                                            "help": "the JSON file the recording job wrote from the platform's record of the pull request. "
                                                    "The names in it are recorded as handed to the tool and verify nothing"})
    recommend = (["--recommend"], {"required": True,
                                   "help": "the agent's recommendation to the person: " + "; ".join(f"{k}, {v}" for k, v in common.RECOMMENDATIONS.items())
                                           + ". Shown at the top as the agent's view, never as the decision"})
    why = (["--why"], {"required": True, "help": f"why the agent recommends it, in {common.WHY_WORDS} words or fewer, read at a glance"})
    asked = (["--asked"], {"action": "append", "default": None, "metavar": "QUESTION=ANSWER",
                           "help": "a question the agent asked the person and their answer in their words, shown under \"What you told the agent\"; repeatable"})
    add("request-registration", cmd_request_registration, by, proc, recommend, why, asked)
    add("request-sign-off", cmd_request_sign_off, by, proc, anchor, (["--decision"], {"required": True, "help": "signed or declined"}),
        recommend, why, asked)
    add("check-request", cmd_check_request, proc, (["--act"], {"required": True, "help": "registration or sign-off"}))
    add("record-registration", cmd_registration, by, evidence, proc, practice, local, record_merge, platform_rec)
    add("unblind", cmd_unblind, held_out, by, proc, practice)
    add("unblinding-report", cmd_unblinding_report, held_out, proc, (["--out"], {"default": None, "help": "also write it to this file"}))
    add("verify-acts", cmd_verify_acts, by, proc,
        (["--report-only"], {"action": "store_true", "dest": "report_only", "help": "ask and print, and write nothing into the study log"}))
    add("held-out-change", cmd_held_out_change, by, (["--reason"], {"required": True, "help": "why what is held out changed; the registration shows it"}))
    add("criteria-change", cmd_criteria_change, by,
        (["--reason"], {"required": True, "help": "why the criteria changed after the simulation study first ran, in a sentence"}),
        (["--told-by"], {"default": None, "dest": "told_by", "help": "the person who asked for the change, in words; required when an agent records it"}))
    add("record-retry", cmd_retry, held_out, by, evidence, proc, practice, local, record_merge, platform_rec, (["--reason"], {"default": None}))
    add("request-retry", cmd_request_retry, held_out, by, proc, (["--reason"], {"required": True, "help": "what failed, in a few words"}),
        recommend, why, asked)
    add("review", cmd_review, by, (["--verdict"], {"required": True}), (["--file"], {"required": True}))
    add("attach", cmd_attach, by, (["--file"], {"required": True}))
    add("result", cmd_result, by, proc, (["--file"], {"required": True, "help": "the agent's words for the page (YAML): means, caveats, and sections when the settings add any"}))
    add("notebook", cmd_notebook, by, (["--out"], {"default": None, "help": "the folder to write it in (default: notebooks/<STUDY>/ beside the studies); never inside the study"}))
    add("paper-draft", cmd_paper_draft, by, proc, (["--out"], {"default": None, "help": "the folder to write it in (default: paper-drafts/<STUDY>/ beside the studies); never inside the study"}),
        (["--words"], {"default": None, "help": "the writer's words for the draft (YAML, the slots of words-template.yaml): checked, then the draft in full; without it, the fact sheet and the skeleton"}),
        (["--no-compile"], {"action": "store_true", "dest": "no_compile", "help": "do not compile the .tex, even where tectonic or pdflatex is here"}),
        (["--rewrite-yours"], {"action": "append", "default": None, "dest": "rewrite_yours", "metavar": "FIRST_WORDS",
                               "help": "a paragraph of yours, by its first words, that the scientist, asked, said the writer may rewrite; with --told-by and --in-words"}),
        (["--told-by"], {"default": None, "dest": "told_by", "help": "the scientist's name in words, as they gave it, with --rewrite-yours"}),
        (["--in-words"], {"default": None, "dest": "in_words", "help": "what the scientist said, in their own words, with --rewrite-yours"}),
        (["--check"], {"action": "store_true", "help": "write nothing: hold draft.md as it stands (the Introduction and the Discussion written in) to the study's "
                                                       "library: every citation an entry, the works relied on in its paragraphs, a contradicting work discussed in the Discussion, nothing retracted"}))
    build_manuscript_parser(sub.add_parser("manuscript", allow_abbrev=False, description=DESCRIBE.get("manuscript")),
                            "who acts: agent:<id>, the writer (an agent also gives --model)", settings_set)
    build_routine_parser(sub.add_parser("routine", allow_abbrev=False, description=DESCRIBE.get("routine")), settings_set)
    add("referee", cmd_referee, by, proc, (["--file"], {"required": True, "help": "the referee's report (Markdown), with its ```flags block"}),
        (["--out"], {"default": None, "help": "the paper draft's folder (default: paper-drafts/<STUDY>/ beside the studies)"}))
    add("record-sign-off", cmd_sign_off, by, evidence, anchor, comment, proc, practice, local, record_merge, platform_rec,
        (["--decision"], {"default": None, "help": "signed or declined; a recorded merge takes it from the merged request"}))
    add("note", cmd_note, by, *NOTE_OPTIONS)
    add("curation-list", cmd_curation_list)
    add("resolve", cmd_resolve, by, *RESOLVE_OPTIONS)
    add("close", cmd_close, by, comment, anchor, (["--outcome"], {"required": True}), (["--cite"], {"default": None}))
    add("status", cmd_status, proc, (["--finding"], {"action": "store_true",
                                                     "help": "print the finding in force under a first line that says how the study's two acts stand now"}),
        (["--json"], {"action": "store_true", "help": "print the status as JSON even at a terminal (it is JSON whenever the output is not a terminal)"}))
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
    for name in PLAIN_ACTS:  # local mode: the person's act, one short command run in the repository (factory version 0.47.0)
        p = sub.add_parser(name, allow_abbrev=False, description=DESCRIBE.get(name))
        p.add_argument("--study", default=None, help="the study, when you want to name it; by default the tool finds the request that waits")
        p.add_argument("--by", default=None, help="who acts, as human:<your id>; by default your name from git's settings (user.email, else user.name)")
        p.add_argument("--factory", default=str(FACTORY), help="the factory (default: factory/, this factory's own)")
        p.set_defaults(fn=cmd_plain_act)
    p = sub.add_parser("settings", allow_abbrev=False, description=DESCRIBE.get("settings"))
    p.add_argument("--factory", default=str(FACTORY), help="the study repository's factory/ (default: factory/, this factory's own)")
    p.add_argument("--study", default=None, help="a study: once it is registered, its science settings are shown as its registration froze them")
    p.add_argument("--why", default=None, metavar="KEY", help="one setting: its value, the layer that set it, and every other layer that set it")
    p.add_argument("--json", action="store_true", help="print every setting as JSON (schema science-factory/settings/v1)")
    p.add_argument(*settings_set[0], **settings_set[1])
    build_library_parser(sub.add_parser("library", allow_abbrev=False, description=DESCRIBE.get("library")),
                         "who acts: human:<id> or agent:<id> (an agent also gives --model)")
    sub.add_parser("selftest", allow_abbrev=False, description="the tool tests itself, attacks included")
    return ap


def main() -> int:
    a = build_parser().parse_args()
    try:
        refuse_dirty_environment()  # every command, the selftest included
        refuse_inside_an_analysis()
        if a.cmd == "selftest":
            return selftest()
        SETTINGS_CLI[:] = list(getattr(a, "set", None) or [])  # the command line's layer of the settings (factory version 0.52.0)
        twice = sorted({w.split("=", 1)[0] for w in SETTINGS_CLI if [x.split("=", 1)[0] for x in SETTINGS_CLI].count(w.split("=", 1)[0]) > 1})
        if twice:
            print("note: --set gives " + ", ".join(twice) + " more than once; the last one counts", file=sys.stderr)
        if a.cmd == "settings":
            return cmd_settings(a)
        if a.cmd == "library":
            return a.fn(a)
        if a.cmd in PLAIN_ACTS:
            a.fn(a)
            return 0
        global LIVE
        LIVE = {}  # this command asks the platform about each act once, at the first point that needs it
        study = Study(a.study)
        study.factory = getattr(a, "factory", None)  # the factory whose study repository's settings it reads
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
    except PermissionError as e:  # factory version 0.49.1: a folder this command may not write is said as that, not as a malformed file
        print(f"REFUSED: this command may not write {e.filename or 'where it needs to'} ({e.strerror or 'permission denied'}): inside the "
              "agent's sandbox only the folders it was given can be written. Nothing more was done", file=sys.stderr)
        return 2
    except (KeyError, TypeError, ValueError, AttributeError, OSError) as e:  # malformed files are refusals, not crashes
        print("REFUSED: a file in the study is malformed or missing, and the tool could not read it. Run check-plan, then "
              f"check-log, to find which (for whoever maintains the tool: {type(e).__name__}: {e})", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
