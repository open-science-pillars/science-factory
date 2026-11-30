"""What the tools of this package share, held once: checksums, the time in UTC, YAML read with a key given twice refused,
the records kept one JSON mapping to a line, the code of a tree by checksum, the words of a refusal inside a look, the acts
by people read with the platform they share, and git run under an environment policy that every call names.

Not a command. A tool loads it from its source text by its path, as it loads any neighbour (`neighbour("common")`, held in
tools/_start.py), and the lock binds it with every other file of tools/. It imports only the standard library at its top;
YAML is imported where it is read, so a tool that declares no YAML package can load this file.
"""
import contextlib
import datetime as dt
import hashlib
import json
import os
import re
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
# is a pull request reads all five, the so what and the knowledge acceptance as pull requests included. A copy made before
# definition 0.41.0 could carry the so what as a comment, which read the harness and the repository (factory_update.py reads it).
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


def _steer(block) -> dict:
    return block if isinstance(block, dict) else {}


def so_what_declared(spec) -> dict:
    """The so what (`procedure.so_what`) as every tool reads it: as a pull request, with all five fields of the platform in
    it, as the lock reads them; told to the agent or typed, as it is written; {} where the definition has none."""
    so = _steer(_procedure(spec).get("so_what"))
    return {**so, **_platform(spec, PLATFORM_FOR_ACTS)} if so.get("route") == "pull-request" else so


def acceptance_declared(spec) -> dict:
    """The steward's acceptance of drafts into the wiki (`procedure.knowledge_acceptance`) as every tool reads it, read as the
    so what is. A definition before 0.41.0 has no such block, and its acceptance is a pull request carried as the signature is."""
    block = _procedure(spec).get("knowledge_acceptance")
    if not isinstance(block, dict):
        sig = acts_declared(spec).get("signature")
        return dict(sig) if isinstance(sig, dict) else {}
    return {**block, **_platform(spec, PLATFORM_FOR_ACTS)} if block.get("route") == "pull-request" else dict(block)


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


# ---------------------------------------------------------------- the layered summary at the top of every request
# Every pull request a person approves (a lock, a signature, a so what, a void, a knowledge acceptance, the factory update)
# begins the same way, written by `layered_summary` and nothing else: four short parts a person reads in thirty seconds, first
# thing, wherever it is read, then what they told the agent, a five-minute version, then the full record as links. The agent's recommendation is an
# input it gives (`--recommend`, `--why`); the request is refused without one, and it is labelled as the agent's view.
RECOMMENDATIONS = {"merge": "approve and merge", "change": "ask for changes", "close": "close without merging"}
LOCAL_RECOMMENDATIONS = {"merge": "make the act in your own terminal", "change": "ask for changes", "close": "leave it undone"}  # local mode
LAYERS = ("What you are deciding", "What the agent recommends, and why", "What each answer leads to", "What being wrong would cost")
TOLD, FIVE, RECORD, DETAILS = "What you told the agent", "The five-minute version", "The full record", "The details"
THIRTY_SECOND_WORDS = 150   # the most the thirty-second part may hold, every word counted
WHY_WORDS = 30              # the most words the agent's reason may take there
PARAGRAPH_WORDS = 60        # the most words one paragraph of it may take: about what is read at a glance
FEW_LINES_WORDS = 80        # each part of the five-minute version, before it points to the details


def recommendation_problem(recommend, why, words: int = WHY_WORDS) -> str | None:
    """Why the agent's recommendation cannot stand at the top of a request, or None."""
    if recommend not in RECOMMENDATIONS:
        return ("a request carries the agent's recommendation: `--recommend` " + ", ".join(RECOMMENDATIONS) + " (" +
                "; ".join(f"{k}: {v}" for k, v in RECOMMENDATIONS.items()) + "), and `--why`, in a sentence or two the person reads at a "
                "glance. It is shown as the agent's view, never as the decision")
    said = " ".join(str(why or "").split())
    if len(said.split()) < 3:
        return "`--why` says why the agent recommends that, in a sentence or two (three words or more)"
    if len(said.split()) > words:
        return (f"`--why` takes {len(said.split())} words, and the top of a request is read in thirty seconds: say it in {words} "
                "or fewer; the full reasoning belongs in the record below it")
    return None


def parse_asked(pairs) -> tuple:
    """([(question, answer)], problem or None) from `--asked "question=answer"`, as many as were given: what the agent asked the
    person early, in conversation, and what they said, recorded in the request instead of a TBD."""
    out = []
    for p in pairs or []:
        q, sep, ans = str(p).partition("=")
        q, ans = " ".join(q.split()), " ".join(ans.split())
        if not sep or not q or not ans:
            return [], f"`--asked` is QUESTION=ANSWER, the question the agent asked and the person's answer in their words; `{str(p)[:60]}` is not"
        out.append((q, ans))
    return out, None


def _clip(text: str, words: int) -> str:
    w = " ".join(str(text or "").split()).split(" ")
    return " ".join(w) if len(w) <= words else " ".join(w[:words]) + " (the rest is in the details below)."


def layered_summary(*, title: str, deciding: str, recommend: str, why: str, leads_to: dict, wrong: str, asked=(), figures=(),
                    verdict: str = "", tried: str = "", depends_on: str = "", record=(), who: str = "agent", up: str = "", local: bool = False) -> list:
    """The top of a request's EVIDENCE.md and of its pull request's body, as Markdown lines. `leads_to` maps each of
    RECOMMENDATIONS to what that answer leads to; `figures` are {file, caption} (paths from the request's folder, `up` before
    them); `record` is [(label, link)]. `who` names whose recommendation it is (the agent, or a tool's reading when no agent
    wrote the request), and it is said to be that one's view and not the decision."""
    view = "the agent's view, not the decision" if who == "agent" else f"the {who}'s reading, not a person's decision"
    words = LOCAL_RECOMMENDATIONS if local else RECOMMENDATIONS  # local mode: the act is one command the person runs outside the agent's sandbox
    out = [f"# {title}", "", f"## {LAYERS[0]}", "", " ".join(str(deciding).split()), "",
           f"## {LAYERS[1]}" if who == "agent" else f"## What the {who} recommends, and why", "",
           f"**{words[recommend][0].upper() + words[recommend][1:]}** ({view}). {' '.join(str(why).split())}", "",
           f"## {LAYERS[2]}", ""]
    out += [f"- **{words[k][0].upper() + words[k][1:]}:** {' '.join(str(leads_to[k]).split())}" for k in RECOMMENDATIONS]
    out += ["", f"## {LAYERS[3]}", "", " ".join(str(wrong).split()), ""]
    out += [f"## {TOLD}", ""]
    out += [f"- *{q}* {a}" for q, a in asked] or ["The agent recorded no question asked of you for this request."]
    out += ["", f"## {FIVE}", "", "**The figures that carry the claim.**", ""]
    figs = list(figures)
    for f in figs[:3]:
        out += ([f"[Open: {f['caption']}]({up}{f['file']})"] if str(f["file"]).endswith(".html") else [f"![{f['caption']}]({up}{f['file']})"])
        out += ["", f"*{' '.join(str(f['caption']).split())}*", ""]
    if not figs:
        out += ["None was drawn for this request.", ""]
    elif len(figs) > 3:
        out += [f"{len(figs) - 3} more figure(s) in the details below.", ""]
    for label, text in (("What the reviewer said", verdict), ("What was tried", tried), ("What it depends on", depends_on)):
        out += [f"**{label}.** " + (_clip(text, FEW_LINES_WORDS) if str(text or "").strip() else "Not known for this request."), ""]
    out += [f"## {RECORD}", ""]
    out += [f"- [{label}]({link})" for label, link in record] + [f"- [{DETAILS}, below](#the-details)", "", "---", "", f"# {DETAILS}", ""]
    return out


def thirty_seconds(text: str) -> str:
    """The thirty-second part of a request's top: from its first part to the one that records what the person told the agent."""
    start, end = text.find(f"## {LAYERS[0]}"), text.find(f"## {TOLD}")
    return text[start:end].strip() if start >= 0 and end > start else ""


def five_minutes(text: str) -> str:
    """Everything above the details: the thirty-second part, what the person told the agent, the five-minute version, the record."""
    start, end = text.find(f"## {LAYERS[0]}"), text.find(f"\n# {DETAILS}")
    return text[start:end].strip() if start >= 0 and end > start else ""


def top_problems(text: str) -> list:
    """Why the thirty-second part of `text` would not read in thirty seconds, first thing, wherever it is read (a page, a pull
    request, a chat); empty when it does."""
    part = thirty_seconds(text)
    if not part:
        return ["it has no thirty-second part (" + ", ".join(LAYERS) + ")"]
    _re = re
    words = len(_re.sub(r"[#*`|\-]", " ", part).split())
    out = [f"it takes {words} words, more than {THIRTY_SECOND_WORDS}"] if words > THIRTY_SECOND_WORDS else []
    if any(ln.lstrip().startswith("|") for ln in part.splitlines()):
        out.append("it holds a table, which belongs in the five-minute version")
    if "```" in part or "`" in part:
        out.append("it holds code, which belongs in the record")
    if _re.search(r"\b[0-9a-f]{12,}\b", part):
        out.append("it holds a checksum, which belongs in the record")
    if _re.search(r"(^|\s)/[A-Za-z]", part):
        out.append("it holds a path of a machine")
    long = [p for p in _re.split(r"\n\s*\n|\n(?=- )", part) if len(p.split()) > PARAGRAPH_WORDS]
    if long:
        out.append(f"a paragraph takes {len(long[0].split())} words, more than is read at a glance ({PARAGRAPH_WORDS})")
    return out


# ---------------------------------------------------------------- who reads it: one scientist, or a group
AUDIENCES = ("one-scientist", "group")


def audience(root, spec) -> str:
    """`one-scientist` or `group`: what factory.yaml says (`home.audience`), or else one-scientist when the repository's CODEOWNERS
    names one person and no team, or, with no CODEOWNERS, when a hub.yaml beside it names one person in all. The scientist-facing
    words follow it (`plain_standing`); the record, a group's views and public findings keep every standing in full."""
    said = ((spec or {}).get("home") or {}).get("audience") if isinstance(spec, dict) else None
    if said in AUDIENCES:
        return said
    root, people = Path(root or "."), set()
    for rel in (".github/CODEOWNERS", "CODEOWNERS", "docs/CODEOWNERS"):
        f = root / rel
        if f.is_file():
            with contextlib.suppress(OSError, UnicodeDecodeError):
                for ln in f.read_text(encoding="utf-8").splitlines():
                    people |= {w[1:].casefold() for w in ln.split("#", 1)[0].split()[1:] if w.startswith("@")}
            return "one-scientist" if len(people) == 1 and not any("/" in p for p in people) else "group"
    hub = root / "hub.yaml"
    if hub.is_file():
        import yaml  # where it is read, as the file's head says
        with contextlib.suppress(OSError, ValueError, yaml.YAMLError, AttributeError, TypeError):
            h = yaml.safe_load(hub.read_text(encoding="utf-8")) or {}
            people = {str(p).casefold() for p in h.get("stewards") or []}
            people |= {str(p).casefold() for m in h.get("members") or [] if isinstance(m, dict) for p in m.get("people") or []}
    return "one-scientist" if len(people) == 1 else "group"


def plain_standing(what: str, standing: str | None, one: bool, approved_by=()) -> str:
    """An act's standing in the scientist's words. For one scientist a verified act is "approved by you" and a steer "you told the
    agent", with no standing named; what does not check out (a merge GitHub has not confirmed, a practice act) is said in full for
    everyone. For a group, every standing is said in the tool's words."""
    if standing is None:
        return f"{what}: not made yet"
    if standing == "verified":
        return f"{what}: approved by you" if one else f"{what}: verified, approved by " + (", ".join(approved_by) or "the accounts GitHub names")
    if str(standing).startswith("confirmed on this machine"):
        rest = str(standing)[len("confirmed on this machine"):].lstrip("; ")
        return (f"{what}: approved by you, on this machine (local)" if one else f"{what}: confirmed on this machine (local)") + (f"; {rest}" if rest else "")
    if standing == "told the agent":
        return f"{what}: you told the agent" if one else f"{what}: told the agent (the person's word, recorded by the agent; checked by nothing)"
    if standing == "practice":
        return f"{what}: typed for practice, approved by nobody (standing: practice)"
    return f"{what}: does not check out yet, standing `{standing}`: GitHub has not confirmed who approved it"


def approved_phrase(one: bool) -> str:
    """How the thirty seconds say what makes an approval count: nothing about standings for one scientist."""
    return "approved by you" if one else "once GitHub confirms who approved"


if __name__ == "__main__":
    print("common.py is used by the tools of this package; it has no commands of its own", file=sys.stderr)
    sys.exit(2)
