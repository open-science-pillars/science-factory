"""What the tools of this package share, held once: checksums, the time in UTC, YAML read with a key given twice refused,
the records kept one JSON mapping to a line, the code of a tree by checksum, the words of a refusal inside a look, the acts
by people read with the platform they share, and git run under an environment policy that every call names.

Not a command. A tool loads it from its source text by its path, as it loads any neighbour (`neighbour("common")`, held in
tools/_start.py), and the lock binds it with every other file of tools/. It imports only the standard library at its top;
YAML is imported where it is read, so a tool that declares no YAML package can load this file.
"""
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path


# ---------------------------------------------------------------- checksums and time
def now() -> str:
    """The time now in UTC, to the second, as the logs write it."""
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha_text(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def sha_file(p) -> str | None:
    """The sha256 of a file's bytes, read in blocks, or None when there is no file there (a link to a file counts)."""
    p = Path(p)
    if not p.is_file():
        return None
    h = hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def sha_plain_file(p) -> str | None:
    """The sha256 of a plain file, or None when there is none: a link, even to a file, is not one."""
    p = Path(p)
    return sha_file(p) if p.is_file() and not p.is_symlink() else None


# ---------------------------------------------------------------- YAML with a key given twice refused
def loader_refusing_repeats(repeated, unhashable=None, deep: bool = False):
    """A YAML loader (safe) that refuses a mapping giving one key twice, which YAML itself would keep the last of and say
    nothing. `repeated(key, line)` and, when given, `unhashable(line)` make the exception raised; without `unhashable`, a key
    that is no word or number raises as Python does. `deep` is how keys and values are built, as the caller always had it."""
    import yaml

    class _Once(yaml.SafeLoader):
        pass

    def _mapping(loader, node, _deep=False):
        seen = set()
        for key_node, _ in node.value:
            key = loader.construct_object(key_node, deep=deep)
            try:
                again = key in seen
                seen.add(key)
            except TypeError:
                if unhashable is None:
                    raise
                raise unhashable(key_node.start_mark.line + 1)
            if again:
                raise repeated(key, key_node.start_mark.line + 1)
        return yaml.SafeLoader.construct_mapping(loader, node, deep)

    _Once.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)
    return _Once


_ONCE = []


def load_yaml(text: str):
    """YAML with a key given twice refused as a YAML error, as the validator reads every file of the definition."""
    import yaml
    if not _ONCE:
        _ONCE.append(loader_refusing_repeats(lambda key, _line: yaml.YAMLError(f"the key `{key}` is given twice")))
    return yaml.load(text, Loader=_ONCE[0])


# ---------------------------------------------------------------- records, one JSON mapping to a line
def json_lines(path, keep_unreadable: bool = True) -> list:
    """The mappings of a record kept one JSON mapping to a line, in order; nothing when there is no file. A blank line is
    passed over; a line that is not a mapping is kept as {"unreadable": its first 200 characters}, or left out when
    `keep_unreadable` is false."""
    out, path = [], Path(path)
    if not path.is_file():
        return out
    for ln in path.read_text().splitlines():
        if not ln.strip():
            continue
        try:
            e = json.loads(ln)
        except ValueError:
            e = None
        if isinstance(e, dict):
            out.append(e)
        elif keep_unreadable:
            out.append({"unreadable": ln[:200]})
    return out


# ---------------------------------------------------------------- code, by checksum
def code_of(tree) -> dict:
    """Every file of a tree that a tool could run or load (a .py file, a shell script, bytecode, anything executable), by
    path, with its checksum; a link counts, as a link."""
    out, tree = {}, Path(tree)
    if not tree.is_dir():
        return out
    for f in sorted(tree.rglob("*")):
        rel = f.relative_to(tree).as_posix()
        if f.is_symlink():
            out[rel] = "a link"
        elif f.is_file() and (f.suffix in (".py", ".sh", ".pyc", ".pyo") or "__pycache__" in f.parts or os.access(f, os.X_OK)):
            out[rel] = sha_bytes(f.read_bytes())
    return out


def code_differing(mine, theirs) -> list:
    """The paths, sorted, whose code (as `code_of` reads it) differs between two trees, or is in one of them only."""
    a, b = code_of(mine), code_of(theirs)
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))


# ---------------------------------------------------------------- the acts by people, with the platform they share
# The fields of `procedure.platform` in factory.yaml: where the acts are carried and asked about, written once. An act that
# is a pull request reads all five, the so what as a pull request included; the so what, when it is a comment, reads the
# harness and the repository.
PLATFORM_FOR_ACTS = ("harness", "repository", "protected_branch", "merge_methods", "approvals")
PLATFORM_FOR_SO_WHAT = ("harness", "repository")


def _procedure(spec) -> dict:
    proc = spec.get("procedure") if isinstance(spec, dict) else None
    return proc if isinstance(proc, dict) else {}


def _platform(spec, keys) -> dict:
    plat = _procedure(spec).get("platform")
    return {k: plat[k] for k in keys if k in plat} if isinstance(plat, dict) else {}


def acts_declared(spec) -> dict:
    """The acts by people (`procedure.acts_by_people`) as every tool reads them: an act that is a pull request with the
    fields of `procedure.platform` in it, an act that is practice as it is written; {} where the definition has none. The
    platform's fields come last, so where the platform names a field no act can name another value (the validator refuses
    an act that names one at all)."""
    acts = _procedure(spec).get("acts_by_people")
    if not isinstance(acts, dict):
        return {}
    shared = _platform(spec, PLATFORM_FOR_ACTS)
    return {name: ({**a, **shared} if isinstance(a, dict) and a.get("route") == "pull-request" else a) for name, a in acts.items()}


def so_what_declared(spec) -> dict:
    """The so what (`procedure.so_what`) as every tool reads it: as a pull request, with all five fields of the platform in
    it, as the lock reads them; as a comment (its route, or its `fallback`), with the platform's harness and repository;
    {} where the definition has none."""
    so = _procedure(spec).get("so_what")
    if not isinstance(so, dict):
        return {}
    if so.get("route") == "pull-request":
        return {**so, **_platform(spec, PLATFORM_FOR_ACTS)}
    return {**so, **_platform(spec, PLATFORM_FOR_SO_WHAT)} if so.get("route") == "comment" else so


def agent_route(folder: str, title: str, branch: str, evidence: str, protected_branch: str | None = None) -> list:
    """The exact commands that carry a request an agent wrote by the agent's route (factory/harnesses/github/
    agent-requests.workflow.yml): the request committed on a branch agent/..., pushed, and the pull request opened by the
    repository's GitHub App, so that its bot is the author and a person's approval counts. `folder` and `evidence` are paths
    from the top of the repository; the commit's `Request-Body:` line names the evidence summary the pull request shows."""
    return ["The agent's route: push the request to a branch agent/...; the repository's GitHub App opens the pull request as its "
            "author (agent-requests.workflow.yml), and a person approves and merges it" + (f" into `{protected_branch}`" if protected_branch else "") + ":",
            f"  git switch -c {branch}",
            f"  git add -- {folder}",
            f"  git commit -m \"{title}\" -m \"Request-Body: {evidence}\"",
            f"  git push -u origin {branch}",
            "The commits are pushed through whatever account this session uses; the pull request is the App's. Without the App, open "
            "the pull request by hand, and have somebody other than its author approve it."]


# ---------------------------------------------------------------- inside a look
def inside_a_look(fence, then: str = "", start: str = "this command was", why: bool = True) -> str | None:
    """The refusal of a tool started by a script the tools ran (a look, or a step of a plan), in words, or None. The reading
    is the fence's own (`fence.started_under`); the words are the caller's: what comes before and after, and whether the sign
    found is shown."""
    found = fence.started_under()
    if not found:
        return None
    return f"{start} started from inside a look or a step of a plan" + (f" ({found})" if why else "") + then


# ---------------------------------------------------------------- git, under a named policy
# What git is handed of the caller's environment is chosen at every call, by name; there is no default.
#   inherited        the caller's environment as it stands: for a git that reads a repository given to it by path
#   names            only the names listed at the call (`names`), where they are set, and what the call sets (`set_env`)
#   no-git-variables everything but a GIT_ variable and a PYTHON variable the caller does not keep (`keep_python`)
#   no-credentials   the stricter policy of extensions.py fetch (docs/WHAT-IS-ENFORCED.md, row 1.42): no token, no helper
#                    that asks for one, no prompt, no GIT_ variable but the certificate's, and the options below
NO_CREDENTIALS_DROPPED = ("GH_TOKEN", "GITHUB_TOKEN", "SF_PLATFORM_TOKEN", "GIT_ASKPASS", "SSH_ASKPASS")
NO_CREDENTIALS_OPTIONS = ["-c", "credential.helper=", "-c", "core.askPass=", "-c", "protocol.allow=never", "-c", "protocol.https.allow=always",
                          "-c", "protocol.file.allow=always", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"]
GIT_POLICIES = ("inherited", "names", "no-git-variables", "no-credentials")
# Under every policy, git reads a repository's own objects and its own history, and nothing that stands in for them (A7-09,
# A7-01): a replace object (refs/replace/*) answers a blob's or a commit's name with other bytes, a graft (info/grafts, or
# the file GIT_GRAFT_FILE names) gives a commit other parents, and an alternate object store (objects/info/alternates,
# GIT_ALTERNATE_OBJECT_DIRECTORIES) brings objects from elsewhere. None of them is part of the work tree, bound by a
# checksum or pushed. So replace objects are off at every call (the option and the variable), the graft file is one that
# cannot exist, and the variables that name another store, another graft file or another place for replace refs are never
# passed. What git cannot be told to ignore (an alternates file, a shallow clone) the tools refuse where they verify, lock,
# open, sign or check a vendored copy: `history_indirection` says what is there and what to remove.
NO_GRAFTS = "/dev/null/sf-no-grafts" if os.name == "posix" else os.devnull
GIT_INDIRECTION_SET = {"GIT_NO_REPLACE_OBJECTS": "1", "GIT_GRAFT_FILE": NO_GRAFTS}
GIT_INDIRECTION_DROPPED = ("GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_REPLACE_REF_BASE", "GIT_GRAFT_FILE", "GIT_NO_REPLACE_OBJECTS")
GIT_INDIRECTION_OPTIONS = ["--no-replace-objects", "-c", "advice.graftFileDeprecated=false"]


def _no_indirection(env: dict) -> dict:
    return {k: v for k, v in env.items() if k not in GIT_INDIRECTION_DROPPED} | GIT_INDIRECTION_SET


def git_environment(policy: str, names=(), keep_python=(), set_env: dict | None = None) -> tuple:
    """(the environment, the options before the command) that a policy gives git. Every policy turns off replace objects
    and grafts and passes no variable that borrows another object store or names another graft file or place for replace refs
    (GIT_INDIRECTION_SET, GIT_INDIRECTION_DROPPED)."""
    if policy == "inherited" and not set_env:
        return _no_indirection(dict(os.environ)), list(GIT_INDIRECTION_OPTIONS)
    if policy == "names":
        env = {k: os.environ[k] for k in names if k in os.environ}
        return _no_indirection(env | dict(set_env or {})), list(GIT_INDIRECTION_OPTIONS)
    if policy == "no-git-variables" and not set_env:
        return _no_indirection({k: v for k, v in os.environ.items() if not k.startswith("GIT_") and not (k.startswith("PYTHON") and k not in keep_python)}), \
            list(GIT_INDIRECTION_OPTIONS)
    if policy == "no-credentials" and not set_env:
        env = {k: v for k, v in os.environ.items() if k not in NO_CREDENTIALS_DROPPED and not (k.startswith("GIT_") and k != "GIT_SSL_CAINFO")}
        env["GIT_TERMINAL_PROMPT"] = "0"
        return _no_indirection(env), [*GIT_INDIRECTION_OPTIONS, *NO_CREDENTIALS_OPTIONS]
    raise ValueError(f"git: no policy {policy!r} (one of {', '.join(GIT_POLICIES)}; only `names` takes set_env)")


def git(*args, policy: str, names=(), keep_python=(), set_env: dict | None = None, **run) -> subprocess.CompletedProcess:
    """git with `args`, its output captured, under the named policy; `run` is passed to subprocess.run (cwd, text, input,
    stdin, timeout). An OSError (no git) is the caller's to handle. Every call reads the repository's own objects: no
    replace object, no graft (see GIT_INDIRECTION_SET)."""
    env, options = git_environment(policy, names, keep_python, set_env)
    return subprocess.run(["git", *options, *args], capture_output=True, env=env, **run)


def blob_id(data: bytes, object_format: str = "sha1") -> str:
    """git's name for a blob holding these bytes (`git hash-object`), worked out here from the bytes themselves: a name
    compared with the platform's is the name of what the tool read, whatever stands between git and its objects."""
    h = hashlib.new("sha256" if object_format == "sha256" else "sha1")
    h.update(b"blob %d\0" % len(data))
    h.update(data)
    return h.hexdigest()


def history_indirection(repo, policy: str = "names", names=("PATH", "HOME", "LANG", "LC_ALL"), shallow: bool = True) -> list:
    """What, in the clone that holds `repo` (or in this process's environment), would make what git reads here differ from
    the repository's own objects and history, each in words that say what to remove; empty when there is none. Read: replace
    refs (refs/replace/*), a graft file (info/grafts), an alternates file (objects/info/alternates, http-alternates), a
    shallow clone (unless `shallow` is false: a commit's own tree is whole in a shallow clone, its history is not), and the
    variables GIT_ALTERNATE_OBJECT_DIRECTORIES, GIT_GRAFT_FILE and GIT_REPLACE_REF_BASE. The tools
    turn the first two off at every call (`git`) and refuse all of them where an act or a vendored copy is checked, so
    that the refusal is plain and nothing rests on the switch alone."""
    out = [f"the variable {k} is set ({str(os.environ[k])[:120]}): it points git at other objects or another history; unset it"
           for k in ("GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_GRAFT_FILE", "GIT_REPLACE_REF_BASE") if os.environ.get(k)]
    try:
        replaced = git("for-each-ref", "--format=%(refname)", "refs/replace/", policy=policy, names=names, cwd=str(repo), text=True,
                       stdin=subprocess.DEVNULL)
        where = git("rev-parse", "--path-format=absolute", "--git-common-dir", "--git-path", "objects", "--is-shallow-repository",
                    policy=policy, names=names, cwd=str(repo), text=True, stdin=subprocess.DEVNULL)
    except OSError:
        return out
    refs = replaced.stdout.split() if replaced.returncode == 0 else []
    if refs:
        out.append(f"this clone has {len(refs)} replace ref(s) ({', '.join(r.removeprefix('refs/replace/')[:12] for r in refs[:4])}"
                   f"{', ...' if len(refs) > 4 else ''}): a replace object answers an object's name with other bytes. Remove them with "
                   "`git replace -d <name>` for each (`git replace -l` lists them)")
    if where.returncode == 0:
        lines = where.stdout.splitlines()
        if len(lines) >= 3:
            common_dir, objects, is_shallow = lines[:3]
            grafts = os.path.join(common_dir, "info", "grafts")
            alternates, http_alternates = (os.path.join(objects, "info", n) for n in ("alternates", "http-alternates"))
            if os.path.exists(grafts):
                out.append(f"this clone has a graft file ({grafts}): it gives commits other parents than their own. Remove that file")
            for f in (alternates, http_alternates):
                if os.path.exists(f):
                    out.append(f"this clone borrows objects from another store ({f}): what it names is not this repository's own. Run "
                               "`git repack -a -d`, then remove that file")
            if shallow and is_shallow.strip() == "true":
                out.append("this clone is shallow: its oldest commits are shown without their parents. Fetch the whole history "
                           "(`git fetch --unshallow`), which removes the file shallow")
    return out


if __name__ == "__main__":
    print("common.py is used by the tools of this package; it has no commands of its own", file=sys.stderr)
    sys.exit(2)
