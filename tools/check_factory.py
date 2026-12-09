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
                          tool does not know. This is never a pass.

The tree it reads (the path is the name: a resource is called what its
folder or file is called, and nothing inside a file can rename it):

  factory.yaml                        identity, defaults, the stages, the two acts by people
  agents/<name>/agent.md              one agent: settings and permissions in front matter, instructions in the body
  agents/<name>/skills/<skill>/       a skill that agent alone uses
  skills/<skill>/SKILL.md             a skill two or more agents use
  harnesses/<name>/harness.yaml       what starts an agent, and the models it can start
  runners/<name>.yaml                 where a job computes
  routines/<name>.yaml                the steps agents take between two acts of people, as data (factory version 0.59.0)
  designs/<name>.yaml                 a study's design, as data: the parts a plan of it states, the cases its simulation
                                      study holds, its words and the genre it suggests (factory version 0.61.0)
  scorers/<name>/scorer.md            one check the study tool works out from a study's log
  templates/, checkers.yaml, change-log.jsonl
  settings.yaml, settings.local.yaml  the study's settings, committed and personal (not bound with the tree)

The rules, by name (the name is printed with each broken rule):

  form        the schema version is known; every key is a key this schema
              has (an unknown key is refused, and so is a key given twice);
              every file sits at a path of the tree above; names are lower
              case words joined by hyphens; nothing is a symlink; a
              routine (routines/<name>.yaml) is steps in the order written,
              one of which may run once for each item of a list, a last one
              that may be a person's word, and its bounds, with no guard,
              loop, vote or deeper level; a design (designs/<name>.yaml)
              has the form tools/common.py holds (`design_problems`)
  references  everything named resolves to a file: an agent's harness,
              model (one the harness lists; a concrete model, never a
              router and never `auto`) and runner; the coordinator; who
              does each stage; each stage's checks and each scorer's check
              (names the study tool can evaluate); a pinned checker's checksum;
              a routine's roles, and the skill each step names, which its
              role may call
  roles       the agent files, the `agents` block of factory.yaml and the
              skills say the same thing (every rule of check_roles.py, which has no command line of its own)
  words       one vocabulary (tools/vocabulary.yaml): no old name of a
              command, log kind, field, file or identifier in any file it
              reads, a group's wiki and methods too; no old word as English
              in the files the factory ships (its tools, factory and agent
              files, and in its own repository its docs, examples and
              workflows), never in a group's own pages (check_words.py,
              which has no command line of its own but its self-test)
  acts        the acts by people are exactly the stages people do, and no
              agent may call them
  skills      a skill's name is used once; a skill in an agent's own
              folder is named by that agent; a shared skill is named by
              two agents or more
  mcp         every MCP server an agent names is declared once in factory.yaml
              (`mcp_servers`): a command or an https address, not both; a
              package its launcher runs names an exact version (an image, its
              digest); `env` lists the names of the environment variables it
              needs and no value, and no file of the factory holds a value
              for a declared name; no word of a command or part of an address
              looks like a credential written out; a `uv` command is exactly
              `uv run [--no-config] --script tools/<tool>.py` and its options;
              no agent names a server for people, and a command that runs the
              factory server is for people whatever its name
  knowledge   a skill's front-matter `name` is its folder's; the own
              knowledge base is a folder of pages of its own
  settings    each layer's file of settings (tools/settings.py, factory
              version 0.52.0): the study's factory/settings.yaml and
              settings.local.yaml, the group's group-settings.yaml or
              hub.yaml's `settings` at the repository's top, and yours in
              ~/.science-factory (or SCIENCE_FACTORY_HOME). An unknown key is
              refused with the nearest known key; a key the group fixed is
              set in no layer below it; the floors hold (the result page's
              120 words, one caveat; the criteria's usual values no looser
              than the factory's); factory.yaml holds no settings

What it cannot check is printed with every result: who really merged a
registration, which model really answered (a model is declared, by the factory
and by whoever calls the tools, and nothing proves it), whether a person
read a finding and then edited a prompt by hand, and whether the files a
harness rendered are up to date (that harness's own `--check` says).

Usage:
  check_factory.py [ROOT] [--repository DIR]     validate (ROOT defaults to the `factory/` folder beside tools/)
  check_factory.py --summary OLD NEW             what changed between two definition trees, in plain words;
                                                 a tree is a folder, or git:<ref>:<path> for a folder at a git ref
  check_factory.py --checksum [ROOT]             the checksum of the factory tree, as the registration binds it
  check_factory.py --selftest                    every rule, with a factory that breaks it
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
settings = neighbour("settings")  # the settings in layers, and the schema each layer's file is held to (factory version 0.52.0)
SCHEMAS = ("science-factory/v1alpha1",)
NAME = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
MODEL = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:@/-]{1,99}$")
NOT_A_MODEL = ("auto", "router", "routers/", "inherit", "default", "none", "unknown", "model", "any")
SHA = re.compile(r"^[0-9a-f]{64}$")

# What a stage's `done_when` may name, and the checks a deterministic scorer may name: the study tool evaluates
# exactly these (sf.py tests that the two lists and its own are the same).
STAGE_CHECKS = ("started", "plan-complete", "tests-pass", "dry-runs-pass", "registered", "unblindings-complete", "finding-attached",
                "reviewed", "responsible-scientist-decided", "notes-resolved", "closed")
SCORER_CHECKS = ("log-checks-out", "not-exploratory", "unblindings-within-allowed", "no-failed-unblinding", "registration-committed-before-unblinding",
                 "review-recorded", "acts-recorded-by-people", "notes-on-curation-list", "overclaiming")

CANNOT_CHECK = (
    "who really merged a registration or signed: a clone cannot show it, so an act is `approved and checked` only on the platform's answer to `sf.py verify-acts`",
    "which model really answered: a model is declared by the factory and by whoever calls the tools, never proven",
    "whether the files a harness rendered are up to date: run that harness's own check (factory/harnesses/claude-code/render.py --check)",
    "what an MCP server from outside this package does with the calls and credentials it is given: the factory declares it, pins it and names who may call it, and nothing here reads its code",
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
    checksum binds whatever is there (and the validator refuses bytecode: a factory is source)."""
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() or p.is_symlink())


# The tools a factory is run with, by name: the files of tools/ beside factory/. A file there that is not one of these
# (a module named like one the tools import, a bytecode folder, anything left behind) is refused at the registration and the
# unblinding, because a tool loads its neighbours from that folder.
TOOL_FILES = ("_start.py", "check_factory.py", "check_roles.py", "common.py", "doctor.py", "explore.py", "factory_server.py", "factory_update.py", "sandbox.py",
              "held_out.py", "settings.py", "hub.py", "knowledge.py", "report.py", "sf.py", "stac.py", "waiting.py", "wiki_server.py", "check_words.py")
# each tool's self-test, beside the tools in a folder of its own and bound with them
TOOL_FILES += tuple(f"selftests/{t}" for t in TOOL_FILES if t not in ("_start.py", "common.py", "settings.py"))
TOOL_FILES += ("vocabulary.yaml",)  # the one vocabulary: the renames of 0.51.0 and what the words rule refuses (check_words.py)
# the parts of the two largest tools, each run in its tool's globals where it stood
TOOL_FILES += tuple(f"parts/sf/{p}.py" for p in ("log", "plan", "steps", "release", "acts", "shared", "outputs", "paper", "library", "writer", "routine", "rivals", "designs", "validation", "forecast")) + tuple(
    f"parts/explore/{p}.py" for p in ("dates", "analyses", "preliminary_result", "decision"))


def is_bytecode(rel: str) -> bool:
    return "__pycache__" in rel.split("/") or rel.endswith((".pyc", ".pyo"))


def tools_checksum(tools: Path) -> dict:
    """The checksum of the tools the factory is run with: every file of tools/, by path, sha256 and mode, in the way
    the factory tree is bound. The registration binds it beside the factory's, and a change to either blocks the unblinding."""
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


# The words of the stub's comment, in every tool and harness script (the self-test's A6-09 check reads them)
STUB_WORDS = ("The clean start, the uv configuration guard and the source-only loader, held once in tools/_start.py and run from its",
              "source text before anything is imported (docs/WHAT-IS-ENFORCED.md, rows 1.19 and 1.34).")


def acts_change_problems(root: Path, spec: dict | None = None) -> list:
    """Why the factory's acts by people (`procedure.acts_by_people`, with the `procedure.platform` they share) are not a
    recorded change, in words; empty when they are. A record of the change log names them by checksum (`sf.py log-change` writes it) under the version the
    definition gives, and no record names other acts under that same version: who approves an act, how many, and whether
    held-out data may be unblinded on a registration nobody verified change only with the version, on the record."""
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
                   "Who approves an act, how many, and whether held-out data may be unblinded on a registration nobody verified are changes people "
                   "approve: give the factory a new version and record the change (`sf.py log-change`, which names this block by "
                   "checksum), so the summary of the change and the registration request show it")
    clash = sorted({str(c.get("acts_sha256"))[:16] for c in records if c.get("acts_sha256") not in (None, want)
                    and str(c.get("definition_version")) == version})
    if clash:
        out.append(f"factory.yaml: the acts by people are not the ones the change log recorded under this same version ({version}; it "
                   f"recorded {', '.join(clash)}): a change to the acts by people changes the version")
    return out


def acts_sha256(spec) -> str:
    """The checksum of the factory's acts by people as the tools read them (`procedure.acts_by_people`, each pull request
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


# The study's settings beside factory.yaml (factory version 0.52.0): the committed layer and the personal one, which git ignores and
# which a fresh clone does not have. Neither is the factory's definition, so neither is bound with the tree; what in them touches the
# science is frozen into each study's record at its registration instead (tools/settings.py).
NOT_BOUND = (settings.STUDY_FILE, settings.PERSONAL_FILE)


def tree_checksum(root: Path) -> dict:
    """The checksum of a factory tree: every file by path, sha256 and mode (a link by its target), except the
    change log, which is a record about the factory and grows after each change is tried, and the study's settings."""
    root = Path(root).resolve()
    listed = [entry_of(root, rel) for rel in files_of(root) if rel != "change-log.jsonl" and rel not in NOT_BOUND]
    return {"sha256": sha_bytes(json.dumps(listed, separators=(",", ":")).encode()), "files": len(listed)}


def links_in(root: Path) -> list:
    """Every symlink in a factory tree, as paths from the root. A factory holds none: the tools refuse one."""
    root = Path(root).resolve()
    return [rel for rel in files_of(root) if (root / rel).is_symlink()]


def skill_dirs(root: Path) -> dict:
    """{skill name: (scope, folder)}; scope is `shared` or the agent whose own skill it is. A name used twice keeps the first
    and is reported by the validator."""
    root, out = Path(root), {}
    for scope, base in [("shared", root / "skills")] + [(a.name, a / "skills") for a in sorted((root / "agents").glob("*")) if a.is_dir()]:
        for d in sorted(q for q in base.iterdir() if q.is_dir()) if base.is_dir() else []:
            out.setdefault(d.name, (scope, d))
    return out


def skill_name_problems(root: Path) -> list:
    """A skill is known by its folder here and by the `name` in its SKILL.md's front matter to Claude Code, which keeps every
    skill in one flat folder: the two must be the same, or one skill could take another's name (A6-04)."""
    out = []
    for name, (_scope, d) in skill_dirs(root).items():
        try:
            text = (d / "SKILL.md").read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if not text.startswith("---\n") or text.find("\n---", 4) < 0:
            continue
        where = d.relative_to(Path(root)).as_posix()
        try:
            fm = yaml.safe_load(text[4:text.find("\n---", 4)])
        except yaml.YAMLError:
            out.append(f"{where}/SKILL.md: its front matter does not parse")
            continue
        if isinstance(fm, dict) and "name" in fm and str(fm["name"]) != name:
            out.append(f"{where}/SKILL.md says `name: {fm['name']}`, and its folder is `{name}`: a skill is known by one name, its folder's, "
                       "so its front matter names the folder or nothing (Claude Code would take it as the skill `" + str(fm["name"])[:60] + "`)")
    return out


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
    """Which factory this is, for a registration or a status line: the tree's checksum, the version it gives itself, the
    models its agents declare and the skills they use by checksum."""
    root = Path(root).resolve()
    try:
        spec = load_yaml((root / "factory.yaml").read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as e:
        raise NotValidated(f"the factory at {root} has no factory.yaml that can be read ({e})")
    if not isinstance(spec, dict):
        raise NotValidated(f"{root / 'factory.yaml'} is not a mapping")
    tree = tree_checksum(root)
    models = declared_models(root)
    used = sorted({s for m in models.values() for s in m["skills"]})
    sums = skill_checksums(root)
    return {"sha256": tree["sha256"], "files": tree["files"], "name": spec.get("name"), "version": spec.get("version"),
            "schemaVersion": spec.get("schemaVersion"),
            "models": {a: {k: m[k] for k in ("harness", "model")} for a, m in models.items()},
            "skills": {s: sums[s]["sha256"] for s in used if s in sums}}


# ---------------------------------------------------------------- the schema
# A spec is a type, a list of one spec, ("one", values), ("map", spec) for a mapping with free keys, or a mapping
# of keys to specs, where a key ending in `!` is required. Unknown keys are refused.
TEXT, NUMBER, WHOLE, FLAG, ANY = "text", "number", "whole number", "true or false", "anything"
# How an act by people is made. `pull-request`: a person approves and merges a pull request on a protected branch,
# so who acted is the platform's record. `practice`: typed at a command line, for trying the tools out; a study
# whose acts were made that way never closes as a signed finding.
ACT_ROUTES = ("pull-request", "practice", "local")  # local: made on this machine, kept in a ledger the agent's sandbox cannot write (harnesses/local/)
# The decision and the knowledge acceptance: the person's word to the agent (the default), a pull request carried as the registration is
# (for a group that wants one), or typed. The registration, the sign-off and the retry stay pull requests: nothing irreversible rests on
# what a person told an agent.
STEER_ROUTES = ("told-the-agent", "practice")
DECISION_ANSWERS = ("worth-testing", "try-something-else", "not-worth-testing", "needs-an-expert")  # the answers explore.py takes, and no others
# How the platform may bring an approved pull request onto the protected branch, and what the study tool accepts.
# `merge`: a merge commit with two parents, the request reachable from the second parent only; git shows that shape.
# `squash`: one new commit with one parent, which git alone cannot tell from an ordinary commit, so it stands as
# `approved on GitHub, not checked` until the platform says it is the pull request's merge. A rebase merge is not
# accepted: it rewrites the approved commits, and nothing in the history says where the pull request began.
MERGE_METHODS = ("merge", "squash")
# What the unblinding of held-out data needs of the registration's standing: `approved-and-checked` (the default: the platform is
# asked at the unblinding), and nothing weaker can be declared.
UNBLINDING_NEEDS = ("approved-and-checked", "approved-on-this-machine")  # the second for a local registration only
REPOSITORY = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9._-]{1,100}$")  # owner/name on the platform
ACT_REQUESTS = {"register": "tools/sf.py request-registration", "sign-off": "tools/sf.py request-sign-off"}  # what an agent may call instead
STRINGS = [TEXT]
FACTORY = {
    "schemaVersion!": TEXT, "name!": TEXT, "version!": TEXT, "description!": TEXT, "alias": TEXT, "product": TEXT, "by_products": STRINGS,
    "home": {"name!": TEXT, "repositories!": STRINGS, "borrows": [ANY], "responsible_scientists": TEXT, "holds": ("map", TEXT),
                   "shared_across_factories": STRINGS},
    "agentDefaults!": {"harness!": TEXT, "model!": TEXT, "runner!": TEXT},
    "procedure!": {
        "coordinator!": TEXT, "study_kinds": ("map", TEXT),
        "request": {"fields": STRINGS, "questions_back": TEXT, "fit_note": TEXT, "ways_to_hold_data_out": STRINGS},
        "people": ("map", TEXT),
        "agents!": ("map", {"does!": TEXT, "may_not": TEXT, "must": TEXT, "never_sees": STRINGS, "runs": TEXT}),
        "separations": ("map", {"rule!": TEXT, "held_by!": TEXT, "not_held_by_the_tool": TEXT}),
        "stages!": [{"id!": TEXT, "done_by!": ANY, "done_when!": STRINGS, "does!": TEXT, "ends_early_when": STRINGS}],
        "platform": {"harness": TEXT, "repository": TEXT, "protected_branch": TEXT, "merge_methods": [("one", MERGE_METHODS)], "approvals": WHOLE},
        "acts_by_people!": ("map", {"who!": STRINGS, "command!": TEXT, "route!": ("one", ACT_ROUTES), "unblinding_needs": ("one", UNBLINDING_NEEDS),
                                    "shows": STRINGS, "evidence!": TEXT,
                                    "not_held_by_the_tool": TEXT}),
        "decision": {"who!": STRINGS, "command!": TEXT, "route!": ("one", STEER_ROUTES), "answers!": STRINGS, "evidence!": TEXT,
                    "not_held_by_the_tool": TEXT},
        "knowledge_acceptance": {"who!": STRINGS, "route!": ("one", STEER_ROUTES), "evidence": TEXT, "not_held_by_the_tool": TEXT},
        "rules_for_people": STRINGS},
    "scripts": {"python!": TEXT, "package_index!": TEXT},
    "knowledge": {"own": TEXT},
    "mcp_servers": ("map", {"description!": TEXT, "command": STRINGS, "url": TEXT, "env": ANY, "tools": STRINGS, "for_people": FLAG,
                            "package": {"name!": TEXT, "version!": TEXT, "registry!": ("one", ("npm", "pypi", "oci"))}}),
    "where_it_runs": {"default!": TEXT, "tests": TEXT, "unblinding_held_out_data": TEXT},
    "measure": {"scorecard": TEXT, "blind_test_of_the_system": TEXT, "improving_the_procedure": {"rule": TEXT, "change_log": TEXT}},
}
# `web: true` (factory version 0.58.0): the role reads published work, and a harness gives it the web (the Claude Code rendering: WebSearch and WebFetch)
AGENT = {"description!": TEXT, "harness": TEXT, "model": TEXT, "runner": TEXT, "mcp_servers": STRINGS, "web": FLAG, "may_call!": STRINGS, "must_never_see!": STRINGS,
         "reads!": STRINGS, "writes!": STRINGS, "hands_on!": [{"what!": TEXT, "to!": TEXT}]}
HARNESS = {"description!": TEXT, "starts!": TEXT, "models!": ANY, "status!": ("one", ("built", "built, not exercised", "specified")),
           "holds": STRINGS, "by_instruction_only": STRINGS,
           # a harness that keeps the acts in a ledger on one machine (local mode) says where the ledger is and what Claude Code is told
           "ledger": {"path!": TEXT, "claude_code_settings!": ANY},
           # and which folders at the repository's top its launcher makes before the guard goes on (nothing new can be made there inside)
           "folders_made_at_start": STRINGS,
           # a harness that carries the acts by people says where its platform answers and what a verification asks it
           "platform": {"name!": TEXT, "api!": TEXT, "token_from!": STRINGS, "token_needs!": STRINGS, "asks!": STRINGS, "proves!": STRINGS,
                        "does_not_prove!": STRINGS}}
RUNNER = {"description!": TEXT, "platform": {"os!": TEXT, "arch!": TEXT, "linux": {"dockerImage!": TEXT}},
          "status!": ("one", ("built", "specified")), "basis!": TEXT, "for!": STRINGS, "open_questions": STRINGS}
SCORER = {"description!": TEXT, "type!": ("one", ("deterministic",)), "check!": TEXT, "applies_to": ("one", ("study", "exploration")), "phrases": TEXT}
PHRASES = {"phrases!": [{"pattern!": TEXT, "why!": TEXT, "suggest!": TEXT, "when": ("one", ("not-supported",)), "unless": TEXT}],
           "factory_terms": [TEXT], "precision": {"digits_beyond_uncertainty!": WHOLE}}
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
                "runs, so that a registration can bind it")
    return None


# ---------------------------------------------------------------- the rules
def allowed_path(rel: str) -> bool:
    """Is this a place the factory tree has for a file?"""
    parts = rel.split("/")
    if rel in ("factory.yaml", "checkers.yaml", "change-log.jsonl", "README.md", "harnesses/README.md", *NOT_BOUND):
        return True
    top = parts[0]
    if top == "templates" and len(parts) >= 2:
        return True
    if top == "skills" and len(parts) >= 3:
        return True
    if top == "agents" and len(parts) == 3 and parts[2] == "agent.md":
        return True
    if top == "agents" and len(parts) >= 5 and parts[2] == "skills":
        return True
    if top == "harnesses" and len(parts) >= 3:
        return True
    if top in ("runners", common.ROUTINES_FOLDER, common.DESIGNS_FOLDER) and len(parts) == 2 and rel.endswith(".yaml"):
        return True
    if top == "scorers" and len(parts) == 3 and parts[2] in ("scorer.md", "phrases.yaml"):
        return True
    return False


def names_in(rel: str) -> list:
    """The names a path gives its resources: the folder or file each is called by."""
    parts = rel.split("/")
    if parts[0] in ("agents", "harnesses", "scorers") and len(parts) >= 3:
        out = [parts[1]]
        if parts[0] == "agents" and len(parts) >= 4 and parts[2] == "skills":
            out.append(parts[3])
        return out
    if parts[0] == "skills" and len(parts) >= 2:
        return [parts[1]]
    if parts[0] in ("runners", common.ROUTINES_FOLDER, common.DESIGNS_FOLDER) and len(parts) == 2:
        return [parts[1].removesuffix(".yaml")]
    return []


def check_roles_module():
    spec = _source_spec("check_roles", HERE / "check_roles.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check_words_module():
    """check_words.py, loaded once per process: it keeps what it read of each file's text, so the self-test's many copies of one
    tree are read once."""
    if "check_words" not in _LOADED:
        spec = _source_spec("check_words", HERE / "check_words.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _LOADED["check_words"] = mod
    return _LOADED["check_words"]


_LOADED = {}


def validate(root: Path, repository: Path | None = None) -> tuple:
    """(problems, not_validated): two lists of sentences, each beginning with the rule's name. An empty pair is
    `valid`; anything in the second is `not validated`, whatever is in the first."""
    root = Path(root)
    p, nv = [], []

    def bad(rule: str, text: str) -> None:
        p.append(f"{rule}: {text}")

    if root.is_symlink() or not root.is_dir():
        return [], [f"form: {root} is not a folder, so there is no factory to read"]
    root = root.resolve()
    repository = (Path(repository) if repository else root.parent).resolve()
    fy = root / "factory.yaml"
    if not fy.is_file():
        return [], [f"form: {root} has no factory.yaml: a factory is rooted at that file"]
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
                    "the factory is valid, and does not guess"]
    moved = {"outputs": "outputs", "home.audience": "audience"}  # settings factory.yaml held before 0.52.0, now in the layers
    held = [k for k in moved if (spec.get(k) if "." not in k else (spec.get("home") if isinstance(spec.get("home"), dict) else {}).get("audience")) is not None]
    for k in held:
        bad("settings", f"factory.yaml: `{k}` is a setting, which is no longer part of the factory's definition (0.52.0): set "
                        f"`{moved[k]}` in factory/settings.yaml, the study's layer (docs/SETTINGS.md)")
    plain = {k: (v if k != "home" or not isinstance(v, dict) else {x: y for x, y in v.items() if x != "audience"}) for k, v in spec.items() if k != "outputs"}
    for q in conforms(plain, FACTORY, ""):
        bad("form", "factory.yaml" + (": " if not q.startswith(":") else "") + q.lstrip(": "))

    # ---- form: every file has a place, every name is a name, nothing is a link
    rels = files_of(root)
    for rel in rels:
        f = root / rel
        if f.is_symlink() or any(q.is_symlink() for q in f.parents if root in q.parents or q == root):
            bad("form", f"{rel} is a symlink (or sits under one): a factory is the files themselves, so that its checksum covers what is read")
            continue
        if is_bytecode(rel):
            bad("form", f"{rel} is bytecode: a factory is source, and Python would load bytecode in place of the source beside it, "
                        "which the checksum of the source does not show. Remove it")
            continue
        if not allowed_path(rel):
            bad("form", f"{rel} is at no place the factory tree has for a file (the tree is listed in this tool's help)")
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
        if "name" in (obj if isinstance(obj, dict) else {}):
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
    for h in sorted({rel.split("/")[1] for rel in rels if rel.startswith("harnesses/") and rel.count("/") >= 2} - set(harnesses)):
        bad("form", f"harnesses/{h}/ has no harness.yaml: a harness says what it starts and which models it can start")
    if not agents:
        bad("form", "the factory has no agent (agents/<name>/agent.md)")
    # ---- routines (factory version 0.59.0): each file's form, and that its roles and skills are this factory's
    for rel in rels:
        if not re.fullmatch(common.ROUTINES_FOLDER + r"/[^/]+\.yaml", rel):
            continue
        try:
            routine = load_yaml((root / rel).read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError) as e:
            nv.append(f"form: {rel} cannot be read ({e})")
            continue
        except yaml.YAMLError as e:
            bad("form", f"{rel}: {' '.join(str(e).split())[:200]}")
            continue
        if isinstance(routine, dict) and "name" in routine:
            bad("form", f"{rel}: carries a `name`; the name of this resource is its path, and nothing in the file can change it")
            routine = {k: v for k, v in routine.items() if k != "name"}
        for q in common.routine_problems(routine, rel):
            bad("form", q)
        for s in (routine.get("steps") if isinstance(routine, dict) and isinstance(routine.get("steps"), list) else []):
            if not isinstance(s, dict) or "person" in s or not isinstance(s.get("role"), str):
                continue
            if s["role"] not in agents:
                bad("references", f"{rel}: the step `{s.get('id')}` names the role `{s['role']}`, which is not an agent of this factory (agents/<name>/agent.md)")
            elif isinstance(s.get("skill"), str) and f"skill:{s['skill']}" not in [str(x) for x in (agents[s["role"]] or {}).get("may_call") or []]:
                bad("references", f"{rel}: the step `{s.get('id')}` names the skill `{s['skill']}`, which the role `{s['role']}` may not call "
                                  f"(its `may_call` lists no `skill:{s['skill']}`)")

    # ---- designs (factory version 0.61.0): each file's form; a design is named by its path
    for rel in rels:
        if not re.fullmatch(common.DESIGNS_FOLDER + r"/[^/]+\.yaml", rel):
            continue
        try:
            design = load_yaml((root / rel).read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError) as e:
            nv.append(f"form: {rel} cannot be read ({e})")
            continue
        except yaml.YAMLError as e:
            bad("form", f"{rel}: {' '.join(str(e).split())[:200]}")
            continue
        for q in common.design_problems(design, rel):
            bad("form", q)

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

    # ---- words: one vocabulary, and no old word back in a name, a message, a doc, an agent or a skill (factory version 0.51.0)
    if (repository / "tools" / "vocabulary.yaml").is_file():
        try:
            for q in check_words_module().problems(repository):
                bad("words", q)
        except (OSError, yaml.YAMLError, KeyError, TypeError, AttributeError, re.error) as e:
            nv.append(f"words: the words rule could not run ({type(e).__name__}: {e})")
    else:
        nv.append(f"words: {repository} has no tools/vocabulary.yaml, the one map of the vocabulary the words rule reads")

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
                bad("acts", f"agents/{name}/agent.md: may_call holds `{cmd}`, which is the {common.ACT_OF_STAGE.get(act, act)}: an act of people, and no agent may call it")
        if isinstance(a, dict) and a.get("route") == "pull-request" and not a.get("shows"):
            bad("acts", f"factory.yaml: the {common.ACT_OF_STAGE.get(act, act)} is a pull request and `shows` is empty: it lists the evidence a person is shown before approving")
        if isinstance(a, dict) and a.get("route") == "practice" and "unblinding_needs" in a:
            bad("acts", f"factory.yaml: the {common.ACT_OF_STAGE.get(act, act)} is declared as practice (typed at a command line) and still says what the unblinding needs of "
                        "a registration on the platform: say one or the other, so nobody reads a practice factory as one whose acts are pull requests")
    # ---- the platform: where the acts are carried and asked about, written once (`procedure.platform`); every act that is a
    # pull request reads all of it, so no two acts can name different repositories, branches or numbers of approvals
    platform = proc.get("platform") if isinstance(proc.get("platform"), dict) else None
    routes = {a.get("route") for a in acts.values() if isinstance(a, dict)}
    told = sorted(act for act, a in acts.items() if isinstance(a, dict) and a.get("route") == "told-the-agent")
    if told:  # the schema refuses it too; said here in words, because this is the line the tiers draw
        bad("acts", f"factory.yaml: the {', '.join(common.ACT_OF_STAGE.get(x, x) for x in told)} is declared `told-the-agent`: a registration, a sign-off or a retry is a person's approval of a "
                    "pull request, verified with the platform, and never the person's word to an agent, because held-out data is unblinded and "
                    "findings are signed on it")
    if "pull-request" in routes:
        plat = platform or {}
        if platform is None:
            bad("acts", "factory.yaml: the acts are pull requests and the factory has no `procedure.platform`: it names the harness, "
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
                        "with https://: without it nothing can ask the platform who approved, and an act stays at `approved on GitHub, not checked`")
    elif "local" in routes:
        plat = platform or {}
        if plat.get("harness") != "local" or set(plat) - {"harness"}:
            bad("acts", "factory.yaml: the acts are local (made on this machine) and `procedure.platform` is not `harness: local` and nothing "
                        "else: local mode names no repository, branch, approvals or merge methods, which nobody would ask")
        if not ((harnesses.get("local") or {}).get("ledger") or {}).get("path"):
            bad("acts", "factory.yaml: the acts are local and harnesses/local/harness.yaml names no `ledger.path`: the ledger the agent's "
                        "sandbox may read and never write is what a local act rests on")
        for act, a in acts.items():
            if isinstance(a, dict) and a.get("unblinding_needs") not in (None, "approved-on-this-machine"):
                bad("acts", f"factory.yaml: the {common.ACT_OF_STAGE.get(act, act)} is local, and a local registration unblinds held-out data on `approved-on-this-machine`, not "
                            f"`{a.get('unblinding_needs')}`")
    elif platform is not None:
        if any(k in platform for k in ("protected_branch", "approvals", "merge_methods")):
            bad("acts", "factory.yaml: the acts are declared as practice (typed at a command line) and the platform still names a branch, "
                        "approvals or merge methods: say one or the other, so nobody reads a practice factory as one whose acts are pull requests")
        bad("acts", "factory.yaml: the acts are declared as practice (typed) and `procedure.platform` still names a "
                    "harness or a repository nobody asks: say one or the other")
    for act, a in acts.items():
        if isinstance(a, dict) and a.get("route") == "pull-request" and a.get("unblinding_needs") not in (None, "approved-and-checked"):
            bad("acts", f"factory.yaml: the {common.ACT_OF_STAGE.get(act, act)} is a pull request, and a registration on the platform unblinds held-out data only when `approved and checked`")
    if len({(a or {}).get("route") for a in acts.values() if isinstance(a, dict)}) > 1:
        bad("acts", "factory.yaml: one act is a pull request and the other is practice: a study with a typed act never closes as a signed "
                    "finding, so a factory declares both acts the same way")

    # ---- the acts by people change only under a new version, with a record of the change log that names them
    if acts:
        for q in acts_change_problems(root, spec):
            bad("acts", q)

    # ---- the decision: a person's answer to a reviewed preliminary result, which no agent may call
    so = proc.get("decision")
    if so is None:
        bad("acts", "factory.yaml: `procedure.decision` is missing: it says who answers whether a reviewed preliminary result is worth testing, and by "
                    "which route; the exploring tool hands no preliminary result over without that answer")
    elif isinstance(so, dict):
        for name, fm in agents.items():
            if fm and str(so.get("command")) in [str(c) for c in fm.get("may_call") or []]:
                bad("acts", f"agents/{name}/agent.md: may_call holds `{so.get('command')}`, the decision: a person's answer, and no agent may call it")
        if so.get("command") != "tools/explore.py decision":
            bad("acts", "factory.yaml: `decision.command` is `tools/explore.py decision`, the one command that records it")
        if list(so.get("answers") or []) != list(DECISION_ANSWERS):
            bad("acts", f"factory.yaml: `decision.answers` are the four the exploring tool takes, in order: {', '.join(DECISION_ANSWERS)}")

    # ---- the settings in layers (factory version 0.52.0): each layer's file against the schema, the group's fixes, the floors
    resolved_layers = settings.resolve(root)
    for q in resolved_layers["problems"]:
        bad("settings", q)
    # a group's or a study's own design (factory version 0.61.0, the review's L3): its form, whether or not a plan names it yet
    for it in (resolved_layers["keys"].get(common.DESIGNS_KEY) or {}).get("items") or []:
        d = it["item"]
        for q in common.design_problems(d, f"the {it['layer']} layer's design `{d.get('name') if isinstance(d, dict) else d}`", named=True):
            bad("settings", q)

    # ---- MCP servers: declared once, named by agents, pinned where a package, credentials from the environment only
    for q in mcp_problems(root, spec, agents):
        bad("mcp", q)

    # ---- skills: one name, one scope, and the scope is true
    seen = {}
    for rel in rels:
        m = re.fullmatch(r"(skills|agents/([^/]+)/skills)/([^/]+)/SKILL\.md", rel)
        if m:
            seen.setdefault(m.group(3), []).append(m.group(2) or "shared")
    for q in skill_name_problems(root):
        bad("knowledge", q)
    spec_k = spec.get("knowledge") if isinstance(spec.get("knowledge"), dict) else {}
    if "own" in spec_k and common.own_base_problem(spec_k.get("own"), root.resolve().parent):
        bad("knowledge", f"factory.yaml: knowledge.own `{spec_k.get('own')}`: {common.own_base_problem(spec_k.get('own'), root.resolve().parent)}")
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

    # ---- scorers: each a check the study tool works out
    for name, s in scorers.items():
        if s is None:
            continue
        where = f"scorers/{name}/scorer.md"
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
    # ---- methods: a method promoted from an analysis is whole, unchanged, and recorded as a change with a prediction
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
        for key, what in (("script", "the script"), ("tests", "the simulation study"), ("readme", "the README")):
            same((m.get(key) or {}).get("file"), (m.get(key) or {}).get("sha256"), what)
        if (m.get("tests") or {}).get("file") != "simulation_study.py":
            bad("methods", f"{where}: the simulation study are `simulation_study.py`, which a study runs as a dry run")
        cases = m.get("cases") if isinstance(m.get("cases"), dict) else {}
        if not cases:
            bad("methods", f"{where}: a promoted method has at least one simulation case, from the analyses it came from")
        for case, files in cases.items():
            for rel, h in (files.items() if isinstance(files, dict) else []):
                same(f"simulation-study/{case}/{rel}", h, f"the case {case}'s file")
        with contextlib.suppress(OSError, UnicodeDecodeError):
            text = (folder / "README.md").read_text(encoding="utf-8")
            for part in ("**What it computes.**", "**On what inputs.**", "**Known limits.**"):
                if part not in text:
                    bad("methods", f"{where}/README.md does not say {part.strip('*').rstrip('.').lower()}")
        if not str((m.get("from") or {}).get("exploration") or "").strip() or not str((m.get("from") or {}).get("analysis") or "").strip():
            bad("methods", f"{where}/method.json does not say which exploratory study and analysis it came from")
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
WHERE_DATA_BELONGS = ("working data stays outside the repository, in the folder or file an exploratory study names at its start "
                      "(`explore.py start --working-data`) or a plan names by path; held-out data is fetched by the unblinding into the study's "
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
    unblinding fetched belongs."""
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
    """What is wrong with the MCP servers the factory declares and its agents name, in words."""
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
                           "package fetched at its latest version can change under the factory")
            else:
                version, pname = str(pkg.get("version") or ""), str(pkg.get("name") or "")
                if not EXACT.match(version):
                    out.append(f"{where}: package.version `{version}` is not an exact version (such as 1.4.2) or an image's digest (sha256:...): "
                               "a range, a tag or `latest` can change under the factory")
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
    # a value for a declared secret, anywhere in the factory's own text
    if secrets:
        pattern = re.compile(r"(?<![A-Za-z0-9_])(" + "|".join(sorted(map(re.escape, secrets))) + r")[\"']?\s*[:=]\s*[\"']?([^\s\"',}\]]+)")
        for rel in files_of(root):
            if rel == "change-log.jsonl":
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
                           "only, and never sits in the factory (remove it, and rotate it if it was real)")
                break
    return out


def result(root: Path, repository: Path | None = None) -> tuple:
    """(the word, the exit code, the problems, what could not be validated)."""
    try:
        p, nv = validate(root, repository)
    except NotValidated as e:
        p, nv = [], [str(e)]
    except (OSError, UnicodeDecodeError) as e:
        p, nv = [], [f"form: a file of the factory cannot be read ({e})"]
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
    routines = {}  # factory version 0.59.0: each routine with its bounds, so a change that lets a run start more is seen
    for f in sorted((root / common.ROUTINES_FOLDER).glob("*.yaml")):
        try:
            got = load_yaml(f.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError):
            got = None
        routines[f.name.removesuffix(".yaml")] = (got.get("bounds") if isinstance(got, dict) and isinstance(got.get("bounds"), dict) else {})
    designs = {}  # factory version 0.61.0: each design by its checksum, so an added, removed or changed design is seen
    for f in sorted((root / common.DESIGNS_FOLDER).glob("*.yaml")):
        designs[f.name.removesuffix(".yaml")] = sha_bytes(f.read_bytes())
    return {"version": spec.get("version"), "schemaVersion": spec.get("schemaVersion"),
            "stages": {s.get("id"): s for s in proc.get("stages") or [] if isinstance(s, dict)},
            "stage_order": [s.get("id") for s in proc.get("stages") or [] if isinstance(s, dict)],
            "acts": common.acts_declared(spec),
            "agents": {a: {**{k: fm.get(k, defaults.get(k)) for k in ("harness", "model", "runner")}, "web": fm.get("web") is True,
                           **{k: [str(x) for x in fm.get(k) or []] for k in ("may_call", "must_never_see", "writes", "mcp_servers")}}
                       for a, fm in agents_of(root).items()},
            "scorers": scorers,
            "routines": routines,
            "designs": designs,
            "files": {rel: "+".join(entry_of(root, rel)[1:]) for rel in files_of(root)},
            "mcp_servers": spec.get("mcp_servers") if isinstance(spec.get("mcp_servers"), dict) else {},
            "checksum": tree_checksum(root)["sha256"]}


def summary(old: Path | None, new: Path) -> list:
    """What changed between two definition trees, in plain words. What touches the acts by people, what an agent
    may call or must never see, what a scorer reads and what may feed improvement comes first, marked."""
    b = describe(new)
    if old is None or not (Path(old) / "factory.yaml").is_file():
        return ["The earlier tree has no factory this tool can read (no factory.yaml), so everything is new.",
                f"The new factory: version {b['version']}, {len(b['stage_order'])} stages, {len(b['agents'])} agents, "
                f"{len(b['scorers'])} scorers, {len(b['files'])} files."]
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
        rest.append(f"The factory's version goes from {a['version']} to {b['version']}.")
    else:
        first.append(f"TAKE NOTE: the factory changed and its version did not ({b['version']}): a change to the factory is "
                     "recorded in the change log under a new version.")
    if a["schemaVersion"] != b["schemaVersion"]:
        first.append(f"TAKE NOTE: the schema version goes from {a['schemaVersion']} to {b['schemaVersion']}.")
    if a["acts"] != b["acts"]:
        first.append(f"TAKE NOTE: the acts by people change: they were {sorted(a['acts'])} and are {sorted(b['acts'])}"
                     + ("" if set(a["acts"]) != set(b["acts"]) else " (the same acts, with who, the command or the evidence reworded)") + ".")
        for act in sorted(set(a["acts"]) & set(b["acts"])):
            was, is_ = (a["acts"][act] if isinstance(a["acts"][act], dict) else {}), (b["acts"][act] if isinstance(b["acts"][act], dict) else {})
            for key in ("route", "approvals", "protected_branch", "repository", "merge_methods", "harness", "who", "shows"):
                if was.get(key) != is_.get(key):
                    first.append(f"TAKE NOTE: the {act}: `{key}` was {json.dumps(was.get(key))} and is {json.dumps(is_.get(key))}"
                                 + (". A practice act is typed at a command line and proves nothing about who acted" if key == "route" and is_.get(key) == "practice" else "")
                                 + (". The verification asks the platform about another repository from now on" if key == "repository" else "")
                                 + (". A squash merge is one commit with one parent: git alone cannot tell it from an ordinary commit" if key == "merge_methods" and "squash" in (is_.get(key) or []) and "squash" not in (was.get(key) or []) else "")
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
        if x.get("web") != y.get("web"):  # factory version 0.58.0
            first.append(f"TAKE NOTE: the agent `{name}` " + ("may now search and fetch the web (`web: true`)." if y.get("web") else "is no longer given the web."))
    added_removed("TAKE NOTE: the MCP server", a.get("mcp_servers") or {}, b.get("mcp_servers") or {}, first)
    for name in sorted(set(a.get("mcp_servers") or {}) & set(b.get("mcp_servers") or {})):
        if a["mcp_servers"][name] != b["mcp_servers"][name]:
            first.append(f"TAKE NOTE: the MCP server `{name}` is declared otherwise (its command, address, package, credentials' names or tools).")
    for name in sorted(set(b.get("routines") or {}) - set(a.get("routines") or {})):  # factory version 0.59.0
        r = b["routines"][name]
        first.append(f"TAKE NOTE: the routine `{name}` is added: one run of it may start up to {r.get('items')} items, {r.get('at_once')} at once.")
    for name in sorted(set(a.get("routines") or {}) - set(b.get("routines") or {})):
        first.append(f"TAKE NOTE: the routine `{name}` is removed.")
    for name in sorted(set(a.get("routines") or {}) & set(b.get("routines") or {})):
        if a["routines"][name] != b["routines"][name]:
            first.append(f"TAKE NOTE: the routine `{name}`: its bounds were {json.dumps(a['routines'][name], sort_keys=True)} and are "
                         f"{json.dumps(b['routines'][name], sort_keys=True)}.")
    added_removed("TAKE NOTE: the study design", a.get("designs") or {}, b.get("designs") or {}, first)  # factory version 0.61.0
    for name in sorted(set(a.get("designs") or {}) & set(b.get("designs") or {})):
        if a["designs"][name] != b["designs"][name]:
            first.append(f"TAKE NOTE: the study design `{name}` is changed: what a plan of it must state, the cases its simulation study "
                         "holds, or its words.")
    added_removed("The scorer", a["scorers"], b["scorers"], first)
    for name in sorted(set(a["scorers"]) & set(b["scorers"])):
        x, y = a["scorers"][name], b["scorers"][name]
        for key in ("type", "check", "applies_to", "phrases"):
            if x.get(key) != y.get(key):
                first.append(f"TAKE NOTE: the scorer `{name}`: `{key}` was {x.get(key)} and is {y.get(key)}.")
    new_files = sorted(set(b["files"]) - set(a["files"]))
    gone = sorted(set(a["files"]) - set(b["files"]))
    changed = sorted(k for k in set(a["files"]) & set(b["files"]) if a["files"][k] != b["files"][k])
    rest.append(f"Files: {len(new_files)} added, {len(gone)} removed, {len(changed)} changed.")
    for label, names in (("added", new_files), ("removed", gone), ("changed", changed)):
        if names:
            rest.append(f"  {label}: {', '.join(names[:40])}" + (f", and {len(names) - 40} more" if len(names) > 40 else ""))
    return first + rest


def selftest(*args, **kwargs) -> int:
    """The tool tests itself: tools/selftests/check_factory.py, run from its source text in this tool's own globals."""
    return _selftests()["selftest"](*args, **kwargs)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    ap.add_argument("root", nargs="?", type=Path, default=REPO / "factory", help="the factory tree (default: factory/ beside tools/)")
    ap.add_argument("--repository", type=Path, default=None, help="the repository the tools are in (default: the folder the tree is in)")
    ap.add_argument("--summary", nargs=2, metavar=("OLD", "NEW"), default=None, help="what changed between two trees; a tree is a folder or git:<ref>:<path>")
    ap.add_argument("--checksum", action="store_true", help="print the tree's checksum, as the registration binds it")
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
            print(f"What this change does to the factory ({a.summary[0]} -> {a.summary[1]}):")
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
    word, code, problems, nv = result(a.root, a.repository)
    for q in problems:
        print("check-factory:", q)
    for q in nv:
        print("check-factory: could not be validated:", q)
    print("check-factory: what this tool cannot check, whatever the result:")
    for q in CANNOT_CHECK:
        print(f"  {q}")
    you = settings.files_of(Path(a.root) if a.root else HERE.parent / "factory")["you"]
    print(f"  your own layer of the settings is read from {you} on this machine ({'there' if you.is_file() else 'none there'}); "
          "another machine reads its own, so a result here can differ there")
    if code == 0:
        t = tree_checksum(a.root)
        print(f"check-factory: VALID ({t['files']} files; sha256 {t['sha256']})")
    elif code == 1:
        print(f"check-factory: INVALID ({len(problems)} broken rule(s))")
    else:
        print(f"check-factory: NOT VALIDATED ({len(nv)} thing(s) could not be told; this is never a pass)")
    return code


if __name__ == "__main__":
    sys.exit(main())
