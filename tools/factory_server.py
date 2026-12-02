#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml", "duckdb"]
# ///
"""factory_server: the factory, reached from Claude by a scientist's plain words.

It speaks the Model Context Protocol over standard input and output
(newline-delimited JSON-RPC 2.0, as wiki_server.py does) and reaches one or
several workspaces, each with its own factory where it holds one, given at
the start. Every tool is a thin wrapper over a command of this package, run
as a separate process from this package's own tools/ (never a workspace's),
so the server and the command line give the same answer; each result names
the command line that gives it. It runs no language model.

Read (write nothing):
  briefing         at the start of a conversation: what waits on this person, each
                   with its request's summary, to walk them through
  waiting          what waits on a person, across the workspaces (waiting.py); given a
                   person or the hub, the hub's combined list, filtered by that person's
                   GitHub login (hub.py waiting, reading what hub.py gather last wrote)
  status           where a study or an exploratory study stands (sf.py status, explore.py status)
  preliminary result             the latest preliminary result of an exploratory study: its summary block, its
                   reviews and their verdicts, and its standing
  figure           a figure, by the analysis or step that drew it and its checksum,
                   as a picture the client can show, with its caption; a
                   notebook's exported page as an HTML resource
  report           what a workspace did (report.py), Markdown or JSON
  fit_note         the fit note recorded at intake, or that there is none
  contribution     who did each step (sf.py or explore.py contribution --print-only)
  knowledge        search and read the wiki (wiki_server.py's own search and read)
  factory_summary  each workspace's definition: version, checksum, validity (check_factory.py)
Intake (write only where a tool of this package writes, and never over a file):
  submit_request      a request from factory/templates/request.md, in the person's words
  propose_held_out_data  held_out.py describe or propose, from metadata only
  start_exploration   explore.py start, with a declared held out and working data

Never a person's act. No tool records or prepares the decision, the registration,
the sign-off, a verification, a promotion, a change to the factory or
an unblinding of held-out data, and none acts as a `human:` or `platform:` actor;
none runs an analysis, a script or any other command. Where a person must act,
status and preliminary result return waiting.py's exact next step and the GitHub page to
open. The commands the server can run are the list ALLOW below, checked
before every run; the server opens no file outside its roots (the
workspaces, the wiki, the hub's hub.yaml, and this package's tools/ and
factory/), and refuses a path with `..`, a hidden part or a symbolic link
in it.

A hub (`--hub DIR`, a clone of a group's hub, tools/hub.py): `waiting` can
read its combined list, and, unless `--wiki` is given, the knowledge tool
searches the hub's knowledge base, in the folder its hub.yaml names.

Standings are as the command line gives them: the read commands get the
token variables the server was started with (GH_TOKEN, GITHUB_TOKEN,
SF_PLATFORM_TOKEN), so with a token an act is asked of GitHub now, and
without one the tools say what git shows and that an earlier answer is not
re-checked now. The intake commands get no token.

Why not the `mcp` package: this server starts itself clean (no PYTHON
variable, no user site, no start-up file), as every tool here does, and the
protocol it needs is four methods; the package would bring a stack of
dependencies into that clean start for no change in what it does.

Usage: factory_server.py --workspace DIR [--workspace DIR ...] [--wiki DIR] [--hub DIR]
       factory_server.py --selftest
"""
import sys

sys.dont_write_bytecode = True
# The clean start, the uv configuration guard and the source-only loader, held once in tools/_start.py and run from its
# source text before anything is imported (docs/WHAT-IS-ENFORCED.md, rows 1.19 and 1.34).
_start = __file__.replace("\\", "/").rpartition("/")[0] + "/_start.py"
exec(compile(open(_start, encoding="utf-8").read(), _start, "exec", dont_inherit=True), globals())

import argparse  # noqa: E402
import base64  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import shlex  # noqa: E402
import stat  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path, PurePosixPath  # noqa: E402

sys.dont_write_bytecode = True  # the server loads wiki_server.py and sandbox.py from beside it and leaves no bytecode folder

HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parent
PROTOCOL = "2024-11-05"
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
AGENT = re.compile(r"agent:[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
LOGIN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})")  # a GitHub login, as the hub's waiting list names people
TOKENS = ("GH_TOKEN", "GITHUB_TOKEN", "SF_PLATFORM_TOKEN")
PASSED_ON = ("PATH", "HOME", "USER", "LOGNAME", "LANG", "LC_ALL", "LC_CTYPE", "TZ", "TMPDIR", "TERM", "XDG_CACHE_HOME", "XDG_CONFIG_HOME",
             "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_RUNTIME_DIR", "XDG_CONFIG_DIRS", "XDG_DATA_DIRS", "SSL_CERT_FILE", "SSL_CERT_DIR",
             "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY", "http_proxy", "https_proxy", "no_proxy",
             "ssl_cert_file", "ssl_cert_dir", "requests_ca_bundle", "curl_ca_bundle", "SYSTEMROOT", "TEMP", "TMP", "USERPROFILE")
PICTURES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp"}
DRAWINGS = {".svg": "image/svg+xml", ".pdf": "application/pdf", ".html": "text/html"}  # .html: a notebook's exported page
MOST_BYTES = 10 * 1024 * 1024
NOT_A_FINDING = "nothing here is a finding unless a study's status says signed; a preliminary result is never a finding"

# Every command this server can run: (tool file in tools/, its command or None), the options it may be given as
# --name=value, the flags it may be given bare, and how many positional words (each an absolute path). Nothing else is
# run, and a list of words that does not fit its entry is refused before anything starts. `reads` commands get the
# token variables, so a standing is asked of GitHub as on the command line; the others get none.
ALLOW = {
    ("waiting.py", None): {"options": {"--workspace", "--factory"}, "flags": {"--json"}, "reads": True},
    ("report.py", None): {"options": {"--workspace", "--factory"}, "flags": {"--json"}, "reads": True},
    ("check_factory.py", None): {"options": {"--repository"}, "fixed": {"--repository": str(PACKAGE)}, "flags": {"--checksum"}, "positional": 1,
                                 "reads": True},
    ("sf.py", "status"): {"options": {"--study", "--factory"}, "reads": True},
    ("sf.py", "contribution"): {"options": {"--study", "--factory"}, "flags": {"--print-only"}, "required_flags": {"--print-only"}, "reads": True},
    ("explore.py", "status"): {"options": {"--exploration"}, "reads": True},
    ("explore.py", "contribution"): {"options": {"--exploration"}, "flags": {"--print-only"}, "required_flags": {"--print-only"}, "reads": True},
    ("held_out.py", "describe"): {"options": {"--csv", "--date-column", "--series-column", "--period", "--subject", "--what", "--release",
                                                "--cadence", "--stac", "--lat-column", "--lon-column", "--place", "--collection",
                                                "--license"}, "flags": {"--ndjson"}},
    ("held_out.py", "propose"): {"options": {"--metadata", "--kind", "--from", "--until", "--sites", "--regions", "--records", "--release", "--periods",
                                               "--fraction", "--draw-over", "--what", "--why", "--unfair", "--by", "--model", "--out", "--studies",
                                               "--drop-properties", "--bbox"}},
    ("hub.py", "waiting"): {"options": {"--hub", "--person"}, "flags": {"--json"}},
    ("explore.py", "start"): {"options": {"--exploration", "--by", "--model", "--id", "--question", "--request", "--subject", "--boundary-from",
                                          "--held-out-data-path", "--held-out-data", "--working", "--working-data", "--working-window",
                                          "--studies"}},
}
# What no entry may ever name: the acts by people, their verification, an unblinding, a promotion, a change to the
# definition, anything that runs a script, and every option that types a person's act or records the platform's.
FORBIDDEN_COMMANDS = {"record-registration", "record-sign-off", "register", "sign-off", "retry-unblinding", "decision", "told-the-agent", "verify-acts", "unblind", "record-retry", "promote", "log-change",
                      "run", "recheck", "test", "dry-run", "review", "preliminary-result", "end", "hand-over", "resolve", "close", "attach", "reveal",
                      "request-registration", "request-sign-off", "request-retry", "held-out-change", "reviewer", "ask-decision", "correct", "fit", "note", "choice",
                      "known", "read", "selftest", "update", "pin", "record", "init", "index"}
FORBIDDEN_OPTIONS = {"--local-practice", "--record-merge", "--platform-record", "--record-comment", "--author-permission", "--evidence",
                     "--nothing-held-out", "--seed-file", "--merge-commit", "--asked-by", "--cost", "--summary", "--html"}


class Refusal(Exception):
    """A call the server refuses before any command runs."""


def allowed(argv: list) -> str | None:
    """None when this list of words fits an entry of ALLOW, otherwise why not."""
    if not argv or not isinstance(argv[0], str):
        return "no tool named"
    tool, rest = argv[0], list(argv[1:])
    entry, cmd = ALLOW.get((tool, rest[0] if rest else None)), None
    if entry is not None and rest:
        cmd, rest = rest[0], rest[1:]
    else:
        entry = ALLOW.get((tool, None))
    if entry is None:
        return f"{tool} {cmd or (argv[1] if len(argv) > 1 else '')} is not a command this server runs".strip()
    if cmd in FORBIDDEN_COMMANDS:
        return f"{cmd} is never run by this server"
    positional, flags = 0, set()
    for w in rest:
        if not isinstance(w, str) or "\x00" in w:
            return "a word that is not text"
        if w.startswith("--"):
            name, eq, value = w.partition("=")
            if name in FORBIDDEN_OPTIONS:
                return f"{name} is never passed by this server"
            if eq:
                if name not in entry["options"]:
                    return f"{name} is not an option this server passes to {tool} {cmd or ''}".rstrip()
                if name == "--by" and not AGENT.fullmatch(value):
                    return "--by is always an agent's name (agent:<id>) here"
                if name in entry.get("fixed", {}) and value != entry["fixed"][name]:
                    return f"{name} is always {entry['fixed'][name]} here"
            elif name in entry.get("flags", set()):
                flags.add(name)
            else:
                return f"{w} is not a flag this server passes"
        elif w.startswith("/") and positional < entry.get("positional", 0):
            positional += 1
        else:
            return f"a bare word is not passed: {w[:40]}"
    if entry.get("required_flags", set()) - flags:
        return f"{tool} {cmd} runs here only with {', '.join(sorted(entry['required_flags']))}"
    return None


def environment(reads: bool) -> dict:
    env = {k: os.environ[k] for k in PASSED_ON if k in os.environ}
    env.update({k: v for k, v in os.environ.items() if k.startswith("UV_") and v.strip()})
    if reads:
        env.update({k: os.environ[k] for k in TOKENS if os.environ.get(k)})
    return env


def as_typed(argv: list) -> str:
    """The command line that gives the same answer, as a person would type it from the package's top."""
    return shlex.join(["uv", "run", f"tools/{argv[0]}", *argv[1:]])


def run_tool(argv: list, cwd: Path) -> dict:
    """Run one command of ALLOW from this package's own tools/, and nothing else. The only place the server starts a process."""
    why = allowed(argv)
    if why:
        raise Refusal(f"not on the server's allow list: {why}")
    entry = ALLOW.get((argv[0], argv[1] if len(argv) > 1 else None)) or ALLOW[(argv[0], None)]
    done = subprocess.run([sys.executable, str(HERE / argv[0]), *argv[1:]], cwd=str(cwd), env=environment(bool(entry.get("reads"))),
                          capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=900)
    stderr = "\n".join(ln for ln in done.stderr.splitlines() if not ln.startswith("warning: "))  # uv's own warnings are not an answer
    return {"command": as_typed(argv), "exit": done.returncode, "stdout": done.stdout, "stderr": stderr.strip()}


def audience_of(w) -> str:
    """One scientist or a group, for the words the briefing uses (common.audience): the setting `audience`, read through the layers of
    the settings (tools/settings.py), or the workspace's CODEOWNERS or hub.yaml."""
    got = settings_tool.resolve(Path(w.factory))
    said = None if got["problems"] else got["keys"]["audience"]["value"]
    return common.audience(w.root, said)


class Workspace:
    """A folder the server reaches. Its own factory (factory/) is used when it has one."""

    def __init__(self, folder: Path):
        self.root = Path(folder).resolve()
        self.name = self.root.name
        own = self.root / "factory"
        self.own_factory = (not own.is_symlink() and own.is_dir() and not (own / "factory.yaml").is_symlink()
                            and (own / "factory.yaml").is_file())
        self.factory = own if self.own_factory else (PACKAGE / "factory").resolve()


def inside(root: Path, rel, what: str) -> Path:
    """`rel` below `root`, refused with `..`, `.`, a hidden part, an absolute or home path, or a symbolic link on the way."""
    text = str(rel if rel is not None else "")
    if not text.strip() or "\x00" in text or "\\" in text or text.startswith(("/", "~")) or len(text) > 400:
        raise Refusal(f"{what} is a path below the workspace (or the wiki), such as explorations/EXPLORATION-1: {text[:60]!r}")
    parts = PurePosixPath(text).parts
    if any(p in ("..", ".") or p.startswith(".") for p in parts):
        raise Refusal(f"{what} may not hold `..`, `.` or a hidden part: {text[:60]!r}")
    cur = root
    for p in parts:
        cur = cur / p
        if cur.is_symlink():
            raise Refusal(f"{what} passes through a symbolic link ({p}); the server follows none")
    return cur


def read_bytes(root: Path, rel, what: str, most: int = MOST_BYTES) -> bytes:
    f = inside(root, rel, what)
    try:
        fd = os.open(f, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError:
        raise Refusal(f"{what} does not exist: {rel}")
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise Refusal(f"{what} is not a file: {rel}")
        if st.st_size > most:
            raise Refusal(f"{what} is larger than {most} bytes: {rel}")
        with os.fdopen(fd, "rb", closefd=False) as fh:
            return fh.read(most + 1)
    finally:
        os.close(fd)


def write_new(root: Path, rel: str, text: str, what: str) -> Path:
    """A new file below the workspace, never over one, never through a link."""
    f = inside(root, rel, what)
    parent = f.parent
    if not parent.is_dir():
        parent.mkdir(parents=True, exist_ok=True)
        inside(root, str(PurePosixPath(rel).parent), what)  # made, then checked again: no link on the way
    try:
        fd = os.open(f, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o644)
    except FileExistsError:
        raise Refusal(f"{rel} already exists: the server writes a new file and never over one")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(text)
    return f


def _source_module(name: str, path: Path):
    spec = _source_spec(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


common = _source_module("factory_server_common", HERE / "common.py")  # what the tools share: the code of a tree, the words inside an analysis
settings_tool = _source_module("factory_server_settings", HERE / "settings.py")  # the settings in layers (factory version 0.52.0)


# ---------------------------------------------------------------- the tools' schemas

def _s(desc: str) -> dict:
    return {"type": "string", "description": desc}


def _list(desc: str) -> dict:
    return {"type": "array", "items": {"type": "string"}, "description": desc}


WS = _s("the workspace by its folder's name, as factory_summary lists it; may be left out when the server reaches one")
WORK = _s("the study or exploratory study: studies/NAME, explorations/NAME, or NAME alone")
BY = _s("the agent that asks, as agent:<id>; recorded as the tools require. A human: or platform: name is refused")
MODEL = _s("the model the agent runs as, said truthfully; recorded, and proven by nothing")
REQUEST_FIELDS = {
    "what_i_want_to_know": "What I want to know", "the_thing": "The thing", "why_it_matters": "Why it matters",
    "difference_that_matters": "The difference that matters, and where it comes from", "already_looked_at": "What I have already looked at",
    "not_looked_at": "Data I have not looked at", "what_i_will_do": "What I will do with each answer", "by_when": "By when",
    "how_fooled": "How I expect it to be fooled", "what_i_bring": "What I can bring that an agent cannot", "who_is_on_it": "Who is on it",
    "what_i_want_back": "What I want back", "others_product": "Anyone else's product involved?"}
LIST_FIELDS = {"if_it_holds": "If it holds:", "if_it_does_not": "If it does not:", "if_it_cannot_tell": "If it cannot tell:"}


def _tool(name, desc, props, required=()):
    return {"name": name, "description": desc,
            "inputSchema": {"type": "object", "properties": props, "required": list(required), "additionalProperties": False}}


TOOLS = [
    _tool("waiting", "What waits on a person, or is stuck, across the workspaces, oldest first: what is wanted, since when, who acts, and the "
          "exact next step or the GitHub page to open (tools/waiting.py). Given a person or the hub, the hub's combined list across every "
          "member, as tools/hub.py gather last wrote it, with only what waits on that GitHub login (tools/hub.py waiting). Read-only.",
          {"workspace": WS, "format": {"type": "string", "enum": ["text", "json"], "description": "plain words (default) or JSON"},
           "person": _s("a GitHub login: the hub's combined list, only what waits on that person"),
           "hub": _s("the hub by its folder's name (the server's --hub): its combined list")}),
    _tool("briefing", "At the start of a conversation: what waits on this person, each with its summary (what they are "
          "deciding, the agent's recommendation as its view, what each answer leads to, what being wrong would cost), the GitHub page to "
          "open, and the agent's next step where an agent acts first, so Claude can walk them through it. From tools/waiting.py; read-only.",
          {"workspace": WS}),
    _tool("status", "Where a study or an exploratory study stands, as sf.py status or explore.py status says, with what waits on a person for it "
          "and the standing of its acts. Read-only.", {"workspace": WS, "path": WORK}, ["path"]),
    _tool("preliminary_result", "The latest preliminary result of an exploratory study: its summary block, its reviews and their verdicts (and whether each reviewed the preliminary result "
          "as it stands), its stage and decision, and what a person must do next. A preliminary result is never a finding. Read-only.",
          {"workspace": WS, "path": WORK}, ["path"]),
    _tool("figure", "A figure an analysis or a step kept, as a picture with its caption, given the analysis (A-003, or a study's test or dry run) "
          "and its sha256 (12 characters or more). With neither, the list of figures. Read-only.",
          {"workspace": WS, "path": WORK, "analysis": _s("the analysis or step that drew it"), "sha256": _s("the figure's checksum, or its first 12 or more characters")},
          ["path"]),
    _tool("report", "What a workspace's studies and exploratory studies did, by stage, outcome, time and model (tools/report.py). It ranks nothing "
          "by findings supported. Read-only.", {"workspace": WS, "format": {"type": "string", "enum": ["markdown", "json"]}}),
    _tool("fit_note", "The fit note written at intake for a study or exploratory study (how well it suits agents, a verdict, what it needs from a "
          "person), or that none was written. Advice; it blocks nothing. Read-only.", {"workspace": WS, "path": WORK}, ["path"]),
    _tool("contribution", "Who did each step of a study or exploratory study, from its logs, as a paragraph for a paper, and what the logs cannot "
          "show (contribution --print-only: no file is written). Read-only.", {"workspace": WS, "path": WORK}, ["path"]),
    _tool("knowledge", "Search the wiki (give query) or read a page (give page, and a section if you like), as the wiki server does: each page "
          "with who signed it, or NOT SIGNED. Read-only.",
          {"query": _s("the question or words to search by"), "limit": {"type": "integer", "description": "how many pages at most (default 8)"},
           "page": _s("a page's path below the wiki, as search returns it"), "section": _s("a heading of the page")}),
    _tool("factory_summary", "Each workspace's factory: which factory it uses, its version and checksum, and whether it is valid "
          "(tools/check_factory.py). Read-only.", {"workspace": WS}),
    _tool("submit_request", "Write a request, in the person's own words, from factory/templates/request.md into requests/NAME.md of a "
          "workspace. Refuses to write over a file. It starts nothing.",
          {"workspace": WS, "name": _s("the file's name, letters, digits, - and _ (requests/NAME.md)"), "by": BY, "model": MODEL,
           **{k: _s(f"the person's words for: {v}") for k, v in REQUEST_FIELDS.items() if k != "what_i_will_do"},
           **{k: _s(f"the person's words for: What I will do with each answer, {v}") for k, v in LIST_FIELDS.items()}},
          ["name", "what_i_want_to_know", "by", "model"]),
    _tool("propose_held_out_data", "From metadata only: describe a CSV file by its date column as a STAC Collection and Items (step "
          "describe; give stac, a new folder), or propose the held-out data that will check an idea from a STAC description (step propose: "
          "the next release, a later period, another site, or a random hold-out, drawn at the registration). Wraps tools/held_out.py; never "
          "unblinds held-out data.",
          {"workspace": WS, "step": {"type": "string", "enum": ["describe", "propose"]}, "by": BY, "model": MODEL,
           "csv": _s("describe: the data file below the workspace; only its date and series columns are read"),
           "date_column": _s("describe"), "series_column": _s("describe"), "period": _s("describe: year or month"),
           "subject": _s("describe: key=value,key=value"), "cadence": _s("describe: the release's cadence"),
           "metadata": _s("propose: the STAC description below the workspace (its collection.json)"),
           "kind": _s("propose: one of the kinds of tools/held_out.py (next-release, later-period, contrasting-conditions, another-site, "
                       "another-record, forecasts-scored-later, random)"), "from": _s("propose, a period's first day: YYYY-MM-DD"),
           "until": _s("propose, the end of that period"), "sites": _s("propose, another-site"), "regions": _s("propose, another-site"),
           "records": _s("propose, another-record: the series or release names, separated by commas"),
           "release": _s("the release's name"), "periods": {"type": "integer", "description": "propose, next-release"},
           "fraction": {"type": "number", "description": "propose, random"}, "draw_over": _s("propose, random: site or id"),
           "what": _s("exactly what data, in words"), "why": _s("propose: why it suits the question"),
           "unfair": _s("propose: what would make it unfair"), "out": _s("propose: the .yaml file to write, below the workspace"),
           "stac": _s("describe: a new folder below the workspace for the STAC Collection and Items"),
           "lat_column": _s("describe, stac"), "lon_column": _s("describe, stac"), "place": _s("describe, stac, with no position: global or none"),
           "collection": _s("describe, stac: the Collection's id"), "license": _s("describe, stac"),
           "ndjson": {"type": "boolean", "description": "describe, stac: the Items as one NDJSON file"},
           "drop_properties": _s("propose, STAC: fields left unread, by name"), "bbox": _s("propose, STAC: west,south,east,north")},
          ["step", "what"]),
    _tool("start_exploration", "Start an exploratory study (tools/explore.py start): the data held out first, exactly as its proposal of the held-out "
          "data says, and the working data the analyses may be given. It runs no analysis.",
          {"workspace": WS, "id": _s("the exploratory study's id; it goes in explorations/ID"), "question": _s("one sentence ending in a question mark"),
           "request": _s("the request file below the workspace, such as requests/NAME.md"),
           "held_out_data": _s("the proposal (propose_held_out_data) this start holds out, below the workspace: its kind, window, sites or release, "
                            "cut-off, subject and reason are what is held out"),
           "subject": _s("key=value,key=value, the proposal's own (it is checked against it)"),
           "held_out_data_path": _list("where held-out data would land, below the workspace"), "working": _s("what will be explored, in words"),
           "working_data": _list("files or folders below the workspace that hold the data to explore"), "working_window": _s("START:END"),
           "boundary_from": _list("wiki pages the boundary was read from, as knowledge returns them"), "by": BY, "model": MODEL},
          ["id", "question", "request", "held_out_data", "working", "working_data", "by", "model"]),
]
TOOL_NAMES = [t["name"] for t in TOOLS]


# ---------------------------------------------------------------- the server

class Server:
    def __init__(self, workspaces: list, wiki: Path | None, hub: Path | None = None):
        try:
            self.workspaces = [Workspace(w) for w in workspaces]
        except Refusal as r:
            raise SystemExit(f"factory_server: {r}")
        names = [w.name for w in self.workspaces]
        if not self.workspaces or len(set(names)) != len(names):
            raise SystemExit("factory_server: give each workspace once, with folders of different names (" + ", ".join(names) + ")")
        self.hub = None
        if hub is not None:
            self.hub, places = hub_places(Path(hub))
            wiki = places.get("knowledge") if wiki is None else wiki
        wiki = PACKAGE / "openwiki" if wiki is None else wiki
        self.wiki = Path(wiki).resolve() if wiki and Path(wiki).is_dir() else None
        self._wiki_server = None

    # -- choosing
    def ws(self, args: dict) -> Workspace:
        name = args.get("workspace")
        if name in (None, ""):
            if len(self.workspaces) == 1:
                return self.workspaces[0]
            raise Refusal("this server reaches several workspaces; say which: " + ", ".join(w.name for w in self.workspaces))
        for w in self.workspaces:
            if w.name == name:
                return w
        raise Refusal(f"no workspace named {str(name)[:40]!r}; this server reaches " + ", ".join(w.name for w in self.workspaces))

    def work(self, ws: Workspace, path) -> tuple:
        """(kind, folder, path from the workspace) of a study or exploratory study, refused unless it is one."""
        text = str(path or "").strip().rstrip("/")
        parts = PurePosixPath(text).parts if text else ()
        if len(parts) == 1:
            found = [k for k in ("studies", "explorations") if NAME.fullmatch(parts[0]) and (ws.root / k / parts[0]).is_dir()]
            if len(found) != 1:
                raise Refusal(f"{text[:40]!r} is not one study or exploratory study of {ws.name}; give studies/NAME or explorations/NAME")
            parts = (found[0], parts[0])
        if len(parts) != 2 or parts[0] not in ("studies", "explorations") or not NAME.fullmatch(parts[1]):
            raise Refusal(f"{text[:60]!r} is not studies/NAME or explorations/NAME")
        rel = f"{parts[0]}/{parts[1]}"
        d = inside(ws.root, rel, "the study or exploratory study")
        log = d / ("study-log.jsonl" if parts[0] == "studies" else "exploration-log.jsonl")
        if not d.is_dir() or log.is_symlink() or not log.is_file():
            raise Refusal(f"{rel} is not a study or exploratory study of {ws.name} (no log there)")
        return ("study" if parts[0] == "studies" else "exploration"), d, rel

    def events(self, ws: Workspace, rel: str, kind: str) -> list:
        raw = read_bytes(ws.root, f"{rel}/{'study-log.jsonl' if kind == 'study' else 'exploration-log.jsonl'}", "the log", 64 * MOST_BYTES)
        out = []
        for ln in raw.decode("utf-8", "replace").splitlines():
            try:
                e = json.loads(ln)
            except ValueError:
                continue
            if isinstance(e, dict) and isinstance(e.get("data"), dict):
                out.append(e)
        return out

    def waiting_for(self, ws: Workspace, rel: str | None = None) -> tuple:
        """(the run, the waiting JSON, the groups of `rel`) for one workspace."""
        r = run_tool(["waiting.py", f"--workspace={ws.root}", f"--factory={ws.factory}", "--json"], ws.root)
        try:
            w = json.loads(r["stdout"])
        except ValueError:
            return r, None, []
        return r, w, [g for g in w.get("groups", []) if rel is None or g.get("path") == rel]

    def hub_named(self, name) -> Path:
        if self.hub is None:
            raise Refusal("this server was started without a hub (--hub): the combined list and a person's part of it come from a hub")
        if name not in (None, "") and name != self.hub.name:
            raise Refusal(f"no hub named {str(name)[:40]!r}; this server reaches the hub {self.hub.name}")
        return self.hub

    # -- the read tools
    def t_waiting(self, a):
        if a.get("person") not in (None, "") or a.get("hub") not in (None, ""):
            hub = self.hub_named(a.get("hub"))
            person = a.get("person")
            if person not in (None, "") and not LOGIN.fullmatch(str(person)):
                raise Refusal("person is a GitHub login, such as example-scientist-a")
            r = run_tool(["hub.py", "waiting", f"--hub={hub}", *([f"--person={person}"] if person else []),
                          *(["--json"] if a.get("format") == "json" else [])], hub)
            return [r], {"say": "the hub's combined list, as `hub.py gather` last wrote it (its time is in the answer); each item says whom it "
                                "waits on and where that came from. No tool of this server makes a person's act."}
        chosen = [self.ws(a)] if a.get("workspace") else self.workspaces
        by_factory = {}
        for w in chosen:
            by_factory.setdefault(w.factory, []).append(w)
        runs = [run_tool(["waiting.py", *[f"--workspace={w.root}" for w in ws_], f"--factory={f}", *(["--json"] if a.get("format") == "json" else [])],
                         ws_[0].root) for f, ws_ in by_factory.items()]
        return runs, {"say": "each item says who acts and the next step; where people act, the GitHub page to open. No tool of this server "
                             "makes a person's act."}

    def t_briefing(self, a):
        """What waits on a person, each item with the summary of its request: the waiting list, read, trimmed to what a
        person acts on or is about to be asked (decision wanted, requests to approve, acts to verify), and nothing that is an act."""
        chosen = [self.ws(a)] if a.get("workspace") else self.workspaces
        runs, items, audiences = [], [], {}
        for w in chosen:
            r, got, groups = self.waiting_for(w)
            runs.append(r)
            one = audiences.setdefault(w.root.name, audience_of(w)) == "one-scientist"
            for g in groups:
                for i in g["items"]:
                    if i["who"] == "people" or i["what"].endswith(("-wanted", "-not-merged", "-not-checked")):
                        quiet = one and not i["what"].endswith("-not-checked")  # one scientist: no standing unless something does not check out
                        items.append({"workspace": w.root.name, "path": g["path"], "what": i["what"], "wanted": i["wanted"], "since": i["since"],
                                      "who": i["who"], "summary_part": (i.get("details") or {}).get("summary"),
                                      "open": i["next_step"].get("open"), "next_step": i["next_step"]["do"],
                                      **({} if quiet else {"standing": i.get("standing")})})
        items.sort(key=lambda i: (i["since"] is None, str(i["since"])))
        lone = bool(audiences) and set(audiences.values()) == {"one-scientist"}
        return runs, {"composed": True, "answer": {
            "how_to_use": "Start the conversation here. For each item, read its summary to the person in plain words, offer the "
                          "five-minute version (the request's EVIDENCE.md), answer their questions, and point them to where they act: the pull "
                          "request to approve, or, for a decision or a draft, telling you their answer, which you record in their words. Never "
                          "approve, merge or decide for them. Speak the scientist's words (docs/WORDS.md): register the plan, held-out data, "
                          "unblinding, preliminary result, is it worth testing?, simulation study, power, output record, sign-off and the responsible "
                          "scientist who signs off, the same words the commands and the record use. " + ("This repository is one scientist's: say \"approved by you\" for a verified "
                          "act and say nothing about standings, unless an item says something does not check out; then say its standing in "
                          "the tool's words." if lone else "Say each standing in the tool's words."),
            "audience": audiences, "waiting_on_a_person": items, "count": len(items),
            "says": "nothing here is a decision: what unblinds or uses up held-out data or signs off a finding is a person's approval; a steer "
                    "is the person's word to the agent, recorded as told"}}

    def t_status(self, a):
        ws = self.ws(a)
        kind, d, rel = self.work(ws, a.get("path"))
        r = run_tool(["sf.py", "status", f"--study={d}", f"--factory={ws.factory}"] if kind == "study"
                     else ["explore.py", "status", f"--exploration={d}"], ws.root)
        wr, w, groups = self.waiting_for(ws, rel)
        return [r], {"standings": (w or {}).get("standings", {}).get("words"), "where_a_person_acts": [i for g in groups for i in g["items"]],
                     "same_as_also": wr["command"], "says": NOT_A_FINDING}

    def t_preliminary_result(self, a):
        ws = self.ws(a)
        kind, d, rel = self.work(ws, a.get("path"))
        if kind != "exploration":
            raise Refusal("a preliminary result belongs to an exploratory study; a study has a plan and, after its unblinding, a finding (use status)")
        r = run_tool(["explore.py", "status", f"--exploration={d}"], ws.root)
        wr, w, groups = self.waiting_for(ws, rel)
        try:
            st = json.loads(r["stdout"])
        except ValueError:
            return [r], {}
        out = {"exploration": rel, "stage": st.get("stage"), "who": st.get("who"), "does": st.get("does")}
        sha = st.get("preliminary_result_json_sha256")
        if not sha:
            out["preliminary-result"] = "no preliminary result has been recorded in this exploratory study"
        else:
            preliminary_result_json = read_bytes(ws.root, f"{rel}/preliminary-result.json", "the preliminary result")
            md = read_bytes(ws.root, f"{rel}/preliminary-result.md", "the preliminary result's page").decode("utf-8", "replace")
            first = next((ln for ln in md.splitlines() if ln.startswith("**Exploring.**")), "")
            short, on = [], False
            for ln in md.splitlines():  # the block between "## In short" and the line that says the rest is the preliminary result in full
                if on and (ln.startswith("## ") or ln.startswith("The rest of this page")):
                    break
                if on:
                    short.append(ln)
                on = on or ln.strip() == "## In short"
            try:
                version = json.loads(preliminary_result_json).get("version")
            except ValueError:
                version = None
            ev = self.events(ws, rel, kind)
            reviews = []
            for e in ev:
                if e.get("kind") != "review.verdict":
                    continue
                v = e["data"]
                text = None
                if re.fullmatch(r"verdicts/[A-Za-z0-9][A-Za-z0-9_.-]*\.md", str(v.get("file") or "")):
                    kept = None
                    try:
                        b = read_bytes(ws.root, f"{rel}/{v['file']}", "a review")
                        kept = b.decode("utf-8", "replace") if hashlib.sha256(b).hexdigest() == v.get("sha") else None
                    except Refusal:
                        pass
                    text = kept if kept is not None else "the review file is missing or not the one recorded"
                reviews.append({"review": Path(str(v.get("file") or "")).stem, "by": e.get("actor"), "model_as_declared": e.get("model"),
                                "verdict": v.get("verdict"), "of_preliminary_result_version": v.get("of_preliminary_result_version"),
                                "of_the_preliminary_result_as_it_stands": v.get("of_preliminary_result_json_sha") == sha, "text": text})
            out.update({"preliminary-result": {"version": version, "preliminary_result_json_sha256": sha,
                                 "file_is_the_one_recorded": hashlib.sha256(preliminary_result_json).hexdigest() == sha,
                                 "first_line": first, "summary": "\n".join(short).strip(), "page": f"{rel}/preliminary-result.md"},
                        "reviews": reviews, "decision": st.get("decision"), "decisions_of": st.get("decisions_of", []),
                        "overclaiming": st.get("overclaiming", [])})
        out.update({"standings": (w or {}).get("standings", {}).get("words"), "where_a_person_acts": [i for g in groups for i in g["items"]],
                    "says": "a preliminary result is never a finding: it is tested on nothing until a confirmatory study unblinds the data held out"})
        return [r, wr], {"answer": out, "composed": True}

    def figures(self, ws: Workspace, rel: str, kind: str) -> list:
        figs = []
        for e in self.events(ws, rel, kind):
            d = e["data"]
            if kind == "exploration" and e.get("kind") == "analysis.run":
                for f in d.get("figures") or []:
                    if isinstance(f, dict):
                        figs.append({"analysis": d.get("id"), "file": f.get("file"), "sha256": f.get("sha256"),
                                     "caption": " ".join(str(d.get("why") or "").split())[:300]})
            elif kind == "study" and e.get("kind") == "study.started":
                for f in d.get("exploration_figures") or []:
                    if isinstance(f, dict):
                        figs.append({"analysis": f.get("analysis"), "file": f.get("file"), "sha256": f.get("sha256"), "caption": f.get("caption"),
                                     "drawn_by": f"the exploratory study's {f.get('analysis')}"})
            elif kind == "study" and isinstance(d.get("figures"), list):
                for f in d["figures"]:
                    if isinstance(f, dict) and f.get("sha256"):
                        figs.append({"analysis": d.get("id") or d.get("test"), "file": f.get("file"), "sha256": f.get("sha256"),
                                     "caption": f.get("shows"), "drawn_by": e.get("kind")})
        return figs

    def t_figure(self, a):
        ws = self.ws(a)
        kind, d, rel = self.work(ws, a.get("path"))
        figs = self.figures(ws, rel, kind)
        analysis, want = a.get("analysis"), str(a.get("sha256") or "").lower()
        if not analysis and not want:
            return [], {"answer": {"figures": figs, "say": "give analysis and sha256 to see one" if figs else "no figure was kept here"}, "composed": True}
        if not re.fullmatch(r"[0-9a-f]{12,64}", want):
            raise Refusal("sha256 is the figure's checksum, or its first 12 or more characters, as the list gives it")
        hit = [f for f in figs if f["analysis"] == analysis and str(f["sha256"]).startswith(want)]
        if len(hit) != 1:
            raise Refusal(f"no figure of {analysis} with that checksum in {rel}; the figures kept here: "
                          + ("; ".join(f"{f['analysis']} {str(f['sha256'])[:12]}" for f in figs) or "none"))
        f = hit[0]
        data = read_bytes(ws.root, f"{rel}/{f['file']}", "the figure")
        if hashlib.sha256(data).hexdigest() != f["sha256"]:
            raise Refusal(f"{f['file']} is not the picture that was kept (its checksum differs); nothing is shown")
        ext = Path(str(f["file"])).suffix.lower()
        words = (f"Figure from {f['analysis']} of {rel} (sha256 {f['sha256'][:12]}, checked now): {f['caption']}. Look at it yourself: "
                 "a caption says what the step meant to draw, not what the picture shows.")
        if ext in PICTURES:
            shown = {"type": "image", "data": base64.b64encode(data).decode(), "mimeType": PICTURES[ext]}
        elif ext in (".svg", ".html"):
            if ext == ".html":
                words += (" It is an interactive notebook page: open it in a browser; it loads marimo's page code from a public site, and "
                          "the outputs are inside the file. It is a second run of the notebook, as marimo draws its page: it may show what the "
                          "analysis never printed, so nothing on it is quotable.")
            shown = {"type": "resource", "resource": {"uri": f"factory://{ws.name}/{rel}/{f['file']}", "mimeType": DRAWINGS[ext],
                                                      "text": data.decode("utf-8", "replace")}}
        elif ext == ".pdf":
            shown = {"type": "resource", "resource": {"uri": f"factory://{ws.name}/{rel}/{f['file']}", "mimeType": DRAWINGS[ext],
                                                      "blob": base64.b64encode(data).decode()}}
        else:
            raise Refusal(f"{f['file']} is not a picture this server shows")
        return [], {"content": [{"type": "text", "text": words}, shown]}

    def t_report(self, a):
        ws = self.ws(a)
        return [run_tool(["report.py", f"--workspace={ws.root}", f"--factory={ws.factory}", *(["--json"] if a.get("format") == "json" else [])],
                         ws.root)], {}

    def t_fit_note(self, a):
        ws = self.ws(a)
        kind, d, rel = self.work(ws, a.get("path"))
        r = run_tool(["sf.py", "status", f"--study={d}", f"--factory={ws.factory}"] if kind == "study"
                     else ["explore.py", "status", f"--exploration={d}"], ws.root)
        try:
            words = json.loads(r["stdout"]).get("fit")
        except ValueError:
            return [r], {}
        fit = [e for e in self.events(ws, rel, kind) if e.get("kind") == "fit.noted"]
        note = ({k: v for k, v in fit[-1]["data"].items() if k != "way"} | {"noted_by": fit[-1].get("actor"), "model_as_declared": fit[-1].get("model"),
                                                                          "at": fit[-1].get("at")}) if fit else None
        return [r], {"answer": {"path": rel, "fit": words, "note_as_recorded": note,
                                "says": "a fit note is advice to the person and blocks nothing"}, "composed": True}

    def t_contribution(self, a):
        ws = self.ws(a)
        kind, d, rel = self.work(ws, a.get("path"))
        return [run_tool(["sf.py", "contribution", f"--study={d}", f"--factory={ws.factory}", "--print-only"] if kind == "study"
                         else ["explore.py", "contribution", f"--exploration={d}", "--print-only"], ws.root)], {}

    def t_knowledge(self, a):
        if self.wiki is None:
            raise Refusal("this server was started without a wiki (--wiki)")
        if self._wiki_server is None:
            self._wiki_server = _source_module("factory_server_wiki", HERE / "wiki_server.py")
        q, page = a.get("query"), a.get("page")
        if bool(q) == bool(page):
            raise Refusal("give query (to search) or page (to read), one of them")
        if q:
            text = self._wiki_server.search(self.wiki, str(q), a.get("limit") or 8)
            same = shlex.join(["uv", "run", "tools/knowledge.py", "about", "--question", str(q), "--wiki", str(self.wiki)])
        else:
            text = self._wiki_server.read(self.wiki, str(page), a.get("section"))
            same = "the wiki server's openwiki_read (tools/wiki_server.py)"
        return [], {"content": [{"type": "text", "text": text}, {"type": "text", "text": json.dumps({"same_as": same}, indent=1)}]}

    def t_factory_summary(self, a):
        chosen = [self.ws(a)] if a.get("workspace") else self.workspaces
        runs, out = [], []
        for w in chosen:
            v = run_tool(["check_factory.py", str(w.factory), f"--repository={PACKAGE}"], w.root)
            c = run_tool(["check_factory.py", str(w.factory), f"--repository={PACKAGE}", "--checksum"], w.root)
            runs += [v, c]
            try:
                stamp = json.loads(c["stdout"])
            except ValueError:
                stamp = {"not read": c["stdout"].strip()[-300:]}
            last = next((ln for ln in reversed(v["stdout"].splitlines()) if ln.startswith("check-factory: ")), "")
            out.append({"workspace": w.name, "definition": str(w.factory), "the_workspace_s_own": w.own_factory,
                        "name": stamp.get("name"), "version": stamp.get("version"), "sha256": stamp.get("sha256"), "files": stamp.get("files"),
                        "validity": last.removeprefix("check-factory: "), "problems": [ln for ln in v["stdout"].splitlines()
                                                                                       if ln.startswith("check-factory: ") and ln != last
                                                                                       and "cannot check" not in ln]})
        return runs, {"answer": {"factories": out, "tools": f"every command runs from {HERE}, this server's own tools, never a workspace's; a factory is validated against them"},
                      "composed": True}

    # -- the intake tools
    def agent(self, a) -> tuple:
        by, model = str(a.get("by") or ""), str(a.get("model") or "")
        if not AGENT.fullmatch(by):
            raise Refusal("`by` is an agent's name, agent:<id>. A person's acts (human:) and the platform's (platform:) are never made here: "
                          "a person acts on GitHub")
        if not model.strip() or len(model) > 200 or any(c in model for c in "\x00\n\r"):
            raise Refusal("`model` is the model the agent runs as, one line, said truthfully")
        return by, model

    def t_submit_request(self, a):
        ws = self.ws(a)
        by, model = self.agent(a)
        name = str(a.get("name") or "")
        if not NAME.fullmatch(name):
            raise Refusal("name is letters, digits, - and _ (it becomes requests/NAME.md)")
        if not str(a.get("what_i_want_to_know") or "").strip():
            raise Refusal("what_i_want_to_know is the one line a request cannot be without")
        root = ws.factory.parent if ws.own_factory else PACKAGE
        template = read_bytes(root, "factory/templates/request.md", "the request template").decode("utf-8")
        labels = {v: k for k, v in REQUEST_FIELDS.items()}
        items = {v: k for k, v in LIST_FIELDS.items()}
        out, seen = [], set()
        for ln in template.splitlines():
            m = re.match(r"^\*\*(.+?)\*\*", ln)
            li = re.match(r"^- (If [^:]+:)", ln)
            if ln.startswith("*") and not m:
                continue  # the template's guidance in italics is for whoever fills it in
            if m:
                label = m.group(1).rstrip(".") if not m.group(1).endswith("?") else m.group(1)
                if label not in labels:
                    raise Refusal(f"the template has a field this server does not know ({label}); nothing is written")
                seen.add(labels[label])
                answer = " ".join(str(a.get(labels[label]) or "").split()) if labels[label] != "what_i_will_do" else ""
                out.append(f"**{label if label.endswith('?') else label + '.'}**" + (f" {answer}" if answer else ""))
            elif li and li.group(1) in items:
                answer = " ".join(str(a.get(items[li.group(1)]) or "").split())
                out.append(f"- {li.group(1)}" + (f" {answer}" if answer else ""))
            else:
                out.append(ln)
        if seen != set(REQUEST_FIELDS):
            raise Refusal("the template does not have the fields this server knows; nothing is written")
        when = common.now()
        text = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).rstrip() + (
            f"\n\n*Written at {when} by tools/factory_server.py from the template, in the words a person gave {by} (model {model}, as "
            "declared). Nothing is started: a study or an exploratory study binds this file by checksum when it starts.*\n")
        rel = f"requests/{name}.md"
        write_new(ws.root, rel, text, "the request")
        return [], {"answer": {"written": rel, "workspace": ws.name, "sha256": hashlib.sha256(text.encode()).hexdigest(),
                               "next": "start_exploration with request " + rel + ", or a study by sf.py start --request (an agent's step)",
                               "text": text}, "composed": True}

    def t_propose_held_out_data(self, a):
        ws = self.ws(a)
        step = a.get("step")
        out = str(a.get("out") or "")
        if step == "describe":
            if out or not a.get("stac"):
                raise Refusal("describe writes a STAC description into a new folder below the workspace: give stac, and no out")
            if inside(ws.root, a["stac"], "stac").exists():
                raise Refusal(f"{a['stac']} already exists: a description is written into a new folder, never over one")
        else:
            if not out.endswith((".yaml", ".yml")):
                raise Refusal("out is a .yaml file below the workspace")
            if inside(ws.root, out, "out").exists():
                raise Refusal(f"{out} already exists: a proposal is written once, never over")
        argv = []
        if step == "describe":
            for k in ("csv", "date_column", "subject"):
                if not a.get(k):
                    raise Refusal(f"describe needs {k}")
            argv = ["held_out.py", "describe", f"--csv={inside(ws.root, a['csv'], 'csv')}", f"--date-column={a['date_column']}",
                    f"--subject={a['subject']}", f"--what={a['what']}"]
            argv += [f"--stac={inside(ws.root, a['stac'], 'stac')}"]
            argv += [f"--{k.replace('_', '-')}={a[k]}" for k in ("series_column", "period", "release", "cadence", "lat_column", "lon_column",
                                                                  "place", "collection", "license") if a.get(k) not in (None, "")]
            argv += ["--ndjson"] if a.get("ndjson") is True else []
        elif step == "propose":
            by, model = self.agent(a)
            for k in ("metadata", "kind", "why", "unfair"):
                if not a.get(k):
                    raise Refusal(f"propose needs {k}")
            argv = ["held_out.py", "propose", f"--metadata={inside(ws.root, a['metadata'], 'metadata')}", f"--kind={a['kind']}",
                    f"--what={a['what']}", f"--why={a['why']}", f"--unfair={a['unfair']}", f"--by={by}", f"--model={model}",
                    f"--out={inside(ws.root, out, 'out')}", f"--studies={ws.root / 'studies'}"]
            argv += [f"--{k.replace('_', '-')}={a[k]}" for k in ("from", "until", "sites", "regions", "records", "release", "periods", "fraction", "draw_over",
                                                                  "drop_properties", "bbox") if a.get(k) not in (None, "")]
        else:
            raise Refusal("step is describe or propose")
        return [run_tool(argv, ws.root)], {"says": "from metadata only: the tool reads one STAC description (or, to describe, one CSV file's "
                                                   "date, series and position columns) and opens no held-out data"}

    def t_start_exploration(self, a):
        ws = self.ws(a)
        by, model = self.agent(a)
        xid = str(a.get("id") or "")
        if not NAME.fullmatch(xid):
            raise Refusal("id is letters, digits, - and _")
        x = inside(ws.root, f"explorations/{xid}", "the exploratory study")
        if (x / "exploration-log.jsonl").exists() or (x.exists() and not x.is_dir()):
            raise Refusal(f"explorations/{xid} is already started: an exploratory study is started once")
        if not a.get("held_out_data"):
            raise Refusal("an exploratory study started here holds out a proposal of the held-out data (held_out_data, from propose_held_out_data) "
                          "before anything is looked at")
        working = a.get("working_data") or []
        if not working:
            raise Refusal("working_data names the data the analyses may be given")
        argv = ["explore.py", "start", f"--exploration={x}", f"--by={by}", f"--model={model}", f"--id={xid}", f"--question={a['question']}",
                f"--request={inside(ws.root, a['request'], 'request')}", f"--working={a['working']}", f"--studies={ws.root / 'studies'}"]
        if a.get("subject"):
            argv.append(f"--subject={a['subject']}")
        argv += [f"--working-data={inside(ws.root, p, 'working_data')}" for p in working]
        argv += [f"--held-out-data-path={inside(ws.root, p, 'held_out_data_path')}" for p in a.get("held_out_data_path") or []]
        argv.append(f"--held-out-data={inside(ws.root, a['held_out_data'], 'held_out_data')}")
        for page in a.get("boundary_from") or []:
            if self.wiki is None:
                raise Refusal("boundary_from names wiki pages, and this server was started without a wiki")
            f = inside(self.wiki, page, "boundary_from")
            if not f.is_file() or f.suffix != ".md":
                raise Refusal(f"no such page in the wiki: {page}")
            argv.append(f"--boundary-from={f}")
        argv += [f"--{k.replace('_', '-')}={a[k]}" for k in ("working_window",) if a.get(k) not in (None, "")]
        return [run_tool(argv, ws.root)], {"says": "started: from here the tool refuses an analysis that names what was held out. The analyses, the "
                                                   "preliminary result and its review are the agents' work through the tools; the decision is a person's, on GitHub"}

    # -- the protocol
    def call(self, name: str, args: dict) -> dict:
        tool = next((t for t in TOOLS if t["name"] == name), None)
        schema = tool["inputSchema"]
        unknown = sorted(set(args) - set(schema["properties"]))
        if unknown:
            raise Refusal(f"{name} takes no argument named {', '.join(unknown)[:80]}")
        missing = [k for k in schema["required"] if args.get(k) in (None, "", [])]
        if missing:
            raise Refusal(f"{name} needs {', '.join(missing)}")
        for k, v in args.items():
            want = schema["properties"][k]
            ok = (isinstance(v, str) if want["type"] == "string" else isinstance(v, int) and not isinstance(v, bool) if want["type"] == "integer"
                  else isinstance(v, (int, float)) and not isinstance(v, bool) if want["type"] == "number"
                  else isinstance(v, list) and all(isinstance(i, str) for i in v) if want["type"] == "array"
                  else isinstance(v, bool) if want["type"] == "boolean" else False)
            if not ok or "\x00" in json.dumps(v):
                raise Refusal(f"{k} is {'a list of strings' if want['type'] == 'array' else 'a ' + want['type']}")
            if "enum" in want and v not in want["enum"]:
                raise Refusal(f"{k} is one of {', '.join(want['enum'])}")
        runs, extra = getattr(self, "t_" + name)(args)
        if "content" in extra:
            return {"content": extra["content"], "isError": False}
        failed = [r for r in runs if r["exit"] != 0]
        frame = {"tool": name, "same_as": [r["command"] for r in runs], **{k: v for k, v in extra.items() if k not in ("answer", "composed")}}
        if failed:
            frame["refused"] = failed[0]["stderr"] or failed[0]["stdout"][-2000:]
            frame["exit"] = failed[0]["exit"]
        if extra.get("composed"):
            doc = {**extra["answer"], **({"refused": frame["refused"]} if failed else {}), "same_as": frame["same_as"]}
            return {"content": [{"type": "text", "text": json.dumps(doc, indent=1)}], "isError": bool(failed)}
        main = runs[0]["stdout"] if len(runs) == 1 else "\n".join(r["stdout"] for r in runs)
        try:
            frame["answer"] = json.loads(main) if len(runs) == 1 else [json.loads(r["stdout"]) for r in runs]
            return {"content": [{"type": "text", "text": json.dumps(frame, indent=1)}], "isError": bool(failed)}
        except ValueError:
            return {"content": [{"type": "text", "text": main if main.strip() else (frame.get("refused") or "")},
                                {"type": "text", "text": json.dumps(frame, indent=1)}], "isError": bool(failed)}

    def answer(self, msg: dict) -> dict | None:
        mid, method, params = msg.get("id"), msg.get("method"), msg.get("params") or {}
        if mid is None:
            return None
        if method == "initialize":
            result = {"protocolVersion": PROTOCOL, "capabilities": {"tools": {}},
                      "serverInfo": {"name": "science-factory", "version": "0.1.0"},
                      "instructions": "Read tools and three intake tools of a science factory. At the start of a conversation call "
                                      "`briefing`: it gives what waits on this person, each with its summary, so you can walk "
                                      "them through it. None makes a person's act (the decision, the registration, the sign-off, a retry, an "
                                      "acceptance): where a person acts, the result gives the GitHub page. Say a standing in the tool's words, "
                                      "and never call a preliminary result a finding."}
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            name, args = params.get("name"), params.get("arguments") or {}
            if name not in TOOL_NAMES:
                return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": f"no such tool: {str(name)[:60]}. This server has "
                        + ", ".join(TOOL_NAMES) + "; none makes a person's act, unblinds held-out data, changes the factory or runs a command"}}
            if not isinstance(args, dict):
                return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": "arguments are an object"}}
            try:
                result = self.call(name, args)
            except Refusal as r:
                result = {"content": [{"type": "text", "text": f"REFUSED by the factory server: {r}"}], "isError": True}
            except subprocess.TimeoutExpired:
                result = {"content": [{"type": "text", "text": "the command took longer than the server waits (900 seconds)"}], "isError": True}
        else:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method not found: {method}"}}
        return {"jsonrpc": "2.0", "id": mid, "result": result}

    def serve(self, stdin=None, stdout=None) -> int:
        stdin, stdout = stdin or sys.stdin, stdout or sys.stdout
        for line in stdin:
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except ValueError:
                reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
            else:
                reply = self.answer(msg) if isinstance(msg, dict) else None
            if reply is not None:
                stdout.write(json.dumps(reply) + "\n")
                stdout.flush()
        return 0


def refuse_inside_an_analysis() -> None:
    sandbox = _source_module("factory_server_sandbox", HERE / "sandbox.py")
    why = common.inside_an_analysis(sandbox, "; a script the tools run does not start this server", start="factory_server:")
    if why:
        raise SystemExit(why)


def hub_places(hub: Path) -> tuple:
    """(the hub's folder, {knowledge: a folder of the hub}) from its hub.yaml; a place in another repository is left out."""
    import yaml
    hub = Path(hub).resolve()
    f = hub / "hub.yaml"
    if f.is_symlink() or not f.is_file():
        raise SystemExit(f"factory_server: {hub} is not a hub (no hub.yaml there)")
    try:
        m = yaml.safe_load(f.read_text()) or {}
    except yaml.YAMLError as e:
        raise SystemExit(f"factory_server: {f} is not YAML ({e})")
    out = {}
    for what in ("knowledge",):
        raw = str((m if isinstance(m, dict) else {}).get(what) or what)
        if ":" in raw:
            continue
        try:
            out[what] = inside(hub, raw, f"the hub's {what}")
        except Refusal as r:
            raise SystemExit(f"factory_server: {r}")
    return hub, out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    ap.add_argument("--workspace", action="append", type=Path, default=None, help="a workspace (studies/, explorations/); repeatable")
    ap.add_argument("--wiki", type=Path, default=None, help="the wiki the knowledge tool searches (default: the hub's knowledge base, or openwiki/)")
    ap.add_argument("--hub", type=Path, default=None, help="a clone of the group's hub: its combined waiting list and knowledge base")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    refuse_inside_an_analysis()
    if any(not Path(w).is_dir() for w in a.workspace or []) or not a.workspace:
        print("factory_server: each --workspace is a folder, and at least one is given", file=sys.stderr)
        return 2
    return Server(a.workspace, a.wiki, a.hub).serve()


def selftest(*args, **kwargs) -> int:
    """The tool tests itself: tools/selftests/factory_server.py, run from its source text in this tool's own globals."""
    return _selftests()["selftest"](*args, **kwargs)


if __name__ == "__main__":
    sys.exit(main())
