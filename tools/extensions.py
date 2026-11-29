#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml"]
# ///
"""extensions: skills, knowledge bases and methods added to a factory by reference.

A reference is a small YAML file in the definition naming where something comes
from, the exact commit, and what to take. This tool resolves every reference
into a vendored copy: the files themselves, under `factory/vendor/`, with a
record of the source, the commit and each file's checksum. The vendored copy is
committed with the study repository (the lock binds bytes a reader can see, and
an opening months later needs no network and no faith that a remote still serves
that commit), so the definition's checksum and the lock cover it like any other
file of the definition, and `check_factory.py` validates it.

Where a reference sits, and what it takes:

  factory/skills/<ref>.yaml                 skills every agent that names them may use (the shared scope)
  factory/agents/<agent>/skills/<ref>.yaml  skills of that one agent
  factory/knowledge/<base>.yaml             a knowledge base in the Open Knowledge Format, read-only
  factory/methods/<ref>.yaml                methods, each a folder with its known-answer tests

Its form (unknown keys are refused):

  source:                        exactly one of
    repository: https://github.com/OWNER/NAME     another git repository, by URL (https; file:// for a local one)
    this-repository: true                         this repository's own history, at a commit
    marketplace: https://github.com/OWNER/NAME    a plugin marketplace, by its repository, with
    plugin: NAME                                  the plugin whose skills are taken
  path: skills                   the folder in the source that holds them (skills: `skills`; methods: `methods`;
                                 knowledge: required, the base's folder, `.` for the top); not with a marketplace
  commit: 0123...                the full commit (40 or 64 hex digits); a branch or a tag is refused
  include: [a, b]                the skills or methods to take (not for a knowledge base: it is taken whole)
  replaces: [a]                  skills: a local skill of the same name this one replaces, named here; the
                                 validator's summary says so. Without it a name used twice is refused
  why: "one line"                for people

Where the vendored copy sits: `factory/vendor/` and then the reference's own path
without `.yaml` (`factory/vendor/skills/<ref>/<skill>/...`,
`factory/vendor/knowledge/<base>/...`), with `VENDORED.json` beside the files.

Skills give instructions, not access: a referenced skill is held to the same
checks as a local one (check_roles.py parses every command it shows), and what
an agent may run is still its own file's `may_call`.

Commands:
  fetch [--reference REL]       resolve every reference (or one) into its vendored copy, with git and no
                                credentials: the repository holds none, and the tool hands git no token
  list [--json]                 every reference, its pin, and whether its vendored copy matches its own record
  verify [--reference REL]      fetch every reference (or one) again at its pinned commit, by the same route as fetch, and
                                compare it with the vendored copy file by file: exit 0 when every copy is its source's
                                bytes, 1 when one differs, 2 when a source could not be reached (not re-checked, never
                                a pass). The validator runs it, and the lock request says what it found and when
  bump REL --to COMMIT          move one reference to another commit, refresh its copy, and write the pull
                                request's description (--body-out): the validator's summary and what changed,
                                file by file, with the skills' or pages' titles. Refused while a study is locked
                                and not closed, unless a person carries it on its old version
                                (--carry-on-old-version studies/NAME), which the pin records
  selftest                      the tool tests itself, with local git repositories as sources

Usage:
  extensions.py fetch [--factory DIR] [--reference REL]
  extensions.py list  [--factory DIR] [--json]
  extensions.py verify [--factory DIR] [--reference REL] [--json]
  extensions.py bump REL --to COMMIT [--factory DIR] [--body-out FILE] [--carry-on-old-version studies/NAME ...]
  extensions.py selftest
"""
import sys

sys.dont_write_bytecode = True
# The clean start, the uv configuration guard and the source-only loader, held once in tools/_start.py and run from its
# source text before anything is imported (docs/WHAT-IS-ENFORCED.md, rows 1.19 and 1.34).
_start = __file__.replace("\\", "/").rpartition("/")[0] + "/_start.py"
exec(compile(open(_start, encoding="utf-8").read(), _start, "exec", dont_inherit=True), globals())

import argparse  # noqa: E402
import contextlib  # noqa: E402
import datetime  # noqa: E402
import hashlib  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import stat  # noqa: E402
import subprocess  # noqa: E402
import tarfile  # noqa: E402
import tempfile  # noqa: E402
import urllib.parse  # noqa: E402
from pathlib import Path  # noqa: E402

import yaml  # noqa: E402
import importlib.util  # noqa: E402


HERE = Path(__file__).resolve().parent
REPO = HERE.parent
common = neighbour("common")  # what the tools share: checksums, YAML read once a key, git by policy
VENDOR = "vendor"
MANIFEST = "VENDORED.json"
SCHEMA = "science-factory/vendored/v1"
NAME = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
COMMIT = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
KINDS = {"skills": "skills", "knowledge": "knowledge base", "methods": "methods"}
DEFAULT_PATH = {"skills": "skills", "methods": "methods"}
REF_KEYS = {"source", "path", "commit", "include", "replaces", "why"}
SOURCE_FORMS = ({"repository"}, {"this-repository"}, {"marketplace", "plugin"})
MOST_FILES, MOST_BYTES = 5000, 50_000_000   # a vendored copy larger than this is refused: a reference names a few skills, a base or a method
DROPPED_FROM_GIT = common.NO_CREDENTIALS_DROPPED  # git runs under the policy `no-credentials` (row 1.42), never another
METHOD_README = ("**What it computes.**", "**On what inputs.**", "**Known limits.**")


class Refused(Exception):
    pass


sha_bytes = common.sha_bytes
load_yaml = common.load_yaml  # a key given twice refused, as the validator reads every file of the definition


# ---------------------------------------------------------------- where references and copies sit
def reference_files(factory: Path) -> list:
    """Every reference file of a definition, as paths from the definition's root: (rel, kind, scope)."""
    factory = Path(factory)
    out = []
    for f in sorted((factory / "skills").glob("*.yaml")) if (factory / "skills").is_dir() else []:
        out.append((f.relative_to(factory).as_posix(), "skills", "shared"))
    for f in sorted((factory / "agents").glob("*/skills/*.yaml")) if (factory / "agents").is_dir() else []:
        out.append((f.relative_to(factory).as_posix(), "skills", f.parent.parent.name))
    for kind in ("knowledge", "methods"):
        for f in sorted((factory / kind).glob("*.yaml")) if (factory / kind).is_dir() else []:
            out.append((f.relative_to(factory).as_posix(), kind, "shared"))
    return out


def is_reference_path(rel: str) -> bool:
    """Is this a place in the definition where a reference file sits?"""
    parts = rel.split("/")
    return rel.endswith(".yaml") and ((len(parts) == 2 and parts[0] in ("skills", "knowledge", "methods"))
                                      or (len(parts) == 4 and parts[0] == "agents" and parts[2] == "skills"))


def vendored_rel(ref_rel: str) -> str:
    """Where a reference's vendored copy sits, from the definition's root."""
    return f"{VENDOR}/{ref_rel.removesuffix('.yaml')}"


def read_reference(factory: Path, rel: str) -> tuple:
    """(the reference as a mapping or None, problems in words)."""
    try:
        spec = load_yaml((Path(factory) / rel).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as e:
        return None, [f"{rel} cannot be read ({e})"]
    except yaml.YAMLError as e:
        return None, [f"{rel} does not parse ({' '.join(str(e).split())[:160]})"]
    if not isinstance(spec, dict):
        return None, [f"{rel} is not a mapping"]
    return spec, reference_problems(rel, spec)


def url_problem(url) -> str | None:
    """Why a source address is not one this tool fetches from, or None. An address carries no credentials."""
    u = str(url or "")
    try:
        p = urllib.parse.urlsplit(u)
    except ValueError:
        return "it is not an address"
    if p.scheme == "file":
        return None if p.path.startswith("/") and not p.netloc and ".." not in p.path.split("/") else "a file:// address names an absolute path and nothing else"
    if p.scheme != "https":
        return "it is not an https address (or file:// for a repository on this machine): git over ssh or plain http is not used"
    if p.username or p.password or "@" in p.netloc:
        return "it carries a user name or a token: a reference holds no credentials, and a public repository needs none"
    if p.query or p.fragment:
        return "it carries a query or a fragment, which a repository's address does not need"
    if not re.fullmatch(r"[A-Za-z0-9.-]+(:\d+)?", p.netloc or "") or not p.path.strip("/"):
        return "it names no host and repository"
    return None


def path_problem(path) -> str | None:
    p = str(path)
    if p == ".":
        return None
    if not p or p.startswith("/") or "\\" in p or any(part in ("", ".", "..") or part.startswith(".") for part in p.split("/")):
        return "it is a folder below the source's top, with no `..`, no hidden part and no leading slash"
    return None


def reference_problems(rel: str, spec: dict) -> list:
    """What is wrong with a reference's form, in words."""
    out, kind = [], kind_of(rel)
    for k in spec:
        if k not in REF_KEYS:
            out.append(f"{rel}: the key `{k}` is not one a reference has (known: {', '.join(sorted(REF_KEYS))})")
    for k in ("source", "commit"):
        if k not in spec:
            out.append(f"{rel}: the key `{k}` is required")
    src = spec.get("source")
    if "source" in spec:
        if not isinstance(src, dict) or set(src) not in [set(f) for f in SOURCE_FORMS]:
            out.append(f"{rel}: `source` is one of `repository: URL`, `this-repository: true`, or `marketplace: URL` with `plugin: NAME`")
        else:
            for key in ("repository", "marketplace"):
                if key in src and url_problem(src[key]):
                    out.append(f"{rel}: source.{key} `{src[key]}`: {url_problem(src[key])}")
            if "this-repository" in src and src["this-repository"] is not True:
                out.append(f"{rel}: source.this-repository is `true`")
            if "plugin" in src and not NAME.match(str(src["plugin"])):
                out.append(f"{rel}: source.plugin `{src['plugin']}` is not a plugin's name")
            if "marketplace" in src and kind != "skills":
                out.append(f"{rel}: a marketplace gives skills, and this reference is for a {KINDS[kind]}")
            if "marketplace" in src and "path" in spec:
                out.append(f"{rel}: a marketplace's plugin says where its skills are; a reference to it has no `path`")
    if "commit" in spec and not isinstance(spec.get("commit"), str):
        out.append(f"{rel}: `commit` was read as a number, not text: write the commit in quotes")
    elif "commit" in spec and not COMMIT.match(str(spec.get("commit"))):
        out.append(f"{rel}: `commit` is `{spec.get('commit')}`, which is not a full commit (40 or 64 hex digits, lower case): a branch "
                   "or a tag can be moved under the reference, and the lock binds what was fetched, so a reference is pinned to a commit")
    if "path" in spec and path_problem(spec["path"]):
        out.append(f"{rel}: `path` {spec['path']}: {path_problem(spec['path'])}")
    if kind == "knowledge":
        if "path" not in spec:
            out.append(f"{rel}: a knowledge base's reference names its folder in the source (`path`, `.` for the top)")
        for k in ("include", "replaces"):
            if k in spec:
                out.append(f"{rel}: a knowledge base is taken whole; its reference has no `{k}`")
    else:
        inc = spec.get("include")
        if not isinstance(inc, list) or not inc or not all(isinstance(x, str) and NAME.match(x) for x in inc) or len(set(inc)) != len(inc):
            out.append(f"{rel}: `include` lists the {KINDS[kind]} to take, each a name (lower case words joined by hyphens), once")
        rep = spec.get("replaces", [])
        if not isinstance(rep, list) or not all(isinstance(x, str) for x in rep):
            out.append(f"{rel}: `replaces` is a list of names")
        elif kind != "skills" and rep:
            out.append(f"{rel}: only a skill may replace a local one; a method's name is used once")
        elif isinstance(inc, list) and set(rep) - set(inc):
            out.append(f"{rel}: `replaces` names {', '.join(sorted(set(rep) - set(inc)))}, which it does not include")
    if "why" in spec and not (isinstance(spec["why"], str) and spec["why"].strip()):
        out.append(f"{rel}: `why` is one line of text")
    stem = rel.rsplit("/", 1)[-1].removesuffix(".yaml")
    if not NAME.match(stem):
        out.append(f"{rel}: `{stem}` is not a name (lower case words joined by hyphens): the path is the name")
    return out


def kind_of(rel: str) -> str:
    parts = rel.split("/")
    return "skills" if parts[0] in ("skills", "agents") else parts[0]


def scope_of(rel: str) -> str:
    parts = rel.split("/")
    return parts[1] if parts[0] == "agents" else "shared"


def manifest_of(factory: Path, rel: str) -> dict | None:
    f = Path(factory) / vendored_rel(rel) / MANIFEST
    try:
        m = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        return None
    return m if isinstance(m, dict) else None


def pin_of(spec: dict) -> dict:
    """What a reference pins, as its vendored copy records it: the source, the path, the commit and what it takes."""
    return {"source": spec.get("source"), "path": spec.get("path"), "commit": spec.get("commit"),
            "include": spec.get("include"), "replaces": spec.get("replaces") or []}


def files_below(d: Path) -> dict:
    """{path: sha256} for every file below a folder but the manifest; a link or a bytecode file is reported by the validator."""
    out = {}
    for p in sorted(Path(d).rglob("*")):
        rel = p.relative_to(d).as_posix()
        if rel == MANIFEST:
            continue
        if p.is_symlink():
            out[rel] = "a link"
        elif p.is_file():
            out[rel] = sha_bytes(p.read_bytes())
    return out


def vendored_problems(factory: Path, rel: str, spec: dict) -> list:
    """Is the vendored copy of this reference there, of this reference, and the bytes it records? In words."""
    where = vendored_rel(rel)
    d = Path(factory) / where
    m = manifest_of(factory, rel)
    if m is None:
        return [f"{rel} has no vendored copy ({where}/{MANIFEST} is missing or does not parse): run `uv run tools/extensions.py fetch`"]
    out = []
    if m.get("schema") != SCHEMA or m.get("reference") != rel:
        out.append(f"{where}/{MANIFEST} is not the record of a vendored copy of {rel}")
    if m.get("pin") != pin_of(spec):
        out.append(f"{where} was fetched for another pin than {rel} gives now (it recorded commit {str((m.get('pin') or {}).get('commit'))[:12]}; "
                   f"the reference says {str(spec.get('commit'))[:12]}): run `uv run tools/extensions.py fetch --reference {rel}`, or "
                   "`bump` to move it on purpose")
    listed = m.get("files") if isinstance(m.get("files"), dict) else {}
    here = files_below(d)
    for f in sorted(set(listed) - set(here)):
        out.append(f"{where}/{f} is recorded in the vendored copy and is not there")
    for f in sorted(set(here) - set(listed)):
        out.append(f"{where}/{f} is in the vendored copy and was not fetched (the record does not list it)")
    for f in sorted(set(here) & set(listed)):
        if here[f] != listed[f]:
            out.append(f"{where}/{f} is not the file that was fetched: its checksum differs from the one the vendored copy records")
    kind = kind_of(rel)
    if kind == "skills":
        for s in spec.get("include") or []:
            if not (d / str(s) / "SKILL.md").is_file():
                out.append(f"{where}: the skill `{s}` the reference includes has no SKILL.md in the vendored copy")
    elif kind == "methods":
        for s in spec.get("include") or []:
            if not (d / str(s) / "known_answer_tests.py").is_file():
                out.append(f"{where}: the method `{s}` has no known_answer_tests.py: a method is taken with its known-answer tests, "
                           "which a study runs before it may use the method")
            try:
                text = (d / str(s) / "README.md").read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                text = ""
            for part in METHOD_README:
                if part not in text:
                    out.append(f"{where}: the method `{s}`'s README.md does not say {part.strip('*').rstrip('.').lower()}")
    elif kind == "knowledge" and not any(f.endswith(".md") for f in here):
        out.append(f"{where}: the knowledge base holds no page (a Markdown file)")
    return out


def stray_copies(factory: Path) -> list:
    """Folders under vendor/ that no reference names."""
    factory, out = Path(factory), []
    names = {vendored_rel(rel) for rel, _, _ in reference_files(factory)}
    base = factory / VENDOR
    for m in sorted(base.rglob(MANIFEST)) if base.is_dir() else []:
        rel = m.parent.relative_to(factory).as_posix()
        if rel not in names:
            out.append(f"{rel} is a vendored copy that no reference names: remove it, or add its reference")
    for f in sorted(base.rglob("*")) if base.is_dir() else []:
        if f.is_file() and not any(f.relative_to(factory).as_posix().startswith(n + "/") for n in names) and f.name != MANIFEST:
            out.append(f"{f.relative_to(factory).as_posix()} sits under vendor/ in no vendored copy a reference names")
    return out


# ---------------------------------------------------------------- what the references give
def references(factory: Path) -> list:
    """Every reference: {rel, kind, scope, spec, problems}; spec is None when it does not parse."""
    out = []
    for rel, kind, scope in reference_files(factory):
        spec, problems = read_reference(factory, rel)
        out.append({"rel": rel, "kind": kind, "scope": scope, "spec": spec, "problems": problems})
    return out


def local_skills(factory: Path) -> dict:
    """{skill: [(scope, folder)]} for the skills that are folders of the definition itself."""
    factory, out = Path(factory), {}
    for scope, base in [("shared", factory / "skills")] + [(a.name, a / "skills") for a in sorted((factory / "agents").glob("*")) if a.is_dir()]:
        for d in sorted(q for q in base.iterdir() if q.is_dir()) if base.is_dir() else []:
            out.setdefault(d.name, []).append((scope, d))
    return out


def referenced_skills(factory: Path) -> dict:
    """{skill: [(scope, vendored folder, reference, replaces?)]} for every skill a reference includes."""
    out = {}
    for r in references(factory):
        if r["kind"] != "skills" or not r["spec"]:
            continue
        d = Path(factory) / vendored_rel(r["rel"])
        for s in r["spec"].get("include") or []:
            if isinstance(s, str):
                out.setdefault(s, []).append((r["scope"], d / s, r["rel"], s in (r["spec"].get("replaces") or [])))
    return out


def skill_dirs(factory: Path) -> dict:
    """{skill: (scope, folder)}: every skill of the definition, the referenced ones with them. A referenced skill that
    `replaces` a local one stands in its place; a name used twice otherwise keeps the local one and the validator
    reports it."""
    local, ref = local_skills(factory), referenced_skills(factory)
    out = {name: places[0] for name, places in local.items()}
    for name, places in ref.items():
        scope, folder, _rel, replaces = places[0]
        if name not in out or replaces:
            out[name] = (scope, folder)
    return out


def skill_front_name(folder: Path) -> tuple:
    """(the `name` a skill's SKILL.md gives in its front matter or None, a problem in words or None)."""
    try:
        text = (Path(folder) / "SKILL.md").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None, None
    if not text.startswith("---\n") or text.find("\n---", 4) < 0:
        return None, None
    try:
        fm = yaml.safe_load(text[4:text.find("\n---", 4)])
    except yaml.YAMLError:
        return None, "its front matter does not parse"
    if not isinstance(fm, dict) or "name" not in fm:
        return None, None
    return str(fm["name"]), None


def skill_problems(factory: Path) -> list:
    """Collisions between local and referenced skills, in words. A skill is known by its folder here and by the `name` in its
    SKILL.md's front matter to Claude Code, which keeps every skill in one flat folder: the two must be the same, for a local
    skill and a referenced one alike, or one skill could take another's name, another agent's included (A6-04)."""
    local, ref, out = local_skills(Path(factory)), referenced_skills(Path(factory)), []
    for name, places in list(local.items()) + [(n, [(p[0], p[1]) for p in ps]) for n, ps in ref.items()]:
        for scope, folder in places:
            given, why = skill_front_name(folder)
            where = Path(folder).resolve().relative_to(Path(factory).resolve()).as_posix() if Path(folder).resolve().is_relative_to(Path(factory).resolve()) else str(folder)
            if why:
                out.append(f"{where}/SKILL.md: {why}")
            elif given is not None and given != name:
                out.append(f"{where}/SKILL.md says `name: {given}`, and its folder is `{name}`: a skill is known by one name, its folder's, "
                           "so its front matter names the folder or nothing (Claude Code would take it as the skill `" + given[:60] + "`)")
    for name, places in ref.items():
        if len(places) > 1:
            out.append(f"the skill `{name}` is included by {len(places)} references ({', '.join(p[2] for p in places)}): a skill's name is used once")
        scope, _folder, rel, replaces = places[0]
        if name in local and not replaces:
            out.append(f"the skill `{name}` is a local skill ({local[name][0][0]}) and is included by {rel}: a name is used once, unless the "
                       f"reference says `replaces: [{name}]`, which the summary of the change then names")
        if replaces and name not in local:
            out.append(f"{rel} says it replaces the local skill `{name}`, and there is no local skill of that name")
    return out


def overrides(factory: Path) -> list:
    """(skill, the reference that replaces it, the local scope it replaces) for every override in force."""
    local = local_skills(Path(factory))
    return [(name, places[0][2], local[name][0][0]) for name, places in referenced_skills(Path(factory)).items()
            if places[0][3] and name in local]


def pins(factory: Path) -> dict:
    """{reference: what it pins}, for the lock and the summary: the source, the commit, what it takes, and the checksum
    of its vendored copy's record."""
    out = {}
    for r in references(factory):
        if not r["spec"]:
            continue
        f = Path(factory) / vendored_rel(r["rel"]) / MANIFEST
        out[r["rel"]] = {"kind": r["kind"], "scope": r["scope"], "source": source_words(r["spec"].get("source")),
                         "commit": r["spec"].get("commit"), "include": r["spec"].get("include"),
                         "replaces": r["spec"].get("replaces") or [],
                         "vendored_sha256": sha_bytes(f.read_bytes()) if f.is_file() else None}
    return out


def titles(factory: Path, rel: str) -> dict:
    """{file in the vendored copy: its title} for each Markdown file: a skill by its front matter's name and
    description, a page by its title or first heading."""
    d, out = Path(factory) / vendored_rel(rel), {}
    for p in sorted(d.rglob("*.md")) if d.is_dir() else []:
        try:
            text = p.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        fm = {}
        if text.startswith("---\n") and text.find("\n---", 4) > 0:
            with contextlib.suppress(yaml.YAMLError):
                got = yaml.safe_load(text[4:text.find("\n---", 4)])
                fm = got if isinstance(got, dict) else {}
        if p.name == "SKILL.md":
            t = f"skill {fm.get('name') or p.parent.name}: {' '.join(str(fm.get('description') or '').split())[:140]}"
        else:
            m = re.search(r"(?m)^#\s+(.+?)\s*$", text)
            t = str(fm.get("title") or (m.group(1) if m else p.stem.replace("-", " ")))
        out[p.relative_to(d).as_posix()] = " ".join(t.split())[:200]
    return out


def tree_sha(d: Path) -> str | None:
    """The checksum of a folder's files by path (a vendored copy's record apart), as a knowledge base is bound."""
    d = Path(d)
    if not d.is_dir():
        return None
    listed = sorted(files_below(d).items())
    return sha_bytes(json.dumps(listed, separators=(",", ":")).encode())


# A knowledge base is a folder in the OpenWiki layout and nothing else (A6-03): Markdown pages, the figures they show, and
# hidden folders another tool keeps (never served). It is not the repository's top, and it holds none of these: the
# definition, the tools, a study, an exploration, a role's account, the acceptance set, a vendored copy, a log.
NOT_IN_A_BASE = ("factory", "tools", "studies", "explorations", "record", "acceptance-cases", "vendor", ".git")
NOT_A_PAGE_FILES = ("factory.yaml", "study-log.jsonl", "exploration-log.jsonl", "set-aside.json", "plan.yaml", "lead.json", MANIFEST)
FIGURE_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp")


def own_base_problem(own, repo: Path) -> str | None:
    """Why `knowledge.own` is not a folder of its own in the OpenWiki layout, or None. `repo` is the repository's top."""
    why = path_problem(own)
    if why:
        return why
    if str(own) == ".":
        return ("it is the repository's top: the own knowledge base is a folder of its own (such as `openwiki`), never the whole "
                "repository, whose studies, records and acceptance cases a wiki server would then serve")
    parts = str(own).split("/")
    hit = next((q for q in parts if q.casefold() in NOT_IN_A_BASE or q.casefold().startswith("acceptance")), None)
    if hit:
        return f"it lies in `{hit}/`, which is the definition, the tools, studies, explorations, records or acceptance cases, never a wiki"
    repo = Path(repo).resolve()
    d = Path(os.path.normpath(repo / str(own)))
    if d == repo or not d.is_relative_to(repo) or (d.exists() and not Path(os.path.realpath(d)).is_relative_to(repo)):
        return "it is not a folder below the repository's top"
    if d.is_symlink():
        return "it is a link: the own knowledge base is a folder"
    for p in sorted(d.rglob("*")) if d.is_dir() else []:
        rel = p.relative_to(d)
        hidden = any(q.startswith(".") for q in rel.parts)
        name = p.name.casefold()
        if p.is_symlink():
            return f"it holds a link ({rel.as_posix()}): a knowledge base is files"
        if p.is_dir() and (name in NOT_IN_A_BASE or name.startswith("acceptance")):
            return (f"it holds `{rel.as_posix()}/`, a folder of the definition, the tools, a study, an exploration, a record, acceptance "
                    "cases or a vendored copy: a knowledge base is pages, nothing else")
        if p.is_file() and (p.name in NOT_A_PAGE_FILES or name.endswith(".jsonl") or "acceptance" in name and "seed" in name):
            return f"it holds `{rel.as_posix()}`, which is a definition, a log, a plan or a vendored copy's record, never a page"
        if p.is_file() and not hidden and p.suffix.lower() not in (".md", *FIGURE_SUFFIXES):
            return (f"it holds `{rel.as_posix()}`, which is neither a Markdown page nor a figure: a knowledge base in the OpenWiki layout "
                    "holds pages and the figures they show")
    return None


def own_base(factory: Path) -> str | None:
    """The folder of this repository's own knowledge base, as factory.yaml names it (`knowledge.own`), or None when it names
    none or one that is not a folder of its own in the OpenWiki layout (A6-03; the validator says why)."""
    try:
        spec = load_yaml((Path(factory) / "factory.yaml").read_text(encoding="utf-8")) or {}
    except (OSError, UnicodeDecodeError, yaml.YAMLError):
        return None
    k = spec.get("knowledge") if isinstance(spec, dict) else None
    own = k.get("own") if isinstance(k, dict) else None
    return str(own) if isinstance(own, str) and not own_base_problem(own, Path(factory).resolve().parent) else None


def head_of(d: Path) -> str | None:
    with contextlib.suppress(OSError, subprocess.SubprocessError, Refused):
        done = git("rev-parse", "HEAD", cwd=Path(d), check=False)
        if done.returncode == 0:
            return done.stdout.decode().strip() or None
    return None


def base_info(root: Path, name: str | None = None) -> dict:
    """Where one knowledge base comes from: a vendored copy of a reference (its source and pinned commit, from its record),
    or a folder read in place (this repository's own base, at the commit checked out, its files by checksum)."""
    root = Path(root).resolve()
    m = None
    with contextlib.suppress(OSError, ValueError, UnicodeDecodeError):
        m = json.loads((root / MANIFEST).read_text(encoding="utf-8"))
    if isinstance(m, dict) and m.get("kind") == "knowledge":
        rel = str(m.get("reference"))
        return {"name": name or rel.rsplit("/", 1)[-1].removesuffix(".yaml"), "kind": "reference", "reference": rel,
                "source": source_words((m.get("pin") or {}).get("source")), "commit": (m.get("pin") or {}).get("commit"),
                "path": str(root), "sha256": tree_sha(root)}
    return {"name": name or root.name, "kind": "in place", "source": "read in place, from the folder as it stands",
            "commit": head_of(root) if root.is_dir() else None, "path": str(root), "sha256": tree_sha(root)}


def knowledge_bases(factory: Path) -> list:
    """Every knowledge base a definition declares: this repository's own (`knowledge.own` in factory.yaml), read in place,
    then each referenced base (factory/knowledge/<name>.yaml), read from its vendored copy. Each says where it came from,
    its commit and the checksum of its files."""
    factory, out = Path(factory).resolve(), []
    own = own_base(factory)
    if own:
        d = factory.parent / own
        info = base_info(d, Path(own).name)
        info.update(kind="own", source="this repository, read in place", absent=not d.is_dir())
        out.append(info)
    for r in references(factory):
        if r["kind"] == "knowledge" and r["spec"]:
            d = factory / vendored_rel(r["rel"])
            info = base_info(d, r["rel"].rsplit("/", 1)[-1].removesuffix(".yaml"))
            info.update(kind="reference", reference=r["rel"], source=source_words(r["spec"].get("source")), commit=r["spec"].get("commit"))
            out.append(info)
    return out


def knowledge_problems(factory: Path) -> list:
    """A base's name is used once, and this repository's own base is a folder below the repository."""
    out, seen = [], {}
    try:
        spec = load_yaml((Path(factory) / "factory.yaml").read_text(encoding="utf-8")) or {}
    except (OSError, UnicodeDecodeError, yaml.YAMLError):
        spec = {}
    k = spec.get("knowledge") if isinstance(spec, dict) else None
    if isinstance(k, dict) and "own" in k and own_base_problem(k.get("own"), Path(factory).resolve().parent):
        out.append(f"factory.yaml: knowledge.own `{k.get('own')}`: {own_base_problem(k.get('own'), Path(factory).resolve().parent)}")
    for b in knowledge_bases(factory):
        if b["name"] in seen:
            out.append(f"the knowledge base `{b['name']}` is named twice ({seen[b['name']]} and {b.get('reference') or 'this repository'}): "
                       "a page is shown with the base it came from, so a base's name is used once")
        seen[b["name"]] = b.get("reference") or "this repository's own"
    return out


def source_words(src) -> str:
    if not isinstance(src, dict):
        return str(src)
    if "repository" in src:
        return str(src["repository"])
    if "marketplace" in src:
        return f"{src['marketplace']} (plugin {src.get('plugin')})"
    return "this repository"


def problems(factory: Path) -> list:
    """Every way the references and their vendored copies are wrong, in words, for the validator's rule `extensions`."""
    factory, out = Path(factory), []
    for r in references(factory):
        out += r["problems"]
        if r["spec"] and not r["problems"]:
            out += vendored_problems(factory, r["rel"], r["spec"])
    out += stray_copies(factory)
    out += skill_problems(factory)
    out += knowledge_problems(factory)
    out += method_problems(factory)
    return out


def method_problems(factory: Path) -> list:
    """A referenced method's name is used once: not twice by references, and not by a method of this repository's methods/."""
    out, seen = [], {}
    local = Path(factory).parent / "methods"
    for r in references(factory):
        if r["kind"] != "methods" or not r["spec"]:
            continue
        for m in r["spec"].get("include") or []:
            if m in seen:
                out.append(f"the method `{m}` is included by {seen[m]} and by {r['rel']}: a method's name is used once")
            seen[m] = r["rel"]
            if (local / str(m)).exists():
                out.append(f"the method `{m}` of {r['rel']} has the name of this repository's methods/{m}: a method's name is used once, and a "
                           "referenced method never stands in place of a local one")
    return out


# ---------------------------------------------------------------- fetching
def git_env() -> dict:
    """The environment git runs in: nothing of the caller's that would point it at another repository, hand it a
    token or a helper that asks for one, or let it ask at a prompt (the policy `no-credentials` of tools/common.py)."""
    return common.git_environment("no-credentials")[0]


GIT_SAFE = common.NO_CREDENTIALS_OPTIONS  # the options that policy puts before every command


def git(*args, cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    done = common.git(*args, policy="no-credentials", cwd=cwd, stdin=subprocess.DEVNULL, timeout=600)
    if check and done.returncode != 0:
        raise Refused(f"git {' '.join(a for a in args[:2])} failed: {done.stderr.decode(errors='replace').strip()[:300]}")
    return done


def repository_of(factory: Path) -> Path:
    """The git repository that holds a definition (for `this-repository`)."""
    done = git("rev-parse", "--show-toplevel", cwd=Path(factory), check=False)
    if done.returncode != 0 or not done.stdout.strip():
        raise Refused(f"{factory} is not in a git repository, so `this-repository` names nothing")
    return Path(done.stdout.decode().strip())


def fetched_commit(url: str, commit: str, into: Path) -> Path:
    """A git repository in `into` holding `commit` from `url`: first that commit alone, as GitHub serves a commit it has;
    then, where the server will not give a commit by its checksum (a local repository will not), every branch and tag,
    after which the commit must be among them."""
    into.mkdir(parents=True, exist_ok=True)
    git("init", "-q", cwd=into)
    one = git("fetch", "-q", "--no-tags", "--depth", "1", url, commit, cwd=into, check=False)
    if one.returncode != 0:
        git("fetch", "-q", "--no-tags", url, "+refs/heads/*:refs/remotes/src/*", "+refs/tags/*:refs/remotes/src-tags/*", cwd=into)
    has = git("rev-parse", "--verify", "--quiet", f"{commit}^{{commit}}", cwd=into, check=False)
    if has.returncode != 0 or has.stdout.decode().strip() != commit:
        raise Refused(f"{url} has no commit {commit}: the reference names a commit the source does not have (or no longer has)")
    return into


def archive(repo: Path, commit: str, path: str, out: Path) -> Path:
    """The folder `path` of `repo` at `commit`, taken out of git into `out` blob by blob, from the tree at that commit (`git
    ls-tree` and `git cat-file`): no attribute of the source (`export-ignore`, `export-subst`, a filter) changes what is taken,
    so the copy is what a reader sees at that commit (A6-18). A link, a submodule, a bytecode file or a tree larger than the
    tool takes is refused: a definition is files, and source."""
    args = ["ls-tree", "-r", "-z", "--full-tree", commit] + (["--", path] if path != "." else [])
    done = git(*args, cwd=repo, check=False)
    entries = [e for e in done.stdout.decode("utf-8", "surrogateescape").split("\0") if e]
    if done.returncode != 0 or not entries:
        raise Refused(f"the commit {commit[:12]} has no folder `{path}`: {done.stderr.decode(errors='replace').strip()[:200]}")
    taken, total = [], 0
    for e in entries:
        meta, _, name = e.partition("\t")
        mode, kind, sha = meta.split()
        if path != "." and not (name + "/").startswith(path.rstrip("/") + "/"):
            continue
        if mode == "120000":
            raise Refused(f"{name} at {commit[:12]} is a link: a vendored copy is files, so that its checksum covers what is read")
        if kind != "blob":
            raise Refused(f"{name} at {commit[:12]} is a {kind} (a submodule): a vendored copy is files of the source's own tree")
        parts = name.split("/")
        if "__pycache__" in parts or name.endswith((".pyc", ".pyo")):
            raise Refused(f"{name} at {commit[:12]} is bytecode: a definition is source")
        if parts[-1] == MANIFEST:
            raise Refused(f"{name} at {commit[:12]} carries the name of a vendored copy's record ({MANIFEST})")
        if any(q in ("", ".", "..") for q in parts) or name.startswith("/"):
            raise Refused(f"{name!r} at {commit[:12]} is not a plain path below the folder")
        taken.append((mode, sha, name))
    if not taken:
        raise Refused(f"the commit {commit[:12]} has no files in `{path}`")
    blobs = common.git("cat-file", "--batch", policy="no-credentials", cwd=repo, input="".join(f"{sha}\n" for _m, sha, _n in taken).encode(),
                       timeout=600)
    if blobs.returncode != 0:
        raise Refused(f"git cat-file failed: {blobs.stderr.decode(errors='replace').strip()[:200]}")
    data, at = blobs.stdout, 0
    out.mkdir(parents=True, exist_ok=True)
    for mode, sha, name in taken:
        nl = data.index(b"\n", at)
        head = data[at:nl].decode().split()
        if len(head) != 3 or head[0] != sha or head[1] != "blob":
            raise Refused(f"git cat-file did not give the blob {sha[:12]} of {name}")
        size = int(head[2])
        body = data[nl + 1:nl + 1 + size]
        # The bytes taken are the blob the tree names, worked out from the bytes themselves (A7-01): an answer under the asked
        # name with other bytes (a replace object, a store borrowed from elsewhere) is refused, whatever stood in between.
        if common.blob_id(body, "sha256" if len(sha) == 64 else "sha1") != sha:
            raise Refused(f"git gave other bytes than the blob {sha[:12]} of {name} under its name (a replace object or an object "
                          "store borrowed from elsewhere): a vendored copy is the source's own bytes")
        at = nl + 1 + size + 1
        total += size
        if len(taken) > MOST_FILES or total > MOST_BYTES:
            raise Refused(f"the folder `{path}` at {commit[:12]} holds {len(taken)} files, more than {total} bytes: more than a reference takes "
                          f"({MOST_FILES} files, {MOST_BYTES} bytes)")
        f = out / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(body)
        f.chmod(0o755 if mode == "100755" else 0o644)
    return out / path if path != "." else out


def marketplace_plugin(repo: Path, commit: str, plugin: str, tmp: Path) -> tuple:
    """(the repository and commit that hold the plugin, its folder there, words for the record). The plugin is read from
    the marketplace's `.claude-plugin/marketplace.json` at the pinned commit. A plugin kept in the marketplace's own
    repository is taken at that commit; one kept in another repository is taken only where the marketplace gives its
    full commit (`sha`); a tag or a branch there is refused, as in a reference."""
    shown = git("show", f"{commit}:.claude-plugin/marketplace.json", cwd=repo, check=False)
    if shown.returncode != 0:
        raise Refused(f"the marketplace has no .claude-plugin/marketplace.json at {commit[:12]}")
    try:
        listing = json.loads(shown.stdout.decode())
    except ValueError:
        raise Refused("the marketplace's .claude-plugin/marketplace.json is not JSON")
    entry = next((p for p in listing.get("plugins") or [] if isinstance(p, dict) and p.get("name") == plugin), None)
    if entry is None:
        raise Refused(f"the marketplace lists no plugin `{plugin}` at {commit[:12]}")
    src = entry.get("source")
    if isinstance(src, str):
        rel = src.strip().removeprefix("./").rstrip("/") or "."
        if path_problem(rel):
            raise Refused(f"the plugin `{plugin}`'s source `{src}`: {path_problem(rel)}")
        return repo, commit, (rel + "/skills" if rel != "." else "skills"), f"the marketplace's own repository, folder {rel}"
    if isinstance(src, dict) and src.get("source") in ("github", "url", "git"):
        url = f"https://github.com/{src['repo']}" if src.get("source") == "github" and src.get("repo") else str(src.get("url") or "")
        sha = str(src.get("sha") or "")
        if url_problem(url):
            raise Refused(f"the plugin `{plugin}` is kept at `{url}`: {url_problem(url)}")
        if not COMMIT.match(sha):
            raise Refused(f"the plugin `{plugin}` is kept in another repository ({url}) at `{src.get('ref') or 'its default branch'}`, "
                          "which is not a commit: reference that repository directly, pinned to a commit")
        other = fetched_commit(url, sha, tmp / "plugin")
        return other, sha, str(src.get("path") or ".").strip("/") + "/skills" if src.get("path") else "skills", f"{url} at {sha}"
    raise Refused(f"the plugin `{plugin}`'s source is not one this tool reads (a folder of the marketplace, or a repository with a `sha`)")


def fetch_one(factory: Path, rel: str, dest: Path | None = None) -> dict:
    """Resolve one reference into its vendored copy, replacing what was there (or into `dest`, a folder of the caller's, which
    leaves the vendored copy as it is: how `verify` fetches it again to compare). Returns its record."""
    factory = Path(factory).resolve()
    spec, why = read_reference(factory, rel)
    if spec is None or why:
        raise Refused("; ".join(why))
    kind, src, commit = kind_of(rel), spec["source"], spec["commit"]
    with tempfile.TemporaryDirectory(prefix="sf-fetch-") as t:
        t = Path(t)
        resolved = {}
        if "this-repository" in src:
            repo = repository_of(factory)
            found = common.history_indirection(repo, policy="no-credentials", shallow=False)
            if found:  # A7-01: what this clone shows at the pinned commit must be the repository's own bytes
                raise Refused("this repository's clone could show other bytes than its own at the pinned commit: " + "; ".join(found[:4]))
            if git("rev-parse", "--verify", "--quiet", f"{commit}^{{commit}}", cwd=repo, check=False).returncode != 0:
                raise Refused(f"this repository has no commit {commit}")
            path = spec.get("path") or DEFAULT_PATH[kind]
            resolved = {"repository": "this repository", "commit": commit, "path": path}
        else:
            url = src.get("repository") or src.get("marketplace")
            repo = fetched_commit(url, commit, t / "source")
            path = spec.get("path") or DEFAULT_PATH.get(kind)
            resolved = {"repository": url, "commit": commit, "path": path}
            if "marketplace" in src:
                repo, commit, path, said = marketplace_plugin(repo, commit, src["plugin"], t)
                resolved = {"repository": url, "commit": spec["commit"], "plugin": src["plugin"], "plugin_from": said,
                            "plugin_commit": commit, "path": path}
        got = archive(repo, commit, path, t / "tree")
        out = t / "out"
        out.mkdir()
        if kind == "knowledge":
            shutil.copytree(got, out, dirs_exist_ok=True)
        else:
            for s in spec["include"]:
                if not (got / s).is_dir():
                    raise Refused(f"the source has no {KINDS[kind][:-1]} `{s}` in `{path}` at {commit[:12]}")
                shutil.copytree(got / s, out / s)
        for p in out.rglob("*"):  # a vendored copy is files: modes as git carries them, nothing else
            if p.is_file():
                p.chmod(0o755 if p.stat().st_mode & stat.S_IXUSR else 0o644)
        record = {"schema": SCHEMA, "reference": rel, "kind": kind, "pin": pin_of(spec), "resolved": resolved,
                  "files": files_below(out), "fetched_by": "tools/extensions.py fetch"}
        (out / MANIFEST).write_text(json.dumps(record, indent=1, sort_keys=True) + "\n")
        dest = Path(dest) if dest is not None else factory / vendored_rel(rel)
        if dest.exists():
            shutil.rmtree(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(out, dest)
    return record


def fetch(factory: Path, only: str | None = None) -> list:
    factory = Path(factory).resolve()
    rels = [rel for rel, _, _ in reference_files(factory)]
    if only:
        if only not in rels:
            raise Refused(f"{only} is not a reference of this definition (they are: {', '.join(rels) or 'none'})")
        rels = [only]
    return [fetch_one(factory, rel) for rel in rels]


# ---------------------------------------------------------------- checking a vendored copy against its source
VERIFIED = {}  # (reference, the reference's bytes, the vendored copy's checksum) -> the answer, so that one process asks once


def verify_one(factory: Path, rel: str) -> dict:
    """Fetch one reference again at its pinned commit, through the same safe git route as `fetch`, into a folder of this tool's,
    and compare it with the vendored copy file by file, both ways, and with the copy's record (A6-02). {reference, commit, state:
    "matches" | "differs" | "not re-checked", why: [...], at}. A source that cannot be reached is `not re-checked`, never a match."""
    factory = Path(factory).resolve()
    spec, why = read_reference(factory, rel)
    at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    row = {"reference": rel, "commit": (spec or {}).get("commit"), "source": source_words((spec or {}).get("source")), "at": at}
    if spec is None or why:
        return {**row, "state": "not re-checked", "why": why or ["the reference cannot be read"]}
    key = (rel, sha_bytes((factory / rel).read_bytes()), tree_sha(factory / vendored_rel(rel)) or "absent")
    if key in VERIFIED:
        return dict(VERIFIED[key])
    with tempfile.TemporaryDirectory(prefix="sf-verify-") as t:
        try:
            again = fetch_one(factory, rel, dest=Path(t) / "again")
        except (Refused, OSError, subprocess.SubprocessError) as e:
            got = {**row, "state": "not re-checked", "why": [f"the source could not be fetched at {str(spec.get('commit'))[:12]}: {str(e)[:300]}"]}
            VERIFIED[key] = got
            return got
        fresh = files_below(Path(t) / "again")
    here = files_below(factory / vendored_rel(rel))
    m = manifest_of(factory, rel) or {}
    diff = [f"{f}: at the source, not in the vendored copy" for f in sorted(set(fresh) - set(here))]
    diff += [f"{f}: in the vendored copy, not at the source" for f in sorted(set(here) - set(fresh))]
    diff += [f"{f}: its bytes differ from the source's at that commit" for f in sorted(set(here) & set(fresh)) if here[f] != fresh[f]]
    if (m.get("files") or {}) != again["files"]:
        diff.append(f"{MANIFEST}: the files it records are not the source's at that commit")
    if m.get("pin") != again["pin"] or m.get("resolved") != again["resolved"]:
        diff.append(f"{MANIFEST}: the pin or the place it records is not what the reference resolves to")
    got = {**row, "state": "differs" if diff else "matches", "why": diff}
    VERIFIED[key] = got
    return got


def verify(factory: Path, only: str | None = None) -> list:
    """Every reference (or one), fetched again at its pinned commit and compared with its vendored copy."""
    factory = Path(factory).resolve()
    rels = [rel for rel, _, _ in reference_files(factory)]
    if only:
        if only not in rels:
            raise Refused(f"{only} is not a reference of this definition (they are: {', '.join(rels) or 'none'})")
        rels = [only]
    return [verify_one(factory, rel) for rel in rels]


def verify_words(rows: list) -> str:
    if not rows:
        return "no references: nothing is vendored, so nothing is re-checked against a source"
    out = []
    for r in rows:
        word = {"matches": "re-checked against its source: the bytes match", "differs": "DIFFERS FROM ITS SOURCE",
                "not re-checked": "VENDORED COPY NOT RE-CHECKED AGAINST ITS SOURCE (this is never a pass)"}[r["state"]]
        out.append(f"{r['reference']}: {r['source']} at {str(r['commit'])[:12]}, {r['at']}: {word}")
        out += [f"  {q}" for q in r["why"][:20]]
    return "\n".join(out)


# ---------------------------------------------------------------- listing
def listing(factory: Path) -> list:
    factory, out = Path(factory).resolve(), []
    for r in references(factory):
        spec = r["spec"] or {}
        state = "; ".join(r["problems"]) or "; ".join(vendored_problems(factory, r["rel"], spec)) or "fetched, and the bytes match"
        out.append({"reference": r["rel"], "kind": r["kind"], "scope": r["scope"], "source": source_words(spec.get("source")),
                    "commit": spec.get("commit"), "include": spec.get("include"), "replaces": spec.get("replaces") or [],
                    "vendored": vendored_rel(r["rel"]), "state": state, "why": spec.get("why")})
    return out


def listing_words(rows: list) -> str:
    if not rows:
        return "no references: every skill, knowledge base and method of this definition is its own"
    lines = []
    for x in rows:
        lines.append(f"{x['reference']} ({x['kind']}, {x['scope']}): {x['source']} at {str(x['commit'])[:12]}"
                     + (f", taking {', '.join(x['include'])}" if x["include"] else ", taken whole")
                     + (f"; replaces the local {', '.join(x['replaces'])}" if x["replaces"] else ""))
        lines.append(f"  vendored in factory/{x['vendored']}: {x['state']}")
    return "\n".join(lines)


# ---------------------------------------------------------------- the command line
def bump(factory: Path, rel: str, to: str, carry: list | None = None) -> dict:
    """Move one reference to another commit and refresh its vendored copy, in the study repository's work tree, and say
    what changed for the pull request that carries it. Refused while a study is locked and not closed, because the lock
    binds the definition and a moved reference blocks that study's opening, unless a person carries the study on its old
    version, which the pin (factory-pin.yaml) records with the commit before the bump, as an update of the factory does."""
    factory = Path(factory).resolve()
    repo = factory.parent
    if rel not in [r for r, _, _ in reference_files(factory)]:
        raise Refused(f"{rel} is not a reference of this definition")
    if not COMMIT.match(str(to or "")):
        raise Refused(f"--to `{to}` is not a full commit (40 or 64 hex digits): a reference moves to a commit, never a branch or a tag")
    spec, why = read_reference(factory, rel)
    if spec is None or why:
        raise Refused("; ".join(why))
    if spec["commit"] == to:
        raise Refused(f"{rel} is already at {to[:12]}")
    fu = neighbour("factory_update")
    locked = fu.locked_studies(repo)
    carried = {str(c).strip("/") for c in carry or []}
    unknown = sorted(carried - {x["study"] for x in locked})
    if unknown:
        raise Refused(f"--carry-on-old-version names {', '.join(unknown)}, which is not a locked study that is still open here")
    left = [x for x in locked if x["study"] not in carried]
    if left:
        raise Refused(f"{', '.join(x['study'] for x in left)} is locked and not closed. A locked study is bound to its definition, the "
                      "references and their vendored copies included, and moving a reference would block its opening. Close it first, or "
                      f"carry it on its old version (`--carry-on-old-version {left[0]['study']}`) and open it from a checkout of the commit "
                      "before the bump")
    pin = None
    if carried:
        pin = fu.read_pin(repo)  # a carried study is recorded where an update records one
    before_commit = head_of(repo)
    if carried and not before_commit:
        raise Refused(f"{repo} has no commit to carry a study on: commit first")
    cf = neighbour("check_factory")
    with tempfile.TemporaryDirectory(prefix="sf-bump-") as t:
        old = Path(t) / "factory"
        shutil.copytree(factory, old)
        text = (factory / rel).read_text(encoding="utf-8")
        moved = re.sub(r"(?m)^commit:.*$", f'commit: "{to}"', text, count=1)
        (factory / rel).write_text(moved)
        try:
            record = fetch_one(factory, rel)
        except Refused:
            (factory / rel).write_text(text)
            raise
        summary = [str(x) for x in cf.summary(old, factory)]
        word, code, problems_, nv = cf.result(factory)
    if carried:
        pin["carried_on_old_version"] = list(pin.get("carried_on_old_version") or []) + [
            {"study": x["study"], "version": x["version"], "definition_sha256": x["definition_sha256"], "commit_before_update": before_commit,
             "moved": f"{rel} from {spec['commit']} to {to}"} for x in locked if x["study"] in carried]
        (repo / fu.PIN).write_text(fu.pin_text(pin))
    out = {"reference": rel, "from": spec["commit"], "to": to, "source": source_words(spec.get("source")), "summary": summary,
           "check": word, "problems": problems_ + nv, "carried": sorted(carried), "files": len(record["files"])}
    out["body"] = bump_body(out)
    return out


def bump_body(b: dict) -> str:
    lines = [f"# Move the reference {b['reference']} to {b['to'][:12]}", "",
             f"This pull request moves `factory/{b['reference']}` from commit {b['from'][:12]} to {b['to'][:12]} of {b['source']}, and replaces its "
             f"vendored copy (`factory/{vendored_rel(b['reference'])}`, {b['files']} file(s)) with the files at that commit, each by checksum. "
             "Merging it changes the definition every new study is locked to; it is reviewed like any change to `factory/`. Nothing in it opens, "
             "locks or signs anything.", "", "## What this change does to the definition", "",
             "From `check_factory.py --summary` of the definition before the move against the one this pull request writes:", ""]
    lines += [("" if x.startswith("  ") else "- ") + x for x in b["summary"]]
    lines += ["", "## Studies", ""]
    lines.append("No study here is locked and still open." if not b["carried"] else
                 "Carried on the old version by a person's choice, each opened from a checkout of the commit before this move (the pin records it): "
                 + ", ".join(f"`{s}`" for s in b["carried"]) + ". A locked study is bound to its definition, its references included.")
    lines += ["", "## The check", "", f"`check_factory.py` on the definition this pull request writes: **{b['check']}**."]
    lines += [f"- {q}" for q in b["problems"][:20]]
    lines += ["", "Before merging, give the definition a new version and record the move with `uv run tools/sf.py log-change` (its prediction; "
              "what it did after the merge).", ""]
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("fetch", allow_abbrev=False, help="resolve every reference into its vendored copy")
    p.add_argument("--factory", type=Path, default=REPO / "factory")
    p.add_argument("--reference", default=None, help="one reference, as a path from the definition's root (skills/NAME.yaml)")
    p = sub.add_parser("list", allow_abbrev=False, help="every reference, its pin, and whether its copy matches")
    p.add_argument("--factory", type=Path, default=REPO / "factory")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("verify", allow_abbrev=False, help="fetch every reference again at its commit and compare it with its vendored copy")
    p.add_argument("--factory", type=Path, default=REPO / "factory")
    p.add_argument("--reference", default=None, help="one reference, as a path from the definition's root (skills/NAME.yaml)")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("bump", allow_abbrev=False, help="move one reference to another commit and refresh its vendored copy")
    p.add_argument("reference", help="the reference, as a path from the definition's root (skills/NAME.yaml)")
    p.add_argument("--to", required=True, help="the full commit to move it to")
    p.add_argument("--factory", type=Path, default=REPO / "factory")
    p.add_argument("--body-out", dest="body_out", default=None, help="write the pull request's description here")
    p.add_argument("--carry-on-old-version", dest="carry", action="append", default=None,
                   help="a locked study (studies/NAME) a person keeps on the definition it was locked to; repeatable")
    sub.add_parser("selftest", allow_abbrev=False)
    return ap


def main() -> int:
    a = build_parser().parse_args()
    try:
        if a.cmd == "selftest":
            return selftest()
        sf = neighbour("sf")
        why = common.inside_a_look(sf.fence)
        if why:  # a script the tools run works on data; it does not change the definition or read it for an agent
            raise Refused(why)
        sf.refuse_dirty_environment()
        if a.cmd == "fetch":
            for rec in fetch(a.factory, a.reference):
                print(f"fetched {rec['reference']}: {source_words(rec['pin']['source'])} at {rec['pin']['commit'][:12]}, "
                      f"{len(rec['files'])} file(s) into factory/{vendored_rel(rec['reference'])}")
            print("now run `uv run tools/check_factory.py`, and commit the reference with its vendored copy")
            return 0
        if a.cmd == "bump":
            got = bump(a.factory, a.reference, a.to, a.carry)
            if a.body_out:
                Path(a.body_out).write_text(got["body"])
            print(got["body"] if not a.body_out else f"moved {got['reference']} to {got['to'][:12]}; check_factory: {got['check']}; "
                  f"the pull request's description is in {a.body_out}")
            return 0 if got["check"] == "valid" else 1
        if a.cmd == "verify":
            rows = verify(a.factory, a.reference)
            print(json.dumps(rows, indent=1) if a.json else verify_words(rows))
            states = {r["state"] for r in rows}
            return 1 if "differs" in states else 2 if "not re-checked" in states else 0
        if a.cmd == "list":
            rows = listing(a.factory)
            print(json.dumps(rows, indent=1) if a.json else listing_words(rows))
            return 0
    except Exception as r:  # this tool's refusal, or the study tool's (a dirty environment, a look)
        if type(r).__name__ != "Refused":
            raise
        print(f"REFUSED: {r}", file=sys.stderr)
        return 2
    return 2


def selftest(*args, **kwargs) -> int:
    """The tool tests itself: tools/selftests/extensions.py, run from its source text in this tool's own globals."""
    return _selftests()["selftest"](*args, **kwargs)


if __name__ == "__main__":
    sys.exit(main())
