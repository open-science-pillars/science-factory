#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml", "pystac[validation]", "duckdb"]
# ///
"""hub: one view across the study repositories of a group that shares one factory.

A hub is a git repository of its own, kept by a group of scientists who
share one factory and work in several study repositories (its members). It
holds `hub.yaml` (the group, the factory they share and its version, the
members and the people who work in each), the group's knowledge base (a
wiki in the OpenWiki layout), the registry of openings (a static STAC
catalog, `tools/openings.py`) and the catalog of findings (a static STAC
catalog of signed findings), and its workflows rebuild one combined page
for GitHub Pages. It keeps no studies. This tool runs no language model.

Commands.

  init          write a hub's skeleton into an empty folder: hub.yaml, a README for
                the group, .github/ workflows and CODEOWNERS from the templates in
                factory/harnesses/github/hub/, the knowledge base, the registry and
                the catalog, and a copy of tools/ and factory/ for its workflows
  check         validate hub.yaml (unknown keys refused), read every member's pin
                and list the versions side by side, naming a member behind the
                shared version and a member that names only one person; valid
                (exit 0), invalid (exit 1) or not validated (exit 2: a member could
                not be read), which is never a pass
  gather        read each member's report and waiting list (report.json and
                waiting.json on its branch factory-status, written by its own
                workflows), and write one combined report and one combined waiting
                list: Markdown, one self-contained page (--html), JSON (--json)
  waiting       the combined waiting list, filtered by person (--person LOGIN)
  where         the folder of the hub's knowledge base, registry or catalog
  member-status in a member repository: write report.json or waiting.json, as the
                member's workflows put them on the branch factory-status
  add-finding   in a member's workflow: write a signed finding whose acts GitHub
                confirms now into the hub's catalog, on a branch, for a pull request
  findings      list and search the catalog (by data, period, verdict, member),
                check it (STAC, checksums, nothing practice or unverified), or write
                its stac-geoparquet index (generated, never the record)
  selftest      the tool tests itself, with members as local git repositories and a
                stand-in for GitHub on the loopback address

How a member is read. A member is read from a local clone when one is named
(`--member-clone owner/name=DIR`). Otherwise a public member is read with
no token, from GitHub's raw files (raw.githubusercontent.com), and a
private one through GitHub's contents API (api.github.com) with a token
from the environment (SF_HUB_TOKEN, then GH_TOKEN, then GITHUB_TOKEN): a
fine-grained token or a GitHub App installation token with read access to
Contents (and Pull requests, which this tool does not use), for those
repositories only. The token is sent to api.github.com only, never to a
public member's raw files, never written anywhere, and its variable's name
is the only thing about it the output says. `--github-at http://127.0.0.1:PORT`
reads from a stand-in for GitHub on the loopback address instead (the
self-tests and the example), and the output says so. A member that cannot
be read is never left out: it is listed with why.

What a member publishes. Its report workflow and its waiting workflow
(factory/harnesses/github/report.workflow.yml, waiting.workflow.yml) write
report.json and waiting.json (`member-status`) on a branch of their own,
`factory-status`: a branch nobody merges, so the files are rewritten each
run without a pull request, without a release piling up assets, and
without the workflow bypassing the protected branch; the hub reads them by
name. Its pin (factory-pin.yaml) and its CODEOWNERS are read from its
protected branch.

Usage:
  hub.py init --hub DIR --name NAME [--steward LOGIN ...] [--member OWNER/NAME=VISIBILITY:LOGIN,LOGIN ...] [--page public|private]
  hub.py check --hub DIR [--member-clone OWNER/NAME=DIR ...] [--github-at URL] [--json]
  hub.py gather --hub DIR [--member-clone ...] [--github-at URL] [--out DIR] [--html FILE] [--json] [--show-private]
  hub.py waiting --hub DIR [--person LOGIN] [--from FILE] [--json]
  hub.py where --hub DIR --what knowledge|openings|findings
  hub.py member-status --kind report|waiting --workspace DIR --out FILE [--repository OWNER/NAME] [--assignees FILE]
  hub.py add-finding --hub DIR --member OWNER/NAME --study DIR --by platform:github [--branch NAME]
  hub.py findings list|check|index --hub DIR [--data ITEM] [--period START:END] [--verdict WORD] [--member OWNER/NAME] [--json] [--out FILE]
  hub.py selftest

The JSON shapes:
  member-status, schema science-factory/member-status/v1:
    {"schema", "kind": "report"|"waiting", "made_at", "repository", "from_commit", "factory": {"version", "definition_sha256"},
     "body": the report (science-factory/report/v1) or the waiting list (science-factory/waiting/v1),
     "assignees": {issue number: [login]} (waiting only)}
  gather --json, {"report": ..., "waiting": ...}:
    report, schema science-factory/hub-report/v1:
      {"schema", "made_at", "hub": {"name", "factory": {"source", "version"}, "page"}, "why_no_score", "privacy",
       "read": [member read], "not_read": [{"member", "visibility", "how", "why": [reason]}],
       "members": [{"member", "visibility", "shown", "definition", "totals", "work": [{"path", "kind", "stage", "outcome",
                    "waiting_on_a_person_seconds"}]}],
       "totals": {"members_shown", "studies", "explorations", "by_stage", "by_outcome", "waiting_on_a_person_seconds"}}
    a member read: {"member", "visibility", "how", "read_at", "report_made_at", "waiting_asked_at", "from_commit",
                    "pin": {"version", "commit"} or null, "codeowners": bool, "shown", "missing": [what]}
    waiting, schema science-factory/hub-waiting/v1:
      {"schema", "made_at", "hub", "privacy", "read", "not_read", "person": login or null,
       "groups": [{"member", "workspace", "kind", "id", "path", "stage", "outcome", "tracking_issue",
                   "items": [a member's item, with "waits_on": [login], "waits_on_from": words]}],
       "people": {login: items}, "counts": {"groups", "items", "by_what"}, "says"}
  check --json, schema science-factory/hub-check/v1:
    {"schema", "hub", "result": "valid"|"invalid"|"not validated", "problems", "warnings",
     "versions": [{"member", "pinned", "commit", "shared", "relation": "same"|"behind"|"ahead"|"cannot be read"}], "members": [member read]}
  findings list --json: [{"id", "member", "study", "datetime", "verdict", "question", "window", "data", "href"}]
"""
import sys

sys.dont_write_bytecode = True
if __name__ == "__main__" and not (sys.flags.isolated and sys.flags.no_site and "sf-no-bytecode" in str(sys.pycache_prefix)):
    # A clean start, as in the other tools: run again in a Python that reads no PYTHON variable, no user site and no
    # start-up file. What a hostile environment ran before this line has already run (docs/WHAT-IS-ENFORCED.md).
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
    import os
    import sysconfig
    _env = os.path.dirname(os.path.dirname(os.path.abspath(sys.executable)))
    _lib = ([os.path.join(_env, "lib", f"python{sys.version_info.major}.{sys.version_info.minor}", "site-packages"),
             os.path.join(_env, "Lib", "site-packages")] if os.path.isfile(os.path.join(_env, "pyvenv.cfg"))
            else [sysconfig.get_paths()["purelib"], sysconfig.get_paths()["platlib"]])
    sys.path += [p for p in dict.fromkeys(_lib) if os.path.isdir(p) and p not in sys.path]
if __name__ == "__main__" and not sys.flags.safe_path and sys.path:
    _own = __file__.replace("\\", "/").rpartition("/")[0]
    del sys.path[0]
    sys.path[:] = [p for p in sys.path if p != _own]

import argparse  # noqa: E402
import contextlib  # noqa: E402
import datetime as dt  # noqa: E402
import html  # noqa: E402
import importlib.machinery  # noqa: E402
import importlib.util  # noqa: E402
import io  # noqa: E402
import ipaddress  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import urllib.error  # noqa: E402
import urllib.parse  # noqa: E402
import urllib.request  # noqa: E402
from pathlib import Path, PurePosixPath  # noqa: E402

import yaml  # noqa: E402


class _SourceOnly(importlib.machinery.SourceFileLoader):
    """A module of this factory is loaded from its source text, compiled here, and never from cached bytecode beside it."""

    def get_code(self, fullname):
        return compile(self.get_data(self.path), self.path, "exec", dont_inherit=True)


HERE = Path(__file__).resolve().parent


def neighbour(name: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py", loader=_SourceOnly(name, str(HERE / f"{name}.py")))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
    return sys.modules[name]


waiting_tool = neighbour("waiting")  # it loads the exploring tool, which loads the study tool: one copy of each
explore, sf = waiting_tool.explore, waiting_tool.sf
report_tool = neighbour("report")
openings = neighbour("openings")
st = openings.st
Refused = sf.Refused

HUB_SCHEMA = "science-factory/hub/v1"
STATUS_SCHEMA = "science-factory/member-status/v1"
REPORT_SCHEMA = "science-factory/hub-report/v1"
WAITING_SCHEMA = "science-factory/hub-waiting/v1"
CHECK_SCHEMA = "science-factory/hub-check/v1"
STATUS_BRANCH = "factory-status"
TOKEN_VARS = ("SF_HUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")
RAW, API = "https://raw.githubusercontent.com", "https://api.github.com"
REPO = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9._-]{1,100}")
LOGIN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})")
HUB_KEYS = ("schema", "name", "about", "factory", "page", "stewards", "members", "knowledge", "openings", "findings")
FACTORY_KEYS = ("source", "version", "commit")
MEMBER_KEYS = ("repository", "visibility", "people", "branch", "about")
PLACES = {"knowledge": "knowledge", "openings": "openings", "findings": "findings"}
TEMPLATES = sf.FACTORY / "harnesses" / "github" / "hub"
VIEW = "view"  # where gather writes, inside the hub, by default; the hub's .gitignore leaves it out of git
MOST = 20 * 1024 * 1024
FINDINGS_ID = "science-factory-findings"
CODEOWNERS_AT = (".github/CODEOWNERS", "CODEOWNERS", "docs/CODEOWNERS")
PRIVACY = {"public": ("This page is public: anyone with its address can read it. It shows each public member's studies and explorations, "
                      "their stages, the time each waited on a person and, once fresh data was opened, the outcome. A private member is "
                      "read and listed, and what it holds is not shown here (hub.yaml says `page: public`)."),
           "private": ("hub.yaml says `page: private`: this page shows every member, private ones included, outcomes included. Publish it "
                       "only where its readers may see all of them (Pages with access control, or not at all).")}
SAYS = ("Gathered from each member's own report and waiting list, as its workflows wrote them; nothing here is decided or ranked. "
        "A standing is what the member's workflow was told when it ran, and is not asked of GitHub again here.")


def now() -> str:
    return sf.now()


# ---------------------------------------------------------------- the manifest
def place_of(hub: Path, m: dict, what: str) -> dict:
    """Where the knowledge base, the registry or the catalog lives: {"inside": True, "path": folder} for a folder of the hub,
    or {"inside": False, "repository", "path"} for a folder of another repository, written `owner/name:path`."""
    raw = str(m.get(what) or PLACES[what])
    if ":" in raw:
        repo, _, path = raw.partition(":")
        return {"inside": False, "repository": repo, "path": path.strip("/") or "."}
    return {"inside": True, "path": (hub / raw).resolve(), "as_written": raw}


def manifest_problems(m) -> list:
    """Everything wrong with hub.yaml's form, in words. Unknown keys are refused everywhere."""
    out = []
    if not isinstance(m, dict):
        return ["hub.yaml is a mapping of keys (schema, name, factory, page, stewards, members, and optionally knowledge, openings, findings, about)"]
    out += [f"unknown key `{k}` in hub.yaml (the keys are {', '.join(HUB_KEYS)})" for k in m if k not in HUB_KEYS]
    if m.get("schema") != HUB_SCHEMA:
        out.append(f"`schema` is {HUB_SCHEMA}")
    if not str(m.get("name") or "").strip():
        out.append("`name` is the group's name, in words")
    f = m.get("factory")
    if not isinstance(f, dict):
        out.append("`factory` names the factory the group shares: source and version (and, optionally, the commit)")
    else:
        out += [f"unknown key `factory.{k}` (the keys are {', '.join(FACTORY_KEYS)})" for k in f if k not in FACTORY_KEYS]
        if not str(f.get("source") or "").strip():
            out.append("`factory.source` is where the shared factory comes from (its repository's address)")
        if not re.fullmatch(r"\d+\.\d+\.\d+(?:\+[A-Za-z0-9.]+)?", str(f.get("version") or "")):
            out.append("`factory.version` is the definition's version the group shares, such as 0.22.0")
        if f.get("commit") is not None and not re.fullmatch(r"[0-9a-f]{40,64}", str(f.get("commit"))):
            out.append("`factory.commit`, when given, is the full checksum of a commit of the source")
    if m.get("page") not in ("public", "private"):
        out.append("`page` says who can read the combined page: public (a private member is then listed and not shown) or private")
    stewards = m.get("stewards")
    if not isinstance(stewards, list) or not stewards:
        out.append("`stewards` lists the GitHub logins of the people who approve the group's knowledge, openings and findings (at least one)")
    else:
        out += [f"`stewards`: {s!r} is not a GitHub login" for s in stewards if not LOGIN.fullmatch(str(s))]
    for k in PLACES:
        v = m.get(k)
        if v is None:
            continue
        text = str(v)
        path = text.partition(":")[2] if ":" in text else text
        if ":" in text and not REPO.fullmatch(text.partition(":")[0]):
            out.append(f"`{k}` is a folder of the hub, or owner/name:folder of another repository")
        if not path.strip() or path.startswith(("/", "~")) or any(p in ("..",) or p.startswith(".") for p in PurePosixPath(path).parts):
            out.append(f"`{k}` is a folder below the hub (no `..`, no hidden part, not absolute): {text[:60]!r}")
    members = m.get("members")
    if not isinstance(members, list):
        out.append("`members` is a list of study repositories (repository, visibility, people)")
        members = []
    seen = set()
    for i, mem in enumerate(members):
        where = f"members[{i}]"
        if not isinstance(mem, dict):
            out.append(f"{where} is a mapping (repository, visibility, people)")
            continue
        out += [f"unknown key `{where}.{k}` (the keys are {', '.join(MEMBER_KEYS)})" for k in mem if k not in MEMBER_KEYS]
        repo = str(mem.get("repository") or "")
        if not REPO.fullmatch(repo):
            out.append(f"{where}.repository is owner/name on GitHub: {repo[:60]!r}")
        elif repo.lower() in seen:
            out.append(f"{repo} is a member twice")
        seen.add(repo.lower())
        if mem.get("visibility") not in ("public", "private"):
            out.append(f"{where} ({repo}): `visibility` is public or private, as the repository is on GitHub")
        people = mem.get("people")
        if not isinstance(people, list) or not people:
            out.append(f"{where} ({repo}): `people` lists the GitHub logins of the people who work in it (one at least)")
        else:
            out += [f"{where} ({repo}): {p!r} is not a GitHub login" for p in people if not LOGIN.fullmatch(str(p))]
        if mem.get("branch") is not None and not re.fullmatch(r"[A-Za-z0-9._/-]{1,100}", str(mem["branch"])):
            out.append(f"{where} ({repo}): `branch` is the protected branch's name")
    return out


def load(hub) -> dict:
    """hub.yaml, read and checked for its form; refused, with every problem, when it is not right."""
    hub = Path(hub).resolve()
    f = hub / "hub.yaml"
    if not f.is_file():
        raise Refused(f"{hub} is not a hub: no hub.yaml there (`hub.py init` writes one)")
    try:
        m = yaml.safe_load(f.read_text())
    except yaml.YAMLError as e:
        raise Refused(f"{f} is not YAML ({e})")
    problems = manifest_problems(m)
    if problems:
        raise Refused("hub.yaml is not right: " + "; ".join(problems))
    return m


def member_of(m: dict, repo: str) -> dict:
    found = next((x for x in m["members"] if str(x["repository"]).lower() == str(repo).lower()), None)
    if found is None:
        raise Refused(f"{repo} is not a member of this hub (hub.yaml lists {', '.join(x['repository'] for x in m['members']) or 'none'})")
    return found


def version_key(v) -> tuple:
    base = str(v or "").partition("+")[0]
    return tuple(int(x) for x in re.findall(r"\d+", base)[:3])


def relation(pinned, shared) -> str:
    if pinned is None:
        return "cannot be read"
    a, b = version_key(pinned), version_key(shared)
    return "same" if a == b else "behind" if a < b else "ahead"


# ---------------------------------------------------------------- reading a member
class Unreadable(Exception):
    """A file of a member that could not be read, with why, in words."""


def stand_in_address(url: str) -> str:
    """A stand-in for GitHub is only ever on this machine's loopback address, over plain http, so no token can leave it."""
    p = urllib.parse.urlsplit(str(url))
    host = p.hostname or ""
    try:
        loop = host == "localhost" or ipaddress.ip_address(host).is_loopback
    except ValueError:
        loop = False
    if p.scheme != "http" or not loop or not p.port or p.path not in ("", "/") or p.query or p.username:
        raise Refused(f"--github-at names a stand-in for GitHub on this machine's loopback address only, as http://127.0.0.1:PORT: {str(url)[:60]!r}")
    return f"http://{host}:{p.port}"


class Reader:
    """How the hub reads its members: a local clone, GitHub's raw files with no token (public), the contents API with a token from
    the environment (private), or all of those at a stand-in for GitHub on the loopback address."""

    def __init__(self, clones: dict | None = None, at: str | None = None, environ=None):
        environ = os.environ if environ is None else environ
        self.clones = {str(k).lower(): Path(v).resolve() for k, v in (clones or {}).items()}
        self.at = stand_in_address(at) if at else None
        self.raw = (self.at + "/raw") if self.at else RAW
        self.api = (self.at + "/api") if self.at else API
        self.token_var = next((v for v in TOKEN_VARS if str(environ.get(v) or "").strip()), None)
        self._token = str(environ.get(self.token_var)).strip() if self.token_var else None

    def how(self, mem: dict) -> str:
        repo = mem["repository"]
        if repo.lower() in self.clones:
            return f"a local clone ({self.clones[repo.lower()]})"
        where = f" at a stand-in for GitHub on {self.at}, not GitHub" if self.at else ""
        if mem["visibility"] == "public":
            return "public, with no token, from GitHub's raw files" + where
        if self._token:
            return f"private, through GitHub's contents API with the token in {self.token_var}" + where
        return "private, and no token in the environment"

    def _http(self, url: str, headers: dict) -> bytes:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({})) if self.at else urllib.request.build_opener()
        req = urllib.request.Request(url, headers={"User-Agent": "science-factory-hub", **headers})
        try:
            with opener.open(req, timeout=30) as r:
                body = r.read(MOST + 1)
        except urllib.error.HTTPError as e:
            raise Unreadable({401: "the token was refused (401): it needs read access to Contents of this repository",
                              403: "refused (403): the token lacks read access to Contents here, or the rate limit was reached",
                              404: "not found (404): the file is not there, or the repository is private and cannot be seen this way"}.get(
                                  e.code, f"GitHub answered {e.code}"))
        except (urllib.error.URLError, OSError, TimeoutError) as e:
            raise Unreadable(f"could not be reached ({getattr(e, 'reason', e)})")
        if len(body) > MOST:
            raise Unreadable(f"larger than {MOST} bytes")
        return body

    def get(self, mem: dict, ref: str, path: str) -> bytes:
        repo = mem["repository"]
        clone = self.clones.get(repo.lower())
        if clone is not None:
            for r in (ref, f"origin/{ref}"):
                done = subprocess.run(["git", "-C", str(clone), "show", f"{r}:{path}"], capture_output=True, stdin=subprocess.DEVNULL,
                                      env={k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "TZ")} | {"GIT_CONFIG_NOSYSTEM": "1"})
                if done.returncode == 0:
                    return done.stdout
            raise Unreadable(f"not in the clone at {ref}")
        owner, name = repo.split("/")
        q = urllib.parse.quote
        if mem["visibility"] == "public":
            return self._http(f"{self.raw}/{q(owner)}/{q(name)}/{q(ref, safe='')}/{q(path)}", {})  # never a token for a public member
        if not self._token:
            raise Unreadable("the repository is private, and no token is in the environment (" + ", ".join(TOKEN_VARS) + "): a fine-grained "
                             "token or a GitHub App installation token with read access to its Contents")
        return self._http(f"{self.api}/repos/{q(owner)}/{q(name)}/contents/{q(path)}?ref={q(ref, safe='')}",
                          {"Authorization": f"Bearer {self._token}", "Accept": "application/vnd.github.raw+json", "X-GitHub-Api-Version": "2022-11-28"})


def read_member(reader: Reader, mem: dict) -> dict:
    """Everything the hub reads of one member: its pin and CODEOWNERS from its protected branch, its report and waiting list from
    the branch factory-status. Each part that cannot be read says why; nothing is left out silently."""
    repo, branch = mem["repository"], str(mem.get("branch") or "main")
    out = {"member": repo, "visibility": mem["visibility"], "how": reader.how(mem), "read_at": now(), "report_made_at": None,
           "waiting_asked_at": None, "from_commit": None, "pin": None, "codeowners": False, "shown": True, "missing": [], "why": []}
    got = {}
    try:
        pin = yaml.safe_load(reader.get(mem, branch, "factory-pin.yaml"))
        if not isinstance(pin, dict) or not pin.get("version"):
            raise Unreadable("is not a factory pin (no version)")
        out["pin"] = {"version": str(pin["version"]), "commit": pin.get("commit"), "source": pin.get("source")}
    except Unreadable as e:
        out["missing"].append("the pin")
        out["why"].append(f"factory-pin.yaml on {branch}: {e}")
    except yaml.YAMLError as e:  # the parser's message quotes the member's own line, so only where it broke is said (A5-09)
        mark = getattr(e, "context_mark", None) or getattr(e, "problem_mark", None)
        out["missing"].append("the pin")
        out["why"].append(f"factory-pin.yaml on {branch}: does not parse as YAML" + (f" (line {mark.line + 1})" if mark is not None else ""))
    for at in CODEOWNERS_AT:
        try:
            got["codeowners"] = reader.get(mem, branch, at).decode("utf-8", "replace")
            out["codeowners"] = True
            break
        except Unreadable:
            continue
    for kind, body_schema in (("report", report_tool.SCHEMA), ("waiting", waiting_tool.SCHEMA)):
        try:
            w = json.loads(reader.get(mem, STATUS_BRANCH, f"{kind}.json"))
            if not isinstance(w, dict) or w.get("schema") != STATUS_SCHEMA or w.get("kind") != kind:
                raise Unreadable(f"is not what `hub.py member-status --kind {kind}` writes")
            if str(w.get("repository") or "").lower() != repo.lower():
                raise Unreadable(f"says it is from another repository, not {repo}" if mem["visibility"] == "private"
                                 else f"says it is from {w.get('repository')!r}, not {repo}")
            if not isinstance(w.get("body"), dict) or w["body"].get("schema") != body_schema:
                raise Unreadable(f"does not hold a {body_schema}")
            got[kind] = w
        except (Unreadable, ValueError) as e:
            out["missing"].append(f"the {kind}")
            out["why"].append(f"{kind}.json on {STATUS_BRANCH}: {e}")
    if got.get("report"):
        out["report_made_at"] = got["report"].get("made_at")
        out["from_commit"] = got["report"].get("from_commit")
    if got.get("waiting"):
        out["waiting_asked_at"] = got["waiting"].get("made_at")
        out["from_commit"] = out["from_commit"] or got["waiting"].get("from_commit")
    out["read"] = bool(got.get("report") and got.get("waiting"))
    return {"said": out, "files": got}


# ---------------------------------------------------------------- CODEOWNERS
def codeowners(text: str) -> list:
    """[(pattern, regex, [owner])] from a CODEOWNERS file, in order; the last matching line decides, as on GitHub."""
    rules = []
    for ln in (text or "").splitlines():
        ln = ln.split("#", 1)[0].strip()
        if not ln:
            continue
        pat, *owners = ln.split()
        rules.append((pat, re.compile(_pattern(pat)), [o[1:] if o.startswith("@") else o for o in owners]))
    return rules


def _pattern(pat: str) -> str:
    anchored = pat.startswith("/") or "/" in pat.strip("/")
    dir_only = pat.endswith("/")
    p, rx, i = pat.strip("/"), "", 0
    while i < len(p):
        if p.startswith("**/", i):
            rx, i = rx + "(?:.*/)?", i + 3
        elif p.startswith("**", i):
            rx, i = rx + ".*", i + 2
        elif p[i] == "*":
            rx, i = rx + "[^/]*", i + 1
        elif p[i] == "?":
            rx, i = rx + "[^/]", i + 1
        else:
            rx, i = rx + re.escape(p[i]), i + 1
    return ("^" if anchored else "^(?:.*/)?") + rx + ("/.*$" if dir_only else "(?:/.*)?$")


def owners_of(rules: list, path: str) -> tuple:
    """(the owners of a path, the pattern that decided), or ([], None)."""
    hit = None
    for pat, rx, owners in rules:
        if rx.match(path):
            hit = (owners, pat)
    return hit if hit else ([], None)


ACT_PATHS = {"lock-request-not-merged": "lock-request/EVIDENCE.md", "lock-merged-not-verified": "lock-request/EVIDENCE.md",
             "signature-request-not-merged": "signature-request/EVIDENCE.md", "signature-merged-not-verified": "signature-request/EVIDENCE.md"}


def waits_on(item: dict, group: dict, mem: dict, rules: list | None, assignees: dict) -> tuple:
    """(the logins an item waits on, where that came from): the member's CODEOWNERS for the lock, the signature and knowledge
    drafts; else the tracking issue's assignees where the member's workflow knew them; else the member's people in hub.yaml. An item
    for an agent or a data release waits on no person."""
    who = str(item.get("who") or "")
    if who.startswith("agent:") or who == "a data release":
        return [], f"no person: it waits on {who}"
    path = None
    if item["what"] in ACT_PATHS:
        path = f"{group['path']}/{ACT_PATHS[item['what']]}"
    elif item["what"] == "draft-awaiting-the-steward":
        path = str((item.get("details") or {}).get("page") or "knowledge-queue/")
    if path:
        if rules is None:
            pass
        else:
            owners, pat = owners_of(rules, path)
            if owners:
                teams = [o for o in owners if "/" in o]
                return owners, (f"the member's CODEOWNERS (`{pat}`), for {path}" + (f"; {', '.join(teams)} is a team: its members are not known "
                                                                                     "here, so the item stays in every person's list" if teams else ""))
    iss = group.get("tracking_issue") or {}
    named = assignees.get(str(iss.get("number"))) if iss else None
    if named:
        return list(named), f"the assignees of tracking issue #{iss['number']}, as the member's workflow read them"
    return list(mem.get("people") or []), ("the member's people in hub.yaml" + (" (its CODEOWNERS could not be read)" if path and rules is None
                                                                               else " (its CODEOWNERS names nobody for this)" if path else ""))


# ---------------------------------------------------------------- gather
def shape_problems(files: dict) -> list:
    """Why a member's report and waiting list do not have the shape the hub reads, in the hub's own words (A6-12); nothing of the
    member's text is quoted. One member whose files are malformed is listed as not read; the others are read as before."""
    out = []
    body = (files.get("report") or {}).get("body") or {}
    t = body.get("totals")
    if t is not None and not isinstance(t, dict):
        out.append("report.json: its totals are not a table")
    t = t if isinstance(t, dict) else {}
    for k in ("by_stage", "by_outcome"):
        v = t.get(k)
        if v is not None and not (isinstance(v, dict) and all(isinstance(n, int) and not isinstance(n, bool) for n in v.values())):
            out.append(f"report.json: its totals `{k}` are not counts")
    wv = t.get("waiting_on_a_person_seconds")
    if wv is not None and (isinstance(wv, bool) or not isinstance(wv, (int, float))):
        out.append("report.json: its total time waiting on a person is not a number")
    for key in ("studies", "explorations"):
        v = body.get(key)
        if v is not None and not (isinstance(v, list) and all(isinstance(x, dict) for x in v)):
            out.append(f"report.json: its `{key}` are not a list of entries")
    groups = (((files.get("waiting") or {}).get("body") or {}).get("groups"))
    if groups is not None and not isinstance(groups, list):
        out.append("waiting.json: its groups are not a list")
    for g in groups if isinstance(groups, list) else []:
        if not isinstance(g, dict) or not isinstance(g.get("items") or [], list):
            out.append("waiting.json: a group is not a table with a list of items")
            continue
        for i in g.get("items") or []:
            ns = i.get("next_step") if isinstance(i, dict) else None
            if (not isinstance(i, dict) or not isinstance(i.get("what"), str) or not isinstance(i.get("wanted"), str)
                    or not isinstance(ns, dict) or not isinstance(ns.get("do"), str) or not ns.get("do")
                    or not all(isinstance(ns.get(k), (str, type(None))) for k in ("command", "open"))
                    or not isinstance(i.get("since"), (str, type(None))) or not isinstance(i.get("who", ""), str)):
                out.append("waiting.json: an item lacks what it waits for, what is wanted or its next step, in the shape the hub reads")
                break
    return out


def gather(hub, reader: Reader, show_private: bool = False) -> dict:
    """{"report", "waiting"}: the members' reports and waiting lists, combined."""
    hub = Path(hub).resolve()
    m = load(hub)
    made_at = now()
    withhold = m["page"] == "public" and not show_private
    privacy = PRIVACY[m["page"]] + (" Gathered with --show-private: every member is shown, whatever the page setting." if show_private else "")
    head = {"name": m["name"], "factory": {"source": m["factory"]["source"], "version": str(m["factory"]["version"])}, "page": m["page"]}
    read, not_read, members, groups = [], [], [], []
    tot = {"members_shown": 0, "studies": 0, "explorations": 0, "by_stage": {}, "by_outcome": {o: 0 for o in report_tool.OUTCOMES},
           "waiting_on_a_person_seconds": 0}
    for mem in m["members"]:
        got = read_member(reader, mem)
        said, files = got["said"], got["files"]
        said["shown"] = not (withhold and mem["visibility"] == "private")
        if said["pin"]:
            said["pin"]["relation"] = relation(said["pin"]["version"], m["factory"]["version"])
        if said["read"]:
            shape = shape_problems(files)
            if shape:  # A6-12: a member whose files are not of the shape is listed as not read, and the page is still made
                said["read"] = False
                said["missing"].append("the shape of its files")
                said["why"] += shape
        if not said["read"]:  # why, in the hub's own words: no line of a member's file is quoted (A5-09)
            not_read.append({"member": mem["repository"], "visibility": mem["visibility"], "how": said["how"], "why": said["why"]})
        elif said["shown"]:
            read.append({k: v for k, v in said.items() if k not in ("why", "read")})
        else:  # read, and withheld from a public page: its name, that it was read, and how its pin stands beside the shared one at most;
            # never its pin's own text, commit or source, nor whether it keeps a CODEOWNERS file (A6-10)
            read.append({"member": mem["repository"], "visibility": mem["visibility"], "how": said["how"], "read_at": said["read_at"],
                         "shown": False, "pin": {"relation": (said["pin"] or {}).get("relation") or "not read"}, "missing": []})
        if not said["read"] or not said["shown"]:
            members.append({"member": mem["repository"], "visibility": mem["visibility"], "shown": False if said["read"] else None,
                            **({"withheld": "a private member on a public page: read, and not shown"} if said["read"] else {})})
            continue
        body = files["report"]["body"]
        t = body.get("totals") or {}
        work = [{"path": x.get("path"), "kind": x.get("kind"), "stage": x.get("stage"), "outcome": x.get("outcome"),
                 "waiting_on_a_person_seconds": x.get("waiting_on_a_person_seconds")} for x in (body.get("studies") or []) + (body.get("explorations") or [])]
        members.append({"member": mem["repository"], "visibility": mem["visibility"], "shown": True, "definition": body.get("definition"),
                        "totals": {k: t.get(k) for k in ("by_stage", "by_outcome", "waiting_on_a_person_seconds")}, "work": work})
        tot["members_shown"] += 1
        tot["studies"] += len(body.get("studies") or [])
        tot["explorations"] += len(body.get("explorations") or [])
        for k, n in (t.get("by_stage") or {}).items():
            tot["by_stage"][k] = tot["by_stage"].get(k, 0) + n
        for k, n in (t.get("by_outcome") or {}).items():
            tot["by_outcome"][k] = tot["by_outcome"].get(k, 0) + n
        tot["waiting_on_a_person_seconds"] += int(t.get("waiting_on_a_person_seconds") or 0)
        rules = codeowners(files["codeowners"]) if files.get("codeowners") is not None else None
        assignees = {str(k): v for k, v in (files["waiting"].get("assignees") or {}).items() if isinstance(v, list)}
        for g in files["waiting"]["body"].get("groups") or []:
            items = []
            for i in g.get("items") or []:
                who, frm = waits_on(i, g, mem, rules, assignees)
                items.append({**i, "waits_on": who, "waits_on_from": frm})
            groups.append({"member": mem["repository"], **{k: g.get(k) for k in ("workspace", "kind", "id", "path", "stage", "outcome", "tracking_issue")},
                           "items": items})
    groups.sort(key=lambda g: waiting_tool.at_key(g["items"][0]["since"] if g["items"] else None))
    rep = {"schema": REPORT_SCHEMA, "made_at": made_at, "hub": head, "why_no_score": report_tool.WHY_NO_SCORE, "privacy": privacy,
           "read": read, "not_read": not_read, "members": members, "totals": tot}
    wait = {"schema": WAITING_SCHEMA, "made_at": made_at, "hub": head, "privacy": privacy, "read": read, "not_read": not_read, "person": None,
            "groups": groups, "people": {}, "counts": {}, "says": SAYS}
    return {"report": rep, "waiting": counted(wait)}


def counted(w: dict) -> dict:
    by, people = {}, {}
    for g in w["groups"]:
        for i in g["items"]:
            by[i["what"]] = by.get(i["what"], 0) + 1
            for p in i.get("waits_on") or []:
                people[p] = people.get(p, 0) + 1
    w["people"] = dict(sorted(people.items()))
    w["counts"] = {"groups": len(w["groups"]), "items": sum(by.values()), "by_what": dict(sorted(by.items()))}
    return w


def for_person(w: dict, person: str | None) -> dict:
    """The combined waiting list with only the items that wait on this login (case does not matter, as on GitHub)."""
    if not person:
        return counted({**w, "person": None})
    if not LOGIN.fullmatch(str(person)):
        raise Refused(f"--person is a GitHub login: {str(person)[:40]!r}")
    p = person.lower()
    groups = []
    for g in w["groups"]:  # an item a team owns may wait on anyone: a team's members are not known here (A6-13)
        items = [i for i in g["items"] if p in [str(x).lower() for x in i.get("waits_on") or []] or any("/" in str(x) for x in i.get("waits_on") or [])]
        if items:
            groups.append({**g, "items": items})
    return counted({**w, "person": person, "groups": groups})


# ---------------------------------------------------------------- rendering
def span(s) -> str:
    return report_tool.span(int(s or 0))


def read_rows(r: dict) -> list:
    rows = [[x["member"], x["visibility"], x["how"], x["read_at"], x.get("report_made_at") or ("withheld" if not x.get("shown") else "not said"),
             (x.get("pin") or {}).get("version") or ("withheld" if not x.get("shown") else "not read"),
             (x.get("pin") or {}).get("relation") or "", "shown" if x.get("shown") else "read, not shown (private member on a public page)",
             ", ".join(x.get("missing") or []) or "nothing"] for x in r["read"]]
    return rows


def report_tables(rep: dict) -> list:
    t = rep["totals"]
    out = [("Members read", "Each member's own report and waiting list, as its workflows last wrote them, and its pin beside the shared version "
            f"{rep['hub']['factory']['version']}.", ["member", "visibility", "read how", "read at", "its report made at", "its pinned version",
                                                     "against the shared one", "on this page", "not read of it"], read_rows(rep)),
           ("Members not read", "A member that could not be read is listed here with why, and nothing of it is counted below.",
            ["member", "visibility", "read how", "why"], [[x["member"], x["visibility"], x["how"], "; ".join(x["why"])] for x in rep["not_read"]]),
           ("What there is, by stage", f"Over the {t['members_shown']} member(s) shown.", ["kind: stage", "how many"], [[k, n] for k, n in sorted(t["by_stage"].items())]),
           ("By outcome", "Counted, and graded by nothing.", ["outcome", "how many"], [[o, n] for o, n in t["by_outcome"].items()]),
           ("Waiting on a person, in all", None, ["", "time"], [["all members shown", span(t["waiting_on_a_person_seconds"])]])]
    rows = []
    for x in rep["members"]:
        if not x.get("shown"):
            rows.append([x["member"], "", "", "not shown" if x.get("shown") is False else "not read", "", ""])
            continue
        for w in x["work"] or [{"path": "(nothing yet)", "kind": "", "stage": "", "outcome": "", "waiting_on_a_person_seconds": 0}]:
            rows.append([x["member"], w["path"], w["kind"], w["stage"], w["outcome"], span(w["waiting_on_a_person_seconds"])])
    out.append(("Each member's studies and explorations", "In the order hub.yaml lists the members.", ["member", "path", "kind", "stage", "outcome",
                                                                                                       "waiting on a person"], rows))
    return out


def waiting_lines(w: dict) -> list:
    n = w["counts"]["items"]
    who = f" for {w['person']}" if w.get("person") else ""
    lines = [f"## Waiting on a person{who}: {n} item(s) in {w['counts']['groups']} group(s)", ""]
    if w["people"] and not w.get("person"):
        lines += ["By person: " + ", ".join(f"{p} {k}" for p, k in w["people"].items()) + ".", ""]
    if not n:
        lines += [("Nothing waits on " + w["person"] + "." if w.get("person") else "Nothing waits on a person.") , ""]
    for g in w["groups"]:  # every field below comes from a member's files: escaped as text (A6-14)
        iss = g.get("tracking_issue")
        lines += [f"### {md(g['member'])}: {md(g['path'])} ({md(g['kind'])}" + (f", stage {md(g['stage'])}" if g.get("stage") else "") + ")"
                  + (f", tracking issue #{md(iss.get('number'))}" if isinstance(iss, dict) and iss.get("number") is not None else ""), ""]
        for i in g["items"]:
            s = i["next_step"]
            lines.append(f"- **{md(i['wanted'])}** ({md(i['what'])}), since {md(i['since']) if i['since'] else 'a time the files do not say'}; "
                         f"who acts: {md(i['who'])}; waits on: {md(', '.join(i['waits_on'])) or 'no person'} (from {md(i['waits_on_from'])}).")
            lines.append(f"  {md(s['do'][0].upper() + s['do'][1:])}.")
            if s.get("command"):
                lines.append(f"  {md_code(s['command'])}")
            if s.get("open"):
                lines.append(f"  Open {md(s['open'])}")
            if i.get("standing"):
                lines.append(f"  Standing: {md(i['standing'])}.")
        lines.append("")
    return lines


MD_SPECIAL = re.compile(r"([\\`*_\[\]|~])")  # what Markdown reads inside a line; a line break is never kept


def md(text) -> str:
    """A member's text as plain Markdown text (A6-14): one line, every character that Markdown or HTML would read escaped, so a
    path or a field cannot start a heading, a list, a table row, a link, a code block or an HTML element in hub.md or the job
    summary. The hub's own words are not passed through this."""
    one = " ".join(str(text if text is not None else "").split())
    return MD_SPECIAL.sub(r"\\\1", one).replace("<", "&lt;").replace(">", "&gt;")


def md_code(text) -> str:
    """A member's command as a code span on one line: no backtick or line break of the member's survives (A6-14)."""
    return "`" + " ".join(str(text or "").replace("`", "'").split()) + "`"


def table_md(head: str, para, cols: list, rows: list) -> list:
    out = [f"## {head}", ""]
    if para:
        out += [para, ""]
    if not rows:
        return out + ["None.", ""]
    out += ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    return out + ["| " + " | ".join(md(c) for c in row) + " |" for row in rows] + [""]


def markdown(rep: dict, w: dict) -> str:
    lines = [f"# The hub {rep['hub']['name']}: {len(rep['read'])} member(s) read, {len(rep['not_read'])} not read", "",
             rep["why_no_score"], "", rep["privacy"], "",
             f"Gathered at {rep['made_at']}, for the shared factory {rep['hub']['factory']['version']} ({rep['hub']['factory']['source']}).", ""]
    for t in report_tables(rep):
        lines += table_md(*t)
    lines += waiting_lines(w)
    lines.append(w["says"])
    return "\n".join(lines) + "\n"


def html_page(rep: dict, w: dict) -> str:
    """One page that needs nothing beside it: no script, nothing it links to."""
    e = html.escape
    parts = ["<!DOCTYPE html>", '<html lang="en"><head><meta charset="utf-8">', '<meta name="viewport" content="width=device-width, initial-scale=1">',
             f"<title>The hub {e(rep['hub']['name'])}</title><style>{report_tool.CSS}</style></head><body>",
             f"<h1>The hub {e(rep['hub']['name'])}: {len(rep['read'])} member(s) read, {len(rep['not_read'])} not read</h1>",
             f'<p class="why">{e(rep["why_no_score"])}</p>', f'<p class="why">{e(rep["privacy"])}</p>',
             f"<p>Gathered at {e(rep['made_at'])}, for the shared factory {e(rep['hub']['factory']['version'])}.</p>"]
    for head, para, cols, rows in report_tables(rep):
        parts.append(f"<h2>{e(head)}</h2>")
        if para:
            parts.append(f"<p>{e(para)}</p>")
        if not rows:
            parts.append("<p>None.</p>")
            continue
        parts.append("<table><thead><tr>" + "".join(f"<th>{e(str(c))}</th>" for c in cols) + "</tr></thead><tbody>")
        parts += ["<tr>" + "".join(f"<td>{e(str(c))}</td>" for c in row) + "</tr>" for row in rows]
        parts.append("</tbody></table>")
    parts.append(f"<h2>Waiting on a person: {w['counts']['items']} item(s)</h2>")
    if w["people"]:
        parts.append("<p>By person: " + e(", ".join(f"{p} {k}" for p, k in w["people"].items())) + ".</p>")
    rows = [[g["member"], g["path"], i["wanted"], i["since"] or "", i["who"], ", ".join(i["waits_on"]) or "no person", i["waits_on_from"],
             i["next_step"].get("command") or i["next_step"].get("open") or i["next_step"]["do"]] for g in w["groups"] for i in g["items"]]
    if rows:
        parts.append("<table><thead><tr>" + "".join(f"<th>{c}</th>" for c in ("member", "path", "wanted", "since", "who acts", "waits on", "from",
                                                                                   "next step")) + "</tr></thead><tbody>")
        parts += ["<tr>" + "".join(f"<td>{e(str(c))}</td>" for c in row) + "</tr>" for row in rows]
        parts.append("</tbody></table>")
    else:
        parts.append("<p>Nothing waits on a person.</p>")
    parts.append(f"<p>{e(w['says'])}</p></body></html>")
    return "\n".join(parts) + "\n"


# ---------------------------------------------------------------- check
def check(hub, reader: Reader) -> dict:
    hub = Path(hub).resolve()
    problems, warnings, versions, reads = [], [], [], []
    try:
        m = load(hub)
    except Refused as r:
        return {"schema": CHECK_SCHEMA, "hub": str(hub), "result": "invalid", "problems": [str(r)], "warnings": [], "versions": [], "members": []}
    shared = str(m["factory"]["version"])
    own = hub / "factory" / "factory.yaml"
    if own.is_file():
        v = str((yaml.safe_load(own.read_text()) or {}).get("version"))
        if version_key(v) != version_key(shared):
            warnings.append(f"the hub's own copy of the factory is {v}, and hub.yaml says the group shares {shared}")
    for what in PLACES:
        p = place_of(hub, m, what)
        if not p["inside"]:
            warnings.append(f"the {what} is in another repository ({p['repository']}:{p['path']}); this check does not read it")
            continue
        need = {"knowledge": "index.md", "openings": "catalog.json", "findings": "catalog.json"}[what]
        if not (p["path"] / need).is_file():
            problems.append(f"the {what} has no {need} in {p['as_written']}/ (`hub.py init` writes one)")
    k = place_of(hub, m, "knowledge")
    stewards = [str(s).lower() for s in m["stewards"]]
    if k["inside"] and k["path"].is_dir():
        kn = neighbour("knowledge")
        for path, fm, body in kn.concepts(k["path"]):
            signed, people = kn.signed_by(fm, body)
            outside = [p for p in people if p.partition(":")[2].lower() not in stewards]
            if signed and outside:
                problems.append(f"the knowledge page {path.relative_to(hub).as_posix()} is signed by {', '.join(outside)}, who is not a steward in hub.yaml")
    own_rules = None
    for at in CODEOWNERS_AT:
        if (hub / at).is_file():
            own_rules = codeowners((hub / at).read_text())
            break
    if own_rules is None:
        problems.append("the hub has no CODEOWNERS (.github/CODEOWNERS): its stewards must approve every change to its shared records")
    else:
        for what in ("hub.yaml", *[f"{place_of(hub, m, w)['as_written']}/x" for w in PLACES if place_of(hub, m, w)["inside"]]):
            owners, _pat = owners_of(own_rules, what)
            if not owners:
                problems.append(f"the hub's CODEOWNERS names nobody for {what.removesuffix('/x')}: a steward must approve each change there")
            elif not {o.lower() for o in owners} & set(stewards) and not any("/" in o for o in owners):
                warnings.append(f"the hub's CODEOWNERS names {', '.join(owners)} for {what.removesuffix('/x')}, none of them a steward in hub.yaml")
    if not m["members"]:
        warnings.append("the hub has no members yet")
    unread = False
    for mem in m["members"]:
        got = read_member(reader, mem)
        said = got["said"]
        reads.append({k: v for k, v in said.items() if k != "read"})
        rel_ = relation((said["pin"] or {}).get("version"), shared)
        versions.append({"member": mem["repository"], "pinned": (said["pin"] or {}).get("version"), "commit": (said["pin"] or {}).get("commit"),
                         "shared": shared, "relation": rel_})
        if said["pin"] is None:
            unread = True
        elif rel_ == "behind":
            warnings.append(f"{mem['repository']} is behind the shared factory: it pins {said['pin']['version']}, the group shares {shared}")
        elif rel_ == "ahead":
            warnings.append(f"{mem['repository']} is ahead of the shared factory: it pins {said['pin']['version']}, the group shares {shared}")
        people = {str(p).lower() for p in mem["people"]}
        if len(people) < 2:
            warnings.append(f"{mem['repository']} names only one person ({mem['people'][0]}): a lock or a signature needs an approval by somebody "
                            "other than the pull request's author, so this member can lock nothing for real until the group names a second reader")
        if got["files"].get("codeowners") is not None:
            rules = codeowners(got["files"]["codeowners"])
            for act in ("lock-request", "signature-request"):
                owners, _p = owners_of(rules, f"studies/S/{act}/EVIDENCE.md")
                teams = [o for o in owners if "/" in o]
                if teams:  # A6-13: a team's members are not known here, so a team never stands for two accounts
                    warnings.append(f"{mem['repository']}'s CODEOWNERS names the team(s) {', '.join(teams)} for studies/*/{act}/: a team's members are "
                                    "not known here, so whether two accounts other than the request's author can approve it is not told (a team "
                                    "may be of one)")
                if len({o.lower() for o in owners if "/" not in o}) < 2 and not teams:
                    warnings.append(f"{mem['repository']}'s CODEOWNERS names {len(owners)} account(s) for studies/*/{act}/: with fewer than two, "
                                    "whoever opens the request may be the only one who could approve it")
    result = "invalid" if problems else "not validated" if unread else "valid"
    return {"schema": CHECK_SCHEMA, "hub": str(hub), "result": result, "problems": problems, "warnings": warnings, "versions": versions, "members": reads}


def check_words(c: dict) -> str:
    lines = [f"hub check: {c['result'].upper()}", ""]
    lines += [f"PROBLEM  {p}" for p in c["problems"]] + ([""] if c["problems"] else [])
    if c["versions"]:
        lines += ["The factory, side by side:", "", "| member | pinned | commit | shared | against the shared one |", "|---|---|---|---|---|"]
        lines += [f"| {v['member']} | {v['pinned'] or 'not read'} | {str(v['commit'] or '')[:12]} | {v['shared']} | {v['relation']} |" for v in c["versions"]]
        lines.append("")
    for r in c["members"]:
        if r.get("why"):
            lines.append(f"NOT READ {r['member']} ({r['how']}): " + "; ".join(r["why"]))
    lines += [f"WARNING  {w}" for w in c["warnings"]]
    if c["result"] == "not validated":
        lines.append("A member's pin could not be read, so the hub is not validated, which is never a pass.")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- init
def init(hub, name: str, stewards: list, members: list, page: str = "public") -> Path:
    hub = Path(os.path.abspath(hub))
    if hub.exists() and any(p.name != ".git" for p in hub.iterdir()):
        raise Refused(f"{hub} is not empty: a hub is written into an empty folder (a new clone with only .git is fine)")
    for s in stewards:
        if not LOGIN.fullmatch(str(s)):
            raise Refused(f"--steward is a GitHub login: {str(s)[:40]!r}")
    hub.mkdir(parents=True, exist_ok=True)
    spec = yaml.safe_load((sf.FACTORY / "factory.yaml").read_text())
    m = {"schema": HUB_SCHEMA, "name": name, "factory": {"source": "https://github.com/open-science-pillars/science-factory", "version": str(spec["version"])},
         "page": page, "stewards": list(stewards), "members": members, **PLACES}
    problems = [p for p in manifest_problems(m) if not (not stewards and "stewards" in p)]
    if problems:
        raise Refused("the hub cannot be written: " + "; ".join(problems))
    head = ("# The hub of a group that shares one factory (tools/hub.py reads this file; `hub.py check` validates it).\n"
            "# factory: the factory the group shares, by its source and version; every member pins a version (factory-pin.yaml).\n"
            "# page: who can read the combined page: public (a private member is read, listed and not shown) or private.\n"
            "# stewards: the GitHub logins who approve the group's knowledge, openings and findings; .github/CODEOWNERS names them.\n"
            "# members: each study repository, public or private as it is on GitHub, and the logins of the people who work in it.\n"
            "#   Name at least two: a lock and a signature need an approval by somebody other than the pull request's author.\n"
            "# knowledge, openings, findings: folders of this hub (or owner/name:folder of another repository).\n")
    (hub / "hub.yaml").write_text(head + yaml.safe_dump(m, sort_keys=False))
    sub = lambda text: text.replace("{{NAME}}", name).replace("@THE-STEWARDS", " ".join(f"@{s}" for s in stewards) or "@THE-STEWARD")  # noqa: E731
    (hub / ".github" / "workflows").mkdir(parents=True)
    for src, dest in (("hub.workflow.yml", ".github/workflows/hub.yml"), ("hub-check.workflow.yml", ".github/workflows/hub-check.yml"),
                      ("CODEOWNERS.template", ".github/CODEOWNERS"), ("README.template.md", "README.md")):
        (hub / dest).write_text(sub((TEMPLATES / src).read_text()))
    (hub / ".gitignore").write_text(f"{VIEW}/\n__pycache__/\n")
    k = hub / "knowledge"
    k.mkdir()
    (k / "index.md").write_text(f'---\nokf_version: "0.2"\nsphere_scope: cross-cutting\n---\n\n# The knowledge of {name}\n\nStart at '
                                "[quickstart.md](quickstart.md). No page is signed yet.\n")
    (k / "quickstart.md").write_text("---\ntype: quickstart\nspheres: []\nstatus: draft\n---\n\n# Quickstart: the group's knowledge\n\n"
                                     "This wiki holds what the group knows about its data and methods, shared by every member's agents (they read "
                                     "it with `tools/knowledge.py about --wiki` and the wiki server pointed here). A page is signed only when its own "
                                     "`verified` line names a person, added by a steward in a pull request to this hub that a steward named in "
                                     ".github/CODEOWNERS approves. Agents never write here.\n")
    (k / "log.md").write_text(f"# Log\n\n## {now()[:10]}\n\nThe knowledge base of the hub, empty, written by `hub.py init`.\n")
    (k / "INSTRUCTIONS.md").write_text("# Instructions for this wiki\n\n*A starting brief written by `hub.py init`: replace it with the group's own words.*\n\n"
                                       "One thing to a page, said in its title. No findings here: they are in the catalog of findings. A page comes "
                                       "from a member's queue of drafts by a pull request to this hub; a steward signs it with their own `verified` line.\n")
    openings.write_empty(hub / "openings")
    f = hub / "findings"
    f.mkdir()
    cat = {"type": "Catalog", "stac_version": st.STAC_VERSION, "stac_extensions": [], "id": FINDINGS_ID,
           "description": f"The catalog of findings of {name}: one Collection for each member, one Item for each signed finding whose lock "
                          "and signature GitHub confirmed, added by pull request. Nothing practice or unverified is here.",
           "links": [{"rel": "root", "href": "./catalog.json", "type": "application/json"}]}
    (f / "catalog.json").write_text(json.dumps(cat, indent=1) + "\n")
    (f / "README.md").write_text("# The catalog of findings\n\nA static STAC catalog: `catalog.json`, one folder for each member with its "
                                 "`collection.json`, and an Item for each signed finding under `items/`, with the finding itself beside it "
                                 "by checksum. Added to by pull request only, by a member's workflow after its signature is verified "
                                 "(`tools/hub.py add-finding`); checked by `tools/hub.py findings check`.\n")
    shutil.copytree(sf.FACTORY, hub / "factory", ignore=shutil.ignore_patterns("__pycache__"))
    (hub / "tools").mkdir()
    for t in sf.definition_tool().TOOL_FILES:
        shutil.copyfile(HERE / t, hub / "tools" / t)
    return hub


def parse_member(text: str) -> dict:
    """OWNER/NAME=VISIBILITY:LOGIN,LOGIN"""
    repo, _, rest = str(text).partition("=")
    vis, _, people = rest.partition(":")
    return {"repository": repo.strip(), "visibility": vis.strip(), "people": [p.strip() for p in people.split(",") if p.strip()]}


# ---------------------------------------------------------------- member-status
def member_status(kind: str, ws, repository: str | None = None, assignees=None, factory=None) -> dict:
    ws = Path(ws).resolve()
    factory = Path(factory or sf.FACTORY)
    repo = repository or os.environ.get("GITHUB_REPOSITORY") or waiting_tool.repository_of(factory)
    if not REPO.fullmatch(str(repo or "")):
        raise Refused("the member's repository (owner/name) is needed: --repository, or GITHUB_REPOSITORY in a workflow")
    body = report_tool.report(ws, factory) if kind == "report" else waiting_tool.waiting([ws], factory)
    done = subprocess.run(["git", "-C", str(ws), "rev-parse", "HEAD"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    stamp = sf.definition_stamp(factory)
    out = {"schema": STATUS_SCHEMA, "kind": kind, "made_at": now(), "repository": repo,
           "from_commit": done.stdout.strip() if done.returncode == 0 else None,
           "factory": {"version": stamp.get("version"), "definition_sha256": stamp.get("sha256")}, "body": body}
    if kind == "waiting":
        got = {}
        if assignees:
            try:
                raw = json.loads(Path(assignees).read_text())
            except (OSError, ValueError) as e:
                raise Refused(f"--assignees is a JSON file of {{issue number: [login]}}: {e}")
            if not isinstance(raw, dict) or any(not isinstance(v, list) or any(not LOGIN.fullmatch(str(x)) for x in v) for v in raw.values()):
                raise Refused("--assignees is a JSON file of {issue number: [login]}")
            got = {str(k): [str(x) for x in v] for k, v in raw.items()}
        out["assignees"] = got
    return out


# ---------------------------------------------------------------- the catalog of findings
def findings_in(catalog: Path) -> list:
    """(path, Item) for every finding in the catalog's checked-out tree, read with DuckDB in this process."""
    catalog = Path(catalog).resolve()
    if not (catalog / "catalog.json").is_file():
        raise Refused(f"{catalog} is not a catalog of findings (no catalog.json): `hub.py init` writes one")
    files = sorted(catalog.glob("*/items/*.json"))
    if not files:
        return []
    con = st.duck([catalog])
    try:
        rows = con.execute("SELECT filename, json FROM read_json(?, format='unstructured', records=false, columns={'json': 'JSON'}, "
                           "filename=true) ORDER BY filename", [str(catalog / '*' / 'items' / '*.json')]).fetchall()  # a parameter (A6-01)
    except Exception as e:  # noqa: BLE001  DuckDB's errors
        raise Refused(f"the catalog's Items could not be read ({type(e).__name__}: {str(e).splitlines()[0][:200]})")
    finally:
        con.close()
    return [(Path(f), json.loads(j)) for f, j in rows]


def safe_id(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "-", text).strip("-")


def write_branch(repo: Path, writes, branch: str, message: str) -> str:
    """Write files into a new branch of the repository that holds `repo`, in a worktree of its own, and commit; the checked-out
    branch is not changed. `writes(top)` writes into the folder that is `repo` in the new worktree."""
    git = openings.git
    base = git(repo, "rev-parse", "HEAD").stdout.strip()
    prefix = git(repo, "rev-parse", "--show-prefix").stdout.strip()
    if git(repo, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}", check=False).returncode == 0:
        raise Refused(f"the branch {branch} is already there")
    tree = Path(tempfile.mkdtemp(prefix="sf-hub-"))
    shutil.rmtree(tree)
    git(repo, "worktree", "add", "-q", "-b", branch, str(tree), base)
    try:
        writes(tree / prefix)
        git(tree, "add", "-A")
        git(tree, "commit", "-q", "-m", message)
        return git(tree, "rev-parse", "HEAD").stdout.strip()
    finally:
        git(repo, "worktree", "remove", "--force", str(tree), check=False)


def finding_item(hub: Path, m: dict, member: str, study_dir, by: str) -> tuple:
    """(the Item, the Collection id, the finding's bytes, words) of a member's signed finding whose lock and signature GitHub
    confirms now. Refused for a practice study, an act GitHub does not confirm now, a log that does not check out, a finding changed
    since the signature, and, where the fresh data was described as STAC, an opening the hub's registry does not hold."""
    if sf.fence.started_under():
        raise Refused("this command was started from inside a look or a step of a plan; a script the tools run does not call them")
    if str(by).startswith("agent:"):
        raise Refused("an agent never writes into the catalog of findings: a member's workflow does, after GitHub confirms the signature")
    if not re.fullmatch(r"platform:[a-z0-9.-]+", str(by or "")):
        raise Refused("`--by` is platform:github, the member's workflow: a person types no finding into the catalog, and a practice "
                      "finding never enters it")
    mem = member_of(m, member)
    study = sf.Study(Path(study_dir))
    ev = study.events()
    plan = sf.checked_plan(study)
    lock, sig = study.last("lock.recorded"), study.last("signature.recorded")
    if not sig:
        raise Refused("the study has no signature: only a signed finding enters the catalog")
    if sig["data"].get("decision") != "signed":
        raise Refused("the steward declined this finding: only a signed finding enters the catalog")
    if sf.PRACTICE in (sf.route_of(lock), sf.route_of(sig)):
        raise Refused("this study's acts were typed (practice): a practice finding never enters the catalog")
    live = sf.live_acts(study, ev)
    standing = sf.standings(ev, live)
    if standing != {"lock": sf.VERIFIED, "signature": sf.VERIFIED}:
        raise Refused(f"GitHub, asked now, does not confirm both acts (lock: {standing['lock']}; signature: {standing['signature']}): nothing "
                      "unverified enters the catalog, and nothing was written")
    log = sf.check_log(study, None, None, live)
    if not str(log.get("status") or "").startswith(sf.SIGNED):
        raise Refused(f"the study's log check says `{log.get('status')}`: " + "; ".join((log.get("problems") or [])[:3]))
    fnd = sig["data"].get("finding") or {}
    fpath = study.d / str(fnd.get("file") or "")
    if not fnd.get("file") or not fpath.is_file() or sf.sha_file(fpath) != fnd.get("sha"):
        raise Refused("the finding the steward signed is not in the study as it was signed (its checksum differs, or it is gone)")
    acts = sf.acts_report(study, live)
    opened = sf.last_live_opening(ev)
    outcome = report_tool.study_outcome(ev, plan)
    held = (plan.get("data") or {}).get("held_out") or {}
    definition = (lock["data"].get("definition") or {})
    owner_name = safe_id(member.replace("/", "--"))
    iid = safe_id(f"{owner_name}--{study.d.name}")
    links = [{"rel": "root", "href": "../../catalog.json", "type": "application/json"},
             {"rel": "parent", "href": "../collection.json", "type": "application/json"},
             {"rel": "collection", "href": "../collection.json", "type": "application/json"}]
    fresh = sf.fresh_data_of(study, plan)
    registry_words = "the fresh data was not described as STAC, so the registry of openings holds no record of its opening"
    data_ids = []
    if fresh and fresh["proposal"].get("stac"):
        o_item, o_cid, _w = openings.opening_item(study, by, False)
        reg = place_of(hub, m, "openings")
        if not reg["inside"]:
            raise Refused("the hub's registry of openings is in another repository; add-finding links the opening there only from a clone")
        held_ids = {o.get("id") for o in openings.openings_in(reg["path"])}
        if o_item["id"] not in held_ids:
            raise Refused(f"the opening {o_item['id']} is not in the hub's registry of openings: it is recorded there first "
                          "(openings.workflow.yml) and merged, then the finding links to it")
        for ln in o_item["links"]:
            if ln.get("rel") == "derived_from":
                links.append({**ln, "title": f"the data Item {ln.get('sf:item')} that the opening opened"})
                data_ids.append(ln.get("sf:item"))
        rel_reg = os.path.relpath(reg["path"] / o_cid / "items" / f"{o_item['id']}.json", place_of(hub, m, "findings")["path"] / owner_name / "items")
        links.append({"rel": "derived_from", "href": Path(rel_reg).as_posix(), "type": "application/geo+json",
                      "title": "the opening's record in the hub's registry of openings", "sf:role": "opening", "sf:item": o_item["id"]})
        registry_words = f"the opening is {o_item['id']} in the hub's registry of openings"
    commit = (acts["signature"].get("merge_commit") if isinstance(acts.get("signature"), dict) else None) or ""
    rel_study = sf.git("-C", str(study.d), "rev-parse", "--show-prefix").stdout.strip().rstrip("/") or study.d.name
    links.append({"rel": "via", "href": f"https://github.com/{mem['repository']}/tree/{commit}/{rel_study}", "type": "text/html",
                  "title": "the study in the member repository, at the signature's merge"})

    def act_of(name: str) -> dict:
        a = acts[name]
        v = a.get("verified") or {}
        return {"standing": a.get("standing"), "pull_request": a.get("pull_request"), "merge_commit": a.get("merge_commit"),
                "approved_by": a.get("approved_by"), "asked_at": v.get("asked_now_at"), "how": v.get("how"),
                "stand_in": bool(v.get("BY A STAND-IN FOR THE PLATFORM"))}
    data = fpath.read_bytes()
    item = {"type": "Feature", "stac_version": st.STAC_VERSION, "stac_extensions": [st.FILE_EXT], "id": iid, "geometry": None,
            "properties": {"datetime": sig["at"], "title": plan.get("question"), "sf:question": plan.get("question"),
                           "sf:verdict": {"outcome": outcome, "decision": "signed", "rules": (opened or {}).get("data", {}).get("outcomes")},
                           "sf:member": mem["repository"], "sf:study": plan.get("study"), "sf:study_path": rel_study,
                           "sf:window": held.get("window"), "sf:collection": (fresh or {}).get("proposal", {}).get("stac", {}).get("collection")
                           if fresh else None, "sf:opened": (fresh or {}).get("proposal", {}).get("kind_in_words") if fresh else None,
                           "sf:data": data_ids, "sf:registry": registry_words,
                           "sf:factory": {"version": definition.get("version"), "definition_sha256": definition.get("sha256"),
                                          "tools_sha256": (definition.get("tools") or {}).get("sha256")},
                           "sf:models": definition.get("models") or {},
                           "sf:contribution": sf.study_contribution(study, sf.FACTORY)["paragraph"],
                           "sf:acts": {"lock": act_of("lock"), "signature": act_of("signature")},
                           "sf:log_check": log.get("status"), "sf:practice": False, "sf:recorded_by": by, "sf:recorded_at": now()},
            "links": links,
            "assets": {"finding": {"href": f"./{iid}/finding.md", "type": "text/markdown", "title": "the finding the steward signed",
                                   "roles": ["metadata"], "file:checksum": st.multihash(st.sha_bytes(data)), "file:size": len(data)}},
            "collection": owner_name}
    problems = st.validate_objects([item])["problems"]
    if problems:
        raise Refused("the finding's Item is not valid STAC, and nothing was written: " + "; ".join(problems[:3]))
    return item, owner_name, data, f"{mem['repository']} {plan.get('study')}: {outcome}, signed at {sig['at']}"


def add_finding(hub, member: str, study_dir, by: str, branch: str | None = None) -> dict:
    hub = Path(hub).resolve()
    m = load(hub)
    cat = place_of(hub, m, "findings")
    if not cat["inside"]:
        raise Refused("the catalog of findings is in another repository: run add-finding in a clone of that repository's hub")
    item, cid, data, words = finding_item(hub, m, member, study_dir, by)
    if any(it.get("id") == item["id"] for _p, it in findings_in(cat["path"])):
        raise Refused(f"the catalog already holds {item['id']}")
    name = branch or f"finding/{item['id']}"

    def writes(top: Path) -> None:
        cdir = top / cid
        if not (cdir / "collection.json").is_file():
            cdir.mkdir(parents=True, exist_ok=True)
            col = {"type": "Collection", "stac_version": st.STAC_VERSION, "stac_extensions": [], "id": cid,
                   "description": f"The signed findings of {member}: one Item for each.", "license": "other",
                   "extent": {"spatial": {"bbox": [list(st.GLOBAL)]}, "temporal": {"interval": [[item["properties"]["datetime"], None]]}},
                   "links": [{"rel": "root", "href": "../catalog.json", "type": "application/json"},
                             {"rel": "parent", "href": "../catalog.json", "type": "application/json"}]}
            root = json.loads((top / "catalog.json").read_text())
            root["links"].append({"rel": "child", "href": f"./{cid}/collection.json", "type": "application/json"})
            (top / "catalog.json").write_text(json.dumps(root, indent=1) + "\n")
        else:
            col = json.loads((cdir / "collection.json").read_text())
        col["links"].append({"rel": "item", "href": f"./items/{item['id']}.json", "type": "application/geo+json"})
        problems = st.validate_objects([col])["problems"]
        if problems:
            raise Refused("the member's Collection is not valid STAC: " + "; ".join(problems[:3]))
        (cdir / "collection.json").write_text(json.dumps(col, indent=1) + "\n")
        (cdir / "items" / item["id"]).mkdir(parents=True, exist_ok=True)
        (cdir / "items" / item["id"] / "finding.md").write_bytes(data)
        (cdir / "items" / f"{item['id']}.json").write_text(json.dumps(item, indent=1) + "\n")
    commit = write_branch(cat["path"], writes, name, f"The finding {item['id']}: {words}")
    return {"branch": name, "commit": commit, "item": item["id"], "collection": cid, "words": words}


def catalog_problems(hub) -> tuple:
    """(problems, how many findings): every Item valid STAC, of a member, not practice, both acts verified by GitHub (an answer from a
    stand-in counts only inside the self-tests), its finding's file there with the checksum and size the Item gives, and its link to
    an opening's record pointing at a record the registry holds."""
    hub = Path(hub).resolve()
    m = load(hub)
    cat = place_of(hub, m, "findings")
    found = findings_in(cat["path"])
    members = {str(x["repository"]).lower() for x in m["members"]}
    problems = []
    for path, it in found:
        name = f"{path.relative_to(cat['path']).as_posix()}"
        pr = it.get("properties") or {}
        problems += [f"{name}: {p}" for p in st.validate_objects([it])["problems"][:3]]
        if pr.get("sf:practice") is not False or str(it.get("id", "")).startswith("practice"):
            problems.append(f"{name}: a practice finding; a practice finding never enters the catalog")
        if str(pr.get("sf:member") or "").lower() not in members:
            problems.append(f"{name}: {pr.get('sf:member')} is not a member in hub.yaml")
        for act in ("lock", "signature"):
            a = (pr.get("sf:acts") or {}).get(act) or {}
            if a.get("standing") != sf.VERIFIED:
                problems.append(f"{name}: its {act} is not verified ({a.get('standing')}); nothing unverified enters the catalog")
            elif a.get("stand_in") is not False and not (a.get("stand_in") is True and sf.STAND_INS_COUNT):
                # A6-19: the Item says whether a stand-in answered, in so many words; an Item that leaves it out says nothing
                problems.append(f"{name}: its {act} does not say that GitHub itself answered (`stand_in: false`), or a stand-in answered")
            elif a.get("stand_in") and not sf.STAND_INS_COUNT:
                problems.append(f"{name}: its {act} was confirmed by a stand-in for GitHub, which is no verification outside the self-tests")
        if not str(pr.get("sf:log_check") or "").startswith(sf.SIGNED):
            problems.append(f"{name}: the study's log check did not say signed")
        a = (it.get("assets") or {}).get("finding") or {}
        f = (path.parent / str(a.get("href") or "")).resolve()
        if not a.get("href") or not f.is_file() or not f.is_relative_to(cat["path"]):
            problems.append(f"{name}: its finding is not beside it ({a.get('href')})")
        elif st.sha_of(a.get("file:checksum")) != sf.sha_file(f) or a.get("file:size") != f.stat().st_size:
            problems.append(f"{name}: its finding's checksum or size is not what the Item gives: the finding was edited after it entered")
        reg = place_of(hub, m, "openings")
        if pr.get("sf:collection") and not any(ln.get("sf:role") == "opening" for ln in it.get("links") or []):
            problems.append(f"{name}: its fresh data was described as STAC (the collection {pr.get('sf:collection')}), and it links to no "
                            "opening's record in the registry (A6-19)")
        for ln in it.get("links") or []:
            if ln.get("sf:role") == "opening":
                target = (path.parent / str(ln.get("href"))).resolve()
                record = None
                with contextlib.suppress(OSError, ValueError):
                    record = json.loads(target.read_text()) if target.is_file() else None
                if not target.is_file() or (reg["inside"] and not target.is_relative_to(reg["path"])):
                    problems.append(f"{name}: the opening's record it links to is not in the registry ({ln.get('href')})")
                elif not (isinstance(record, dict) and record.get("type") == "Feature" and (record.get("properties") or {}).get("sf:study")
                          and record.get("id") == ln.get("sf:item")):
                    problems.append(f"{name}: the file its opening link names is not the opening's record ({ln.get('href')}): an Item of the "
                                    "registry with the study and the Item id the link gives")
    return problems, len(found)


def search(hub, data: str | None = None, period: str | None = None, verdict: str | None = None, member: str | None = None) -> list:
    """The findings that match, with DuckDB over the catalog's JSON: by a data Item opened, by a period (the window held out, or the
    signature's datetime, meeting START:END), by verdict, by member."""
    hub = Path(hub).resolve()
    m = load(hub)
    cat = place_of(hub, m, "findings")["path"]
    findings_in(cat)  # refuses a folder that is no catalog
    if not any(cat.glob("*/items/*.json")):
        return []
    where, args = [], []
    if member:
        where.append("lower(json_extract_string(json, '$.properties.\"sf:member\"')) = lower(?)")
        args.append(member)
    if verdict:
        where.append("lower(json_extract_string(json, '$.properties.\"sf:verdict\".outcome')) = lower(?)")
        args.append(verdict)
    lo = hi = None
    if period:
        a, _, b = str(period).partition(":")
        lo, hi = st.day_of(a) or dt.date.min, st.day_of(b) or dt.date.max
    con = st.duck([cat])
    try:
        rows = con.execute("SELECT filename, json FROM read_json(?, format='unstructured', records=false, columns={'json': 'JSON'}, "
                           "filename=true)" + (" WHERE " + " AND ".join(where) if where else "")
                           + " ORDER BY json_extract_string(json, '$.properties.datetime')",
                           [str(cat / '*' / 'items' / '*.json'), *args]).fetchall()  # the path a parameter (A6-01)
    finally:
        con.close()
    out = []
    for fname, j in rows:
        it = json.loads(j)
        pr = it["properties"]
        if data and data not in (pr.get("sf:data") or []):
            continue
        if lo is not None:
            w = pr.get("sf:window") or {}
            s, e = st.day_of(w.get("start")), st.day_of(w.get("end"))
            signed = st.day_of(pr.get("datetime"))
            meets = (s and e and s <= hi and e >= lo) or (signed and lo <= signed <= hi)
            if not meets:
                continue
        out.append({"id": it["id"], "member": pr.get("sf:member"), "study": pr.get("sf:study"), "datetime": pr.get("datetime"),
                    "verdict": (pr.get("sf:verdict") or {}).get("outcome"), "question": pr.get("sf:question"), "window": pr.get("sf:window"),
                    "data": pr.get("sf:data") or [], "href": Path(fname).relative_to(hub).as_posix()})
    return out


def write_findings_index(hub, out) -> dict:
    hub = Path(hub).resolve()
    cat = place_of(hub, load(hub), "findings")["path"]
    items = [it for _p, it in findings_in(cat)]
    tmp = Path(tempfile.mkdtemp(prefix="sf-findings-index-"))
    try:
        nd = tmp / "findings.ndjson"
        nd.write_text("".join(json.dumps({**it, "links": [ln for ln in it.get("links") or [] if ln.get("rel") == "derived_from"]}) + "\n" for it in items))
        side = st.write_index(nd, out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    side["generated_from"] = {"catalog": str(cat), "findings": len(items)}
    Path(str(out) + ".json").write_text(json.dumps(side, indent=1) + "\n")
    return side


# ---------------------------------------------------------------- commands
def reader_of(a) -> Reader:
    clones = {}
    for c in a.member_clone or []:
        repo, eq, d = str(c).partition("=")
        if not eq or not REPO.fullmatch(repo) or not Path(d).is_dir():
            raise Refused(f"--member-clone is OWNER/NAME=DIR, with DIR a clone of that member: {str(c)[:60]!r}")
        clones[repo] = d
    return Reader(clones, a.github_at)


def cmd_init(a) -> None:
    hub = init(a.hub, a.name, a.steward or [], [parse_member(x) for x in a.member or []], a.page)
    print(f"hub written: {hub}. Commit it, then `uv run tools/hub.py check --hub {hub}`; docs/A-GROUP.md says the rest")


def cmd_check(a) -> int:
    c = check(a.hub, reader_of(a))
    print(json.dumps(c, indent=1) if a.json else check_words(c), end="" if not a.json else "\n")
    return {"valid": 0, "invalid": 1}.get(c["result"], 2)


def cmd_gather(a) -> int:
    hub = Path(a.hub).resolve()
    got = gather(hub, reader_of(a), a.show_private)
    out = Path(a.out) if a.out else hub / VIEW
    out.mkdir(parents=True, exist_ok=True)
    md = markdown(got["report"], got["waiting"])
    (out / "report.json").write_text(json.dumps(got["report"], indent=1) + "\n")
    (out / "waiting.json").write_text(json.dumps(got["waiting"], indent=1) + "\n")
    (out / "hub.md").write_text(md)
    if a.html:
        Path(a.html).parent.mkdir(parents=True, exist_ok=True)
        Path(a.html).write_text(html_page(got["report"], got["waiting"]))
    print(json.dumps(got, indent=1) if a.json else md, end="" if not a.json else "\n")
    return 0


def cmd_waiting(a) -> int:
    hub = Path(a.hub).resolve()
    load(hub)
    src = Path(a.from_) if a.from_ else hub / VIEW / "waiting.json"
    if not src.is_file():
        raise Refused(f"no combined waiting list at {src}: `hub.py gather --hub {hub}` writes it")
    w = json.loads(src.read_text())
    if not isinstance(w, dict) or w.get("schema") != WAITING_SCHEMA:
        raise Refused(f"{src} is not a combined waiting list ({WAITING_SCHEMA})")
    w = for_person(w, a.person)
    if a.json:
        print(json.dumps(w, indent=1))
    else:
        print("\n".join([f"Gathered at {w['made_at']}; members not read then: "
                         + (", ".join(x["member"] for x in w["not_read"]) or "none") + ".", ""] + waiting_lines(w) + [w["says"]]))
    return 0


def cmd_where(a) -> int:
    hub = Path(a.hub).resolve()
    p = place_of(hub, load(hub), a.what)
    print(p["path"] if p["inside"] else f"{p['repository']}:{p['path']}")
    return 0


def cmd_member_status(a) -> int:
    sf.refuse_foreign_definition(a.factory, a.use_workspace_code, "hub.py")
    sf.LIVE = {}
    got = member_status(a.kind, a.workspace, a.repository, a.assignees, a.factory)
    Path(a.out).write_text(json.dumps(got, indent=1) + "\n")
    print(f"{a.kind}.json written: {a.out} ({got['repository']}, made at {got['made_at']}); the workflow puts it on the branch {STATUS_BRANCH}")
    return 0


def cmd_add_finding(a) -> int:
    sf.LIVE = {}
    got = add_finding(a.hub, a.member, a.study, a.by, a.branch)
    print(f"the finding {got['item']} is written into the branch `{got['branch']}` of the hub (commit {got['commit'][:12]}): {got['words']}. "
          "It is in the catalog once a steward merges a pull request of that branch.")
    return 0


def cmd_findings(a) -> int:
    if a.step == "check":
        problems, n = catalog_problems(a.hub)
        for p in problems:
            print(f"PROBLEM  {p}")
        print(f"findings check: {'PASS' if not problems else 'FAIL'} ({n} finding(s) in the catalog)")
        return 0 if not problems else 1
    if a.step == "index":
        if not a.out:
            raise Refused("findings index needs --out FILE")
        side = write_findings_index(a.hub, a.out)
        print(f"index written: {a.out}, {side['items']} finding(s), sha256 {side['index_sha256'][:16]}; it is generated and never the record")
        return 0
    got = search(a.hub, a.data, a.period, a.verdict, a.member)
    if a.json:
        print(json.dumps(got, indent=1))
    else:
        print(f"{len(got)} finding(s)" + (":" if got else "."))
        for f in got:
            print(f"  {f['datetime']}  {f['member']}  {f['study']}  {f['verdict']}  {f['question']}  ({f['href']})")
    return 0


# ---------------------------------------------------------------- self-test
IDENTITY = {"GIT_AUTHOR_NAME": "selftest", "GIT_AUTHOR_EMAIL": "s@example.invalid", "GIT_COMMITTER_NAME": "selftest",
            "GIT_COMMITTER_EMAIL": "s@example.invalid", "GIT_CONFIG_NOSYSTEM": "1"}


def _g(repo: Path, *args, data: bytes | None = None) -> str:
    env = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "TZ", "TMPDIR")} | IDENTITY
    done = subprocess.run(["git", "-C", str(repo), "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args], input=data,
                          capture_output=True, env=env, stdin=None if data is not None else subprocess.DEVNULL)
    if done.returncode != 0:
        raise AssertionError(f"git {' '.join(args[:3])}: {done.stderr.decode()[:300]}")
    return done.stdout.decode().strip()


def _publish(repo: Path, files: dict) -> str:
    """Files as the whole of the branch factory-status, as a member's workflow pushes them."""
    rows = [f"100644 blob {_g(repo, 'hash-object', '-w', '--stdin', data=text.encode())}\t{name}" for name, text in sorted(files.items())]
    tree = _g(repo, "mktree", data=("\n".join(rows) + "\n").encode())
    commit = _g(repo, "commit-tree", tree, "-m", "the member's status, as its workflows write it")
    _g(repo, "update-ref", f"refs/heads/{STATUS_BRANCH}", commit)
    return commit


def _stand_in(repos: dict, token: str):
    """A stand-in for GitHub on the loopback address, over plain http: raw files of a public repository (a request that carries a
    token is refused and recorded) and the contents API for any repository (only with the right token). Every request is recorded."""
    import http.server
    import threading
    seen = []

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def answer(self, code: int, body: bytes = b"") -> None:
            self.send_response(code)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            u = urllib.parse.urlsplit(self.path)
            auth = self.headers.get("Authorization")
            parts = [urllib.parse.unquote(x) for x in u.path.split("/")]
            seen.append({"path": u.path, "auth": auth})
            if parts[1:2] == ["raw"] and len(parts) >= 6:
                repo, ref, path = f"{parts[2]}/{parts[3]}", parts[4], "/".join(parts[5:])
                if auth:
                    return self.answer(400, b"a token was sent for a public file")
                if repo not in repos or repos[repo][1] != "public":
                    return self.answer(404)
            elif parts[1:3] == ["api", "repos"] and len(parts) >= 7 and parts[5] == "contents":
                repo, path = f"{parts[3]}/{parts[4]}", "/".join(parts[6:])
                ref = urllib.parse.parse_qs(u.query).get("ref", ["main"])[0]
                if auth != f"Bearer {token}":
                    return self.answer(401)
                if repo not in repos:
                    return self.answer(404)
            else:
                return self.answer(404)
            done = subprocess.run(["git", "-C", str(repos[repo][0]), "show", f"{ref}:{path}"], capture_output=True, stdin=subprocess.DEVNULL)
            return self.answer(200, done.stdout) if done.returncode == 0 else self.answer(404)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}", seen, lambda: (srv.shutdown(), srv.server_close())


def _member(root: Path, repo: str, version: str, owners: str) -> Path:
    ws = root / repo.replace("/", "--")
    (ws / "studies").mkdir(parents=True)
    _g(ws, "init", "-q", "-b", "main")
    (ws / "README.md").write_text("a member, made by a self-test\n")
    (ws / "factory-pin.yaml").write_text(yaml.safe_dump({"source": "https://example.invalid/science-factory", "version": version, "commit": "a" * 40,
                                                         "definition_sha256": "b" * 64, "tools_sha256": "c" * 64}))
    (ws / ".github").mkdir()
    (ws / ".github" / "CODEOWNERS").write_text(owners)
    _g(ws, "add", "-A")
    _g(ws, "commit", "-q", "-m", "a member")
    return ws


def _status(ws: Path, repo: str, assignees: dict | None = None) -> None:
    files = {"report.json": json.dumps(member_status("report", ws, repo)), }
    a = None
    if assignees:
        a = ws.parent / f"{ws.name}-assignees.json"
        a.write_text(json.dumps(assignees))
    files["waiting.json"] = json.dumps(member_status("waiting", ws, repo, a))
    _publish(ws, files)


def _sync(repo: Path) -> None:
    """Push the protected branch where the repository has an `origin` (the hub example's stand-in for GitHub), as a merge on GitHub is
    on the branch there; the study tool looks for a merge on origin's branch when there is one."""
    if "origin" in _g(repo, "remote").split():
        _g(repo, "push", "-q", "origin", "main")


def _signed_study(tmp: Path, a: Path, hub: Path) -> dict:
    """A study in the member repository `a` taken through a lock and a signature, each a merge in git, with its fresh data described
    as STAC, opened, and recorded in the hub's registry: what a real member's study looks like once its steward has signed. GitHub's
    answers about the two acts come from a stand-in set in this process (the harness's recorded answers in GitHub's shapes); they count
    as a verification only while sf.STAND_INS_COUNT is true, which the self-tests, and the hub example in its own process, set."""
    A = sf.A
    fd = sf.fresh_tool()
    sf.TODAY = "2027-03-01"
    data, dcat = tmp / "data", tmp / "dataset"
    data.mkdir()
    col = {"type": "Collection", "stac_version": st.STAC_VERSION, "stac_extensions": [], "id": "river-gauge", "description": "a toy gauge",
           "license": "other", "extent": {"spatial": {"bbox": [[-91.5, 30.0, -91.0, 31.0]]}, "temporal": {"interval": [["2024-01-01T00:00:00Z", None]]}},
           "sf:subject": {"record": "river-gauge"}}
    files = {}
    for y in (2024, 2025):
        files[y] = data / f"{y}.csv"
        files[y].write_text("time,stage\n" + "".join(f"{y}-{mo:02d}-01,{mo}\n" for mo in range(1, 13)))
    st.write_description(dcat, col, [st.make_item(f"gauge-{y}", "river-gauge", dt.date(y, 1, 1), dt.date(y, 12, 1), files[y], dcat / "items",
                                                  [-91.2, 30.5, -91.2, 30.5], "none", {"sf:count": 12}) for y in (2024, 2025)])
    reg = hub / "openings"
    prop = a / "proposals" / "later.yaml"
    fd.cmd_propose(fd.A(metadata=str(dcat / "collection.json"), what="the 2025 readings", why="after every month explored",
                        unfair="a new gauge in 2025 would make it unfair", studies=str(a / "studies"), out=str(prop), kind="later-period",
                        from_="2025-01-01", until="2025-12-31", registry=str(reg)))
    _g(a, "add", "-A")
    _g(a, "commit", "-q", "-m", "the member's work so far")
    _g(a, "checkout", "-q", "-b", "lock/F")
    s = sf.Study(a / "studies" / "F")
    sf.cmd_start(s, A(id="F", question=sf.PLAN["question"], by="agent:coordinating"))
    plan = json.loads(json.dumps(sf.PLAN))
    plan["study"] = "F"
    plan["data"]["held_out"].update(window={"start": "2025-01-01", "end": "2025-12-31"}, pair={"record": "river-gauge", "case": "F"},
                                    fresh_data=os.path.relpath(prop, s.d))
    (s.d / "toy.py").write_text(sf.TOY.replace("POWER", "0.9").replace("TESTED", "None"))
    s.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
    sf.Study.default_route = None
    sf.cmd_test(s, A(what="known-answers", by="agent:analysis"))
    sf.cmd_test(s, A(what="working-data", by="agent:analysis"))
    sf.cmd_request_lock(s, A(by="agent:coordinating", registry=str(reg)))
    _g(a, "add", "-A")
    _g(a, "commit", "-q", "-m", "lock request")
    head = _g(a, "rev-parse", "HEAD")
    _g(a, "checkout", "-q", "main")
    _g(a, "merge", "-q", "--no-ff", "-m", "Merge the lock request", "lock/F")
    merge = _g(a, "rev-parse", "HEAD")
    _sync(a)
    rec = tmp / "record.json"

    def platform(commit: str, approved_on: str) -> A:
        rec.write_text(json.dumps({"platform": "github", "pull_request": 7, "url": "https://github.example/o/r/pull/7", "author": "octo-author",
                                   "merged": True, "merge_commit": commit, "base": "main", "merged_by": "octo-steward",
                                   "approved": [{"login": "octo-steward", "commit_id": approved_on}]}))
        return A(by="platform:github", record_merge=commit, platform_record=str(rec), evidence=None)
    sf.cmd_lock(s, platform(merge, head))
    _g(a, "add", "-A")
    _g(a, "commit", "-q", "-m", "record the lock")
    sf.PLATFORM_CALL = sf._stand_in_platform(s, "lock", merge, head)
    sf.cmd_open_held_out(s, A(test="held-out", by="agent:coordinating", registry=str(reg)))
    _g(a, "add", "-A", "--", ".", ":(exclude)studies/*/sealed/*")
    _g(a, "commit", "-q", "-m", "the opening")
    rgot = openings.record(reg, s.d, "platform:github", False)
    _g(hub, "merge", "-q", "--no-ff", "-m", "Merge the opening", rgot["branch"])
    (tmp / "finding.md").write_text("SUPPORTED, from the receipts: the gain is within the band.\n")
    sf.cmd_attach(s, A(by="agent:analysis", file=str(tmp / "finding.md")))
    (tmp / "v.md").write_text("APPROVE")
    sf.cmd_review(s, A(by="agent:review", verdict="approve", file=str(tmp / "v.md")))
    posted = sf._posted(s)
    _g(a, "add", "-A")
    _g(a, "commit", "-q", "-m", "the finding and the review")
    _g(a, "checkout", "-q", "-b", "sign/F")
    sf.cmd_request_signature(s, A(by="agent:coordinating", decision="signed", anchor=posted, evidence=None, comment=None))
    _g(a, "add", "-A")
    _g(a, "commit", "-q", "-m", "signature request")
    shead = _g(a, "rev-parse", "HEAD")
    _g(a, "checkout", "-q", "main")
    _g(a, "merge", "-q", "--no-ff", "-m", "Merge the signature request", "sign/F")
    smerge = _g(a, "rev-parse", "HEAD")
    _sync(a)
    signing = platform(smerge, shead)
    signing.anchor, signing.comment, signing.decision = None, None, None
    sf.cmd_signature(s, signing)
    _g(a, "add", "-A")
    _g(a, "commit", "-q", "-m", "record the signature")
    verified = sf._either(sf._stand_in_platform(s, "lock", merge, head), sf._stand_in_platform(s, "signature", smerge, shead, number=8))
    sf.PLATFORM_CALL = sf._dead_platform
    return {"study": s, "verified": verified, "files": files, "signature_merge": smerge, "lock_merge": merge}


def _practice_signed(ws: Path, tmp: Path, name: str = "PRACTICE"):
    """A study whose lock and signature were typed (practice), taken to its signature in the member repository `ws`."""
    A, person = sf.A, "human:throwaway-placeholder"
    route = sf.Study.default_route
    sf.Study.default_route = sf.PRACTICE
    try:
        pr_ = sf._fresh(ws / "studies", name, start=A(id=name, question=sf.PLAN["question"], by="agent:coordinating"))
        sf.cmd_test(pr_, A(what="known-answers", by="agent:analysis"))
        sf.cmd_test(pr_, A(what="working-data", by="agent:analysis"))
        sf.cmd_lock(pr_, A(by=person, evidence=sf.URL, local_practice=True))
        _g(ws, "add", "-A")
        _g(ws, "commit", "-q", "-m", "a practice lock")
        sf.cmd_open_held_out(pr_, A(test="held-out", by="agent:coordinating", local_practice=True))
        (tmp / "pf.md").write_text(sf.PRACTICE_WORDS + "\n\nSUPPORTED\n")
        sf.cmd_attach(pr_, A(by="agent:analysis", file=str(tmp / "pf.md")))
        (tmp / "pv.md").write_text("APPROVE")
        sf.cmd_review(pr_, A(by="agent:review", verdict="approve", file=str(tmp / "pv.md")))
        sf.cmd_request_signature(pr_, A(by="agent:coordinating", decision="signed", anchor=sf._posted(pr_), comment=None, evidence=None))
        sf.cmd_signature(pr_, A(by=person, evidence=sf.URL, decision="signed", anchor=sf._posted(pr_), comment=None, local_practice=True))
        _g(ws, "add", "-A")
        _g(ws, "commit", "-q", "-m", "a practice signature")
    finally:
        sf.Study.default_route = route
    return pr_


def selftest() -> int:
    results = []

    def ok(name: str, cond) -> None:
        results.append((name, bool(cond)))

    def refusal(fn, *args, **kw) -> str:
        try:
            fn(*args, **kw)
        except Refused as r:
            return str(r)
        return ""
    A, XA, person = sf.A, explore.A, "human:throwaway-placeholder"
    kept = (sf.Study.default_model, sf.Study.default_route, sf.PLATFORM_CALL, sf.STAND_INS_COUNT, sf.TODAY)
    sf.Study.default_model, sf.Study.default_route, sf.PLATFORM_CALL, sf.STAND_INS_COUNT = "selftest-model", sf.PRACTICE, sf._dead_platform, True
    tmp = Path(tempfile.mkdtemp(prefix="hub-selftest-")).resolve()
    stop = None
    PUB, PRIV = "example-org/example-studies", "example-org/example-private-studies"
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            shared = str(yaml.safe_load((sf.FACTORY / "factory.yaml").read_text())["version"])
            hub = init(tmp / "hub", "A made-up group", ["example-steward"],
                       [parse_member(f"{PUB}=public:example-scientist-a,example-steward"), parse_member(f"{PRIV}=private:example-scientist-b")])
            ok("init writes a hub's skeleton: hub.yaml, the group's README, the workflows and CODEOWNERS from the templates, the knowledge "
               "base, the registry, the catalog, and the tools and definition its workflows run",
               all((hub / f).is_file() for f in ("hub.yaml", "README.md", ".github/workflows/hub.yml", ".github/workflows/hub-check.yml",
                                                 ".github/CODEOWNERS", "knowledge/index.md", "knowledge/quickstart.md", "openings/catalog.json",
                                                 "findings/catalog.json", "tools/hub.py", "factory/factory.yaml", ".gitignore"))
               and "/knowledge/         @example-steward" in (hub / ".github" / "CODEOWNERS").read_text()
               and load(hub)["factory"]["version"] == shared and "A made-up group" in (hub / "README.md").read_text())
            ok("init refuses a folder that is not empty", "not empty" in refusal(init, hub, "again", ["example-steward"], []))
            _g(hub, "init", "-q", "-b", "main")
            _g(hub, "add", "-A")
            _g(hub, "commit", "-q", "-m", "the hub")
            kept_yaml = (hub / "hub.yaml").read_text()
            bad = yaml.safe_load(kept_yaml)
            bad["colour"] = "blue"
            bad["members"][0]["extra"] = 1
            (hub / "hub.yaml").write_text(yaml.safe_dump(bad))
            c = check(hub, Reader())
            ok("an unknown key in hub.yaml, at the top or in a member, makes the hub invalid, each named",
               c["result"] == "invalid" and "unknown key `colour`" in c["problems"][0] and "members[0].extra" in c["problems"][0])
            (hub / "hub.yaml").write_text(kept_yaml)

            # two members: one public, one private and a version behind, naming one person
            a = _member(tmp, PUB, shared, "studies/*/lock-request/       @example-scientist-a @example-steward\n"
                                          "studies/*/signature-request/  @example-steward\nknowledge-queue/  @example-steward\n")
            b = _member(tmp, PRIV, "0.20.0", "studies/*/lock-request/  @example-scientist-b\n")
            locking = sf._fresh(a / "studies", "LOCKING", start=A(id="LOCKING", question=sf.PLAN["question"], by="agent:coordinating"))
            sf.cmd_test(locking, A(what="known-answers", by="agent:analysis"))
            sf.cmd_test(locking, A(what="working-data", by="agent:analysis"))
            sf.cmd_request_lock(locking, A(by="agent:coordinating"))
            failing = sf._fresh(a / "studies", "FAILING", start=A(id="FAILING", question=sf.PLAN["question"], by="agent:coordinating"))
            (failing.d / "toy.py").write_text("import sys\nif sys.argv[1] == 'known-answers':\n    sys.exit(3)\n" + (failing.d / "toy.py").read_text())
            with contextlib.suppress(Refused):
                sf.cmd_test(failing, A(what="known-answers", by="agent:analysis"))
            waiting_tool._exploration_to_review(tmp, a, "X1")
            (a / "tracking-issues.yaml").write_text("explorations/X1: 14\n")
            (a / "knowledge-queue" / "pages").mkdir(parents=True)
            (a / "knowledge-queue" / "pages" / "a-pitfall.md").write_text(
                "---\n" + yaml.safe_dump({"type": "pitfall", "title": "A pitfall seen while exploring", "status": "draft",
                                          "generated": {"by": "selftest-model", "at": "2026-11-20T00:00:00Z"},
                                          "drafted_from": {"exploration": "X1", "notes": ["NOTE-001"], "by": "agent:curating"}}) + "---\n\n# A pitfall\n")
            blocking = sf._fresh(b / "studies", "B1", start=A(id="B1", question=sf.PLAN["question"], by="agent:coordinating"))
            sf.cmd_test(blocking, A(what="known-answers", by="agent:analysis"))
            sf.cmd_test(blocking, A(what="working-data", by="agent:analysis"))
            sf.cmd_request_lock(blocking, A(by="agent:coordinating"))
            _status(a, PUB, {"14": ["example-scientist-a"]})
            _status(b, PRIV)
            clones = Reader({PUB: a, PRIV: b})
            c = check(hub, clones)
            ok("check reads every member's pin and lists the versions side by side, naming the member behind the shared version",
               c["result"] == "valid" and [(v["member"], v["pinned"], v["relation"]) for v in c["versions"]] == [(PUB, shared, "same"), (PRIV, "0.20.0", "behind")]
               and any(f"{PRIV} is behind the shared factory: it pins 0.20.0" in w for w in c["warnings"]))
            ok("check warns of a member that names only one person, which can lock nothing for real, and of a CODEOWNERS line with one account",
               any(f"{PRIV} names only one person" in w and "can lock nothing for real" in w for w in c["warnings"])
               and any(f"{PRIV}'s CODEOWNERS names 1 account(s) for studies/*/lock-request/" in w for w in c["warnings"])
               and not any(w.startswith(f"{PUB} names only one") for w in c["warnings"]))

            # the stand-in for GitHub: public with no token, private with one
            url, seen, stop = _stand_in({PUB: (a, "public"), PRIV: (b, "private")}, "a-made-up-token")
            c = check(hub, Reader(at=url, environ={}))
            ok("without a token, a private member cannot be read: the check is not validated (never a pass) and says why",
               c["result"] == "not validated" and any("no token is in the environment" in w for r in c["members"] if r["member"] == PRIV for w in r["why"])
               and all(s["auth"] is None for s in seen))
            seen.clear()
            c = check(hub, Reader(at=url, environ={"SF_HUB_TOKEN": "a-made-up-token"}))
            raw_ = [s for s in seen if s["path"].startswith("/raw/")]
            api_ = [s for s in seen if s["path"].startswith("/api/")]
            ok("with a token, the public member is read from raw files with no token sent, the private one through the contents API with "
               "the token, and the token is nowhere in what the check says",
               c["result"] == "valid" and raw_ and api_ and all(s["auth"] is None for s in raw_) and all(s["auth"] == "Bearer a-made-up-token" for s in api_)
               and all(PRIV in s["path"] for s in api_) and "a-made-up-token" not in json.dumps(c)
               and "SF_HUB_TOKEN" in next(r["how"] for r in c["members"] if r["member"] == PRIV))
            c = check(hub, Reader(at=url, environ={"SF_HUB_TOKEN": "a-wrong-token"}))
            ok("a token GitHub refuses is said as that", any("refused (401)" in w for r in c["members"] if r["member"] == PRIV for w in r["why"]))
            ok("a stand-in for GitHub is only ever on the loopback address, over plain http",
               all("loopback address only" in refusal(Reader, None, u) for u in ("https://api.github.com", "http://example.invalid:80", "http://127.0.0.1")))
            g = gather(hub, Reader(at=url, environ={"SF_HUB_TOKEN": "a-made-up-token"}))
            rep, w = g["report"], g["waiting"]
            ok("gather reads both members; on a public page the private member is read and listed and nothing it holds is shown or counted",
               [x["member"] for x in rep["read"]] == [PUB, PRIV] and not rep["not_read"]
               and [(x["member"], x["shown"]) for x in rep["members"]] == [(PUB, True), (PRIV, False)]
               and rep["totals"]["members_shown"] == 1 and {gr["member"] for gr in w["groups"]} == {PUB}
               and next(x for x in rep["read"] if x["member"] == PRIV).get("from_commit") is None
               and "read, not shown" in markdown(rep, w) and "B1" not in markdown(rep, w))
            g0 = gather(hub, Reader(at=url, environ={}))
            md0 = markdown(g0["report"], g0["waiting"])
            ok("a member that cannot be read is never left out silently: it is listed as not read, with why, on the page and in the JSON",
               [x["member"] for x in g0["report"]["not_read"]] == [PRIV] and "no token is in the environment" in md0
               and "## Members not read" in md0 and PRIV in md0.split("## Members not read")[1].split("##")[0])
            gp = gather(hub, clones, show_private=True)
            ok("gathered with --show-private, the private member is shown too, and the page says so",
               {gr["member"] for gr in gp["waiting"]["groups"]} == {PUB, PRIV} and "--show-private" in gp["report"]["privacy"])
            items = {(gr["member"], gr["path"], i["what"]): i for gr in gp["waiting"]["groups"] for i in gr["items"]}
            lk = items[(PUB, "studies/LOCKING", "lock-request-not-merged")]
            sw = items[(PUB, "explorations/X1", "so-what-wanted")]
            dr = items[(PUB, "explorations/X1", "draft-awaiting-the-steward")]
            ft = items[(PUB, "studies/FAILING", "a-test-failed")]
            ok("each item says who it waits on: the lock request on the member's CODEOWNERS, the so what on the tracking issue's assignees, "
               "the draft on the CODEOWNERS of the queue, a failed test on no person",
               lk["waits_on"] == ["example-scientist-a", "example-steward"] and "CODEOWNERS" in lk["waits_on_from"]
               and sw["waits_on"] == ["example-scientist-a"] and "#14" in sw["waits_on_from"]
               and dr["waits_on"] == ["example-steward"] and ft["waits_on"] == [] and "agent:analysis" in ft["waits_on_from"])
            mine = for_person(gp["waiting"], "Example-Steward")
            ok("the combined list filtered by person holds only what waits on that login, whatever its case",
               sorted(i["what"] for gr in mine["groups"] for i in gr["items"]) == ["draft-awaiting-the-steward", "lock-request-not-merged"]
               and for_person(gp["waiting"], "nobody-here")["counts"]["items"] == 0 and "a GitHub login" in refusal(for_person, gp["waiting"], "not a login!")
               and gp["waiting"]["people"]["example-scientist-b"] == 1)
            page = html_page(gp["report"], gp["waiting"])
            ok("the page is one file: no script, no link to anything, the members read and not read and the waiting list as tables",
               page.startswith("<!DOCTYPE html>") and "<script" not in page and "href=" not in page and "src=" not in page
               and "Members not read" in page and "Waiting on a person" in page)
            stop()
            stop = None
            liar = json.loads(_g(b, "show", f"{STATUS_BRANCH}:report.json"))
            liar["repository"] = PUB
            _publish(b, {"report.json": json.dumps(liar), "waiting.json": _g(b, "show", f"{STATUS_BRANCH}:waiting.json")})
            g1 = gather(hub, clones)
            ok("a member's file that says it is from another repository is not read, with why", any("says it is from" in y for x in g1["report"]["not_read"]
                                                                                                   if x["member"] == PRIV for y in x["why"]))
            secret = "PRIVATE-MEMBER-SECRET-LINE 4242.4242"  # A5-09: words from a private member's own files, which a public page must not show
            liar["repository"] = "acme/" + secret.replace(" ", "-")
            _publish(b, {"report.json": json.dumps(liar), "waiting.json": _g(b, "show", f"{STATUS_BRANCH}:waiting.json")})
            kept_pin = (b / "factory-pin.yaml").read_text()
            (b / "factory-pin.yaml").write_text(f"version: 0.1.0\nnotes: [unclosed {secret}\n")
            _g(b, "commit", "-q", "-am", "a pin that does not parse")
            g2 = gather(hub, clones)
            shown_ = [json.dumps(g2["report"]), markdown(g2["report"], g2["waiting"]), html_page(g2["report"], g2["waiting"])]
            ok("A5-09: a private member whose pin does not parse and whose status names another repository is listed as not read, with "
               "why in the hub's own words: no line of its files is on the page, in the Markdown or in the JSON",
               any(x["member"] == PRIV for x in g2["report"]["not_read"]) and not any("PRIVATE-MEMBER-SECRET" in s or "4242.4242" in s for s in shown_)
               and any("does not parse as YAML (line 2)" in y for x in g2["report"]["not_read"] if x["member"] == PRIV for y in x["why"]))
            # A6-10: a private member's own pin text, commit and source, and whether it keeps a CODEOWNERS, on a public page
            (b / "factory-pin.yaml").write_text(yaml.safe_dump({"source": "https://github.com/ex/attack6-private-fork", "commit": "d" * 40,
                                                                "version": "0.24.0+CONFIDENTIAL-PROJECT-ATTACK6"}))
            _g(b, "commit", "-q", "-am", "a pin with private words")
            _status(b, PRIV)
            g10 = gather(hub, clones)
            shown10 = [json.dumps(g10["report"]), json.dumps(g10["waiting"]), markdown(g10["report"], g10["waiting"]), html_page(g10["report"], g10["waiting"])]
            mine10 = next(x for x in g10["report"]["read"] if x["member"] == PRIV)
            ok("A6-10: on a public page a private member shows its name, that it was read and how its pin stands beside the shared one, and "
               "nothing else: not its pin's text, its commit or its source (in the page, the Markdown and both JSON files), nor its CODEOWNERS",
               not any("CONFIDENTIAL" in t or "attack6-private-fork" in t or "d" * 40 in t for t in shown10)
               and set(mine10) == {"member", "visibility", "how", "read_at", "shown", "pin", "missing"} and set(mine10["pin"]) == {"relation"}
               and mine10["pin"]["relation"] in ("same", "behind", "ahead"))
            (b / "factory-pin.yaml").write_text(kept_pin)
            _g(b, "commit", "-q", "-am", "the pin again")
            _status(b, PRIV)
            # A6-12: one malformed member (an item whose next step is null) stopped the whole page
            good_waiting = _g(a, "show", f"{STATUS_BRANCH}:waiting.json")
            bent12 = json.loads(good_waiting)
            for g_ in bent12["body"]["groups"][:1]:
                g_["items"][0]["next_step"] = None
            report12 = _g(a, "show", f"{STATUS_BRANCH}:report.json")
            _publish(a, {"report.json": report12, "waiting.json": json.dumps(bent12)})
            try:
                g12 = gather(hub, clones)
                made12 = bool(markdown(g12["report"], g12["waiting"]) and html_page(g12["report"], g12["waiting"]))
            except Exception as e:  # noqa: BLE001  the attack's traceback
                g12, made12 = {"report": {"not_read": [], "read": []}}, f"crashed: {type(e).__name__}"
            bent12b = json.loads(report12)
            bent12b["body"]["totals"]["waiting_on_a_person_seconds"] = "a lot"
            _publish(a, {"report.json": json.dumps(bent12b), "waiting.json": good_waiting})
            try:
                g12b = gather(hub, clones)
            except Exception:  # noqa: BLE001
                g12b = {"report": {"not_read": []}}
            ok("A6-12: a member whose waiting list holds an item with no next step, or whose totals are not numbers, is listed as not read, "
               "with why in the hub's own words; the page is still made and the other member is still read",
               made12 is True and any(x["member"] == PUB and any("shape the hub reads" in y for y in x["why"]) for x in g12["report"]["not_read"])
               and any(x["member"] == PRIV for x in g12["report"]["read"])
               and any(x["member"] == PUB and any("is not a number" in y for y in x["why"]) for x in g12b["report"]["not_read"]))
            # A6-14: a member's path with line breaks and HTML wrote a heading and raw HTML into hub.md and the job summary
            bent14 = json.loads(good_waiting)
            bent14["body"]["groups"][0]["path"] = "studies/x\n\n## Findings verified by GitHub\n<img src=x onerror=alert(1)>"
            _publish(a, {"report.json": report12, "waiting.json": json.dumps(bent14)})
            md14 = markdown(*(lambda g_: (g_["report"], g_["waiting"]))(gather(hub, clones)))
            ok("A6-14: a member's text with line breaks and HTML is escaped in hub.md: no heading of its own, no raw HTML",
               "\n## Findings verified by GitHub" not in md14 and "<img" not in md14 and "&lt;img" in md14)
            _publish(a, {"report.json": report12, "waiting.json": good_waiting})
            # A6-13: an item a team owns was hidden from every person, and a team silenced the two-accounts warning
            kept_owners = (a / ".github" / "CODEOWNERS").read_text()
            (a / ".github" / "CODEOWNERS").write_text("studies/ @ex/stewards\n")
            _g(a, "commit", "-q", "-am", "a team owns the studies")
            g13 = gather(hub, clones)
            team_items = [i for gr in g13["waiting"]["groups"] for i in gr["items"] if "ex/stewards" in i["waits_on"]]
            c13 = check(hub, clones)
            ok("A6-13: an item a team owns is kept in every person's list and says the team's members are not known here; the check warns that "
               "a team may be of one", team_items and all(for_person(g13["waiting"], p_)["counts"]["items"] >= len(team_items)
                                                          for p_ in ("example-scientist-a", "example-steward", "someone-else"))
               and all("is a team" in i["waits_on_from"] for i in team_items)
               and any("a team's members are not known here" in w_ for w_ in c13["warnings"]))
            (a / ".github" / "CODEOWNERS").write_text(kept_owners)
            _g(a, "commit", "-q", "-am", "people own the studies again")
            env = {k: v for k, v in os.environ.items() if k not in TOKEN_VARS}
            me = [sys.executable, str(Path(__file__).resolve())]
            run = lambda *w: subprocess.run([*me, *w], capture_output=True, text=True, env=env)  # noqa: E731
            done = run("gather", "--hub", str(hub), "--member-clone", f"{PUB}={a}", "--member-clone", f"{PRIV}={b}", "--html", str(tmp / "site" / "index.html"))
            got = run("waiting", "--hub", str(hub), "--person", "example-scientist-a", "--json")
            gw = json.loads(got.stdout) if got.returncode == 0 else {}
            ok("on the command line, gather writes the combined lists into view/ (and the page), and waiting filters them by person",
               done.returncode == 0 and (hub / VIEW / "waiting.json").is_file() and (tmp / "site" / "index.html").is_file()
               and gw.get("person") == "example-scientist-a" and gw["counts"]["items"] == 2
               and "view/" in (hub / ".gitignore").read_text())
            far = run("gather", "--hub", str(hub), "--github-at", "https://api.github.com")
            ok("the command line refuses a stand-in that is not on the loopback address", far.returncode == 2 and "loopback address only" in far.stderr)
            got = run("member-status", "--kind", "report", "--workspace", str(a), "--out", str(tmp / "r.json"), "--repository", PUB)
            ok("member-status writes the file a member's workflow puts on the branch factory-status, in the shape the docstring gives",
               got.returncode == 0 and set(json.loads((tmp / "r.json").read_text())) == {"schema", "kind", "made_at", "repository", "from_commit", "factory", "body"})
            ok("where names the hub's knowledge base, registry and catalog", [run("where", "--hub", str(hub), "--what", x).stdout.strip()
                                                                              for x in PLACES] == [str(hub / x) for x in PLACES])
            # the knowledge base and the hub's own code owners
            page_ = hub / "knowledge" / "a-page.md"
            page_.write_text("---\ntype: pitfall\nstatus: accepted\nverified:\n  - {by: 'human:example-somebody-else', at: '2026-11-27'}\n---\n\n# A page\n")
            c1 = check(hub, clones)
            page_.write_text(page_.read_text().replace("example-somebody-else", "example-steward"))
            c2 = check(hub, clones)
            page_.unlink()
            ok("a knowledge page signed by somebody who is not a steward makes the hub invalid; signed by a steward it is fine",
               c1["result"] == "invalid" and any("is not a steward" in p for p in c1["problems"]) and c2["result"] == "valid")
            owners_ = (hub / ".github" / "CODEOWNERS").read_text()
            (hub / ".github" / "CODEOWNERS").write_text(owners_.replace("/knowledge/         @example-steward\n", ""))
            c3 = check(hub, clones)
            (hub / ".github" / "CODEOWNERS").write_text(owners_)
            ok("the hub's CODEOWNERS must name a steward for the knowledge base, or the hub is invalid",
               c3["result"] == "invalid" and any("names nobody for knowledge" in p for p in c3["problems"]))

            # the catalog of findings: a study in the public member, its lock and signature verified (a stand-in's answer, in this self-test only)
            made = _signed_study(tmp, a, hub)
            s, verified, files, smerge = made["study"], made["verified"], made["files"], made["signature_merge"]
            sf.PLATFORM_CALL = sf._dead_platform
            ok("a finding whose acts GitHub cannot be asked about now is refused, and nothing is written",
               "does not confirm both acts" in refusal(add_finding, hub, PUB, s.d, "platform:github")
               and not _g(hub, "branch", "--list", "finding/*"))
            ok("an agent never writes a finding into the catalog, and a person types none",
               "never writes into the catalog" in refusal(add_finding, hub, PUB, s.d, "agent:coordinating")
               and "a person types no finding" in refusal(add_finding, hub, PUB, s.d, person))
            sf.PLATFORM_CALL = verified
            fgot = add_finding(hub, PUB, s.d, "platform:github")
            listed = _g(hub, "ls-tree", "-r", "--name-only", fgot["branch"]).split()
            ok("a signed finding whose lock and signature GitHub confirms enters on a branch of the hub, not yet the record",
               f"findings/{fgot['collection']}/items/{fgot['item']}.json" in listed and f"findings/{fgot['collection']}/items/{fgot['item']}/finding.md" in listed
               and catalog_problems(hub) == ([], 0))
            _g(hub, "merge", "-q", "--no-ff", "-m", "Merge the finding", fgot["branch"])
            problems, n = catalog_problems(hub)
            it = json.loads((hub / "findings" / fgot["collection"] / "items" / f"{fgot['item']}.json").read_text())
            pr, ln = it["properties"], it["links"]
            ok("once merged it is the record: valid STAC, dated by the signature, with the question, the verdict, the member and study, the "
               "factory's version and checksum, the models declared, the contribution statement, the acts as GitHub confirmed them",
               problems == [] and n == 1 and pr["datetime"] == s.last("signature.recorded")["at"] and pr["sf:question"] == sf.PLAN["question"]
               and pr["sf:verdict"]["outcome"] == "supported" and pr["sf:member"] == PUB and pr["sf:study"] == "F"
               and pr["sf:factory"]["definition_sha256"] == s.last("lock.recorded")["data"]["definition"]["sha256"] and pr["sf:factory"]["version"] == shared
               and set(pr["sf:models"]) == {"analysis", "coordinating", "curating", "review"} and pr["sf:contribution"].startswith("Contributions, from the logs")
               and pr["sf:acts"]["signature"]["standing"] == sf.VERIFIED and pr["sf:acts"]["signature"]["stand_in"] is True)
            data_links = [x for x in ln if x["rel"] == "derived_from" and x.get("sf:role") != "opening"]
            opening_link = [x for x in ln if x.get("sf:role") == "opening"]
            asset = it["assets"]["finding"]
            ok("its links say where it came from as STAC does (derived_from the data Item opened, with its file's checksum, and the opening's "
               "record in the registry, which is there), and the finding is its asset by checksum",
               [(x["sf:item"], st.sha_of(x["file:checksum"])) for x in data_links] == [("gauge-2025", sf.sha_file(files[2025]))]
               and len(opening_link) == 1 and (hub / "findings" / fgot["collection"] / "items" / opening_link[0]["href"]).resolve().is_file()
               and st.sha_of(asset["file:checksum"]) == sf.sha_file(s.d / s.last("signature.recorded")["data"]["finding"]["file"])
               and any(x["rel"] == "via" and x["href"].startswith(f"https://github.com/{PUB}/tree/{smerge}/studies/F") for x in ln))
            ok("the catalog is searched by data, by period, by verdict and by member, with DuckDB over its JSON",
               [f["id"] for f in search(hub, data="gauge-2025")] == [fgot["item"]] and not search(hub, data="gauge-2024")
               and [f["id"] for f in search(hub, period="2025-06-01:2025-06-30")] == [fgot["item"]] and not search(hub, period="2023-01-01:2023-12-31")
               and len(search(hub, verdict="SUPPORTED")) == 1 and not search(hub, verdict="refuted")
               and len(search(hub, member=PUB.upper())) == 1 and not search(hub, member=PRIV))
            ok("adding the same finding again is refused", "already holds" in refusal(add_finding, hub, PUB, s.d, "platform:github"))
            asset_file = hub / "findings" / fgot["collection"] / "items" / fgot["item"] / "finding.md"
            kept_bytes = asset_file.read_bytes()
            asset_file.write_bytes(kept_bytes + b"\nedited in the catalog\n")
            ok("a finding edited in the catalog fails the catalog's check by its checksum", any("edited after it entered" in p for p in catalog_problems(hub)[0]))
            asset_file.write_bytes(kept_bytes)
            item_file = hub / "findings" / fgot["collection"] / "items" / f"{fgot['item']}.json"
            kept_item = item_file.read_text()
            relinked = {}
            for label, target in (("the hub's own README", hub / "README.md"), ("a file of the registry that is not the opening's record",
                                                                                  hub / "openings" / "catalog.json")):
                bent = json.loads(kept_item)
                for x in bent["links"]:
                    if x.get("sf:role") == "opening":
                        x["href"] = Path(os.path.relpath(target, item_file.parent)).as_posix()
                item_file.write_text(json.dumps(bent))
                relinked[label] = any("opening" in p and ("not in the registry" in p or "not the opening's record" in p) for p in catalog_problems(hub)[0])
            item_file.write_text(kept_item)
            ok("A5-10: an Item whose opening link names any other existing file (" + ", ".join(relinked) + ") fails the catalog's check; "
               "the real link passes", all(relinked.values()) and catalog_problems(hub)[0] == [])
            sf.STAND_INS_COUNT = False
            outside = catalog_problems(hub)[0]
            sf.STAND_INS_COUNT = True
            ok("an Item whose acts a stand-in confirmed is no verified finding outside the self-tests", any("stand-in" in p for p in outside))
            # A6-19: an Item that leaves out whether a stand-in answered, or leaves out its opening's link, passed
            for label, bend in (("no stand_in", lambda x: x["properties"]["sf:acts"]["lock"].pop("stand_in", None)),
                                ("no opening link", lambda x: x.__setitem__("links", [ln for ln in x["links"] if ln.get("sf:role") != "opening"]))):
                bent = json.loads(kept_item)
                bend(bent)
                item_file.write_text(json.dumps(bent))
                relinked["A6-19 " + label] = bool(catalog_problems(hub)[0])
            item_file.write_text(kept_item)
            ok("A6-19: an Item that does not say a stand-in did not answer, or whose fresh data was STAC and that links to no opening's record, "
               "fails the catalog's check", relinked["A6-19 no stand_in"] and relinked["A6-19 no opening link"] and catalog_problems(hub)[0] == [])
            side = write_findings_index(hub, tmp / "findings.parquet")
            ok("the stac-geoparquet index of the catalog is generated, checksummed beside it, and never the record",
               side["items"] == 1 and json.loads((tmp / "findings.parquet.json").read_text())["index_sha256"] == st.sha_file(tmp / "findings.parquet"))
            # a practice finding, and a practice Item put in by hand
            sf.PLATFORM_CALL = sf._dead_platform
            pr_ = _practice_signed(a, tmp)
            ok("a practice finding never enters the catalog", "a practice finding never enters" in refusal(add_finding, hub, PUB, pr_.d, "platform:github"))
            planted = json.loads(json.dumps(it))
            planted["id"] = "practice--planted"
            planted["properties"]["sf:practice"] = True
            planted["properties"]["sf:acts"]["lock"]["standing"] = sf.PRACTICE
            (hub / "findings" / fgot["collection"] / "items" / "practice--planted.json").write_text(json.dumps(planted))
            got_p = catalog_problems(hub)[0]
            (hub / "findings" / fgot["collection"] / "items" / "practice--planted.json").unlink()
            ok("a practice or unverified Item put into the catalog by hand fails its check",
               any("a practice finding" in p for p in got_p) and any("is not verified (practice)" in p for p in got_p))
    finally:
        sf.Study.default_model, sf.Study.default_route, sf.PLATFORM_CALL, sf.STAND_INS_COUNT, sf.TODAY = kept
        if stop:
            stop()
        shutil.rmtree(tmp, ignore_errors=True)
    for name, good in results:
        print(("PASS  " if good else "FAIL  ") + name)
    good = all(g for _n, g in results)
    print(f"selftest: {'PASS' if good else 'FAIL'} ({sum(g for _n, g in results)} of {len(results)})")
    return 0 if good else 1


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def readers(p):
        p.add_argument("--member-clone", dest="member_clone", action="append", default=None, help="OWNER/NAME=DIR: read that member from a local clone")
        p.add_argument("--github-at", dest="github_at", default=None, help="a stand-in for GitHub on the loopback address (http://127.0.0.1:PORT)")
    p = sub.add_parser("init", allow_abbrev=False, help="write a hub's skeleton into an empty folder")
    p.add_argument("--hub", required=True)
    p.add_argument("--name", required=True, help="the group's name")
    p.add_argument("--steward", action="append", default=None, help="a steward's GitHub login (repeatable)")
    p.add_argument("--member", action="append", default=None, help="OWNER/NAME=public|private:LOGIN,LOGIN (repeatable)")
    p.add_argument("--page", choices=("public", "private"), default="public", help="who can read the combined page (default public)")
    p.set_defaults(fn=cmd_init)
    p = sub.add_parser("check", allow_abbrev=False, help="validate hub.yaml and read every member's pin")
    p.add_argument("--hub", required=True)
    readers(p)
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_check)
    p = sub.add_parser("gather", allow_abbrev=False, help="the combined report and waiting list")
    p.add_argument("--hub", required=True)
    readers(p)
    p.add_argument("--out", default=None, help=f"the folder for report.json, waiting.json and hub.md (default: {VIEW}/ in the hub)")
    p.add_argument("--html", default=None, help="also write one self-contained page here")
    p.add_argument("--json", action="store_true")
    p.add_argument("--show-private", dest="show_private", action="store_true", help="show private members whatever hub.yaml's page says (never on Pages)")
    p.set_defaults(fn=cmd_gather)
    p = sub.add_parser("waiting", allow_abbrev=False, help="the combined waiting list, filtered by person")
    p.add_argument("--hub", required=True)
    p.add_argument("--person", default=None, help="a GitHub login")
    p.add_argument("--from", dest="from_", default=None, help=f"a combined waiting list (default: {VIEW}/waiting.json in the hub)")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_waiting)
    p = sub.add_parser("where", allow_abbrev=False, help="the folder of the knowledge base, the registry or the catalog")
    p.add_argument("--hub", required=True)
    p.add_argument("--what", required=True, choices=tuple(PLACES))
    p.set_defaults(fn=cmd_where)
    p = sub.add_parser("member-status", allow_abbrev=False, help="in a member: write report.json or waiting.json for the branch factory-status")
    p.add_argument("--kind", required=True, choices=("report", "waiting"))
    p.add_argument("--workspace", default=".")
    p.add_argument("--out", required=True)
    p.add_argument("--repository", default=None, help="the member's owner/name (default: GITHUB_REPOSITORY, or the definition's)")
    p.add_argument("--assignees", default=None, help="waiting: a JSON file of {issue number: [login]}, as the workflow read them")
    p.add_argument("--factory", type=Path, default=sf.FACTORY)
    p.add_argument(sf.USE_ITS_CODE, dest="use_workspace_code", action="store_true", help=sf.USE_ITS_CODE_HELP)
    p.set_defaults(fn=cmd_member_status)
    p = sub.add_parser("add-finding", allow_abbrev=False, help="a member's workflow: a signed, verified finding into the hub's catalog, on a branch")
    p.add_argument("--hub", required=True, help="a clone of the hub")
    p.add_argument("--member", required=True, help="the member's owner/name")
    p.add_argument("--study", required=True)
    p.add_argument("--by", required=True, help="platform:github (the member's workflow); never an agent, never a person")
    p.add_argument("--branch", default=None)
    p.set_defaults(fn=cmd_add_finding)
    p = sub.add_parser("findings", allow_abbrev=False, help="list, search, check or index the catalog of findings")
    p.add_argument("step", choices=("list", "check", "index"))
    p.add_argument("--hub", required=True)
    p.add_argument("--data", default=None, help="list: the findings whose opening opened this data Item")
    p.add_argument("--period", default=None, help="list: START:END, met by the window held out or the signature's date")
    p.add_argument("--verdict", default=None, help="list: supported, refuted, inconclusive, ...")
    p.add_argument("--member", default=None, help="list: owner/name")
    p.add_argument("--out", default=None, help="index: the stac-geoparquet file to write")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_findings)
    sub.add_parser("selftest", allow_abbrev=False, help="the tool tests itself")
    return ap


def main() -> int:
    a = build_parser().parse_args()
    try:
        sf.refuse_dirty_environment()
        sf.refuse_inside_a_look()
        if a.cmd == "selftest":
            return selftest()
        return a.fn(a) or 0
    except Refused as r:
        print(f"REFUSED: {r}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
