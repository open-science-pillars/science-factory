"""What the tools of this package share, held once: checksums, the time in UTC, YAML read with a key given twice refused,
the records kept one JSON mapping to a line, the code of a tree by checksum, the words of a refusal inside an analysis, the acts
by people read with the platform they share, and git run under an environment policy that every call names.

Not a command. A tool loads it from its source text by its path, as it loads any neighbour (`neighbour("common")`, held in
tools/_start.py), and the registration binds it with every other file of tools/. It imports only the standard library at its top;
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
    """YAML with a key given twice refused as a YAML error, as the validator reads every file of the factory."""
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


# ---------------------------------------------------------------- the acts by people, with the platform they share
# The fields of `procedure.platform` in factory.yaml: where the acts are carried and asked about, written once. An act that
# is a pull request reads all five, the decision and the knowledge acceptance as pull requests included. A copy made before
# factory version 0.41.0 could carry the decision as a comment, which read the harness and the repository (factory_update.py reads it).
PLATFORM_FOR_ACTS = ("harness", "repository", "protected_branch", "merge_methods", "approvals")
PLATFORM_FOR_DECISION = ("harness", "repository")


def _procedure(spec) -> dict:
    proc = spec.get("procedure") if isinstance(spec, dict) else None
    return proc if isinstance(proc, dict) else {}


def _platform(spec, keys) -> dict:
    plat = _procedure(spec).get("platform")
    return {k: plat[k] for k in keys if k in plat} if isinstance(plat, dict) else {}


def acts_declared(spec) -> dict:
    """The acts by people (`procedure.acts_by_people`) as every tool reads them: an act that is a pull request with the
    fields of `procedure.platform` in it, an act that is practice as it is written; {} where the factory has none. The
    platform's fields come last, so where the platform names a field no act can name another value (the validator refuses
    an act that names one at all)."""
    acts = _procedure(spec).get("acts_by_people")
    if not isinstance(acts, dict):
        return {}
    shared = _platform(spec, PLATFORM_FOR_ACTS)
    return {ACT_OF_STAGE.get(name, name): ({**a, **shared} if isinstance(a, dict) and a.get("route") == "pull-request" else a)
            for name, a in acts.items()}


# The stage people do, by its name in factory.yaml (a verb, as every stage is), and the act it makes, by the record's name:
# the stage `register` makes the registration (`registration.recorded`, `registration-request/`); `sign-off` is both (0.51.0)
ACT_OF_STAGE = {"register": "registration", "sign-off": "sign-off"}
STAGE_OF_ACT = {act: stage for stage, act in ACT_OF_STAGE.items()}


def _steer(block) -> dict:
    return block if isinstance(block, dict) else {}


def decision_declared(spec) -> dict:
    """The decision (`procedure.decision`) as every tool reads it: told to the agent or typed, as it is written; {} where the
    definition has none."""
    return _steer(_procedure(spec).get("decision"))


def acceptance_declared(spec) -> dict:
    """The responsible scientist's acceptance of drafts into the wiki (`procedure.knowledge_acceptance`) as every tool reads it, read as the
    decision is."""
    return dict(_steer(_procedure(spec).get("knowledge_acceptance")))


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


# ---------------------------------------------------------------- inside an analysis
def inside_an_analysis(sandbox, then: str = "", start: str = "this command was", why: bool = True) -> str | None:
    """The refusal of a tool started by a script the tools ran (an analysis, or a step of a plan), in words, or None. The reading
    is the sandbox's own (`sandbox.started_under`); the words are the caller's: what comes before and after, and whether the sign
    found is shown."""
    found = sandbox.started_under()
    if not found:
        return None
    return f"{start} started from inside an analysis or a step of a plan" + (f" ({found})" if why else "") + then


# ---------------------------------------------------------------- git, under a named policy
# What git is handed of the caller's environment is chosen at every call, by name; there is no default.
#   inherited        the caller's environment as it stands: for a git that reads a repository given to it by path
#   names            only the names listed at the call (`names`), where they are set, and what the call sets (`set_env`)
#   no-git-variables everything but a GIT_ variable and a PYTHON variable the caller does not keep (`keep_python`)
#   no-credentials   the stricter policy: no token, no helper
#                    that asks for one, no prompt, no GIT_ variable but the certificate's, and the options below
NO_CREDENTIALS_DROPPED = ("GH_TOKEN", "GITHUB_TOKEN", "SF_PLATFORM_TOKEN", "GIT_ASKPASS", "SSH_ASKPASS")
NO_CREDENTIALS_OPTIONS = ["-c", "credential.helper=", "-c", "core.askPass=", "-c", "protocol.allow=never", "-c", "protocol.https.allow=always",
                          "-c", "protocol.file.allow=always", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"]
GIT_POLICIES = ("inherited", "names", "no-git-variables", "no-credentials")
def git_environment(policy: str, names=(), keep_python=(), set_env: dict | None = None) -> tuple:
    """(the environment, the options before the command) that a policy gives git."""
    if policy == "inherited" and not set_env:
        return dict(os.environ), []
    if policy == "names":
        env = {k: os.environ[k] for k in names if k in os.environ}
        return env | dict(set_env or {}), []
    if policy == "no-git-variables" and not set_env:
        return {k: v for k, v in os.environ.items() if not k.startswith("GIT_") and not (k.startswith("PYTHON") and k not in keep_python)}, []
    if policy == "no-credentials" and not set_env:
        env = {k: v for k, v in os.environ.items() if k not in NO_CREDENTIALS_DROPPED and not (k.startswith("GIT_") and k != "GIT_SSL_CAINFO")}
        env["GIT_TERMINAL_PROMPT"] = "0"
        return env, list(NO_CREDENTIALS_OPTIONS)
    raise ValueError(f"git: no policy {policy!r} (one of {', '.join(GIT_POLICIES)}; only `names` takes set_env)")


def git(*args, policy: str, names=(), keep_python=(), set_env: dict | None = None, **run) -> subprocess.CompletedProcess:
    """git with `args`, its output captured, under the named policy; `run` is passed to subprocess.run (cwd, text, input,
    stdin, timeout). An OSError (no git) is the caller's to handle."""
    env, options = git_environment(policy, names, keep_python, set_env)
    return subprocess.run(["git", *options, *args], capture_output=True, env=env, **run)


def blob_id(data: bytes, object_format: str = "sha1") -> str:
    """git's name for a blob holding these bytes (`git hash-object`), worked out here from the bytes themselves."""
    h = hashlib.new("sha256" if object_format == "sha256" else "sha1")
    h.update(b"blob %d\0" % len(data))
    h.update(data)
    return h.hexdigest()


# ---------------------------------------------------------------- this repository's own knowledge base
# A knowledge base is a folder in the OpenWiki layout and nothing else (A6-03): Markdown pages, the figures they show, and
# hidden folders another tool keeps (never served). It is not the repository's top, and it holds none of these: the
# definition, the tools, a study, an exploratory study, a role's account, a log. The wiki server serves it to every agent, so a base
# that held the analyst's account would hand it to the review agent.
NOT_IN_A_BASE = ("factory", "tools", "studies", "explorations", "record", ".git")
NOT_A_PAGE_FILES = ("factory.yaml", "study-log.jsonl", "exploration-log.jsonl", "held-out-data.json", "plan.yaml", "preliminary-result.json")
FIGURE_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp")


def own_base_problem(own, repo) -> str | None:
    """Why `knowledge.own` is not a folder of its own in the OpenWiki layout, or None. `repo` is the repository's top."""
    p = str(own)
    if p == ".":
        return ("it is the repository's top: the own knowledge base is a folder of its own (such as `openwiki`), never the whole "
                "repository, whose studies and records a wiki server would then serve")
    if not p or p.startswith("/") or "\\" in p or any(part in ("", ".", "..") or part.startswith(".") for part in p.split("/")):
        return "it is a folder below the repository's top, with no `..`, no hidden part and no leading slash"
    hit = next((q for q in p.split("/") if q.casefold() in NOT_IN_A_BASE), None)
    if hit:
        return f"it lies in `{hit}/`, which is the factory, the tools, studies, exploratory studies or records, never a wiki"
    repo = Path(repo).resolve()
    d = Path(os.path.normpath(repo / p))
    if d == repo or not d.is_relative_to(repo) or (d.exists() and not Path(os.path.realpath(d)).is_relative_to(repo)):
        return "it is not a folder below the repository's top"
    if d.is_symlink():
        return "it is a link: the own knowledge base is a folder"
    for q in sorted(d.rglob("*")) if d.is_dir() else []:
        rel = q.relative_to(d)
        hidden = any(x.startswith(".") for x in rel.parts)
        name = q.name.casefold()
        if q.is_symlink():
            return f"it holds a link ({rel.as_posix()}): a knowledge base is files"
        if q.is_dir() and name in NOT_IN_A_BASE:
            return (f"it holds `{rel.as_posix()}/`, a folder of the factory, the tools, a study, an exploratory study or a record: a "
                    "knowledge base is pages, nothing else")
        if q.is_file() and (q.name in NOT_A_PAGE_FILES or name.endswith(".jsonl")):
            return f"it holds `{rel.as_posix()}`, which is a factory, a log or a plan, never a page"
        if q.is_file() and not hidden and q.suffix.lower() not in (".md", *FIGURE_SUFFIXES):
            return (f"it holds `{rel.as_posix()}`, which is neither a Markdown page nor a figure: a knowledge base in the OpenWiki layout "
                    "holds pages and the figures they show")
    return None


def own_base(factory) -> str | None:
    """The folder of this repository's own knowledge base, as factory.yaml names it (`knowledge.own`), or None when it names
    none or one that is not a folder of its own in the OpenWiki layout (the validator says why)."""
    import yaml
    try:
        spec = load_yaml((Path(factory) / "factory.yaml").read_text(encoding="utf-8")) or {}
    except (OSError, UnicodeDecodeError, yaml.YAMLError):
        return None
    k = spec.get("knowledge") if isinstance(spec, dict) else None
    own = k.get("own") if isinstance(k, dict) else None
    return str(own) if isinstance(own, str) and not own_base_problem(own, Path(factory).resolve().parent) else None


def tree_sha(d) -> str | None:
    """The checksum of a folder's files by path, a link as a link, as a knowledge base is bound."""
    d = Path(d)
    if not d.is_dir():
        return None
    listed = sorted((q.relative_to(d).as_posix(), "a link" if q.is_symlink() else sha_bytes(q.read_bytes()))
                    for q in d.rglob("*") if q.is_symlink() or q.is_file())
    return sha_bytes(json.dumps(listed, separators=(",", ":")).encode())


def base_info(root, name: str | None = None) -> dict:
    """Where a knowledge base is: a folder read in place, at the commit checked out, its files by checksum."""
    root = Path(root).resolve()
    head = None
    with contextlib.suppress(OSError):
        done = git("rev-parse", "HEAD", policy="no-credentials", cwd=str(root), stdin=subprocess.DEVNULL) if root.is_dir() else None
        head = done.stdout.decode().strip() or None if done is not None and done.returncode == 0 else None
    return {"name": name or root.name, "kind": "in place", "source": "read in place, from the folder as it stands",
            "commit": head, "path": str(root), "sha256": tree_sha(root)}


def knowledge_bases(factory) -> list:
    """The knowledge base a factory declares: this repository's own (`knowledge.own` in factory.yaml), read in place."""
    factory = Path(factory).resolve()
    own = own_base(factory)
    if not own:
        return []
    d = factory.parent / own
    info = base_info(d, Path(own).name)
    info.update(kind="own", source="this repository, read in place", absent=not d.is_dir())
    return [info]


# ---------------------------------------------------------------- the words a person reads (factory version 0.48.0; one vocabulary at 0.51.0)
# What a scientist reads uses standard science words, and since 0.51.0 the commands, files, log kinds and fields use the same
# words (tools/vocabulary.yaml, docs/WORDS.md). Below, the phrase a person reads for each name of the record, used everywhere a
# person reads; a tool's --json output gives the names themselves.
SCIENCE_WORDS = {
    "registration": "registration of the plan",       # the act; "register the plan", "registered"
    "held-out data": "held-out data",             # also the tools' "held-out data" and the exploring tool's "held out"
    "held out": "held out",
    "unblinding": "unblinding",                   # the one run of the registered analysis on the held-out data
    "preliminary-result": "preliminary result",
    "decision": "is it worth testing?",
    "simulation study": "simulation study",
    "output_record": "output record",
    "responsible-scientist": "the scientist who signs off",
    "sign-off": "sign-off",
    "dry-run": "dry run",
    "acts ledger": "this machine's record of approvals",
    "first order interval": "interval allowing for autocorrelation (AR(1))",
    "fits as if independent": "ordinary least squares",
}
# the rates the simulation study measures, by the field a plan names, in the words a methods section uses
RATE_WORDS = {"power_to_refute_when_false": "power", "false_confirm_at_edge_max": "false-positive rate",
              "false_refute_at_edge_max": "false-negative rate", "coverage_when_true": "interval coverage"}
# the fit note's verdicts (the field's values), as a plain label
FIT_LABELS = {"good-fit": "Good fit for agents", "fit-with-a-person-steering": "Fits agents, with you steering",
              "poor-fit": "Poor fit for agents"}
# the answers to "is it worth testing?" (the decision's values), in words
DECISION_LABELS = {"worth-testing": "worth testing", "try-something-else": "try something else first", "not-worth-testing": "not worth testing",
                  "needs-an-expert": "needs an expert"}
# an outcome of a decision rule, in words: "refuted" is said with what it means here
OUTCOME_LABELS = {"refuted": "refuted (a difference that matters is ruled out)"}


def rate_name(field) -> str:
    """The scientist's name of a rate the simulation study measures: `power_to_refute_when_false` is "power"."""
    return RATE_WORDS.get(str(field), str(field).replace("_", " "))


def _num(v) -> str:
    try:
        return f"{float(v):.2f}"
    except (TypeError, ValueError):
        return "not reported"


def rate_in_words(field, measured, op: str | None = None, value=None) -> str:
    """One rate as a person reads it: "power 0.04 (needs 0.80)", "false-positive rate 0.14 (needs at most 0.05)"."""
    need = "" if value is None else (f" (needs {_num(value)})" if op in (">=", ">") else
                                     f" (needs at most {_num(value)})" if op in ("<=", "<") else f" (needs {_num(value)})")
    return f"{rate_name(field)} {_num(measured)}{need}"


def outcome_words(outcome) -> str:
    return OUTCOME_LABELS.get(str(outcome), str(outcome))


def outcomes_in_words(outcomes) -> str:
    """The outcomes of the rules as words, never a dictionary: "excess-rate: inconclusive"."""
    if not isinstance(outcomes, dict) or not outcomes:
        return "no rule was judged"
    return "; ".join(f"{k}: {outcome_words(v)}" for k, v in outcomes.items())


def fit_label(verdict) -> str:
    return FIT_LABELS.get(str(verdict), str(verdict))


def decision_label(answer) -> str:
    return DECISION_LABELS.get(str(answer), str(answer))


def post_this(checksum: str, why: str) -> list:
    """A checksum a person must copy and post, on its own line, after one sentence saying why: the only hash on a person's screen."""
    return [why, str(checksum)]


# ---------------------------------------------------------------- the layered summary at the top of every request
# Every pull request a person approves (a registration, a sign-off, a decision, a retry, a knowledge acceptance, the factory update)
# begins the same way, written by `layered_summary` and nothing else: four short parts a person reads at a glance, first
# thing, wherever it is read, then what they told the agent, a five-minute version, then the full record as links. The agent's recommendation is an
# input it gives (`--recommend`, `--why`); the request is refused without one, and it is labelled as the agent's view.
RECOMMENDATIONS = {"merge": "approve and merge", "change": "ask for changes", "close": "close without merging"}
LOCAL_RECOMMENDATIONS = {"merge": "approve", "change": "ask for changes", "close": "not now"}  # local mode (plain labels, 0.48.0)
# local mode, by act: what the person's one short command does (factory version 0.47.0; plain labels 0.48.0)
LOCAL_ACT_WORDS = {"registration": "approve", "sign-off": "sign off", "decline": "decline to sign off", "retry": "approve the retry",
                   "report": "go on"}  # "report": what came out of an unblinding, where nothing is approved (0.48.1)
LAYERS = ("What you are deciding", "What the agent recommends, and why", "What each answer leads to", "What being wrong would cost")
TOLD, FIVE, RECORD, DETAILS = "What you told the agent", "The five-minute version", "The full record", "The details"
SUMMARY_PART_WORDS = 150   # the most the summary may hold, every word counted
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
        return (f"`--why` takes {len(said.split())} words, and the top of a request is read at a glance: say it in {words} "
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
                    verdict: str = "", tried: str = "", depends_on: str = "", record=(), who: str = "agent", up: str = "", local: bool = False,
                    alert: str = "", model_knows: str = "", estimate_so_far: str = "") -> list:
    """The top of a request's EVIDENCE.md and of its pull request's body, as Markdown lines. `leads_to` maps each of
    RECOMMENDATIONS to what that answer leads to; `figures` are {file, caption} (paths from the request's folder, `up` before
    them); `record` is [(label, link)]. `who` names whose recommendation it is (the agent, or a tool's reading when no agent
    wrote the request), and it is said to be that one's view and not the decision. `alert`, when given, is a paragraph under the title,
    the first thing read, above the summary: a criterion the plan changed after its simulations first ran, with the usual
    value, when and why. `model_knows`, when given, is the plan's one sentence on what the model may already know of the data and
    the question from its training, shown there too, above the summary."""
    view = "the agent's view, not the decision" if who == "agent" else f"the {who}'s reading, not a person's decision"
    words = RECOMMENDATIONS if not local else {**LOCAL_RECOMMENDATIONS, **({"merge": LOCAL_ACT_WORDS[local]} if local in LOCAL_ACT_WORDS else {})}
    # local mode: the act is one command the person runs outside the agent's sandbox; `local` may name the act
    out = [f"# {title}", ""]
    out += [" ".join(str(alert).split()), ""] if str(alert or "").strip() else []  # seen first, above the summary: a criterion changed after the tests ran
    out += [f"**What the model may already know.** {' '.join(str(model_knows).split())}", ""] if str(model_knows or "").strip() else []
    # factory version 0.49.1: the preliminary result a request comes from, above the summary, so its own units are said whole
    out += [f"**The estimate so far.** {' '.join(str(estimate_so_far).split())}", ""] if str(estimate_so_far or "").strip() else []
    out += [f"## {LAYERS[0]}", "", " ".join(str(deciding).split()), "",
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


def summary_part(text: str) -> str:
    """The summary of a request's top: from its first part to the one that records what the person told the agent."""
    start, end = text.find(f"## {LAYERS[0]}"), text.find(f"## {TOLD}")
    return text[start:end].strip() if start >= 0 and end > start else ""


def five_minutes(text: str) -> str:
    """Everything above the details: the summary, what the person told the agent, the five-minute version, the record."""
    start, end = text.find(f"## {LAYERS[0]}"), text.find(f"\n# {DETAILS}")
    return text[start:end].strip() if start >= 0 and end > start else ""


def counted_words(text: str) -> int:
    """The words of a summary as the limit counts them: Markdown's marks are not words, and a hyphenated word such as
    hold-out is one word, as it is read (factory version 0.48.0); a hyphen that is not inside a word is a mark."""
    return len(re.sub(r"[#*`|]|(?<!\w)-|-(?!\w)", " ", str(text or "")).split())


def top_problems(text: str) -> list:
    """Why the summary of `text` would not read at a glance, first thing, wherever it is read (a page, a pull
    request, a chat); empty when it does."""
    part = summary_part(text)
    if not part:
        return ["it has no summary (" + ", ".join(LAYERS) + ")"]
    _re = re
    words = counted_words(part)
    out = [f"it takes {words} words, and may take {SUMMARY_PART_WORDS}"] if words > SUMMARY_PART_WORDS else []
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


def audience(root, said=None) -> str:
    """`one-scientist` or `group`: what the setting `audience` says (`said`, read through the layers of tools/settings.py; factory.yaml's
    `home.audience` before 0.52.0), or else one-scientist when the repository's CODEOWNERS names one person and no team, or, with no
    CODEOWNERS, when a hub.yaml beside it names one person in all. The scientist-facing words follow it (`plain_standing`); the
    record, a group's views and public findings keep every standing in full."""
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
            people = {str(p).casefold() for p in h.get("responsible_scientists") or []}
            people |= {str(p).casefold() for m in h.get("members") or [] if isinstance(m, dict) for p in m.get("people") or []}
    return "one-scientist" if len(people) == 1 else "group"


def plain_standing(what: str, standing: str | None, one: bool, approved_by=()) -> str:
    """An act's standing in the scientist's words. For one scientist an act approved and checked is "approved by you" and a steer "you told the
    agent", with no standing named; what does not check out (a merge GitHub has not confirmed, a practice act) is said in full for
    everyone. For a group, every standing is said in the tool's words."""
    if standing is None:
        return f"{what}: not made yet"
    if standing == "approved and checked":
        return f"{what}: approved by you" if one else f"{what}: approved and checked (approved by " + (", ".join(approved_by) or "the accounts GitHub names") + ")"
    if str(standing).startswith("approved on this machine"):
        rest = str(standing)[len("approved on this machine"):].lstrip("; ")
        return (f"{what}: approved by you, on this machine (local)" if one else f"{what}: approved on this machine (local)") + (f"; {rest}" if rest else "")
    if standing == "told the agent":
        return f"{what}: you told the agent" if one else f"{what}: told the agent (the person's word, recorded by the agent; checked by nothing)"
    if standing == "practice":
        return f"{what}: typed for practice, approved by nobody (standing: practice)"
    return f"{what}: does not check out yet, standing `{standing}`: GitHub has not confirmed who approved it"


def approved_phrase(one: bool) -> str:
    """How the summary says what makes an approval count: nothing about standings for one scientist."""
    return "approved by you" if one else "once GitHub confirms who approved"


if __name__ == "__main__":
    print("common.py is used by the tools of this package; it has no commands of its own", file=sys.stderr)
    sys.exit(2)


# ---------------------------------------------------------------- the points a review raises, sorted by consequence
CHANGES, MINOR = "major", "minor"  # a point that would change what the work concludes; one that puts a number or a word in order
COPYING_ERROR = "copying-error"  # on a minor point: the preliminary result says one number where the analysis printed another, which a correction may put right
POINTS_SANDBOX = "```points"


def review_points(text: str) -> tuple:
    """(the points, a problem in words or None) from a review's file: the block that opens with a line ```points and closes
    with ```. Each point is a line `- major: <words>` or `- minor: <words>`, read as plain words (no quoting
    is needed), which may go on over indented lines; a minor point may add an indented line `copying-error: {preliminary-result-says: N, printed: M}`.
    Each point comes back as {n, weight, point} (and `copying_error`), numbered from 1 in the order written. No block at all is
    a problem: a review says what it raises, and the block holds `none` (or nothing) when it raises nothing."""
    lines = str(text or "").splitlines()
    starts = [i for i, ln in enumerate(lines) if ln.strip() == POINTS_SANDBOX]
    shape = (f"a review lists the points it raises in a block that opens with a line {POINTS_SANDBOX} and closes with ```, one point to "
             f"a line: `- {CHANGES}: <the point in words>` or `- {MINOR}: <the point in words>` (a minor point may add an indented line "
             f"`{COPYING_ERROR}: {{preliminary-result-says: N, printed: M}}`), or `none` when it raises none")
    if len(starts) != 1:
        return [], (("the review has no points block: " if not starts else "the review has more than one points block: ") + shape)
    end = next((i for i in range(starts[0] + 1, len(lines)) if lines[i].strip() == "```"), None)
    if end is None:
        return [], "the points block is not closed with ```: " + shape
    body = [ln for ln in lines[starts[0] + 1:end] if ln.strip()]
    if [ln.strip().lower() for ln in body] in ([], ["none"], ["[]"]):
        return [], None
    head = re.compile(r"^-\s*(" + re.escape(CHANGES) + "|" + re.escape(MINOR) + r")\s*:\s*(.*)$")
    copy = re.compile(r"^" + re.escape(COPYING_ERROR) + r"\s*:\s*\{?\s*preliminary-result-says\s*:\s*['\"]?([^,'\"}]+?)['\"]?\s*,\s*printed\s*:\s*"
                      r"['\"]?([^,'\"}]+?)['\"]?\s*\}?\s*$")
    out = []
    for ln in body:
        m = head.match(ln.strip())
        if m and not ln[:1].isspace():
            out.append({"n": len(out) + 1, "weight": m.group(1), "point": m.group(2).strip()})
            continue
        if not out or not ln[:1].isspace():
            return [], f"the line `{ln.strip()[:60]}` is not a point: " + shape
        c = copy.match(ln.strip())
        if c:
            if out[-1]["weight"] != MINOR or c.group(1).strip() == c.group(2).strip() or "copying_error" in out[-1]:
                return [], (f"point {out[-1]['n']}: `{COPYING_ERROR}` goes once on a minor point, as {{preliminary-result-says: the number as the preliminary result gives "
                            "it, printed: the number as the analysis printed it}}, the two different")
            out[-1]["copying_error"] = {"preliminary_result_says": c.group(1).strip(), "printed": c.group(2).strip()}
        elif ln.strip().startswith(COPYING_ERROR):
            return [], f"point {out[-1]['n']}: `{COPYING_ERROR}` is written {{preliminary-result-says: N, printed: M}}"
        else:
            out[-1]["point"] += " " + ln.strip()
    for q in out:
        q["point"] = " ".join(q["point"].split())
        if len(q["point"].split()) < 3:
            return [], f"point {q['n']} says what it is in words (three or more): " + shape
    return out, None


def points_in_words(points: list) -> list:
    """Each point as a line a person reads: its number, whether it is major or minor, and its words."""
    return [f"{p['n']}. ({'changes the conclusion' if p['weight'] == CHANGES else 'minor'}) {p['point']}" for p in points]


# ---------------------------------------------------------------- the final outputs (factory version 0.49.0)
# The scientist's settings of the result page and the paper draft are read through the layers of tools/settings.py since factory version
# 0.52.0 (`outputs.*` in factory/settings.yaml and the layers around it); their defaults and floors are held there.
# The venues a paper draft is set for (factory version 0.50.0): the LaTeX class, the lengths the tool checks, and whether a plain-language
# summary and key points are needed. A class that is not installed is replaced by the plain article class, and the tool says so.
# `words` counts the agent's prose (abstract and body sections, captions); `units` is AGU's publication units (500 words or one
# figure each, the abstract, body and captions counted); None is no limit the tool checks. Sources: AGU's text requirements (GRL: 12
# units, abstract 150 words, up to three key points of at most 140 characters, a plain-language summary of at most 200 words,
# required); ERL's page for authors (letters at most 4000 words, title, abstract, captions and references apart; no abstract limit
# stated); plain is the short letter of the owner's outline (about 3000 words, three figures).
VENUES = {
    "plain": {"name": "a plain article", "class": "article", "bst": "plainnat", "words": 3000, "units": None, "abstract": 250,
              "key_points": 3, "key_point_chars": 140, "plain_summary": False, "plain_summary_words": 200, "figures": 3},
    "agu": {"name": "an AGU letter (Geophysical Research Letters)", "class": "agujournal2019", "bst": "agufull08", "words": None, "units": 12,
            "abstract": 150, "key_points": 3, "key_point_chars": 140, "plain_summary": True, "plain_summary_words": 200, "figures": None},
    "erl": {"name": "an Environmental Research Letters letter", "class": "iopart", "bst": "plainnat", "words": 4000, "units": None,
            "abstract": None, "key_points": 0, "key_point_chars": 140, "plain_summary": False, "plain_summary_words": 200, "figures": None},
}
# The genres a paper draft is set for (factory version 0.54.0, `outputs.paper_draft.genre`): the usual figures, sections and lengths of a
# kind of paper. A genre asks for an approved figure plan before the draft in full, puts the process (the simulation study in full, how a
# test became an estimate, sensitivity analyses not preregistered) in the Supporting Information, and keeps Methods to what a reader needs
# to judge the figures, with the preregistration in one paragraph. Where a venue sets a tighter length, the venue's holds.
GENRES = {
    "trend-detection-letter": {
        "name": "a trend-detection letter",
        "figures_in_a_plan": (3, 4),
        "figures": ["the result: the series, the earlier trend extended across the later data, and the later data's own trend",
                    "where it sits: the estimate and its interval beside the smallest effect size of interest and the published estimates",
                    "when we will know: the smallest change the record can detect against the length of the later record"],
        "sections": ["Introduction", "Data", "Methods", "Results", "Discussion", "Conclusions"],
        "supporting": ["the preregistered plan", "the simulation study in full", "from a test to an estimate", "sensitivity analyses, not preregistered"],
        "words": 3000, "abstract": 150, "key_points": 3, "methods_paragraphs": 4, "data_paragraphs": 2, "conclusions_paragraphs": 1,
        # factory version 0.57.0: the works a letter of this kind cites (the skill find-the-literature finds them; the draft check flags a
        # kind missing, and refuses a product used without its data citation): each kind with the least a referee expects, and the range
        "literature": {"works": (15, 30), "kinds": {
            "data": (2, "a data citation for every product used, with the paper that describes its uncertainty, and the other records it is set beside"),
            "prior": (4, "the main prior results on the question, both those that find a change and those that do not"),
            "method": (2, "the sources of the method: the trend and its interval, the correction for autocorrelation, the simulation study"),
            "review": (1, "a review or assessment of the question, such as an assessment of the indicators of global climate change"),
            "out-of-sample": (1, "preregistration and testing out of sample, on data not seen when the method was fixed")}},
    },
}
# The words of a paper (factory version 0.50.0): the second column of docs/WORDS.md, "in a paper". A paper draft's prose (everything but
# its Open Research section and its supplement, where the record's own names, identifiers, seeds and checksums belong) uses none of
# the words on the left, each a word of the factory's vocabulary that a journal does not use; the right says
# what a paper says instead. Matched as whole words, any case; `sf.py paper-draft --words` refuses a draft that uses one.
PAPER_WORDS = (
    (r"pre-?registered in advance|registered in advance", "preregistered"),
    (r"(?<!pre)(?<!pre-)regist(?:er|ered|ering|ers|ration)(?: of the plan)?",
     "preregistered, preregistration, where the plan's approval is public and time-stamped; else fixed and checksummed before the later data were read"),
    (r"hold-?outs?(?: data)?|held[- ]out(?: data)?", "the later data, the out-of-sample data, or what it is (the 2026 release)"),
    (r"unblind(?:ed|ing|s)?", "analysed for the first time, the first analysis of the later data"),
    (r"(?:the )?factory(?:'s)?", "nothing: a paper describes the method, not the tool"),
    (r"(?:the )?factory's usual values?|usual values?", "conventional thresholds"),
    (r"output records?", "the archived output (in Open Research)"),
    (r"sign(?:ed)?[- ]off|sign-offs?|signing off", "nothing: approval is not a paper's word"),
    (r"responsible scientists?", "nothing"),
    (r"preliminary results?", "an exploratory analysis"),
    (r"working (?:data|release)", "the earlier release, the data the method was developed on"),
    (r"dry runs?", "nothing (Open Research, if anywhere)"),
    (r"(?:the )?difference that matters", "the smallest effect size of interest"),
    (r"(?:the )?smallest (?:change|difference) (?:of interest|that matters)", "the smallest effect size of interest"),  # 0.57.0: a figure's label too
    (r"headlines?", "the estimate"),
    (r"verdicts?", "a conclusion"),
    (r"is it worth testing\??", "nothing"),
    (r"judgement calls?|judgment calls?", "an analysis choice"),
    (r"used up", "already analysed"),
    (r"study logs?|log fingerprints?|scorecards?|fit notes?|hand-?overs?|the sandbox|sandbox(?:ed)?", "nothing (Open Research, if anywhere)"),
    (r"told the agent|approved on this machine|approved by you|the tool(?:'s)?|standings?", "nothing: these are the record's, not a paper's"),
    (r"seed(?:ed|s)?", "nothing in the text; the seed goes in Open Research"),
)
PAPER_WORD_RE = tuple((re.compile(r"(?<![\w-])(?:" + pat + r")(?![\w-])", re.I), instead) for pat, instead in PAPER_WORDS)
# The same words, each with the one thing a paper says in its place (factory version 0.57.0, after its review): the plan's own sentences
# are printed in the Supporting Information of a paper draft, and are put into a paper's words there (`in_paper_words`). In order: a longer
# phrase before the word it holds. A word with nothing to say in its place (the factory, the sandbox) is left, and flagged.
IN_A_PAPER = (
    (r"pre-?registered in advance|registered in advance", "preregistered"),
    (r"(?<!pre)(?<!pre-)registration", "preregistration"), (r"(?<!pre)(?<!pre-)registered", "preregistered"),
    (r"(?<!pre)(?<!pre-)registering", "preregistering"), (r"(?<!pre)(?<!pre-)registers", "preregisters"), (r"(?<!pre)(?<!pre-)register", "preregister"),
    (r"held[- ]out data|hold-?out data", "later data"), (r"the hold-?outs?", "the later data"), (r"hold-?outs?", "later data"), (r"held[- ]out", "later"),
    (r"working release", "earlier release"), (r"working data", "earlier data"),
    (r"unblindings", "first analyses of the later data"), (r"unblinding", "first analysis of the later data"),
    (r"unblinded", "analysed for the first time"), (r"unblinds", "analyses for the first time"), (r"unblind", "analyse for the first time"),
    (r"no verdict", "no decision rule"), (r"verdicts", "conclusions"), (r"verdict", "conclusion"),
    (r"(?:the )?difference that matters", "the smallest effect size of interest"),
    (r"(?:the )?smallest (?:change|difference) (?:of interest|that matters)", "the smallest effect size of interest"),
    (r"the responsible scientists?", "the authors"), (r"responsible scientists?", "authors"), (r"the scientists?", "the authors"),
    (r"output records", "archived outputs"), (r"output record", "archived output"),
    (r"(?:the )?factory's usual values?|(?:the )?usual values?", "conventional thresholds"),
    (r"preliminary results", "exploratory results"), (r"preliminary result", "exploratory result"),
    (r"signed[- ]off", "approved"), (r"sign-offs?|signing off|sign off", "approval"),
    (r"dry runs", "trial runs"), (r"dry run", "trial run"),
    (r"judge?ment calls", "analysis choices"), (r"judge?ment call", "analysis choice"),
    (r"used up", "already analysed"), (r"headlines", "estimates"), (r"headline", "estimate"), (r"refuted", "ruled out"),
    (r"the edge", "the boundary case"),
    (r"(?<!random )seeds", "random seeds"), (r"(?<!random )seed", "random seed"),  # after the recheck of 0.57.0, L9
)
IN_A_PAPER_RE = tuple((re.compile(r"(?<![\w-])(?:" + pat + r")(?![\w-])", re.I), says) for pat, says in IN_A_PAPER)


def in_paper_words(text: str) -> str:
    """A sentence of the plan in a paper's words: each word of the factory's vocabulary that a paper says another way, put that way (the
    second column of docs/WORDS.md), a capital kept where a sentence began with it."""
    out = str(text or "")
    for rx, says in IN_A_PAPER_RE:
        out = rx.sub(lambda m, says=says: says[0].upper() + says[1:] if m.group(0)[:1].isupper() else says, out)
    return out


def factory_words_in(text: str) -> list:
    """The words of a paper's prose that a journal does not use, each (the word as written, what a paper says), in order, once each."""
    seen, out = set(), []
    for rx, instead in PAPER_WORD_RE:
        for m in rx.finditer(str(text or "")):
            w = m.group(0)
            if w.lower() not in seen:
                seen.add(w.lower())
                out.append((w, instead))
    return out


# ---------------------------------------------------------------- what is published: the literature a preliminary result or a plan cites
PUBLISHED_NONE = ("none_found", "no_search")  # searched and found nothing that bears on it; no search was to hand in this session


def published_problems(v) -> list:
    """Why a `published` section is not well formed, in words. It is a list of citations, each {cite, link, says}: who and when, a
    link to the work itself (https://..., or doi:...), and what it says that bears on the question. Or, with nothing to cite, one
    of {none_found: what was searched} or {no_search: that no search was to hand}. The tool checks the shape, never that a work
    exists: a citation is never made up, and one not read is not cited."""
    if isinstance(v, dict) and len(v) == 1 and next(iter(v)) in PUBLISHED_NONE:
        return [] if len(str(next(iter(v.values())) or "").split()) >= 3 else [
            f"`published.{next(iter(v))}` says in words what was searched, or that no search was to hand"]
    shape = ("`published` is a list of citations, each {cite: who and when, link: https://... or doi:..., says: what it says that bears "
             "on the question}, or one of {none_found: what was searched} and {no_search: that no search was to hand}")
    if not isinstance(v, list) or not v:
        return [shape]
    for n, c in enumerate(v, 1):
        if not isinstance(c, dict) or set(c) != {"cite", "link", "says"}:
            return [f"citation {n}: " + shape]
        if len(str(c["cite"] or "").split()) < 2 or len(str(c["says"] or "").split()) < 3:
            return [f"citation {n}: `cite` names who and when, and `says` what it says, in words"]
        if not re.match(r"(?i)(https?://\S+\.\S+|doi:\s*10\.\S+)$", str(c["link"] or "").strip()):
            return [f"citation {n}: `link` is a link to the work itself (https://... or doi:10....)"]
    return []


def published_lines(v) -> list:
    """A `published` section as Markdown lines for a person."""
    if not v:
        return ["Nothing: no published work is cited here, and nothing says whether any was searched for."]
    if isinstance(v, dict):
        k, words = next(iter(v.items()))
        return [("Searched, and nothing found that bears on it: " if k == "none_found" else "No search of published work was to hand: ")
                + " ".join(str(words).split())]
    return [f"- {' '.join(str(c['cite']).split())}, <{str(c['link']).strip()}>: {' '.join(str(c['says']).split())}" for c in v]


# ---------------------------------------------------------------- `{python}` and the packages a script imports
GUARDS = ("ImportError", "ModuleNotFoundError", "Exception", "BaseException")


def missing_under_tool_python(script) -> list:
    """The top-level packages a script imports that the tools' own Python (`{python}`) does not have, sorted (factory version 0.47.0):
    an import is counted unless it is of the standard library, of a file or package beside the script, of something this Python
    finds, or guarded by a `try` whose handler catches its absence. Read from the script's text; nothing of it is run."""
    import ast
    import importlib.util
    try:
        tree = ast.parse(Path(script).read_text(errors="replace"))
    except (OSError, SyntaxError, ValueError):
        return []
    guarded = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Try) and any(h.type is None or any(isinstance(n, ast.Name) and n.id in GUARDS for n in ast.walk(h.type))
                                             for h in node.handlers):
            guarded |= {id(n) for b in node.body for n in ast.walk(b) if isinstance(n, (ast.Import, ast.ImportFrom))}
    names = set()
    for node in ast.walk(tree):
        if id(node) in guarded:
            continue
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
            names.add(node.module.split(".")[0])
    here = Path(script).resolve().parent
    out = []
    for n in sorted(names):
        if n in sys.stdlib_module_names or (here / f"{n}.py").exists() or (here / n).is_dir():
            continue
        with contextlib.suppress(ImportError, ValueError):
            if importlib.util.find_spec(n) is not None:
                continue
        out.append(n)
    return out


def tool_python_words(script: str, missing: list) -> str:
    """What a person reads when a `{python}` script imports what that Python lacks."""
    return (f"its script `{script}` imports {', '.join(missing)}, which `{{python}}` does not have: `{{python}}` is the tools' own Python, "
            "with only their packages. Run it with `uv run` instead, and name each package in the script's `# /// script` block "
            "(dependencies = [...]); the tool then prepares a Python with them, from wheels only")


# ---------------------------------------------------------------- routines (factory version 0.59.0)
# A routine is a small file of the factory, routines/<name>.yaml: the steps agents take between two acts of people, as data. Each step
# is a role with a skill; one step may run once for each item of a list, several at a time; the step after it joins what they returned;
# the last step may be a person's word, where the run waits; and the bounds say how many items the run may start, how many at once, and
# that on a failure the run waits for the person. The study tool holds a run (`sf.py routine`, tools/parts/sf/routine.py); the harness
# supplies the hands. A routine has no guards, no loops, no votes and one level only: anything else is refused when it is read, here,
# by the study tool and by the validator alike. It records no act of a person and never decides a study's stage.
ROUTINES_FOLDER = "routines"
ROUTINE_LISTS = {  # what a step may run once for each item of: a list the study tool draws
    "works-that-carry-a-claim": "the works of the study's library that will carry a claim in the paper"}
ROUTINE_RETURNS = {  # what a step returns: a contract the study tool checks each output against
    "reading-note": "a typed reading note on one work, with its evidence header",
    "how-the-results-divide": "one paragraph on how the published results divide once each work is read, resting on the accepted notes"}
ROUTINE_PEOPLE = ("scientist",)  # whose word a step may wait for
ROUTINE_ON_FAILURE = ("wait-for-the-person",)
ROUTINE_KEYS = ("description", "steps", "bounds")
ROUTINE_STEP_KEYS = ("id", "role", "skill", "for_each", "returns", "asks", "person")
ROUTINE_BOUND_KEYS = ("items", "at_once", "on_failure")
ROUTINE_NAME = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
# what a routine is not, by the keys that would ask for it, each with the sentence that refuses it
ROUTINE_NOT = (
    (("when", "if", "unless", "guard", "guards", "condition", "only_if", "on_verdict", "routes", "transitions"),
     "a routine has no guards: every step runs, in the order written, and what a step returned never chooses the next one"),
    (("loop", "loops", "repeat", "until", "while", "rounds", "max_rounds", "retry", "retries", "goto", "back_to"),
     "a routine has no loops: a step runs once, or once for each item; an output that is refused may be sent again once, and after a "
     "second refusal the run waits for the person"),
    (("vote", "votes", "voters", "quorum", "majority", "judges", "copies", "best_of"),
     "a routine takes no votes: one output for each item, checked against the step's contract"),
    (("steps", "routine", "routines", "spawn", "children", "sub_steps", "then", "after", "depends_on", "parallel"),
     "a routine is one level deep and runs in the order written: a step starts no routine and holds no steps of its own"),
)


def routine_problems(spec, where: str = "the routine") -> list:
    """Every way a routine's file is not a routine, in words: an unknown key (a guard, a loop, a vote and a deeper level each refused
    by name), a step that is neither a role with a skill nor a person's word, more than one step that runs once for each item, a
    person's step that is not the last, or bounds that are not the three a routine has. What its names refer to (the role, the skill)
    is checked by whoever reads the factory (the validator's `references` rule, the study tool when a run starts)."""
    if not isinstance(spec, dict):
        return [f"{where}: is a mapping with {', '.join(ROUTINE_KEYS)}"]

    def unknown(key, at: str, known: tuple, inside_a_step: bool) -> str:
        for names, why in ROUTINE_NOT:
            if str(key) in names and not (str(key) == "steps" and not inside_a_step):
                return f"{at}: `{key}`: {why}"
        return f"{at}: the key `{key}` is not one a routine has (known here: {', '.join(known)})"
    p = [unknown(k, where, ROUTINE_KEYS, False) for k in spec if k not in ROUTINE_KEYS]
    if not isinstance(spec.get("description"), str) or not spec["description"].strip():
        p.append(f"{where}: `description` says in a sentence what the routine is for")
    steps = spec.get("steps")
    if not isinstance(steps, list) or not steps:
        return p + [f"{where}: `steps` is a list of one step or more, in the order they run"]
    ids, each = [], []
    for n, s in enumerate(steps, 1):
        at = f"{where}, step {n}"
        if not isinstance(s, dict):
            p.append(f"{at}: is a mapping (id, role, skill, returns; or id and person)")
            continue
        p += [unknown(k, at, ROUTINE_STEP_KEYS, True) for k in s if k not in ROUTINE_STEP_KEYS]
        sid = s.get("id")
        if not isinstance(sid, str) or not ROUTINE_NAME.match(sid):
            p.append(f"{at}: `id` is a name (lower case words joined by hyphens)")
        elif sid in ids:
            p.append(f"{at}: the id `{sid}` is used twice")
        ids.append(sid)
        if "person" in s:
            if s["person"] not in ROUTINE_PEOPLE:
                p.append(f"{at}: `person` is one of {', '.join(ROUTINE_PEOPLE)}: whose word the run waits for")
            extra = [k for k in ("role", "skill", "for_each", "returns", "asks") if k in s]
            if extra:
                p.append(f"{at}: a person's step holds `id` and `person` and nothing else ({', '.join(extra)} given): the run only waits there, "
                         "and the person's word is recorded by the agent they tell, never by the routine")
            if n != len(steps):
                p.append(f"{at}: a person's step is the last step: the run waits there and ends on their word")
            continue
        for k in ("role", "skill", "returns"):
            if not isinstance(s.get(k), str) or not s[k].strip():
                p.append(f"{at}: `{k}` is required: a step is a role with a skill, and returns what the tool can check")
        if isinstance(s.get("returns"), str) and s["returns"] not in ROUTINE_RETURNS:
            p.append(f"{at}: `returns: {s['returns']}` is no contract the tool checks (known: {', '.join(ROUTINE_RETURNS)})")
        if "for_each" in s:
            each.append(n)
            if s["for_each"] not in ROUTINE_LISTS:
                p.append(f"{at}: `for_each: {s['for_each']}` is no list the tool draws (known: {', '.join(ROUTINE_LISTS)})")
        if "asks" in s and not (isinstance(s["asks"], list) and s["asks"] and all(isinstance(q, str) and q.strip() for q in s["asks"])):
            p.append(f"{at}: `asks` is a list of the pointed questions the step's brief carries, each a sentence")
    if len(each) > 1:
        p.append(f"{where}: steps {' and '.join(map(str, each))} each run once for each item of a list, and a routine has one such step: it is "
                 "one level deep")
    if each and each[0] == len(steps):
        p.append(f"{where}: the step that runs once for each item is the last: a step after it joins what the items returned")
    b = spec.get("bounds")
    if not isinstance(b, dict):
        return p + [f"{where}: `bounds` is required: {', '.join(ROUTINE_BOUND_KEYS)}"]
    p += [unknown(k, f"{where}, bounds", ROUTINE_BOUND_KEYS, False) for k in b if k not in ROUTINE_BOUND_KEYS]
    for k, what in (("items", "the most items the run may start"), ("at_once", "how many it may have out at once")):
        if not (isinstance(b.get(k), int) and not isinstance(b.get(k), bool) and b[k] >= 1):
            p.append(f"{where}, bounds: `{k}` is a whole number, one or more: {what}")
    if b.get("on_failure") not in ROUTINE_ON_FAILURE:
        p.append(f"{where}, bounds: `on_failure` is {ROUTINE_ON_FAILURE[0]}: after a second refusal the run waits for the person, and nothing else")
    return p


# ---------------------------------------------------------------- study designs (factory version 0.61.0)
# A study's design is data, not code: a small file of the factory, designs/<name>.yaml, or an item of the settings key `designs`
# (tools/settings.py), set in the group's layer or the study's. A plan names its design (`design: <name>`) and states its parts
# (`design_parts`); a plan that names none is checked as before. A design says (a) the parts a plan of it must state beyond the
# usual, each refused when missing or flagged for the person who approves the registration; (b) the cases its simulation study is
# expected to hold, by the names the output record gives in `computed_over`; (c) the field's words for the request to register and
# the result page. Its form is held here, by the study tool and by the validator alike.
# `study_kind` stays what it is: how a result is reported (a test or an estimate).
DESIGNS_FOLDER = "designs"
DESIGNS_KEY = "designs"  # the settings key a group's or a study's own designs are listed under
DESIGN_KEYS = ("description", "study_kinds", "parts", "cases", "words")
DESIGN_PART_KEYS = ("id", "asks", "form", "missing")
DESIGN_CASE_KEYS = ("id", "asks", "missing")
DESIGN_WORDS_KEYS = ("name", "request", "result_page")
DESIGN_PAGE_KEYS = ("supported", "refuted", "inconclusive", "estimate")  # the verdict's words on the result page, and an estimate's
# refused: the plan check refuses a plan without it; flagged: the request asks the person; either: stated or not by the design's own rule,
# which its part of the study tool holds (a part, not a case: the validation's requirement, stated by a plan that decides and by no estimate)
DESIGN_MISSING = ("refused", "flagged", "either")
DESIGN_FORMS = {"text": "words, a sentence or more", "list": "a list of one item or more, each words", "date": "a date, YYYY-MM-DD"}
DESIGN_STUDY_KINDS = ("confirmatory", "estimate", "system_trial")  # sf.py's STUDY_KINDS; its self-test holds the two to the same names
DESIGN_NAME = ROUTINE_NAME
DESIGN_PART_ID = re.compile(r"^[a-z][a-z0-9_]{0,39}$")
DESIGN_PARTS_MAX, DESIGN_CASES_MAX = 12, 8
DESIGN_WORD_BOUNDS = {"description": (3, 40), "asks": (2, 40), "name": (1, 6), "request": (5, 120), "verdict": (1, 12), "estimate": (3, 25)}


def design_name_words(n, bounds) -> bool:
    return isinstance(n, str) and bounds[0] <= len(n.split()) <= bounds[1]


def design_value_problem(form: str, v) -> str | None:
    """Why a value a plan gives a design's part is not of the part's form, in words; None when it is."""
    if form == "list":
        ok = isinstance(v, list) and bool(v) and all(isinstance(x, str) and x.strip() for x in v)
    elif form == "date":
        ok = isinstance(v, dt.date) or (isinstance(v, str) and bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", v.strip())))
        if ok and isinstance(v, str):
            try:
                dt.date.fromisoformat(v.strip())
            except ValueError:
                ok = False
    else:
        ok = isinstance(v, str) and bool(v.strip())
    return None if ok else DESIGN_FORMS.get(form, DESIGN_FORMS["text"])


def design_problems(spec, where: str = "the design", named: bool = False) -> list:
    """Every way a design is not one, in words: an unknown key, a part or a case without its id, its words or whether it is refused or
    flagged when missing, a part's form the tool does not know, words for the result page with a digit in them (the page's numbers are
    the output record's alone). A design in a file is named by its path, and one in the settings
    by its `name` (`named`)."""
    if not isinstance(spec, dict):
        return [f"{where}: is a mapping with {', '.join(DESIGN_KEYS)}" + (" and its `name`" if named else "")]
    spec = dict(spec)
    p = []
    if named:
        name = spec.pop("name", None)
        if not isinstance(name, str) or not DESIGN_NAME.match(name):
            p.append(f"{where}: `name` is the design's name, lower case words joined by hyphens (the plan's `design` names it)")
    elif "name" in spec:
        p.append(f"{where}: carries a `name`; a design in the factory is named by its file, and nothing in the file can change it")
        spec.pop("name")
    p += [f"{where}: the key `{k}` is not one a design has (known: {', '.join(DESIGN_KEYS)})" for k in spec if k not in DESIGN_KEYS]
    if not design_name_words(spec.get("description"), DESIGN_WORD_BOUNDS["description"]):
        p.append(f"{where}: `description` says in one sentence what kind of study this is "
                 f"({DESIGN_WORD_BOUNDS['description'][0]} to {DESIGN_WORD_BOUNDS['description'][1]} words)")
    kinds = spec.get("study_kinds")
    if kinds is not None and not (isinstance(kinds, list) and kinds and all(isinstance(k, str) and k in DESIGN_STUDY_KINDS for k in kinds) and len(set(kinds)) == len(kinds)):
        p.append(f"{where}: `study_kinds` is a list of the kinds of plan the design is for, each once ({', '.join(DESIGN_STUDY_KINDS)}); "
                 "left out, any")
    for key, keys, idrx, idwords, most in (("parts", DESIGN_PART_KEYS, DESIGN_PART_ID, "a key of the plan's `design_parts` (lower case "
                                            "letters, digits and _, starting with a letter)", DESIGN_PARTS_MAX),
                                           ("cases", DESIGN_CASE_KEYS, None, "the name of a case as the simulation study's output record "
                                            "gives it in `computed_over`", DESIGN_CASES_MAX)):
        items = spec.get(key, [])
        if not isinstance(items, list):
            p.append(f"{where}: `{key}` is a list (left out, none)")
            continue
        if len(items) > most:
            p.append(f"{where}: `{key}` holds {len(items)}, and a design holds at most {most}")
        seen = set()
        for n, it in enumerate(items, 1):
            at = f"{where}, {key[:-1]} {n}"
            if not isinstance(it, dict):
                p.append(f"{at}: is a mapping ({', '.join(keys)})")
                continue
            p += [f"{at}: the key `{k}` is not one a {key[:-1]} has (known: {', '.join(keys)})" for k in it if k not in keys]
            i = it.get("id")
            ok = isinstance(i, str) and (idrx.match(i) if idrx else (bool(i.strip()) and len(i) <= 60))
            if not ok:
                p.append(f"{at}: `id` is {idwords}")
            elif " ".join(str(i).casefold().split()) in seen:
                p.append(f"{at}: the id `{i}` is used twice")
            else:
                seen.add(" ".join(str(i).casefold().split()))
            if not design_name_words(it.get("asks"), DESIGN_WORD_BOUNDS["asks"]):
                p.append(f"{at}: `asks` says in words what the plan states (or what the case puts in), for the person who reads the request")
            allowed = DESIGN_MISSING if key == "parts" else DESIGN_MISSING[:2]
            if not isinstance(it.get("missing"), str) or it.get("missing") not in allowed:
                p.append(f"{at}: `missing` is refused (the tool refuses a plan without it) or flagged (the request asks the person)"
                         + (", or either (stated or not by the design's own rule, in its part of the study tool)" if key == "parts" else ""))
            if key == "parts" and (not isinstance(it.get("form", "text"), str) or it.get("form", "text") not in DESIGN_FORMS):
                p.append(f"{at}: `form` is one of {', '.join(DESIGN_FORMS)} (left out, text)")
    w = spec.get("words")
    if not isinstance(w, dict):
        p.append(f"{where}: `words` is a mapping: `name` (the design in a phrase), `request` (a paragraph for the request to register), "
                 "and `result_page` (optional)")
    else:
        p += [f"{where}, words: the key `{k}` is not one a design's words have (known: {', '.join(DESIGN_WORDS_KEYS)})" for k in w if k not in DESIGN_WORDS_KEYS]
        if not design_name_words(w.get("name"), DESIGN_WORD_BOUNDS["name"]):
            p.append(f"{where}, words: `name` is the design in a phrase, as a person says it (a validation)")
        if not design_name_words(w.get("request"), DESIGN_WORD_BOUNDS["request"]):
            p.append(f"{where}, words: `request` is a paragraph the request to register shows under the design's heading "
                     f"({DESIGN_WORD_BOUNDS['request'][0]} to {DESIGN_WORD_BOUNDS['request'][1]} words)")
        page = w.get("result_page", {})
        if not isinstance(page, dict):
            p.append(f"{where}, words: `result_page` is a mapping of {', '.join(DESIGN_PAGE_KEYS)}, each words")
        else:
            p += [f"{where}, words.result_page: the key `{k}` is not one the page reads (known: {', '.join(DESIGN_PAGE_KEYS)})" for k in page if k not in DESIGN_PAGE_KEYS]
            for k in DESIGN_PAGE_KEYS:
                if k not in page:
                    continue
                v = page[k]
                bounds = DESIGN_WORD_BOUNDS["estimate" if k == "estimate" else "verdict"]
                if not design_name_words(v, bounds):
                    p.append(f"{where}, words.result_page: `{k}` is words ({bounds[0]} to {bounds[1]})")
                elif re.search(r"\d", v):
                    p.append(f"{where}, words.result_page: `{k}` holds a digit, and every number on the result page is the output record's")
    return p
