# Part of tools/sf.py: the held-out block and every change to it; a release, its cut-off and the data as it stood. Not a tool and not a module of its own: sf.py runs this file from its source
# text in its own globals at the place it stood (`_part("release")`), so every name here is the tool's and the tool's are its.

# ---- the held-out block, and every change to it ---------------------------------
def held_out_block(plan: dict) -> dict:
    """What a plan holds out, as one block with a checksum: the window, the subject, the withheld values, where the
    data lands, and the same for each test on held-out data. This is what the per-call check and the reviewers go
    by, so a change to it is an event of its own (`held-out-change`) and is shown at the lock."""
    held = (plan.get("data") or {}).get("held_out") or {}
    block = {"window": held.get("window"), "pair": held.get("pair"), "path": held.get("path"),
             "withheld_values": held.get("withheld_values"),
             "tests": {t: {k: spec[k] for k in ("data", "window", "pair") if isinstance(spec, dict) and spec.get(k) is not None}
                       for t, spec in sorted((plan.get("tests") or {}).items()) if t in HELD_OUT_TESTS}}
    if held.get("fresh_data") is not None:  # only when the plan names one, so a plan without a proposal keeps its checksum
        block["fresh_data"] = held.get("fresh_data")
    text = json.dumps(block, sort_keys=True, default=str)
    return {"block": json.loads(text), "sha": sha_text(text)}


def fresh_data_of(study: Study, plan: dict) -> dict | None:
    """The proposal of the fresh data the plan names, checked: it is on the record beside the studies byte for byte,
    its words are written, a random set aside draws again from its seed, and a later period agrees with the plan's
    window. None when the plan names no proposal. A proposal that does not check out is a refusal."""
    rel = ((plan.get("data") or {}).get("held_out") or {}).get("fresh_data")
    if rel is None:
        return None
    tool, f = fresh_tool(), study.path(rel)
    try:
        prop = tool.load(f)
        problems = tool.problems(f, study.d.parent)
    except tool.Refused as r:
        raise Refused(f"the fresh-data proposal the plan names ({rel}) cannot be read: {r}")
    rule, window = prop.get("rule") or {}, window_of(((plan.get("data") or {}).get("held_out") or {}).get("window"))
    if prop["kind"] == "later-period" and window is not None and (window["start"] < str(rule.get("from"))
                                                                  or (rule.get("until") and window["end"] > str(rule["until"]))):
        problems.append(f"the plan holds out {window['start']} to {window['end']}, which is not inside the later period the proposal "
                        f"names ({rule.get('from')} to {rule.get('until') or 'onward'})")
    if problems:
        raise Refused(f"the fresh-data proposal the plan names ({rel}) does not check out: " + "; ".join(problems)
                      + ". A changed choice is a new proposal (`tools/fresh_data.py propose`) and a recorded change to what is held out")
    return {"file": rel, "sha256": sha_file(f), "kind": prop["kind"], "proposal": prop, "revealed_seed": None,
            "seed_sha256": None, "record": tool.on_record(f, study.d.parent), "to_be_drawn_at_the_lock": prop["kind"] == "random"}


def openings_tool():
    """tools/openings.py: the shared registry of openings. It loads this tool by the name `sf`, so it is given this one."""
    if "openings" not in sys.modules:
        sys.modules.setdefault("sf", sys.modules[__name__])
    return neighbour("openings")


def registry_named(a, proposal: dict | None) -> tuple:
    """(the registry of openings to ask, where it was named): `--registry`, or else the one the definition names
    (`home.registry`), which is asked whenever it is named and the fresh data was described as STAC; (None, why) otherwise."""
    if getattr(a, "registry", None):
        return a.registry, "given with --registry"
    named = openings_tool().registry_of_definition(Path(getattr(a, "factory", None) or FACTORY))
    if not named:
        return None, "No registry of openings was named (`--registry`, or `home.registry` in the definition)"
    if not (proposal or {}).get("stac"):
        return None, (f"The definition names a registry of openings ({named}), which matches data described as STAC; this plan's fresh "
                      "data was not, so it was not asked")
    return named, "the registry the definition names"


def ask_registry(registry, proposal: dict | None, lock_at: str | None, study_id: str) -> dict:
    """The registry of openings, asked about a plan's fresh data (tools/openings.py `check`); a refusal there is one here."""
    if not proposal or not proposal.get("stac"):
        raise Refused("`--registry` checks fresh data proposed from a STAC description, and this plan's proposal is not one")
    try:
        return openings_tool().check(registry, proposal, lock_at, study_id)
    except Exception as e:  # noqa: BLE001  the registry tool's refusal, raised in its own name
        if type(e).__name__ != "Refused":
            raise
        raise Refused(str(e))


def explore_tool():
    """tools/explore.py, for the fence's own reading of dates. Loading it loads its own copy of this tool under the name
    `sf`; whatever stood under that name before is put back."""
    if "explore" not in sys.modules:
        kept = sys.modules.get("sf")
        try:
            neighbour("explore")
        finally:
            if kept is not None:
                sys.modules["sf"] = kept
    return sys.modules["explore"]


# ---- a release: its cut-off and the data as it stood, carried from the start to the opening ---------------------
# A release that arrives as new rows of the same file carries no mark of its own. So what binds it is the cut-off and the
# checksum of the working data as it stood, and both come from where a tool fixed them: the exploration's start, or a
# proposal of the next release that tools/fresh_data.py wrote from metadata. An agent never types them here.

def _today() -> dt.date:
    """Today in UTC (A4-13): the caller's time zone does not decide whether a period has ended."""
    return dt.date.fromisoformat(TODAY) if TODAY else dt.datetime.now(dt.timezone.utc).date()


TODAY = None  # set only by the self-test, to say what day it is


def release_at_start(study: Study, a, src: Path | None) -> dict | None:
    """The release a study starts with: from the exploration's start when the request is its hand-over, or from a
    next-release proposal (`--fresh-data`) with the working data named (`--working-data`). None when neither names one."""
    fresh = getattr(a, "fresh_data", None)
    given = list(getattr(a, "working_data", None) or [])
    xdir = src.parent.parent if src is not None and (src.parent / "hand-over.json").is_file() else None
    xlog = xdir / "exploration-log.jsonl" if xdir is not None else None
    if xlog is not None and xlog.is_file():
        x = Study(xdir)
        x.log = xlog
        if x.chain_problems():
            raise Refused(f"the exploration log the hand-over comes from ({xlog}) is broken: " + "; ".join(x.chain_problems()))
        start = next((e for e in x.events() if e["kind"] == "exploration.started"), None)
        sa = (start or {}).get("data", {}).get("set_aside") or {}
        if not sa.get("cut_off"):
            if fresh or given:
                raise Refused("`--fresh-data` and `--working-data` name a release for a study that is not handed one; this study comes "
                              "from an exploration that set no release aside, and its plan names its fresh data")
            return None
        if fresh or given:
            raise Refused(f"the exploration set aside the release after {sa['cut_off']}, and its start bound the working data by checksum: "
                          "the study takes both from there. `--fresh-data` and `--working-data` are not given with a hand-over")
        working = []
        for b in sa.get("bound") or []:
            f = Path(os.path.normpath(xdir / b["path"]))
            if sha_file(f) != b["sha256"]:
                raise Refused(f"{f.name} has changed since the exploration started (its sha256 is not the one the start bound): the "
                              f"release after {sa['cut_off']} may have arrived in it. Put back the file as it stood; nothing was started")
            working.append({"file": os.path.relpath(f, study.d), "sha256": b["sha256"]})
        prop, fd = {}, sa.get("fresh_data") or {}
        if fd:
            if sha_file(Path(fd["file"])) != fd.get("sha256"):
                raise Refused(f"the proposal of the fresh data the exploration set aside ({fd['file']}) is missing or changed since its start")
            prop = fresh_tool().load(Path(fd["file"]))
        rule = prop.get("rule") or {}
        return {"name": (sa.get("releases") or [rule.get("release")])[0], "cut_off": sa["cut_off"],
                "cadence": rule.get("cadence") or (rule.get("periods") or {}).get("cadence"), "expected_on": rule.get("expected_on"),
                "from": f"the start of the exploration {start['data'].get('id')} ({start['seq']}:{start['hash']})", "exploration": True,
                "working": working, "proposal": {"sha256": fd["sha256"]} if fd else None,
                **({"stac": stac_of_release(prop, Path(fd["file"]))} if prop.get("stac") else {})}
    if not fresh:
        if given:
            raise Refused("`--working-data` goes with `--fresh-data`, the proposal of the next release whose cut-off it is bound against")
        return None
    f = Path(os.path.abspath(fresh))
    tool = fresh_tool()
    try:
        prop = tool.load(f)
        problems = tool.problems(f, study.d.parent)
    except tool.Refused as r:
        raise Refused(f"the proposal {fresh} cannot be read: {r}")
    if prop["kind"] != "next-release":
        raise Refused(f"`--fresh-data` at the start names a proposal of the next release, and {fresh} proposes {prop['kind_in_words']}: "
                      "any other kind is named in the plan (`data.held_out.fresh_data`)")
    if problems:
        raise Refused(f"the proposal {fresh} does not check out: " + "; ".join(problems))
    rule = prop["rule"]
    if not given:
        raise Refused(f"the release after {rule['cut_off']} binds the working data as it stands: name it with `--working-data FILE`, "
                      "and it is bound by checksum now")
    named, working, keys = dict(rule.get("files") or {}), [], {k.casefold() for k in explore_tool().TIME_KEYS}
    for g in given:
        p = Path(os.path.abspath(g))
        if not p.is_file():
            raise Refused(f"`--working-data {g}` is not a file: name each file of the working data")
        later = explore_tool().past_cut_off_in_file(p, rule["cut_off"], keys)
        if later:
            raise Refused(f"{p.name} already holds dates past the cut-off of the release ({rule['cut_off']}): {', '.join(later[:3])}. "
                          "Nothing was started")
        if p.name in named and named[p.name] != sha_file(p):
            raise Refused(f"{p.name} is not the file the metadata describes (its sha256 differs): the release binds the data as the "
                          "metadata saw it. Nothing was started")
        working.append({"file": os.path.relpath(p, study.d), "sha256": sha_file(p)})
    if named and not any(Path(w["file"]).name in named for w in working):
        raise Refused(f"the metadata the proposal was made from names {', '.join(sorted(named))}, and none is among the working data "
                      "named here. Nothing was started")
    return {"name": rule["release"], "cut_off": rule["cut_off"], "cadence": rule.get("cadence") or (rule.get("periods") or {}).get("cadence"),
            "expected_on": rule.get("expected_on"), "from": f"the proposal {f.name}, written by tools/fresh_data.py from metadata",
            "exploration": False, "working": working, "proposal": {"sha256": sha_file(f)},
            **({"stac": stac_of_release(prop, f)} if prop.get("stac") else {})}


def stac_of_release(prop: dict, proposal_file: Path) -> dict:
    """What a release proposed from a STAC description carries into the study: the query that is the fresh data, and the
    catalog to ask whether its Items are published (a path from the proposal's folder, or a STAC API's address)."""
    return {"collection": prop["stac"].get("collection"), "query": prop["stac"].get("query"),
            "catalog": fresh_tool().catalog_of(prop, proposal_file)}


def ask_the_catalog(rel: dict) -> dict:
    """The Items the release's catalog lists for its query, asked now: {"items", "first", "last", "asked", "how"}, or
    {"problem"} when it cannot be asked. A static catalog is a path; a STAC API is an address (tools/stac.py)."""
    stx = rel.get("stac") or {}
    st = explore_tool().stac_tool()
    try:
        got = st.search(str(stx.get("catalog")), stx.get("query") or {})
    except Exception as e:  # noqa: BLE001  tools/stac.py's refusal, or a catalog that cannot be read
        return {"problem": str(e)}
    return {**st.coverage(got["items"]), "asked": got["asked"], "how": got["how"]}


def bound_items_problems(study: Study, plan: dict) -> list:
    """At the opening, the fresh data's catalog asked again for the Items the lock bound: each must still be listed, with the
    same files by checksum (A5-10). An Item ID republished with another file after the lock, or gone, refuses the opening,
    unused; so does a catalog that cannot be asked. Empty when the lock bound no Items (a query alone, or no STAC)."""
    fresh = fresh_data_of(study, plan)
    prop = (fresh or {}).get("proposal") or {}
    stx = prop.get("stac") or {}
    if not stx.get("items"):
        return []
    st = explore_tool().stac_tool()
    where = fresh_tool().catalog_of(prop, study.path(((plan.get("data") or {}).get("held_out") or {})["fresh_data"]))
    try:
        got = st.search(str(where), stx.get("query") or {})
    except Exception as e:  # noqa: BLE001  tools/stac.py's refusal, or a catalog that cannot be read
        return [f"the catalog of the fresh data ({where}) could not be asked whether the Items the lock bound are still the same ({e})"]
    listed = {str(it.get("id")): {k: v.get("sha256") for k, v in st.assets_of(it).items()} for it in got["items"]}
    out = []
    for i in stx["items"]:
        bound = {k: v.get("sha256") for k, v in (i.get("assets") or {}).items() if v.get("sha256")}
        if i["id"] not in listed:
            out.append(f"the Item {i['id']}, which the lock bound, is not listed by the catalog now ({got['how']})")
        elif any(listed[i["id"]].get(k) != s for k, s in bound.items()):
            out.append(f"the Item {i['id']} is listed now with other files than the lock bound by checksum ({got['how']}): it was "
                       "republished after the lock")
    return out


def release_fences(study: Study, plan: dict | None, ev: list) -> list:
    """Every release set aside that binds this study's data: its own (from its start), and any an exploration of the workspace
    set aside of the same subject or of a file this study binds, from the record beside the studies. Each as {"cut_off", "by"}."""
    out = []
    rel = release_of(ev)
    if rel:
        out.append({"cut_off": rel["cut_off"], "by": "this study's own start"})
    files = set()
    if plan:
        for k in study.code_hashes(plan):
            if k != "(the study tool)":
                with contextlib.suppress(Refused, OSError, ValueError):
                    files.add(str(study.word(k, plan).resolve()))
    key = None
    with contextlib.suppress(KeyError, TypeError, AttributeError):
        key = subject_key(plan, plan["tests"]["held-out"]) if plan else None
    for ln in record_lines(study):
        c = (ln.get("set_aside") or {}).get("cut_off") if ln.get("kind") == "set-aside" else None
        if c and (set(ln.get("working_files") or []) & files or (key is not None and ln.get("subject") == key)):
            out.append({"cut_off": c, "by": f"the exploration {ln.get('exploration')}"})
    return out


def release_step_problems(study: Study, plan: dict, ev: list) -> list:
    """Why the study's own steps may not run under a release set aside (A4-10): the working data changed since the start, or a
    file the plan binds (other than a Python script) holds a date past a cut-off, or rows the tool cannot date. A step is given
    no file past the cut-off, as a look is not."""
    fences = release_fences(study, plan, ev)
    if not fences:
        return []
    out = []
    rel = release_of(ev)
    if rel:
        out += ["the working data has changed since the study started: " + "; ".join(working_changed(study, rel["working"]))] if working_changed(study, rel["working"]) else []
    ex = explore_tool()
    for k in sorted(study.code_hashes(plan)):
        if k == "(the study tool)":
            continue
        f = study.word(k, plan)
        if not f.is_file() or f.suffix.lower() == ".py":
            continue
        for fence_ in fences:
            later, undated = ex.release_problems_in_file(f, fence_["cut_off"])
            if later or undated:
                out.append(f"`{k}` holds " + (f"dates past the cut-off {fence_['cut_off']} of the release set aside by {fence_['by']} ({', '.join(later[:3])})"
                                             if later else f"{len(undated)} row(s) whose date the tool cannot read, under the release set aside by {fence_['by']}"))
    return out


def release_of(ev: list) -> dict | None:
    start = next((e for e in ev if e["kind"] == "study.started"), None)
    return (start or {}).get("data", {}).get("release")


def release_in_words(rel: dict) -> str:
    seen = "the data seen while exploring was" if rel.get("exploration") else "the working data the study was started with was"
    return (f"fresh data is the release after {rel['cut_off']}; {seen} "
            + ", ".join(f"{Path(w['file']).name} with checksum {w['sha256']}" for w in rel["working"]))


def working_changed(study: Study, working: list) -> list:
    return [f"{Path(w['file']).name} (sha256 {str(sha_file(study.d / w['file']))[:16]}, bound as {w['sha256'][:16]})"
            for w in working if sha_file(study.d / w["file"]) != w["sha256"]]


def release_lock_problems(study: Study, plan: dict, rel: dict | None) -> list:
    """Why a lock cannot bind this release: the working data changed since the start, the plan holds out what is not
    after the cut-off, or the plan names a release the study did not start with."""
    held = (plan.get("data") or {}).get("held_out") or {}
    named = held.get("fresh_data")
    prop = fresh_tool().load(study.path(named)) if named is not None and study.path(named).is_file() else None
    if rel is None:
        if prop and prop.get("kind") == "next-release":
            return [f"the plan names a proposal of the next release, after {(prop.get('rule') or {}).get('cut_off')}, and the study did not "
                    "bind the release at its start: start the study with `--fresh-data` and `--working-data` (or from the exploration's "
                    "hand-over), so the cut-off and the working data are bound before any test"]
        return []
    out = []
    changed = working_changed(study, rel["working"])
    if changed:
        out.append("the working data has changed since the study started: " + "; ".join(changed) + f". The release after {rel['cut_off']} "
                   "may have arrived in it; put back the file as it stood")
    if prop is not None and rel.get("proposal") and sha_file(study.path(named)) != rel["proposal"]["sha256"]:
        out.append("the plan names a proposal of the fresh data that is not the one the study started with")
    if prop is not None and prop.get("kind") == "next-release" and (prop.get("rule") or {}).get("cut_off") != rel["cut_off"]:
        out.append(f"the plan's proposal fixes the cut-off {(prop.get('rule') or {}).get('cut_off')}, and the study started with {rel['cut_off']}")
    w = window_of(((plan.get("tests") or {}).get("held-out") or {}).get("window") or held.get("window"))
    if w is None or w["start"] <= rel["cut_off"]:
        out.append(f"the fresh data is the release after {rel['cut_off']}, and the plan holds out "
                   + (f"from {w['start']}, which is not after it" if w else "no window of two dates")
                   + ": the held-out window starts on a day after the cut-off")
    return out


def periods_needed(rel: dict, window: dict) -> tuple:
    """(how many periods of the release's cadence the plan's window needs, the first day, the last day the last one ends),
    or (None, first day, the window's end) when the release declares no cadence."""
    first = dt.date.fromisoformat(rel["cut_off"]) + dt.timedelta(days=1)
    end = dt.date.fromisoformat(window["end"])
    if not rel.get("cadence"):
        return None, first, end
    n = 1
    while fresh_tool().add_period(first, rel["cadence"], n) - dt.timedelta(days=1) < end:
        n += 1
    return n, first, fresh_tool().add_period(first, rel["cadence"], n) - dt.timedelta(days=1)


def release_waiting(rel: dict, window: dict) -> str | None:
    """The study says it is waiting when the release cannot be out yet: the last period the plan needs has not ended, or
    the metadata expects the release later. Decided from dates alone, before anything is fetched."""
    n, first, last = periods_needed(rel, window)
    today = _today()
    due = dt.date.fromisoformat(rel["expected_on"]) if rel.get("expected_on") else None
    if today > last and not (due and today < due):
        if not rel.get("stac"):
            return None
        said = ask_the_catalog(rel)  # the dates say it can be out: the catalog says whether it is
        if said.get("problem"):
            return (f"waiting: the fresh data is the release after {rel['cut_off']}, and its catalog ({rel['stac'].get('catalog')}) could "
                    f"not be asked ({said['problem']}): nothing is known to be published. Nothing was opened and the opening is not used up")
        if said["items"] and said["last"] and said["last"] >= window["end"]:
            return None
        return (f"waiting: the fresh data is the release after {rel['cut_off']}, and its catalog ({rel['stac'].get('catalog')}, {said['how']}) "
                + (f"lists {said['items']} Item(s) of the collection `{rel['stac'].get('collection')}` after it, reaching to {said['last']}"
                   if said["items"] else f"lists no Item of the collection `{rel['stac'].get('collection')}` after it")
                + f"; the plan needs data to {window['end']}. Nothing was opened and the opening is not used up; open it once the release is out")
    need = (f"the plan needs {n} {rel['cadence']} period(s), {first} to {last}" if n else
            f"the plan needs data from {first} to {last} (the release declares no cadence, so its periods are not counted)")
    return (f"waiting: the fresh data is the release after {rel['cut_off']}, and it is not published yet. {need[0].upper() + need[1:]}"
            + (f", and the last of them has not ended (today is {today})" if today <= last else "")
            + (f"; the metadata expects the release on {due}" if due and today < due else "")
            + ". Nothing was opened and the opening is not used up; open it once the release is out")


def release_dates(f: Path, rel: dict, window: dict) -> dict:
    """What a fetched release holds, read the way the fence reads it, row by row where it is tabular: its first and last
    dates, its checksum, and why it is not the release the plan needs (a row dated on or before the cut-off, a row whose date
    cannot be read, no date at all, or short of the window). A timestamp is taken at whichever of its own day and its day in
    UTC counts against it."""
    ex = explore_tool()
    rep = ex.dated_rows(f)
    if rep is not None:
        span = {f"row {i}": (a, b) for i, a, b in rep["dated"]}
        unreadable = rep["undated"]
    else:
        found = ex.past_cut_off_text(f, "")
        span, unreadable = {}, []
        for d in found:
            if len(d) == 7:
                span[d] = ex._month(int(d[:4]), int(d[5:]))
            else:
                span[d] = (dt.date.fromisoformat(d), dt.date.fromisoformat(d))
    cut = dt.date.fromisoformat(rel["cut_off"])
    early = sorted({ex.span_words(a, b) for a, b in span.values() if a <= cut})
    firsts = [a for a, _b in span.values()]
    lasts = [b for _a, b in span.values()]
    first_span = min(span.values(), key=lambda s: s[0]) if span else None
    last_span = max(span.values(), key=lambda s: s[1]) if span else None
    out = {"release": rel["name"], "cut_off": rel["cut_off"], "sha256": sha_file(f), "dates_read": len(span),
           "rows_read_by_row": rep is not None, "first": ex.span_words(*first_span) if first_span else None,
           "last": ex.span_words(*last_span) if last_span else None}
    problems = []
    if not span:
        problems.append("the tool reads no date in it, so it cannot say the data is the release after the cut-off")
    if unreadable:
        problems.append(f"{len(unreadable)} row(s) carry no date the tool can read (row {', '.join(map(str, unreadable[:3]))}): a row it cannot "
                        "date may be a row from before the cut-off")
    if early:
        problems.append(f"it holds dates on or before the cut-off {rel['cut_off']}: " + ", ".join(early[:6])
                        + (f", and {len(early) - 6} more" if len(early) > 6 else "") + ". The fetch keeps only the release's own rows")
    if lasts and max(lasts).isoformat() < window["end"]:
        problems.append(f"it reaches only to {out['last']}, and the plan needs data to {window['end']}: the release is not out in full")
    if problems:
        out["refused"] = problems
    return out


def held_out_in_words(block: dict) -> list:
    """What a plan holds out, in plain words, for the people who lock it."""
    w, pair = block.get("window") or {}, block.get("pair")
    subject = ", ".join(f"{k} {v}" for k, v in pair.items()) if isinstance(pair, dict) else str(pair)
    out = [f"- The subject: {subject}.",
           f"- The period: {w.get('start')} to {w.get('end')}." if w else "- The period: none named.",
           "- What nobody reads before the opening: " + (", ".join(map(str, block.get("withheld_values") or [])) or "nothing named") + ".",
           f"- Where the tool puts it at the opening: `{block.get('path')}`."]
    for t, spec in sorted((block.get("tests") or {}).items()):
        if spec:
            out.append(f"- For the test {t}: " + "; ".join(f"{k} {json.dumps(v, sort_keys=True) if isinstance(v, dict) else v}" for k, v in sorted(spec.items())) + ".")
    return out


def held_out_paths(study: Study, block: dict) -> list:
    rels = [block.get("path")] + [t.get("data") for t in (block.get("tests") or {}).values()]
    return sorted({str((study.d / r).resolve()) for r in rels if isinstance(r, str) and r})


def held_out_record(study: Study) -> Path:
    """Beside the studies, like the record of what has been opened: every held-out block a study has declared,
    from the first time a tool saw it. A path once declared stays on it, whatever the plan says later."""
    return study.d.parent / "held-out.jsonl"


def held_out_lines(study: Study) -> list:
    out, f = [], held_out_record(study)
    if f.is_file():
        for ln in f.read_text().splitlines():
            with contextlib.suppress(ValueError):
                e = json.loads(ln)
                if isinstance(e, dict) and e.get("dir") == study.d.name:
                    out.append(e)
    return out


def _record_held_out(study: Study, block: dict, why: str) -> None:
    line = {"dir": study.d.name, "sha": block["sha"], "block": block["block"], "paths": held_out_paths(study, block["block"]),
            "at": now(), "why": why}
    with held_out_record(study).open("a") as f:
        f.write(json.dumps(line, sort_keys=True) + "\n")


def note_held_out(study: Study, plan: dict, ev: list) -> None:
    """Record the plan's held-out block the first time a tool sees it in a started study, and from then on refuse to
    go on while the block differs from the one on record and no `held-out.changed` event accounts for it."""
    if not study.log.exists():
        return  # a template, or a folder nothing was started in: nothing is recorded beside it
    now_, lines = held_out_block(plan), held_out_lines(study)
    if not lines:
        _record_held_out(study, now_, "first seen")
    elif lines[-1]["sha"] != now_["sha"]:
        if any(e["kind"] == "held-out.changed" and e["data"]["to_sha"] == now_["sha"] and e["data"]["from_sha"] == lines[-1]["sha"] for e in ev):
            _record_held_out(study, now_, "changed, on the record")
        else:
            was, is_ = lines[-1]["block"], now_["block"]
            what = [f"{k}: was {json.dumps(was.get(k))}, is {json.dumps(is_.get(k))}" for k in sorted(set(was) | set(is_)) if was.get(k) != is_.get(k)]
            raise Refused("the plan's held-out block is not the one on record for this study (" + "; ".join(what)[:500] + "). What is "
                          "held out is not changed by editing the plan alone: the coordinating step records the change, with its "
                          "reason, by `sf.py held-out-change --study ... --by ... --reason ...`, and the lock shows every such "
                          "change. Nothing was run")


def held_out_history(study: Study, ev: list, plan: dict | None = None) -> list:
    """Every state of the held-out block this study's log knows, in order, in plain words: the first one a test or a
    rehearsal ran under, each recorded change with who recorded it and why, and any change the log shows without a
    record of it (a test that ran under another block than the one before it)."""
    out, last = [], None
    for e in ev:
        d = e["data"]
        if e["kind"] == "held-out.changed":
            out.append({"at_event": e["seq"], "what": "changed, on the record", "by": e["actor"], "reason": d.get("reason"),
                        "from": d.get("from"), "to": d.get("to"), "sha": d["to_sha"]})
            last = d["to_sha"]
        elif e["kind"] in ("test.run", "rehearsal.run", "lock.requested") and d.get("held_out_sha"):
            if last is None:
                out.append({"at_event": e["seq"], "what": "first recorded in the log", "by": e["actor"], "sha": d["held_out_sha"]})
            elif d["held_out_sha"] != last:
                out.append({"at_event": e["seq"], "what": "CHANGED WITH NO RECORD OF THE CHANGE", "by": e["actor"], "sha": d["held_out_sha"]})
            last = d["held_out_sha"]
    if plan is not None:
        now_ = held_out_block(plan)
        if last is not None and now_["sha"] != last:
            out.append({"at_event": None, "what": "CHANGED WITH NO RECORD OF THE CHANGE (the plan on disk)", "by": None, "sha": now_["sha"]})
    return out


def cmd_held_out_change(study: Study, a) -> None:
    """The coordinating step records that what is held out has changed, and why. The plan on disk already carries
    the new block (a person edits the plan; the per-call check refuses the analysis role that edit)."""
    plan = checked_plan(study)
    ev = study.events()
    if a.by.casefold() in ran_tests(ev):
        raise Refused(f"{a.by} ran this study's tests or rehearsals; a change to what is held out is recorded by the coordinating "
                      "step or a person, not by whoever builds the method")
    if not str(a.reason or "").strip():
        raise Refused("`--reason` says why what is held out changed; the lock shows it")
    if any(e["kind"] == "opening.started" for e in ev):
        raise Refused("held-out data has been opened in this study; what is held out is not changed afterwards")
    now_, lines = held_out_block(plan), held_out_lines(study)
    if not lines:
        _record_held_out(study, now_, "first seen")
        print("the held-out block is now on record for this study; nothing had been recorded before, so nothing changed")
        return
    if lines[-1]["sha"] == now_["sha"]:
        raise Refused("the plan's held-out block is the one on record: nothing changed")
    study.append(a.by, "held-out.changed", {"from_sha": lines[-1]["sha"], "to_sha": now_["sha"], "from": lines[-1]["block"],
                                            "to": now_["block"], "reason": a.reason})
    _record_held_out(study, now_, "changed, on the record")
    print(f"held-out block changed, on the record (was sha256 {lines[-1]['sha'][:12]}, is {now_['sha'][:12]}); the lock will show it. "
          "Tests and rehearsals that passed under the old block still stand in the log; the lock needs them on the plan as it is now")
