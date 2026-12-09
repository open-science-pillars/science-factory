#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml", "duckdb"]
# ///
"""hub: one view across the study repositories of a group that shares one factory.

A hub is a git repository of its own, kept by a group of scientists who
share one factory and work in several study repositories (its members). It
holds `hub.yaml` (the group, the factory they share and its version, the
members and the people who work in each) and the group's knowledge base (a
wiki in the OpenWiki layout), and its workflows rebuild one combined page
for GitHub Pages: what each member is doing and what waits on whom. It
keeps no studies. This tool runs no language model. The shared registry of
unblindings, the catalog of findings and the timeline across members were
removed at factory version 0.42.0: members share no record of unblindings, so a
window one member opened is not refused in another.

Commands.

  init          write a hub's skeleton into an empty folder: hub.yaml, a README for
                the group, .github/ workflows and CODEOWNERS from the templates in
                factory/harnesses/github/hub/, the knowledge base, and a copy of
                tools/ and factory/ for its workflows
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
  where         the folder of the hub's knowledge base
  member-status in a member repository: write report.json or waiting.json, as the
                member's workflows put them on the branch factory-status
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
  hub.py init --hub DIR --name NAME [--responsible-scientist LOGIN ...] [--member OWNER/NAME=VISIBILITY:LOGIN,LOGIN ...] [--page public|private]
  hub.py check --hub DIR [--member-clone OWNER/NAME=DIR ...] [--github-at URL] [--json]
  hub.py gather --hub DIR [--member-clone ...] [--github-at URL] [--out DIR] [--html FILE] [--json] [--show-private]
  hub.py waiting --hub DIR [--person LOGIN] [--from FILE] [--json]
  hub.py where --hub DIR --what knowledge
  hub.py member-status --kind report|waiting --workspace DIR --out FILE [--repository OWNER/NAME] [--assignees FILE]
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
"""
import sys

sys.dont_write_bytecode = True
# The clean start, the uv configuration guard and the source-only loader, held once in tools/_start.py and run from its
# source text before anything is imported (docs/WHAT-IS-ENFORCED.md, rows 1.19 and 1.34).
_start = __file__.replace("\\", "/").rpartition("/")[0] + "/_start.py"
exec(compile(open(_start, encoding="utf-8").read(), _start, "exec", dont_inherit=True), globals())

import argparse  # noqa: E402
import contextlib  # noqa: E402
import datetime as dt  # noqa: E402
import html  # noqa: E402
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


HERE = Path(__file__).resolve().parent


waiting_tool = neighbour("waiting")  # it loads the exploring tool, which loads the study tool: one copy of each
explore, sf = waiting_tool.explore, waiting_tool.sf
report_tool = neighbour("report")
common = neighbour("common")  # what the tools share: the time, git by policy, the words of a refusal inside an analysis
settings_tool = neighbour("settings")  # the settings in layers: hub.yaml's `settings` is the group's layer (factory version 0.52.0)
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
HUB_KEYS = ("schema", "name", "about", "factory", "page", "responsible_scientists", "members", "knowledge", "settings")
FACTORY_KEYS = ("source", "version", "commit")
MEMBER_KEYS = ("repository", "visibility", "people", "branch", "about")
PLACES = {"knowledge": "knowledge"}
TEMPLATES = sf.FACTORY / "harnesses" / "github" / "hub"
VIEW = "view"  # where gather writes, inside the hub, by default; the hub's .gitignore leaves it out of git
MOST = 20 * 1024 * 1024
CODEOWNERS_AT = (".github/CODEOWNERS", "CODEOWNERS", "docs/CODEOWNERS")
PRIVACY = {"public": ("This page is public: anyone with its address can read it. It shows each public member's studies and exploratory studies, "
                      "their stages, the time each waited on a person and, once held-out data was unblinded, the outcome. A private member is "
                      "read and listed, and what it holds is not shown here (hub.yaml says `page: public`)."),
           "private": ("hub.yaml says `page: private`: this page shows every member, private ones included, outcomes included. Publish it "
                       "only where its readers may see all of them (Pages with access control, or not at all).")}
SAYS = ("Gathered from each member's own report and waiting list, as its workflows wrote them; nothing here is decided or ranked. "
        "A standing is what the member's workflow was told when it ran, and is not asked of GitHub again here.")


now = common.now


# ---------------------------------------------------------------- the manifest
def place_of(hub: Path, m: dict, what: str) -> dict:
    """Where the knowledge base lives: {"inside": True, "path": folder} for a folder of the hub,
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
        return ["hub.yaml is a mapping of keys (schema, name, factory, page, responsible scientists, members, and optionally knowledge, about)"]
    out += [f"unknown key `{k}` in hub.yaml (the keys are {', '.join(HUB_KEYS)})" for k in m if k not in HUB_KEYS]
    if m.get("schema") != HUB_SCHEMA:
        out.append(f"`schema` is {HUB_SCHEMA}")
    if "settings" in m:  # the group's settings, the layer above every study's own (docs/SETTINGS.md); a member copies them in as group-settings.yaml
        out += settings_tool.block_values(m["settings"], "hub.yaml's `settings`", group_too=True)["problems"]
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
            out.append("`factory.version` is the factory's version the group shares, such as 0.22.0")
        if f.get("commit") is not None and not re.fullmatch(r"[0-9a-f]{40,64}", str(f.get("commit"))):
            out.append("`factory.commit`, when given, is the full checksum of a commit of the source")
    if m.get("page") not in ("public", "private"):
        out.append("`page` says who can read the combined page: public (a private member is then listed and not shown) or private")
    responsible_scientists = m.get("responsible_scientists")
    if not isinstance(responsible_scientists, list) or not responsible_scientists:
        out.append("`responsible scientists` lists the GitHub logins of the people who approve the group's knowledge (at least one)")
    else:
        out += [f"`responsible scientists`: {s!r} is not a GitHub login" for s in responsible_scientists if not LOGIN.fullmatch(str(s))]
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
                done = common.git("-C", str(clone), "show", f"{r}:{path}", policy="names", names=("PATH", "HOME", "LANG", "TZ"),
                                  set_env={"GIT_CONFIG_NOSYSTEM": "1"}, stdin=subprocess.DEVNULL)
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


ACT_PATHS = {"registration-request-not-merged": "registration-request/EVIDENCE.md", "registration-merged-not-checked": "registration-request/EVIDENCE.md",
             "sign-off-request-not-merged": "sign-off-request/EVIDENCE.md", "sign-off-merged-not-checked": "sign-off-request/EVIDENCE.md"}


def waits_on(item: dict, group: dict, mem: dict, rules: list | None, assignees: dict) -> tuple:
    """(the logins an item waits on, where that came from): the member's CODEOWNERS for the registration, the sign-off and knowledge
    drafts; else the tracking issue's assignees where the member's workflow knew them; else the member's people in hub.yaml. An item
    for an agent, a data release or the calendar (a forecast before its scoring date) waits on no person."""
    who = str(item.get("who") or "")
    if who.startswith("agent:") or who in ("a data release", "the calendar"):
        return [], f"no person: it waits on {who}"
    path = None
    if item["what"] in ACT_PATHS:
        path = f"{group['path']}/{ACT_PATHS[item['what']]}"
    elif item["what"] == "draft-awaiting-the-responsible-scientist":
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
           ("What there is, by stage", f"Over the {t['members_shown']} member(s) shown.", ["kind: stage", "how many"],
            [[report_tool.say(k), n] for k, n in sorted(t["by_stage"].items())]),
           ("By outcome", "Counted, and graded by nothing.", ["outcome", "how many"], [[report_tool.say(o), n] for o, n in t["by_outcome"].items()]),
           ("Waiting on a person, in all", None, ["", "time"], [["all members shown", span(t["waiting_on_a_person_seconds"])]])]
    rows = []
    for x in rep["members"]:
        if not x.get("shown"):
            rows.append([x["member"], "", "", "not shown" if x.get("shown") is False else "not read", "", ""])
            continue
        for w in x["work"] or [{"path": "(nothing yet)", "kind": "", "stage": "", "outcome": "", "waiting_on_a_person_seconds": 0}]:
            rows.append([x["member"], w["path"], w["kind"], report_tool.say(w["stage"]), report_tool.say(w["outcome"]), span(w["waiting_on_a_person_seconds"])])
    out.append(("Each member's studies and exploratory studies", "In the order hub.yaml lists the members.", ["member", "path", "kind", "stage", "outcome",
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
        lines += [f"### {md(g['member'])}: {md(g['path'])} ({md(g['kind'])}" + (f", now {md(report_tool.say(g['stage']))}" if g.get("stage") else "") + ")"
                  + (f", tracking issue #{md(iss.get('number'))}" if isinstance(iss, dict) and iss.get("number") is not None else ""), ""]
        for i in g["items"]:
            s = i["next_step"]
            lines.append(f"- **{md(i['wanted'])}**, since {md(i['since']) if i['since'] else 'a time the files do not say'}; "
                         f"who acts: {md(i['who'])}; waits on: {md(', '.join(i['waits_on'])) or 'no person'} (from {md(i['waits_on_from'])}).")
            lines.append(f"  {md(s['do'][0].upper() + s['do'][1:])}.")
            if s.get("command"):
                lines.append(f"  {md_code(s['command'])}")
            if s.get("open"):
                lines.append(f"  Open {md(s['open'])}")
            if i.get("standing"):
                lines.append(f"  How it stands: {md(i['standing'])}.")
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
        need = {"knowledge": "index.md"}[what]
        if not (p["path"] / need).is_file():
            problems.append(f"the {what} has no {need} in {p['as_written']}/ (`hub.py init` writes one)")
    k = place_of(hub, m, "knowledge")
    responsible_scientists = [str(s).lower() for s in m["responsible_scientists"]]
    if k["inside"] and k["path"].is_dir():
        kn = neighbour("knowledge")
        for path, fm, body in kn.concepts(k["path"]):
            signed, people = kn.signed_by(fm, body)
            outside = [p for p in people if p.partition(":")[2].lower() not in responsible_scientists]
            if signed and outside:
                problems.append(f"the knowledge page {path.relative_to(hub).as_posix()} is signed by {', '.join(outside)}, who is not a responsible scientist in hub.yaml")
    own_rules = None
    for at in CODEOWNERS_AT:
        if (hub / at).is_file():
            own_rules = codeowners((hub / at).read_text())
            break
    if own_rules is None:
        problems.append("the hub has no CODEOWNERS (.github/CODEOWNERS): its responsible scientists must approve every change to its shared records")
    else:
        for what in ("hub.yaml", *[f"{place_of(hub, m, w)['as_written']}/x" for w in PLACES if place_of(hub, m, w)["inside"]]):
            owners, _pat = owners_of(own_rules, what)
            if not owners:
                problems.append(f"the hub's CODEOWNERS names nobody for {what.removesuffix('/x')}: a responsible scientist must approve each change there")
            elif not {o.lower() for o in owners} & set(responsible_scientists) and not any("/" in o for o in owners):
                warnings.append(f"the hub's CODEOWNERS names {', '.join(owners)} for {what.removesuffix('/x')}, none of them a responsible scientist in hub.yaml")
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
            warnings.append(f"{mem['repository']} names only one person ({mem['people'][0]}): a registration or a sign-off needs an approval by somebody "
                            "other than the pull request's author, so this member can register nothing for real until the group names a second reader")
        if got["files"].get("codeowners") is not None:
            rules = codeowners(got["files"]["codeowners"])
            for act in ("registration-request", "sign-off-request"):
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
def init(hub, name: str, responsible_scientists: list, members: list, page: str = "public") -> Path:
    hub = Path(os.path.abspath(hub))
    if hub.exists() and any(p.name != ".git" for p in hub.iterdir()):
        raise Refused(f"{hub} is not empty: a hub is written into an empty folder (a new clone with only .git is fine)")
    for s in responsible_scientists:
        if not LOGIN.fullmatch(str(s)):
            raise Refused(f"--responsible-scientist is a GitHub login: {str(s)[:40]!r}")
    hub.mkdir(parents=True, exist_ok=True)
    spec = yaml.safe_load((sf.FACTORY / "factory.yaml").read_text())
    m = {"schema": HUB_SCHEMA, "name": name, "factory": {"source": "https://github.com/open-science-pillars/science-factory", "version": str(spec["version"])},
         "page": page, "responsible_scientists": list(responsible_scientists), "members": members, **PLACES}
    problems = [p for p in manifest_problems(m) if not (not responsible_scientists and "responsible_scientists" in p)]
    if problems:
        raise Refused("the hub cannot be written: " + "; ".join(problems))
    head = ("# The hub of a group that shares one factory (tools/hub.py reads this file; `hub.py check` validates it).\n"
            "# factory: the factory the group shares, by its source and version; every member pins a version (factory-pin.yaml).\n"
            "# page: who can read the combined page: public (a private member is read, listed and not shown) or private.\n"
            "# responsible scientists: the GitHub logins who approve the group's knowledge; .github/CODEOWNERS names them.\n"
            "# members: each study repository, public or private as it is on GitHub, and the logins of the people who work in it.\n"
            "#   Name at least two: a registration and a sign-off need an approval by somebody other than the pull request's author.\n"
            "# knowledge: a folder of this hub (or owner/name:folder of another repository).\n")
    (hub / "hub.yaml").write_text(head + yaml.safe_dump(m, sort_keys=False))
    sub = lambda text: text.replace("{{NAME}}", name).replace("@THE-RESPONSIBLE-SCIENTISTS", " ".join(f"@{s}" for s in responsible_scientists) or "@THE-RESPONSIBLE-SCIENTIST")  # noqa: E731
    (hub / ".github" / "workflows").mkdir(parents=True)
    for src, dest in (("hub.workflow.yml", ".github/workflows/hub.yml"), ("hub-check.workflow.yml", ".github/workflows/hub-check.yml"),
                      ("CODEOWNERS.template", ".github/CODEOWNERS"), ("README.template.md", "README.md")):
        (hub / dest).write_text(sub((TEMPLATES / src).read_text()))
    (hub / ".gitignore").write_text(f"{VIEW}/\n__pycache__/\nfactory/settings.local.yaml\nstudies/**/*.pdf\nstudies/**/texts/\n")
    k = hub / "knowledge"
    k.mkdir()
    (k / "index.md").write_text(f'---\nokf_version: "0.2"\nsphere_scope: cross-cutting\n---\n\n# The knowledge of {name}\n\nStart at '
                                "[quickstart.md](quickstart.md). No page is signed yet.\n")
    (k / "quickstart.md").write_text("---\ntype: quickstart\nspheres: []\nstatus: draft\n---\n\n# Quickstart: the group's knowledge\n\n"
                                     "This wiki holds what the group knows about its data and methods, shared by every member's agents (they read "
                                     "it with `tools/knowledge.py about --wiki` and the wiki server pointed here). A page is signed only when its own "
                                     "`verified` line names a person, added by a responsible scientist in a pull request to this hub that a responsible scientist named in "
                                     ".github/CODEOWNERS approves. Agents never write here.\n")
    (k / "log.md").write_text(f"# Log\n\n## {now()[:10]}\n\nThe knowledge base of the hub, empty, written by `hub.py init`.\n")
    (k / "INSTRUCTIONS.md").write_text("# Instructions for this wiki\n\n*A starting brief written by `hub.py init`: replace it with the group's own words.*\n\n"
                                       "One thing to a page, said in its title. No findings here: they stay in each member's studies. A page comes "
                                       "from a member's queue of drafts by a pull request to this hub; a responsible scientist signs it with their own `verified` line.\n")
    shutil.copytree(sf.FACTORY, hub / "factory", ignore=shutil.ignore_patterns("__pycache__"))
    (hub / "tools").mkdir()
    for t in sf.definition_tool().TOOL_FILES:
        (hub / "tools" / t).parent.mkdir(parents=True, exist_ok=True)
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
    done = common.git("-C", str(ws), "rev-parse", "HEAD", policy="inherited", text=True, stdin=subprocess.DEVNULL)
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
    hub = init(a.hub, a.name, a.responsible_scientist or [], [parse_member(x) for x in a.member or []], a.page)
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
    sf.LIVE = {}
    got = member_status(a.kind, a.workspace, a.repository, a.assignees, a.factory)
    Path(a.out).write_text(json.dumps(got, indent=1) + "\n")
    print(f"{a.kind}.json written: {a.out} ({got['repository']}, made at {got['made_at']}); the workflow puts it on the branch {STATUS_BRANCH}")
    return 0


def selftest(*args, **kwargs) -> int:
    """The tool tests itself: tools/selftests/hub.py, run from its source text in this tool's own globals."""
    return _selftests()["selftest"](*args, **kwargs)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def readers(p):
        p.add_argument("--member-clone", dest="member_clone", action="append", default=None, help="OWNER/NAME=DIR: read that member from a local clone")
        p.add_argument("--github-at", dest="github_at", default=None, help="a stand-in for GitHub on the loopback address (http://127.0.0.1:PORT)")
    p = sub.add_parser("init", allow_abbrev=False, help="write a hub's skeleton into an empty folder")
    p.add_argument("--hub", required=True)
    p.add_argument("--name", required=True, help="the group's name")
    p.add_argument("--responsible-scientist", action="append", default=None, help="a responsible scientist's GitHub login (repeatable)")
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
    p = sub.add_parser("where", allow_abbrev=False, help="the folder of the knowledge base")
    p.add_argument("--hub", required=True)
    p.add_argument("--what", required=True, choices=tuple(PLACES))
    p.set_defaults(fn=cmd_where)
    p = sub.add_parser("member-status", allow_abbrev=False, help="in a member: write report.json or waiting.json for the branch factory-status")
    p.add_argument("--kind", required=True, choices=("report", "waiting"))
    p.add_argument("--workspace", default=".")
    p.add_argument("--out", required=True)
    p.add_argument("--repository", default=None, help="the member's owner/name (default: GITHUB_REPOSITORY, or the factory's)")
    p.add_argument("--assignees", default=None, help="waiting: a JSON file of {issue number: [login]}, as the workflow read them")
    p.add_argument("--factory", type=Path, default=sf.FACTORY)
    p.set_defaults(fn=cmd_member_status)
    sub.add_parser("selftest", allow_abbrev=False, help="the tool tests itself")
    return ap


def main() -> int:
    a = build_parser().parse_args()
    try:
        sf.refuse_dirty_environment()
        sf.refuse_inside_an_analysis()
        if a.cmd == "selftest":
            return selftest()
        return a.fn(a) or 0
    except Refused as r:
        print(f"REFUSED: {r}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
