#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml", "pystac[validation]", "duckdb"]
# ///
"""openings: the shared registry of openings, a static STAC catalog in a repository of its own.

One window, one opening holds only if every factory that could open the
window reads the same record. The record of what has been opened beside one
workspace's studies (studies/openings.jsonl) is that workspace's own. The
registry is shared: a git repository of its own, holding a static STAC
catalog with one Collection for each dataset (the STAC Collection the fresh
data was described in) and one Item for each opening: its datetime, the
study and the factory, the lock (its merge commit, or practice), what was
opened (a set aside, a release, the query), links with the relation
`derived_from` to each data Item opened, with the checksum of each of its
files (File Info on the link), and whether it was practice. The record is
that STAC JSON in git, read in a pull request's diff. A stac-geoparquet
index of it (`index`) is generated, checksummed beside it, rebuilt at will
and never the record.

Who writes an opening into it. Never an agent. After a verified opening,
the workflow (factory/harnesses/github/openings.workflow.yml, a template
that has never run on GitHub) runs `record --by platform:github`, which
writes the Item into a branch of the registry for a person or the workflow
to merge by pull request. In practice, a person types `record --by
human:<id> --local-practice`: the Item is written into a branch of a local
registry, marked practice in its id and its properties, and it protects
nothing about people. This tool refuses `agent:` for `record`, refuses a
lock the platform does not confirm (unless practice), and refuses an
opening that has not finished.

Who reads it. `check` is asked before a lock (`sf.py request-lock
--registry`) and before an opening (`sf.py open-held-out --registry`), and
by `fresh_data.py propose --registry`: has any of these Items, or this
query, been opened before, and when, against this study's lock? Opened
before the lock (or before the proposal): not fresh, refused, in plain
words. Opened after this study's lock by a study also locked before it:
both were locked before either opened, so both openings stand, and the
opening says so. Only what is merged into the registry's checked-out
branch is read: a pull request still open is not yet the record.

Commands.

  init      make a registry: a git repository with catalog.json, or a folder of a
            repository that exists, such as a hub's (tools/hub.py)
  record    write a study's opening as an Item, into a branch of the registry
  check     what the registry says about a proposal's Items or query
  index     write the stac-geoparquet index of the registry (never the record)
  timeline  for one dataset described as STAC, each period: working, fresh, set
            aside, held out or spent, and by which study or exploration and
            factory, from the description, the local records, the study logs
            and the registry; a view that writes nothing (Markdown, --json, --html)
  selftest  the tool tests itself, in throwaway git repositories

Usage: openings.py <command> [...]; openings.py selftest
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
import importlib.util  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

import yaml  # noqa: E402


HERE = Path(__file__).resolve().parent


sf = neighbour("sf")
Refused = sf.Refused
st = neighbour("stac")  # loaded after the study tool: its refusals are the study tool's
common = neighbour("common")  # what the tools share: git by policy, the words of a refusal inside a look
ROOT_ID = "science-factory-openings"
ACTOR = re.compile(r"(human|platform):[A-Za-z0-9_.@/-]+")


def git(repo: Path, *args, check: bool = True) -> subprocess.CompletedProcess:
    """git in the registry, with an environment that holds no setting of the caller's that runs code or names a hook."""
    done = common.git("-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false", *args, policy="names",
                      names=("PATH", "HOME", "LANG", "LC_ALL", "TZ", "TMPDIR"),
                      set_env=dict(GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0", GIT_AUTHOR_NAME="science-factory openings",
                                   GIT_AUTHOR_EMAIL="openings@example.invalid", GIT_COMMITTER_NAME="science-factory openings",
                                   GIT_COMMITTER_EMAIL="openings@example.invalid"),
                      cwd=str(repo), text=True, stdin=subprocess.DEVNULL)
    if check and done.returncode != 0:
        raise Refused(f"git {' '.join(args[:2])} in the registry failed: {(done.stderr or done.stdout).strip()[:300]}")
    return done


# ---- the registry ---------------------------------------------------------------------------------------------
README = ("# The registry of openings\n\nA static STAC catalog: `catalog.json`, one folder for each dataset with its "
          "`collection.json`, and an Item for each opening under `items/`. Added to by pull request only, by the "
          "workflow after a verified opening, never by an agent. Written and read by `tools/openings.py` of the "
          "science factory.\n")


def empty_catalog() -> dict:
    """The registry's root catalog, with no dataset in it yet."""
    return {"type": "Catalog", "stac_version": st.STAC_VERSION, "stac_extensions": [], "id": ROOT_ID,
            "description": "The shared registry of openings of the science factory: one Collection for each dataset, one Item for each "
                           "opening of fresh data, added by pull request after a verified opening. This STAC JSON in git is the record.",
            "links": [{"rel": "root", "href": "./catalog.json", "type": "application/json"}]}


def write_empty(registry: Path) -> Path:
    """The files of an empty registry (catalog.json and README.md), written and nothing committed: a hub writes them into a folder
    of its own repository (tools/hub.py init), which people commit."""
    registry = Path(os.path.abspath(registry))
    if (registry / "catalog.json").exists():
        raise Refused(f"{registry} already holds a registry (catalog.json)")
    cat = empty_catalog()
    problems = st.validate_objects([cat])["problems"]
    if problems:
        raise Refused("the registry's catalog is not valid STAC: " + "; ".join(problems))
    registry.mkdir(parents=True, exist_ok=True)
    (registry / "catalog.json").write_text(json.dumps(cat, indent=1) + "\n")
    (registry / "README.md").write_text(README)
    return registry


def inside_a_repository(folder: Path) -> bool:
    """Is this folder inside a git work tree that begins above it (a hub's repository, say)?"""
    probe = folder if folder.is_dir() else folder.parent
    while not probe.is_dir():
        probe = probe.parent
    done = git(probe, "rev-parse", "--show-toplevel", check=False)
    return done.returncode == 0 and Path(done.stdout.strip()).resolve() != folder.resolve()


def init(registry: Path) -> Path:
    """A registry: a git repository of its own holding catalog.json, or, inside a repository that already exists (a hub's), a
    folder of it, committed there."""
    registry = Path(os.path.abspath(registry))
    if (registry / "catalog.json").exists():
        raise Refused(f"{registry} already holds a registry (catalog.json)")
    nested = inside_a_repository(registry)
    registry.mkdir(parents=True, exist_ok=True)
    if not nested and not (registry / ".git").exists():
        git(registry, "init", "-q", "-b", "main")
    write_empty(registry)
    git(registry, "add", "-A", "--", ".")
    git(registry, "commit", "-q", "-m", "A registry of openings, empty")
    return registry


def prefix_of(registry: Path) -> str:
    """Where the registry sits in its repository: empty for a repository of its own, `openings/` for a folder of a hub."""
    return git(Path(registry), "rev-parse", "--show-prefix").stdout.strip()


def openings_in(registry: Path) -> list:
    """Every opening the registry's checked-out tree holds, as Items, read with DuckDB in this process."""
    registry = Path(os.path.abspath(registry))
    if not (registry / "catalog.json").is_file():
        raise Refused(f"{registry} is not a registry of openings (no catalog.json): `openings.py init` makes one")
    if not any(q for q in registry.rglob("*.json") if ".git" not in q.relative_to(registry).parts and q.name != "catalog.json"):
        return []
    con = st.duck([registry])
    try:  # every JSON file of the tree, in any layout a merge left (A5-04); only the Items among them are openings
        rows = con.execute("SELECT json FROM read_json(?, format='unstructured', records=false, columns={'json': 'JSON'})",
                           [str(registry / '**' / '*.json')]).fetchall()  # the path a parameter, never pasted into the query (A6-01)
    except Exception as e:  # noqa: BLE001  DuckDB's errors
        raise Refused(f"the registry's Items could not be read ({type(e).__name__}: {str(e).splitlines()[0][:200]})")
    finally:
        con.close()
    found = [json.loads(r[0]) for r in rows]
    return [o for o in found if isinstance(o, dict) and o.get("type") == "Feature" and isinstance(o.get("properties"), dict)
            and o["properties"].get("sf:study")]


def wants_of(proposal: dict) -> dict:
    """What a proposal's fresh data is, as the registry matches it: the collection, the Item IDs and the checksums of their
    files, and the query (the time interval and the box)."""
    stx = (proposal or {}).get("stac")
    if not stx:
        raise Refused("the registry of openings matches data described as STAC: this proposal names no STAC description (the "
                      "fresh-data tool writes every proposal from one), so it cannot be checked against the registry")
    items = stx.get("items") or []
    return {"collection": stx.get("collection"), "ids": {i["id"] for i in items},
            "sums": {v["sha256"] for i in items for v in (i.get("assets") or {}).values() if v.get("sha256")},
            "query": stx.get("query") or {}}


def opened_sums(opening: dict) -> dict:
    """{sha256: what it is} of every file an opening names: each data Item's asset by its File Info checksum, an asset of the
    opening Item itself, and the data the opening fetched (`sf:data_sha256`)."""
    out = {}
    for ln in opening.get("links") or []:
        if ln.get("rel") == "derived_from" and st.sha_of(ln.get("file:checksum")):
            out.setdefault(st.sha_of(ln.get("file:checksum")), f"a file of {ln.get('sf:item')}")
    for name, a_ in (opening.get("assets") or {}).items():
        if isinstance(a_, dict) and st.sha_of(a_.get("file:checksum")):
            out.setdefault(st.sha_of(a_.get("file:checksum")), f"the opening's asset {name}")
    data = (opening.get("properties") or {}).get("sf:data_sha256")
    if isinstance(data, str) and re.fullmatch(r"[0-9a-f]{64}", data):
        out.setdefault(data, "the data that opening fetched")
    return out


def touches(opening: dict, want: dict) -> tuple:
    """How one opening in the registry touches what a proposal wants: (what counts, what is only named). A file is the file
    whatever its collection is called, so a checksum counts across every collection (A5-04); the same Item ID and an
    overlapping query count within the same collection; an overlapping query on another collection is named, not counted
    (it may be the same data described under another name, or other data of the same time)."""
    pr = opening.get("properties") or {}
    same = opening.get("collection") == want["collection"] or pr.get("sf:collection") == want["collection"]
    out = [f"{what}, by its checksum" + ("" if same else f" (in the collection `{opening.get('collection') or pr.get('sf:collection')}`)")
           for sha, what in sorted(opened_sums(opening).items()) if sha in want["sums"]]
    if same:
        for ln in opening.get("links") or []:
            if ln.get("rel") == "derived_from" and ln.get("sf:item") in want["ids"] and f"the Item {ln['sf:item']}" not in out:
                out.append(f"the Item {ln['sf:item']}")
    q, theirs = want["query"], pr.get("sf:query") or {}
    named = []
    if not out and q.get("datetime") and theirs.get("datetime"):
        a0, a1 = st.interval_of(q)
        b0, b1 = st.interval_of(theirs)
        lo = max([d for d in (a0, b0) if d] or [dt.date.min])
        hi = min([d for d in (a1, b1) if d] or [dt.date.max])
        if lo <= hi and st.bbox_meets(q.get("bbox"), theirs.get("bbox")):
            text = f"the query {theirs['datetime']}, which overlaps {q['datetime']}"
            (out if same else named).append(text if same else f"{text}, in the collection `{opening.get('collection') or pr.get('sf:collection')}`")
    return out, named


def moment(text) -> dt.datetime | None:
    """A time as the registry and the log write it (ISO 8601, with an offset or Z), read as a moment, or None."""
    try:
        m = dt.datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        return None
    return m if m.tzinfo else m.replace(tzinfo=dt.timezone.utc)


# What a copy of this package carries until somebody renames it: the shipped definition's name and alias, and the placeholder of
# the repository the studies live in. A factory that still carries one shares it with every other unrenamed copy, so none of
# them is an identity (A7-10).
SHIPPED_IDENTITY = {"name": ("science-factory",), "alias": ("built-in-example",), "repository": ("example-org/example-studies",)}
NAME_YOUR_FACTORY = ("give the factory its own `name` and `alias` in factory/factory.yaml and the repository its studies live in under "
                     "`procedure.platform.repository` (owner/name), with a change-log record; until then no opening is taken as this "
                     "factory's own")


def identity_problem(ident, practice: bool = False) -> str | None:
    """Why a factory's identity (name, alias, repository) cannot say which factory an opening is of, or None: an opening typed in
    practice (anybody can type any identity), or an identity that is missing a part or still carries a shipped name or the
    placeholder repository, which every unrenamed copy shares (A7-10)."""
    ident = ident if isinstance(ident, dict) else {}
    if practice:
        return "the opening was typed in practice, and a practice record can name any factory"
    for k in ("name", "alias", "repository"):
        v = str(ident.get(k) or "").strip()
        if not v:
            return f"the factory names no {k}"
        if v.casefold() in SHIPPED_IDENTITY[k]:
            return f"the factory's {k} is the shipped `{v}`, which every copy that was not renamed shares"
    return None


def same_factory(theirs, ours: dict, practice: bool = False) -> bool:
    """Is the factory an opening names this one: its name, its alias and the repository its studies live in, all three (A6-06),
    the repository compared as GitHub compares one, without regard to case? A study's ID (STUDY-1) repeats across a group's
    repositories; a factory's three together repeat only where a copy kept the shipped names or the placeholder repository, or
    the opening was typed in practice, and then no opening is any factory's own (A7-10)."""
    theirs = theirs if isinstance(theirs, dict) else {}
    if identity_problem(theirs, practice) or identity_problem(ours):
        return False
    return (all(str(theirs.get(k) or "") == str(ours.get(k) or "") for k in ("name", "alias"))
            and str(theirs.get("repository")).casefold() == str(ours.get("repository")).casefold())


def check(registry, proposal: dict, lock_at: str | None = None, study: str | None = None, factory: dict | None = None) -> dict:
    """What the registry says about a proposal's fresh data: {"before": [...], "after": [...], "words", "openings_read"}. An
    opening is `before` when it came before this study's lock (or there is no lock yet), and `after` when it came after it.
    An opening of this same study is left out, and only that: the same study ID, `study` being the plan's (never a folder's
    name), and the same factory (`factory`, this one's identity by default: its name, alias and repository)."""
    want = wants_of(proposal)
    ours = factory if factory is not None else (factory_identity() if study else {})
    all_ = openings_in(Path(registry))
    before, after, elsewhere = [], [], []
    lock_moment = moment(lock_at) if lock_at else None
    if lock_at and lock_moment is None:
        raise Refused(f"the lock's time `{lock_at}` cannot be read as a moment, so nothing can be said to come before or after it")
    unowned = []
    for o in all_:
        pr = o.get("properties") or {}
        if study and pr.get("sf:study") == study:
            if same_factory(pr.get("sf:factory"), ours, bool(pr.get("sf:practice"))):
                continue
            why = identity_problem(ours) or identity_problem(pr.get("sf:factory"), bool(pr.get("sf:practice")))
            if why:
                unowned.append(f"{o.get('id')} ({why})")
        how, named = touches(o, want)
        rec = {"id": o.get("id"), "study": pr.get("sf:study"), "factory": pr.get("sf:factory"), "at": pr.get("datetime"),
               "practice": bool(pr.get("sf:practice")), "how": how or named, "locked_at": (pr.get("sf:lock") or {}).get("at")}
        if not how:
            if named:
                elsewhere.append(rec)
            continue
        at = moment(rec["at"])
        # compared as moments, not as text; an opening whose time cannot be read counts as before (the strict side)
        (after if lock_moment and at is not None and at > lock_moment else before).append(rec)  # the same second counts as before

    def said(r):
        return (f"{r['study']} of the factory {(r['factory'] or {}).get('alias') or (r['factory'] or {}).get('name')} opened "
                + "; ".join(r["how"]) + f" at {r['at']}" + (" (in practice)" if r["practice"] else ""))
    if before:
        words = ("NOT FRESH. The registry of openings says: " + "; ".join(said(r) for r in before)
                 + (f", before this study's lock at {lock_at}" if lock_at else ", before this study was locked")
                 + ". Data that has been opened is not fresh for a study locked after it.")
    elif after:
        words = ("The registry of openings says: " + "; ".join(said(r) for r in after) + f", after this study's lock at {lock_at}. Both "
                 "studies were locked before either opened, so both openings stand; each finding says the other exists.")
    else:
        words = (f"The registry of openings ({len(all_)} opening(s) merged there) records no opening of these Items or of this query "
                 f"in the collection `{want['collection']}`, and no opening of these files by their checksums in any collection.")
    if unowned:
        words += (" Counted, though it names this study's ID: " + "; ".join(unowned) + ". An opening is left out as this study's own only "
                  "when it names a factory that is this one and no other copy can be by default: " + NAME_YOUR_FACTORY + ".")
    if elsewhere:
        words += (" Named, not counted: " + "; ".join(said(r) for r in elsewhere) + ". Another collection's opening of the same time may be "
                  "this data under another name; the registry can tell only by the files' checksums, which do not match.")
    return {"before": before, "after": after, "elsewhere": elsewhere, "words": words, "openings_read": len(all_), "not_left_out": unowned,
            "registry": str(Path(registry).resolve())}


# ---- an opening, written as an Item ----------------------------------------------------------------------------
def factory_identity() -> dict:
    """This factory as the registry names it: its name, its alias, its version, and the repository its studies live in
    (`procedure.platform.repository`), whether its acts are pull requests or practice (A7-04, A7-10)."""
    spec = yaml.safe_load((sf.FACTORY / "factory.yaml").read_text())
    plat = ((spec.get("procedure") or {}).get("platform") or {}) if isinstance(spec, dict) else {}
    acts = common.acts_declared(spec).get("lock") or {}
    repo = (plat.get("repository") if isinstance(plat, dict) else None) or (acts.get("repository") if isinstance(acts, dict) else None)
    return {"name": spec.get("name"), "alias": spec.get("alias"), "version": str(spec.get("version")), "repository": repo}


def opening_item(study: "sf.Study", by: str, practice: bool) -> tuple:
    """(the Item of a study's latest finished opening, the dataset's Collection id, the plain words). Refuses an opening that
    has not finished, a plan whose fresh data was not described as STAC, and a lock the platform does not confirm unless the
    lock and this record are both practice."""
    ev = study.events()
    plan = sf.checked_plan(study)
    lock = study.last("lock.recorded")
    fin = next((e for e in reversed(ev) if e["kind"] == "opening.finished"), None)
    if not lock or not fin or fin["seq"] < lock["seq"]:
        raise Refused("the study has no finished opening after its lock: the registry records an opening that happened")
    standing = sf.standing_of(ev, lock, sf.ask_now(study, ev, lock, "lock") if sf.route_of(lock) == sf.PULL_REQUEST else None)
    if standing == sf.PRACTICE and not practice:
        raise Refused("the study's lock is practice (typed), so its opening is recorded only as practice: `--by human:<id> --local-practice`")
    if standing != sf.PRACTICE and practice:
        raise Refused("the study's lock is a pull request: its opening is recorded by the workflow under `platform:github`, not as practice")
    if standing not in (sf.PRACTICE, sf.VERIFIED):
        raise Refused(f"the study's lock stands at `{standing}`: the registry records an opening only after a verified one (GitHub, asked now, "
                      "confirms the lock), and nothing was written")
    fresh = sf.fresh_data_of(study, plan)
    if not fresh or not fresh["proposal"].get("stac"):
        raise Refused("the plan's fresh data was not proposed from a STAC description, so there are no Items to link the opening to")
    prop, stx = fresh["proposal"], fresh["proposal"]["stac"]
    opened = list(stx.get("items") or [])
    listed = "the Items the lock bound"
    if not opened:  # a query bound at the lock: the Items are those the catalog lists for it now, with their checksums
        got = st.search(sf.fresh_tool().catalog_of(prop, study.path(((plan.get("data") or {}).get("held_out") or {})["fresh_data"])),
                        stx.get("query") or {})
        opened = [{"id": it["id"], "assets": st.assets_of(it)} for it in got["items"]]
        listed = f"the Items the catalog listed for the query when this was recorded ({got['how']})"
    who = factory_identity()
    start = next((e for e in ev if e["kind"] == "opening.started" and e["data"]["n"] == fin["data"]["n"]), None)
    at = (start or fin)["at"]
    iid = ("practice--" if practice else "") + re.sub(r"[^A-Za-z0-9_.-]+", "-", f"{who['alias']}--{plan['study']}--{fin['data']['test']}-{fin['data']['n']}")
    links = [{"rel": "root", "href": "../../catalog.json", "type": "application/json"},
             {"rel": "parent", "href": "../collection.json", "type": "application/json"},
             {"rel": "collection", "href": "../collection.json", "type": "application/json"}]
    for i in opened:
        for key, a_ in (i.get("assets") or {}).items():
            links.append({"rel": "derived_from", "href": str(a_.get("href") or i["id"]), "title": f"the data Item {i['id']}, asset {key}",
                          "sf:item": i["id"], **({"file:checksum": st.multihash(a_["sha256"])} if a_.get("sha256") else {})})
    item = {"type": "Feature", "stac_version": st.STAC_VERSION, "stac_extensions": [st.FILE_EXT], "id": iid, "geometry": None,
            "properties": {"datetime": at, "sf:study": plan["study"], "sf:study_dir": study.d.name, "sf:factory": who,
                           "sf:collection": stx.get("collection"), "sf:opened": prop["kind_in_words"], "sf:query": stx.get("query"),
                           "sf:opened_items": listed, "sf:test": fin["data"]["test"], "sf:opening": fin["data"]["n"],
                           "sf:lock": {"at": lock["at"], "standing": standing, "merge_commit": (lock["data"].get("merge") or {}).get("commit"),
                                       "log_fingerprint": f"{lock['seq']}:{lock['hash']}"},
                           "sf:opening_fingerprint": f"{fin['seq']}:{fin['hash']}", "sf:data_sha256": fin["data"].get("data_sha"),
                           "sf:proposal_sha256": fresh["sha256"], "sf:practice": practice, "sf:recorded_by": by},
            "links": links, "assets": {}, "collection": stx.get("collection")}
    return item, stx.get("collection"), f"{plan['study']} opened {len(opened)} Item(s) of `{stx.get('collection')}` at {at}"


def record(registry, study_dir, by: str, practice: bool, branch: str | None = None) -> dict:
    """Write the study's latest opening into a new branch of the registry, for a person or the workflow to merge by pull request.
    The checked-out branch is not changed: the branch is made in a worktree of its own and removed after."""
    why = common.inside_a_look(sf.fence, "; a script the tools run does not call them", why=False)
    if why:
        raise Refused(why)
    if str(by).startswith("agent:"):
        raise Refused("an opening is written into the registry by the workflow after a verified opening, or typed by a person in practice; "
                      "never by an agent")
    if not ACTOR.fullmatch(str(by or "")):
        raise Refused("`--by` is platform:github (the workflow) or human:<id> with --local-practice")
    if str(by).startswith("human:") and not practice:
        raise Refused("a person types an opening into the registry only in practice (`--local-practice`); otherwise the workflow records it")
    if str(by).startswith("platform:") and practice:
        raise Refused("the workflow's record is not practice")
    registry = Path(os.path.abspath(registry))
    if not (registry / "catalog.json").is_file():
        raise Refused(f"{registry} is not a registry of openings")
    study = sf.Study(Path(study_dir))
    item, cid, words = opening_item(study, by, practice)
    problems = st.validate_objects([item])["problems"]
    if problems:
        raise Refused("the opening's Item is not valid STAC, and nothing was written: " + "; ".join(problems[:3]))
    if any(o.get("id") == item["id"] for o in openings_in(registry)):
        raise Refused(f"the registry already records {item['id']}")
    name = branch or ("practice/" if practice else "opening/") + item["id"]
    base = git(registry, "rev-parse", "HEAD").stdout.strip()
    tree = Path(tempfile.mkdtemp(prefix="sf-openings-"))
    shutil.rmtree(tree)
    git(registry, "worktree", "add", "-q", "-b", name, str(tree), base)
    top = tree / prefix_of(registry)  # the registry's own folder in the new worktree: the top, or a hub's folder
    try:
        cdir = top / cid
        if not (cdir / "collection.json").is_file():
            cdir.mkdir(parents=True, exist_ok=True)
            col = {"type": "Collection", "stac_version": st.STAC_VERSION, "stac_extensions": [], "id": cid,
                   "description": f"The openings of the dataset `{cid}`: one Item for each opening of its fresh data.",
                   "license": "other", "extent": {"spatial": {"bbox": [list(st.GLOBAL)]}, "temporal": {"interval": [[item["properties"]["datetime"], None]]}},
                   "links": [{"rel": "root", "href": "../catalog.json", "type": "application/json"},
                             {"rel": "parent", "href": "../catalog.json", "type": "application/json"}]}
            cat = json.loads((top / "catalog.json").read_text())
            cat["links"].append({"rel": "child", "href": f"./{cid}/collection.json", "type": "application/json"})
            (top / "catalog.json").write_text(json.dumps(cat, indent=1) + "\n")
        else:
            col = json.loads((cdir / "collection.json").read_text())
        col["links"].append({"rel": "item", "href": f"./items/{item['id']}.json", "type": "application/geo+json"})
        problems = st.validate_objects([col])["problems"]
        if problems:
            raise Refused("the dataset's Collection is not valid STAC: " + "; ".join(problems[:3]))
        (cdir / "collection.json").write_text(json.dumps(col, indent=1) + "\n")
        (cdir / "items").mkdir(exist_ok=True)
        (cdir / "items" / f"{item['id']}.json").write_text(json.dumps(item, indent=1) + "\n")
        git(tree, "add", "-A")
        git(tree, "commit", "-q", "-m", ("PRACTICE: " if practice else "") + f"The opening {item['id']}: {words}")
        commit = git(tree, "rev-parse", "HEAD").stdout.strip()
    finally:
        git(registry, "worktree", "remove", "--force", str(tree), check=False)
    return {"branch": name, "commit": commit, "item": item["id"], "collection": cid, "words": words, "practice": practice}


def write_index(registry, out) -> dict:
    """The stac-geoparquet index of every opening in the registry: generated, checksummed beside it, never the record."""
    items = openings_in(Path(registry))
    tmp = Path(tempfile.mkdtemp(prefix="sf-openings-index-"))
    try:
        nd = tmp / "openings.ndjson"
        nd.write_text("".join(json.dumps({**it, "links": [ln for ln in it.get("links") or [] if ln.get("rel") == "derived_from"]}) + "\n" for it in items))
        side = st.write_index(nd, out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    side["generated_from"] = {"registry": str(Path(registry).resolve()), "commit": git(Path(registry), "rev-parse", "HEAD").stdout.strip(),
                              "openings": len(items)}
    Path(str(out) + ".json").write_text(json.dumps(side, indent=1) + "\n")
    return side


# ---- commands ---------------------------------------------------------------------------------------------------
def cmd_init(a) -> None:
    print(f"registry of openings made: {init(Path(a.registry))} (a git repository holding catalog.json; add to it by pull request)")


def cmd_record(a) -> None:
    got = record(a.registry, a.study, a.by, bool(a.local_practice), a.branch)
    print(("PRACTICE: " if got["practice"] else "") + f"the opening {got['item']} is written into the branch `{got['branch']}` of the registry "
          f"(commit {got['commit'][:12]}): {got['words']}. It is the record once a pull request of that branch is merged.")


def cmd_check(a) -> None:
    prop = sf.fresh_tool().load(a.proposal)
    lock_at = None
    if a.study:
        lock = sf.Study(Path(a.study)).last("lock.recorded")
        lock_at = lock["at"] if lock else None
    study_id = None
    if a.study:  # the plan's study ID, as sf.py passes it, never the folder's name (A6-06)
        try:
            study_id = sf.checked_plan(sf.Study(Path(a.study)))["study"]
        except Exception as e:  # noqa: BLE001  a plan that cannot be read says nothing about which openings are its own
            raise Refused(f"the study's plan cannot be read, so its own openings cannot be told from others ({e})")
    got = check(a.registry, prop, lock_at, study_id)
    print(json.dumps(got, indent=1) if a.json else got["words"])


def cmd_index(a) -> None:
    side = write_index(a.registry, a.out)
    print(f"index written: {a.out}, {side['items']} opening(s), sha256 {side['index_sha256'][:16]}; it is generated and never the record")


# ---- the timeline of one dataset: each period, and what touched it ------------------------------------------------
STATES = ("spent", "held out", "set aside", "working", "fresh")  # the strongest first: a period takes the strongest state on it


def _jsonl(path: Path) -> list:
    """The lines of a local record that parse as mappings; the timeline reads, and never writes, the record."""
    out = []
    for ln in (path.read_text(errors="replace").splitlines() if path.is_file() else []):
        try:
            e = json.loads(ln)
        except ValueError:
            continue
        if isinstance(e, dict):
            out.append(e)
    return out


def _overlaps(a0, a1, b0, b1) -> bool:
    return (a0 or dt.date.min) <= (b1 or dt.date.max) and (b0 or dt.date.min) <= (a1 or dt.date.max)


def _day(text):
    return st.day_of(text) if text and str(text) not in ("..", "") else None


def timeline(description, studies: list | None = None, registry=None, registry_from: str | None = None) -> dict:
    """For one dataset described as STAC: each Item's period, in order, with every record that touches it and the strongest
    state they give it (spent, held out, set aside, working, fresh), and who did it (study or exploration, and factory). It
    reads the description (Item IDs, datetimes and file checksums only, never another property), the local record of each
    folder of studies (openings.jsonl and fresh-data.jsonl, and each study's log for its lock and openings) and the registry
    of openings; it writes nothing. Whether a registry opening touches a period is decided by `touches`, the rule the lock,
    the opening and the proposal use, given the period as one Item and its own time."""
    desc = st.read_description(description)
    col = desc.get("collection") or {}
    cid = col.get("id") or next((i.get("collection") for i in desc["items"] if i.get("collection")), None)
    key = sf.subject_key({}, {"pair": col.get("sf:subject") if isinstance(col.get("sf:subject"), dict) else {"collection": cid}})
    periods = []
    for it in sorted(desc["items"], key=lambda i: (st.item_span(i) or (dt.date.max, dt.date.max), i.get("id"))):
        span = st.item_span(it)
        sums = {s for a_ in (it.get("assets") or {}).values() if isinstance(a_, dict) for s in [st.sha_of(a_.get("file:checksum"))] if s}
        periods.append({"item": it.get("id"), "start": span[0].isoformat() if span else None, "end": span[1].isoformat() if span else None,
                        "files": sorted(sums), "records": []})

    def mark(state, who, what, at, test=lambda p_: False):
        for p_ in periods:
            if test(p_):
                p_["records"].append({"state": state, "by": who, "what": what, "at": at})

    def in_window(w):
        a0, a1 = _day((w or {}).get("start")), _day((w or {}).get("end"))
        return lambda p_: p_["start"] and _overlaps(_day(p_["start"]), _day(p_["end"]), a0, a1)

    def ours(ln) -> bool:  # a local line is of this dataset by the collection it names, or, with none, by its subject
        return ln.get("collection") == cid if ln.get("collection") else (ln.get("key") or ln.get("subject")) == key

    read_studies = []
    for folder in [Path(os.path.abspath(s_)) for s_ in studies or []]:
        read_studies.append(str(folder))
        for ln in _jsonl(folder / "openings.jsonl"):
            if not ours(ln):
                continue
            if ln.get("kind") == "explored":
                mark("working", f"exploration {ln.get('study')}", "explored", ln.get("at"), in_window(ln.get("window")))
            elif ln.get("kind") == "set-aside":
                sa = ln.get("set_aside") or {}
                who = f"exploration {ln.get('exploration')}"
                if sa.get("window"):
                    mark("set aside", who, f"set aside ({sa.get('how')})", ln.get("at"), in_window(sa["window"]))
                if sa.get("cut_off"):
                    mark("set aside", who, f"set aside after the cut-off {sa['cut_off']}", ln.get("at"),
                         lambda p_, c=_day(sa["cut_off"]): p_["end"] and _day(p_["end"]) > c)
            elif ln.get("test") and ln.get("study"):
                mark("spent", f"study {ln.get('study')} (this factory)", f"opened ({ln.get('test')})", ln.get("at"), in_window(ln.get("window")))
        for ln in _jsonl(folder / "fresh-data.jsonl"):
            f_ = folder / str(ln.get("file") or "")
            try:
                prop = sf.fresh_tool().load(f_) if f_.is_file() else None
            except Exception:  # noqa: BLE001  a proposal that cannot be read says nothing here
                prop = None
            stx = (prop or {}).get("stac") or {}
            if stx.get("collection") != cid:
                continue
            ids = {i["id"] for i in stx.get("items") or []}
            mark("set aside", f"proposal {f_.name} ({ln.get('fresh_kind')})", "proposed as fresh data", ln.get("at"), lambda p_, s=ids: p_["item"] in s)
            if not ids and stx.get("query"):
                a0, a1 = st.interval_of(stx["query"])
                mark("set aside", f"proposal {f_.name} ({ln.get('fresh_kind')})", "proposed as fresh data, as a query", ln.get("at"),
                     lambda p_, a0=a0, a1=a1: p_["start"] and _overlaps(_day(p_["start"]), _day(p_["end"]), a0, a1))
        for log in sorted(folder.glob("*/study-log.jsonl")):
            ev = _jsonl(log)
            # D3: the data a study's own steps were given (its working files bound at the start, and every file a test or a
            # rehearsal was bound to, by checksum) is working data, as an exploration's is
            start = next((e for e in ev if e.get("kind") == "study.started"), None) or {}
            tested = {str(w.get("sha256")) for w in ((start.get("data") or {}).get("release") or {}).get("working") or []
                      if isinstance(w, dict) and w.get("sha256")}
            ran = [e for e in ev if e.get("kind") in ("test.run", "rehearsal.run")]
            for e in ran:
                tested |= {str(v) for v in ((e.get("data") or {}).get("code") or {}).values() if isinstance(v, str)}
            if tested:
                mark("working", f"study {log.parent.name} (its tests and rehearsals)", "tested on, by its checksum",
                     (ran[-1] if ran else start).get("at"), lambda p_, t=tested: bool(set(p_["files"]) & t))
            lock = next((e for e in reversed(ev) if e.get("kind") == "lock.recorded"), None)
            if not lock:
                continue
            opened_at = next((e.get("at") for e in ev if e.get("kind") in ("opening.started", "opening.finished")
                              and e.get("seq", 0) > lock.get("seq", 0)), None)
            opened = opened_at is not None
            plan_f = log.parent / "analysis-plan.yaml"
            try:
                held = ((yaml.safe_load(plan_f.read_text()) or {}).get("data") or {}).get("held_out") or {} if plan_f.is_file() else {}
                prop = sf.fresh_tool().load(log.parent / str(held.get("fresh_data"))) if held.get("fresh_data") else None
            except Exception:  # noqa: BLE001
                held, prop = {}, None
            stx = (prop or {}).get("stac") or {}
            if stx.get("collection") != cid:
                continue
            ids = {i["id"] for i in stx.get("items") or []}
            route = (lock.get("data") or {}).get("route") or sf.PRACTICE
            how = "practice" if route == sf.PRACTICE else "a pull request; its standing is GitHub's, not asked here"
            if stx.get("query") and not ids:
                a0, a1 = st.interval_of(stx["query"])
                touched = (lambda p_, a0=a0, a1=a1: bool(p_["start"]) and _overlaps(_day(p_["start"]), _day(p_["end"]), a0, a1))
            else:
                touched = (lambda p_, s=ids: p_["item"] in s)
            if not opened:
                mark("held out", f"study {log.parent.name} (locked, {how})", "in the locked plan, not yet opened", lock.get("at"), touched)
            else:  # D3: once opened, spent, from the study's own log, whether or not a line of the record or the registry says so
                mark("spent", f"study {log.parent.name} (this factory)", "opened, as its own log records", opened_at, touched)
    registry_words, read_registry = None, None
    if registry:
        read_registry = str(Path(os.path.abspath(registry)))
        for o in openings_in(Path(registry)):
            pr = o.get("properties") or {}
            fac = pr.get("sf:factory") or {}
            who = f"study {pr.get('sf:study')} of {fac.get('alias') or fac.get('name') or 'a factory'}"
            for p_ in periods:
                want = {"collection": cid, "ids": {p_["item"]}, "sums": set(p_["files"]),
                        "query": {"datetime": f"{p_['start']}/{p_['end']}" if p_["start"] else None, "bbox": None}}
                how, _named = touches(o, want)
                if how:
                    p_["records"].append({"state": "spent", "by": who, "what": "opened: " + "; ".join(how) + (" (in practice)" if pr.get("sf:practice") else
                                          ", as the registry records it (its standing is the registry's words; GitHub is not asked here)"),
                                          "at": pr.get("datetime")})
        registry_words = f"the registry of openings at {read_registry}" + (f" ({registry_from})" if registry_from else "")
    for p_ in periods:
        states = [r["state"] for r in p_["records"]]
        p_["state"] = next((s_ for s_ in STATES if s_ in states), "fresh")
        if p_["state"] == "fresh":
            p_["fresh_how"] = "fresh: no record read here touches it" + ("" if registry else "; no shared registry was asked, so fresh here only")
        p_["records"].sort(key=lambda r: (STATES.index(r["state"]), str(r["by"]), str(r["what"])))  # an order that does not hang on the second
    return {"collection": cid, "subject_key": key, "description": str(Path(os.path.abspath(description))), "description_sha256": desc["sha256"],
            "studies_read": read_studies, "registry": registry_words or "none asked: what is fresh here is fresh only in the records read",
            "periods": periods, "says": "a view, never the record: it writes nothing, and reads no measured value"}


def registry_timelines(registry, withheld_repositories=(), public: bool | None = None) -> list:
    """The timeline of each dataset a registry of openings holds, with no description beside it (a hub's): each Item an opening
    names (its `derived_from` links, or the query where none), with every opening of it, spent, and who opened it. On a public
    page (`public`, or any repository withheld), a study of a repository in `withheld_repositories` (a private member), compared
    without regard to case as GitHub compares names, is named only as a private member's; so is one whose opening names no
    repository or was typed in practice, since nothing then says whose it is (A7-04)."""
    by_col = {}
    withheld = {str(r).strip().casefold() for r in withheld_repositories or () if str(r or "").strip()}
    public = bool(withheld) if public is None else bool(public)
    for o in openings_in(Path(registry)):
        pr = o.get("properties") or {}
        cid = o.get("collection") or pr.get("sf:collection") or "unnamed"
        fac = pr.get("sf:factory") if isinstance(pr.get("sf:factory"), dict) else {}
        repo = str(fac.get("repository") or "").strip().casefold()
        hidden = public and (repo in withheld or not repo or bool(pr.get("sf:practice")))
        who = ("a study of a private member" if hidden
               else f"study {pr.get('sf:study')} of {fac.get('alias') or fac.get('name') or 'a factory'}")
        names = [ln.get("sf:item") for ln in o.get("links") or [] if ln.get("rel") == "derived_from" and ln.get("sf:item")]
        q = (pr.get("sf:query") or {}).get("datetime")
        for name in names or [f"the query {q}" if q else "what it opened"]:
            row = by_col.setdefault(cid, {}).setdefault(name, {"item": name, "start": None, "end": None, "files": [], "records": [], "state": "spent"})
            row["records"].append({"state": "spent", "by": who, "what": "opened" + (" (in practice)" if pr.get("sf:practice") else ""),
                                   "at": pr.get("datetime")})
    return [{"collection": cid, "description": None, "studies_read": [], "registry": f"the registry of openings at {Path(registry).resolve()}",
             "periods": [rows[k] for k in sorted(rows)], "says": "a view of the registry alone, never the record: an Item no opening names "
             "is not listed, and nothing here says it is fresh"} for cid, rows in sorted(by_col.items())]


def timeline_markdown(tl: dict) -> str:
    rows = [f"## The timeline of `{tl['collection']}`", "",
            f"Read: the description ({len(tl['periods'])} Items), the records of {len(tl['studies_read'])} folder(s) of studies, and "
            f"{tl['registry']}. {tl['says'].capitalize()}.", "", "| Period | Item | State | By whom, and how |", "|---|---|---|---|"]
    esc = lambda s: str(s).replace("|", "\\|").replace("\n", " ")  # noqa: E731
    for p_ in tl["periods"]:
        who = "; ".join(f"{r['state']}: {r['by']}, {r['what']}" + (f" ({r['at']})" if r.get("at") else "") for r in p_["records"]) or p_.get("fresh_how", "")
        rows.append(f"| {p_['start']} to {p_['end']} | {esc(p_['item'])} | {p_['state']} | {esc(who)} |")
    return "\n".join(rows) + "\n"


def timeline_html(tl: dict) -> str:
    import html as h
    cells = "".join(f"<tr class='{h.escape(p_['state'].replace(' ', '-'))}'><td>{h.escape(str(p_['start']))} to {h.escape(str(p_['end']))}</td>"
                    f"<td>{h.escape(str(p_['item']))}</td><td>{h.escape(p_['state'])}</td><td>"
                    + "<br>".join(h.escape(f"{r['state']}: {r['by']}, {r['what']}") for r in p_["records"]) + (h.escape(p_.get("fresh_how", "")))
                    + "</td></tr>" for p_ in tl["periods"])
    return (f"<section class='timeline'><h2>The timeline of {h.escape(str(tl['collection']))}</h2><p>{h.escape(tl['registry'])}. "
            f"{h.escape(tl['says'])}.</p><table><tr><th>Period</th><th>Item</th><th>State</th><th>By whom, and how</th></tr>{cells}</table></section>")


def cmd_timeline(a) -> None:
    reg, said = a.registry, "given with --registry"
    if not reg:
        reg = registry_of_definition()
        said = "the registry the definition names" if reg else None
    tl = timeline(a.catalog, a.studies or [], reg, said)
    if a.json:
        print(json.dumps(tl, indent=1))
    elif a.html:
        print("<!DOCTYPE html><html><head><meta charset='utf-8'><title>timeline</title></head><body>" + timeline_html(tl) + "</body></html>")
    else:
        print(timeline_markdown(tl), end="")


def registry_of_definition(factory: Path | None = None):
    """The registry of openings the definition names (`home.registry` in factory.yaml: a path from the repository's top, or
    none), or None. A command asks it whenever it is declared; `--registry` stays, to name another."""
    f = Path(factory or sf.FACTORY)
    try:
        spec = yaml.safe_load((f / "factory.yaml").read_text()) or {}
    except (OSError, yaml.YAMLError):
        return None
    reg = ((spec.get("home") or {}).get("registry")) if isinstance(spec.get("home"), dict) else None
    return str((f.parent / reg).resolve()) if reg else None


# ---- self-test ----------------------------------------------------------------------------------------------------
def selftest(*args, **kwargs) -> int:
    """The tool tests itself: tools/selftests/openings.py, run from its source text in this tool's own globals."""
    return _selftests()["selftest"](*args, **kwargs)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init", allow_abbrev=False, help="make a registry of openings")
    p.add_argument("--registry", required=True)
    p.set_defaults(fn=cmd_init)
    p = sub.add_parser("record", allow_abbrev=False, help="write a study's opening into a branch of the registry (the workflow, or a person in practice)")
    p.add_argument("--registry", required=True)
    p.add_argument("--study", required=True)
    p.add_argument("--by", required=True, help="platform:github (the workflow), or human:<id> with --local-practice; never an agent")
    p.add_argument("--local-practice", dest="local_practice", action="store_true", help="practice: the Item is marked practice")
    p.add_argument("--branch", default=None, help="the branch to write it into (default: opening/<id>, or practice/<id>)")
    p.set_defaults(fn=cmd_record)
    p = sub.add_parser("check", allow_abbrev=False, help="what the registry says about a proposal's Items or query")
    p.add_argument("--registry", required=True)
    p.add_argument("--proposal", required=True, help="a proposal of the fresh data made from a STAC description")
    p.add_argument("--study", default=None, help="the study, for when its lock was")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_check)
    p = sub.add_parser("index", allow_abbrev=False, help="the stac-geoparquet index of the registry, generated")
    p.add_argument("--registry", required=True)
    p.add_argument("--out", required=True)
    p.set_defaults(fn=cmd_index)
    p = sub.add_parser("timeline", allow_abbrev=False, help="each period of one dataset: working, fresh, set aside or spent, and by whom")
    p.add_argument("--catalog", required=True, help="the dataset's STAC description (a Collection's JSON, a Catalog, NDJSON of Items)")
    p.add_argument("--studies", action="append", default=None, help="a folder of studies whose records are read; repeatable")
    p.add_argument("--registry", default=None, help="a clone of the registry of openings (default: the one the definition names, if any)")
    p.add_argument("--json", action="store_true")
    p.add_argument("--html", action="store_true")
    p.set_defaults(fn=cmd_timeline)
    sub.add_parser("selftest", allow_abbrev=False, help="the tool tests itself")
    return ap


def main() -> int:
    a = build_parser().parse_args()
    try:
        sf.refuse_dirty_environment()
        sf.refuse_inside_a_look()
        if a.cmd == "selftest":
            return selftest()
        a.fn(a)
    except Refused as r:
        print(f"REFUSED: {r}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
