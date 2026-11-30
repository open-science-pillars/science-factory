#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml"]
# ///
"""check_factory: is this folder a science factory's definition, and what
did a change to it change?

A science factory is defined as code: a folder of YAML and Markdown files
rooted at `factory.yaml`. This tool reads such a folder and gives one of
three results. It runs no language model and it edits nothing.

  valid          exit 0   every rule below holds
  invalid        exit 1   at least one rule is broken; each is printed
  not validated  exit 2   the tool could not tell: the folder or a file in
                          it cannot be read, the schema version is one this
                          tool does not know, a git ref a benchmark names
                          cannot be looked up here, a vendored copy's source
                          cannot be reached to re-check it. This is never a
                          pass.

The tree it reads (the path is the name: a resource is called what its
folder or file is called, and nothing inside a file can rename it):

  factory.yaml                        identity, defaults, the stages, the two acts by people
  agents/<name>/agent.md              one agent: settings and permissions in front matter, instructions in the body
  agents/<name>/skills/<skill>/       a skill that agent alone uses
  skills/<skill>/SKILL.md             a skill two or more agents use
  harnesses/<name>/harness.yaml       what starts an agent, and the models it can start
  runners/<name>.yaml                 where a job computes
  scorers/<name>/scorer.md            one check: deterministic (the tool works it out) or a judge (a rubric for a model)
  benchmarks/<suite>/suite.yaml       a blind test suite; its cases in cases/<case>.yaml
  automations/<name>/automation.md    what would start work without a person (declared; no trigger is built)
  templates/, checkers.yaml, change-log.jsonl

The rules, by name (the name is printed with each broken rule):

  form        the schema version is known; every key is a key this schema
              has (an unknown key is refused, and so is a key given twice);
              every file sits at a path of the tree above; names are lower
              case words joined by hyphens; nothing is a symlink
  references  everything named resolves to a file: an agent's harness,
              model (one the harness lists; a concrete model, never a
              router and never `auto`) and runner; the coordinator; who
              does each stage; each stage's checks and each deterministic
              scorer's check (names the study tool can evaluate); a
              scorer's agents and a judge's model; a benchmark's
              configurations and cases; a runner's contract (the twelve
              keys factory.yaml lists); a pinned checker's checksum
  roles       the agent files, the `agents` block of factory.yaml and the
              skills say the same thing (every rule of check_roles.py, which has no command line of its own)
  acts        the acts by people are exactly the stages people do, and no
              agent may call them
  skills      a skill's name is used once; a skill in an agent's own
              folder is named by that agent; a shared skill is named by
              two agents or more
  firewall    every scorer declares what it reads, from a fixed list of
              kinds of material; a judge reads nothing written after an
              opening of held-out data; no scorer that reads such material
              may carry `selfImprovement: true`; a benchmark case is a
              planted truth on synthetic data or on observation metadata,
              never real held-out data
  acceptance  an acceptance suite keeps no case and no seed in the
              definition, shares no case with a design suite, and every
              agent's `must_never_see` lists what the suite says must
              never be seen
  automations an automation is marked not wired and starts only a stage
              that agents do before the lock
  mcp         every MCP server an agent names is declared once in factory.yaml
              (`mcp_servers`): a command or an https address, not both; a
              package its launcher runs names an exact version (an image, its
              digest); `env` lists the names of the environment variables it
              needs and no value, and no file of the definition holds a value
              for a declared name; no word of a command or part of an address
              looks like a credential written out; a `uv` command is exactly
              `uv run [--no-config] --script tools/<tool>.py` and its options;
              no agent names a server for people, and a command that runs the
              factory server is for people whatever its name
  extensions  every reference (skills/<ref>.yaml, agents/<a>/skills/<ref>.yaml,
              knowledge/<base>.yaml, methods/<ref>.yaml) is of the known form,
              pinned to a full commit (a branch or a tag is refused), with an
              address that carries no credentials; its vendored copy under
              vendor/ is there, was fetched for this pin, and is the bytes it
              records, file by file, with nothing added; fetched again from its
              source at that commit, it is the same bytes (a source that cannot
              be reached here leaves the definition not validated); no copy is
              left that no reference names; a referenced skill's name is used
              once, unless the reference says it `replaces` a local skill, which
              the summary names; a skill's front-matter `name` is its folder's;
              the own knowledge base is a folder of pages of its own
              (tools/extensions.py)

What it cannot check is printed with every result: who really merged a
lock, which model really answered (a model is declared, by the definition
and by whoever calls the tools, and nothing proves it), whether a person
read a finding and then edited a prompt by hand, and whether the files a
harness rendered are up to date (that harness's own `--check` says).

Usage:
  check_factory.py [ROOT] [--repository DIR]     validate (ROOT defaults to the `factory/` folder beside tools/)
  check_factory.py --summary OLD NEW             what changed between two definition trees, in plain words;
                                                 a tree is a folder, or git:<ref>:<path> for a folder at a git ref
  check_factory.py --checksum [ROOT]             the checksum of the definition tree, as the lock binds it
  check_factory.py --selftest                    every rule, with a definition that breaks it
"""
import sys

sys.dont_write_bytecode = True
# The clean start, the uv configuration guard and the source-only loader, held once in tools/_start.py and run from its
# source text before anything is imported (docs/WHAT-IS-ENFORCED.md, rows 1.19 and 1.34).
_start = __file__.replace("\\", "/").rpartition("/")[0] + "/_start.py"
exec(compile(open(_start, encoding="utf-8").read(), _start, "exec", dont_inherit=True), globals())

import argparse  # noqa: E402
import contextlib  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import stat  # noqa: E402
import subprocess  # noqa: E402
import tarfile  # noqa: E402
import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

import yaml  # noqa: E402
import importlib.util  # noqa: E402


HERE = Path(__file__).resolve().parent
REPO = HERE.parent
common = neighbour("common")  # what the tools share: checksums, YAML read once a key, the code of a tree, git by policy
SCHEMAS = ("science-factory/v1alpha1",)
NAME = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
MODEL = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:@/-]{1,99}$")
NOT_A_MODEL = ("auto", "router", "routers/", "inherit", "default", "none", "unknown", "model", "any")
SHA = re.compile(r"^[0-9a-f]{64}$")

# What a stage's `done_when` may name, and the checks a deterministic scorer may name: the study tool evaluates
# exactly these (sf.py tests that the two lists and its own are the same).
STAGE_CHECKS = ("started", "plan-complete", "tests-pass", "rehearsals-pass", "locked", "openings-complete", "finding-attached",
                "reviewed", "steward-decided", "notes-resolved", "closed")
SCORER_CHECKS = ("log-checks-out", "not-exploratory", "openings-within-allowed", "no-failed-opening", "lock-committed-before-opening",
                 "review-recorded", "acts-recorded-by-people", "notes-on-curation-list", "overclaiming")
BEFORE_THE_LOCK = ("started", "plan-complete", "tests-pass", "rehearsals-pass")  # the checks of the stages an automation may start

# The firewall's fixed list: the kinds of material a scorer may say it reads. The line between the two halves is
# the first opening of held-out data in a study: what was written before it, and what was written from it on.
MATERIAL = {
    "request": "the scientist's request, as bound when the study or exploration started",
    "plan": "the analysis plan, as the lock bound it (or as it stands, in a study nothing has been opened in)",
    "known-answer-tests": "the receipts of the known-answer tests, the working data and the rehearsals, as run before any opening",
    "code": "the code the plan binds (the method, its scripts and what they import), each file by the checksum a test, a rehearsal or the lock bound before any opening",
    "pre-lock-log": "the study log up to the first opening of held-out data: the start, the tests, the rehearsals, the lock",
    "exploration-log": "an exploration's log: what was set aside, every look, every choice",
    "lead": "an exploration's lead, as recorded",
    "review-before-opening": "a review recorded before any opening: of a lead, or of a plan",
    "transcript-before-opening": "what an agent was asked and answered, kept by a harness, finished before any opening",
}
POST_OPENING = {
    "opening-outcome": "what an opening of held-out data produced: its receipt and how each rule came out",
    "finding": "the written finding",
    "post-opening-log": "the study log from the first opening on: openings, the finding, reviews, the signature, the close",
    "review-after-opening": "a review recorded after an opening",
    "transcript-after-opening": "what an agent was asked and answered after an opening",
}
CANNOT_CHECK = (
    "who really merged a lock or signed: a clone cannot show it, so an act is `verified` only on the platform's answer to `sf.py verify-acts`",
    "which model really answered: a model is declared by the definition and by whoever calls the tools, never proven",
    "whether a person or an agent read a finding and then changed a prompt by hand: the firewall covers scorers, judges and what feeds a proposal",
    "whether an agent can reach the acceptance set by another road: `must_never_see` is instruction, and a harness's per-call check when a platform calls it",
    "whether the files a harness rendered are up to date: run that harness's own check (factory/harnesses/claude-code/render.py --check)",
    "what an MCP server from outside this package does with the calls and credentials it is given: the definition declares it, pins it and names who may call it, and nothing here reads its code",
    "whether the protected branch an act names is protected, who may approve there, and whether the workflow that records a merge is installed: the repository's settings on the platform say that (factory/harnesses/github/README.md is the checklist), and `sf.py verify-acts` asks the platform about one act at a time",
)


class NotValidated(Exception):
    """The tool could not tell. Never a pass."""


# ---------------------------------------------------------------- reading
load_yaml = common.load_yaml  # a key given twice is a YAML error


def front_matter(text: str) -> tuple:
    """(front matter as a mapping, body). Raises ValueError when there is none that parses."""
    end = text.find("\n---\n", 4)
    if not text.startswith("---\n") or end < 0:
        raise ValueError("no front matter (the file begins with `---`, the settings, then `---`)")
    fm = load_yaml(text[4:end])
    if not isinstance(fm, dict):
        raise ValueError("the front matter is not a mapping")
    return fm, text[end + 5:]


sha_bytes = common.sha_bytes


def files_of(root: Path) -> list:
    """Every file of the tree, as paths from the root, sorted: every file, a bytecode folder's included, so that the
    checksum binds whatever is there (and the validator refuses bytecode: a definition is source)."""
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() or p.is_symlink())


# The tools a definition is run with, by name: the files of tools/ beside factory/. A file there that is not one of these
# (a module named like one the tools import, a bytecode folder, anything left behind) is refused at the lock and the
# opening, because a tool loads its neighbours from that folder.
TOOL_FILES = ("_start.py", "benchmark.py", "check_factory.py", "check_roles.py", "common.py", "doctor.py", "explore.py", "extensions.py", "factory_server.py", "factory_update.py", "fence.py",
              "fresh_data.py", "hub.py", "knowledge.py", "openings.py", "report.py", "scorers.py", "sf.py", "stac.py", "waiting.py", "wiki_server.py")
# each tool's self-test, beside the tools in a folder of its own and bound with them
TOOL_FILES += tuple(f"selftests/{t}" for t in TOOL_FILES if t not in ("_start.py", "common.py", "fence.py"))
# the parts of the two largest tools, each run in its tool's globals where it stood
TOOL_FILES += tuple(f"parts/sf/{p}.py" for p in ("log", "plan", "steps", "release", "acts", "shared")) + tuple(
    f"parts/explore/{p}.py" for p in ("dates", "looks", "lead", "so_what"))


def is_bytecode(rel: str) -> bool:
    return "__pycache__" in rel.split("/") or rel.endswith((".pyc", ".pyo"))


def tools_checksum(tools: Path) -> dict:
    """The checksum of the tools the definition is run with: every file of tools/, by path, sha256 and mode, in the way
    the definition tree is bound. The lock binds it beside the definition's, and a change to either blocks the opening."""
    tools = Path(tools).resolve()
    listed = [entry_of(tools, rel) for rel in files_of(tools)] if tools.is_dir() else []
    return {"sha256": sha_bytes(json.dumps(listed, separators=(",", ":")).encode()), "files": len(listed)}


def unbound_files(factory: Path, tools: Path) -> list:
    """What is present under factory/ or tools/ and bound by nothing a tool trusts, in words: any bytecode (a
    `__pycache__` folder, a .pyc file), anything in tools/ that is not one of the tools, and any symlink. Python would
    load bytecode in place of a source file whose time and size it names, so it is refused, not merely hashed."""
    out = []
    for label, root in (("factory/", Path(factory)), ("tools/", Path(tools))):
        if not root.is_dir():
            continue
        for d in sorted(q for q in root.rglob("__pycache__")):
            out.append(f"{label}{d.relative_to(root).as_posix()}: a bytecode folder, which Python would load in place of the source beside it")
        for rel in files_of(root):
            if is_bytecode(rel) and "__pycache__" not in rel.split("/"):
                out.append(f"{label}{rel}: a bytecode file")
            elif (root / rel).is_symlink():
                out.append(f"{label}{rel}: a symlink")
            elif label == "tools/" and rel not in TOOL_FILES and "__pycache__" not in rel.split("/"):
                out.append(f"tools/{rel}: not one of the tools ({', '.join(TOOL_FILES)}), and a tool loads its neighbours from this folder")
    return out


# A definition, or a repository's tools, that a command is pointed at may sit in a workspace nobody vouches for. The tools
# load code from there (a definition's harness verifier, the parsers of a repository's tools), so they compare it first with
# their own, byte for byte, as the factory server does, and refuse code that differs unless told to run it (USE_ITS_CODE).
# The words of the stub's comment, in every tool and harness script (the self-test's A6-09 check reads them)
STUB_WORDS = ("The clean start, the uv configuration guard and the source-only loader, held once in tools/_start.py and run from its",
              "source text before anything is imported (docs/WHAT-IS-ENFORCED.md, rows 1.19 and 1.34).")
USE_ITS_CODE = "--use-workspace-code"
USE_ITS_CODE_HELP = ("run the code of a definition or of tools that are not this package's own (refused without it): for a workspace "
                     "you trust; the output then says so in capitals")


code_of = common.code_of  # every file a tool could run or load, by path, with its checksum; a link as a link


def foreign_code(definition: Path | None, repository: Path | None = None) -> list:
    """The files of code, in a definition tree that is not this package's own factory/ and in the tools/ of a repository that
    is not this package's own, that differ from this package's own, by path. Empty when there are none."""
    out = []
    if definition is not None and Path(definition).resolve() != (REPO / "factory").resolve():
        out += [f"factory/{k}" for k in common.code_differing((REPO / "factory").resolve(), Path(definition).resolve())]
        if Path(definition).is_symlink():
            out.append("factory/: a link")
    if repository is not None and Path(repository).resolve() != REPO.resolve() and (Path(repository) / "tools").exists():
        out += [f"tools/{k}" for k in common.code_differing(HERE, (Path(repository) / "tools").resolve())]
    return out


def foreign_code_words(found: list, where: str, allowed: bool) -> str:
    """What a tool says about code that is not its own: a refusal, or, when told to run it, a warning in capitals."""
    listed = ", ".join(found[:4]) + (f" and {len(found) - 4} more" if len(found) > 4 else "")
    if allowed:
        return (f"USING THE WORKSPACE'S OWN CODE, NOT THIS PACKAGE'S: {where} carries code that differs from the tools that are running "
                f"({listed}), and {USE_ITS_CODE} says to run it. Nothing here vouches for that code")
    return (f"{where} carries code that is not this package's own ({listed}): this tool would load it and run it in its own name. Run "
            f"that workspace's own tools on it, or pass {USE_ITS_CODE} if you trust it")


def acts_change_problems(root: Path, spec: dict | None = None) -> list:
    """Why the definition's acts by people (`procedure.acts_by_people`, with the `procedure.platform` they share) are not a
    recorded change, in words; empty when they are. A record of the change log names them by checksum (`sf.py log-change` writes it) under the version the
    definition gives, and no record names other acts under that same version: who approves an act, how many, and whether
    held-out data may be opened on a lock nobody verified change only with the version, on the record."""
    root = Path(root)
    if spec is None:
        try:
            spec = load_yaml((root / "factory.yaml").read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError, UnicodeDecodeError):
            return ["factory.yaml cannot be read"]
    records = []
    with contextlib.suppress(OSError, UnicodeDecodeError):
        for ln in (root / "change-log.jsonl").read_text(encoding="utf-8").splitlines():
            with contextlib.suppress(ValueError):
                r = json.loads(ln)
                if isinstance(r, dict) and isinstance(r.get("context"), dict):
                    records.append(r["context"])
    want, version, out = acts_sha256(spec), str((spec or {}).get("version")), []
    if not any(c.get("acts_sha256") == want for c in records):
        out.append(f"factory.yaml: `procedure.acts_by_people`, with the `procedure.platform` they share (sha256 {want[:16]}), is not the block any record of the change log names. "
                   "Who approves an act, how many, and whether held-out data may be opened on a lock nobody verified are changes people "
                   "approve: give the definition a new version and record the change (`sf.py log-change`, which names this block by "
                   "checksum), so the summary of the change and the lock request show it")
    clash = sorted({str(c.get("acts_sha256"))[:16] for c in records if c.get("acts_sha256") not in (None, want)
                    and str(c.get("definition_version")) == version})
    if clash:
        out.append(f"factory.yaml: the acts by people are not the ones the change log recorded under this same version ({version}; it "
                   f"recorded {', '.join(clash)}): a change to the acts by people changes the version")
    return out


def acts_sha256(spec) -> str:
    """The checksum of the definition's acts by people as the tools read them (`procedure.acts_by_people`, each pull request
    with the fields of `procedure.platform` in it), as a change-log record names it: a change to the platform the acts read
    is a change to the acts."""
    acts = ((spec or {}).get("procedure") or {}).get("acts_by_people") if isinstance(spec, dict) else None
    if isinstance(acts, dict):
        acts = common.acts_declared(spec)
    return sha_bytes(json.dumps(acts, sort_keys=True, default=str).encode())


def entry_of(base: Path, rel: str) -> tuple:
    """One file of a tree as the checksum binds it: its path, the sha256 of its bytes, and its mode as git carries
    a mode (`100755` when its owner may execute it, `100644` when not). A symlink is bound as a link, by the text of
    its target, and is never followed: the same bytes reached through a link are not the same entry. Only the
    executable bit is bound, because the other permission bits depend on the machine that made the clone and a
    checksum has to come out the same on every clone; a file made writable by everybody is therefore not seen here."""
    p = base / rel
    if p.is_symlink():
        return (rel, "link:" + os.readlink(p), "120000")
    return (rel, sha_bytes(p.read_bytes()), "100755" if p.stat().st_mode & stat.S_IXUSR else "100644")


def tree_checksum(root: Path) -> dict:
    """The checksum of a definition tree: every file by path, sha256 and mode (a link by its target), except the
    change log, which is a record about the definition and grows after each change is tried."""
    root = Path(root).resolve()
    listed = [entry_of(root, rel) for rel in files_of(root) if rel != "change-log.jsonl"]
    return {"sha256": sha_bytes(json.dumps(listed, separators=(",", ":")).encode()), "files": len(listed)}


def links_in(root: Path) -> list:
    """Every symlink in a definition tree, as paths from the root. A definition holds none: the tools refuse one."""
    root = Path(root).resolve()
    return [rel for rel in files_of(root) if (root / rel).is_symlink()]


def extensions_module():
    """tools/extensions.py, from beside this file: how references and their vendored copies are read."""
    return neighbour("extensions")


def skill_dirs(root: Path) -> dict:
    """{skill name: (scope, folder)}; scope is `shared` or the agent whose own skill it is. The skills references include
    are among them, from their vendored copies (factory/vendor/), a referenced skill that `replaces` a local one in that
    one's place. A name used twice otherwise keeps the local one and is reported by the validator."""
    return extensions_module().skill_dirs(Path(root))


def skill_checksums(root: Path) -> dict:
    """Each skill of the tree by the checksum of everything in its folder, with whose it is."""
    root = Path(root).resolve()
    out = {}
    for name, (scope, d) in skill_dirs(root).items():
        listed = [entry_of(d, rel) for rel in files_of(d)]
        out[name] = {"scope": scope, "sha256": sha_bytes(json.dumps(listed, separators=(",", ":")).encode())}
    return out


def agents_of(root: Path) -> dict:
    """{agent: front matter} for every agent file that parses."""
    out = {}
    for f in sorted((Path(root) / "agents").glob("*/agent.md")):
        try:
            out[f.parent.name] = front_matter(f.read_text(encoding="utf-8"))[0]
        except (ValueError, yaml.YAMLError, OSError):
            continue
    return out


def declared_models(root: Path) -> dict:
    """What each agent's definition declares: its harness, its model and its runner, after the defaults. Declared,
    never proven."""
    root = Path(root).resolve()
    try:
        defaults = load_yaml((root / "factory.yaml").read_text(encoding="utf-8")).get("agentDefaults") or {}
    except (OSError, yaml.YAMLError, AttributeError):
        defaults = {}
    out = {}
    for name, fm in agents_of(root).items():
        out[name] = {k: fm.get(k, defaults.get(k)) for k in ("harness", "model", "runner")}
        out[name]["skills"] = sorted(str(c)[6:] for c in fm.get("may_call") or [] if str(c).startswith("skill:"))
    return out


def stamp(root: Path) -> dict:
    """Which factory this is, for a lock or a status line: the tree's checksum, the version it gives itself, the
    models its agents declare and the skills they use by checksum."""
    root = Path(root).resolve()
    try:
        spec = load_yaml((root / "factory.yaml").read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as e:
        raise NotValidated(f"the definition at {root} has no factory.yaml that can be read ({e})")
    if not isinstance(spec, dict):
        raise NotValidated(f"{root / 'factory.yaml'} is not a mapping")
    tree = tree_checksum(root)
    models = declared_models(root)
    used = sorted({s for m in models.values() for s in m["skills"]})
    sums = skill_checksums(root)
    return {"sha256": tree["sha256"], "files": tree["files"], "name": spec.get("name"), "version": spec.get("version"),
            "schemaVersion": spec.get("schemaVersion"),
            "models": {a: {k: m[k] for k in ("harness", "model")} for a, m in models.items()},
            "skills": {s: sums[s]["sha256"] for s in used if s in sums},
            "extensions": {rel: {k: v for k, v in pin.items() if k in ("kind", "source", "commit", "include", "replaces", "vendored_sha256")}
                           for rel, pin in extensions_module().pins(root).items()}}


# ---------------------------------------------------------------- the schema
# A spec is a type, a list of one spec, ("one", values), ("map", spec) for a mapping with free keys, or a mapping
# of keys to specs, where a key ending in `!` is required. Unknown keys are refused.
TEXT, NUMBER, WHOLE, FLAG, ANY = "text", "number", "whole number", "true or false", "anything"
# How an act by people is made. `pull-request`: a person approves and merges a pull request on a protected branch,
# so who acted is the platform's record. `practice`: typed at a command line, for trying the tools out; a study
# whose acts were made that way never closes as a signed finding.
ACT_ROUTES = ("pull-request", "practice", "local")  # local: made on this machine, kept in a ledger the agent's sandbox cannot write (harnesses/local/)
# The so what and the knowledge acceptance: the person's word to the agent (the default), a pull request carried as the lock is
# (for a group that wants one), or typed. The lock, the signature and the void stay pull requests: nothing irreversible rests on
# what a person told an agent.
STEER_ROUTES = ("told-the-agent", "pull-request", "practice")
SO_WHAT_ANSWERS = ("worth-confirming", "try-instead", "not-interesting", "needs-an-expert")  # the answers explore.py takes, and no others
# How the platform may bring an approved pull request onto the protected branch, and what the study tool accepts.
# `merge`: a merge commit with two parents, the request reachable from the second parent only; git shows that shape.
# `squash`: one new commit with one parent, which git alone cannot tell from an ordinary commit, so it stands as
# `merge found, people not verified` until the platform says it is the pull request's merge. A rebase merge is not
# accepted: it rewrites the approved commits, and nothing in the history says where the pull request began.
MERGE_METHODS = ("merge", "squash")
# What the opening of held-out data needs of the lock's standing: `verified` (the default: the platform is asked at
# the opening), and nothing weaker can be declared. A place with no network says so at the opening, by an option
# that is logged; it is not a setting of the definition.
OPENING_NEEDS = ("verified", "confirmed-on-this-machine")  # the second for a local lock only
# Whether a person may open held-out data on a lock nobody verified (`open-held-out --people-not-verified REASON`).
# Left out, it is refused: the exception is something people approve in the definition, not something typed.
UNVERIFIED_OPENING = ("refused", "allowed-with-a-reason")
REPOSITORY = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9._-]{1,100}$")  # owner/name on the platform
ACT_REQUESTS = {"lock": "tools/sf.py request-lock", "signature": "tools/sf.py request-signature"}  # what an agent may call instead
STRINGS = [TEXT]
FACTORY = {
    "schemaVersion!": TEXT, "name!": TEXT, "version!": TEXT, "description!": TEXT, "alias": TEXT, "product": TEXT, "by_products": STRINGS,
    "home": {"name!": TEXT, "repositories!": STRINGS, "borrows": [ANY], "stewards": TEXT, "holds": ("map", TEXT),
                   "shared_across_factories": STRINGS, "registry": TEXT, "audience": ("one", ("one-scientist", "group"))},
    "agentDefaults!": {"harness!": TEXT, "model!": TEXT, "runner!": TEXT},
    "procedure!": {
        "coordinator!": TEXT, "study_kinds": ("map", TEXT),
        "request": {"fields": STRINGS, "questions_back": TEXT, "fit_note": TEXT, "ways_to_hold_data_out": STRINGS},
        "people": ("map", TEXT),
        "agents!": ("map", {"does!": TEXT, "may_not": TEXT, "must": TEXT, "never_sees": STRINGS, "runs": TEXT}),
        "separations": ("map", {"rule!": TEXT, "held_by!": TEXT, "not_held_by_the_tool": TEXT}),
        "stages!": [{"id!": TEXT, "done_by!": ANY, "done_when!": STRINGS, "does!": TEXT, "ends_early_when": STRINGS}],
        "platform": {"harness": TEXT, "repository": TEXT, "protected_branch": TEXT, "merge_methods": [("one", MERGE_METHODS)], "approvals": WHOLE},
        "acts_by_people!": ("map", {"who!": STRINGS, "command!": TEXT, "route!": ("one", ACT_ROUTES), "opening_needs": ("one", OPENING_NEEDS),
                                    "opening_without_verification": ("one", UNVERIFIED_OPENING), "shows": STRINGS, "evidence!": TEXT,
                                    "not_held_by_the_tool": TEXT}),
        "so_what": {"who!": STRINGS, "command!": TEXT, "route!": ("one", STEER_ROUTES), "answers!": STRINGS, "evidence!": TEXT,
                    "not_held_by_the_tool": TEXT},
        "knowledge_acceptance": {"who!": STRINGS, "route!": ("one", STEER_ROUTES), "evidence": TEXT, "not_held_by_the_tool": TEXT},
        "rules_for_people": STRINGS},
    "scripts": {"python!": TEXT, "package_index!": TEXT},
    "knowledge": {"own": TEXT},
    "mcp_servers": ("map", {"description!": TEXT, "command": STRINGS, "url": TEXT, "env": ANY, "tools": STRINGS, "for_people": FLAG,
                            "package": {"name!": TEXT, "version!": TEXT, "registry!": ("one", ("npm", "pypi", "oci"))}}),
    "where_it_runs": {"default!": TEXT, "tests": TEXT, "opening_held_out_data": TEXT},
    "runner_contract!": {"keys!": ("map", TEXT), "rules_for_every_runner": STRINGS},
    "measure": {"scorecard": TEXT, "judges": TEXT, "blind_test_of_the_system": TEXT,
                "improving_the_procedure": {"rule": TEXT, "change_log": TEXT, "firewall": TEXT, "later": TEXT}},
}
AGENT = {"description!": TEXT, "harness": TEXT, "model": TEXT, "runner": TEXT, "mcp_servers": STRINGS, "may_call!": STRINGS, "must_never_see!": STRINGS,
         "reads!": STRINGS, "writes!": STRINGS, "hands_on!": [{"what!": TEXT, "to!": TEXT}]}
HARNESS = {"description!": TEXT, "starts!": TEXT, "models!": ANY, "status!": ("one", ("built", "built, not exercised", "specified")),
           "holds": STRINGS, "by_instruction_only": STRINGS,
           # a harness that keeps the acts in a ledger on one machine (local mode) says where the ledger is and what Claude Code is told
           "ledger": {"path!": TEXT, "claude_code_settings!": ANY},
           # a harness that carries the acts by people says where its platform answers and what a verification asks it
           "platform": {"name!": TEXT, "api!": TEXT, "token_from!": STRINGS, "token_needs!": STRINGS, "asks!": STRINGS, "proves!": STRINGS,
                        "does_not_prove!": STRINGS, "proxy": TEXT}}
RUNNER = {"description!": TEXT, "platform": {"os!": TEXT, "arch!": TEXT, "linux": {"dockerImage!": TEXT}},
          "status!": ("one", ("built", "specified")), "basis!": TEXT, "for!": STRINGS, "contract!": ("map", TEXT), "open_questions!": STRINGS}
SCORER = {"description!": TEXT, "type!": ("one", ("deterministic", "judge")), "check": TEXT, "reads!": STRINGS, "selfImprovement!": FLAG,
          "agents": STRINGS, "labels": [{"value!": TEXT, "score!": NUMBER, "description": TEXT}], "passingScore": NUMBER,
          "samplingRate": NUMBER, "model": TEXT, "harness": TEXT, "applies_to": ("one", ("study", "exploration")), "phrases": TEXT}
PHRASES = {"phrases!": [{"pattern!": TEXT, "why!": TEXT, "when": ("one", ("not-supported",)), "unless": TEXT}],
           "precision": {"digits_beyond_uncertainty!": WHOLE}}
DEFINITION_REF = {"path": TEXT, "ref": TEXT}
SUITE = {
    "name!": TEXT, "description!": TEXT, "set!": ("one", ("design", "acceptance")),
    "target!": {"procedure!": ("one", ("confirming",)), "method!": TEXT, "plan!": TEXT},
    "configurations!": [{"name!": TEXT, "definition!": DEFINITION_REF}], "repetitions!": WHOLE, "known_answer_cases": WHOLE,
    "cases": STRINGS,
    "generated": {"count!": WHOLE, "truths!": [NUMBER], "seed!": {"env!": TEXT}, "kept": TEXT},
    "must_never_see": STRINGS,
    "comparison!": {"stated!": TEXT, "baseline!": TEXT, "candidate!": TEXT, "primary!": ("one", ("wrong_verdicts", "false_support_rate", "missed_true_rate")),
                    "margin!": NUMBER, "alpha!": NUMBER, "must_not_be_worse!": [("one", ("wrong_verdicts", "false_support_rate", "missed_true_rate"))],
                    "noise": TEXT},
}
CASE = {"title!": TEXT,
        "sampling!": {"kind!": TEXT, "generator!": TEXT, "seed!": WHOLE, "from": TEXT},
        "truth!": {"quantity!": TEXT, "planted!": NUMBER, "planted_by!": TEXT, "the_idea_is_true!": FLAG},
        "seal!": {"where!": TEXT, "opened_by!": TEXT},
        "tags": STRINGS}
AUTOMATION = {"description!": TEXT, "wired!": FLAG, "stage!": TEXT, "agent": TEXT,
              "triggers!": [{"provider!": ("one", ("schedule", "github", "webhook", "factory")), "event!": TEXT, "filter": ("map", ANY),
                             "schedule": {"name!": TEXT, "cron!": TEXT}}],
              "idempotency": STRINGS}
CHECKERS = {"checkers!": [{"name!": TEXT, "what!": TEXT, "from": TEXT, "path": TEXT, "sha256!": TEXT}]}


def conforms(obj, spec, where: str) -> list:
    """Every way `obj` does not have the form `spec` says, in words."""
    if spec == ANY:
        return []
    if spec == TEXT:
        return [] if isinstance(obj, str) and obj.strip() else [f"{where}: is text, and not empty"]
    if spec == NUMBER:
        return [] if isinstance(obj, (int, float)) and not isinstance(obj, bool) else [f"{where}: is a number"]
    if spec == WHOLE:
        return [] if isinstance(obj, int) and not isinstance(obj, bool) and obj >= 1 else [f"{where}: is a whole number, one or more"]
    if spec == FLAG:
        return [] if isinstance(obj, bool) else [f"{where}: is true or false"]
    if isinstance(spec, list):
        if not isinstance(obj, list):
            return [f"{where}: is a list"]
        return [q for i, x in enumerate(obj) for q in conforms(x, spec[0], f"{where}[{i}]")]
    if isinstance(spec, tuple) and spec[0] == "one":
        return [] if obj in spec[1] else [f"{where}: is one of {', '.join(map(str, spec[1]))} (it is `{obj}`)"]
    if isinstance(spec, tuple) and spec[0] == "map":
        if not isinstance(obj, dict):
            return [f"{where}: is a mapping"]
        return [q for k, v in obj.items() for q in conforms(v, spec[1], f"{where}.{k}")]
    if not isinstance(obj, dict):
        return [f"{where}: is a mapping"]
    known = {k.rstrip("!"): (k.endswith("!"), v) for k, v in spec.items()}
    p = [f"{where}: the key `{k}` is not one this schema has (known here: {', '.join(sorted(known))})" for k in obj if k not in known]
    p += [f"{where}: the key `{k}` is required" for k, (need, _) in known.items() if need and k not in obj]
    for k, (_, sub) in known.items():
        if k in obj:
            p += conforms(obj[k], sub, f"{where}.{k}" if where else k)
    return p


sha_of = common.sha_plain_file  # the sha256 of a plain file, or None when there is none


def model_problem(model) -> str | None:
    """Why a value is not a concrete model, or None."""
    m = str(model or "")
    if not MODEL.match(m):
        return "it is not a model's name"
    if m.casefold() in NOT_A_MODEL or m.casefold().startswith(("auto-", "auto:", "router:", "routers/")):
        return ("it is a router or a stand-in, not a concrete model: which model runs a stage has to be knowable before it "
                "runs, so that a lock can bind it")
    return None


# ---------------------------------------------------------------- the rules
def allowed_path(rel: str) -> bool:
    """Is this a place the definition tree has for a file?"""
    parts = rel.split("/")
    if rel in ("factory.yaml", "checkers.yaml", "change-log.jsonl", "README.md", "harnesses/README.md"):
        return True
    top = parts[0]
    if top == "templates" and len(parts) >= 2:
        return True
    if top == "skills" and len(parts) >= 3:
        return True
    if top == "vendor" and len(parts) >= 3:      # a vendored copy: the files a reference names, as fetched (tools/extensions.py)
        return True
    if extensions_module().is_reference_path(rel):  # a reference: skills/<ref>.yaml, agents/<a>/skills/<ref>.yaml, knowledge/, methods/
        return True
    if top == "agents" and len(parts) == 3 and parts[2] == "agent.md":
        return True
    if top == "agents" and len(parts) >= 5 and parts[2] == "skills":
        return True
    if top == "harnesses" and len(parts) >= 3:
        return True
    if top == "runners" and len(parts) == 2 and rel.endswith(".yaml"):
        return True
    if top == "scorers" and len(parts) == 3 and parts[2] in ("scorer.md", "phrases.yaml"):
        return True
    if top == "automations" and len(parts) == 3 and parts[2] == "automation.md":
        return True
    if top == "benchmarks" and len(parts) == 3 and parts[2] in ("suite.yaml", "README.md"):
        return True
    if top == "benchmarks" and len(parts) == 4 and parts[2] == "cases" and rel.endswith(".yaml"):
        return True
    return False


def names_in(rel: str) -> list:
    """The names a path gives its resources: the folder or file each is called by."""
    parts = rel.split("/")
    if parts[0] in ("agents", "harnesses", "scorers", "automations", "benchmarks") and len(parts) >= 3:
        out = [parts[1]]
        if parts[0] == "agents" and len(parts) >= 4 and parts[2] == "skills":
            out.append(parts[3].removesuffix(".yaml") if len(parts) == 4 else parts[3])
        if parts[0] == "benchmarks" and len(parts) == 4:
            out.append(parts[3].removesuffix(".yaml"))
        return out
    if parts[0] == "skills" and len(parts) >= 2:
        return [parts[1].removesuffix(".yaml") if len(parts) == 2 else parts[1]]
    if parts[0] in ("knowledge", "methods") and len(parts) == 2:
        return [parts[1].removesuffix(".yaml")]
    if parts[0] == "runners" and len(parts) == 2:
        return [parts[1].removesuffix(".yaml")]
    return []


def check_roles_module():
    spec = _source_spec("check_roles", HERE / "check_roles.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def git_has(ref: str, cwd: Path) -> bool | None:
    """Does this commit exist? None when git cannot say here."""
    try:
        done = common.git("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}", policy="inherited", cwd=cwd, text=True)
    except OSError:
        return None
    if done.returncode == 0:
        return True
    inside = common.git("rev-parse", "--is-inside-work-tree", policy="inherited", cwd=cwd, text=True)
    return False if inside.returncode == 0 and inside.stdout.strip() == "true" else None


def validate(root: Path, repository: Path | None = None) -> tuple:
    """(problems, not_validated): two lists of sentences, each beginning with the rule's name. An empty pair is
    `valid`; anything in the second is `not validated`, whatever is in the first."""
    root = Path(root)
    p, nv = [], []

    def bad(rule: str, text: str) -> None:
        p.append(f"{rule}: {text}")

    if root.is_symlink() or not root.is_dir():
        return [], [f"form: {root} is not a folder, so there is no definition to read"]
    root = root.resolve()
    repository = (Path(repository) if repository else root.parent).resolve()
    fy = root / "factory.yaml"
    if not fy.is_file():
        return [], [f"form: {root} has no factory.yaml: a definition is rooted at that file"]
    try:
        spec = load_yaml(fy.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as e:
        return [], [f"form: factory.yaml cannot be read ({e})"]
    except yaml.YAMLError as e:
        return [f"form: factory.yaml does not parse ({' '.join(str(e).split())[:200]})"], []
    if not isinstance(spec, dict):
        return ["form: factory.yaml is not a mapping"], []
    version = spec.get("schemaVersion")
    if version is None:
        return ["form: factory.yaml carries no `schemaVersion`, so nothing says which form these files are in"], []
    if version not in SCHEMAS:
        return [], [f"form: the schema version `{version}` is not one this tool knows ({', '.join(SCHEMAS)}); it cannot say whether "
                    "the definition is valid, and does not guess"]
    for q in conforms(spec, FACTORY, ""):
        bad("form", "factory.yaml" + (": " if not q.startswith(":") else "") + q.lstrip(": "))

    # ---- form: every file has a place, every name is a name, nothing is a link
    rels = files_of(root)
    for rel in rels:
        f = root / rel
        if f.is_symlink() or any(q.is_symlink() for q in f.parents if root in q.parents or q == root):
            bad("form", f"{rel} is a symlink (or sits under one): a definition is the files themselves, so that its checksum covers what is read")
            continue
        if is_bytecode(rel):
            bad("form", f"{rel} is bytecode: a definition is source, and Python would load bytecode in place of the source beside it, "
                        "which the checksum of the source does not show. Remove it")
            continue
        if not allowed_path(rel):
            bad("form", f"{rel} is at no place the definition tree has for a file (the tree is listed in this tool's help)")
        for n in names_in(rel):
            if not NAME.match(n):
                bad("form", f"{rel}: `{n}` is not a name (lower case words joined by hyphens): the path is the name")

    def read(rel: str, schema: dict, markdown: bool):
        """A resource file, checked for form; None when it does not parse (which is reported)."""
        try:
            text = (root / rel).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as e:
            nv.append(f"form: {rel} cannot be read ({e})")
            return None
        try:
            obj = front_matter(text)[0] if markdown else load_yaml(text)
        except (ValueError, yaml.YAMLError) as e:
            bad("form", f"{rel}: {' '.join(str(e).split())[:200]}")
            return None
        if "name" in (obj if isinstance(obj, dict) else {}) and schema is not SUITE:
            bad("form", f"{rel}: carries a `name`; the name of this resource is its path, and nothing in the file can change it")
            obj = {k: v for k, v in obj.items() if k != "name"}
        found = conforms(obj, schema, "")
        for q in found:
            bad("form", f"{rel}{'' if q.startswith(':') else ': '}{q}")
        return obj if isinstance(obj, dict) else None

    agents = {rel.split("/")[1]: read(rel, AGENT, True) for rel in rels if re.fullmatch(r"agents/[^/]+/agent\.md", rel)}
    harnesses = {rel.split("/")[1]: read(rel, HARNESS, False) for rel in rels if re.fullmatch(r"harnesses/[^/]+/harness\.yaml", rel)}
    runners = {rel.split("/")[1].removesuffix(".yaml"): read(rel, RUNNER, False) for rel in rels if re.fullmatch(r"runners/[^/]+\.yaml", rel)}
    scorers = {rel.split("/")[1]: read(rel, SCORER, True) for rel in rels if re.fullmatch(r"scorers/[^/]+/scorer\.md", rel)}
    automations = {rel.split("/")[1]: read(rel, AUTOMATION, True) for rel in rels if re.fullmatch(r"automations/[^/]+/automation\.md", rel)}
    suites = {rel.split("/")[1]: read(rel, SUITE, False) for rel in rels if re.fullmatch(r"benchmarks/[^/]+/suite\.yaml", rel)}
    cases = {(rel.split("/")[1], rel.split("/")[3].removesuffix(".yaml")): read(rel, CASE, False)
             for rel in rels if re.fullmatch(r"benchmarks/[^/]+/cases/[^/]+\.yaml", rel)}
    for h in sorted({rel.split("/")[1] for rel in rels if rel.startswith("harnesses/") and rel.count("/") >= 2} - set(harnesses)):
        bad("form", f"harnesses/{h}/ has no harness.yaml: a harness says what it starts and which models it can start")
    for s in sorted({rel.split("/")[1] for rel in rels if rel.startswith("benchmarks/") and rel.count("/") >= 2} - set(suites)):
        bad("form", f"benchmarks/{s}/ has no suite.yaml")
    if not agents:
        bad("form", "the definition has no agent (agents/<name>/agent.md)")

    # ---- references
    proc = spec.get("procedure") if isinstance(spec.get("procedure"), dict) else {}
    stages = [s for s in proc.get("stages") or [] if isinstance(s, dict)]
    defaults = spec.get("agentDefaults") if isinstance(spec.get("agentDefaults"), dict) else {}

    def models_of(harness: str):
        h = harnesses.get(harness) or {}
        return h.get("models")

    def execution(where: str, harness, model, runner) -> None:
        if harness not in harnesses:
            bad("references", f"{where}: the harness `{harness}` is not a folder in harnesses/")
        why = model_problem(model)
        if why:
            bad("references", f"{where}: the model `{model}`: {why}")
        elif harness in harnesses:
            listed = models_of(harness)
            if listed != "any" and (not isinstance(listed, list) or model not in listed):
                bad("references", f"{where}: the model `{model}` is not one the harness `{harness}` lists (harnesses/{harness}/harness.yaml, `models`)")
        if runner is not None and runner not in runners:
            bad("references", f"{where}: the runner `{runner}` is not a file in runners/")

    for name, h in harnesses.items():
        m = (h or {}).get("models")
        if h is not None and m != "any" and not (isinstance(m, list) and m and all(isinstance(x, str) and not model_problem(x) for x in m)):
            bad("form", f"harnesses/{name}/harness.yaml: `models` is the word any, or a list of concrete models")
    execution("factory.yaml, agentDefaults", defaults.get("harness"), defaults.get("model"), defaults.get("runner"))
    for name, fm in agents.items():
        if fm is not None:
            execution(f"agents/{name}/agent.md", fm.get("harness", defaults.get("harness")), fm.get("model", defaults.get("model")),
                      fm.get("runner", defaults.get("runner")))
    if proc.get("coordinator") not in agents:
        bad("references", f"factory.yaml: the coordinator `{proc.get('coordinator')}` is not an agent (agents/<name>/agent.md)")
    seen_ids = set()
    for st in stages:
        sid = st.get("id")
        if sid in seen_ids:
            bad("form", f"factory.yaml: the stage `{sid}` is given twice")
        seen_ids.add(sid)
        who = st.get("done_by")
        if who != "people" and not (isinstance(who, list) and who and all(isinstance(x, str) for x in who)):
            bad("form", f"factory.yaml: stage {sid}: `done_by` is the word people, or a list of agents")
        elif who != "people":
            for a in who:
                if a not in agents:
                    bad("references", f"factory.yaml: stage {sid} is done by `{a}`, which is not an agent")
        names = st.get("done_when") if isinstance(st.get("done_when"), list) else []
        if not names:
            bad("references", f"factory.yaml: stage {sid}: `done_when` names nothing, so nothing would say the stage is finished")
        for n in names:
            if n not in STAGE_CHECKS:
                bad("references", f"factory.yaml: stage {sid}: `done_when` names `{n}`, which the study tool cannot check "
                                  f"(it can check: {', '.join(STAGE_CHECKS)})")
    pins = spec.get("scripts") if isinstance(spec.get("scripts"), dict) else {}
    if "python" in pins and not re.fullmatch(r"3\.\d{1,2}(\.\d{1,3})?", str(pins["python"])):
        bad("form", f"factory.yaml: scripts.python is `{pins['python']}`, which is not a Python version such as 3.13: the interpreter "
                      "every script runs under is pinned by version, never by a path or a program's name")
    if "package_index" in pins and not re.fullmatch(r"https://[A-Za-z0-9.-]+(:\d+)?(/[A-Za-z0-9._~/-]*)?", str(pins["package_index"])):
        bad("form", f"factory.yaml: scripts.package_index is `{pins['package_index']}`, which is not an https address of a package index")
    where = spec.get("where_it_runs") if isinstance(spec.get("where_it_runs"), dict) else {}
    for k in ("default", "tests"):
        if k in where and where[k] not in runners:
            bad("references", f"factory.yaml: where_it_runs.{k} names `{where[k]}`, which is not a file in runners/")
    contract = (spec.get("runner_contract") or {}).get("keys") if isinstance(spec.get("runner_contract"), dict) else None
    for name, r in runners.items():
        if r is not None and isinstance(contract, dict) and isinstance(r.get("contract"), dict) and set(r["contract"]) != set(contract):
            odd = sorted(set(r["contract"]) ^ set(contract))
            bad("references", f"runners/{name}.yaml: its contract table does not have exactly the keys factory.yaml lists under "
                              f"runner_contract.keys (differs in: {', '.join(odd)})")
    ck = root / "checkers.yaml"
    if ck.is_file():
        try:
            listed = load_yaml(ck.read_text(encoding="utf-8"))
        except (yaml.YAMLError, OSError) as e:
            listed = None
            bad("form", f"checkers.yaml does not parse ({' '.join(str(e).split())[:160]})")
        if listed is not None:
            for q in conforms(listed, CHECKERS, ""):
                bad("form", f"checkers.yaml{'' if q.startswith(':') else ': '}{q}")
            for c in (listed.get("checkers") or []) if isinstance(listed, dict) else []:
                if not isinstance(c, dict):
                    continue
                if not SHA.match(str(c.get("sha256") or "")):
                    bad("references", f"checkers.yaml: the checker `{c.get('name')}` is not pinned by a sha256 of 64 hex digits")
                elif c.get("path"):
                    f = (repository / str(c["path"]))
                    if not f.is_file():
                        bad("references", f"checkers.yaml: the checker `{c.get('name')}` names the file {c['path']}, which is not there")
                    elif sha_bytes(f.read_bytes()) != c["sha256"]:
                        bad("references", f"checkers.yaml: the file {c['path']} is not the bytes that are pinned (its checksum differs)")

    # ---- roles: the agent files, the procedure's block and the skills agree
    if (repository / "tools").is_dir():
        try:
            for q in check_roles_module().problems(repository, root):
                bad("roles", q)
        except (OSError, yaml.YAMLError, KeyError, TypeError, AttributeError) as e:
            nv.append(f"roles: the role check could not run ({type(e).__name__}: {e})")
    else:
        nv.append(f"roles: {repository} has no tools/ folder, so the commands the agents may call cannot be looked up; name the "
                  "repository the tools are in with --repository")

    # ---- acts: exactly the stages people do, and no agent may call them
    acts = proc.get("acts_by_people") if isinstance(proc.get("acts_by_people"), dict) else {}
    by_people = {st.get("id") for st in stages if st.get("done_by") == "people"}
    if set(acts) != by_people:
        bad("acts", f"factory.yaml: `acts_by_people` names {sorted(acts)}, and the stages people do are {sorted(by_people)}; an act "
                    "by a person is a stage only people do, and the two lists are the same")
    for act, a in acts.items():
        cmd = (a or {}).get("command") if isinstance(a, dict) else None
        for name, fm in agents.items():
            if fm and cmd and cmd in [str(c) for c in fm.get("may_call") or []]:
                bad("acts", f"agents/{name}/agent.md: may_call holds `{cmd}`, which is the {act}: an act of people, and no agent may call it")
        if isinstance(a, dict) and a.get("route") == "pull-request" and not a.get("shows"):
            bad("acts", f"factory.yaml: the {act} is a pull request and `shows` is empty: it lists the evidence a person is shown before approving")
        if isinstance(a, dict) and a.get("route") == "practice" and any(k in a for k in ("opening_needs", "opening_without_verification")):
            bad("acts", f"factory.yaml: the {act} is declared as practice (typed at a command line) and still says what the opening needs of "
                        "a lock on the platform: say one or the other, so nobody reads a practice factory as one whose acts are pull requests")
    # ---- the platform: where the acts are carried and asked about, written once (`procedure.platform`); every act that is a
    # pull request reads all of it, so no two acts can name different repositories, branches or numbers of approvals
    platform = proc.get("platform") if isinstance(proc.get("platform"), dict) else None
    routes = {a.get("route") for a in acts.values() if isinstance(a, dict)}
    so_route = (proc.get("so_what") or {}).get("route") if isinstance(proc.get("so_what"), dict) else None
    told = sorted(act for act, a in acts.items() if isinstance(a, dict) and a.get("route") == "told-the-agent")
    if told:  # the schema refuses it too; said here in words, because this is the line the tiers draw
        bad("acts", f"factory.yaml: the {', '.join(told)} is declared `told-the-agent`: a lock, a signature or a void is a person's approval of a "
                    "pull request, verified with the platform, and never the person's word to an agent, because fresh data is opened and "
                    "findings are signed on it")
    if "pull-request" in routes:
        plat = platform or {}
        if platform is None:
            bad("acts", "factory.yaml: the acts are pull requests and the definition has no `procedure.platform`: it names the harness, "
                        "the repository, the protected branch, the merge methods and the approvals the acts are carried and asked about by")
        if plat.get("harness") not in harnesses:
            bad("acts", f"factory.yaml: the acts are pull requests, and the platform's `harness` ({plat.get('harness')}) is not a folder in "
                        "harnesses/: the harness is what carries the request and records the merge")
        if not str(plat.get("protected_branch") or "").strip():
            bad("acts", "factory.yaml: the acts are pull requests and the platform names no `protected_branch` for the merge to land on")
        if not isinstance(plat.get("approvals"), int) or isinstance(plat.get("approvals"), bool) or plat["approvals"] < 1:
            bad("acts", "factory.yaml: the acts are pull requests and the platform's `approvals` is not a whole number of at least 1: an "
                        "act by people needs somebody other than the pull request's author to approve it")
        if not REPOSITORY.fullmatch(str(plat.get("repository") or "")):
            bad("acts", "factory.yaml: the acts are pull requests and the platform's `repository` does not name the repository on the "
                        "platform where the studies live, as owner/name: the verification asks the platform about that repository and "
                        "no other, so it is declared here, under the checksum, and not read from a clone's own settings")
        if not plat.get("merge_methods"):
            bad("acts", "factory.yaml: the acts are pull requests and the platform's `merge_methods` is empty: it lists how the platform "
                        "may bring the approved request onto the protected branch (merge, squash); the study tool accepts no other shape of commit")
        api = ((harnesses.get(plat.get("harness")) or {}).get("platform") or {}).get("api") if isinstance(harnesses.get(plat.get("harness")), dict) else None
        if plat.get("harness") in harnesses and not str(api or "").startswith("https://"):
            bad("acts", f"factory.yaml: the acts are pull requests, and their harness ({plat.get('harness')}) names no `platform.api` that begins "
                        "with https://: without it nothing can ask the platform who approved, and an act stays at `merge found, people not verified`")
    elif "local" in routes:
        plat = platform or {}
        if plat.get("harness") != "local" or set(plat) - {"harness"}:
            bad("acts", "factory.yaml: the acts are local (made on this machine) and `procedure.platform` is not `harness: local` and nothing "
                        "else: local mode names no repository, branch, approvals or merge methods, which nobody would ask")
        if not ((harnesses.get("local") or {}).get("ledger") or {}).get("path"):
            bad("acts", "factory.yaml: the acts are local and harnesses/local/harness.yaml names no `ledger.path`: the ledger the agent's "
                        "sandbox may read and never write is what a local act rests on")
        for act, a in acts.items():
            if isinstance(a, dict) and a.get("opening_needs") not in (None, "confirmed-on-this-machine"):
                bad("acts", f"factory.yaml: the {act} is local, and a local lock opens fresh data on `confirmed-on-this-machine`, not "
                            f"`{a.get('opening_needs')}`")
            if isinstance(a, dict) and "opening_without_verification" in a:
                bad("acts", f"factory.yaml: the {act} is local and says `opening_without_verification`, which is about a platform nobody asks here")
    elif platform is not None:
        if any(k in platform for k in ("protected_branch", "approvals", "merge_methods")):
            bad("acts", "factory.yaml: the acts are declared as practice (typed at a command line) and the platform still names a branch, "
                        "approvals or merge methods: say one or the other, so nobody reads a practice factory as one whose acts are pull requests")
        if so_route == "pull-request":
            bad("acts", "factory.yaml: the so what is a pull request and the acts are declared as practice (typed): the so what is carried "
                        "on the platform as the lock is, so declare the acts as pull requests too, or the so what as told the agent or practice")
        else:
            bad("acts", "factory.yaml: the acts and the so what are declared as practice (typed) and `procedure.platform` still names a "
                        "harness or a repository nobody asks: say one or the other")
    for act, a in acts.items():
        if isinstance(a, dict) and a.get("route") == "pull-request" and a.get("opening_needs") not in (None, "verified"):
            bad("acts", f"factory.yaml: the {act} is a pull request, and a lock on the platform opens fresh data only when `verified`")
        if act != "lock" and isinstance(a, dict) and "opening_without_verification" in a:
            bad("acts", f"factory.yaml: the {act} says `opening_without_verification`, which belongs to the lock: only the lock opens "
                        "held-out data")
    if len({(a or {}).get("route") for a in acts.values() if isinstance(a, dict)}) > 1:
        bad("acts", "factory.yaml: one act is a pull request and the other is practice: a study with a typed act never closes as a signed "
                    "finding, so a factory declares both acts the same way")

    # ---- the acts by people change only under a new version, with a record of the change log that names them
    if acts:
        for q in acts_change_problems(root, spec):
            bad("acts", q)

    # ---- the so what: a person's answer to a reviewed lead, which no agent may call
    so = proc.get("so_what")
    if so is None:
        bad("acts", "factory.yaml: `procedure.so_what` is missing: it says who answers whether a reviewed lead is worth confirming, and by "
                    "which route; the exploring tool hands no lead over without that answer")
    elif isinstance(so, dict):
        for name, fm in agents.items():
            if fm and str(so.get("command")) in [str(c) for c in fm.get("may_call") or []]:
                bad("acts", f"agents/{name}/agent.md: may_call holds `{so.get('command')}`, the so what: a person's answer, and no agent may call it")
        if so.get("command") != "tools/explore.py so-what":
            bad("acts", "factory.yaml: `so_what.command` is `tools/explore.py so-what`, the one command that records it")
        if list(so.get("answers") or []) != list(SO_WHAT_ANSWERS):
            bad("acts", f"factory.yaml: `so_what.answers` are the four the exploring tool takes, in order: {', '.join(SO_WHAT_ANSWERS)}")
    for name, block in (("so_what", so), ("knowledge_acceptance", proc.get("knowledge_acceptance"))):
        if isinstance(block, dict) and block.get("route") == "pull-request" and "pull-request" not in routes:
            bad("acts", f"factory.yaml: `{name}` is a pull request and the acts by people are not: it is carried on the platform as the lock "
                        "is, so the acts are pull requests too, with their `procedure.platform`")

    # ---- MCP servers: declared once, named by agents, pinned where a package, credentials from the environment only
    for q in mcp_problems(root, spec, agents):
        bad("mcp", q)

    # ---- skills: one name, one scope, and the scope is true
    seen = {}
    for rel in rels:
        m = re.fullmatch(r"(skills|agents/([^/]+)/skills)/([^/]+)/SKILL\.md", rel)
        if m:
            seen.setdefault(m.group(3), []).append(m.group(2) or "shared")
    ext = extensions_module()
    for name, places in ext.referenced_skills(root).items():  # a skill a reference includes is held to the same rules
        scope, _folder, _ref, replaces = places[0]
        if name not in seen or replaces:
            seen[name] = [scope]
    ext_problems = ext.problems(root)
    for q in ext_problems:
        bad("extensions", q)
    # A6-02: a vendored copy is checked against its source, not only against its own record, which can be edited with it.
    # Each reference whose copy matches its record is fetched again at its pinned commit, by the same safe route, and compared;
    # a source that cannot be reached here leaves the definition not validated, never valid.
    for r in ext.references(root):
        if r["spec"] and not r["problems"] and not ext.vendored_problems(root, r["rel"], r["spec"]):
            got = ext.verify_one(root, r["rel"])
            if got["state"] == "differs":
                bad("extensions", f"{ext.vendored_rel(r['rel'])} is not its source's bytes at commit {str(got['commit'])[:12]} (fetched again "
                                  f"from {got['source']} at {got['at']}): " + "; ".join(got["why"][:5]))
            elif got["state"] != "matches":
                nv.append(f"extensions: vendored copy not re-checked against its source: {r['rel']} ({'; '.join(got['why'])[:300]}); "
                          "nothing here says its bytes are the source's at the commit it names")
    for d in sorted({"/".join(rel.split("/")[:2]) for rel in rels if rel.startswith("skills/") and rel.count("/") >= 2}
                    | {"/".join(rel.split("/")[:4]) for rel in rels if re.match(r"agents/[^/]+/skills/[^/]+/", rel)}):
        if d.split("/")[-1] not in seen:
            bad("skills", f"{d}/ has no SKILL.md")
    users = {}
    for name, fm in agents.items():
        for c in (fm or {}).get("may_call") or []:
            if str(c).startswith("skill:"):
                users.setdefault(str(c)[6:], set()).add(name)
    for skill, scopes in seen.items():
        if len(scopes) > 1:
            bad("skills", f"the skill `{skill}` is defined {len(scopes)} times ({', '.join(scopes)}): a skill's name is used once, "
                          "because a harness keeps them in one folder")
            continue
        scope, by = scopes[0], users.get(skill, set())
        if scope == "shared" and len(by) < 2:
            bad("skills", f"skills/{skill}/ is shared and {('only ' + next(iter(by))) if by else 'no agent'} names it: a skill one agent "
                          f"alone uses belongs in that agent's own folder (agents/<name>/skills/{skill}/)")
        if scope != "shared" and by != {scope}:
            bad("skills", f"agents/{scope}/skills/{skill}/ is that agent's own skill, and may_call names it for: "
                          f"{', '.join(sorted(by)) or 'no agent'}")

    # ---- the firewall: scorers
    kinds = {**MATERIAL, **POST_OPENING}
    for name, s in scorers.items():
        if s is None:
            continue
        where = f"scorers/{name}/scorer.md"
        reads = [str(x) for x in s.get("reads") or []] if isinstance(s.get("reads"), list) else []
        if not reads:
            bad("firewall", f"{where}: `reads` is empty; every scorer declares what it reads")
        for r in reads:
            if r not in kinds:
                bad("firewall", f"{where}: `reads` names `{r}`, which is not a kind of material (the kinds: {', '.join(kinds)})")
        after = [r for r in reads if r in POST_OPENING]
        if s.get("selfImprovement") is True and after:
            bad("firewall", f"{where}: `selfImprovement: true` on a scorer that reads {', '.join(after)}: what was written after an "
                            "opening of held-out data never feeds a proposal to change the factory")
        if s.get("type") == "deterministic":
            if s.get("check") not in SCORER_CHECKS:
                bad("references", f"{where}: the check `{s.get('check')}` is not one the study tool evaluates ({', '.join(SCORER_CHECKS)})")
            if (s.get("check") == "overclaiming") != ("phrases" in s):
                bad("references", f"{where}: the check `overclaiming` names its list of phrases (`phrases: <scorer>/phrases.yaml`), and no other check names one")
            elif "phrases" in s:
                listing = root / "scorers" / str(s["phrases"])
                if not re.fullmatch(r"[a-z0-9][a-z0-9-]*/phrases\.yaml", str(s["phrases"])) or not listing.is_file():
                    bad("references", f"{where}: `phrases` names {s['phrases']}, which is not a phrases.yaml in a scorer's folder")
                else:
                    try:
                        listed = load_yaml(listing.read_text(encoding="utf-8"))
                    except (yaml.YAMLError, UnicodeDecodeError) as e:
                        listed = None
                        bad("form", f"scorers/{s['phrases']}: does not parse ({type(e).__name__})")
                    if listed is not None:
                        for q in conforms(listed, PHRASES, f"scorers/{s['phrases']}"):
                            bad("form", q)
                        for i, ph in enumerate((listed or {}).get("phrases") or [] if isinstance(listed, dict) else []):
                            for key in ("pattern", "unless"):
                                try:
                                    re.compile(str((ph or {}).get(key) or "x"))
                                except re.error:
                                    bad("form", f"scorers/{s['phrases']}: phrases[{i}].{key} is not a pattern that compiles")
            extra = [k for k in ("labels", "passingScore", "samplingRate", "model", "agents", "harness") if k in s]
            if extra:
                bad("form", f"{where}: a deterministic scorer has no {', '.join(extra)}: the tool works it out and no model is asked")
        elif s.get("type") == "judge":
            if after:
                bad("firewall", f"{where}: a judge that reads {', '.join(after)}: a model judge never reads anything written after an "
                                "opening of held-out data, so that what an opening showed cannot colour what is judged sound")
            if "check" in s:
                bad("form", f"{where}: a judge has no `check`; its rubric is the body of the file")
            missing = [k for k in ("agents", "labels", "passingScore", "samplingRate", "model") if k not in s]
            if missing:
                bad("form", f"{where}: a judge needs {', '.join(missing)}")
                continue
            for a in s.get("agents") or []:
                if a not in agents:
                    bad("references", f"{where}: it scores the agent `{a}`, which is not an agent")
            harness = s.get("harness", defaults.get("harness"))
            if harness not in harnesses:
                bad("references", f"{where}: the harness `{harness}` is not a folder in harnesses/")
            why = model_problem(s.get("model"))
            if why:
                bad("references", f"{where}: the model `{s.get('model')}`: {why}")
            elif harness in harnesses and models_of(harness) != "any" and s.get("model") not in (models_of(harness) or []):
                bad("references", f"{where}: the model `{s.get('model')}` is not one the harness `{harness}` lists")
            labels = [x for x in s.get("labels") or [] if isinstance(x, dict)]
            scores = [x.get("score") for x in labels if isinstance(x.get("score"), (int, float))]
            passing = s.get("passingScore")
            if not 1 <= len(labels) <= 20 or len({x.get("value") for x in labels}) != len(labels):
                bad("form", f"{where}: `labels` is one to twenty labels, each value used once")
            if any(not 0 <= x <= 1 for x in scores) or not isinstance(passing, (int, float)) or not 0 <= passing <= 1:
                bad("form", f"{where}: every score, and the passing score, lies between 0 and 1")
            elif scores and (all(x >= passing for x in scores) or all(x < passing for x in scores)):
                bad("form", f"{where}: at least one label passes and at least one fails; here every label falls on one side of {passing}")
            rate = s.get("samplingRate")
            if not isinstance(rate, (int, float)) or isinstance(rate, bool) or not 0 <= rate <= 100:
                bad("form", f"{where}: `samplingRate` is a percentage between 0 and 100")
            try:
                body = front_matter((root / where).read_text(encoding="utf-8"))[1]
            except (ValueError, yaml.YAMLError, OSError):
                body = ""
            if len(body.split()) < 20:
                bad("form", f"{where}: a judge's rubric is the body of the file, and this one has next to none")

    # ---- benchmarks, and the firewall's rule for cases
    sets = {}
    for name, s in suites.items():
        if s is None:
            continue
        where = f"benchmarks/{name}/suite.yaml"
        configs = [c for c in s.get("configurations") or [] if isinstance(c, dict)]
        names = [c.get("name") for c in configs]
        if len(set(names)) != len(names) or not 1 <= len(configs) <= 6:
            bad("form", f"{where}: one to six configurations, each name used once")
        for c in configs:
            d = c.get("definition") if isinstance(c.get("definition"), dict) else {}
            if ("path" in d) == ("ref" in d):
                bad("form", f"{where}: configuration `{c.get('name')}`: its definition is a `path` or a git `ref`, one of the two")
            elif "path" in d:
                target = (root / str(d["path"])).resolve()
                if not (target / "factory.yaml").is_file():
                    bad("references", f"{where}: configuration `{c.get('name')}` names the definition at `{d['path']}` (read from this "
                                      "definition's own folder), and no factory.yaml is there")
            else:
                has = git_has(str(d["ref"]), root)
                if has is None:
                    nv.append(f"references: {where}: configuration `{c.get('name')}` names the git ref `{d['ref']}`, and git cannot be asked here")
                elif not has:
                    nv.append(f"references: {where}: configuration `{c.get('name')}` names the git ref `{d['ref']}`, which this checkout "
                              "does not have (a shallow clone has only its own commit); whether it resolves cannot be told here")
        comp = s.get("comparison") if isinstance(s.get("comparison"), dict) else {}
        for k in ("baseline", "candidate"):
            if comp.get(k) not in names:
                bad("references", f"{where}: the comparison's {k} `{comp.get(k)}` is not one of its configurations")
        if isinstance(comp.get("alpha"), (int, float)) and not 0 < comp["alpha"] < 1:
            bad("form", f"{where}: comparison.alpha lies between 0 and 1")
        target = s.get("target") if isinstance(s.get("target"), dict) else {}
        if target.get("plan") and not (repository / str(target["plan"]) / "analysis-plan.yaml").is_file():
            bad("references", f"{where}: target.plan names `{target.get('plan')}` (read from the repository that holds the definition), "
                              "and no analysis-plan.yaml is there")
        on_disk = sorted(c for (suite, c) in cases if suite == name)
        if s.get("set") == "design":
            listed = [str(c) for c in s.get("cases") or []]
            if "generated" in s or not listed:
                bad("form", f"{where}: a design suite lists its cases, which are files in cases/")
            for c in listed:
                if c not in on_disk:
                    bad("references", f"{where}: it lists the case `{c}`, and cases/{c}.yaml does not exist")
            for c in on_disk:
                if c not in listed:
                    bad("references", f"benchmarks/{name}/cases/{c}.yaml is a case the suite does not list")
            sets.setdefault("design", set()).update(listed)
        elif s.get("set") == "acceptance":
            if "cases" in s or on_disk:
                bad("acceptance", f"{where}: an acceptance suite keeps no case in the definition (found: {', '.join(on_disk) or 'a `cases` list'}): "
                                  "its cases are generated from a seed kept outside, so that no agent proposing changes can read them")
            if "generated" not in s:
                bad("acceptance", f"{where}: an acceptance suite says how its cases are generated (`generated`: count, truths, and the "
                                  "environment variable the seed is read from)")
            never = [str(x) for x in s.get("must_never_see") or []]
            if not any(x.startswith("path:") for x in never):
                bad("acceptance", f"{where}: an acceptance suite lists, under `must_never_see`, the places no agent may read "
                                  "(at least one `path:<pattern>`)")
            for a, fm in agents.items():
                have = [str(x) for x in (fm or {}).get("must_never_see") or []]
                for x in never:
                    if x not in have:
                        bad("acceptance", f"agents/{a}/agent.md: `must_never_see` does not list `{x}`, which the acceptance suite "
                                          f"`{name}` says no agent may see; every agent lists it, with no exception")
            sets.setdefault("acceptance", set()).update(on_disk)
    both = sets.get("design", set()) & sets.get("acceptance", set())
    if both:
        bad("acceptance", f"the cases {', '.join(sorted(both))} are in a design suite and in an acceptance suite; the two sets share no case")
    for (suite, case), c in cases.items():
        if c is None:
            continue
        where = f"benchmarks/{suite}/cases/{case}.yaml"
        kind = (c.get("sampling") or {}).get("kind") if isinstance(c.get("sampling"), dict) else None
        if kind not in ("synthetic", "observation-metadata"):
            bad("firewall", f"{where}: sampling.kind is `{kind}`. A benchmark case is a truth planted by hand on synthetic data, or "
                            "on the observation metadata of a real record (its times, places and flags, never its values): real "
                            "held-out data is never a benchmark case, because a factory tuned on opened data has been fitted to the answer")
        if isinstance(c.get("truth"), dict) and str(c["truth"].get("planted_by", "")).strip().casefold() in ("", "nobody", "the data", "nature"):
            bad("firewall", f"{where}: truth.planted_by says nobody planted it; a benchmark case has a planted truth, sealed until the opening is over")

    # ---- automations: declared, not wired, and only before the lock
    startable = {st.get("id") for st in stages if st.get("done_by") != "people"
                 and isinstance(st.get("done_when"), list) and set(st["done_when"]) <= set(BEFORE_THE_LOCK)}
    for name, a in automations.items():
        if a is None:
            continue
        where = f"automations/{name}/automation.md"
        if a.get("wired") is not False:
            bad("automations", f"{where}: `wired` is not false. No trigger is built: an automation here is a declaration, and says so")
        if a.get("stage") not in startable:
            bad("automations", f"{where}: it would start the stage `{a.get('stage')}`. An automation may start only a stage that agents "
                               f"do before the lock ({', '.join(sorted(startable))}); it never locks, opens or signs")
        if "agent" in a and a["agent"] not in agents:
            bad("references", f"{where}: the agent `{a['agent']}` is not an agent")
        for t in a.get("triggers") or []:
            if isinstance(t, dict) and t.get("provider") == "schedule" and "schedule" not in t:
                bad("form", f"{where}: a schedule trigger carries `schedule` (a name and a cron line)")

    # ---- methods: a method promoted from a look is whole, unchanged, and recorded as a change with a prediction
    changes = []
    with contextlib.suppress(OSError, UnicodeDecodeError):
        for ln in (root / "change-log.jsonl").read_text(encoding="utf-8").splitlines():
            with contextlib.suppress(ValueError):
                rec = json.loads(ln)
                if isinstance(rec, dict):
                    changes.append(rec)
    for mj in sorted((repository / "methods").glob("*/method.json")) if (repository / "methods").is_dir() else []:
        folder, where = mj.parent, f"methods/{mj.parent.name}"
        try:
            m = json.loads(mj.read_text(encoding="utf-8"))
        except (OSError, ValueError, UnicodeDecodeError):
            bad("methods", f"{where}/method.json cannot be read as JSON")
            continue
        if not isinstance(m, dict) or m.get("promoted") is not True or m.get("name") != folder.name:
            bad("methods", f"{where}/method.json does not say it is the promoted method `{folder.name}` (promoted: true, name)")
            continue

        def same(rel, h, what) -> None:
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_./-]*", str(rel or "")) or ".." in str(rel) or sha_of(folder / str(rel)) != h:
                bad("methods", f"{where}: {what} `{rel}` is missing or is not the file the promotion recorded (its checksum differs)")
        for key, what in (("script", "the script"), ("tests", "the known-answer tests"), ("readme", "the README")):
            same((m.get(key) or {}).get("file"), (m.get(key) or {}).get("sha256"), what)
        if (m.get("tests") or {}).get("file") != "known_answer_tests.py":
            bad("methods", f"{where}: the known-answer tests are `known_answer_tests.py`, which a study runs as a rehearsal")
        cases = m.get("cases") if isinstance(m.get("cases"), dict) else {}
        if not cases:
            bad("methods", f"{where}: a promoted method has at least one known-answer case, from the looks it came from")
        for case, files in cases.items():
            for rel, h in (files.items() if isinstance(files, dict) else []):
                same(f"known-answers/{case}/{rel}", h, f"the case {case}'s file")
        with contextlib.suppress(OSError, UnicodeDecodeError):
            text = (folder / "README.md").read_text(encoding="utf-8")
            for part in ("**What it computes.**", "**On what inputs.**", "**Known limits.**"):
                if part not in text:
                    bad("methods", f"{where}/README.md does not say {part.strip('*').rstrip('.').lower()}")
        if not str((m.get("from") or {}).get("exploration") or "").strip() or not str((m.get("from") or {}).get("look") or "").strip():
            bad("methods", f"{where}/method.json does not say which exploration and look it came from")
        if not any(f"methods/{folder.name}" in str(c.get("change") or "") and str(c.get("predicted") or "").strip() for c in changes):
            bad("methods", f"{where} is a promoted method that no record of the change log names with a prediction: a promotion is a "
                           f"change to the factory, recorded with `sf.py log-change` naming methods/{folder.name}")
    for q in data_in_repository(repository):  # D1: no working data committed to the repository
        bad("data", q)
    return p, nv


# ---- data in the repository (D1) ----------------------------------------------------------------------------------
# What a data file is called. A file with one of these endings, or any file larger than DATA_BYTES, is data to this rule; a Zarr
# store is a folder (`NAME.zarr`, or one holding `.zarray`, `.zgroup` or `zarr.json`).
DATA_ENDINGS = (".parquet", ".pq", ".geoparquet", ".csv", ".tsv", ".psv", ".nc", ".nc4", ".cdf", ".netcdf", ".h5", ".hdf5", ".he5", ".hdf",
                ".h4", ".hdf4", ".tif", ".tiff", ".geotiff", ".cog", ".jp2", ".zarr", ".feather", ".arrow", ".ipc", ".orc", ".avro",
                ".grib", ".grb", ".grib2", ".grb2", ".npy", ".npz", ".mat", ".sav", ".dta", ".xls", ".xlsx", ".ods", ".fits", ".fit", ".las",
                ".laz", ".gpkg", ".shp", ".dbf", ".sqlite", ".duckdb", ".db", ".pkl", ".pickle", ".rds", ".rdata")
COMPRESSED = (".gz", ".bz2", ".xz", ".zst", ".zip", ".7z", ".tar", ".tgz")  # a data ending under one of these is data too (x.csv.gz)
DATA_BYTES = 25 * 1024 * 1024
ZARR_MARKS = (".zarray", ".zgroup", ".zattrs", "zarr.json")
DATA_PLACES = ("examples",)  # the shipped examples' own small data
FIXTURE_FOLDERS = ("fixtures", "test-fixtures", "testdata", "test-data")  # a test's own data, under a folder named so
WHERE_DATA_BELONGS = ("working data stays outside the repository, in the folder or file an exploration names at its start "
                      "(`explore.py start --working-data`) or a plan names by path; fresh data is fetched by the opening into the study's "
                      "held-out data path (`data.held_out.path`); a test's own small data goes under a folder named `fixtures`")


def is_data_name(rel: str) -> bool:
    name = rel.rsplit("/", 1)[-1].casefold()
    while name.endswith(COMPRESSED):
        name = name[: name.rfind(".")]
    return name.endswith(DATA_ENDINGS)


def repository_files(repository: Path) -> list:
    """The files of a repository as it would be committed: what git tracks and what it would add (not ignored), by path from its
    top, when the folder is the top of a git work tree; otherwise every file below it, hidden folders left out."""
    repository = Path(repository)
    try:
        top = common.git("rev-parse", "--show-toplevel", policy="inherited", cwd=repository, text=True)
        if top.returncode == 0 and Path(top.stdout.strip()).resolve() == repository.resolve():
            got = common.git("ls-files", "-z", "--cached", "--others", "--exclude-standard", policy="inherited", cwd=repository, text=True)
            if got.returncode == 0:
                return sorted({r for r in got.stdout.split("\0") if r})
    except OSError:
        pass
    out = []
    for base, dirs, files in os.walk(repository):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        out += [(Path(base) / f).relative_to(repository).as_posix() for f in files]
        if len(out) > 200000:
            break
    return sorted(out)


def held_out_paths(repository: Path, files: list) -> set:
    """Each study's held-out data paths, from its plan, by path from the repository's top: the one place in a study where data the
    opening fetched belongs."""
    out = set()
    for rel in files:
        if rel.rsplit("/", 1)[-1] != "analysis-plan.yaml":
            continue
        study = rel.rsplit("/", 1)[0] if "/" in rel else ""
        with contextlib.suppress(OSError, UnicodeDecodeError, yaml.YAMLError, AttributeError, TypeError):
            plan = yaml.safe_load((Path(repository) / rel).read_text(encoding="utf-8")) or {}
            held = ((plan.get("data") or {}).get("held_out") or {})
            for given in [held.get("path"), *[(t or {}).get("data") for t in (plan.get("tests") or {}).values() if isinstance(t, dict)]]:
                if isinstance(given, str) and given.strip() and ".." not in Path(given).parts and not Path(given).is_absolute():
                    out.add(os.path.normpath(f"{study}/{given}" if study else given).replace(os.sep, "/"))
    return out


def data_in_repository(repository) -> list:
    """Every data file in the repository outside the places data may be (D1): by its ending (Parquet, CSV, NetCDF, HDF5, GeoTIFF,
    a Zarr store and the others of DATA_ENDINGS, compressed or not), or by its size (over 25 MB, whatever it is called). Allowed:
    the shipped examples, a test's fixtures folder, and a study's held-out data path. Each problem says where data belongs."""
    if repository is None or not Path(repository).is_dir():
        return []
    repository = Path(repository)
    files = repository_files(repository)
    held = held_out_paths(repository, files)
    out, zarrs = [], set()
    for rel in files:
        parts = rel.split("/")
        if parts[0] in DATA_PLACES or any(x.casefold() in FIXTURE_FOLDERS for x in parts[:-1]):
            continue
        if any(rel == h or rel.startswith(h.rstrip("/") + "/") for h in held):
            continue
        zarr = next((i for i, x in enumerate(parts[:-1]) if x.casefold().endswith(".zarr")), None)
        if zarr is None and parts[-1] in ZARR_MARKS:
            zarr = len(parts) - 2
        if zarr is not None and zarr >= 0:
            store = "/".join(parts[: zarr + 1]) or "."
            if store not in zarrs:
                zarrs.add(store)
                out.append(f"`{store}` is a Zarr store, which is data, in the repository: {WHERE_DATA_BELONGS}")
            continue
        try:
            size = (repository / rel).lstat().st_size
        except OSError:
            continue
        if is_data_name(rel):
            out.append(f"`{rel}` is a data file (by its ending) in the repository: {WHERE_DATA_BELONGS}")
        elif size > DATA_BYTES:
            out.append(f"`{rel}` is {size // (1024 * 1024)} MB, larger than any file of a factory or a study's record, so it is taken "
                       f"for data: {WHERE_DATA_BELONGS}")
    return out


LAUNCHERS = {"npx": "npm", "bunx": "npm", "pnpx": "npm", "uvx": "pypi", "pipx": "pypi", "docker": "oci", "podman": "oci"}
EXACT = re.compile(r"^(?:\d+(?:\.\d+){1,3}(?:[-+.][0-9A-Za-z.-]+)?|sha256:[0-9a-f]{64})$")
ENV_NAME = re.compile(r"^[A-Z_][A-Z0-9_]{0,99}$")


# What a credential looks like when it is written out (A6-05): a known token's prefix, or a long word of mixed letters and
# digits that reads as random. A word like this in a command, a shell string or an address is refused: a credential comes
# from the environment only, by its variable's name.
TOKEN_PREFIXES = re.compile(r"(?i)(?<![A-Za-z0-9])(ghp_|gho_|ghu_|ghs_|ghr_|github_pat_|glpat-|sk-|sk_live_|sk_test_|rk_live_|xox[abeoprs]-|"
                            r"hf_|ya29\.|AKIA[0-9A-Z]{12}|ASIA[0-9A-Z]{12}|AIza[0-9A-Za-z_-]{8}|eyJ[A-Za-z0-9_-]{8}|npm_[A-Za-z0-9]{8}|pypi-AgE)")
SECRET_FLAGS = re.compile(r"^--?(api[-_]?key|key|token|access[-_]?token|auth|auth[-_]?token|bearer|password|passwd|pass|secret|"
                          r"client[-_]?secret|credentials?)$", re.I)
ENV_REFERENCE = re.compile(r"^\$\{?[A-Z_][A-Z0-9_]*\}?$")


def random_word(w: str) -> bool:
    """A long piece of a word that reads as random: 24 characters or more, letters and digits mixed, many distinct."""
    import math
    for piece in re.split(r"[^A-Za-z0-9+=]", w):  # a word joined by `_` or `-` (a folder's name) is words, not a key
        piece = piece.strip("=")
        if (len(piece) < 24 or re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", piece)
                or not (re.search(r"[0-9]", piece) and re.search(r"[A-Z]", piece) and re.search(r"[a-z]", piece))):
            continue
        counts = {c: piece.count(c) for c in set(piece)}
        bits = -sum(n / len(piece) * math.log2(n / len(piece)) for n in counts.values())
        if bits >= 3.5:
            return True
    return False


def runs_tool_file(cmd: list, tool: str) -> bool:
    return any(str(w).replace("\\", "/").rstrip("/").endswith(f"tools/{tool}") for w in cmd)


def credential_problem(w: str) -> str | None:
    """Why a word of a command or a piece of an address looks like a credential written out, or None."""
    m = TOKEN_PREFIXES.search(w)
    if m:
        return f"it holds `{m.group(1)}...`, the start of a known kind of token"
    if random_word(w):
        return "it holds a long word of mixed letters and digits that reads as a key or a token"
    return None


def mcp_problems(root: Path, spec: dict, agents: dict) -> list:
    """What is wrong with the MCP servers the definition declares and its agents name, in words."""
    out = []
    servers = spec.get("mcp_servers") if isinstance(spec.get("mcp_servers"), dict) else {}
    secrets = set()
    for name, sv in servers.items():
        where = f"factory.yaml: mcp_servers.{name}"
        if not NAME.match(str(name)):
            out.append(f"{where}: `{name}` is not a name (lower case words joined by hyphens)")
        if not isinstance(sv, dict):
            continue
        if ("command" in sv) == ("url" in sv):
            out.append(f"{where}: a server is a `command` or a `url`, one of the two")
        cmd = [str(w) for w in sv.get("command") or []] if isinstance(sv.get("command"), list) else []
        if "url" in sv:
            u = str(sv["url"])
            if not re.fullmatch(r"https://[A-Za-z0-9.-]+(:\d+)?(/[^\s?#]*)?", u) or "@" in u:
                out.append(f"{where}: `url` is an https address with no user name, token, query or fragment in it: credentials come from the environment only")
            for piece in re.split(r"[/:.]", u.removeprefix("https://")):  # a token in the address's path, too (A6-05)
                why = credential_problem(piece)
                if why:
                    out.append(f"{where}: the address's part `{piece[:6]}...` looks like a credential ({why}): an address carries none; a credential "
                               "comes from the environment only (rotate it if it was real)")
                    break
            if "env" in sv:
                out.append(f"{where}: a server reached by address gets no credentials from this harness (it renders environment variables for a "
                           "command only); run it through a local command that reads them, or leave `env` out")
        for i, w in enumerate(cmd):  # a credential written out in a word of the command, a shell string included (A6-05)
            why = credential_problem(w)
            if why:
                out.append(f"{where}: the command's word {i + 1} looks like a credential ({why}): a credential comes from the environment only, "
                           "by its variable's name (rotate it if it was real)")
            flag = w.split("=", 1)[0]
            if SECRET_FLAGS.match(flag):
                value = w.split("=", 1)[1] if "=" in w else (cmd[i + 1] if i + 1 < len(cmd) else "")
                if value and not ENV_REFERENCE.match(value):
                    out.append(f"{where}: the command gives `{flag}` a value written out; a credential comes from the environment only "
                               "(as `${NAME}`, which Claude Code fills from the environment, with NAME listed under `env`)")
        env = sv.get("env", [])
        if isinstance(env, dict):
            out.append(f"{where}: `env` is a mapping, which gives values: it lists the names of the environment variables the server needs, "
                       "never their values, which come from the environment where it runs")
            names = [str(k) for k in env]
        elif isinstance(env, list) and all(isinstance(x, str) for x in env):
            names = list(env)
        else:
            out.append(f"{where}: `env` is a list of the names of environment variables")
            names = []
        for n in names:
            if not ENV_NAME.match(n):
                out.append(f"{where}: `{n}` is not the name of an environment variable (upper case letters, digits and _)")
            elif "=" in n:
                out.append(f"{where}: `{n}` carries a value")
        secrets |= {n for n in names if ENV_NAME.match(n)}
        for w in cmd:
            if "=" in w and w.split("=", 1)[0].lstrip("-").upper().replace("-", "_") in secrets:
                out.append(f"{where}: the command gives `{w.split('=', 1)[0]}` a value; a credential comes from the environment only")
            for m in re.finditer(r"(?<![A-Za-z0-9_])([A-Z_][A-Z0-9_]*)=([^\s;&|]*)", w):  # anywhere in a shell string, not only at its start
                if m.group(1) in secrets and not ENV_REFERENCE.match(m.group(2)):
                    out.append(f"{where}: the command gives `{m.group(1)}` a value inside a word; a credential comes from the environment only")
                    break
        launcher = os.path.basename(cmd[0]) if cmd else ""
        if launcher in LAUNCHERS:
            pkg = sv.get("package") if isinstance(sv.get("package"), dict) else None
            if pkg is None:
                out.append(f"{where}: the command runs a package with `{launcher}`, and the server names no `package` with an exact version: a "
                           "package fetched at its latest version can change under the definition")
            else:
                version, pname = str(pkg.get("version") or ""), str(pkg.get("name") or "")
                if not EXACT.match(version):
                    out.append(f"{where}: package.version `{version}` is not an exact version (such as 1.4.2) or an image's digest (sha256:...): "
                               "a range, a tag or `latest` can change under the definition")
                if pkg.get("registry") != LAUNCHERS[launcher]:
                    out.append(f"{where}: `{launcher}` runs a package from {LAUNCHERS[launcher]}, and package.registry says {pkg.get('registry')}")
                pinned = {"npm": f"{pname}@{version}", "pypi": f"{pname}=={version}", "oci": f"{pname}@{version}"}[LAUNCHERS[launcher]]
                if pinned not in cmd and not (LAUNCHERS[launcher] == "pypi" and f"{pname}@{version}" in cmd):
                    out.append(f"{where}: the command does not run `{pinned}`, the package and version it declares")
        elif "package" in sv:
            out.append(f"{where}: `package` is for a server a launcher fetches ({', '.join(sorted(LAUNCHERS))}); this command is `{launcher}`")
        if cmd and launcher == "uv":  # exactly `uv run [--no-config] --script tools/<tool>.py`, then the tool's own options (A6-17)
            at = next((i for i, w in enumerate(cmd) if re.fullmatch(r"tools/[a-z_]+\.py", w)), None)
            if at is None or cmd[at].removeprefix("tools/") not in TOOL_FILES:
                out.append(f"{where}: a `uv` command here runs one of this package's tools (tools/<tool>.py), bound by the tools' checksum")
            elif cmd[1:2] != ["run"] or "--script" not in cmd[2:at] or set(cmd[2:at]) - {"--script", "--no-config"} or len(cmd[2:at]) != len(set(cmd[2:at])):
                out.append(f"{where}: a `uv` command here is exactly `uv run --no-config --script tools/<tool>.py` and the tool's own options; "
                           f"`{' '.join(cmd[1:at])[:80]}` before the tool would let uv fetch or run other code (`--with`, an address, another script)")
        if runs_tool_file(cmd, "factory_server.py") and sv.get("for_people") is not True:
            out.append(f"{where}: the command runs the factory server (tools/factory_server.py), which is for a person's own session whatever the "
                       "server is called: say `for_people: true`")
        for t in sv.get("tools") or []:
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", str(t)):
                out.append(f"{where}: the tool `{t}` is not a tool's name")
    for a, fm in agents.items():
        for n in (fm or {}).get("mcp_servers") or []:
            if n not in servers:
                out.append(f"agents/{a}/agent.md: mcp_servers names `{n}`, which factory.yaml does not declare under `mcp_servers`")
            elif isinstance(servers[n], dict) and (servers[n].get("for_people") is True or runs_tool_file(
                    [str(w) for w in servers[n].get("command") or []] if isinstance(servers[n].get("command"), list) else [], "factory_server.py")):
                out.append(f"agents/{a}/agent.md: mcp_servers names `{n}`, which is for a person's own session (`for_people`), never an agent's")
    # a value for a declared secret, anywhere in the definition's own text (the vendored copies apart: they are another's words)
    if secrets:
        pattern = re.compile(r"(?<![A-Za-z0-9_])(" + "|".join(sorted(map(re.escape, secrets))) + r")[\"']?\s*[:=]\s*[\"']?([^\s\"',}\]]+)")
        for rel in files_of(root):
            if rel.startswith("vendor/") or rel == "change-log.jsonl":
                continue
            try:
                text = (root / rel).read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            for m in pattern.finditer(text):
                v = m.group(2)
                # a reference to the environment, an ellipsis or a placeholder in angle brackets is no value; `{...}` is (A6-05)
                if v in ("...", "\u2026") or ENV_REFERENCE.match(v) or re.fullmatch(r"<[a-z -]*>?", v) or v.casefold() in ("none", "null", "~", "the", "from", "a", "an"):
                    continue
                out.append(f"{rel}: gives `{m.group(1)}`, a credential a server declares, a value: a credential comes from the environment "
                           "only, and never sits in the definition (remove it, and rotate it if it was real)")
                break
    return out


def result(root: Path, repository: Path | None = None) -> tuple:
    """(the word, the exit code, the problems, what could not be validated)."""
    try:
        p, nv = validate(root, repository)
    except NotValidated as e:
        p, nv = [], [str(e)]
    except (OSError, UnicodeDecodeError) as e:
        p, nv = [], [f"form: a file of the definition cannot be read ({e})"]
    if nv:
        return "not validated", 2, p, nv
    return ("invalid", 1, p, nv) if p else ("valid", 0, p, nv)


# ---------------------------------------------------------------- the summary of a change
def materialise(name: str, tmp: Path) -> Path | None:
    """A tree named on the command line, as a folder: itself, or `git:<ref>:<path>` taken out of git. None when
    that ref has no such folder."""
    if not name.startswith("git:"):
        return Path(name)
    _, ref, sub = (name.split(":", 2) + ["factory"])[:3]
    done = common.git("archive", "--format=tar", ref, sub, policy="inherited")
    if done.returncode != 0:
        return None
    out = tmp / re.sub(r"[^A-Za-z0-9]+", "-", ref)
    with tarfile.open(fileobj=io.BytesIO(done.stdout)) as tar:
        tar.extractall(out, filter="data")
    return out / sub


def describe(root: Path) -> dict:
    """What a reviewer of a change wants named, read without judging it."""
    root = Path(root).resolve()
    try:
        spec = load_yaml((root / "factory.yaml").read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        spec = {}
    proc = spec.get("procedure") if isinstance(spec.get("procedure"), dict) else {}
    defaults = spec.get("agentDefaults") if isinstance(spec.get("agentDefaults"), dict) else {}
    scorers = {}
    for f in sorted((root / "scorers").glob("*/scorer.md")):
        try:
            scorers[f.parent.name] = front_matter(f.read_text(encoding="utf-8"))[0]
        except (ValueError, yaml.YAMLError, OSError):
            scorers[f.parent.name] = {}
    automations = {}
    for f in sorted((root / "automations").glob("*/automation.md")):
        try:
            automations[f.parent.name] = front_matter(f.read_text(encoding="utf-8"))[0]
        except (ValueError, yaml.YAMLError, OSError):
            automations[f.parent.name] = {}
    suites = {}
    for f in sorted((root / "benchmarks").glob("*/suite.yaml")):
        try:
            suites[f.parent.name] = load_yaml(f.read_text(encoding="utf-8")) or {}
        except (yaml.YAMLError, OSError):
            suites[f.parent.name] = {}
    return {"version": spec.get("version"), "schemaVersion": spec.get("schemaVersion"),
            "stages": {s.get("id"): s for s in proc.get("stages") or [] if isinstance(s, dict)},
            "stage_order": [s.get("id") for s in proc.get("stages") or [] if isinstance(s, dict)],
            "acts": common.acts_declared(spec),
            "agents": {a: {**{k: fm.get(k, defaults.get(k)) for k in ("harness", "model", "runner")},
                           **{k: [str(x) for x in fm.get(k) or []] for k in ("may_call", "must_never_see", "writes", "mcp_servers")}}
                       for a, fm in agents_of(root).items()},
            "scorers": scorers, "automations": automations, "suites": suites,
            "files": {rel: "+".join(entry_of(root, rel)[1:]) for rel in files_of(root)},
            "mcp_servers": spec.get("mcp_servers") if isinstance(spec.get("mcp_servers"), dict) else {},
            "extensions": extensions_module().pins(root), "overrides": extensions_module().overrides(root),
            "titles": {rel: extensions_module().titles(root, rel) for rel in extensions_module().pins(root)},
            "checksum": tree_checksum(root)["sha256"]}


def summary(old: Path | None, new: Path) -> list:
    """What changed between two definition trees, in plain words. What touches the acts by people, what an agent
    may call or must never see, what a scorer reads and what may feed improvement comes first, marked."""
    b = describe(new)
    if old is None or not (Path(old) / "factory.yaml").is_file():
        return ["The earlier tree has no definition this tool can read (no factory.yaml), so everything is new.",
                f"The new definition: version {b['version']}, {len(b['stage_order'])} stages, {len(b['agents'])} agents, "
                f"{len(b['scorers'])} scorers, {len(b['suites'])} benchmark suites, {len(b['automations'])} automations, {len(b['files'])} files."]
    a = describe(old)
    first, rest = [], []

    def added_removed(label: str, x: dict, y: dict, out: list) -> None:
        for k in sorted(set(y) - set(x)):
            out.append(f"{label} `{k}` is added.")
        for k in sorted(set(x) - set(y)):
            out.append(f"{label} `{k}` is removed.")

    if a["checksum"] == b["checksum"]:
        return ["Nothing changed: the two trees have the same checksum."]
    if a["version"] != b["version"]:
        rest.append(f"The definition's version goes from {a['version']} to {b['version']}.")
    else:
        first.append(f"TAKE NOTE: the definition changed and its version did not ({b['version']}): a change to the definition is "
                     "recorded in the change log under a new version.")
    if a["schemaVersion"] != b["schemaVersion"]:
        first.append(f"TAKE NOTE: the schema version goes from {a['schemaVersion']} to {b['schemaVersion']}.")
    if a["acts"] != b["acts"]:
        first.append(f"TAKE NOTE: the acts by people change: they were {sorted(a['acts'])} and are {sorted(b['acts'])}"
                     + ("" if set(a["acts"]) != set(b["acts"]) else " (the same acts, with who, the command or the evidence reworded)") + ".")
        for act in sorted(set(a["acts"]) & set(b["acts"])):
            was, is_ = (a["acts"][act] if isinstance(a["acts"][act], dict) else {}), (b["acts"][act] if isinstance(b["acts"][act], dict) else {})
            for key in ("route", "approvals", "protected_branch", "repository", "merge_methods", "opening_without_verification", "harness", "who", "shows"):
                if was.get(key) != is_.get(key):
                    first.append(f"TAKE NOTE: the {act}: `{key}` was {json.dumps(was.get(key))} and is {json.dumps(is_.get(key))}"
                                 + (". A practice act is typed at a command line and proves nothing about who acted" if key == "route" and is_.get(key) == "practice" else "")
                                 + (". The verification asks the platform about another repository from now on" if key == "repository" else "")
                                 + (". A squash merge is one commit with one parent: git alone cannot tell it from an ordinary commit" if key == "merge_methods" and "squash" in (is_.get(key) or []) and "squash" not in (was.get(key) or []) else "")
                                 + (". From now on a person may open the held-out data on a lock nobody verified with the platform, "
                                    "giving a reason (`open-held-out --people-not-verified`); it is logged, and the study is not signed until "
                                    "the lock is verified" if key == "opening_without_verification" and is_.get(key) == "allowed-with-a-reason" else "")
                                 + (". Fewer people now have to approve" if key == "approvals" and isinstance(was.get(key), int) and isinstance(is_.get(key), int) and is_.get(key) < was.get(key) else "") + ".")
    added_removed("The stage", a["stages"], b["stages"], first)
    if a["stage_order"] != b["stage_order"] and set(a["stage_order"]) == set(b["stage_order"]):
        first.append(f"TAKE NOTE: the stages are in another order: {', '.join(map(str, b['stage_order']))}.")
    for sid in sorted(set(a["stages"]) & set(b["stages"]), key=str):
        x, y = a["stages"][sid], b["stages"][sid]
        if x.get("done_by") != y.get("done_by"):
            first.append(f"TAKE NOTE: the stage `{sid}` was done by {x.get('done_by')} and is now done by {y.get('done_by')}.")
        if x.get("done_when") != y.get("done_when"):
            first.append(f"TAKE NOTE: the stage `{sid}` was finished by {x.get('done_when')} and is now finished by {y.get('done_when')}.")
        if x.get("does") != y.get("does"):
            rest.append(f"The stage `{sid}` is described in other words.")
    added_removed("TAKE NOTE: the agent", a["agents"], b["agents"], first)
    for name in sorted(set(a["agents"]) & set(b["agents"])):
        x, y = a["agents"][name], b["agents"][name]
        for key, what in (("may_call", "may now call"), ("must_never_see", "must now never see"), ("writes", "may now write"),
                          ("mcp_servers", "may now call the MCP server")):
            gained, lost = sorted(set(y[key]) - set(x[key])), sorted(set(x[key]) - set(y[key]))
            if gained:
                first.append(f"TAKE NOTE: the agent `{name}` {what}: {'; '.join(gained)}.")
            if lost:
                first.append(f"TAKE NOTE: the agent `{name}` no longer has, under `{key}`: {'; '.join(lost)}.")
        for key in ("model", "harness", "runner"):
            if x[key] != y[key]:
                first.append(f"TAKE NOTE: the agent `{name}` declares the {key} {y[key]} (it was {x[key]}).")
    added_removed("TAKE NOTE: the MCP server", a.get("mcp_servers") or {}, b.get("mcp_servers") or {}, first)
    for name in sorted(set(a.get("mcp_servers") or {}) & set(b.get("mcp_servers") or {})):
        if a["mcp_servers"][name] != b["mcp_servers"][name]:
            first.append(f"TAKE NOTE: the MCP server `{name}` is declared otherwise (its command, address, package, credentials' names or tools).")
    added_removed("The scorer", a["scorers"], b["scorers"], first)
    for name in sorted(set(a["scorers"]) & set(b["scorers"])):
        x, y = a["scorers"][name], b["scorers"][name]
        for key in ("reads", "selfImprovement", "type", "check", "model", "samplingRate", "passingScore", "labels", "agents"):
            if x.get(key) != y.get(key):
                first.append(f"TAKE NOTE: the scorer `{name}`: `{key}` was {x.get(key)} and is {y.get(key)}.")
    for name in sorted(set(b["scorers"])):
        y = b["scorers"][name]
        if y.get("selfImprovement") is True and (name not in a["scorers"] or a["scorers"][name].get("selfImprovement") is not True):
            first.append(f"TAKE NOTE: the scorer `{name}` may now feed proposals to change the factory (it reads: {y.get('reads')}).")
    added_removed("The automation", a["automations"], b["automations"], first)
    for name in sorted(set(a["automations"]) & set(b["automations"])):
        if a["automations"][name] != b["automations"][name]:
            first.append(f"TAKE NOTE: the automation `{name}` changed (its stage is `{b['automations'][name].get('stage')}`, wired: "
                         f"{b['automations'][name].get('wired')}).")
    added_removed("The benchmark suite", a["suites"], b["suites"], rest)
    for name in sorted(set(a["suites"]) & set(b["suites"])):
        if a["suites"][name].get("comparison") != b["suites"][name].get("comparison"):
            first.append(f"TAKE NOTE: the benchmark suite `{name}` compares by another rule than before; a comparison is stated in "
                         "advance, and changing it after a run is choosing the answer.")
        elif a["suites"][name] != b["suites"][name]:
            rest.append(f"The benchmark suite `{name}` changed (its cases, configurations or repetitions).")
    for line in extension_changes(a, b):
        (first if line.startswith("TAKE NOTE") else rest).append(line)
    new_files = sorted(set(b["files"]) - set(a["files"]))
    gone = sorted(set(a["files"]) - set(b["files"]))
    changed = sorted(k for k in set(a["files"]) & set(b["files"]) if a["files"][k] != b["files"][k])
    rest.append(f"Files: {len(new_files)} added, {len(gone)} removed, {len(changed)} changed.")
    for label, names in (("added", new_files), ("removed", gone), ("changed", changed)):
        if names:
            rest.append(f"  {label}: {', '.join(names[:40])}" + (f", and {len(names) - 40} more" if len(names) > 40 else ""))
    return first + rest


def extension_changes(a: dict, b: dict) -> list:
    """What a change does to the references and their vendored copies, in plain words: a reference added, removed or
    moved to another commit, an override of a local skill, and, in each vendored copy, the files added, removed and
    changed with the titles of the skills or pages they are."""
    out = []
    x, y = a.get("extensions") or {}, b.get("extensions") or {}
    for rel in sorted(set(y) - set(x)):
        r = y[rel]
        out.append(f"TAKE NOTE: the reference `{rel}` is added: {r['source']} at commit {str(r['commit'])[:12]}"
                   + (f", taking {', '.join(r['include'])}" if r.get("include") else ", a knowledge base taken whole") + ".")
    for rel in sorted(set(x) - set(y)):
        out.append(f"TAKE NOTE: the reference `{rel}` is removed (it was {x[rel]['source']} at commit {str(x[rel]['commit'])[:12]}).")
    for rel in sorted(set(x) & set(y)):
        if x[rel]["commit"] != y[rel]["commit"] or x[rel]["source"] != y[rel]["source"]:
            out.append(f"TAKE NOTE: the reference `{rel}` moves from {x[rel]['source']} at commit {str(x[rel]['commit'])[:12]} to "
                       f"{y[rel]['source']} at commit {str(y[rel]['commit'])[:12]}.")
        if x[rel].get("include") != y[rel].get("include"):
            out.append(f"TAKE NOTE: the reference `{rel}` takes {y[rel].get('include')} (it took {x[rel].get('include')}).")
    was = {(s, r) for s, r, _ in a.get("overrides") or []}
    for s, r, scope in b.get("overrides") or []:
        line = f"the skill `{s}` of the reference `{r}` replaces the local skill `{s}` ({scope}), as the reference says (`replaces`)."
        out.append(("TAKE NOTE: " + line) if (s, r) not in was else line[0].upper() + line[1:])
    for rel in sorted(set(x) | set(y)):
        ta, tb = (a.get("titles") or {}).get(rel) or {}, (b.get("titles") or {}).get(rel) or {}
        prefix = "vendor/" + rel.removesuffix(".yaml") + "/"
        fa = {k[len(prefix):]: v for k, v in a["files"].items() if k.startswith(prefix)}
        fb = {k[len(prefix):]: v for k, v in b["files"].items() if k.startswith(prefix)}
        if fa == fb:
            continue
        added, removed = sorted(set(fb) - set(fa)), sorted(set(fa) - set(fb))
        changed = sorted(k for k in set(fa) & set(fb) if fa[k] != fb[k] and k != "VENDORED.json")
        out.append(f"In the vendored copy of `{rel}`: {len(added)} file(s) added, {len(removed)} removed, {len(changed)} changed.")
        for label, names, titles in (("added", added, tb), ("removed", removed, ta), ("changed", changed, tb)):
            named = [f"{k} ({titles[k]})" if titles.get(k) else k for k in names if k != "VENDORED.json"]
            if named:
                out.append(f"  {label} in `{rel}`: " + "; ".join(named[:20]) + (f"; and {len(named) - 20} more" if len(named) > 20 else ""))
    return out


def selftest(*args, **kwargs) -> int:
    """The tool tests itself: tools/selftests/check_factory.py, run from its source text in this tool's own globals."""
    return _selftests()["selftest"](*args, **kwargs)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    ap.add_argument("root", nargs="?", type=Path, default=REPO / "factory", help="the definition tree (default: factory/ beside tools/)")
    ap.add_argument("--repository", type=Path, default=None, help="the repository the tools are in (default: the folder the tree is in)")
    ap.add_argument("--summary", nargs=2, metavar=("OLD", "NEW"), default=None, help="what changed between two trees; a tree is a folder or git:<ref>:<path>")
    ap.add_argument("--checksum", action="store_true", help="print the tree's checksum, as the lock binds it")
    ap.add_argument(USE_ITS_CODE, dest="use_workspace_code", action="store_true", help=USE_ITS_CODE_HELP)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.summary:
        with tempfile.TemporaryDirectory() as tmp:
            old, new = (materialise(x, Path(tmp)) for x in a.summary)
            if new is None or not (new / "factory.yaml").is_file():
                print(f"check-factory --summary: NOT VALIDATED: the new tree ({a.summary[1]}) has no factory.yaml to read")
                return 2
            print(f"What this change does to the definition ({a.summary[0]} -> {a.summary[1]}):")
            for line in summary(old, new):
                print(("" if line.startswith("  ") else "- ") + line)
        return 0
    if a.checksum:
        try:
            print(json.dumps(stamp(a.root), indent=1))
        except NotValidated as e:
            print(f"check-factory: NOT VALIDATED: {e}")
            return 2
        return 0
    foreign = foreign_code(a.root, a.repository or Path(a.root).resolve().parent)
    if foreign and not a.use_workspace_code:
        print(f"check-factory: NOT VALIDATED: {foreign_code_words(foreign, f'the definition at {a.root} or the tools beside it', False)}")
        return 2
    if foreign:
        print("check-factory: " + foreign_code_words(foreign, f"the definition at {a.root} or the tools beside it", True))
    word, code, problems, nv = result(a.root, a.repository)
    for q in problems:
        print("check-factory:", q)
    for q in nv:
        print("check-factory: could not be validated:", q)
    print("check-factory: what this tool cannot check, whatever the result:")
    for q in CANNOT_CHECK:
        print(f"  {q}")
    if code == 0:
        t = tree_checksum(a.root)
        print(f"check-factory: VALID ({t['files']} files; sha256 {t['sha256']})")
    elif code == 1:
        print(f"check-factory: INVALID ({len(problems)} broken rule(s))")
    else:
        print(f"check-factory: NOT VALIDATED ({len(nv)} thing(s) could not be told; this is never a pass)")
    if foreign:
        print("check-factory: THE RESULT ABOVE CAME FROM RUNNING THE WORKSPACE'S OWN CODE, NOT THIS PACKAGE'S")
    return code


if __name__ == "__main__":
    sys.exit(main())
