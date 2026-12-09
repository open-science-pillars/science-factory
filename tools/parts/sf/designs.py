# Part of tools/sf.py: study designs as data (factory version 0.61.0). Not a tool and not a module of its own: sf.py runs this file from
# its source text in its own globals at the place it stood (`_part("designs")`), so every name here is the tool's.
#
# A plan may name its design (`design: <name>`) and state the design's parts (`design_parts`). A design is data (tools/common.py holds
# its form): a file of the factory's designs/ folder, or an item of the settings key `designs` in the group's layer or the study's.
# Where it is read: the plan check (its parts: refused when a refused part is missing, flagged when a flagged one is), `check-plan`'s
# notes, `test simulation-study` (the cases it expects, by the names the output record gives in `computed_over`), the request to register
# (a section of its own, and a refusal when a refused case is missing), the registration (which freezes the design with the plan), the
# result page (the verdict in the design's words) and the fact sheet (the design's words). A plan that names no design is as before. A
# factory design that needs code beyond its parts' presence and form has a part of its own (tools/parts/sf/validation.py), whose functions
# the plan check, the request and the page call by name.

DESIGN_PLAN_KEYS = ("design", "design_parts")
DESIGN_FROM_WORDS = {"factory": "the factory", "group": "your group", "study": "the study"}


def design_sha(body) -> str:
    return hashlib.sha256(json.dumps(body, sort_keys=True, default=str).encode()).hexdigest()


def designs_known(study=None, factory=None) -> tuple:
    """({name: {name, from, file, body}}, problems): the factory's designs (its designs/ folder) and those the committed layers of the
    settings list (`designs`), each with where it comes from. A layer's design that takes a factory design's name is a problem, not an
    override; so is a file that does not parse."""
    fac = Path(getattr(study, "factory", None) or factory or FACTORY)
    out, problems = {}, []
    for f in sorted((fac / common.DESIGNS_FOLDER).glob("*.yaml")) if (fac / common.DESIGNS_FOLDER).is_dir() else []:
        try:
            body = yaml.safe_load(f.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, yaml.YAMLError) as e:
            problems.append(f"the factory's design {f.name} cannot be read ({' '.join(str(e).split())[:120]})")
            continue
        out[f.stem] = {"name": f.stem, "from": "factory", "file": f"factory/{common.DESIGNS_FOLDER}/{f.name}", "body": body}
    try:
        resolved = settings_resolved(fac, study, live=True)
    except Refused as r:
        return out, problems + [str(r)]
    problems += [q for q in resolved["problems"] if f"`{common.DESIGNS_KEY}`" in q]
    for it in (resolved["keys"].get(common.DESIGNS_KEY) or {}).get("items") or []:
        d = it["item"]
        name = d.get("name") if isinstance(d, dict) else None
        if not isinstance(name, str):
            continue
        if name in out and out[name]["from"] == "factory":
            problems.append(f"the {it['layer']} layer ({it['file']}) gives a design named `{name}`, which is the factory's own: give yours "
                            "another name (a design of the factory is changed only in the factory)")
            continue
        out[name] = {"name": name, "from": it["layer"], "file": layer_file_words(it["file"], fac),
                     "body": {k: v for k, v in d.items() if k != "name"}}
    return out, problems


def layer_file_words(file, fac: Path) -> str:
    """A layer's file by its name in the study repository (group-settings.yaml, hub.yaml, factory/settings.yaml), never a path of this
    machine, which would go into a public record (the review of 0.61.0, L4)."""
    p = Path(str(file))
    return f"factory/{p.name}" if p.parent.name == "factory" else p.name


def known_designs_words(known: dict) -> str:
    if not known:
        return "this factory knows none (a design is a file of factory/designs/, or an item of `designs` in the group's or the study's settings)"
    return "the known designs are " + ", ".join(f"`{n}` ({DESIGN_FROM_WORDS.get(d['from'], d['from'])})" for n, d in sorted(known.items()))


def design_of_plan(plan, study=None, factory=None) -> dict | None:
    """The design the plan names, as it stands now: {name, from, file, body, sha256}; None when the plan names none. Refused when it is
    not known or its form is not a design's."""
    name = plan.get("design") if isinstance(plan, dict) else None
    if name is None:
        if isinstance(plan, dict) and "design" in plan:
            raise Refused("`design`: the design's name; leave the key out for a plan of no named design")
        return None
    if study is not None:  # a registered plan reads the design its registration froze: a later change in a layer moves nothing
        reg = study.last("registration.recorded")
        frozen = registered_design(study)
        if frozen and frozen.get("name") == name and reg["data"].get("plan_sha") == study.plan_sha():
            return {k: frozen.get(k) for k in ("name", "from", "file", "body", "sha256")}
    known, problems = designs_known(study, factory)
    if problems:
        raise Refused("the study's designs cannot be read: " + "; ".join(problems[:4]))
    if not isinstance(name, str) or name not in known:
        raise Refused(f"`design`: `{name}` is not a design this factory knows; {known_designs_words(known)}. Leave `design` out for a plan "
                      "of no named design")
    d = known[name]
    bad = common.design_problems(d["body"], f"the design `{name}` ({d['file']})")
    if bad:
        raise Refused("; ".join(bad[:6]))
    return {**d, "sha256": design_sha(d["body"])}


def design_parts_of(design: dict) -> list:
    return [x for x in (design["body"].get("parts") or []) if isinstance(x, dict)]


def design_cases_of(design: dict) -> list:
    return [x for x in (design["body"].get("cases") or []) if isinstance(x, dict)]


def stated_parts(plan: dict) -> dict:
    v = plan.get("design_parts") if isinstance(plan, dict) else None
    return v if isinstance(v, dict) else {}


def design_plan_problems(plan: dict, study=None) -> list:
    """The plan check of `design` and `design_parts`: the design known and well formed, the plan's kind one it is for, each part given a
    part of the design and of its form, and each refused part given. A flagged part left out is no problem here (`design_notes`)."""
    if "design" not in plan:
        return ["`design_parts`: the parts of a study's design; it needs `design`, the design's name"] if "design_parts" in plan else []
    try:
        d = design_of_plan(plan, study)
    except Refused as r:
        return [str(r)]
    name, p = d["name"], []
    kinds = d["body"].get("study_kinds")
    kind = plan.get("study_kind", "confirmatory")
    if kinds and kind not in kinds:
        p.append(f"`study_kind`: the design `{name}` is for a plan of kind {' or '.join(kinds)}, and this plan's is {kind}")
    given = plan.get("design_parts", {})
    if not isinstance(given, dict):
        return p + [f"`design_parts`: a mapping of the parts the design `{name}` asks for, each by its id"]
    parts = {x.get("id"): x for x in design_parts_of(d)}
    p += [f"`design_parts.{k}`: not a part of the design `{name}` (its parts: {', '.join(map(str, parts)) or 'none'})" for k in given if k not in parts]
    for pid, x in parts.items():
        if pid in given and given[pid] is not None:
            why = common.design_value_problem(x.get("form", "text"), given[pid])
            if why:
                p.append(f"`design_parts.{pid}`: {x['asks']}, as {why}")
        elif x.get("missing") == "refused":
            p.append(f"`design_parts.{pid}`: missing; the design `{name}` asks for {str(x['asks']).rstrip('.')}, and a plan of it states it")
    return p


def unstated_flagged(plan: dict, design: dict) -> list:
    given = stated_parts(plan)
    return [x for x in design_parts_of(design) if x.get("missing") == "flagged" and given.get(x.get("id")) is None]


def design_notes(plan: dict, study=None) -> list:
    """What `check-plan` says of the design beside its verdict: each flagged part the plan does not state, which the request will ask the
    person about, and the cases its simulation study is expected to hold."""
    try:
        d = design_of_plan(plan, study)
    except Refused:
        return []
    if not d:
        return []
    out = [f"note: the design `{d['name']}` asks for {str(x['asks']).rstrip('.')} (`design_parts.{x['id']}`); the plan does not state it, "
           "and the request to register will ask the person who approves" for x in unstated_flagged(plan, d)]
    cases = design_cases_of(d)
    if cases:
        out.append(f"note: the design `{d['name']}` expects its simulation study to name these cases in `computed_over`: "
                   + "; ".join(f"\"{c['id']}\" ({str(c['asks']).rstrip('.')})" for c in cases))
    return out


def norm_case(c) -> str:
    return " ".join(str(c).casefold().split())


def primary_case_names(plan: dict, known) -> set:
    """The case names the blocks of the plan's primary items give in `computed_over` (all items' where none is primary): the review of
    0.61.0, M2, a case a secondary item alone names does not count, since the registered primary never saw it."""
    if not isinstance(known, dict):
        return set()
    cases = cases_of_record(plan, known)[0]
    roles = item_roles(plan)
    primary = {i: c for i, c in cases.items() if roles.get(i) == "primary"}
    return {norm_case(c) for item in (primary or cases).values() for cs in item.values() for c in cs}


def design_case_report(plan: dict, known, study=None) -> dict:
    """The design's cases against the simulation study's output record: {design, found, refused, flagged}, each a list of the design's
    cases; a case is found when a primary rule's or estimate's block names it in `computed_over` (case and spaces aside). Empty lists
    when the plan names no design."""
    out = {"design": None, "found": [], "refused": [], "flagged": []}
    try:
        d = design_of_plan(plan, study)
    except Refused:
        return out
    if not d:
        return out
    out["design"] = d
    named = primary_case_names(plan, known)
    for c in design_cases_of(d):
        out["found" if norm_case(c["id"]) in named else ("refused" if c.get("missing") == "refused" else "flagged")].append(c)
    return out


def cases_missing_words(rep: dict, which: str) -> str:
    return "; ".join(f"\"{c['id']}\" ({str(c['asks']).rstrip('.')})" for c in rep[which])


def missing_cases_problem(plan: dict, rp, study=None) -> str | None:
    """Why a run of the simulation study fails before its cases are fixed (the review of 0.61.0, M1): a case the design refuses without,
    named by no primary item's `computed_over`. A failed run fixes nothing, so the names can be put right without a person's change."""
    try:
        known = json.loads(Path(rp).read_text())
    except (OSError, ValueError):
        return None
    rep = design_case_report(plan, known, study)
    if rep["refused"]:
        return (f"the design `{rep['design']['name']}` needs these cases, which no `computed_over` of a primary item of this output record "
                f"names: {cases_missing_words(rep, 'refused')}; name each exactly, and run again (a failed run fixes no cases)")
    return None


def design_after_the_test(plan: dict, known, study=None) -> list:
    """What `test simulation-study` prints of the design's cases once it passes: those it flags and does not find."""
    rep = design_case_report(plan, known, study)
    if not rep["design"] or not rep["flagged"]:
        return []
    return [f"design: the request to register will ask the person about these cases of the design `{rep['design']['name']}`, which no "
            f"`computed_over` of a primary item names: {cases_missing_words(rep, 'flagged')}"]


def refuse_missing_cases(plan: dict, known, study=None) -> dict:
    """At the request and the registration: refused when a case the design refuses without is missing; else the report, for the request."""
    rep = design_case_report(plan, known, study)
    if rep["refused"]:
        raise Refused(f"the design `{rep['design']['name']}` needs its simulation study to hold these cases, and no `computed_over` of a primary "
                      f"item of its output record names them: {cases_missing_words(rep, 'refused')}. Put each in the simulation study, name it in "
                      "the `computed_over` of the primary rule or estimate, and run the simulation study again")
    return rep


def design_bound(study, plan: dict, factory=None) -> dict | None:
    """What a request binds of the design: its name, where it comes from and its checksum; None when the plan names none. After the
    registration, for the same plan, the design the registration froze (`design_of_plan`)."""
    d = design_of_plan(plan, study, factory)
    return {"name": d["name"], "from": d["from"], "sha256": d["sha256"]} if d else None


def design_record(study, plan: dict, factory=None) -> dict | None:
    """What the registration freezes of the design, with the plan: its name, where it comes from, its checksum and its body."""
    d = design_of_plan(plan, study, factory)
    return {"name": d["name"], "from": d["from"], "file": d["file"], "sha256": d["sha256"], "body": d["body"]} if d else None


def registered_design(study) -> dict | None:
    """The design as the registration froze it, or None (no registration, or a plan of no design)."""
    reg = study.last("registration.recorded")
    d = (reg or {}).get("data", {}).get("design")
    return d if isinstance(d, dict) and isinstance(d.get("body"), dict) else None


def design_words(d: dict) -> dict:
    return d["body"].get("words") or {}


def cap(s) -> str:
    s = str(s)
    return s[:1].upper() + s[1:]


def design_in_words(plan: dict, rep: dict | None, study=None) -> list:
    """The request's section on the design: what it is, the parts the plan states and those it does not, the cases, and its words. A plan
    that names no design has no section (it reads as before 0.61.0)."""
    try:
        d = design_of_plan(plan, study)
    except Refused as r:
        return [str(r)]
    if not d:
        return []
    w = design_words(d)
    out = [f"**{cap(w.get('name', d['name']))}** (`{d['name']}`, from {DESIGN_FROM_WORDS.get(d['from'], d['from'])}, "
           f"`{d['file']}`). {' '.join(str(d['body'].get('description', '')).split())}", "", " ".join(str(w.get("request", "")).split()), ""]
    out += validation_in_words(plan, d, study)  # the validation's own lines (tools/parts/sf/validation.py); none for another design
    given = stated_parts(plan)
    for x in design_parts_of(d):
        v = given.get(x.get("id"))
        if v is not None:
            shown = "; ".join(map(str, v)) if isinstance(v, list) else " ".join(str(v).split())
            out.append(f"- {cap(x['asks']).rstrip('.')} (`{x['id']}`): {shown}")
        elif x.get("missing") == "flagged":
            out.append(f"- **Not stated:** {str(x['asks']).rstrip('.')} (`{x['id']}`). The design asks for it; ask why before you approve.")
    rep = rep or {"found": [], "flagged": [], "refused": []}
    for c in rep.get("found") or []:
        out.append(f"- The simulation study names the case \"{c['id']}\" for its primary item: {str(c['asks']).rstrip('.')}.")
    for c in rep.get("flagged") or []:
        out.append(f"- **Not in the simulation study:** the case \"{c['id']}\" ({str(c['asks']).rstrip('.')}). The design expects it; ask why before you approve.")
    page = w.get("result_page") or {}
    if page:
        out += ["", "On the result page the verdict reads in the design's words: "
                + "; ".join(f"{common.outcome_words(k).split(' (')[0]} as \"{page[k]}\"" for k in ("supported", "refuted", "inconclusive") if k in page)
                + (f"; an estimate as \"{page['estimate']}\"" if "estimate" in page else "") + "."]
    return out


def design_verdict_words(study, outcome) -> str:
    """The primary rule's outcome on the result page: in the registered design's words where it gives them, else the factory's."""
    d = registered_design(study)
    page = (design_words(d).get("result_page") or {}) if d else {}
    return page.get(str(outcome)) or common.outcome_words(outcome)


def design_estimate_words(study) -> str:
    d = registered_design(study)
    page = (design_words(d).get("result_page") or {}) if d else {}
    return " ".join(str(page.get("estimate") or "an estimate registered in advance, with no verdict").split()).rstrip(".")


def design_verdict_phrases(study) -> list:
    """The registered design's words for supported and refuted: an estimate's finding and its page may use neither (the review of 0.61.0,
    M3), as they may use no verdict of the factory's. "Cannot tell" stays plain English."""
    d = registered_design(study)
    page = (design_words(d).get("result_page") or {}) if d else {}
    return [str(page[k]) for k in ("supported", "refuted") if isinstance(page.get(k), str)]


def design_verdict_found(study, text: str) -> list:
    """The design's verdict phrases a text uses, case and spaces aside."""
    flat = " ".join(str(text or "").casefold().split())
    return [w for w in design_verdict_phrases(study) if " ".join(w.casefold().split()) in flat]


def design_facts(study) -> dict | str:
    """What the fact sheet carries of the design: its name and its words for the verdict, which the writer uses and never strengthens."""
    d = registered_design(study)
    if not d:
        return "none named in the plan"
    return {"name": d["name"], "called": design_words(d).get("name"), "from": d["from"], "verdict_words": design_words(d).get("result_page") or {}}


def design_said(b) -> str:
    """A design as a manifest binds it, in words, for a difference between a request and the files."""
    if not isinstance(b, dict):
        return "none"
    return f"`{b.get('name')}` from {DESIGN_FROM_WORDS.get(b.get('from'), b.get('from'))}, sha256 {str(b.get('sha256'))[:16]}"
