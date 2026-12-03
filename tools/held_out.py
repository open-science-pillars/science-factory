#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml", "duckdb"]
# ///
"""held_out_data: the held-out data for a confirmatory study, proposed from metadata only.

Held-out data is data that is fresh to the people asking: nobody has looked at
it, so it can check an idea that was found by looking at other data. The
tools call it held-out data. Most people do not arrive with any, so an agent
proposes it, and people approve the choice when they register the plan.

The agent proposes from metadata only: a STAC description of the data (a
Collection and its Items: an identifier, a time, a place, a site, a release,
a count of observations for each Item, each file by its checksum) and no
measured value. This tool reads that description and nothing else, and
refuses one that carries any other field, because a field it does not know
may be a value. It runs no language model.

There are seven kinds of held-out data, the keys of KINDS below:

  next-release            wait for the next release of the data, and check on it
  later-period            a period after the one that is explored
  contrasting-conditions  a period chosen, from metadata or knowledge, for its conditions
  another-site            a site or region that is not explored
  another-record          a different instrument or record of the same thing
  forecasts-scored-later  forecasts made now and scored on data that does not exist yet
  random                  a random hold-out of the items (sites, as a rule)

For each proposal the agent writes, in words: exactly what data, why it
suits the question, and what would make it unfair. The tool counts what the
metadata says about the size of the test (items and observations, fresh and
working), says plainly what it does not compute (the power of the plan's
rules at that size, which the method's simulation study measure), adds a
caution for the kind, and gives the arguments that hold the data out in
`explore.py start` and the block for the plan.

A random hold-out is drawn from something nobody working on the question
can choose or try again: the merge commit GitHub creates when a person
merges the registration request, read through the platform's own answer at the
unblinding. The seed is the sha256 of that commit and the proposal's checksum;
every item is ranked by the sha256 of the seed and its identifier, and the
first part is taken. So the proposal draws nothing: it names the items the
draw is made from and how many, and says the members are to be drawn at the
registration. No seed is made or kept, and a seed handed to the tool is refused. A
seed a proposing tool could make (as this one once did) can be drawn again
and again until the members suit somebody, record or no record. A study
whose registration is typed (practice) draws from the practice registration's own log
entry, which whoever typed it could have made again: such a draw could be
chosen, and the study says so. In local mode the registration is a command the
person runs outside the agent's sandbox: it makes a random value from the
operating system and keeps it in the acts ledger, which the agent's sandbox
cannot write, and the unblinding draws from the study's first such value, so
registering again does not draw again.

Commands.

  describe  describe data as STAC (`--stac DIR`) from its date column: one
            long CSV file (one Item for each series and year or month) or
            several files (one Item each), each Item with its time, its count,
            its file by checksum and its place, and the release the data grows
            by, with its cadence. It keeps no other column. It is the step
            before a proposal, done at intake
  propose   write a proposal from a STAC description; add it to the record
            beside the studies
  show      a proposal in plain words
  reveal    draw a random hold-out from a merge commit (`--merge-commit`),
            or in local mode from the first local registration's random value
            (`--local-value`), as the unblinding drew it, so anybody can check
            the members; a seed handed in is refused
  check     what a reviewer asks of a proposal: it is on the record, its
            words are written, a random hold-out is still to be drawn, it
            overlaps no working data a seeded work already analysed, and it
            was written before the exploratory study or study it serves started

Working data already analysed (factory version 0.55.0). A dataset a work of
the scientist's own used (seeded with `sf.py library seed`, confirmed with
`sf.py library confirm`) is a line of the record beside the studies, of the
kind `working-data.already-analysed`: its product, version, period and
region. A proposal whose held-out data overlaps one (the same product, an
overlapping period, a region that meets it) is refused, in plain words, and
the proposal keeps the reach it was checked by, so `check` asks again.
  selftest  the tool tests itself

Usage: held_out.py <command> [...]; held_out.py selftest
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
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import secrets  # noqa: E402
import shutil  # noqa: E402
import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

import yaml  # noqa: E402
import importlib.util  # noqa: E402


HERE = Path(__file__).resolve().parent
TOOL = Path(__file__).resolve()
common = neighbour("common")  # what the tools share: checksums, the time, records one mapping to a line


class Refused(Exception):
    pass


def _sandbox():
    """tools/sandbox.py, by its path: what says whether this process was started from inside an analysis."""
    return neighbour("sandbox")


def _stac():
    """tools/stac.py, by its path: STAC descriptions read, written and queried."""
    return neighbour("stac")


def is_stac(path) -> bool:
    """Is this file a STAC description (a Collection, a Catalog, a FeatureCollection of Items, NDJSON of Items)?"""
    f = Path(path)
    if f.suffix.lower() in (".ndjson", ".jsonl"):
        return True
    if f.suffix.lower() != ".json" or not f.is_file():
        return False
    try:
        obj = json.loads(f.read_bytes())
    except ValueError:
        return False
    return isinstance(obj, dict) and obj.get("type") in ("Collection", "Catalog", "FeatureCollection") and "stac_version" in json.dumps(obj)[:100000]


# The one list of the kinds of held-out data: every tool, page and skill that names a kind reads it here. For each, the name on
# the command line: (the words people read, a caution the tool adds, how an exploratory study holds it out, and what that
# hold-out names: a window of dates, sites, or release and record names; a random hold-out is drawn only at a registration).
KINDS = {
    "next-release": ("the next data release",
                     "A new release can reprocess the old data too: if the working data changes with it, compare like with like, "
                     "and say which version of the working data the method was built on.", "a new release", "releases"),
    "later-period": ("a later period",
                     "A later period checks the idea only if nothing else changed at the same time: a new sensor, new processing, "
                     "a dam, a land-use change or a climate regime shift between the periods makes the check unfair, in either direction.",
                     "a later period", "window"),
    "contrasting-conditions": ("a period of contrasting conditions",
                               "A period chosen for its conditions (a drought, a flood season, a cold year) checks the idea under those "
                               "conditions only, and only if they were judged from the metadata or from knowledge, never from the values: "
                               "say how they were judged.", "a period of contrasting conditions", "window"),
    "another-site": ("another site or region",
                     "Another site checks the idea only where the idea should hold: a site unlike the working sites in climate, "
                     "instrument, processing or the way it was chosen tests something else.", "sites never unblinded", "sites"),
    "another-record": ("a different instrument or record",
                       "Another instrument or record measures through other errors: agreement there is strong evidence, and a "
                       "difference may be the instrument's, not the idea's. Say how the two are put on one scale.",
                       "a different instrument or record", "releases"),
    "forecasts-scored-later": ("forecasts scored later",
                               "A forecast is scored on data that does not exist yet: the check waits for the period to pass, and what "
                               "is scored must be fixed before then.", "forecasts scored later", "window"),
    "random": ("a random hold-out",
               "Neighbouring sites and times are not independent: a random part of one record checks less than it seems, and "
               "least of all when the items are close in time or space to the working data.", "a random hold-out", None),
}
TOP_KEYS = ("what", "subject", "items", "releases", "files", "source", "note")  # the shape a STAC description is read into
ITEM_KEYS = ("id", "site", "region", "series", "start", "end", "time", "date", "release", "version", "count", "lat", "lon", "name", "note")
TEXT_ITEM_KEYS = ("id", "site", "region", "series", "release", "version", "name", "note")
RELEASE_KEYS = ("name", "date", "cadence", "after", "per_period", "expected_items", "expected_count", "note")
FILE_KEYS = ("name", "sha256", "rows", "note")                                # a file the items are in, by its checksum
CADENCES = {"daily": (0, 1), "weekly": (0, 7), "monthly": (1, 0), "quarterly": (3, 0), "yearly": (12, 0)}  # (months, days) a period lasts
SHA256 = re.compile(r"^[0-9a-f]{64}$")
NUMERIC_ITEM_KEYS = ("lat", "lon")                                            # a position is metadata, not a measurement
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ACTOR = re.compile(r"(human|agent):[A-Za-z0-9_.@/-]+")
PLACEHOLDERS = ("human:you", "human:name", "human:id", "agent:name", "agent:id")
RECORD = "held-out-proposals.jsonl"
NOT_COMPUTED = ("the power of the plan's rules at this size. This tool counts; it does not know the method. The simulation "
                "study of the method is where power is measured: run it on synthetic cases of this size before the plan is registered "
                "(for the built-in gain method, `methods/gain/simulation_study.py --passes N`) and compare")
DRAW = "every item ranked by the sha256 of the seed, a line break and the item's identifier; the first k taken"
DRAWN_AT = ("the unblinding, after the registration: the seed is the sha256 of `science-factory random hold-out`, the merge commit GitHub created "
            "for the registration request (as the platform says when asked then) and this proposal's sha256, each on its own line; in local "
            "mode, of `science-factory random hold-out, local registration`, the random value the study's first local registration made outside the "
            "agent's sandbox (kept in the acts ledger) and this proposal's sha256")
VARIABILITY = (". Nor does it use the record's own variability: that is a measured value, which a description never holds and a "
               "proposal never reads. Take it from the working data in the method's simulation study, at the size counted here")


now, sha_bytes, sha_file = common.now, common.sha_bytes, common.sha_file


def subject_key(subject) -> str:
    """The subject written one way, so that two spellings of the same keys and values match (case and spacing)."""
    if not isinstance(subject, dict):
        return json.dumps(" ".join(str(subject).split()).casefold())
    return json.dumps({" ".join(str(k).split()).casefold(): " ".join(str(v).split()).casefold() for k, v in subject.items()}, sort_keys=True)


# ---- working data a seeded work already analysed (factory version 0.55.0) --------------------
ANALYSED = "working-data.already-analysed"  # the kind of line `sf.py library confirm` writes for a confirmed dataset of a seeded work
WITHDRAWN = "working-data.already-analysed.withdrawn"  # the line `library confirm --withdraw` writes: the scientist took a dataset back
EVERYWHERE = ("global", "world", "globe", "everywhere", "all", "earth")
VERSION_WORDS = ("version", "ver", "release", "rel", "edition", "collection", "v")
VERSION_TOKEN = re.compile(r"^(?:v?\d+(?:\.\d+)*[a-z]?|[a-z]\d+(?:\.\d+)+|r\d{4}[a-z]?|\d{4}(?:\d{2}){0,2})$")


def names_of(it: dict, meta: dict) -> list:
    """What an Item is of, by name: its series or name; an Item with neither is of whatever the subject and the description say."""
    own = [str(it[k]) for k in ("series", "name") if it.get(k)]
    if own:
        return own
    subj = meta.get("subject")
    return [str(v) for v in (subj.values() if isinstance(subj, dict) else [subj])] + ([str(meta["what"])] if meta.get("what") else [])


def tokens(text) -> list:
    return [t for t in re.split(r"[^a-z0-9.]+", str(text or "").casefold().replace("_", " ")) if t.strip(".")]


def identity(name) -> tuple:
    """(the product's family, as whole words, and the version its name carries): HadCRUT5 is (hadcrut, 5), GISTEMP v4 is (gistemp, v4),
    ERA5-Land is (era land, 5), CRU TS is (cru ts, None). A version is a trailing number, v4, C6.1, R2023a or a date, and the words
    version or release; glued to a name (HadCRUT5, GISTEMPv5) it is split off."""
    family, version = [], None
    for t in tokens(name):
        t = t.strip(".")
        if t in VERSION_WORDS:
            continue
        if VERSION_TOKEN.match(t) and family:
            version = version or t.lstrip("v")
            continue
        m = re.match(r"^([a-z]{3,}?)(v?\d+(?:\.\d+)*[a-z]?)$", t)
        if m:
            family.append(m.group(1))
            version = version or m.group(2).lstrip("v")
            continue
        family.append(t)
    return " ".join(family), version


def product_match(product, names) -> str | None:
    """`same` when one of the names is the product's family (any version), `near` when the product's words stand inside a name or a
    name's inside the product's, whole words only (ERA5 and ERA5-Land, VIIRS and a collection of MODIS and VIIRS), else None."""
    fam = identity(product)[0]
    if not fam:
        return None
    near = None
    for n in names:
        other = identity(n)[0]
        if other == fam:
            return "same"
        if other and (f" {fam} " in f" {other} " or f" {other} " in f" {fam} "):
            near = "near"
    return near


def region_meets(seeded, held) -> str:
    """`yes` when the two regions meet (either is everywhere, or held out without a region; the same name; one name's words inside the
    other's), `unknown` when both are named and the names cannot tell."""
    if not seeded or not held:
        return "yes"
    s, h = tokens(seeded), tokens(held)
    if " ".join(s) in EVERYWHERE or " ".join(h) in EVERYWHERE or s == h or set(s) <= set(h) or set(h) <= set(s):
        return "yes"
    return "unknown"


def reach_of(kind: str, items: list, fresh: list, rule: dict, meta: dict) -> list:
    """What the held-out data reaches, by name, period, region and version: its Items, every Item a random hold-out may draw, and the window
    after a release's cut-off or of forecasts, spans of one name and region merged only where they touch. The proposal keeps it, so a later
    check asks again."""
    rows = []
    for it in items if kind == "random" else fresh:
        sp = span(it)
        if sp:
            rows.append((tuple(names_of(it, meta)), sp[0][:10], sp[1][:10], it.get("region") or it.get("site"), it.get("version")))
    window = None
    if kind == "next-release" and rule.get("cut_off"):
        window = ((dt.date.fromisoformat(str(rule["cut_off"])[:10]) + dt.timedelta(days=1)).isoformat(), (rule.get("periods") or {}).get("until"))
    elif kind == "forecasts-scored-later" and rule.get("from"):
        window = (rule["from"], rule.get("until"))
    if window:
        for names in dict.fromkeys(tuple(names_of(it, meta)) for it in items) or [tuple(names_of({}, meta))]:
            rows.append((names, window[0], window[1], None, None))
    merged = []
    for names, start, end, region, version in sorted(rows, key=lambda r: (r[0], str(r[3]), str(r[4]), r[1])):
        last = merged[-1] if merged else None
        touching = (last and (last["names"], last["region"], last["version"]) == (list(names), region, version) and last["end"] is not None
                    and start <= (dt.date.fromisoformat(last["end"]) + dt.timedelta(days=1)).isoformat())
        if touching:
            last["end"] = None if end is None else max(last["end"], end)
        else:
            merged.append({"names": list(names), "start": start, "end": end, "region": region, "version": version})
    return merged


def cited_of(e: dict) -> str:
    fams = [str(a).split(",")[0].strip() if "," in str(a) else str(a).split()[-1] for a in e.get("authors") or []]
    who = fams[0] if len(fams) == 1 else f"{fams[0]} and {fams[1]}" if len(fams) == 2 else f"{fams[0]} et al." if fams else str(e.get("title"))
    return f"{who} ({e.get('year') or 'n.d.'})"


def library_lines() -> tuple:
    """(the confirmed datasets of your own works in your library, as record lines; every candidate your library holds, as (entry, id);
    why your library could not be read, or None). Read so a
    repository whose record lacks them is still checked against them."""
    try:
        f = neighbour("settings").home_folder() / "library" / "library.yaml"
        if not f.is_file():
            return [], set(), None
        data = yaml.safe_load(f.read_text())
    except Exception as e:  # noqa: BLE001 (inside a sandbox the folder may be closed: said, never taken for an empty library)
        return [], set(), f"your library could not be read ({' '.join(str(e).split())[:120]})"
    out, known = [], set()
    for e in (data or {}).get("entries") or []:
        for c in e.get("candidates") or [] if e.get("own") else []:
            known.add((e.get("id"), c.get("id")))
            if c.get("kind") == "dataset" and c.get("confirmed") and not c.get("withdrawn"):
                out.append({"kind": ANALYSED, "product": c.get("product"), "version": c.get("version"), "from": c.get("from"), "until": c.get("until"),
                            "region": c.get("region"), "library": e.get("id"), "cited": cited_of(e), "title": e.get("title"), "candidate": c.get("id"),
                            "in_words": f"{c.get('product')}" + (f" {c['version']}" if c.get("version") else "") + f", {c.get('from')} to {c.get('until')}, "
                                        + (c.get("region") or "every region (the work names none)"),
                            "confirmed": {"told_by": c["confirmed"].get("told_by")}, "from_your_library": True})
    return out, known, None


def analysed_lines(studies, notes: list | None = None) -> list:
    """The working data your own works already analysed: this record's lines (a dataset withdrawn after it was confirmed left out), and the
    confirmed datasets in your library, which are the current word where it can be read."""
    last = {}
    for ln in record_lines(Path(studies)) if studies and Path(studies).is_dir() else []:
        if ln.get("kind") in (ANALYSED, WITHDRAWN):
            last[(ln.get("library"), ln.get("candidate"))] = ln
    mine, known, why = library_lines()
    if why and notes is not None:
        notes.append(f"{why}: checked against this record only")
    on_record = {k for k, ln in last.items() if ln.get("kind") == ANALYSED}
    out = {k: ln for k, ln in last.items() if ln.get("kind") == ANALYSED}
    here = {(ln["library"], ln["candidate"]) for ln in mine}
    for k in list(out):  # a dataset your library holds but no longer as confirmed (withdrawn there) is not working data
        if k in known and k not in here:
            out.pop(k)
    missing = []
    for ln in mine:
        k = (ln["library"], ln["candidate"])
        if k not in out:
            out[k] = ln
            if k not in on_record:
                missing.append(f"{ln['cited']}, {ln['candidate']}")
    if missing and notes is not None:
        notes.append("your library holds datasets of your own works that are not on this record (" + "; ".join(missing) + "): they were checked "
                     "from your library; put them on this record with `sf.py library confirm <entry> <candidate> --studies <this folder of studies>`")
    return list(out.values())


def analysed_check(reach: list, studies) -> tuple:
    """(the overlaps, refused; the notes for the scientist to judge at the registration; the lines checked against)."""
    out, notes = [], []
    lines = analysed_lines(studies, notes)
    all_names = sorted({n for r in reach for n in r["names"]})
    for ln in lines:
        seen_any = False
        for r in reach:
            if not (r["start"] <= str(ln.get("until")) and (r["end"] is None or r["end"] >= str(ln.get("from")))):
                continue
            first, last = max(r["start"], str(ln["from"])), min(r["end"] or str(ln["until"]), str(ln["until"]))
            where = region_meets(ln.get("region"), r.get("region"))
            match = product_match(ln.get("product"), r["names"])
            what = f"{', '.join(r['names'][:2])}{' in ' + r['region'] if r.get('region') else ''} from {first} to {last}"
            work = f"your own work {ln.get('cited')} (\"{ln.get('title')}\", {ln.get('library')} in your library)"
            if match:
                seen_any = True
            if match == "same" and where == "yes":
                after = (dt.date.fromisoformat(str(ln["until"])) + dt.timedelta(days=1)).isoformat()
                v_then = str(ln.get("version") or identity(ln.get("product"))[1] or "") or None
                v_now = str(r.get("version") or next((identity(n)[1] for n in r["names"] if identity(n)[1]), None) or "") or None
                if v_then and v_now and v_then.lstrip("v") != v_now.lstrip("v"):
                    out.append(f"the held-out data would hold {what} in version {v_now}, which reprocesses years {work} analysed in version {v_then}: "
                               "a later version of the same years is still those years, working data already analysed. Use it to check the "
                               "claim on the working data, as a robustness check, never as held-out data. Hold out what the work did not use: "
                               f"the data from {after} on, or another region")
                else:
                    out.append(f"the held-out data would hold {what}, which {work} already analysed: {ln.get('in_words')}, as "
                               f"{(ln.get('confirmed') or {}).get('told_by')} confirmed to the agent. Data a work of yours used is working data, already "
                               f"analysed, and cannot check that work's claims. Hold out what it did not use: for {ln.get('product')}, the data from "
                               f"{after} on (a later period from {after}, or the next release), or another region. If this is not the data your work "
                               "used, the scientist can withdraw or correct that dataset (`sf.py library confirm <entry> <candidate> --withdraw`)")
            elif match == "same":
                notes.append(f"the regions could not be compared by name: {work} used {ln.get('product')} for {ln.get('region')}, and this holds out "
                             f"{what}: ask the scientist whether they meet, before the registration")
            elif match == "near" and where == "yes":
                notes.append(f"a near match by name: {work} used {ln.get('product')}, and this holds out {what}. Ask the scientist whether it is "
                             "the same product; if it is, propose again after it is corrected in your library")
            elif where == "yes" and not match:
                notes.append(f"another record of the years and region {work} analysed ({ln.get('in_words')}): this holds out {what}. Agreement "
                             "there checks the record, not that the claim holds outside what you saw")
        if not seen_any and any(r["start"] <= str(ln.get("until")) and (r["end"] is None or r["end"] >= str(ln.get("from"))) for r in reach):
            notes.append(f"your work's product {ln.get('product')} ({ln.get('cited')}) is named nowhere in the held-out data (its names: "
                         f"{', '.join(all_names[:8])}): if it is the same data under another name, say so to the scientist")
    return list(dict.fromkeys(out)), list(dict.fromkeys(notes)), lines


def analysed_problems(reach: list, studies) -> list:
    """Each overlap of the held-out data with working data a seeded work already analysed, in plain words."""
    return analysed_check(reach, studies)[0]


# ---- metadata, and nothing else ----------------------------------------------------
def read_metadata(path, drop=()) -> dict:
    """The one description this tool reads to make a proposal: a STAC description, metadata only (what exists, never what was
    measured), read through tools/stac.py into the tool's own shape (subject, items, files, releases), its refusals first: a
    property or asset field a proposal does not read is refused unless named in `drop`, because a field nobody named may hold
    values. Anything that is not a STAC description is refused."""
    f = Path(path)
    if not f.is_file():
        raise Refused(f"`--metadata {path}` names no file")
    if not is_stac(f):
        raise Refused(f"`--metadata {path}` is not a STAC description (a Collection's or Catalog's JSON, a FeatureCollection or NDJSON "
                      "of Items): this looks like data, not a description of data. A proposal is made from metadata "
                      "only: identifiers, sites, regions, dates, releases and counts, never a measured value. Describe the data first "
                      "(`held_out.py describe --stac DIR`)")
    st = _stac()
    try:
        desc = st.read_description(f)
        got = st.to_metadata(desc, drop)
    except st.Refused as r:
        raise Refused(f"the STAC description {f.name}: {r}")
    _check_meta(got["meta"])
    return {"meta": got["meta"], "sha256": desc["sha256"], "path": str(f.resolve()), "stac": got["stac"], "read": desc["files"]}


def _check_meta(meta) -> None:
    """The shape a STAC description is read into, checked whole: what a proposal counts is identifiers, dates and counts."""
    if not isinstance(meta, dict):
        raise Refused("the description is read into a mapping with `subject` and `items`")
    other = sorted(set(map(str, meta)) - set(TOP_KEYS))
    if other:
        raise Refused(f"`{other[0]}` is not a key of the shape a description is read into (it has {', '.join(TOP_KEYS)})")
    if not isinstance(meta.get("subject"), dict) or not meta["subject"]:
        raise Refused("`subject` says what the data is about, as key: value (the same keys a later plan's `pair` carries)")
    items = meta.get("items")
    if not isinstance(items, list) or not items:
        raise Refused("`items` lists what data exists, one mapping for each item (a site, a granule, a month of passes)")
    ids = set()
    for n, it in enumerate(items, 1):
        if not isinstance(it, dict):
            raise Refused(f"item {n} is not a mapping")
        bad = sorted(set(map(str, it)) - set(ITEM_KEYS))
        if bad:
            raise Refused(f"item {n} has the key `{bad[0]}`, which is not metadata this tool knows ({', '.join(ITEM_KEYS)}). A field "
                          "it does not know may be a measured value, and a proposal never reads one")
        if not isinstance(it.get("id"), str) or not it["id"].strip():
            raise Refused(f"item {n} has no `id`: each item is named, so that held-out data can say which items it holds")
        if it["id"] in ids:
            raise Refused(f"the identifier `{it['id']}` is given twice")
        ids.add(it["id"])
        for k in TEXT_ITEM_KEYS:
            if k in it and not isinstance(it[k], str):
                raise Refused(f"item {it['id']}: `{k}` is text")
        for k in ("start", "end", "time", "date"):
            if k in it and not (isinstance(it[k], (str, dt.date)) and DATE.fullmatch(str(it[k]))):
                raise Refused(f"item {it['id']}: `{k}` is a date written YYYY-MM-DD")
        if "count" in it and not (isinstance(it["count"], int) and not isinstance(it["count"], bool) and it["count"] >= 0):
            raise Refused(f"item {it['id']}: `count` is a whole number of observations, never a measured value")
        for k in NUMERIC_ITEM_KEYS:
            if k in it and not (isinstance(it[k], (int, float)) and not isinstance(it[k], bool)):
                raise Refused(f"item {it['id']}: `{k}` is a number (a position)")
    for r in meta.get("releases") or []:
        if not isinstance(r, dict) or not isinstance(r.get("name"), str) or set(map(str, r)) - set(RELEASE_KEYS):
            raise Refused(f"each entry of `releases` is a mapping with `name` and at most {', '.join(RELEASE_KEYS)}")
        if "cadence" in r and r["cadence"] not in CADENCES:
            raise Refused(f"release {r['name']}: `cadence` is one of {', '.join(CADENCES)}")
        for k in ("date", "after"):
            if k in r and not (isinstance(r[k], (str, dt.date)) and DATE.fullmatch(str(r[k]))):
                raise Refused(f"release {r['name']}: `{k}` is a date written YYYY-MM-DD")
        for k in ("per_period", "expected_items", "expected_count"):
            if k in r and not (isinstance(r[k], int) and not isinstance(r[k], bool) and r[k] >= 0):
                raise Refused(f"release {r['name']}: `{k}` is a whole number")
    for fl in meta.get("files") or []:
        if (not isinstance(fl, dict) or set(map(str, fl)) - set(FILE_KEYS) or not isinstance(fl.get("name"), str)
                or not SHA256.fullmatch(str(fl.get("sha256") or ""))):
            raise Refused(f"each entry of `files` is a mapping with `name` and `sha256` (64 hexadecimal digits), and at most {', '.join(FILE_KEYS)}")
        if "rows" in fl and not (isinstance(fl["rows"], int) and not isinstance(fl["rows"], bool) and fl["rows"] >= 0):
            raise Refused(f"file {fl['name']}: `rows` is a whole number")


def span(it: dict) -> tuple | None:
    first = it.get("start") or it.get("time") or it.get("date")
    last = it.get("end") or it.get("time") or it.get("date")
    return (str(first), str(last)) if first and last else None


def last_date(items: list) -> str | None:
    """The last date the metadata lists: where the data as it stands ends."""
    ends = [s[1] for s in map(span, items) if s]
    return max(ends) if ends else None


def add_period(day: dt.date, cadence: str, n: int) -> dt.date:
    """The day n periods of a cadence after a day (a month after 31 January is the last day of February)."""
    months, days = CADENCES[cadence]
    if not months:
        return day + dt.timedelta(days=days * n)
    m = day.month - 1 + months * n
    y, m = day.year + m // 12, m % 12 + 1
    last = (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1)).day
    return dt.date(y, m, min(day.day, last))


def series_of(it: dict) -> str:
    return str(it.get("series") or it.get("site") or it["id"])


def draw(seed: str, population: list, k: int) -> list:
    """The random hold-out: deterministic in the seed and the population, and in nothing else (not the order of the file)."""
    ranked = sorted(set(population), key=lambda u: hashlib.sha256(f"{seed}\n{u}".encode()).hexdigest())
    return sorted(ranked[:k])


def seed_at_the_registration(merge_commit: str, proposal_sha256: str) -> str:
    """The seed of a random hold-out: from the merge commit of the registration request and the proposal, nothing else."""
    if not re.fullmatch(r"[0-9a-f]{40,64}", str(merge_commit)) or not re.fullmatch(r"[0-9a-f]{64}", str(proposal_sha256)):
        raise Refused("a random hold-out is drawn from the registration's merge commit (its full checksum) and the proposal's sha256")
    return sha_bytes(f"science-factory random hold-out\n{merge_commit}\n{proposal_sha256}".encode())


def draw_at_the_registration(p: dict, merge_commit: str, proposal_sha256: str) -> dict:
    """The members of a random hold-out, drawn from the registration's merge commit: {seed, members, k, of}."""
    d, rule = p.get("draw") or {}, p.get("rule") or {}
    seed = seed_at_the_registration(merge_commit, proposal_sha256)
    return {"seed": seed, "merge_commit": merge_commit, "proposal_sha256": proposal_sha256, "k": int(rule.get("k") or 0),
            "of": len(d.get("drawn_from") or []), "members": draw(seed, list(d.get("drawn_from") or []), int(rule.get("k") or 0))}


def seed_at_the_local_registration(value: str, proposal_sha256: str) -> str:
    """The seed of a random hold-out in local mode: from the random value the first local registration of the study made outside the
    agent's sandbox, kept in the acts ledger, and the proposal, nothing else; apart from a merge commit's seed by its first line."""
    if not re.fullmatch(r"[0-9a-f]{64}", str(value)) or not re.fullmatch(r"[0-9a-f]{64}", str(proposal_sha256)):
        raise Refused("a random hold-out in local mode is drawn from the local registration's random value (64 hexadecimal digits, kept in "
                      "the acts ledger) and the proposal's sha256")
    return sha_bytes(f"science-factory random hold-out, local registration\n{value}\n{proposal_sha256}".encode())


def draw_at_the_local_registration(p: dict, value: str, proposal_sha256: str) -> dict:
    """The members of a random hold-out in local mode, drawn from the first local registration's random value: {seed, members, k, of}."""
    d, rule = p.get("draw") or {}, p.get("rule") or {}
    seed = seed_at_the_local_registration(value, proposal_sha256)
    return {"seed": seed, "local_value": value, "proposal_sha256": proposal_sha256, "k": int(rule.get("k") or 0),
            "of": len(d.get("drawn_from") or []), "members": draw(seed, list(d.get("drawn_from") or []), int(rule.get("k") or 0))}


def observations(items: list) -> int | None:
    return sum(it["count"] for it in items) if items and all("count" in it for it in items) else None


# ---- the proposal ----------------------------------------------------------------
def propose(a) -> dict:
    """Make a proposal. Returns {proposal, seed or None}; writes nothing. Reads the STAC description and nothing else."""
    if a.kind not in KINDS:
        raise Refused(f"`--kind` is one of {', '.join(KINDS)}")
    for name, text in (("--what", a.what), ("--why", a.why), ("--unfair", a.unfair)):
        if not str(text or "").strip():
            raise Refused(f"`{name}` is written in words: " + {"--what": "exactly what data is kept for the check",
                                                                 "--why": "why that data suits the question",
                                                                 "--unfair": "what would make it unfair as a check (a regime change, "
                                                                             "a new sensor, a site unlike the others)"}[name])
    if not ACTOR.fullmatch(str(a.by or "")) or str(a.by).lower() in PLACEHOLDERS:
        raise Refused("`--by` is human:<id> or agent:<id>, the actor's own name")
    if str(a.by).startswith("agent:") and not str(a.model or "").strip():
        raise Refused("an agent says which model it is: pass --model <the model's name>")
    got = read_metadata(a.metadata, [d.strip() for d in str(getattr(a, "drop_properties", None) or "").split(",") if d.strip()])
    meta = got["meta"]
    items = meta["items"]
    box = None
    if getattr(a, "bbox", None):
        st = _stac()
        try:
            box = st.parse_bbox(a.bbox)
        except st.Refused as r:
            raise Refused(str(r))
        if a.kind not in ("later-period", "next-release"):
            raise Refused("`--bbox` goes with a later period or the next release: the held-out data is then the Items after a date that meet the box")
    rule, fresh, working, neither, members, seed, population = {}, [], [], [], [], None, []
    if a.kind in ("later-period", "contrasting-conditions", "forecasts-scored-later"):
        words = KINDS[a.kind][0]
        if not (a.from_ and DATE.fullmatch(a.from_)) or (a.until and not DATE.fullmatch(a.until)):
            raise Refused(f"{words} starts on a date: `--from YYYY-MM-DD`, and may end on one (`--until YYYY-MM-DD`)")
        if a.kind == "contrasting-conditions" and not a.until:
            raise Refused("a period of contrasting conditions ends on a date too: `--until YYYY-MM-DD`")
        if a.until and a.until < a.from_:
            raise Refused("`--until` is before `--from`")
        rule = {"from": a.from_, "until": a.until}
        for it in items:
            s = span(it)
            if s is None:
                raise Refused(f"item {it['id']} has no dates (`start` and `end`, or `time`): {words} is chosen by dates")
            if s[0] >= a.from_ and (not a.until or s[1] <= a.until):
                fresh.append(it)
            elif s[1] < a.from_ or (a.kind == "contrasting-conditions" and s[0] > a.until):
                working.append(it)
            else:
                neither.append(it)
        if a.kind == "forecasts-scored-later" and (fresh or neither):
            raise Refused(f"forecasts are scored on data that does not exist yet, and the metadata already lists data from {a.from_} on "
                          f"({(fresh or neither)[0]['id']}): that is a later period (`--kind later-period`)")
        if box is not None:  # Items in the period that do not meet the box are neither fresh nor to be explored: the window still sandboxes them
            away = [it for it in fresh if not _stac().bbox_meets(got["stac"]["items"][it["id"]]["bbox"], box)]
            fresh = [it for it in fresh if it not in away]
            neither += away
        members = [it["id"] for it in fresh]
    elif a.kind == "another-record":
        names = [s.strip() for s in (getattr(a, "records", None) or "").split(",") if s.strip()]
        if not names:
            raise Refused("a different instrument or record names it: `--records NAME`, the `series` or `release` its items carry")
        rule = {"records": names}
        for it in items:
            (fresh if (it.get("series") in names or it.get("release") in names) else working).append(it)
        members = [it["id"] for it in fresh]
    elif a.kind == "another-site":
        sites = [s.strip() for s in (a.sites or "").split(",") if s.strip()]
        regions = [s.strip() for s in (a.regions or "").split(",") if s.strip()]
        if not sites and not regions:
            raise Refused("another site or region names it: `--sites a,b` or `--regions r`")
        rule = {"sites": sites, "regions": regions}
        for it in items:
            (fresh if (it.get("site") in sites or it.get("region") in regions) else working).append(it)
        members = sorted({it.get("site") or it["id"] for it in fresh})
    elif a.kind == "next-release":
        if not str(a.release or "").strip():
            raise Refused("the next release is named: `--release NAME`, as the provider names it")
        name = a.release.strip()
        declared = [r for r in meta.get("releases") or [] if r.get("name") == name]
        if not declared:
            raise Refused(f"the release `{name}` is not declared in the metadata's `releases`: a release held out is one the "
                          "metadata says is coming (its name, and its cadence or its date)")
        fresh = [it for it in items if it.get("release") == name]
        working = [it for it in items if it.get("release") != name]
        # The data as it stands: the release is what comes after its last date. A release that arrives as new rows of the
        # same file carries no mark of its own, so the cut-off and the files' checksums are what the start binds.
        cut = str(declared[0].get("after") or last_date(working) or "")
        if not cut:
            raise Refused("a release held out is fixed by the last date of the data as it stands, and the description lists no Item "
                          "outside the release and the release declares no `after`: the metadata cannot fix it")
        later = [it["id"] for it in working if span(it) and span(it)[1] > cut]
        if later:
            raise Refused(f"the release `{name}` comes after {cut}, and the metadata lists working data after that ({later[0]})")
        rule = {"release": name, "cut_off": cut, "files": {fl["name"]: fl["sha256"] for fl in meta.get("files") or []}}
        for k, v in (("cadence", declared[0].get("cadence")), ("expected_on", declared[0].get("date"))):
            if v:  # the confirmatory study reads these at its unblinding, to say it is waiting for the release
                rule[k] = str(v)
        if a.periods is not None:
            cadence = declared[0].get("cadence")
            if not cadence:
                raise Refused(f"`--periods {a.periods}` counts periods of the release's cadence, and `{name}` declares none in the metadata")
            if a.periods < 1:
                raise Refused("`--periods` is a whole number of periods, one or more")
            first = dt.date.fromisoformat(cut) + dt.timedelta(days=1)
            final = add_period(first, cadence, a.periods) - dt.timedelta(days=1)
            months, days = CADENCES[cadence]
            reach = add_period(dt.date.fromisoformat(cut), cadence, -1).isoformat()
            going = sorted({series_of(it) for it in working if span(it) and span(it)[1] > reach})
            per = declared[0].get("per_period")
            rule["periods"] = {"n": a.periods, "cadence": cadence, "from": first.isoformat(), "until": final.isoformat(),
                               "per_period": per if per is not None else len(going),
                               "per_period_from": "the release's `per_period`" if per is not None else
                               "the series whose items reach the last period before the cut-off: " + (", ".join(going) or "none")}
        members = [it["id"] for it in fresh]
    else:  # random
        f = 0.2 if a.fraction is None else a.fraction
        if not 0 < f < 1:
            raise Refused("`--fraction` is between 0 and 1: the share of the items held out")
        unit = a.draw_over or ("site" if all(it.get("site") for it in items) else "id")
        if unit not in ("site", "id"):
            raise Refused("`--draw-over` is site or id")
        if unit == "site" and not all(it.get("site") for it in items):
            raise Refused("a draw over sites needs a `site` on every item")
        population = sorted({it[unit] for it in items})
        k = max(1, round(f * len(population)))
        if k >= len(population):
            raise Refused(f"held-out data of {k} of {len(population)} leaves nothing to explore")
        members = []  # to be drawn at the registration, from what nobody here can choose; no seed is made
        rule = {"fraction": f, "draw_over": unit, "k": k, "of": len(population), "method": DRAW, "drawn_at": DRAWN_AT}
        working = list(items)  # until the draw, every item may still be drawn: an exploratory study cannot hold any out, nor explore one
    if not working and a.kind != "random":
        raise Refused("this proposal leaves no working data: everything the metadata lists would be kept unopened")
    if not fresh and a.kind not in ("next-release", "random", "forecasts-scored-later"):
        raise Refused("this proposal keeps nothing: no item in the metadata falls in it")
    releases = [r for r in meta.get("releases") or [] if r.get("name") == rule.get("release")]
    size = {"held_out_Items": len(fresh), "working_items": len(working), "held_out_observations": observations(fresh),
            "working_observations": observations(working)}
    if neither:
        size["items_in_neither"] = [it["id"] for it in neither]
    if a.kind == "next-release" and not fresh:
        size["held_out_Items"] = releases[0].get("expected_items") if releases else None
        size["held_out_observations"] = releases[0].get("expected_count") if releases else None
        size["expected_on"] = releases[0].get("date") if releases else None
        if rule.get("periods"):
            pr = rule["periods"]
            size["held_out_periods"] = pr["n"]
            size["held_out_observations"] = pr["n"] * pr["per_period"]
            size["held_out_window_of"] = {"start": pr["from"], "end": pr["until"]}
    size["computed_here"] = "counts of items and of observations (the `count` of each item), from the metadata" + (
        "; for a stated number of periods of the release's cadence, the periods and the observations they bring"
        if rule.get("periods") else "")
    size["not_computed_here"] = NOT_COMPUTED + (VARIABILITY if a.kind == "next-release" else "")
    held = {"pair": meta["subject"]}
    if KINDS[a.kind][3] == "window":
        held["window"] = {"start": a.from_, "end": a.until or "CHOOSE: the last date of the period"}
    proposal = {
        "says": "a proposal of the held-out data for a confirmatory study, made from metadata only; written by tools/held_out.py",
        "kind": a.kind, "kind_in_words": KINDS[a.kind][0],
        "what": " ".join(str(a.what).split()), "why_it_suits": " ".join(str(a.why).split()),
        "what_would_make_it_unfair": " ".join(str(a.unfair).split()), "caution": KINDS[a.kind][1],
        "subject": meta["subject"], "rule": rule, "members": members, "test_size": size,
        "metadata": {"file": os.path.basename(got["path"]), "sha256": got["sha256"], "items": len(items),
                     "fields": sorted({k for it in items for k in it}), "what": meta.get("what")},
        "held_out_as": KINDS[a.kind][2], "held_out_for_the_plan": held,
        "proposed": {"by": a.by, "model": a.model, "at": now(), "tool_sha256": sha_file(TOOL)},
    }
    proposal["stac"] = stac_block(a, got, rule, fresh, working, box)
    proposal["held_out_reach"] = reach_of(a.kind, items, fresh, rule, meta)
    studies = getattr(a, "studies", None)
    overlap, notes, seen = analysed_check(proposal["held_out_reach"], studies)
    if overlap:
        raise Refused("this hold-out overlaps working data already analysed: " + "; ".join(overlap) + ". Nothing was written")
    if seen or notes:
        proposal["already_analysed"] = {"checked_against": [f"{ln.get('cited')}: {ln.get('in_words')}" for ln in seen], "overlaps": "none",
                                        **({"notes": notes} if notes else {})}
    if a.kind == "random":
        size.update(held_out_Items=rule["k"], working_items=None, held_out_observations=None, working_observations=None,
                    to_be_drawn=f"{rule['k']} of {rule['of']} ({unit}s), drawn at the registration")
        proposal["draw"] = {"at": "the registration", "drawn_from": population, "seed_from": DRAWN_AT,
                            "not_before_the_registration": "no seed exists before the registration request is merged, so nobody can draw again until the members suit them"}
    return {"proposal": proposal, "seed": None}


def stac_block(a, got: dict, rule: dict, fresh: list, working: list, box) -> dict:
    """What a proposal made from a STAC description binds: the query that is the held-out data (the collection, the time after
    the cut-off or inside the later period, a box or none), the held-out Items published now with each asset's checksum (bound
    at the registration; none when the release is not out, and then the query is what is bound), and the working Items by checksum
    (what the sandbox lets an analysis read)."""
    st, sx = _stac(), got["stac"]
    cid = sx["collection"]
    if KINDS[a.kind][3] == "window":  # a later period, a period of contrasting conditions, forecasts scored later: the period is the query
        q = st.query_of(cid, a.from_, a.until, box)
    elif a.kind == "next-release":
        first = (dt.date.fromisoformat(rule["cut_off"]) + dt.timedelta(days=1)).isoformat()
        q = st.query_of(cid, first, (rule.get("periods") or {}).get("until"), box)
    else:
        q = {"collections": [cid], "datetime": None, "bbox": None, "ids": "the members"}

    def bound(it):
        s_ = sx["items"][it["id"]]
        return {"id": it["id"], "start": s_["start"], "end": s_["end"], "assets": s_["assets"]}
    unsummed = [it["id"] for it in fresh + working if any(v["sha256"] is None for v in sx["items"][it["id"]]["assets"].values())
                or not sx["items"][it["id"]]["assets"]]
    return {"collection": cid, "description": {"file": os.path.basename(got["path"]), "kind": sx["kind"], "sha256": got["sha256"],
                                               "files_read": len(got.get("read") or [])},
            "catalog": got["path"], "query": q,
            "items": [bound(it) for it in fresh] if a.kind != "random" else [],
            "published": bool(fresh) if a.kind != "random" else None,
            "working_items": [bound(it) for it in working], "without_checksums": unsummed, "dropped_unread": sx["dropped"]}


# ---- describe: data as STAC, from its date column ------------------
WHEN = re.compile(r"^(\d{4})(?:-(\d{1,2})(?:-(\d{1,2}))?)?$")   # a year, a month (YYYY-MM) or a day (YYYY-MM-DD)


def span_of_cell(text: str) -> tuple | None:
    """The first and last day a date cell stands for: a day, a whole month or a whole year."""
    m = WHEN.fullmatch(str(text).strip())
    if not m:
        return None
    try:
        y, mo, d = int(m.group(1)), int(m.group(2) or 0), int(m.group(3) or 0)
        if d:
            day = dt.date(y, mo, d)
            return day, day
        if mo:
            return dt.date(y, mo, 1), add_period(dt.date(y, mo, 1), "monthly", 1) - dt.timedelta(days=1)
        return dt.date(y, 1, 1), dt.date(y, 12, 31)
    except ValueError:
        return None


def catalog_of(p: dict, proposal_path) -> str | None:
    """Where the STAC description of a proposal is: a local path from the proposal's own folder."""
    c = (p.get("stac") or {}).get("catalog")
    if not c:
        return None
    return os.path.normpath(Path(os.path.abspath(proposal_path)).parent / str(c))


def describe_rows(f: Path, date_column: str, series_column, lat_column, lon_column) -> list:
    """(series, first day, last day, lat, lon) for each row of a CSV or Parquet file: its date column, and its series and
    position columns where named. No other column is read."""
    want = [c for c in (date_column, series_column, lat_column, lon_column) if c]
    if _stac().is_parquet(f):
        st = _stac()
        con = st.duck([f])
        try:
            have = [r[0] for r in con.execute("DESCRIBE SELECT * FROM read_parquet(?)", [str(f.resolve())]).fetchall()]
            for c in want:
                if c not in have:
                    raise Refused(f"`{c}` is not a column of {f.name} (it has {', '.join(have)})")
            # by position, never by pasting a name into the query (A6-01); the answer's names are checked against the file's
            cur = con.execute("SELECT " + ", ".join(f"#{have.index(c) + 1}" for c in want) + " FROM read_parquet(?)", [str(f.resolve())])
            if [d[0] for d in cur.description] != want:
                raise Refused(f"{f.name}: the columns came back under other names than asked for, so nothing is read")
            got = cur.fetchall()
        finally:
            con.close()
        table = [dict(zip(want, r)) for r in got]
    else:
        import csv
        rows = list(csv.reader(io.StringIO(f.read_bytes().decode("utf-8-sig", errors="replace"))))
        if not rows:
            raise Refused(f"{f.name} is empty")
        head = [c.strip() for c in rows[0]]
        for c in want:
            if c not in head:
                raise Refused(f"`{c}` is not a column of {f.name} (its header names {', '.join(head)})")
        idx = {c: head.index(c) for c in want}
        table = [{c: (r[i] if i < len(r) else "") for c, i in idx.items()} for r in rows[1:] if any(x.strip() for x in r)]
    out, bad = [], 0
    for r in table:
        v = r[date_column]
        got = (v, v) if isinstance(v, dt.date) and not isinstance(v, dt.datetime) else \
            ((v.date(), v.date()) if isinstance(v, dt.datetime) else span_of_cell(str(v) if v is not None else ""))
        if got is None:
            bad += 1
            continue
        name = str(r.get(series_column) or "").strip() if series_column else ""
        if series_column:
            try:
                float(name)
                raise Refused(f"the column `{series_column}` holds numbers ({name!r}): a series is named, not measured, so this is not a "
                              "series column, and nothing was written")
            except ValueError:
                pass
        pos = None
        if lat_column and lon_column:
            try:
                pos = (float(r[lat_column]), float(r[lon_column]))
            except (TypeError, ValueError):
                bad += 1
                continue
            if not (-90 <= pos[0] <= 90 and -180 <= pos[1] <= 180):
                raise Refused(f"{f.name} has a position outside the globe ({pos[0]}, {pos[1]}): `--lat-column` and `--lon-column` are degrees")
        out.append((name, got[0], got[1], pos))
    if bad:
        raise Refused(f"{bad} row(s) of {f.name} have no date in `{date_column}` that reads as YYYY, YYYY-MM or YYYY-MM-DD"
                      + (" or no position that reads as degrees" if lat_column else "") + ": this file cannot be described this way")
    if not out:
        raise Refused(f"{f.name} has no rows to describe")
    return out


def cmd_describe(a) -> None:
    """Describe data as STAC: a Collection, and one Item for each series and period of one long file (`--csv`), or for each file
    (`--files`), each with its time (start and end), its file by File Info checksum and size, and its place from the data's own
    positions where named, or the whole globe or none as the person states it. Validated against the shipped schemas."""
    st = _stac()
    out = Path(os.path.abspath(a.stac))
    subject = {}
    for part in str(a.subject or "").split(","):
        k, eq, v = part.partition("=")
        if not eq or not k.strip() or not v.strip():
            raise Refused("`--subject` is key=value,key=value: what the data is about, the keys a later plan's `pair` carries")
        subject[k.strip()] = v.strip()
    if bool(a.lat_column) != bool(a.lon_column):
        raise Refused("a position is named by both `--lat-column` and `--lon-column`")
    if not a.lat_column and a.place not in ("global", "none"):
        raise Refused("the data names no position (`--lat-column`, `--lon-column`), so say what place it covers: `--place global` (the "
                      "whole globe) or `--place none` (no geometry, which STAC allows, and then no bbox); the tool does not guess")
    if a.lat_column and a.place:
        raise Refused("`--place` is for data with no position of its own; the positions named are its place")
    if a.release and a.cadence not in CADENCES:
        raise Refused(f"a release this data will grow by has a cadence: `--cadence` is one of {', '.join(CADENCES)}")
    sources = [Path(os.path.abspath(x)) for x in ([a.csv] if a.csv else []) + list(a.files or [])]
    if bool(a.csv) == bool(a.files):
        raise Refused("describe as STAC takes one long file (`--csv`, one Item for each series and period) or `--files` (one Item for each file)")
    for f in sources:
        if not f.is_file():
            raise Refused(f"{f} names no file")
    cid = a.collection or "-".join(re.sub(r"[^A-Za-z0-9_.-]+", "-", v).strip("-") for v in subject.values()).lower() or "data"
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}", cid):
        raise Refused("`--collection` is a short identifier: letters, digits, `.`, `_` and `-`")
    many = a.ndjson or None
    groups = {}  # (item id) -> [first, last, count, positions, file, series]
    for f in sources:
        rows = describe_rows(f, a.date_column, a.series_column, a.lat_column, a.lon_column)
        for name, first, last, pos in rows:
            if a.csv:
                label = first.strftime("%Y" if a.period == "year" else "%Y-%m")
                key = f"{name}-{label}" if name else label
            else:
                key = f.stem if not name else f"{f.stem}-{name}"
            g = groups.setdefault(key, [first, last, 0, [], f, name])
            g[0], g[1], g[2] = min(g[0], first), max(g[1], last), g[2] + 1
            if pos:
                g[3].append(pos)
    names = {g[5] for g in groups.values() if g[5]}
    if len(names) > 100:
        raise Refused(f"`{a.series_column}` names {len(names)} series: more than a hundred is a column of values, not of names")
    if a.csv and a.period not in ("year", "month"):
        raise Refused("`--period` is year or month: one Item for each series and period")
    total = len(groups)
    nd = (total > st.NDJSON_FROM) if many is None else True
    item_dir = out if nd else out / "items"
    items = []
    for key, (first, last, n, pos, f, name) in sorted(groups.items()):
        iid = re.sub(r"[^A-Za-z0-9_.-]+", "-", key).strip("-")
        box = [min(p[1] for p in pos), min(p[0] for p in pos), max(p[1] for p in pos), max(p[0] for p in pos)] if pos else None
        extra = {"sf:count": n, **({"sf:series": name} if name else {})}
        items.append(st.make_item(iid, cid, first, last, f, item_dir, box, a.place or "none", extra))
    boxes = [it["bbox"] for it in items if it.get("bbox")]
    spatial = [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)] if boxes else list(st.GLOBAL)
    first = min(g[0] for g in groups.values())
    last = max(g[1] for g in groups.values())
    col = {"type": "Collection", "stac_version": st.STAC_VERSION, "stac_extensions": [], "id": cid,
           "description": " ".join(str(a.what).split()) + ("" if boxes else (" The data names no position: " + (
               "its Items carry the whole globe as their place, as stated" if a.place == "global" else
               "its Items carry no geometry, and the Collection's spatial extent is the whole globe, which STAC requires"))),
           "license": a.license or "other", "extent": {"spatial": {"bbox": [spatial]}, "temporal": {"interval": [[st.iso(first), st.iso(last, True)]]}},
           "sf:subject": subject, "sf:written_by": "tools/held_out.py describe, from the date column"
           + (", the series column" if a.series_column else "") + (", the position columns" if a.lat_column else "") + " only; no measured value is here"}
    if a.release:
        col["sf:releases"] = [{"name": a.release, "cadence": a.cadence, "after": last.isoformat(),
                               "note": f"the {a.cadence} update that adds data after {last.isoformat()}"}]
    try:
        done = st.write_description(out, col, items, ndjson=nd)
    except st.Refused as r:
        raise Refused(str(r))
    read_metadata(done["collection"])  # what it wrote is a description the proposing step accepts
    print(f"STAC description written: {done['collection']}: the collection `{cid}`, {done['items']} Item(s)"
          + (f" for {len(names)} series ({', '.join(sorted(names))})" if names else "") + f", {first} to {last}"
          + (" as one NDJSON file" if done["ndjson"] else " as one file each") + f", each asset by sha256 and size"
          + (f"; release `{a.release}` declared, {a.cadence}, after {last}" if a.release else ""))


def seed_path(proposal_path: Path) -> Path:
    return Path(proposal_path).with_suffix(".seed")


def record_lines(studies: Path) -> list:
    return common.json_lines(Path(studies) / RECORD, keep_unreadable=False)


def cmd_propose(a) -> None:
    out = Path(os.path.abspath(a.out))
    if out.suffix.lower() not in (".yaml", ".yml"):
        raise Refused("`--out` is the proposal's path, a .yaml file")
    if out.exists() or seed_path(out).exists():
        raise Refused(f"{out} (or its .seed) already exists: a proposal is written once, and a second proposal is a new file on the record")
    studies = Path(os.path.abspath(a.studies))
    got = propose(a)
    p, seed = got["proposal"], got["seed"]
    p["stac"]["catalog"] = os.path.relpath(os.path.abspath(p["stac"]["catalog"]), out.parent)  # from where the proposal is
    out.parent.mkdir(parents=True, exist_ok=True)
    body = ("# A proposal of the held-out data for a confirmatory study, written by tools/held_out.py from metadata only.\n"
            "# Do not edit it: the record beside the studies holds its checksum, and the study tool and the exploring tool\n"
            "# refuse a proposal that is not on it. A new choice is a new proposal.\n"
            + yaml.safe_dump(p, sort_keys=False, allow_unicode=True, width=110))
    out.write_text(body)
    studies.mkdir(parents=True, exist_ok=True)
    line = {"kind": "held-out-data.proposed", "held_out_kind": p["kind"], "subject": subject_key(p["subject"]), "proposal_sha256": sha_bytes(body.encode()),
            "seed_sha256": (p.get("draw") or {}).get("seed_sha256"), "members": len(p["members"]), "by": p["proposed"]["by"],
            "model": p["proposed"]["model"], "at": p["proposed"]["at"], "file": os.path.relpath(out, studies)}
    with (studies / RECORD).open("a") as f:
        f.write(json.dumps(line, sort_keys=True) + "\n")
    same = [ln for ln in record_lines(studies) if ln.get("subject") == line["subject"]]
    print("\n".join(in_words(p)))
    print(f"\nproposal written: {out}" + (" (a random hold-out: to be drawn at the registration, from the merge commit; no seed exists)" if p["kind"] == "random" else "")
          + f". On the record beside the studies ({studies / RECORD}): proposal {len(same)} for this subject.")
    if p["kind"] == "random":
        print("A random hold-out is for a confirmatory study's plan (`data.held_out.held_out_data`): an exploratory study cannot held out members "
              "that are drawn only at the registration, so it cannot start on this proposal")
        return
    print(f"To hold it out when the exploratory study starts: uv run tools/explore.py start ... --held-out-data {out}")


def load(path) -> dict:
    f = Path(path)
    try:
        p = yaml.safe_load(f.read_text())
    except (OSError, yaml.YAMLError):
        raise Refused(f"{path} is not a proposal that can be read")
    if not isinstance(p, dict) or p.get("kind") not in KINDS or not isinstance(p.get("members"), list):
        raise Refused(f"{path} is not a proposal written by tools/held_out.py")
    return p


def on_record(path, studies) -> dict:
    """Is this proposal file, byte for byte, one the tool recorded beside these studies? And how many proposals does
    that record hold for the same subject?"""
    p = load(path)
    sha = sha_file(Path(path))
    lines = record_lines(Path(studies))
    mine = [ln for ln in lines if ln.get("proposal_sha256") == sha]
    same = [ln for ln in lines if ln.get("subject") == subject_key(p.get("subject"))]
    return {"on_record": bool(mine), "sha256": sha, "for_this_subject": len(same),
            "position": (same.index(mine[0]) + 1) if mine and mine[0] in same else None}


def problems(path, studies=None, seed=None) -> list:
    """What is wrong with a proposal, in words; empty when nothing is. With `studies`, that it is on the record there.
    A random hold-out draws nothing before the registration: one that lists members, names a seed or has a seed file beside it
    was drawn where its proposer could draw again, and is refused; so is a seed handed in."""
    p, out = load(path), []
    for k in ("what", "why_it_suits", "what_would_make_it_unfair"):
        if not str(p.get(k) or "").strip():
            out.append(f"`{k}` is not written")
    if studies is not None and not on_record(path, studies)["on_record"]:
        out.append(f"this proposal is not on the record beside the studies ({Path(studies) / RECORD}), byte for byte: it was not "
                   "written by the tool there, or it was edited afterwards")
    if p["kind"] == "next-release" and not DATE.fullmatch(str((p.get("rule") or {}).get("cut_off") or "")):
        out.append("this proposal of the next release fixes no cut-off: nothing binds the data as it stands, so the release could "
                   "arrive in the working data as plain dated rows. Propose again, from metadata that declares the release")
    if studies is not None and p.get("held_out_reach"):  # a seeded work confirmed after the proposal was written is checked here too
        out += analysed_problems(p["held_out_reach"], studies)
    elif studies is not None and "held_out_reach" not in p and analysed_lines(studies):
        out.append("this proposal was written before factory version 0.55.0 and keeps no reach, so it cannot be checked against the working data "
                   "your own works already analysed: propose again")
    if p["kind"] == "random":
        d = p.get("draw") or {}
        if p.get("members") or d.get("seed_sha256") or seed_path(Path(path)).exists() or seed is not None:
            out.append("this random hold-out was drawn when its proposal was written, from a seed its proposer could make again and again "
                       "until the members suited them (or a seed is handed in): propose again with this tool, which draws nothing until "
                       "the registration, from the merge commit GitHub creates for the registration request")
        if d.get("at") != "the registration" or not isinstance(d.get("drawn_from"), list) or not d.get("drawn_from"):
            out.append("this random hold-out does not name the items it will be drawn from, to be drawn at the registration")
    return out


def released_by(rule: dict, today: dt.date | None = None) -> str | None:
    """The day the metadata says a release comes (its `date`, kept as `expected_on`) when that day has come, or None. Read from the
    metadata only: whether it is really out is for the unblinding's fetch to find."""
    on = str((rule or {}).get("expected_on") or "")
    return on if DATE.fullmatch(on) and on <= (today or dt.date.today()).isoformat() else None


def exists_yet(p: dict, today: dt.date | None = None) -> tuple:
    """(whether the held-out data exists already, a sentence for the person). Data that does not exist yet (a release not out, a later
    period that has not begun, forecasts scored later) cannot be in any model's training; data that exists already may be, however
    carefully this work kept it unopened. Read from the proposal and the date, never from data."""
    today = today or dt.date.today()
    rule = p.get("rule") or {}
    kind = p.get("kind")
    later = kind == "later-period" and str(rule.get("from") or "") > today.isoformat()
    due = released_by(rule, today)
    future = (kind == "next-release" and not p.get("members") and not due) or kind == "forecasts-scored-later" or later
    if future:
        return False, ("**Whether it exists yet.** It does not exist yet, so no model can have seen it in training: the test is out of "
                       "sample for this work and for what the model knows.")
    return True, ("**Whether it exists yet.** " + ("It may be out already" if kind == "next-release" else "It exists already")
                  + ". This work kept it unopened, but a model trained on public data may "
                  "have seen it, so the test is out of sample for this work and not for what the model knows. Where there is a choice, "
                  "data that does not exist yet (the next release, a later period, forecasts scored later) avoids this.")


def a_sentence(text) -> str:
    """Text the agent gave, ended with a full stop when it has none, so a sentence of the tool's after it does not run on (0.48.1)."""
    s = " ".join(str(text or "").split())
    return s if not s or s[-1] in ".!?" else s + "."


def in_words(p: dict, revealed: str | None = None, record: dict | None = None) -> list:
    """A proposal as a person reads it before approving the registration."""
    size = p.get("test_size") or {}
    def n(v):  # noqa: E306
        return "not given in the metadata" if v is None else str(v)
    rule = p.get("rule") or {}
    kind = str(p.get('kind_in_words', p.get('kind'))).removesuffix(" (wait for it)")  # 0.48.1: said once, by the release's date, below
    if p.get("kind") == "next-release":  # whether to wait, from the metadata's date only, so the heading and the size agree (0.48.1)
        kind += " (it may be out already)" if released_by(rule) else " (wait for it)"
    lines = [f"**What kind of held-out data.** {kind.capitalize()}.", "",
             f"**Exactly what.** {p.get('what')}", "",
             f"**Why it suits the question.** {p.get('why_it_suits')}", "",
             f"**What would make it unfair.** {a_sentence(p.get('what_would_make_it_unfair'))} The tool adds, for this kind: {p.get('caution')}", ""]
    if p.get("kind") == "next-release" and not p.get("members"):
        pr = rule.get("periods")
        due = released_by(rule)
        lines += [f"**How large a test it allows.** The release `{rule.get('release')}` "
                  + (f"may be out already (the metadata dates it {due}; this tool reads metadata only, and the unblinding's fetch finds it): "
                     if due else "is not out: ")
                  + (f"for the {pr['n']} {pr['cadence']} period(s) stated, {pr['from']} to {pr['until']}, {n(size.get('held_out_observations'))} "
                     f"observations ({pr['per_period']} a period, from {pr['per_period_from']})" if pr else
                     f"expected items {n(size.get('held_out_Items'))}, expected observations {n(size.get('held_out_observations'))}"
                     + (f", on {size['expected_on']}" if size.get("expected_on") else "")
                     + ". Give `--periods N` to have the size of N periods of its cadence counted")
                  + f". Working data: {n(size.get('working_items'))} items, {n(size.get('working_observations'))} observations."]
    else:
        lines += [f"**How large a test it allows.** Hold-out: {n(size.get('held_out_Items'))} items, {n(size.get('held_out_observations'))} observations. "
                  f"Working: {n(size.get('working_items'))} items, {n(size.get('working_observations'))} observations."
                  + (f" In neither (they cross the boundary, and nothing protects them): {', '.join(size['items_in_neither'])}." if size.get("items_in_neither") else "")]
    lines += [f"Counted here: {size.get('computed_here')}. Not computed here: {size.get('not_computed_here')}.", ""]
    lines += [exists_yet(p)[1], ""]
    aa = p.get("already_analysed") or {}
    if aa.get("checked_against"):
        lines += ["**Working data your own work already analysed.** The tool checked the held-out data against " + "; ".join(aa["checked_against"])
                  + ", by product, version, period and region: it overlaps none of it.", ""]
    if aa.get("notes"):
        lines += ["**For the scientist to judge.** " + " ".join(a_sentence(n[0].upper() + n[1:]) for n in aa["notes"]), ""]
    if p.get("kind") == "later-period":
        what = f"from {rule.get('from')}" + (f" to {rule.get('until')}" if rule.get("until") else " onward")
    elif p.get("kind") == "another-site":
        what = "the sites " + ", ".join(rule.get("sites") or []) + (("; the regions " + ", ".join(rule["regions"])) if rule.get("regions") else "")
    elif p.get("kind") == "next-release":
        what = f"the release `{rule.get('release')}`, after the cut-off {rule.get('cut_off') or 'NOT FIXED'}" + (
            "; the working data is bound at the start as it stands, by checksum, and the metadata gives "
            + ", ".join(f"{k} (sha256 {str(v)[:12]})" for k, v in (rule.get("files") or {}).items()) if rule.get("files") else
            "; the working data is bound at the start as it stands, by checksum")
    else:
        what = f"{rule.get('k')} of {rule.get('of')} ({'sites' if rule.get('draw_over') == 'site' else 'items'}), to be drawn at the registration"
    lines += [f"**The members.** {what}: " + (", ".join(map(str, p.get("members") or [])) or ("to be drawn at the registration" if p.get("kind") == "random"
                                                                                              else "none listed yet")) + ".", ""]
    stx = p.get("stac")
    if stx:
        q = stx.get("query") or {}
        bound = stx.get("items") or []
        lines += [f"**As a STAC query.** The held-out data is the collection `{stx.get('collection')}`"
                  + (f", {q['datetime']}" if q.get("datetime") else "") + (f", within the box {q['bbox']} (west, south, east, north)" if q.get("bbox") else "")
                  + f", described in {stx.get('catalog')}. "
                  + (f"{len(bound)} Item(s) are published and the registration binds each by ID and the checksum of its files: "
                     + ", ".join(f"{i['id']} ({', '.join(str(v.get('sha256') or 'NO CHECKSUM')[:12] for v in i['assets'].values()) or 'NO FILE'})" for i in bound[:6])
                     + (f", and {len(bound) - 6} more" if len(bound) > 6 else "") + "."
                     if bound else ("No Item of it is in the description: the registration binds the query itself, and the release is fetched at the unblinding"
                                    + ("." if released_by(p.get("rule") or {}) else " once the dates allow.")))
                  + f" The working data is {len(stx.get('working_items') or [])} Item(s), each bound by checksum: an analysis is given their files and no others."
                  + (f" ITEMS WITH NO CHECKSUM, which nothing can bind: {', '.join(stx['without_checksums'][:6])}." if stx.get("without_checksums") else "")
                  + (f" Fields of the description left unread: {', '.join(stx['dropped_unread'])}." if stx.get("dropped_unread") else ""), ""]
    prop = p.get("proposed") or {}
    meta = p.get("metadata") or {}
    lines += [f"**Who chose it, and from what.** Proposed by {prop.get('by')}" + (f" (model {prop.get('model')})" if prop.get("model") else "")
              + f" at {prop.get('at')}, from the STAC description {meta.get('file')} (sha256 {str(meta.get('sha256'))[:16]}, {meta.get('items')} items, "
              f"fields {', '.join(meta.get('fields') or [])}). No measured value was read: the tool reads only that description, and refuses one "
              "with any other field."]
    if p.get("kind") == "random":
        d = p.get("draw") or {}
        lines += ["", f"**Nobody can choose the members.** They are to be drawn at the registration: {rule.get('k')} of the {len(d.get('drawn_from') or [])} "
                  f"items this proposal names, at {rule.get('drawn_at') or DRAWN_AT}. {rule.get('method')}. No seed exists before the registration "
                  "request is merged, so nobody can draw again until the members suit them; the unblinding records the commit, the seed and the "
                  "members, and anybody can draw again from them (`uv run tools/held_out.py reveal --proposal <this proposal> "
                  "--merge-commit <the commit>`, or in local mode `--local-value <the value>`). A practice registration is typed, not merged: its draw comes from its own log entry, which whoever "
                  "typed it could have made again, so a practice study's draw could be chosen, and it says so."]
    if record is not None:
        lines += ["", f"**On the record.** " + ("This proposal is on the record beside the studies, byte for byte" if record.get("on_record")
                                                else "THIS PROPOSAL IS NOT ON THE RECORD beside the studies")
                  + f"; the record holds {record.get('for_this_subject')} proposal(s) for this subject"
                  + (f", and this is number {record['position']}" if record.get("position") else "") + "."]
    return lines


def cmd_show(a) -> None:
    p = load(a.proposal)
    rec = on_record(a.proposal, a.studies) if a.studies else None
    print("\n".join(in_words(p, record=rec)))


def cmd_reveal(a) -> None:
    p = load(a.proposal)
    if p["kind"] != "random":
        raise Refused("only a random hold-out is drawn: this proposal is " + p["kind_in_words"])
    found = problems(a.proposal)
    if found:
        raise Refused("; ".join(found))
    commit, value = getattr(a, "merge_commit", None), getattr(a, "local_value", None)
    if commit and value:
        raise Refused("give one of `--merge-commit` (GitHub) and `--local-value` (local mode): held-out data is drawn from one of them")
    if not commit and not value:
        raise Refused("the members are drawn at the registration: give `--merge-commit` (the commit GitHub created when the registration request was "
                      "merged, which the unblinding records), or in local mode `--local-value` (the random value the first local registration "
                      "made, which the unblinding records), to draw them as the unblinding did")
    got = (draw_at_the_registration(p, commit.strip().lower(), sha_file(Path(a.proposal))) if commit else
           draw_at_the_local_registration(p, value.strip().lower(), sha_file(Path(a.proposal))))
    print(json.dumps(got, indent=1))


def first_event(log: Path) -> tuple:
    """(the event that started the work the proposal serves, the first analysis or test after it), from a log file."""
    events = [json.loads(ln) for ln in Path(log).read_text().splitlines() if ln.strip()]
    start = next((e for e in events if e.get("kind") in ("exploration.started", "study.started")), None)
    first = next((e for e in events if e.get("kind") in ("analysis.run", "analysis.refused", "test.run", "dry-run.run")), None)
    return start, first


def cmd_check(a) -> None:
    found = problems(a.proposal, a.studies)
    p = load(a.proposal)
    said = []
    if a.log:
        start, first = first_event(Path(a.log))
        at = (p.get("proposed") or {}).get("at") or ""
        if start is None:
            found.append("the log given has no start event")
        else:
            if at > str(start.get("at")):
                found.append(f"the proposal was written at {at}, after the work it serves started ({start.get('at')}): it may have been "
                             "chosen after looking")
            fd = ((start.get("data") or {}).get("held_out") or {}).get("held_out_data")
            if start.get("kind") == "exploration.started" and (not fd or fd.get("sha256") != sha_file(Path(a.proposal))):
                found.append("the exploratory study did not hold this proposal out (`explore.py start --held-out-data`)")
            said.append(f"written at {at}; the work started at {start.get('at')}" + (f"; the first analysis or test at {first.get('at')}" if first else "; nothing looked at yet"))
    for q in found:
        print("held-out-data check:", q)
    print(f"held-out-data check: {'PASS' if not found else 'FAIL'} ({p['kind_in_words']}; " + ("; ".join(said) or "no log given") + ")")
    if found:
        raise Refused(f"{len(found)} problem(s) with the proposal: " + "; ".join(found))


# ---- self-test ---------------------------------------------------------------------
def selftest(*args, **kwargs) -> int:
    """The tool tests itself: tools/selftests/held_out.py, run from its source text in this tool's own globals."""
    return _selftests()["selftest"](*args, **kwargs)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("propose", allow_abbrev=False, help="write a proposal from a STAC description")
    p.add_argument("--metadata", required=True, help="the description of the data, as STAC: a Collection's or Catalog's JSON, NDJSON of "
                   "Items; no values")
    p.add_argument("--drop-properties", dest="drop_properties", default=None,
                   help="properties or asset fields to leave unread, by name, separated by commas (listed in the proposal); any other unknown one is refused")
    p.add_argument("--bbox", default=None, help="a later period or the next release: west,south,east,north; the held-out Items are those that meet it")
    p.add_argument("--kind", required=True, help=", ".join(KINDS))
    p.add_argument("--from", dest="from_", default=None, help="later-period, contrasting-conditions, forecasts-scored-later: the first date, YYYY-MM-DD")
    p.add_argument("--until", default=None, help="the last date of that period, if it ends (contrasting-conditions: it does)")
    p.add_argument("--records", default=None, help="another-record: the instruments or records, by the `series` or `release` their items carry, separated by commas")
    p.add_argument("--sites", default=None, help="another-site: the sites, separated by commas")
    p.add_argument("--regions", default=None, help="another-site: the regions, separated by commas")
    p.add_argument("--release", default=None, help="next-release: the release's name, as the metadata's `releases` declares it")
    p.add_argument("--periods", type=int, default=None, help="next-release: count the size of this many periods of the release's cadence")
    p.add_argument("--fraction", type=float, default=None, help="random: the share held out (default 0.2)")
    p.add_argument("--draw-over", dest="draw_over", default=None, help="random: site (the default when every item has one) or id")
    p.add_argument("--what", required=True, help="exactly what data is kept for the check, in words")
    p.add_argument("--why", required=True, help="why that data suits the question, in words")
    p.add_argument("--unfair", required=True, help="what would make it unfair as a check, in words")
    p.add_argument("--by", required=True, help="who proposes: agent:<id> (or human:<id>)")
    p.add_argument("--model", default=None, help="the model, when an agent proposes")
    p.add_argument("--out", required=True, help="where the proposal is written (a .yaml file; a random draw's seed goes beside it)")
    p.add_argument("--studies", default="studies", help="the folder of studies, where the record of proposals is kept (default: studies)")
    p.set_defaults(fn=cmd_propose)
    p = sub.add_parser("describe", allow_abbrev=False, help="describe data as STAC from its date column")
    p.add_argument("--csv", default=None, help="one long data file, one Item for each series and period; only its date, series and position columns are kept")
    p.add_argument("--files", nargs="+", default=None, help="data files (CSV or Parquet), one Item for each")
    p.add_argument("--stac", required=True, help="write a STAC Collection and its Items into this new folder")
    p.add_argument("--lat-column", dest="lat_column", default=None, help="a column of latitudes, for each Item's place")
    p.add_argument("--lon-column", dest="lon_column", default=None, help="a column of longitudes, for each Item's place")
    p.add_argument("--place", default=None, help="for data with no position: global (the whole globe) or none (no geometry)")
    p.add_argument("--collection", default=None, help="the Collection's identifier (default: from the subject)")
    p.add_argument("--license", default=None, help="the Collection's license, an SPDX identifier or other (default: other)")
    p.add_argument("--ndjson", action="store_true", help="write the Items as one NDJSON file (the default above 1000 Items)")
    p.add_argument("--date-column", dest="date_column", required=True, help="the column of dates: YYYY, YYYY-MM or YYYY-MM-DD")
    p.add_argument("--series-column", dest="series_column", default=None, help="a column that names the series a row belongs to")
    p.add_argument("--period", default="year", help="--csv: year (the default) or month, one Item for each series and period")
    p.add_argument("--subject", required=True, help="key=value,key=value: what the data is about")
    p.add_argument("--what", required=True, help="what the file holds, in words")
    p.add_argument("--release", default=None, help="the name of the update the data grows by, declared under `sf:releases`")
    p.add_argument("--cadence", default=None, help="the release's cadence: " + ", ".join(CADENCES))
    p.set_defaults(fn=cmd_describe)
    p = sub.add_parser("show", allow_abbrev=False, help="a proposal in plain words")
    p.add_argument("--proposal", required=True)
    p.add_argument("--studies", default=None, help="say where the proposal stands on the record kept there")
    p.set_defaults(fn=cmd_show)
    p = sub.add_parser("reveal", allow_abbrev=False, help="draw a random hold-out from the registration's merge commit, as the unblinding drew it")
    p.add_argument("--proposal", required=True)
    p.add_argument("--merge-commit", dest="merge_commit", default=None, help="the commit GitHub created when the registration request was merged")
    p.add_argument("--local-value", dest="local_value", default=None, help="in local mode: the random value the first local registration made, "
                                                                           "which the unblinding records")
    p.set_defaults(fn=cmd_reveal)
    p = sub.add_parser("check", allow_abbrev=False, help="what a reviewer asks of a proposal")
    p.add_argument("--proposal", required=True)
    p.add_argument("--studies", default="studies", help="the folder of studies where the record is (default: studies)")
    p.add_argument("--log", default=None, help="the exploratory study log or study log of the work it serves")
    p.set_defaults(fn=cmd_check)
    sub.add_parser("selftest", allow_abbrev=False, help="the tool tests itself")
    return ap


def main() -> int:
    a = build_parser().parse_args()
    try:
        why = common.inside_an_analysis(_sandbox(), "; a script the tools run does not call them")
        if why:
            raise Refused(why)
        if a.cmd == "selftest":
            return selftest()
        a.fn(a)
    except Refused as r:
        print(f"REFUSED: {r}", file=sys.stderr)
        return 2
    except Exception as r:  # noqa: BLE001  a refusal of tools/stac.py, raised in its own name
        if type(r).__name__ != "Refused":
            raise
        print(f"REFUSED: {r}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
