#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml"]
# ///
"""factory_update: bring a study repository's copy of the factory up to a newer one.

A scientist copies `factory/` and `tools/` of the science factory into the
repository where their science lives (docs/CREATE-A-FACTORY.md), then edits
it: the repository's name in the platform block the acts share, a local
version, their own settings. Without this tool that copy never receives a
fix. With it, the copy carries a pin, and an update is a pull request a
person reviews.

The pin is `factory-pin.yaml` at the top of the study repository: the source
repository, the version of the definition copied, the commit it came from,
the checksum of that definition tree (as `check_factory.py --checksum`
gives it, the change log apart) and of `tools/`, and any study a person chose
to carry on its old definition. This tool writes it; nobody edits it by hand.

  pin       write the pin for a repository whose factory/ and tools/ were
            copied from the source at a commit (`--at`, default HEAD)
  status    compare, and write nothing: has the source moved, what would
            change, what is kept, what conflicts, which studies are locked
  update    write the newer definition and tools into the study repository on
            a new branch, keeping this repository's own edits, bump the pin,
            add a record to the change log, commit, and write the pull
            request's description (`--body-out`)
  selftest  the tool tests itself, in throwaway git repositories

How an update merges, file by file, against the definition at the pinned
commit (the base): a file changed only upstream is taken; a file changed only
here is kept; a file changed on both sides is merged line by line and refused
if the lines meet. References (skills/<ref>.yaml, agents/<a>/skills/<ref>.yaml,
knowledge/<base>.yaml, methods/<ref>.yaml) and their vendored copies under vendor/
are this repository's own: an update keeps them as they are and never moves one
(tools/extensions.py bump does), and lists upstream's, which it does not take.
`factory.yaml` is merged field by field: a field changed on
both sides to different values is refused, by name, with the three values,
and the merged text must say exactly what the merged fields say. A copy
made before definition 0.34.0, whose lock, signature and so what each named
where the acts are carried (harness, repository, branch, merge methods,
approvals), is read in the new layout: its own values go into the one
`procedure.platform` block, and values that differ between them are refused,
by name. The field
`version` is the tool's: the update gives the definition upstream's version,
or, where this repository's edits are kept, `<upstream version>+local.<n>`, a
version no upstream record can use. The change log is this repository's own,
with upstream's new records after it and one record of the update (its
prediction; what it did is recorded after the merge). `tools/` is taken from
upstream, and a tool edited here and changed upstream is refused. Nothing in
`methods/` or `examples/` is touched.

A locked study is bound to its definition: the lock binds the tree's
checksum, its version and `tools/`, and a changed definition blocks its
opening. So an update is refused while any study is locked and not closed,
unless a person carries that study on its old version
(`--carry-on-old-version studies/NAME`): the pin then records it with the
commit before the update, and its opening is made from a checkout of that
commit (`tools/waiting.py` says so).

Usage:
  factory_update.py pin    --repo DIR --source CLONE [--at REF]
  factory_update.py status --repo DIR --source CLONE [--to REF|PATH] [--json]
  factory_update.py update --repo DIR --source CLONE [--to REF|PATH] --by ACTOR [--model MODEL]
                           [--branch NAME] [--carry-on-old-version studies/NAME ...] [--body-out FILE]
                           [--git-identity "NAME <EMAIL>"] [--json]
  factory_update.py selftest

CLONE is a git clone of the science factory. REF is a commit, branch or tag in
it (default HEAD); PATH is a clean checkout holding factory/ and tools/.
ACTOR is human:<id>, agent:<id> (with --model) or platform:<host> for the
workflow (factory/harnesses/github/update.workflow.yml).

The JSON (`--json`), schema `science-factory/factory-update/v1`:
  {"schema", "repository", "pin", "from": {"version", "commit", "definition_sha256"},
   "to": {"version", "commit", "definition_sha256"}, "moved", "update_needed",
   "factory": {"from_upstream": [path], "kept_here": [path], "merged": [path],
               "fields_kept_here": [{"field", "value"}], "references_kept": [path], "upstream_references_not_taken": [path],
               "conflicts": [{"file", "field"?, "base", "here", "upstream", "why"}]},
   "tools": {"from_upstream": [path], "kept_here": [path], "conflicts": [...]},
   "change_log": {"upstream_records": [{"version", "change", "predicted", "observed", "at"}]},
   "locked_studies": [{"study", "version", "definition_sha256", "carried"}],
   "refused": [reason], "version_after", "branch", "commit", "check", "body", "says"}
`refused` empty means the update can be made (status) or was made (update).
"""
import sys

sys.dont_write_bytecode = True
# The clean start, the uv configuration guard and the source-only loader, held once in tools/_start.py and run from its
# source text before anything is imported (docs/WHAT-IS-ENFORCED.md, rows 1.19 and 1.34).
_start = __file__.replace("\\", "/").rpartition("/")[0] + "/_start.py"
exec(compile(open(_start, encoding="utf-8").read(), _start, "exec", dont_inherit=True), globals())

import argparse  # noqa: E402
import contextlib  # noqa: E402
import copy  # noqa: E402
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


sf = neighbour("sf")
common = sf.common  # what the tools share: git by policy
cf = sf.definition_tool()  # check_factory.py: how a tree's checksum is made
Refused = sf.Refused
SCHEMA = "science-factory/factory-update/v1"
PIN = "factory-pin.yaml"
LOG = "change-log.jsonl"
ABSENT = "(absent)"
VERSION = re.compile(r"(?m)^version:[ \t]*(\S+)")
SAYS = ("A locked study is bound to its definition: the lock binds the definition tree's checksum, its version and tools/, and a "
        "changed definition blocks its opening. An update is a change to the definition, reviewed as a pull request like any other.")


# ---------------------------------------------------------------- git and trees
def run_git(*args, cwd: Path, identity: str | None = None, check: bool = True, data: bytes | None = None) -> subprocess.CompletedProcess:
    """git, with nothing of the caller's environment that would point it at another repository."""
    pre = []
    if identity:
        m = re.fullmatch(r"\s*(.+?)\s*<([^<>\s]+)>\s*", identity)
        if not m:
            raise Refused("--git-identity is `NAME <EMAIL>`")
        pre = ["-c", f"user.name={m.group(1)}", "-c", f"user.email={m.group(2)}"]
    done = common.git("-c", "commit.gpgsign=false", *pre, *args, policy="no-git-variables", keep_python=sf.KEPT_PYTHON, cwd=cwd, input=data)
    if check and done.returncode != 0:
        raise Refused(f"git {' '.join(args[:3])} in {cwd} failed: {done.stderr.decode(errors='replace').strip()[:300]}")
    return done


def commit_of(clone: Path, ref: str) -> str:
    done = run_git("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}", cwd=clone, check=False)
    if done.returncode != 0:
        raise Refused(f"{ref} is not a commit in {clone}: fetch it first (the pin names a commit of the source repository)")
    return done.stdout.decode().strip()


def tree_at(clone: Path, commit: str, out: Path) -> Path:
    """factory/ and tools/ of the source at a commit, taken out of git into a folder."""
    done = run_git("archive", "--format=tar", commit, "factory", "tools", cwd=clone, check=False)
    if done.returncode != 0:
        raise Refused(f"the commit {commit[:12]} of {clone} has no factory/ and tools/ to update from")
    out.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(done.stdout)) as tar:
        tar.extractall(out, filter="data")
    return out


def files(root: Path) -> dict:
    """{path: (bytes, executable)} for every file under a folder."""
    if not root.is_dir():
        return {}
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_symlink():
            raise Refused(f"{p} is a symlink: a definition and its tools are files themselves")
        if p.is_file():
            out[p.relative_to(root).as_posix()] = (p.read_bytes(), bool(p.stat().st_mode & stat.S_IXUSR))
    return out


def write_files(root: Path, got: dict) -> None:
    if root.exists():
        shutil.rmtree(root)
    for rel, (data, exe) in got.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        if exe:
            p.chmod(p.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def source_name(clone: Path) -> str:
    done = run_git("remote", "get-url", "origin", cwd=clone, check=False)
    url = done.stdout.decode().strip() if done.returncode == 0 else ""
    return url or str(clone.resolve())


# ---------------------------------------------------------------- the pin
def read_pin(repo: Path) -> dict:
    f = repo / PIN
    if not f.is_file():
        raise Refused(f"{repo} has no {PIN}: write it once with `factory_update.py pin --repo {repo} --source CLONE --at COMMIT`, naming the "
                      "commit of the science factory its factory/ and tools/ were copied from")
    try:
        pin = yaml.safe_load(f.read_text())
    except yaml.YAMLError as e:
        raise Refused(f"{f} is not YAML ({e})")
    need = ("source", "version", "commit", "definition_sha256", "tools_sha256")
    if not isinstance(pin, dict) or any(not pin.get(k) for k in need) or not re.fullmatch(r"[0-9a-f]{40,64}", str(pin.get("commit"))):
        raise Refused(f"{f} names the source, the version, the commit (its full checksum), definition_sha256 and tools_sha256")
    return pin


def pin_text(pin: dict) -> str:
    head = ("# Where this repository's factory came from. tools/factory_update.py writes this file; nobody edits it by hand.\n"
            "# source: the science factory's repository; version and commit: what factory/ and tools/ were copied or last updated\n"
            "# from; definition_sha256 and tools_sha256: the checksums of those trees there (the change log apart), so the base of\n"
            "# the next update can be checked; carried_on_old_version: studies a person chose to keep on the definition they\n"
            "# were locked to, each opened from a checkout of the commit before the update.\n")
    return head + yaml.safe_dump(pin, sort_keys=False)


def checksums(tree: Path) -> dict:
    spec = yaml.safe_load((tree / "factory" / "factory.yaml").read_text())
    return {"version": str(spec.get("version")), "definition_sha256": cf.tree_checksum(tree / "factory")["sha256"],
            "tools_sha256": cf.tools_checksum(tree / "tools")["sha256"]}


def cmd_pin(a) -> dict:
    repo, clone = Path(a.repo).resolve(), Path(a.source).resolve()
    if (repo / PIN).exists():
        raise Refused(f"{repo / PIN} exists: the pin is moved by `update`, never written again by hand")
    commit = commit_of(clone, a.at or "HEAD")
    with tempfile.TemporaryDirectory() as t:
        up = tree_at(clone, commit, Path(t) / "up")
        sums = checksums(up)
        differ = sorted(k for k in set(files(up / "tools")) | set(files(repo / "tools")) if files(up / "tools").get(k) != files(repo / "tools").get(k))
    pin = {"source": source_name(clone), "version": sums["version"], "commit": commit, "definition_sha256": sums["definition_sha256"],
           "tools_sha256": sums["tools_sha256"], "pinned_at": sf.now(), "carried_on_old_version": []}
    (repo / PIN).write_text(pin_text(pin))
    return {"schema": SCHEMA, "repository": str(repo), "pin": pin, "tools_differ_here": differ,
            "says": f"pinned to version {pin['version']} at {commit[:12]} of {pin['source']}"
                    + (f"; tools/ here differs from that commit in {', '.join(differ[:5])}: those count as edits made here" if differ else "")}


# ---------------------------------------------------------------- merging
def flat(obj, at=()) -> dict:
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            out.update(flat(v, at + (str(k),)))
        return out if out or not at else {at: {}}
    return {at: obj}


def field(p: tuple) -> str:
    return ".".join(p)


def shown(v) -> str:
    return ABSENT if v is ABSENT else json.dumps(v, default=str)


def merge_lines(here: bytes, base: bytes, up: bytes) -> tuple:
    """(merged bytes, number of places the lines meet), by git's three-way merge of one file."""
    with tempfile.TemporaryDirectory() as t:
        paths = []
        for name, data in (("here", here), ("base", base), ("upstream", up)):
            (Path(t) / name).write_bytes(data)
            paths.append(str(Path(t) / name))
        done = run_git("merge-file", "-p", "--quiet", *paths, cwd=Path(t), check=False)
    if done.returncode < 0 or done.returncode > 127:
        raise Refused("git merge-file could not merge a file")
    return done.stdout, done.returncode


def set_version(text: str, v: str) -> str:
    return VERSION.sub(lambda m: m.group(0).replace(m.group(1), v), text, count=1)


def scalar_spans(text: str) -> dict:
    """{field: (start, end)} of every scalar value under mappings, by its place in the text, comments and all left where they are."""
    out = {}

    def walk(node, at=()):
        if isinstance(node, yaml.MappingNode):
            for k, v in node.value:
                walk(v, at + (str(k.value),))
        elif isinstance(node, yaml.ScalarNode) and at:
            out[at] = (node.start_mark.index, node.end_mark.index)
    walk(yaml.compose(text))
    return out


def upstream_with_these(up: str, here: str, fields: list, read_here_at: dict | None = None) -> str | None:
    """Upstream's text with this repository's value of each field put in place of upstream's, scalar by scalar, so that every
    comment and every line upstream wrote stays as upstream wrote it; None when a field is not a scalar on both sides. A field
    upstream moved is read here where this repository's text still has it (`read_here_at`: {field upstream: field here})."""
    at = read_here_at or {}
    try:
        su, sh = scalar_spans(up), scalar_spans(here)
    except yaml.YAMLError:
        return None
    if any(k not in su or at.get(k, k) not in sh for k in fields):
        return None
    for k in sorted(fields, key=lambda k: su[k][0], reverse=True):
        a, b = su[k]
        h = sh[at.get(k, k)]
        up = up[:a] + here[h[0]:h[1]] + up[b:]
    return up


# Definition 0.34.0 wrote once, in `procedure.platform`, the fields where the acts are carried and asked about, which the lock,
# the signature and the so what had each named. A definition here or at the pin written before that is read in the new
# layout, so that this repository's own values (its repository, above all) are carried into the platform block.
PLATFORM_WAS_IN = {"acts_by_people": common.PLATFORM_FOR_ACTS, "so_what": common.PLATFORM_FOR_SO_WHAT}


def in_one_platform(spec: dict) -> tuple:
    """(the definition with the fields of each act and of the so what moved into `procedure.platform`, {field there: the field
    it was read from}, conflicts). Unchanged when it has a platform block already or names none of those fields; refused,
    field by field, where two of them name different values, since the platform block holds one."""
    proc = spec.get("procedure") if isinstance(spec, dict) else None
    if not isinstance(proc, dict) or "platform" in proc:
        return spec, {}, []
    found = {}
    for block, keys in PLATFORM_WAS_IN.items():
        holders = proc.get(block) if block == "acts_by_people" else {"so_what": proc.get(block)}
        for name, a in (holders or {}).items() if isinstance(holders, dict) else ():
            for k in keys if isinstance(a, dict) else ():
                if k in a:
                    path = ("procedure", block, name, k) if block == "acts_by_people" else ("procedure", block, k)
                    found.setdefault(k, []).append((path, a[k]))
    if not found:
        return spec, {}, []
    out = copy.deepcopy(spec)
    oproc, moved, conflicts = out["procedure"], {}, []
    for k, said in found.items():
        for path, _ in said:
            holder = oproc[path[1]][path[2]] if len(path) == 4 else oproc[path[1]]
            del holder[k]
        if len({json.dumps(v, sort_keys=True, default=str) for _, v in said}) > 1:
            conflicts.append({"file": "factory.yaml", "why": f"`procedure.platform.{k}` is written once from this version on, and this "
                              "definition names different values for it (" + "; ".join(f"`{field(x)}` {shown(v)}" for x, v in said)
                              + "): the platform block the acts and the so what share holds one. Make them the same here and update again"})
            continue
        oproc.setdefault("platform", {})[k] = said[0][1]
        moved[("procedure", "platform", k)] = said[0][0]
    return out, moved, conflicts


def merge_factory_yaml(here: bytes, base: bytes, up: bytes) -> tuple:
    """(merged text with upstream's version, fields kept from here, conflicts). Field by field; `version` is the tool's."""
    try:
        B, H, U = (yaml.safe_load(x.decode("utf-8")) or {} for x in (base, here, up))
    except (yaml.YAMLError, UnicodeDecodeError) as e:
        return None, [], [{"file": "factory.yaml", "why": f"it does not parse as YAML ({e})"}]
    moved_here = {}
    if isinstance((U.get("procedure") or {}).get("platform") if isinstance(U, dict) else None, dict):
        B, _, clash_base = in_one_platform(B)
        H, moved_here, clash_here = in_one_platform(H)
        if clash_base or clash_here:
            return None, [], clash_here + clash_base
    fb, fh, fu = flat(B), flat(H), flat(U)
    keys = set(fb) | set(fh) | set(fu)
    get = lambda d, k: d.get(k, ABSENT)  # noqa: E731
    mine = {k for k in keys if get(fh, k) != get(fb, k) and k[:1] != ("version",)}
    theirs = {k for k in keys if get(fu, k) != get(fb, k) and k[:1] != ("version",)}
    conflicts = [{"file": "factory.yaml", "field": field(k), "base": shown(get(fb, k)), "here": shown(get(fh, k)), "upstream": shown(get(fu, k)),
                  "why": "both sides changed this field, to different values"}
                 for k in sorted(mine & theirs) if get(fh, k) != get(fu, k)]
    kept = [{"field": field(k), "value": shown(get(fh, k))} for k in sorted(mine - theirs)]
    if conflicts:
        return None, kept, conflicts
    uv = str(U.get("version"))
    want = dict(fb)
    for k in mine:
        want[k] = get(fh, k)
    for k in theirs:
        want[k] = get(fu, k)
    want = {k: v for k, v in want.items() if v is not ABSENT and k[:1] != ("version",)}

    def says(text) -> bool:
        try:
            return text is not None and {k: v for k, v in flat(yaml.safe_load(text) or {}).items() if k[:1] != ("version",)} == want
        except yaml.YAMLError:
            return False
    # first, upstream's text with this repository's values put in, scalar by scalar; then git's line merge
    text = upstream_with_these(up.decode(), here.decode(), sorted(mine - theirs), moved_here)
    if says(text):
        return text, kept, []
    merged, clashes = merge_lines(set_version(here.decode(), uv).encode(), set_version(base.decode(), uv).encode(), up)
    if clashes:
        return None, kept, [{"file": "factory.yaml", "why": "the fields do not clash, but edits made here and upstream sit on lines next to each "
                                                           "other, and the text cannot be merged without choosing between them: "
                                                           + ", ".join(sorted({field(k) for k in mine})[:6])}]
    if not says(merged.decode()):
        return None, kept, [{"file": "factory.yaml", "why": "the merged text does not say what the merged fields say; merge it by hand"}]
    return merged.decode(), kept, []


def merge_tree(base: dict, here: dict, up: dict, yaml_file: str | None, mergeable: bool) -> dict:
    """Three trees of files, merged. {files, from_upstream, kept_here, merged, conflicts, fields_kept_here}."""
    out = {"files": {}, "from_upstream": [], "kept_here": [], "merged": [], "conflicts": [], "fields_kept_here": []}
    for rel in sorted(set(base) | set(here) | set(up)):
        b, h, u = base.get(rel), here.get(rel), up.get(rel)
        if h == u:
            got = h
        elif h == b:
            got = u
            out["from_upstream"].append(rel)
        elif u == b:
            got = h
            out["kept_here"].append(rel)
        elif rel == yaml_file and h and u and b:
            text, kept, clash = merge_factory_yaml(h[0], b[0], u[0])
            out["fields_kept_here"] += kept
            if clash:
                out["conflicts"] += clash
                continue
            got = (text.encode(), u[1])
            out["merged"].append(rel)
        elif mergeable and h and u and b:
            data, clashes = merge_lines(h[0], b[0], u[0])
            if clashes:
                out["conflicts"].append({"file": rel, "why": f"edited here and upstream, and the edits meet in {clashes} place(s)"})
                continue
            got = (data, u[1] if h[1] == b[1] else h[1])
            out["merged"].append(rel)
        else:
            out["conflicts"].append({"file": rel, "why": ("edited here and changed upstream: a tool is not edited here" if not mergeable else
                                                          "removed on one side and changed on the other")
                                     + f" (base {'present' if b else ABSENT}, here {'present' if h else ABSENT}, upstream {'present' if u else ABSENT})"})
            continue
        if got is not None:
            out["files"][rel] = got
    return out


def log_lines(data: bytes | None) -> list:
    return [ln for ln in (data or b"").decode().splitlines() if ln.strip()]


def plain(rec: dict) -> dict:
    return {"version": (rec.get("context") or {}).get("definition_version"), "change": rec.get("change"), "predicted": rec.get("predicted"),
            "observed": rec.get("observed"), "at": rec.get("at")}


def study_logs(repo: Path) -> list:
    """Every study log in the repository, wherever it is kept (A6-21): studies/NAME, a folder deeper (studies/group/NAME), or
    elsewhere. Git's own folder and hidden folders are not walked."""
    out = []
    for base, dirs, files in os.walk(repo):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in ("node_modules", "__pycache__"))
        if "study-log.jsonl" in files:
            out.append(Path(base) / "study-log.jsonl")
    return sorted(out)


def locked_studies(repo: Path) -> list:
    out = []
    for log in study_logs(Path(repo)):
        try:
            ev = sf.Study(log.parent).events()
        except Refused:
            continue
        lock = next((e for e in reversed(ev) if e["kind"] == "lock.recorded"), None)
        if lock and not any(e["kind"] == "study.closed" for e in ev):
            d = lock["data"].get("definition") or {}
            out.append({"study": log.parent.relative_to(repo).as_posix(), "version": d.get("version"), "definition_sha256": d.get("sha256")})
    return out


def next_local_version(upstream_version: str, lines: list) -> str:
    n = 0
    pat = re.compile(re.escape(upstream_version) + r"\+local\.(\d+)$")
    for ln in lines:
        with contextlib.suppress(ValueError, TypeError, AttributeError):
            m = pat.match(str((json.loads(ln).get("context") or {}).get("definition_version")))
            if m:
                n = max(n, int(m.group(1)))
    return f"{upstream_version}+local.{n + 1}"


def target(a, clone: Path, t: Path) -> tuple:
    """(the newer tree as a folder, its commit)."""
    to = a.to or "HEAD"
    p = Path(to)
    if p.is_dir() and (p / "factory" / "factory.yaml").is_file():
        dirty = run_git("status", "--porcelain", "--", "factory", "tools", cwd=p, check=False)
        if dirty.returncode != 0 or dirty.stdout.strip():
            raise Refused(f"{p} is not a clean git checkout of factory/ and tools/: an update names the commit it came from, so commit first")
        commit = commit_of(p, "HEAD")
        return tree_at(p, commit, t / "to"), commit
    commit = commit_of(clone, to)
    return tree_at(clone, commit, t / "to"), commit


def plan_update(a, t: Path) -> dict:
    repo, clone = Path(a.repo).resolve(), Path(a.source).resolve()
    pin = read_pin(repo)
    base_tree = tree_at(clone, commit_of(clone, pin["commit"]), t / "base")
    sums = checksums(base_tree)
    refused = []
    if sums["definition_sha256"] != pin["definition_sha256"] or sums["tools_sha256"] != pin["tools_sha256"]:
        refused.append(f"the definition or the tools at the pinned commit {pin['commit'][:12]} are not the trees the pin names by checksum: "
                       "the source is not the repository the pin came from, or the pin was edited")
    up_tree, up_commit = target(a, clone, t)
    to = {**checksums(up_tree), "commit": up_commit}
    frm = {"version": pin["version"], "commit": pin["commit"], "definition_sha256": pin["definition_sha256"], "tools_sha256": pin["tools_sha256"]}
    fb, fh, fu = files(base_tree / "factory"), files(repo / "factory"), files(up_tree / "factory")
    lb, lh, lu = (log_lines((x.get(LOG) or (b"", False))[0]) for x in (fb, fh, fu))
    for x in (fb, fh, fu):
        x.pop(LOG, None)
    # References and their vendored copies are this repository's own: an update never moves one (extensions.py bump does,
    # in a pull request of its own), and upstream's are listed, not taken.
    ext = cf.extensions_module()
    own = lambda rel: ext.is_reference_path(rel) or rel.startswith(ext.VENDOR + "/")  # noqa: E731
    refs_kept = sorted(r for r in fh if own(r) and r.endswith(".yaml") and not r.startswith(ext.VENDOR + "/"))
    refs_not_taken = sorted(r for r in fu if own(r) and not r.startswith(ext.VENDOR + "/") and fu.get(r) != fh.get(r))
    for x in (fb, fu):
        for r in [k for k in x if own(k)]:
            del x[r]
    for r in [k for k in fh if own(k)]:
        fb[r] = fu[r] = fh[r]
    fac = merge_tree(fb, fh, fu, "factory.yaml", True)
    fac["references_kept"], fac["upstream_references_not_taken"] = refs_kept, refs_not_taken
    tools = merge_tree(files(base_tree / "tools"), files(repo / "tools"), files(up_tree / "tools"), None, False)
    if lh[:len(lb)] != lb:
        refused.append("the change log here does not begin with the change log at the pinned commit: a change log is only added to")
    if lu[:len(lb)] != lb:
        refused.append("upstream's change log does not begin with the change log at the pinned commit: it was rewritten upstream")
    new_up = lu[len(lb):]
    records = []
    for ln in new_up:
        with contextlib.suppress(ValueError):
            records.append(plain(json.loads(ln)))
    locked = locked_studies(repo)
    carried = {str(c).strip("/") for c in a.carry_on_old_version or []}
    for s in locked:
        s["carried"] = s["study"] in carried
        if not s["carried"]:
            refused.append(f"{s['study']} is locked and not closed. A locked study is bound to its definition (version {s['version']}, "
                           f"sha256 {str(s['definition_sha256'])[:16]}): the lock binds the tree, its version and tools/, and an update would "
                           "block its opening. Close it first, or carry it on its old version (`--carry-on-old-version "
                           f"{s['study']}`), and open it from a checkout of the commit before the update")
    unknown = sorted(carried - {s["study"] for s in locked})
    if unknown:
        refused.append(f"--carry-on-old-version names {', '.join(unknown)}, which is not a locked study that is still open here")
    conflicts = fac["conflicts"] + tools["conflicts"]
    if conflicts:
        refused.append(f"{len(conflicts)} conflict(s): both sides changed the same " + ("field or lines" if fac["conflicts"] else "tool")
                       + ", and the update does not choose between them. To take upstream's, make this repository's the same as upstream's "
                       "on a branch and update again; to keep yours, take upstream's in the update and make your change again after it, "
                       "recorded with `sf.py log-change`")
    local = bool(fac["kept_here"] or fac["merged"] or tools["kept_here"])
    after = next_local_version(to["version"], lh + new_up) if local else to["version"]
    moved = pin["commit"] != up_commit
    return {"schema": SCHEMA, "repository": str(repo), "pin": pin, "from": frm, "to": to, "moved": moved,
            "update_needed": moved and (sums["definition_sha256"] != to["definition_sha256"] or sums["tools_sha256"] != to["tools_sha256"] or bool(new_up)),
            "factory": {k: fac[k] for k in ("from_upstream", "kept_here", "merged", "fields_kept_here", "conflicts", "references_kept",
                                            "upstream_references_not_taken")},
            "tools": {k: tools[k] for k in ("from_upstream", "kept_here", "conflicts")},
            "change_log": {"upstream_records": records}, "locked_studies": locked, "refused": refused, "version_after": after,
            "branch": None, "commit": None, "check": None, "body": None, "says": SAYS, "_merged": (fac["files"], tools["files"], lh, new_up, up_tree)}


def tool_env() -> dict:
    return {k: v for k, v in os.environ.items() if not (k.startswith("PYTHON") and k not in sf.KEPT_PYTHON)}


def run_check(repo: Path, *args) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(repo / "tools" / "check_factory.py"), *args], cwd=repo, capture_output=True, text=True,
                          env=tool_env(), stdin=subprocess.DEVNULL)


def update_top(p: dict, check: dict, a=None) -> list:
    """The layered top of the update's pull request (common.layered_summary). The recommendation is the agent's where an agent ran
    the update with --recommend and --why; run by the workflow, it is the update tool's reading of its own check."""
    frm, to = p["from"], p["to"]
    if getattr(a, "recommend", None):
        recommend, why, who = a.recommend, " ".join(str(a.why).split()), "agent"
    else:
        valid = check["result"] == "valid"
        recommend, who = ("merge" if valid else "change"), "update tool"
        why = ("The definition it writes is valid, and no locked study is changed under it." if valid else
               f"The definition it writes is {check['result']}: it is not ready to merge.")
    carried = [s for s in p["locked_studies"] if s["carried"]]
    asked, problem = sf.common.parse_asked(getattr(a, "asked", None))
    return sf.common.layered_summary(
        title=f"Update the factory from {frm['version']} to {to['version']}", recommend=recommend, why=why, who=who,
        deciding=f"Whether to bring this repository's factory from version {frm['version']} to {to['version']}: the rules every new study is locked to.",
        leads_to={"merge": "New studies run under the new version; a study locked before keeps its own" + (" (carried on the old one)." if carried else "."),
                  "change": "Nothing changes; the update is made again with what you ask kept.",
                  "close": "Nothing changes; next week the workflow offers the update again."},
        wrong="A bad update changes the rules of every later study until another update. Holding back a fix leaves its fault in place.",
        asked=asked if not problem else [],
        verdict=f"The validator on the definition this writes: {check['result']}.",
        tried=f"{len(p['change_log']['upstream_records'])} change-log record(s) between the two versions, each with its prediction.",
        depends_on=f"What this repository kept of its own: {len(p['factory']['kept_here'])} file(s), {len(p['factory']['fields_kept_here'])} field(s).",
        record=[("The pin", "factory-pin.yaml"), ("The change log", "factory/change-log.jsonl")])


def body_of(p: dict, summary: str, check: dict, a=None) -> str:
    frm, to = p["from"], p["to"]
    lines = update_top(p, check, a) + [
             f"This pull request brings the definition and the tools of the science factory from version {frm['version']} (commit "
             f"{frm['commit'][:12]}) to version {to['version']} (commit {to['commit'][:12]}) of {p['pin']['source']}, as version "
             f"{p['version_after']} here. Merging it changes the definition every new study is locked to; it is reviewed like any change to "
             "`factory/`. Nothing in it opens, locks or signs anything.", "",
             "## What this change does to the definition", "", "From `check_factory.py --summary` of the definition here against the one this "
             "pull request writes:", "", summary.strip() or "(no summary was written)", "",
             "## The change-log records between the two versions", ""]
    recs = p["change_log"]["upstream_records"]
    if not recs:
        lines.append("Upstream recorded no change between the two commits.")
    def said(x) -> str:
        x = " ".join(str(x or "").split())
        return x if x.endswith((".", "!", "?")) else x + "."
    for r in recs:
        lines.append(f"- **{r['version']}** ({r['at']}): {said(r['change'])} Predicted: {said(r['predicted'])} "
                     + (f"Observed: {said(r['observed'])}" if r.get("observed") else "Observed: not recorded."))
    lines += ["", "## What is kept from this repository", ""]
    kept = p["factory"]["fields_kept_here"]
    lines += [f"- `factory.yaml`: `{k['field']}` stays {k['value']}." for k in kept]
    lines += [f"- `factory/{f}`: edited here, unchanged upstream, kept." for f in p["factory"]["kept_here"]]
    lines += [f"- `factory/{f}`: edited on both sides, in lines that do not meet: merged." for f in p["factory"]["merged"] if f != "factory.yaml"]
    lines += [f"- `tools/{f}`: edited here, unchanged upstream, kept. TAKE NOTE: a tool is not meant to be edited here." for f in p["tools"]["kept_here"]]
    if not (kept or p["factory"]["kept_here"] or p["tools"]["kept_here"]):
        lines.append("Nothing: this repository had not edited its copy.")
    lines += ["", "## References", ""]
    lines += [f"- `factory/{r}` and its vendored copy are this repository's own and stay where they are: an update never moves a reference "
              "(`tools/extensions.py bump` does, in a pull request of its own)." for r in p["factory"].get("references_kept") or []]
    lines += [f"- `factory/{r}` is upstream's reference and is not taken; to use it, copy it here and run `tools/extensions.py fetch`."
              for r in p["factory"].get("upstream_references_not_taken") or []]
    if not (p["factory"].get("references_kept") or p["factory"].get("upstream_references_not_taken")):
        lines.append("Neither side takes anything by reference.")
    lines += ["", "## Tools", "", (f"{len(p['tools']['from_upstream'])} file(s) of `tools/` come from upstream: "
                                    + ", ".join(p["tools"]["from_upstream"][:12]) + ".") if p["tools"]["from_upstream"] else "No tool changes.",
              "", "## Studies", ""]
    carried = [s for s in p["locked_studies"] if s["carried"]]
    lines.append("No study here is locked and still open." if not carried else "")
    for s in carried:
        lines.append(f"- `{s['study']}` is locked to version {s['version']} (sha256 {str(s['definition_sha256'])[:16]}) and a person carried it on that "
                     f"version: its opening is made from a checkout of {p['pin_after']['carried_on_old_version'][-1]['commit_before_update'][:12]}, the "
                     "commit before this update. A locked study is bound to its definition.")
    lines += ["", "## The check", "", f"`check_factory.py` on the definition this pull request writes: **{check['result']}** (its last line: `{check['last_line']}`).", "",
              "After merging, record what the update did: `uv run tools/sf.py log-change --study studies/SETUP --by human:YOUR-ID --log "
              "factory/change-log.jsonl --problem \"the factory here is behind the science factory it was copied from\" --change \"...\" "
              "--rationale \"...\" --predicted \"...\" --observed \"what it did\"`.", ""]
    return "\n".join(x for x in lines if x is not None) + "\n"


def cmd_status(a) -> dict:
    with tempfile.TemporaryDirectory() as t:
        p = plan_update(a, Path(t))
    p.pop("_merged")
    return p


def cmd_update(a) -> dict:
    repo = Path(a.repo).resolve()
    if sf.PLATFORM_ACTOR.fullmatch(str(a.by or "")):
        pass
    else:
        sf.Study.check_actor(a.by)
        if str(a.by).startswith("agent:") and not a.model:
            raise Refused(sf.NO_MODEL)
    if getattr(a, "recommend", None) or str(a.by).startswith("agent:"):
        problem = sf.common.recommendation_problem(getattr(a, "recommend", None), getattr(a, "why", None))
        if problem:
            raise Refused(problem)
    if run_git("status", "--porcelain", cwd=repo).stdout.strip():
        raise Refused(f"{repo} has changes not committed: an update is made on a new branch from a clean work tree")
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        p = plan_update(a, t)
        merged, tools, lh, new_up, up_tree = p.pop("_merged")
        if not p["moved"]:
            p["refused"].append(f"the source has not moved: the pin is at {p['from']['commit'][:12]}, which is {p['to']['commit'][:12]}")
        if p["refused"]:
            return p
        before = run_git("rev-parse", "HEAD", cwd=repo).stdout.decode().strip()
        branch = a.branch or f"factory-update/{p['to']['version']}"
        if run_git("rev-parse", "--verify", "--quiet", f"refs/heads/{branch}", cwd=repo, check=False).returncode == 0:
            p["refused"].append(f"the branch {branch} exists: an update for this version is already on a branch")
            return p
        old = t / "old-factory"
        shutil.copytree(repo / "factory", old)
        run_git("switch", "-q", "-c", branch, cwd=repo)
        text = merged.get("factory.yaml")
        if text is None:
            raise Refused("the merged definition has no factory.yaml")
        merged["factory.yaml"] = (set_version(text[0].decode(), p["version_after"]).encode(), text[1])
        write_files(repo / "tools", tools)
        log_now = lh + new_up
        write_files(repo / "factory", {**merged, LOG: ("".join(x + "\n" for x in log_now).encode(), False)})
        spec = yaml.safe_load(merged["factory.yaml"][0].decode())
        rec = {"at": sf.now(), "by": a.by, "problem_class": "the factory here is behind the science factory it was copied from",
               "change": f"Update from upstream {p['from']['version']} ({p['from']['commit'][:12]}) to {p['to']['version']} ({p['to']['commit'][:12]}), "
                         f"as version {p['version_after']}: {len(p['factory']['from_upstream'])} definition file(s) from upstream, "
                         f"{len(p['factory']['kept_here'])} kept from here, {len(p['factory']['merged'])} merged, {len(tools)} tool file(s).",
               "rationale": "a copy of the factory that is never updated never receives a fix; tools/factory_update.py keeps this repository's own edits",
               "predicted": "check_factory.py says VALID on the merged definition, and no locked study's opening is blocked except one carried on its old version",
               "observed": None,
               "context": {"model": a.model, "definition_sha": cf.tree_checksum(repo / "factory")["sha256"], "definition_version": p["version_after"],
                           "acts_sha256": cf.acts_sha256(spec), "evidence_study": None, "log_fingerprint": None,
                           "update": {"from": p["from"], "to": {k: p["to"][k] for k in ("version", "commit", "definition_sha256", "tools_sha256")}}},
               "log_event": None}
        with (repo / "factory" / LOG).open("a") as f:
            f.write(json.dumps(rec, sort_keys=True) + "\n")
        pin = {k: v for k, v in p["pin"].items() if k != "carried_on_old_version"}
        pin.update(version=p["to"]["version"], commit=p["to"]["commit"], definition_sha256=p["to"]["definition_sha256"],
                   tools_sha256=p["to"]["tools_sha256"], pinned_at=sf.now(),
                   carried_on_old_version=list(p["pin"].get("carried_on_old_version") or [])
                   + [{"study": s["study"], "version": s["version"], "definition_sha256": s["definition_sha256"], "commit_before_update": before}
                      for s in p["locked_studies"] if s["carried"]])
        (repo / PIN).write_text(pin_text(pin))
        p["pin_after"] = pin
        checked = run_check(repo)
        last = (checked.stdout.strip().splitlines() or ["(nothing printed)"])[-1]
        p["check"] = {"result": {0: "valid", 1: "invalid", 2: "not validated"}.get(checked.returncode, f"exit {checked.returncode}"),
                      "exit": checked.returncode, "last_line": last.replace("check-factory: ", "")}
        summary = "\n".join(run_check(repo, "--summary", str(old), str(repo / "factory")).stdout.splitlines()[1:])
        body = body_of(p, summary, p["check"], a)
        run_git("add", "-A", "--", "factory", "tools", PIN, cwd=repo)
        run_git("commit", "-q", "-m", f"Update the factory from {p['from']['version']} to {p['to']['version']}, as {p['version_after']}",
                cwd=repo, identity=a.git_identity)
        p.update(branch=branch, commit=run_git("rev-parse", "HEAD", cwd=repo).stdout.decode().strip())
        out = Path(a.body_out) if a.body_out else None
        if out:
            out.write_text(body)
        p["body"] = body
    return p


def in_words(p: dict) -> str:
    if "pin" in p and "from" not in p:
        return p["says"] + "\n"
    lines = [f"factory update: {p['repository']}",
             f"  pinned: version {p['from']['version']} at {p['from']['commit'][:12]}; upstream: version {p['to']['version']} at {p['to']['commit'][:12]}"
             + ("" if p["moved"] else " (the source has not moved)")]
    f, t = p["factory"], p["tools"]
    lines.append(f"  definition: {len(f['from_upstream'])} file(s) from upstream, {len(f['kept_here'])} kept from here, {len(f['merged'])} merged; "
                 f"tools: {len(t['from_upstream'])} from upstream, {len(t['kept_here'])} kept from here")
    for k in f["fields_kept_here"]:
        lines.append(f"  kept from here: factory.yaml `{k['field']}` = {k['value']}")
    for c in f["conflicts"] + t["conflicts"]:
        lines.append(f"  CONFLICT: {c['file']}" + (f" `{c['field']}`: at the pin {c['base']}, here {c['here']}, upstream {c['upstream']}" if c.get("field") else "")
                     + f" ({c['why']})")
    for s in p["locked_studies"]:
        lines.append(f"  locked and not closed: {s['study']} (version {s['version']})" + (", carried on its old version" if s["carried"] else ""))
    lines.append(f"  {len(p['change_log']['upstream_records'])} upstream change-log record(s) between the two; the version here after the update: {p['version_after']}")
    for r in p["refused"]:
        lines.append(f"  REFUSED: {r}")
    if p.get("branch"):
        lines.append(f"  written on the branch {p['branch']} (commit {p['commit'][:12]}); check_factory: {p['check']['result']}")
    elif not p["refused"]:
        lines.append("  the update can be made" if p["update_needed"] else "  nothing to update")
    lines.append(f"  {SAYS}")
    return "\n".join(lines) + "\n"


def selftest(*args, **kwargs) -> int:
    """The tool tests itself: tools/selftests/factory_update.py, run from its source text in this tool's own globals."""
    return _selftests()["selftest"](*args, **kwargs)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    sub = ap.add_subparsers(dest="cmd", required=True)
    repo = (["--repo"], {"required": True, "help": "the study repository (a git work tree with factory/, tools/ and the pin)"})
    source = (["--source"], {"required": True, "help": "a git clone of the science factory"})
    to = (["--to"], {"default": None, "help": "a commit, branch or tag of the source, or a clean checkout's path (default HEAD of the source)"})
    js = (["--json"], {"action": "store_true", "help": "print the JSON this docstring documents"})

    def add(name, *opts):
        p = sub.add_parser(name, allow_abbrev=False)
        for names, kw in opts:
            p.add_argument(*names, **kw)
        return p
    add("pin", repo, source, (["--at"], {"default": None, "help": "the commit factory/ and tools/ were copied from (default HEAD)"}), js)
    add("status", repo, source, to, (["--carry-on-old-version"], {"action": "append", "default": None, "dest": "carry_on_old_version"}), js)
    add("update", repo, source, to, js, (["--by"], {"required": True, "help": "human:<id>, agent:<id> (with --model), or platform:<host>"}),
        (["--model"], {"default": None}), (["--branch"], {"default": None}),
        (["--carry-on-old-version"], {"action": "append", "default": None, "dest": "carry_on_old_version",
                                      "help": "studies/NAME: a locked study a person keeps on its old definition; repeatable"}),
        (["--body-out"], {"default": None, "help": "where the pull request's description is written"}),
        (["--git-identity"], {"default": None, "help": "NAME <EMAIL> for the commit, when git has none"}),
        (["--recommend"], {"default": None, "help": "an agent's recommendation (merge, change or close); without it the body gives the tool's reading of its check"}),
        (["--why"], {"default": None, "help": "with --recommend: why, in a sentence or two"}),
        (["--asked"], {"action": "append", "default": None, "metavar": "QUESTION=ANSWER"}))
    sub.add_parser("selftest", allow_abbrev=False)
    a = ap.parse_args()
    try:
        sf.refuse_dirty_environment()
        sf.refuse_inside_a_look()
        if a.cmd == "selftest":
            return selftest()
        got = {"pin": cmd_pin, "status": cmd_status, "update": cmd_update}[a.cmd](a)
    except Refused as r:
        print(f"REFUSED: {r}", file=sys.stderr)
        return 2
    print(json.dumps(got, indent=1) if a.json else in_words(got), end="" if not a.json else "\n")
    return 2 if got.get("refused") else 0


if __name__ == "__main__":
    sys.exit(main())
