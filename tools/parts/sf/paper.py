# Part of tools/sf.py: the paper draft (factory version 0.50.0, decision 27 of the owner). Not a tool and not a module of its own: sf.py
# runs this file from its source text in its own globals at the place it stood (`_part("paper")`), so every name here is the tool's.
#
# Facts are split from prose. The tool writes a fact sheet from the record (facts.yaml: numbers already at the page's digits, dates,
# versions, citations with their titles, figures with captions, who did what) and the skeleton of the whole outline. The
# writer writes the prose from the fact sheet into a words file, following the style guide of the skill draft-from-facts; the
# tool checks it (no word a journal does not use, no number the fact sheet lacks, no identifier, label, colon chain or loose
# citation key, the venue's lengths) and assembles draft.md, draft.tex and references.bib. The Introduction and the Discussion are
# the scientist's: the draft marks each "for you to write" in one line, and the tool writes the evidence the record holds for them into
# the notes for the authors, beside the draft (factory version 0.57.0). A referee pass, by the review agent in a
# fresh context, is recorded beside the draft. The draft never edits the finding, and stays a draft stamped with its standing.

PAPER_FOLDER = "paper-drafts"
FACTS_FILE, WORDS_COPY, TEMPLATE_FILE, TASK_FILE = "facts.yaml", "words.yaml", "words-template.yaml", "referee-task.md"
RUNNING_HEAD = "DRAFT: not a finding, not for submission"  # short enough for the page's head (factory version 0.49.1)
FOR_YOU = "For you to write"
# factory version 0.57.0: the kinds of work a paper cites, for a genre's expectations (common.GENRES[...]["literature"]); a work found by the
# skill find-the-literature carries its kind, any other takes it from its role
LITERATURE_KINDS = ("data", "prior", "method", "review", "out-of-sample", "other")
ROLE_KIND = {"data": "data", "method": "method", "comparison": "prior", "contradicts": "prior", "context": "other", "background": "other"}
# The agent's slots, in the order of the outline. The Introduction and the Discussion are the scientist's argument: they are slots only
# where the writer drafts them from the readings (factory version 0.59.0, READING_SLOTS; `from_readings` says when), and then as a draft
# for the authors to rewrite.
READING_SLOTS = {"introduction": "Introduction", "discussion": "Discussion"}
PAPER_SLOTS = ("title", "key_points", "plain_summary", "abstract", "introduction", "data", "methods", "simulation", "from_test_to_estimate", "results",
               "sensitivity", "discussion", "conclusions", "figures", "captions", "notice")
PROSE_SLOTS = ("title", "plain_summary", "abstract", "introduction", "data", "methods", "simulation", "from_test_to_estimate", "results", "sensitivity",
               "discussion", "conclusions", "notice")
BODY_SLOTS = ("introduction", "data", "methods", "simulation", "from_test_to_estimate", "results", "sensitivity", "discussion", "conclusions")
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
TEX_SPECIAL = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
               "~": r"\textasciitilde{}", "^": r"\textasciicircum{}", "\u2212": "$-$", "\u00b0": r"\textdegree{}"}


def tex(s) -> str:
    """Words as LaTeX: its special characters escaped, a minus sign before a number set as one, a long checksum free to break."""
    s = str(s)
    preliminary_result, trail = (" " if s[:1].isspace() else ""), (" " if s[-1:].isspace() else "")
    out = "".join(TEX_SPECIAL.get(c, c) for c in " ".join(s.split()))
    out = re.sub(r"(?<![\w$-])-(?=\d)", "$-$", out)
    out = re.sub(r"[0-9a-f]{24,}", lambda m: "\\allowbreak{}".join(m.group(0)[i:i + 16] for i in range(0, len(m.group(0)), 16)), out)
    return preliminary_result + out + trail if out else preliminary_result or trail


# ---- citations: from the study's library, never from memory (factory version 0.53.0) ------------------------------------------
WHERE_FORM = re.compile(r"^(?P<journal>.*?[A-Za-z.)])[,:]?\s+(?P<volume>\d{1,4})(?:\s*\((?P<number>[\w\u2013-]+)\))?"
                        r"(?:[,:]?\s*(?P<pages>[A-Za-z]{0,6}\d[\w.]*(?:\s*[-\u2013]+\s*[A-Za-z]{0,6}\d[\w.]*)?))?\.?$")  # an article number may begin with letters: kgad008


def where_parts(c: dict) -> dict:
    """Where a work appeared, as BibTeX's own fields (after the referee's report: a volume and pages inside the journal's name were set
    in italics with it): the journal, volume, number and pages the entry holds (from the DOI's record), else read from `where` as a paper
    writes it (Journal Name 53(5), 100-110); a `where` in another form is the journal's name whole."""
    got = {k: str(c[k]) for k in ("journal", "volume", "number", "pages") if c.get(k)}
    if not got.get("journal") and c.get("where"):
        m = WHERE_FORM.match(" ".join(str(c["where"]).split()))
        got = {k: v for k, v in m.groupdict().items() if v} if m else {"journal": str(c["where"])}
    if got.get("pages"):
        got["pages"] = re.sub(r"\s*[-\u2013]+\s*", "--", got["pages"])
    return got


# where a report or a chapter of a book appeared: a publisher, pages marked pp., a report, a chapter, editors (factory version 0.57.1: the
# IPCC's Summary for Policymakers was set as a journal article, its book and publisher in italics as the journal's name)
NOT_A_JOURNAL = re.compile(r"(?i)\bpp?\.\s*\d|\bpress\b|\breport\b|\bchapter\b|\bcontribution of\b|\bedited by\b|\beds?\.|\bin:\s")


def bib_entry(c: dict) -> str:
    """One entry of references.bib from a library entry as the fact sheet gives it: @article when it appeared somewhere and has a
    DOI, else @misc; the title in double braces so BibTeX keeps its capitals, the link as a url note, what it says in annote; the
    journal's name, volume, number and pages each in its own field."""
    kind = "article" if c.get("where") and str(c.get("link") or "").startswith("https://doi.org/") and not NOT_A_JOURNAL.search(str(c["where"])) else "misc"
    # factory version 0.57.0: a team or an agency (an author without a comma, or in braces) is braced so BibTeX keeps the name whole and
    # does not read its last word as a family name; "others" is BibTeX's own word for et al.
    authors = c.get("authors_list") or [a for a in str(c.get("authors") or "").split(" and ") if a.strip()]
    who = " and ".join("others" if str(a).strip().lower() in ET_AL else f"{{{tex(family_of(a))}}}" if is_team(a) else tex(a) for a in authors)
    lines = [f"  author = {{{who}}}"] if authors else []
    lines += [f"  title = {{{{{tex(c['title'])}}}}}"] + ([f"  year = {{{c['year']}}}"] if c.get("year") else [])
    if kind == "article":
        lines += [f"  {k} = {{{tex(v)}}}" for k, v in where_parts(c).items()]
    elif c.get("where"):
        lines.append(f"  howpublished = {{{tex(c['where'])}}}")
    seen = f"Accessed {c['accessed']['in_words']}. " if (c.get("accessed") or {}).get("in_words") else ""  # a dataset's page, with the date it was read
    if c.get("link"):
        lines.append(f"  note = {{{seen}\\url{{{str(c['link']).strip()}}}}}" if str(c["link"]).startswith("http") else f"  note = {{{seen}{tex(c['link'])}}}")
    if c.get("says"):
        lines.append(f"  annote = {{{tex(c['says'])}}}")
    return f"@{kind}{{{c['key']},\n" + ",\n".join(lines) + "\n}"


def accessed_of(e: dict) -> dict:
    """{accessed: the date} for a dataset cited by its page: the day the entry says the page was read, which is the day it was found there
    (factory version 0.57.1: NASA asks for the date of access, and the reference gave none). Nothing for a work with a DOI."""
    found = e.get("found") or {}
    if e.get("doi") or found.get("kind") != "data" or not re.match(r"https?://", str(e.get("stable_id") or "")):
        return {}
    at = e.get("accessed") or (e.get("origin") or {}).get("at")
    return {"accessed": dated(at)} if at and date_in_words(str(at)[:10]) else {}


def paper_citations(study: Study, plan: dict) -> list:
    """The study's library, each work with its key (its id in the library), how it is cited, its role, where the role puts it and what
    must be said of it, its passages and what the plan says it says; a retracted work is left out and listed apart by the checks."""
    pub = plan.get("published")
    says = {str(c.get("library")): " ".join(str(c.get("says") or "").split()) for c in pub if isinstance(c, dict) and c.get("library")} \
        if isinstance(pub, list) else {}
    out, entries = [], study_library(study)
    for e in entries:
        if (e.get("retraction") or {}).get("status") == RETRACTED:
            continue
        text, paren = cited_forms(e, entries)
        r = e.get("role") or {}
        role = r.get("is") if r.get("is") in LIBRARY_ROLES else "background"
        first = (e.get("passages") or [{}])[0]
        out.append({"key": e["id"], "authors": " and ".join(e.get("authors") or []), "authors_list": list(e.get("authors") or []),
                    "year": e.get("year"), "title": e.get("title"),
                    "where": e.get("where"), "link": link_of(e) or e.get("stable_id"), **accessed_of(e),
                    "says": says.get(e["id"]) or (f"\"{first['text']}\" ({first['at']})" if first.get("text") else None),
                    "in_a_sentence": text, "in_parentheses": paren, "role": role, "goes_in": LIBRARY_ROLES[role][0], "must_say": LIBRARY_ROLES[role][1],
                    "role_confirmed": bool(r.get("confirmed")), "passages": [{"at": x.get("at"), "text": x.get("text")} for x in e.get("passages") or []],
                    "retraction": retraction_words(e), "year_label": paren[1:-1].rsplit(", ", 1)[-1], "read": read_of(e),
                    **{k: e[k] for k in ("journal", "volume", "number", "pages") if e.get(k)}})
    return out


def read_of(e: dict) -> str | None:
    """How much of a work was read, as whoever found it said (`found.read`) or a later reading recorded (`library read`, factory version
    0.58.0), the most of these; a work whose text your library keeps counts as read in full; None when the entry does not say (a work added
    before the find step, or by hand without `--read`). A work with an accepted reading note (factory version 0.59.0, the trial's fault B)
    counts as its last note says, whatever the entry declared before it."""
    note = next((x.get("read") for x in reversed(e.get("readings") or []) if x.get("note") and x.get("read") in READ_KINDS), None)
    if note:
        return note
    r = read_most(e)
    return r if r in READ_KINDS else ("full text" if (e.get("full_text") or {}).get("in_your_library") else None)


def held_of(e: dict) -> str | None:
    """What text a work's last reading note says was held (factory version 0.59.0, the note's evidence header): `your library`, the full text
    saved there, or `a fetch tool`, a page read through one, which hands the page to another model; None where the entry holds no reading note."""
    return next((r.get("held") for r in reversed(e.get("readings") or []) if r.get("held") in ("your library", "a fetch tool")), None)


def literature_read(entries: list) -> dict:
    """How much of the study's library was read (after the review of 0.57.0, M2): the count of works, how many by each kind of reading
    (`not said` for an entry that does not say), and the works read as an excerpt only."""
    live = [e for e in entries if (e.get("retraction") or {}).get("status") != RETRACTED]
    read = {}
    for e in live:
        read[read_of(e) or "not said"] = read.get(read_of(e) or "not said", 0) + 1
    # the review of 0.58.0, M3: a page an agent declares it read was read through a fetch tool, which may hand it to another model; the paper
    # says so where the counts rest on an agent's declaration
    by_agent = sum(1 for e in live if ((e.get("found") or {}).get("read") and str((e.get("origin") or {}).get("by") or "").startswith("agent:"))
                   or any(str(x.get("by") or "").startswith("agent:") for x in e.get("readings") or []))
    # factory version 0.59.0: where a reading note says what was held, the works are counted by it: a text held and searched by code, a page
    # read through a fetch tool, or no reading note (as declared, as before), each with how much was read
    notes = {}
    for e in live:
        group = {"your library": "held", "a fetch tool": "fetch"}.get(held_of(e), "none")
        notes.setdefault(group, {})[read_of(e) or "not said"] = notes.setdefault(group, {}).get(read_of(e) or "not said", 0) + 1
    return {"works": len(live), "read": read, "excerpt_only": [e["id"] for e in live if read_of(e) == "excerpt"],
            **({"read_again": sum(1 for e in live if e.get("readings"))} if any(e.get("readings") for e in live) else {}),
            **({"read_by_an_agent": by_agent} if by_agent else {}),
            **({"by_what_was_held": notes, "held_ids": [e["id"] for e in live if held_of(e) == "your library"],
                "no_note_ids": [e["id"] for e in live if not held_of(e)]} if set(notes) - {"none"} else {})}


def read_in_words(lit: dict | None) -> str:
    """How much of the works cited was read, for half a sentence of the Use of AI statement: `2 in full, 1 as an abstract and 21 as a
    short excerpt only`; '' when no entry says."""
    r = (lit or {}).get("read") or {}
    kinds = lambda c: in_a_list([f"{c[k]} {w}" for k, w in (("full text", "in full"), ("abstract", "as an abstract"), ("excerpt", "as a short excerpt only"),  # noqa: E731
                                                            ("the dataset's page", "on the dataset's own page"), ("not said", "with no note of how much")) if c.get(k)])
    by = (lit or {}).get("by_what_was_held")
    if by:  # factory version 0.59.0: counted by what each reading note says was held; read in full is said only with what was held
        n = lambda g: sum((by.get(g) or {}).values())  # noqa: E731
        said = []
        if n("held"):
            said.append(f"{n('held')} from a saved copy of the text, which they searched with code ({kinds(by['held'])})")
        if n("fetch"):
            said.append(f"{n('fetch')} through a web fetch tool, which hands each page to another model to read ({kinds(by['fetch'])})")
        return (in_a_list(said) + ", as the reading note of each says"
                + (f"; the other {n('none')} have no reading note ({kinds(by['none'])}), as declared when each work was added"
                   + (", their pages read through a web fetch tool that may hand each page to another model" if (lit or {}).get("read_by_an_agent") else "")
                   if n("none") else ""))
    parts = [f"{r[k]} {w}" for k, w in (("full text", "in full"), ("abstract", "as an abstract"), ("excerpt", "as a short excerpt only"),
                                        ("the dataset's page", "on the dataset's own page")) if r.get(k)]
    return (in_a_list(parts) + (f" ({r['not said']} with no note of how much)" if parts and r.get("not said") else "")
            + (" through a web fetch tool that may hand each page to another model to read" if parts and (lit or {}).get("read_by_an_agent") else "")
            # nothing checks it (0.57.1); a later reading is declared as the first was (0.58.0, `library read`)
            + (", as declared when each work was added" + (" or read again" if (lit or {}).get("read_again") else "") if parts else ""))


def read_lines(lit: dict | None) -> list:
    """How much of each work was read, for the notes for the authors and the referee's task: the works read as an excerpt only, named, then
    the other counts; [] when no entry says."""
    r = (lit or {}).get("read") or {}
    if not lit or not any(k in r for k in READ_KINDS):
        return []
    ex = lit.get("excerpt_only") or []
    rest = [f"{r[k]} {READ_AS[k]}" for k in ("full text", "abstract", "the dataset's page") if r.get(k)] + (
        [f"{r['not said']} with no note of how much was read"] if r.get("not said") else [])
    by = lit.get("by_what_was_held") or {}
    n = lambda g: sum((by.get(g) or {}).values())  # noqa: E731
    held = ((f" A reading note says what text was held for {n('held') + n('fetch')} of them: {n('held')} a text saved in your library, which the reader searched "
             "with code" + (f" ({', '.join(lit.get('held_ids') or [])})" if n("held") else "") + f", and {n('fetch')} a page read through a fetch tool, which hands the "
             "page to another model, so that the note is that model's reading of the page."
             + (f" {n('none')} have no reading note ({', '.join((lit.get('no_note_ids') or [])[:12])}{', and more' if n('none') > 12 else ''})." if n("none") else ""))
            if by else "")
    return [excerpt_line(len(ex), lit["works"], "works") + (f" ({', '.join(ex)})" if ex else "") + ("; " + in_a_list(rest) if rest else "") + "." + held]


def library_draft_problems(study: Study) -> list:
    """What refuses any paper draft, from the study's library: a work relied on (method, data or comparison) that is retracted, and a
    passage whose words no longer match its checksum or, where your library holds the work's text, are not in it."""
    p = []
    for e in study_library(study):
        if ((e.get("role") or {}).get("is") in RELIED_ON):
            p += retraction_problems(e)
        p += passage_problems(e)
    return p


# ---- the fact sheet -------------------------------------------------------------------------------------------------------------
def date_in_words(iso: str | None) -> str | None:
    """`2017-01-21` as `21 January 2017`, `2017-01` as `January 2017`; None for what is no date."""
    m = re.fullmatch(r"(\d{4})-(\d{2})(?:-(\d{2}))?(?:T.*)?", str(iso or ""))
    if not m or not 1 <= int(m.group(2)) <= 12:
        return None
    month = MONTHS[int(m.group(2)) - 1]
    return f"{int(m.group(3))} {month} {m.group(1)}" if m.group(3) else f"{month} {m.group(1)}"


def dated(iso: str | None) -> dict | None:
    return {"date": str(iso)[:10], "in_words": date_in_words(str(iso)[:10])} if iso else None


HEX = re.compile(r"^[0-9a-f]{12,}$")


def numbers_at(obj, d: int, at: str = "") -> dict:
    """The numbers of an output record, flat by their path, at the page's digits (floats at d decimals, whole numbers whole); words
    that are short kept as words; checksums, seeds and paths left out (they belong to Open Research)."""
    out = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k) in ("seed", "sha256", "output_record_sha") or str(k).endswith("_sha"):
                continue
            out.update(numbers_at(v, d, f"{at}.{k}" if at else str(k)))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out.update(numbers_at(v, d, f"{at}.{i}"))
    elif isinstance(obj, bool) or obj is None:
        pass
    elif isinstance(obj, int):
        out[at] = obj
    elif isinstance(obj, float) and math.isfinite(obj):
        out[at] = rounded(obj, d)
    elif isinstance(obj, str) and len(obj) <= 40 and not HEX.match(obj) and "/" not in obj:
        out[at] = obj
    return out


def output_record_of(study: Study, rel: str | None, sha: str | None):
    f = study.d / str(rel or "")
    if not rel or not f.is_file() or (sha and sha_file(f) != sha):
        return None
    with contextlib.suppress(OSError, ValueError):
        return json.loads(f.read_text())
    return None


def result_tables(out: dict, d: int) -> dict:
    """The tables an output record holds: each mapping of two or more named cases whose values are numbers, as {name: {case:
    {column: value}}}, at the page's digits (the simulation study's cases, for the supplement)."""
    tables = {}
    for name, v in (out or {}).items():
        if not isinstance(v, dict):
            continue
        rows = {str(c): {str(k): (x if isinstance(x, int) else rounded(x, d)) for k, x in r.items()
                         if isinstance(x, (int, float)) and not isinstance(x, bool)} for c, r in v.items() if isinstance(r, dict)}
        rows = {c: r for c, r in rows.items() if r}
        if len(rows) >= 2:
            tables[str(name)] = rows
    return tables


OP_IN_A_PAPER = {">=": "at least", ">": "above", "<=": "at most", "<": "below", "==": "equal to"}


def rule_in_a_paper(plan: dict) -> str | None:
    """The plan's primary decision rule as a paper says it (after the review of 0.57.0, M4): each condition on the estimate or on a bound
    of its interval, in words (the lower bound of its interval is at least 0.9); None when a condition names any other field of the output
    record, which only the archived plan can say."""
    rules = [r for r in plan.get("rules") or [] if isinstance(r, dict)]
    r = next((x for x in rules if x.get("role") == "primary"), rules[0] if rules else None)
    h = plan.get("headline") if isinstance(plan.get("headline"), dict) else {}
    iv = h.get("interval") if isinstance(h.get("interval"), dict) else {}
    names = {str(h.get("estimate")): "the estimate", str(iv.get("low")): "the lower bound of its interval", str(iv.get("high")): "the upper bound of its interval"}

    def cond(c):
        if str(c.get("field")) not in names or c.get("op") not in OP_IN_A_PAPER:
            raise KeyError(c.get("field"))
        return f"{names[str(c['field'])]} is {OP_IN_A_PAPER[c['op']]} {c['value']}"
    try:
        sup = " and ".join(cond(c) for c in r["supported_if"])
        out = ", or when ".join(" and ".join(cond(c) for c in g) for g in r["refuted_if"])
    except (KeyError, TypeError, AttributeError):
        return None
    level = f"{int(round(float(iv['level']) * 100))} percent " if is_num(iv.get("level")) else ""
    units = f", in {h['units']}" if h.get("units") else ""
    return (f"with the estimate and its {level}interval{units}, the claim counts as supported when {sup}; it is ruled out when {out}; any other "
            "result is inconclusive")


def bound_words(op, value) -> str:
    return f"{'at least' if op in ('>=', '>') else 'at most' if op in ('<=', '<') else 'exactly'} {float(value):.2f}"


def simulation_facts(study: Study, plan: dict, ev: list, d: int) -> dict | None:
    """The simulation study as the record gives it: the runs that the preregistered plan was tested with (the last simulation run
    under the plan the registration bound), its rates beside the criteria fixed before it ran, its output at the page's digits, and,
    when an earlier plan with a decision rule missed its criteria, why the test became an estimate."""
    runs = [e for e in ev if e["kind"] == "test.run" and e["data"].get("test") == "simulation-study" and e["data"].get("exit") == 0]
    if not runs:
        return None
    registration = study.last("registration.recorded")
    bound = (registration or {}).get("data", {}).get("plan_sha")
    used = [e for e in runs if e["data"].get("plan_sha") == bound] or runs
    last = used[-1]
    spec = (plan.get("tests") or {}).get("simulation-study") or {}
    out = output_record_of(study, spec.get("output_record"), last["data"].get("output_record_sha"))
    crit = []
    for r in items_of(plan):
        for c in evidence_of(r).get("require") or []:
            got = ((last["data"].get("rates") or {}).get(r["id"]) or {}).get(c["field"])
            over_now = ((last["data"].get("cases") or {}).get(r["id"]) or {}).get(c["field"])
            crit.append({"rate": common.rate_name(c["field"]), "needed": bound_words(c["op"], c["value"]),
                         "measured": rounded(got, 2) if is_num(got) else None, **({"over": list(over_now)} if isinstance(over_now, list) else {})})
            before = []  # what an earlier run of the same simulation study measured for this criterion, where it differs (finding 2)
            for e in runs:
                if e is last or e["seq"] >= last["seq"]:
                    continue
                for item, rates in (e["data"].get("rates") or {}).items():
                    v = (rates or {}).get(c["field"])
                    if is_num(v) and is_num(got) and rounded(v, 2) != rounded(got, 2):
                        over = ((e["data"].get("cases") or {}).get(item) or {}).get(c["field"])
                        before.append({"measured": rounded(v, 2), "date": dated(e["at"]), "met": bool(OPS[c["op"]](float(v), float(c["value"]))) if c.get("op") in OPS else None,
                                       **({"over": list(over)} if isinstance(over, list) else {})})
            if before:
                crit[-1]["earlier"] = [x for i, x in enumerate(before) if x["measured"] not in [y["measured"] for y in before[:i]]]
    fixed = criteria_fixed_event(ev)
    kept = {(r["id"], str(c["field"])) for r in items_of(plan) for c in evidence_of(r).get("require") or []}
    # factory version 0.57.1 (the second referee's finding 1c): every criterion as first fixed, and whether the plan as it stands keeps it
    first = [{"rate": common.rate_name(c["field"]), "needed": bound_words(c["op"], c["value"]), "kept": (item, str(c["field"])) in kept}
             for item, c_ in ((((fixed or {}).get("data") or {}).get("criteria") or {}).get("items") or {}).items() for c in c_.get("require") or []]
    facts = {"runs_per_case": (out or {}).get("runs_per_case"), "criteria": crit, "criteria_first": first, "items": [r["id"] for r in items_of(plan)],
             "criteria_fixed": dated(fixed["at"]) if fixed else None, "criteria_changed_after": bool(criteria_changes(ev)),
             # each change after the criteria were fixed, in words: which criterion, of what, from what to what, when and why (review L3)
             "criteria_changes": [{"criterion": common.rate_name(c["field"]), "of": c["item"], "what": "its cases" if c.get("cases") else "its value",
                                   "change": cases_change_sentence(c) if c.get("cases") else f"from {c['was']} to {c['now']}",
                                   "date": dated(e["at"]), "because": " ".join(str(e["data"].get("reason") or "").split())}
                                  for e, c in criteria_changes(ev)],
             "rates": {common.rate_name(k): rounded(v, 2) for r_ in (last["data"].get("rates") or {}).values() for k, v in r_.items() if is_num(v)},
             "output": numbers_at(out or {}, max(d, 2)), "tables": result_tables(out or {}, max(d, 2)), "date": dated(last["at"]),
             "figure": [f["file"] for f in last["data"].get("figures") or []]}
    earlier = [e for e in runs if bound and e["data"].get("plan_sha") != bound]
    if is_estimate(plan) and earlier and fixed:
        missed = []
        for item, c_ in ((fixed["data"].get("criteria") or {}).get("items") or {}).items():
            got = (earlier[-1]["data"].get("rates") or {}).get(item) or {}
            for c in c_.get("require") or []:
                v = got.get(c["field"])
                if is_num(v) and c.get("op") in OPS and not OPS[c["op"]](float(v), float(c["value"])):
                    missed.append({"rate": common.rate_name(c["field"]), "measured": rounded(v, 2), "needed": bound_words(c["op"], c["value"])})
        if missed:
            facts["became_an_estimate"] = {"first_plan": "a decision rule", "date": dated(earlier[-1]["at"]), "missed": missed,
                                           "then": "the plan was rewritten as a preregistered estimate with its interval and no decision rule, "
                                                   "before any of the later data was read"}
    return facts


def figure_candidates(study: Study, plan: dict, ev: list, variations: list = ()) -> list:
    """The study's figures a paper may show, results first: those the analysis of the later data drew, those the finding shows, a
    figure a notebook variation drew (named as not preregistered), those of the simulation runs and the other tests, and those of
    the exploratory analysis the study was started from; each with the caption the record gives it. `file` is from the study's
    folder, or from the repository's top for a notebook's."""
    seen, out = set(), []

    def add(file, caption, source, base=None):
        f = (base or study.d) / file
        if file in seen or not f.is_file() or not f.resolve().is_relative_to((base or study.d).resolve()):
            return
        seen.add(file)
        out.append({"id": f"fig{len(out) + 1}", "file": file, "caption": " ".join(str(caption or "").split()), "source": source,
                    **({"from": "the repository's top"} if base else {})})
    for f in unblinding_figures(study, ev):
        add(f["file"], f["caption"], "the analysis of the later data")
    for f in page_figures(study, ev):
        add(f["file"], f["caption"], "the result")
    for v in variations:
        if v.get("figure"):
            add(v["figure"], f"{v['label']} (a sensitivity analysis, not preregistered)", "a notebook variation, not preregistered",
                base=beside_the_studies(study, "notebooks").parent.parent)
    for e in ev:
        if e["kind"] == "test.run":
            for f in e["data"].get("figures") or []:
                add(f["file"], f.get("shows"), "the simulation study" if e["data"].get("test") == "simulation-study" else f"the test {e['data'].get('test')}")
    start = next((e for e in ev if e["kind"] == "study.started"), None)
    for f in ((start or {}).get("data") or {}).get("exploration_figures") or []:
        add(f["file"], f.get("caption"), "the exploratory analysis of the earlier data")
    return out


def notebook_variations(study: Study, d: int) -> list:
    """Analyses not preregistered: each variation the notebook beside the studies logged (`registered.log_variation`), at the page's
    digits; [] when there is no notebook or it logged none."""
    log = beside_the_studies(study, "notebooks") / "runs.jsonl"
    out = []
    for line in (log.read_text(errors="replace").splitlines() if log.is_file() else []):
        with contextlib.suppress(ValueError):
            e = json.loads(line)
            if e.get("kind") == "variation":
                fig = e.get("figure") if isinstance(e.get("figure"), dict) else None
                f = log.parent / str((fig or {}).get("file") or "")
                out.append({"label": " ".join(str(e.get("label") or "").split()), "values": numbers_at(e.get("values") or {}, d),
                            "note": " ".join(str(e.get("note") or "").split()) or None, "date": dated(e.get("at")),
                            "figure": f"notebooks/{study.d.name}/{fig['file']}" if fig and f.is_file() and sha_file(f) == fig.get("sha256") else None})
    last = {v["label"]: i for i, v in enumerate(out)}  # a variation logged again under its label is the one that stands (0.54.0)
    return [v for i, v in enumerate(out) if last[v["label"]] == i]


WORK_IN_A_PAPER = {"asking the question": "framing the question", "the fit note at intake": "judging how well the question suits AI agents",
                   "choosing the held-out data": "choosing the later data from its metadata", "exploring": "the exploratory analysis",
                   "planning the method and its simulation study": "the method and its simulation study", "reviewing": "reviewing the analysis",
                   "deciding whether it is worth testing": "deciding whether the exploratory result should be tested",
                   "coordinating": "coordinating the steps", "registering the plan": "approving the preregistration",
                   "unblinding the held-out data": "running the preregistered analysis on the later data", "writing the finding": "writing up the result",
                   "signing off": "approving the result", "raising notes and drafting knowledge": "notes for the group's knowledge base",
                   "asking the platform": "checking the approvals on the platform"}


DECIDED_BY_PEOPLE = ("deciding whether it is worth testing",)  # an agent asks and records it; a paper credits the person who decided
ANSWERED_IN_A_PAPER = {"an early answer": "answering the analyst's first questions",
                       "a judgement call": "making the analysis choices of the exploratory analysis"}


def who_did_what(study: Study, factory) -> tuple:
    """(people, agents): who did each kind of work, from the logs, in a paper's words. A person is the name the logs give (without
    its prefix); an agent is its role and the model its caller declared."""
    c = study_contribution(study, Path(factory or FACTORY))
    people, agents = {}, {}
    for r in c["rows"]:
        for w in r["who"]:
            text = w["actor"]
            m = re.match(r"(agent:[\w.-]+) \(an AI agent(?:, the ([\w-]+) role)?, model ([^ ]+) as declared\)", text)
            if m:
                if r["work"] in DECIDED_BY_PEOPLE:  # factory version 0.57.0: the agent asked and recorded; the decision is the person's
                    continue
                agents.setdefault((m.group(2) or m.group(1)[6:], m.group(3)), []).append(WORK_IN_A_PAPER.get(r["work"], r["work"]))
                continue
            name = re.sub(r"^(?:human|platform):", "", text.split(" (")[0].split(", told to")[0])
            for n in [x.strip() for x in name.split(",") if x.strip() and x.strip() != "nobody named"]:
                people.setdefault(n, []).append(WORK_IN_A_PAPER.get(r["work"], r["work"]))
    for d in handoff_decisions(study, study.events()):  # factory version 0.57.0: the scientist's early answers and analysis choices are theirs
        if d.get("told_by") and d["kind"] in ANSWERED_IN_A_PAPER:
            people.setdefault(d["told_by"], []).append(ANSWERED_IN_A_PAPER[d["kind"]])
    order = list(WORK_IN_A_PAPER.values()) + list(ANSWERED_IN_A_PAPER.values())
    in_order = lambda v: sorted(dict.fromkeys(v), key=lambda x: order.index(x) if x in order else len(order))  # noqa: E731
    return ({k: in_order(v) for k, v in people.items()},
            {f"the {k[0]} agent ({k[1]}, as declared)": list(dict.fromkeys(v)) for k, v in agents.items()})


def request_words(study: Study) -> str | None:
    """The question as the scientist asked it: the request's first paragraph after its heading."""
    f = study.d / "request.md"
    if not f.is_file():
        return None
    paras = [" ".join(p.split()) for p in re.split(r"\n\s*\n", f.read_text(errors="replace")) if p.strip() and not p.lstrip().startswith("#")]
    return paras[0] if paras else None


def scientist_reasons(ev: list) -> list:
    """The scientist's own words on why the question is worth testing, as the registration recorded them (the decision's words)."""
    registration = next((e for e in reversed(ev) if e["kind"] == "registration.recorded"), None)
    out = []
    for s in ((registration or {}).get("data") or {}).get("decisions_of") or []:
        m = re.search(r'in their words: "(.*?)"\)', str(s))
        if m:
            out.append(m.group(1))
    return out


def result_page_words(study: Study, ev: list) -> dict:
    """What the result page says in words (its meaning, its caveats and the scientist's own sections), for the evidence lists."""
    f = study.d / RESULT_FILE
    if not result_written(ev) or not f.is_file():
        return {}
    lines = f.read_text(errors="replace").splitlines()
    at = next((i for i, ln in enumerate(lines) if ln.startswith(STANDS)), None)
    means = next((ln for ln in lines[(at or 0) + 1:] if ln.strip() and not ln.startswith(("!", "*", "#"))), None) if at is not None else None
    caveats = [ln[2:] for ln in lines[lines.index(CAVEATS_HEAD) + 1:] if ln.startswith("- ")] if CAVEATS_HEAD in lines else []
    sections, head = {}, None
    for ln in lines:
        if ln.startswith("## "):
            head = ln[3:].strip()
        elif head and ln.strip() and not ln.startswith("*"):
            sections[head] = " ".join(ln.split())
    return {"means": means, "caveats": caveats, "sections": sections}


FETCHED_IN_A_PAPER = {"held-out": "the later data", "working-data": "the earlier data", "simulation-study": "the inputs of the simulation study"}


def fetched_at(plan: dict) -> list:
    """[{commit, what}]: each commit of a data source the plan names in a fetch, with what was fetched there in a paper's words (factory
    version 0.57.1: a row of the identifiers that read only "fetched by the commit" said neither)."""
    got = {}
    for name, t in (plan.get("tests") or {}).items():
        for w in (t.get("fetch") or []) if isinstance(t, dict) else []:
            if re.fullmatch(r"[0-9a-f]{40}", str(w)):
                got.setdefault(str(w), []).append(FETCHED_IN_A_PAPER.get(str(name)) or "the data of " + common.in_paper_words(str(name).replace("_", " ")))
    for r in plan.get("dry_runs") or []:
        for w in [w for st in (r.get("steps") or []) if isinstance(r, dict) for w in st] if isinstance(r, dict) else []:
            if re.fullmatch(r"[0-9a-f]{40}", str(w)):
                got.setdefault(str(w), []).append("the data of a trial run")
    return [{"commit": k, "what": in_a_list(list(dict.fromkeys(v)))} for k, v in got.items()]


def fetch_commits(plan: dict) -> list:
    words = [str(w) for t in (plan.get("tests") or {}).values() if isinstance(t, dict) for w in (t.get("fetch") or [])]
    words += [str(w) for r in plan.get("dry_runs") or [] if isinstance(r, dict) for s in r.get("steps") or [] for w in s]
    return list(dict.fromkeys(w for w in words if re.fullmatch(r"[0-9a-f]{40}", w)))


STANDING_IN_A_PAPER = {  # factory version 0.57.0: how an approval stands, in a manuscript's words (no "you", no factory word)
    "approved and checked": "approved by an author, and the approval was checked on the shared platform",
    "approved on this machine": "approved by an author on their own computer; nobody else has verified that approval",
    "approved on GitHub, not checked": "approved through a merge on GitHub that has not been checked",
    "told the agent": "approved by an author's word to an AI agent, which nothing checks",
    "practice": "typed as a practice run, and approved by nobody",
}


# ---- the unit as a paper prints it (after the referee's report: C in the tool's text, with a degree sign in the authors') -----------
DEGREE_C = re.compile(r"(?<![\w\u00b0.-])C(?= per (?:decade|year|century|month|day|doubling)\b)|(?<=\d )C(?=[\s,.;:)]|$)")


def is_celsius(units) -> bool:
    u = str(units or "").strip()
    return u == "C" or u.startswith("C per")


def with_degrees(v):
    """A text, or every text of a mapping or a list, with a unit written C (0.26 C per decade, in C per decade, 0.05 C) as a paper prints it."""
    if isinstance(v, str):
        return DEGREE_C.sub("\u00b0C", v)
    if isinstance(v, dict):
        return {k: with_degrees(x) for k, x in v.items()}
    return [with_degrees(x) for x in v] if isinstance(v, list) else v


def unit_problems(where: str, text: str, facts: dict) -> list:
    """The writer's words that give a Celsius unit without its degree sign, where the fact sheet's unit has it."""
    units = str(((facts.get("results") or {}).get("estimate") or {}).get("units") or "")
    t = norm(text)
    hits = list(DEGREE_C.finditer(t)) if units.startswith("\u00b0C") else []  # every one of a slot in one message (after the recheck, L4)
    return [f"{where}: " + ", ".join(f"\"{t[max(0, m.start() - 12):m.end() + 12]}\"" for m in hits) + f" give{'s' if len(hits) == 1 else ''} the unit as C: "
            "write it as a paper prints it, with its degree sign, \u00b0C"] if hits else []


# ---- the word preregistered, against how the approval of the plan stands (after the referee's report, finding 7) -----------------------
# A reader takes "preregistered" to mean a public, time-stamped record of the plan. That exists only when the registration is approved
# and checked on the shared platform (or once the authors deposit the plan and say so). Otherwise the tool's own sentences say what is
# true: the plan was fixed and checksummed before the later data were read, and is not deposited where a reader can check.
AS_FIXED = tuple((re.compile(r"(?<![\w-])(?:" + pat + r")(?![\w-])", re.I), says) for pat, says in (
    (r"not preregistered", "not preregistered"),  # an analysis outside the plan is that whatever the plan's standing: left as it is
    (r"approving the preregistration", "approving the analysis plan"), (r"the preregistered analysis plan|the preregistered plan", "the analysis plan fixed in advance"),
    (r"the preregistered analysis", "the planned analysis"), (r"as preregistered", "as fixed in the plan"),
    (r"a preregistered (estimate|test)", r"an \1 fixed in advance"), (r"preregistered", "fixed in advance"),
    (r"the preregistration", "the fixing of the plan"), (r"preregistration", "fixing of the plan")))


def plan_is_public(facts: dict) -> bool:
    """Whether the fact sheet says a public, time-stamped approval of the plan exists (a sheet written before this was recorded: yes)."""
    return ((facts.get("method") or {}).get("preregistration") or {}).get("public", True) is not False


def as_it_stands(text, facts: dict):
    """A sentence of the tool's in the words the plan's standing allows: as written where the approval is public; else with each
    "preregistered" put as what happened (fixed in advance). A mapping or a list is walked."""
    if plan_is_public(facts):
        return text
    if isinstance(text, dict):
        return {k: as_it_stands(x, facts) for k, x in text.items()}
    if isinstance(text, list):
        return [as_it_stands(x, facts) for x in text]
    if not isinstance(text, str):
        return text
    out, at = [], 0
    while at < len(text):  # one pass, the first rule that matches at a place taking it (not preregistered stays)
        hit = min(((m.start(), -len(m.group(0)), m, says) for rx, says in AS_FIXED for m in [rx.search(text, at)] if m), default=None, key=lambda x: x[:2])
        if not hit:
            break
        m, says = hit[2], hit[3]
        new = m.expand(says)
        out.append(text[at:m.start()] + (new[0].upper() + new[1:] if m.group(0)[:1].isupper() else new))
        at = m.end()
    return "".join(out) + text[at:]


def deposit_as_stated(facts: dict, answered: dict | None) -> dict:
    """The fact sheet once the scientist has answered the flag on the word preregistered (after the recheck of 0.57.0, N4). Their answer
    is that the plan is deposited where a reader can check its date; the tool has not checked that, so `public` stays as it was, and
    the sentence for Methods and Open Research give the deposit as the authors state it. The link is still theirs to give."""
    pre, said = (facts.get("method") or {}).get("preregistration") or {}, (answered or {}).get("preregistered")
    if pre.get("public") is False and said:
        pre["deposited_as_stated"] = {"told_by": said.get("told_by"), "said": said.get("said"),
                                      "link": "for the authors to give, at the marked place in Open Research; the tool has not checked the deposit"}
        pre["say"] = str(pre.get("say") or "").replace("the plan has not been deposited where a reader can check that date",
                                                       "the plan is deposited where a reader can check that date, as the authors state")
        pre.pop("do_not_say", None)
    return facts


def registration_public(study: Study, ev: list, factory=None) -> bool:
    """Whether the plan's approval is public and time-stamped: its registration stands approved and checked on the shared platform."""
    reg = study.last("registration.recorded")
    return bool(reg) and str(standing_of(ev, reg, ask_now(study, ev, reg, "registration", factory)) or "").startswith("approved and checked")


def not_in_the_plan(facts: dict) -> list:
    """Each figure and analysis of the paper that was not part of the plan, for Methods to say once (after the referee's report, finding 8)."""
    out = [f"Figure {n} ({f.get('id')}), drawn from {in_a_list(f.get('drawn_from') or ['an analysis made after the plan'])}"
           for n, f in enumerate(facts.get("figures") or [], 1) if f.get("not_preregistered")]
    return out + [f"the sensitivity analysis \"{v['label']}\"" for v in facts.get("sensitivity_not_preregistered") or [] if v.get("label")]


def variation_settings(study: Study, label: str, sha: str | None) -> dict | None:
    """The settings of a simulation a notebook variation ran, for the simulation facts: the single values its output record holds (its
    runs, its seed, its grid), read from the record the notebook logged under this label when it is the record a figure was drawn from."""
    log = beside_the_studies(study, "notebooks") / "runs.jsonl"
    found = None
    for line in (log.read_text(errors="replace").splitlines() if log.is_file() else []):
        with contextlib.suppress(ValueError):
            e = json.loads(line)
            if e.get("kind") == "variation" and norm(e.get("label")) == norm(label) and isinstance(e.get("record"), dict):
                found = e
    f = log.parent / str(((found or {}).get("record") or {}).get("file") or "")
    if not found or not f.is_file() or (sha and sha_file(f) != sha):
        return None
    with contextlib.suppress(OSError, ValueError):
        data = json.loads(f.read_text())
        return {str(k): v for k, v in (data.items() if isinstance(data, dict) else []) if isinstance(v, (int, float, str)) and not isinstance(v, bool)
                and len(str(v)) <= 40}
    return None


def ran_simulations(settings) -> bool:
    """Whether the single values of a variation's output record show that it ran simulations: it holds runs or a seed."""
    return any(re.search(r"(?i)(?:^|_)(?:runs|seeds?)(?:$|_)", str(k)) for k in settings or {})


def figures_drawn_on(study: Study, planned: list | None, facts: dict) -> list:
    """Each figure of the plan that draws on a variation the notebook logged, outside the plan: the figure's number, the variation, its
    date, and whether it ran simulations (`ran_simulations`); the settings of its output record for one that did (after the recheck of
    0.57.0, T1: the single values an analysis recorded are its results, not settings)."""
    out = []
    for n, f in enumerate(planned or [], 1):
        for src_words, src_sha in zip(f.get("drawn_from") or [], f.get("source_shas") or []):
            mm = re.match(r"the notebook's variation \"(.*)\", not preregistered$", str(src_words))
            got = variation_settings(study, mm.group(1), src_sha) if mm else None
            if mm:
                at = next((v.get("date") for v in facts.get("sensitivity_not_preregistered") or [] if norm(v.get("label")) == norm(mm.group(1))), None)
                out.append({"figure": n, "variation": mm.group(1), "date": at, "simulation": ran_simulations(got)}
                           | ({"settings": got} if ran_simulations(got) else {}))
    return out


def both_numbers_flags(words: dict, facts: dict) -> list:
    """Flags: a summary or a paragraph that quotes what a criterion of the simulation study measured and leaves out what an earlier run of
    the same study measured for it (after the referee's report, finding 2: 0.92 quoted alone where the first run gave 0.86)."""
    out = []
    for c in (facts.get("simulation") or {}).get("criteria") or []:
        for slot in ("key_points", "plain_summary", "abstract", "methods", "simulation", "results", "conclusions"):
            text = " ".join(as_list(words.get(slot)))
            nums = [m.group(0) for m in PAGE_NUMBER.finditer(without_marks(text))]
            before = [x["measured"] for x in c.get("earlier") or []]
            if before and c.get("measured") in nums and not any(x in nums for x in before):
                out.append(f"{slot.replace('_', ' ')}: it quotes {c['measured']} for the {c['rate']}, and an earlier run of the same simulation study "
                           f"measured {' and '.join(before)}: give both wherever one is quoted")
    return out


def paper_standing(study: Study, ev: list, factory=None) -> str:
    """How the result stands, in the words of a manuscript's header (factory version 0.57.0; the result page keeps the scientist's words)."""
    sig = study.last("sign-off.recorded")
    act = sig or study.last("registration.recorded")
    if not act:
        return "The analysis plan has not been preregistered."
    s = str(standing_of(ev, act, ask_now(study, ev, act, "sign-off" if sig else "registration", factory)) or "")
    how = next((v for k, v in STANDING_IN_A_PAPER.items() if s.startswith(k)), "not yet confirmed")
    if sig and sig["data"].get("decision") != "signed":
        return "An author declined to approve the result."
    return f"The result was {how}." if sig else f"The result has not been approved yet; the analysis plan was {how}."


def repository_of_record(factory=None) -> str | None:
    """The study's repository on the platform the factory names (owner/name), or None in local mode or practice (factory version 0.57.0)."""
    with contextlib.suppress(Exception):
        for act in acts_declared(Path(factory or FACTORY)).values():
            if isinstance(act, dict) and act.get("repository"):
                return str(act["repository"])
    return None


def paper_facts(study: Study, plan: dict, ev: list, factory=None) -> dict:
    """The fact sheet: what the draft may say, from the record only, every number at the page's digits. Open Research holds what the
    prose never shows (identifiers, seeds, checksums, commits, paths)."""
    fin = [e for e in ev if e["kind"] == "unblinding.finished"]
    if not fin:
        raise Refused("the paper draft is written after the unblinding: there is no result to write yet")
    plan_not_registered(study, ev, "the fact sheet")
    settings = output_settings_of(factory)["paper_draft"]
    venue = dict(common.VENUES[settings["venue"]])
    venue["key"] = settings["venue"]
    venue["class_installed"] = venue["class"] == "article" or bool(shutil.which("kpsewhich") and subprocess.run(
        ["kpsewhich", venue["class"] + ".cls"], capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout.strip())
    hv = unblinding_headline(study, plan, fin)
    d = headline_decimals(hv) if hv else 2
    registration, sig = study.last("registration.recorded"), study.last("sign-off.recorded")
    held = (plan.get("data") or {}).get("held_out") or {}
    w = held.get("window") or {}
    start = next((e for e in ev if e["kind"] == "study.started"), None)
    release = ((start or {}).get("data") or {}).get("release") or {}
    fresh = None
    with contextlib.suppress(Refused):
        fresh = held_out_data_of(study, plan)
    prop = (fresh or {}).get("proposal") or {}
    out_rec = output_record_of(study, fin[-1]["data"].get("output_record"), fin[-1]["data"].get("output_record_sha")) or {}
    rd = fin[-1]["data"].get("release") or {}
    of = estimate_of(plan)
    result = {"estimate": None, "verdict": None}
    if hv:
        result = {"estimate": {"value": rounded(hv["value"], d), "low": rounded(hv["low"], d), "high": rounded(hv["high"], d),
                               "units": hv["units"], "level_percent": int(round(hv["level"] * 100)), "decimals": d,
                               "in_words": headline_words(hv), "of": of}}
    if is_estimate(plan):
        result["verdict"] = "none: a preregistered estimate with its interval, and no decision rule"
    else:
        outcomes = fin[-1]["data"].get("outcomes") or {}
        primary = next((r for r in items_of(plan) if r.get("role") == "primary"), {})
        result["verdict"] = common.outcome_words(outcomes.get(primary.get("id"), "no result"))
        result["decision_rule"] = rule_in_words(plan)
        result["decision_rule_in_a_paper"] = rule_in_a_paper(plan)  # None when a condition names more than the estimate and its interval
    result["output"] = numbers_at(out_rec, d)
    result["design"] = design_facts(study)  # 0.61.0: the registered design, its words for the verdict and the genre it suggests
    if registered_forecast(study):  # 0.62.0: issued, scored, how it fell; one forecast cannot show skill (no key for another plan)
        result["forecast"] = forecast_facts(study, plan, ev)
    result["rivals"] = rival_facts(study, plan, ev)  # 0.60.0: each rival with the result page's line, which the paper repeats and never strengthens
    cites = paper_citations(study, plan)
    people, agents = who_did_what(study, factory)
    page = result_page_words(study, ev)
    variations = notebook_variations(study, d)
    figs = figure_candidates(study, plan, ev, variations)
    sim = simulation_facts(study, plan, ev, d)
    smallest = [{"rule": r.get("id"), "value": r.get("difference_that_matters")} for r in plan.get("rules") or []
                if isinstance(r, dict) and r.get("difference_that_matters") is not None]
    facts = {
        "says": "The fact sheet of a paper draft, written by sf.py paper-draft from the study's record. The analyst writes the "
                "prose from it; every number in the prose is one this sheet holds (Open Research apart). Do not edit it.",
        "study": plan["study"], "written": now()[:10],
        "stamp": f"DRAFT, written from the study's record on {date_in_words(now()[:10])}; not a finding and not for submission. "
                 f"{paper_standing(study, ev, factory)}",
        "venue": venue, "writing_sample": settings["writing_sample"],
        "style_guide": "factory/agents/writer/skills/draft-from-facts/SKILL.md, the section The style guide",
        "question": {"as_asked": request_words(study), "as_preregistered": " ".join(str(plan.get("question") or "").split()),
                     "quantity": " ".join(str(plan.get("quantity_estimated") or "").split()) or None,
                     "estimates": [" ".join(str(r.get("statement") or "").split()) for r in items_of(plan) if r.get("statement")],
                     "smallest_effect_of_interest": smallest or None,
                     "what_it_can_show": " ".join(str(plan.get("what_this_can_show") or "").split()) or None,
                     "what_would_overturn_it": " ".join(str(plan.get("overturn") or "").split()) or None,
                     "the_scientist's_reasons": scientist_reasons(ev),
                     "what_the_model_may_already_know": " ".join(str(plan.get("model_may_already_know") or "").split()) or None},
        "data": {"earlier": " ".join(str((plan.get("data") or {}).get("working") or "").split()) or None,
                 "later": {"window": {"start": dated(w.get("start")), "end": dated(w.get("end"))} if w else None,
                           "what": " ".join(str(prop.get("what") or "").split()) or None,
                           "kind": prop.get("kind_in_words"), "values": held.get("withheld_values"),
                           "why_this_window": " ".join(str(held.get("why_this_window") or "").split()) or None,
                           "metadata": held.get("observation_metadata"),
                           "metadata_note": " ".join(str(held.get("metadata_note") or "").split()) or None,
                           "first": dated(rd.get("first")), "last": dated(rd.get("last")), "periods_read": rd.get("dates_read"),
                           "release_expected": dated(release.get("expected_on")), "cut_off": dated(release.get("cut_off")),
                           "what_would_make_it_unfair": " ".join(str(prop.get("what_would_make_it_unfair") or "").split()) or None,
                           "caution": " ".join(str(prop.get("caution") or "").split()) or None},
                 "independence": " ".join(str(plan.get("independence") or "").split()) or None,
                 "handling": {k: " ".join(str(v).split()) for k, v in (plan.get("planned_handling") or {}).items()} or None},
        "method": {"kind": "a preregistered estimate" if is_estimate(plan) else "a preregistered test with a decision rule",
                   "preregistered": dated(registration["at"]) if registration else None, "analysed_once": dated(fin[-1]["at"]),
                   "analyses_allowed": plan.get("unblindings_allowed"), "limitations": [" ".join(str(x).split()) for x in plan.get("limitations") or []]},
        "simulation": sim,
        "results": result,
        "the_result_in_words": page or None,
        "decisions_and_judgement_calls": handoff_decisions(study, ev),  # the analyst's hand-off to the writer (factory version 0.54.0)
        "exploration_found": exploration_found(study, ev, plan),  # factory version 0.58.0: the preliminary result as recorded, beside the plan
        "sensitivity_not_preregistered": variations,
        "next_test": {k: " ".join(str(v).split()) for k, v in (plan.get("scheduled_retest") or {}).items()} or None,
        "figures": figs,
        "citations": cites,
        "literature": literature_read(study_library(study)),  # how much of each work was read, as whoever found it said (the review's M2)
        "contributions": {"people": people, "ai_agents": agents, "models_at_registration": models_at_registration(study, agents),
                          "review_not_independent": review_independence(study, ev)[0], "reviews": review_independence(study, ev)[1]},
        "open_research": {
            "study": plan["study"], "definition": (registration or {}).get("data", {}).get("definition", {}).get("version") if registration else None,
            "preregistration": {"date": dated(registration["at"]) if registration else None, "plan_sha256": (registration or {}).get("data", {}).get("plan_sha"),
                                "how_it_stands": paper_standing(study, ev, factory)},
            "repository": repository_of_record(factory),
            "code": {k: v for k, v in ((registration or {}).get("data", {}).get("code") or {}).items() if not k.startswith("(")},
            "data": {"later_file": fin[-1]["data"].get("data"), "later_sha256": fin[-1]["data"].get("data_sha"), "fetched_by_commit": fetch_commits(plan),
                     "fetched": fetched_at(plan)},
            "seed": study_seed(ev),
            "output_records": {e["data"].get("test") or e["data"].get("id") or e["kind"]: e["data"].get("output_record_sha") for e in ev
                               if e["kind"] in ("test.run", "unblinding.finished") and e["data"].get("output_record_sha")},
            "log_head": f"{ev[-1]['seq']}:{ev[-1]['hash']}", "signed_off": bool(sig and sig["data"].get("decision") == "signed"),
            "notebook": f"notebooks/{study.d.name}" if beside_the_studies(study, "notebooks").is_dir() else None},
    }
    public = registration_public(study, ev, factory)
    when = facts["method"]["preregistered"]["in_words"] if facts["method"].get("preregistered") else None
    if not public:  # the tool's own words for the plan follow its standing (the referee's finding 7)
        for k in ("method", "results", "simulation", "contributions"):
            if facts.get(k):
                facts[k] = as_it_stands(facts[k], {"method": {"preregistration": {"public": False}}})
    facts["method"]["preregistration"] = {"public": True, "say": f"The plan, its code and the data were preregistered{' on ' + when if when else ''}."} if public else {
        "public": False,
        "say": (f"The plan, its code and the data were fixed and checksummed{' on ' + when if when else ''}, before the later data were read; the plan has not "
                "been deposited where a reader can check that date."),
        "do_not_say": "preregistered, in the title, the key points or the abstract: no public, time-stamped approval of the plan exists yet ("
                      + paper_standing(study, ev, factory) + ")"}
    if hv and is_celsius(hv.get("units")):  # the unit as a paper prints it, wherever the tool writes it; your own words stay as you said them
        for k in ("data", "method", "simulation", "results", "the_result_in_words", "sensitivity_not_preregistered", "next_test"):
            facts[k] = with_degrees(facts.get(k))
        facts["question"] = {k: (v if k in ("as_asked", "the_scientist's_reasons") else with_degrees(v)) for k, v in facts["question"].items()}
    facts["dates_in_words"] = dates_in(facts)
    return facts


def dates_in(facts: dict) -> dict:
    """Every date the fact sheet's words give as 2017-01-21 or 2017-01, with how a paper writes it (21 January 2017), Open Research apart."""
    found = {}

    def walk(v, key=""):
        if key == "open_research":
            return
        if isinstance(v, dict):
            for k, x in v.items():
                walk(x, str(k))
        elif isinstance(v, list):
            for x in v:
                walk(x, key)
        elif isinstance(v, str):
            for m in re.finditer(r"(?<![\d-])\d{4}-\d{2}(?:-\d{2})?(?![\d-])", v):
                w = date_in_words(m.group(0))
                if w:
                    found[m.group(0)] = w
    walk(facts)
    return dict(sorted(found.items()))


HEADLINE_SLOTS = ("results", "abstract", "plain_summary")  # with the key points: where the result is told, and an exploration's numbers are not


def without_exploration(facts: dict) -> dict:
    """The fact sheet without what the exploratory study found and what the scientist was shown at each call (factory version 0.58.0)."""
    return {**{k: v for k, v in facts.items() if k != "exploration_found"},
            "decisions_and_judgement_calls": [{k: v for k, v in d.items() if k != "what_they_were_shown"} for d in facts.get("decisions_and_judgement_calls") or []
                                              if isinstance(d, dict)]}


def fact_numbers(facts) -> list:
    """Every number token the fact sheet holds as the prose may give it, Open Research, the stamp and the venue apart."""
    out = []

    def walk(v, key=""):
        if key in ("open_research", "stamp", "venue", "says", "style_guide", "writing_sample", "file", "dest", "figure", "from", "id", "key", "link", "log_head", "shape",
                   "readings", "how_the_results_divide", "from_readings"):  # 0.59.0: a work's number is the prose's only from a passage of the library
            return
        if isinstance(v, dict):
            for k, x in v.items():
                walk(x, str(k))
        elif isinstance(v, list):
            for x in v:
                walk(x, key)
        elif isinstance(v, bool) or v is None:
            return
        elif isinstance(v, (int, float)):
            out.append(str(v))
        else:
            out.extend(m.group(0) for m in PAGE_NUMBER.finditer(str(v)))
            out.extend(str(d) for _, d in bracketed_uncertainties(v))  # a passage's 0.27(3) holds 0.03 too (after the recheck, T2)
    walk(facts)
    return out


# ---- the checks of the agent's prose ----------------------------------------------------------------------------------------
MARK_PAREN = re.compile(r"\[(@[\w:-]+(?:\s*;\s*@[\w:-]+)*)\]")
MARK_TEXT = re.compile(r"(?<![\w\[@;])@([\w:-]+)")
# The ways a paper names its figures, in one pattern (after the review of 0.57.0, M8): Figure, Figures, Fig, Fig., Figs., any case, a space
# or none; a letter or a letter in brackets after the number (2a, 2(a)); a list with a comma, and, & or a serial comma; a range with to, a
# hyphen or a dash. `figure_numbers` reads which figures a text names; FIGURE_REF takes a reference out before the numbers are counted.
FIGURE_NUMBER = r"S?\d{1,2}(?!\d)(?!\.\d)(?:[a-z](?:,\s?[a-z]\b)*)?(?:\([a-z]\))?"  # 1, 1a, 1a,b, 1(a)
FIGURE_NAMED = re.compile(r"(?i:(?<![\w.])(?:Figures?|Figs?\.?)\s*(" + FIGURE_NUMBER + r")((?:\s*(?:,\s*and|,\s*&|,|and|&|to|-|\u2013|\u2014)\s*" + FIGURE_NUMBER + r")*))")
FIGURE_REF = re.compile(r"\b(?:Tables?|Sections?|Supplement)\s+S?\d+(?:\s*(?:,|and|to)\s*S?\d+)*|" + FIGURE_NAMED.pattern)
# another work's figure: Figure 2 (Ruiz, 2020), Figure 2 [@key], Figure 2 of Foster and Rahmstorf (2011), Figure 2 in Ruiz, 2020. A month is
# no author, and an author's year stands in parentheses or after a comma (after the recheck of 0.57.0, L5: Figure 2 in January 2017).
ANOTHER_WORKS = re.compile(r"\s*(?:\((?:[A-Z][^()]*,\s*)?(?:1[5-9]|20)\d\d[a-z]?\)|\[@|(?:of|in|from)\s+(?:@|(?!(?:" + "|".join(MONTHS) + r")\b)"
                           r"[A-Z][\w'\u00c0-\u024f-]+(?:\s+et al\.?|\s+(?:and|&)\s+[A-Z][\w'\u00c0-\u024f-]+)?(?:,\s*|\s*\()(?:1[5-9]|20)\d\d))")


def figure_numbers(text: str, count: int | None = None) -> set:
    """The figures of this paper a text names. A number above `count` (the paper's figures) is no figure, and ends a list (Figure 1, 2015 to
    2020 names Figure 1); a figure of the Supporting Information (Figure S2) and a figure of another work (their Figure 2; Figure 2 of Foster
    and Rahmstorf (2011); Figure 2 (Ruiz, 2020)) are not this paper's."""
    out, text = set(), str(text or "")
    for m in FIGURE_NAMED.finditer(text):
        if re.search(r"(?i)\b(?:their|his|her)\s+$", text[:m.start()]) or ANOTHER_WORKS.match(text, m.end()):
            continue
        last = None
        for sep, tok in [("", m.group(1))] + re.findall(r"(,\s*and|,\s*&|,|and|&|to|-|\u2013|\u2014)\s*(" + FIGURE_NUMBER + ")", m.group(2), flags=re.I):
            if tok[:1] in "sS":
                break
            n = int(re.match(r"\d+", tok).group(0))
            if n < 1 or (count is not None and n > count):
                break
            out.update(range(last + 1, n + 1) if last is not None and sep.lower() in ("to", "-", "\u2013", "\u2014") and n > last else [n])
            last = n
    return out
IDENTIFIER = re.compile(r"\b[A-Z]{2,}(?:-[A-Z0-9]+)+\b|\b(?:agent|human|platform):[\w.-]*|\b[0-9a-f]{12,}\b")
FILE_NAME = re.compile(r"`|\b[\w.-]+\.(?:py|jsonl?|ya?ml|csv|md|tex|bib|png|svg|pdf)\b|(?:[\w.-]+/){2,}")
LABEL = re.compile(r"^\s*[A-Z][\w ,'()/-]{0,48}:\s")
CITE_LIST = re.compile(r"(?:\[@[\w:;@\s-]+\]|(?<![\w\[])@[\w:-]+)(?:[\s,;]|and)+(?:\[@[\w:;@\s-]+\]|(?<![\w\[])@[\w:-]+)")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z])")


def without_marks(text: str) -> str:
    return MARK_TEXT.sub("", MARK_PAREN.sub("", str(text or "")))


def number_backed(token: str, facts_tokens: list) -> bool:
    """A number in the prose is one the fact sheet holds, at its digits or fewer (0.26 as 0.26 or 0.3, never 0.255); a whole
    number exactly. The sign is the prose's: a fall of 0.13 is the interval's -0.13."""
    t = token.replace("\u2212", "-").lstrip("-").replace(",", "")
    dec = len(t.partition(".")[2])
    v = float(t)
    for f in facts_tokens:
        f = f.replace("\u2212", "-").lstrip("-").replace(",", "")
        try:
            fv = float(f)
        except ValueError:
            continue
        fdec = len(f.partition(".")[2])
        if dec == 0 and fv == v:
            return True
        if dec and fdec >= dec and abs(float(rounded(fv, dec)) - v) < 10 ** -(dec + 3):  # the one rule: half up on the number as recorded
            return True
    return False


def prose_problems(name: str, text: str, keys: set, facts_tokens: list) -> list:
    """Why one slot's prose is not a paper's, in words: a word a journal does not use, a number the fact sheet lacks, an identifier,
    a file name, a labelled field, a colon chain, a citation key unknown, bare or standing alone."""
    p, text = [], " ".join(str(text or "").split())
    for w, instead in common.factory_words_in(without_marks(text)):
        p.append(f"{name}: \"{w}\" is the record's word, not a paper's ({instead})")
    for k in [k for m in MARK_PAREN.finditer(text) for k in re.findall(r"@([\w:-]+)", m.group(1))] + MARK_TEXT.findall(MARK_PAREN.sub("", text)):
        if k not in keys:
            p.append(f"{name}: @{k} names no entry of the study's library (cite only what it holds; a work enters it through "
                     "`sf.py library add`, and a retracted one is not cited)")
    bare = [k for k in keys if re.search(r"\[" + re.escape(k) + r"\]|\\cite[tp]?\{[^}]*" + re.escape(k), text)]
    if bare:
        p.append(f"{name}: a citation key stands bare ({', '.join(bare)}): cite as [@key] or @key inside a sentence")
    body = FIGURE_REF.sub("", without_marks(text))
    for m in IDENTIFIER.finditer(body):
        p.append(f"{name}: \"{m.group(0)}\" is an identifier or checksum of the record; it belongs in Open Research")
    for m in FILE_NAME.finditer(body):
        p.append(f"{name}: \"{m.group(0)}\" is a file name, a path or code; it belongs in Open Research")
    loose = [m.group(0) for m in PAGE_NUMBER.finditer(body) if not number_backed(m.group(0), facts_tokens)]
    if loose:
        p.append(f"{name}: numbers the fact sheet does not hold: {', '.join(dict.fromkeys(loose))} (a number in the prose is one "
                 "the fact sheet holds, at its digits or fewer; a seed or a checksum goes in Open Research)")
    for s in SENTENCE_END.split(text):
        plain = without_marks(s)
        if LABEL.match(plain):
            p.append(f"{name}: \"{plain[:50]}\" opens with a label and a colon: say it in a sentence")
        if plain.count(":") >= 2:
            p.append(f"{name}: \"{plain[:50]}\" chains colons: one sentence says one thing")
        if CITE_LIST.search(s) or ((MARK_PAREN.search(s) or MARK_TEXT.search(s)) and not re.search(r"[A-Za-z]{2,}", plain)):
            p.append(f"{name}: \"{s[:50]}\" lists citations: cite each work inside the sentence that uses it")
    return p


def as_list(v) -> list:
    return [str(x) for x in v] if isinstance(v, list) else ([] if v in (None, "") else [str(v)])


SUPPLEMENT_SLOTS = ("simulation", "from_test_to_estimate", "sensitivity")  # with a genre, these go to the Supporting Information


def body_words(words: dict, genre=None) -> int:
    """The words of the writer's slots in the main text. With a genre the simulation study, how a test became an estimate and the
    sensitivity analyses are in the Supporting Information, which a journal does not count (factory version 0.58.0, T17: an answer to a
    referee in S2 to S4 cost words in the letter)."""
    return sum(common.counted_words(without_marks(words.get(k) or "")) for k in BODY_SLOTS if not (genre and k in SUPPLEMENT_SLOTS))


def keys_cited(words: dict) -> set:
    """Every citation key the words file cites, in any slot, key points and captions included."""
    parts = [x for k in PAPER_SLOTS if k not in ("figures", "captions") for x in as_list(words.get(k))]
    if isinstance(words.get("captions"), dict):
        parts += [str(v) for v in words["captions"].values()]
    text = " ".join(parts)
    return {k for m in MARK_PAREN.finditer(text) for k in re.findall(r"@([\w:-]+)", m.group(1))} | set(MARK_TEXT.findall(MARK_PAREN.sub("", text)))


def paper_words_problems(words, facts: dict, entries: list | None = None, yours: set = frozenset()) -> list:
    """Why the agent's words file is not a draft the tool can assemble: slots unknown or missing, prose a paper would not print, the
    venue's lengths, figures the fact sheet does not hold. `yours`: the units of the scientist's own versions; a paragraph of the words
    that is one of them is theirs, and the copied-passage check leaves it to the flag they get (after the recheck of 0.57.0, N2)."""
    if not isinstance(words, dict):
        return ["the words file is a mapping of the draft's slots: " + ", ".join(PAPER_SLOTS)]
    venue, p = facts["venue"], []
    fr = facts.get("from_readings") or {}
    for k in words:
        if k in READING_SLOTS and not (fr.get("on") and fr.get("ready")):  # factory version 0.59.0: drafted only from the readings, and only where the setting allows
            p.append(f"`{k}` is the scientist's to write (the setting outputs.paper_draft.draft_from_readings is off): the draft marks it for you to "
                     "write, and the notes for the authors hold its evidence" if fr and not fr.get("on") else
                     f"`{k}` is the scientist's to write until the works are read: the writer drafts it only from the accepted reading notes and the "
                     "paragraph on how the published results divide of the last run of the routine read-the-works, and there are no reading notes with "
                     "such a paragraph for this draft (or no run was started: the routine runs only when the scientist or the coordinating agent chooses it, `sf.py routine "
                     "start read-the-works`). Until then the draft marks the section for the scientist to write, with its evidence in the notes for the authors")
        elif k not in PAPER_SLOTS:
            p.append(f"`{k}` is not a slot of the draft (its slots: {', '.join(PAPER_SLOTS)})")
    need = ["title", "abstract", "data", "methods", "results", "conclusions"] + (["simulation"] if facts.get("simulation") else [])
    need += ["from_test_to_estimate"] if (facts.get("simulation") or {}).get("became_an_estimate") else []
    need += ["key_points"] if venue["key_points"] else []
    need += ["plain_summary"] if venue["plain_summary"] else []
    for k in need:
        if not str(words.get(k) or "").strip():
            p.append(f"`{k}` is missing: the record supports this part of the outline, so the draft has it")
    if words.get("from_test_to_estimate") and not (facts.get("simulation") or {}).get("became_an_estimate"):
        p.append("`from_test_to_estimate`: the record shows no test that became an estimate, so the draft has no such section")
    keys = {c["key"] for c in facts.get("citations") or []}
    tokens = fact_numbers(facts)
    # the review of 0.58.0, L4: the exploratory study's numbers are for telling what prompted the study (Methods, the Introduction's
    # evidence), not for the result's own places
    headline = fact_numbers(without_exploration(facts))
    for k in PROSE_SLOTS:
        if words.get(k):
            p += prose_problems(k, str(words[k]), keys, headline if k in HEADLINE_SLOTS else tokens) + unit_problems(k, str(words[k]), facts)
    cited = keys_cited(words)
    texts = [(k, x) for k in PAPER_SLOTS if k not in ("figures", "captions") for x in as_list(words.get(k))]
    texts += [(f"the caption of {k}", str(v)) for k, v in (words.get("captions") or {}).items()] if isinstance(words.get("captions"), dict) else []
    for slot, x in texts:  # an author and year, a DOI or an arXiv id that names no entry of the study's library (0.53.0)
        for u in works_cited_in(x, entries if entries is not None else [])[1]:
            if not u.startswith("@"):
                p.append(f"{slot}: {u} names no entry of the study's library (cite only what it holds, by its key; a work enters through `sf.py library add`)")
        for para in paragraphs(x):  # after the referee's report: a passage's own sentence is quoted, or said in other words
            as_set = norm(cite_md(para, {c["key"]: c for c in facts.get("citations") or []})) if yours else ""
            if not {as_set, "- " + as_set, "# " + as_set} & set(yours):
                p += copied_problems(slot, para, entries or [], "refuse")  # a shorter run is a flag at the draft (`copied_word_flags`)
    for c in facts.get("citations") or []:  # factory version 0.53.0: a work the analysis relied on appears in the paper
        if c.get("role") in RELIED_ON and c["key"] not in cited:
            p.append(f"@{c['key']} ({c['in_a_sentence']}) is a work the analysis relied on (role {c['role']}): cite it, in {c['goes_in']}, "
                     f"saying {c['must_say']}")
    kp = as_list(words.get("key_points"))
    for i, x in enumerate(kp, 1):
        p += prose_problems(f"key point {i}", x, keys, headline) + unit_problems(f"key point {i}", x, facts)
        if len(x) > venue["key_point_chars"]:
            p.append(f"key point {i} takes {len(x)} characters, and {venue['name']} allows {venue['key_point_chars']}")
    if venue["key_points"] and len(kp) > venue["key_points"]:
        p.append(f"there are {len(kp)} key points, and {venue['name']} allows {venue['key_points']}")
    if not venue["key_points"] and kp:
        p.append(f"{venue['name']} has no key points: leave them out")
    ids = {f["id"]: f for f in facts.get("figures") or []}
    planned = bool(facts.get("figure_plan"))
    if planned:  # factory version 0.54.0: the figures are the approved plan's, in its order
        chosen = [f["id"] for f in facts["figures"]]
        if "figures" in words and as_list(words["figures"]) != chosen:
            p.append(f"`figures`: the figures are the approved plan's, in its order ({', '.join(chosen)}); a change of plan is the scientist's to approve")
    else:
        chosen = as_list(words.get("figures")) if "figures" in words else [f["id"] for f in facts.get("figures") or []][:venue["figures"] or 3]
    for f in chosen:
        if f not in ids:
            p.append(f"`figures`: {f} is no figure the fact sheet holds (its figures: {', '.join(ids) or 'none'})")
    if venue["figures"] is not None and len(chosen) > venue["figures"]:
        p.append(f"`figures` names {len(chosen)}, and {venue['name']} allows {venue['figures']}")
    caps = words.get("captions") or {}
    if not isinstance(caps, dict):
        p.append("`captions` is a mapping of a figure's id to its caption")
        caps = {}
    for f in chosen:
        if f in ids:
            p += prose_problems(f"the caption of {f}", str(caps.get(f) or ids[f]["caption"]), keys, tokens)
            p += unit_problems(f"the caption of {f}", str(caps.get(f) or ids[f]["caption"]), facts)
    for k in caps:
        if k not in chosen:
            p.append(f"`captions`: {k} is not a figure the draft shows")
    if venue["abstract"] and common.counted_words(without_marks(words.get("abstract") or "")) > venue["abstract"]:
        p.append(f"the abstract takes {common.counted_words(without_marks(words['abstract']))} words, and {venue['name']} allows {venue['abstract']}")
    if words.get("plain_summary") and common.counted_words(words["plain_summary"]) > venue["plain_summary_words"]:
        p.append(f"the plain-language summary takes {common.counted_words(words['plain_summary'])} words, and {venue['name']} allows "
                 f"{venue['plain_summary_words']}")
    n = body_words(words, facts.get("genre")) + sum(common.counted_words(str(caps.get(f) or ids[f]["caption"])) for f in chosen if f in ids)
    if venue["words"] is not None and n > venue["words"]:
        p.append(f"the sections written take {n} words, and {venue['name']} allows {venue['words']} in all, the Introduction and Discussion included"
                 + (" (the Supporting Information is not counted)" if facts.get("genre") else ""))
    if venue["units"] is not None:
        units = (n + common.counted_words(without_marks(words.get("abstract") or ""))) / 500 + len(chosen)
        if units > venue["units"]:
            p.append(f"the draft takes {units:.1f} publication units (500 words or one figure each), and {venue['name']} allows {venue['units']}")
    p += plan_and_genre_problems(words, facts, chosen, caps, n)
    for f in chosen:  # factory version 0.57.0: a caption stands on its own, and is short
        if f in ids:
            p += caption_problems(f"the caption of {f}", str(caps.get(f) or ids[f]["caption"]))
            if ids[f].get("no_interval_for") and not NO_INTERVAL_SAID.search(str(caps.get(f) or ids[f]["caption"])):  # the referee's finding 1
                p.append(f"the caption of {f}: the figure sets {in_a_list(ids[f]['no_interval_for'])} beside a published value with no interval, because "
                         "no output record holds one: its caption says that no interval is shown for it")
    # factory version 0.54.0: the referee's main complaint, the same thing said again and again, in the body; the title, the key points,
    # the abstract and the plain-language summary stand alone by convention and may repeat the result
    texts = [(k.replace("_", " "), str(words.get(k) or "")) for k in BODY_SLOTS] + [(f"the caption of {k}", str(v)) for k, v in caps.items()]
    p += phrase_repeats(texts) + near_repeats(texts)
    return p


# ---- factory version 0.57.0: a paper, not a record put into paragraphs -------------------------------------------------------------
CAPTION_WORDS = 60  # a caption says what the figure shows, its marks and its source, in a few sentences; the argument is in the text
CAPTION_LEANS = re.compile(r"(?i)\b(?:see (?:the )?(?:text|main text|section)|(?:described|shown|given|discussed) (?:above|below|in the text)|as above|as below)\b")
# after the review of 0.57.0 (M3): a field is known by its name, the names the fact sheet and the output records hold (`leak_names`), never
# by its shape: a model's symbol (y_t), a variable (air_temperature), a package (scikit_learn) or a host name (data.giss.nasa.gov) is prose
NAME_TOKEN = re.compile(r"(?<![\w/.\\@-])[A-Za-z_]\w*(?:\.[A-Za-z_][\w-]*)*(?![\w/-])")
NOT_PROSE = re.compile(r"`[^`\n]*`|\$\$.*?\$\$|(?<![\\\w])\$[^$\n]+\$(?!\w)|\\\(.*?\\\)|\\\[.*?\\\]", re.S)  # a code span, math: not read
# a tool's message or an error's text, in the forms known (L6: an HTTP error as Python prints it, an exception's name, a failed certificate,
# the tool's own refusal, in its own form at the end of a text, so that "Nothing was recorded at the buoy" is prose); "approved by you" ends at the word, so "approved by your institution" is prose, and a sensor's connection may time out
TOOL_TEXT = re.compile(r"(?i)tunnel connection failed|\b40[0-9] (?:forbidden|not found|proxy)|\bHTTP Error \d{3}|agent proxy|proxy authentication|"
                       r"traceback \(most recent|\[errno|urlopen error|connection (?:refused|reset by peer)|name or service not known|"
                       r"certificate verify failed|(?-i:\b[A-Z]\w*(?:Error|Exception)\b)|nothing was (?:written|recorded|added)\.?\s*$|could not be asked now|"
                       r"\bsf\.py\b|\bexplore\.py\b|\bcite (?:it )?as \[@|\(role (?:method|data|comparison|context|contradicts|background)[:;)]|"
                       r"to be written by the writer from|\bfacts\.yaml\b|\bwords-template\b|approved by you\b|on this machine \(local\)")
RAW_KEY = re.compile(r"(?<![\w@])@([a-z][\w:-]*\d{4}[a-z]?)\b")
LINKS = re.compile(r"<https?://[^>]*>|https?://\S+|\\url\{[^}]*\}")


def caption_problems(where: str, caption: str) -> list:
    """A caption a reader can take in alone, next to its figure: at most CAPTION_WORDS words, and none that sends the reader elsewhere."""
    c, p = without_marks(caption), []
    n = common.counted_words(c)
    if n > CAPTION_WORDS:
        p.append(f"{where} takes {n} words: a caption says what the figure shows, its marks and their source in at most {CAPTION_WORDS}; "
                 "the argument belongs to the paragraph before it")
    m = CAPTION_LEANS.search(c)
    if m:
        p.append(f"{where} sends the reader elsewhere (\"{m.group(0)}\"): a caption stands on its own")
    return p


FRONT_HEADINGS = ("Key Points", "Plain Language Summary", "Abstract")


def figure_order_problems(blocks: list) -> list:
    """Every figure is referred to in the body's text before it appears (the abstract and the key points apart): the reader meets the
    paragraph, then its figure. The body starts at the first heading after the abstract, whether it carries a number or not (after the
    review of 0.57.0, M8: your own headings may carry none)."""
    seen, body, p = [], False, []
    count = sum(1 for kind, _ in blocks if kind == "figure")
    for kind, x in blocks:
        if kind == "h1" or (kind == "h" and str(x).strip() not in FRONT_HEADINGS):
            body = True
        if not body:
            continue
        if kind in ("p", "list", "note"):
            seen += [str(t) for t in (x if isinstance(x, list) else [x])]
        elif kind == "figure" and not any(figure_mentioned(x["n"], t, count) for t in seen):
            p.append(f"Figure {x['n']} appears before any text refers to it: the paragraph that discusses it names it (Figure {x['n']}) and comes first")
    return p


def leak_names(facts: dict, records: list = ()) -> dict:
    """The names a draft never prints: every key of the fact sheet and of the study's output records that holds an underscore (`keys`), and
    every run of two or more keys along a path of theirs (`paths`: results.estimate, gain.ci_low). A key that is no name (a case's label
    such as "0.05 warm end") is not one."""
    keys, runs = set(), set()

    def walk(v, at):
        if isinstance(v, dict):
            for k, x in v.items():
                segs = [seg for seg in str(k).split(".") if seg]  # the flat keys of an output record's numbers are dotted paths themselves
                if segs and all(re.fullmatch(r"[A-Za-z_][\w-]*", seg) for seg in segs):
                    now = at + tuple(segs)
                    keys.update(seg for seg in segs if "_" in seg)
                    for n in range(2, min(len(now), 6) + 1):
                        runs.add(now[-n:])
                        runs.update(now[i:i + n] for i in range(max(0, len(now) - len(segs) - n + 1), len(now) - n + 1))
                    walk(x, now)
                else:
                    walk(x, at)
        elif isinstance(v, list):
            for x in v:
                walk(x, at)
    for doc in [facts, *records]:
        walk(doc or {}, ())
    return {"keys": keys, "paths": runs}


def study_records(study: Study) -> list:
    """The study's output records as the log holds them, read for their names (a record that cannot be read is left out)."""
    out = []
    with contextlib.suppress(Refused, OSError, ValueError, TypeError, KeyError):
        for rel in study_output_records(study, study.plan(), study.events()):
            with contextlib.suppress(OSError, ValueError):
                out.append(json.loads((study.d / rel).read_text()))
    return out


def field_names_in(text: str, names: dict | None) -> list:
    """The names of fields a text shows: a word with an underscore that is a key the fact sheet or an output record holds, or a dotted path
    that runs along one of theirs."""
    if not names:
        return []
    out = []
    for m in NAME_TOKEN.finditer(text):
        tok = m.group(0).rstrip(".")
        if "." in tok:
            if tuple(tok.split(".")) in names["paths"]:
                out.append(tok)
        elif "_" in tok and tok in names["keys"]:
            out.append(tok)
    return out


def tex_only_leaks(tex_text: str, md: str, keys=(), names: dict | None = None) -> list:
    """What the LaTeX of a draft shows that a paper never prints and draft.md does not show (after the review of 0.57.0, M4: a message the
    tool set in a figure's place was in the PDF and in no file the check read). The tables are left out, as in draft.md."""
    body = re.sub(r"\\begin\{tabular\}.*?\\end\{tabular\}", " ", str(tex_text or ""), flags=re.S)
    in_md = {h for _, _, hits in leak_hits(md, keys, names, every=True) for h in hits}
    return list(dict.fromkeys(h for _, _, hits in leak_hits(tex_as_blocks(body), keys, names, every=True) for h in hits if h not in in_md))


def leak_hits(md: str, keys=(), names: dict | None = None, every: bool = False) -> list:
    """[(section, the unit's text, what it shows that a paper never prints)] for a draft's Markdown; `every` reads the authors line and
    the References too (for comparing a LaTeX file with its Markdown)."""
    out, keys = [], set(keys or ())
    for u in md_units(md):
        t = u["text"]
        if (not every and (u["kind"] == "authors" or u["section"] == "References")) or (u["section"] == "Supporting Information" and t.lstrip().startswith("|")):
            continue
        plain = NOT_PROSE.sub(" ", LINKS.sub(" ", t))
        hits = (field_names_in(plain, names) + [m.group(0) for m in TOOL_TEXT.finditer(plain)]
                + [m.group(0) for m in RAW_KEY.finditer(plain) if m.group(1) not in keys])
        if hits:
            out.append((u["section"], t, list(dict.fromkeys(hits))))
    return out


def leak_problems(md: str, keys=(), names: dict | None = None) -> list:
    """What a paper never prints (factory version 0.57.0): a field of the fact sheet or of an output record by its name (`names`, from
    `leak_names`), a tool's message, an error's text, a citation key left raw that the study's library does not hold (`keys`: a key it
    holds, in your text, is how a draft cites and is set as the citation), the factory's words for the scientist. Read in every unit of
    draft.md, links, code spans and math taken out; the authors line, the References (a work's title is the work's) and the tables of the
    Supporting Information, where the record's own names and checksums are kept, apart."""
    return [f"{section or 'the head'}: \"{norm(t)[:60]}\" shows {', '.join(hits)}, which a paper never prints "
            "(a field's name, a tool's message, an error or a raw citation key); say it in words, or leave it to the notes for the authors"
            for section, t, hits in leak_hits(md, keys, names)]


def entry_kind(e: dict) -> str:
    """The kind of work an entry is, for the genre's expectations: as found (`library find`), else from its role."""
    k = (e.get("found") or {}).get("kind")
    return k if k in LITERATURE_KINDS else ROLE_KIND.get((e.get("role") or {}).get("is"), "other")


PRODUCT_SMALL_WORDS = {"the", "a", "of", "dataset", "data", "product", "version", "release"}


def product_family(name) -> set:
    """The words of a product's name, its version apart: HadCRUT5 and HadCRUT4 are hadcrut; GISTEMP v4 is gistemp."""
    return set(re.findall(r"[a-z]+", re.sub(r"(?i)(?<=[a-z])(?=\d)|v?\d+(?:\.\d+)*", " ", str(name or "").lower())))


def product_version(name) -> str | None:
    """The version a product's name ends with (ERA5, HadCRUT5, GISTEMP v4, MERRA-2), or None."""
    m = re.search(r"(?i)(?:\bv(?:ersion)?\.?\s*|(?<=[a-z])-?)(\d+(?:\.\d+)*)\s*$", str(name or "").strip())
    return m.group(1) if m else None


def product_cited(product: str, entries: list) -> list:
    """The data citations of a product, the best first (after the review of 0.57.0, L4): entries with role data that name the product
    (`found.product`: the same family of words, small words apart, and the same version where both give one, so ERA-Interim is no citation
    of ERA5 and HadCRUT4 none of HadCRUT5), the dataset's own page before a paper about it; then entries that name no product and whose
    title names it."""
    fam, ver = product_family(product), product_version(product)
    own, by_title = [], []
    for e in entries:
        if (e.get("role") or {}).get("is") != "data" or not fam:
            continue
        f = e.get("found") or {}
        if f.get("product"):
            theirs, their_ver = product_family(f["product"]) - PRODUCT_SMALL_WORDS, product_version(f["product"])
            if theirs == fam - PRODUCT_SMALL_WORDS and not (ver and their_ver and ver != their_ver):
                own.append((0 if f.get("read") == "the dataset's page" else 1, 0 if str(f["product"]).strip().lower() == str(product).strip().lower() else 1, e["id"]))
        elif fam <= set(re.findall(r"[a-z]+", re.sub(r"(?<=[a-z])(?=\d)", " ", str(e.get("title") or "").lower()))):
            by_title.append(e["id"])
    return [i for _, _, i in sorted(own, key=lambda x: x[:2])] + by_title


# what a flag is answered by (`library find --answer`); `preregistered` since the referee's report: the word used up front without a public record of the plan
FLAG_NAMES = ("data", "prior", "method", "review", "out-of-sample", "both-sides", "count", "preregistered", "copied")


def literature_problems(entries: list, genre: dict | None, products: list, concl: dict | None = None, answered: dict | None = None,
                        asked: list = ()) -> tuple:
    """(refused, flags) for the works a paper of its genre cites (factory version 0.57.0). Refused: a product the study used with no data
    citation in the study's library; and one named as used whose data citation the scientist left out (`asked`), until its citation is
    held or the scientist says which products were used. Flagged, for the scientist to answer: a kind of work the genre expects that the
    library lacks, prior results that all point one way, and more works than the genre usually cites (never fewer: nobody adds a work to
    reach a number). A flag the scientist answered, as their word told to the agent (`answered`, by the flag's name), is no longer raised:
    the notes for the authors keep the answer."""
    live = [e for e in entries if (e.get("retraction") or {}).get("status") != RETRACTED]
    refused, flags, answered = [], [], answered or {}
    data = [e for e in live if (e.get("role") or {}).get("is") == "data"]
    way_out = ("if the study did not use it, record the scientist's word on which products it used (`sf.py library find --products <each product "
               "used> --told-by <their name> --in-words \"<what they said>\"`)")
    for prod in list(products) + [x for x in asked if x not in products]:
        if product_cited(prod, live):
            continue
        if prod in asked:
            refused.append(f"{prod} was named as data the study used, and its data citation was left out of the works confirmed: if the study used "
                           f"it, find its data citation (the skill find-the-literature); {way_out}")
        else:
            refused.append(f"{prod} is data the study used, and the study's library holds no data citation for it (a work with role data that "
                           f"names the product, with its DOI or link): find it (the skill find-the-literature) and add it with `sf.py library add`; {way_out}")
    lit = (genre or {}).get("literature")
    if not data and not (lit and "data" in lit["kinds"]) and "data" not in answered:
        flags.append("the study's library holds no data citation (a work with role data): every product a paper analyses is cited, with "
                     "its version and its DOI or link (the skill find-the-literature); the flag's name is data")
    if not lit:
        return refused, flags
    kinds = {}
    for e in live:
        kinds.setdefault(entry_kind(e), []).append(e["id"])
    for k, (least, what) in lit["kinds"].items():
        if len(kinds.get(k, [])) < least and k not in answered:
            flags.append(f"{genre['name']} usually cites {what} ({k}: at least {least}, the library holds {len(kinds.get(k, []))})")
    if concl is not None and kinds.get("prior") and "both-sides" not in answered:
        dirs = {c.get("direction") for wid in kinds["prior"] for c in concl.get(wid) or []}
        if dirs and not ({"increase", "decrease"} & dirs and "no-change" in dirs):
            flags.append("the prior results cited all point one way, as their confirmed conclusions read: a referee expects the main results "
                         "both for and against a change (both-sides)")
    high = lit["works"][1]  # after the review, M7: the usual range is shown by `library find --list`; only more works than it are a flag
    if len(live) > high and "count" not in answered:
        flags.append(f"{genre['name']} usually cites at most {high} works (count), and the study's library holds {len(live)}: say which the paper needs")
    return refused, flags


def answered_flags(m) -> dict:
    """The flags of the literature the scientist answered, by name, each with their words (the manuscript log's literature.flag.answered)."""
    out = {}
    for e in (m.events() if m is not None else []):
        if e["kind"] == "literature.flag.answered":
            out[e["data"]["flag"]] = {"told_by": e["data"].get("told_by"), "said": e["data"].get("said")}
    return out


def products_state(m, study=None) -> dict:
    """The data products the study used, from the manuscript log and the plan (after the review of 0.57.0, M6). `used`: every product a
    confirmation of the literature found kept (`library find --confirm`), all rounds added up, with those of a short list of well-known
    products that the plan's data names; from the scientist's own word on which products were used (`library find --products`), that
    list and what later rounds add, the plan's names no longer counted. `asked`: products named as used whose data citation the scientist
    left out at a confirmation: asked about, not kept. `said`: whether a confirmation or the scientist's word is on record."""
    used, asked, spoken, any_round = [], [], False, False
    for e in (m.events() if m is not None else []):
        if e["kind"] == "literature.products":
            used, asked, spoken, any_round = list(e["data"].get("products_used") or []), [], True, True
        elif e["kind"] == "literature.found.confirmed":
            any_round = True
            used += [x for x in e["data"].get("products_used") or [] if x not in used]
            asked += [x for x in e["data"].get("products_asked") or [] if x not in asked]
    if not spoken:
        with contextlib.suppress(Refused, OSError, ValueError, TypeError, AttributeError):
            have = {x.lower() for x in used + asked}
            used += [n for n in (products_named(study, study.plan()) if study is not None else []) if n.lower() not in have]
    return {"used": used, "asked": [x for x in asked if x not in used], "said": any_round}


def products_used(m, study=None) -> list:
    """The data products the study used, each of which has its data citation (see `products_state`)."""
    return products_state(m, study)["used"]


def sentence_one(para: str) -> str:
    """A paragraph's first sentence, a full stop inside Fig. 2 or et al. not ending it."""
    held = re.sub(r"(?i)\b(Figs?|et al|e\.g|i\.e|cf|vs)\.(?=\s)", lambda m: m.group(1) + "\u2024", " ".join(str(para or "").split()))
    return SENTENCE_END.split(held)[0].replace("\u2024", ".")


OPENS_WITH_FIGURE = re.compile(r"(?i)^\W*(?:Figures?|Figs?\.?)\s*\d")


NOT_IN_PLAN_WORDS = re.compile(r"(?i)not preregistered|not (?:a )?part of the (?:\w+ ){0,3}plan|outside the (?:\w+ ){0,3}plan")
FIXED_WORDS = re.compile(r"(?i)preregist|fixed (?:and checksummed )?(?:in advance|before)")


def results_first_flags(words: dict, facts: dict) -> list:
    """Flags, never refusals: a Results paragraph of an approved plan that opens with its figure ("Figure 1 shows") where a paper leads with
    the finding and names the figure in the same sentence (after the referee's report on the walkthrough's paper)."""
    if not facts.get("figure_plan"):
        return []
    return [f"Results, paragraph {k} opens with the figure (\"{sentence_one(without_marks(para))[:40]}\"): lead with the finding the figure carries, "
            f"and name the figure in that sentence, in the text or in parentheses (Figure {k})"
            for k, para in enumerate(paragraphs(words.get("results")), 1) if OPENS_WITH_FIGURE.match(without_marks(para))]


def plan_and_genre_problems(words: dict, facts: dict, chosen: list, caps: dict, n: int) -> list:
    """Factory version 0.54.0. With an approved figure plan: Results is one paragraph per figure, in its order, each naming its figure in its
    first sentence, in the text or in parentheses; a figure drawn from an analysis not preregistered says so in its caption. With a genre: the plan comes first, Methods
    holds what a reader needs to judge the figures with the preregistration in one paragraph, and the genre's lengths hold."""
    p = []
    if facts.get("figure_plan"):
        paras = paragraphs(words.get("results"))
        if len(paras) != len(chosen):
            p.append(f"Results has one paragraph per figure of the plan: the plan has {len(chosen)} figures and Results {len(paras)} paragraphs")
        for k, para in enumerate(paras[:len(chosen)], 1):
            first = sentence_one(para)
            if not figure_mentioned(k, first, len(chosen)):
                p.append(f"Results, paragraph {k}: its first sentence gives the finding Figure {k} carries and names the figure, in the text or "
                         f"in parentheses (Figure {k})")
        for f in facts["figures"]:
            said_once = any(figure_mentioned(k, x, len(chosen)) and NOT_IN_PLAN_WORDS.search(x)
                            for k in [facts["figures"].index(f) + 1] for x in SENTENCE_END.split(without_marks(str(words.get("methods") or ""))))
            if f.get("not_preregistered") and not said_once and not NOT_IN_PLAN_WORDS.search(str(caps.get(f["id"]) or f["caption"])):
                p.append(f"the caption of {f['id']}: the figure draws on an analysis that was not part of the plan: Methods says so once, naming the "
                         "figure (the fact sheet lists what was not part of the plan), or its caption says so (not preregistered)")
    g = facts.get("genre")
    if not g:
        return p
    if not facts.get("figure_plan"):
        p.append(f"{g['name']} plans its figures first: propose three or four (`sf.py manuscript figures`), have the scientist approve them, "
                 "draw them (`sf.py manuscript draw`), then write the words")
    mp = paragraphs(words.get("methods"))
    if len(mp) > g["methods_paragraphs"]:
        p.append(f"Methods takes {len(mp)} paragraphs, and {g['name']} keeps it to {g['methods_paragraphs']}: what a reader needs to judge the "
                 "figures; the rest of the process goes to the Supporting Information")
    pre = [x for x in mp if FIXED_WORDS.search(x)]
    if len(pre) != 1:
        p.append(f"Methods gives the preregistration in one paragraph (it is in {len(pre)})" if plan_is_public(facts) else
                 f"Methods says in one paragraph when and how the plan was fixed before the later data were read (it is in {len(pre)})")
    for slot, most in (("data", g["data_paragraphs"]), ("conclusions", g["conclusions_paragraphs"])):
        if len(paragraphs(words.get(slot))) > most:
            p.append(f"{slot.capitalize()} takes {len(paragraphs(words.get(slot)))} paragraphs, and {g['name']} keeps it to {most}")
    tighter = lambda key: g.get(key) and (facts["venue"].get(key) is None or g[key] < facts["venue"][key])  # the venue's own says it once
    if tighter("abstract") and common.counted_words(without_marks(words.get("abstract") or "")) > g["abstract"]:
        p.append(f"the abstract takes {common.counted_words(without_marks(words['abstract']))} words, and {g['name']} keeps it to {g['abstract']}")
    if tighter("words") and n > g["words"]:
        p.append(f"the sections written take {n} words, and {g['name']} keeps the whole paper to {g['words']}")
    if tighter("key_points") and len(as_list(words.get("key_points"))) > g["key_points"]:
        p.append(f"there are {len(as_list(words.get('key_points')))} key points, and {g['name']} has {g['key_points']}")
    return p


# ---- the draft as blocks, rendered as Markdown and LaTeX ----------------------------------------------------------------------
def cite_md(text: str, cites: dict) -> str:
    def paren(m):
        ks = re.findall(r"@([\w:-]+)", m.group(1))
        return "(" + "; ".join(cites[k]["in_parentheses"][1:-1] for k in ks if k in cites) + ")"
    out = MARK_PAREN.sub(paren, str(text))
    return MARK_TEXT.sub(lambda m: cites[m.group(1)]["in_a_sentence"] if m.group(1) in cites else m.group(0), out)


LINK_IN_PROSE = re.compile(r"<(https?://[^>\s]+)>")


def cite_tex(text: str, cites: dict) -> str:
    """Prose as LaTeX: [@a; @b] as \\citep{a,b}, @a as \\citet{a}, a link written <https://...> as \\url{...} (factory version 0.57.0),
    every other character escaped."""
    out, at = [], 0
    blank = lambda x: " " * len(x.group(0))  # noqa: E731
    links = [(m.start(), m.end(), "u", [m.group(1)]) for m in LINK_IN_PROSE.finditer(text)]
    rest = LINK_IN_PROSE.sub(blank, text)
    marks = sorted(links + [(m.start(), m.end(), "p", re.findall(r"@([\w:-]+)", m.group(1))) for m in MARK_PAREN.finditer(rest)]
                   + [(m.start(), m.end(), "t", [m.group(1)]) for m in MARK_TEXT.finditer(MARK_PAREN.sub(blank, rest))])
    for s, e, kind, ks in marks:
        out.append(tex(text[at:s]) if text[at:s].strip() else text[at:s])
        out.append(f"\\url{{{ks[0]}}}" if kind == "u" else f"\\cite{kind}{{{','.join(k for k in ks if k in cites)}}}")
        at = e
    out.append(tex(text[at:]) if text[at:].strip() else text[at:])
    return "".join(out)


def paragraphs(text) -> list:
    return [" ".join(p.split()) for p in re.split(r"\n\s*\n", str(text or "")) if p.strip()]


def to_write(what: str) -> str:
    """What the writer still has to write in a part, in plain words: a placeholder a reader of the PDF sees as one (factory version 0.57.0:
    no field of the fact sheet is named in the draft; the words template says what each slot is written from)."""
    return f"[To be written by the writer: {what}.]"


NOTES_FILE = "notes-for-the-authors.md"  # factory version 0.57.0: the evidence for the parts that are yours, beside the draft, never in the PDF


def your_part_placeholder(section: str, against: list = ()) -> str:
    """The one-line marked placeholder the draft shows in a part that is yours to write (factory version 0.57.0); its evidence is in the notes."""
    what = {"Introduction": "the Introduction, your argument for the question and what is known",
            "Discussion": "the Discussion, what the result means beside what is known and what would settle it"}[section]
    more = f" It discusses, in a paragraph, {in_a_list(against)}, which {'reaches' if len(against) == 1 else 'reach'} another result." if against else ""
    return f"[{FOR_YOU}: {what}.{more} The notes for the authors, beside this draft, give the evidence for it.]"


def drafted_mark(section: str) -> str:
    """The one plain line at the head of a section the writer drafted from the readings (factory version 0.59.0): it says, in the draft
    and in its PDF, that the section is a draft for the authors to rewrite."""
    what = {"Introduction": "from its reading notes on the cited works", "Discussion": "from the results and its reading notes on the cited works"}[section]
    return f"[A draft for the authors to rewrite: this {section} was drafted by the writer agent {what}.]"


def drafted_section(w: dict, slot: str, facts: dict) -> list:
    """The blocks of a section the writer drafted from the readings: the line that marks it as a draft, unless every paragraph of it stands
    on the scientist's word, then its paragraphs."""
    cites = {c["key"]: c for c in facts.get("citations") or []}
    fr = facts.get("from_readings") or {}
    stood = set(fr.get("stands") or [])
    paras = paragraphs(w.get(slot))
    marked = (READING_SLOTS[slot] in fr["marked"]) if "marked" in fr else not all(sha_text(norm(cite_md(x, cites))) in stood for x in paras)
    return ([("note", drafted_mark(READING_SLOTS[slot]))] if marked else []) + [("p", x) for x in paras]


def interval_words(v: dict) -> str:
    """A variation's values as a paper gives an estimate: the estimate, then its interval from low to high; other values by name in words."""
    v = dict(v or {})
    est = next((v.pop(k) for k in ("estimate", "excess", "value") if k in v), None)
    low, high = v.pop("low", v.pop("ci_low", None)), v.pop("high", v.pop("ci_high", None))
    parts = [f"{est} ({low} to {high})" if est is not None and low is not None and high is not None else str(est)] if est is not None else []
    parts += [f"{str(k).replace('_', ' ')} {x}" for k, x in v.items()]
    return ", ".join(parts)


def evidence_lists(facts: dict) -> tuple:
    """(Introduction, Discussion): what the record holds for the scientist's own argument, in plain words, for the notes for the authors
    (factory version 0.57.0: no field of the fact sheet named, an interval from low to high, a failed check said once)."""
    q = facts["question"]
    intro = []
    if q.get("as_asked"):
        intro.append(f"The question as you asked it: \"{q['as_asked']}\"")
    for r in q.get("the_scientist's_reasons") or []:
        intro.append(f"Your reasons for testing it, in your words: \"{r}\"")
    for c in facts.get("citations") or []:  # each work in the study's library, by its role (docs/LIBRARY.md)
        if c.get("role") in ("context", "background"):
            intro.append(f"{c['in_a_sentence']}, {c['title']}, which says {c.get('says') or 'what its passages say'} (its place: "
                         f"{c['goes_in']}; cite it as [@{c['key']}])")
    found = facts.get("exploration_found") or {}  # factory version 0.58.0: what prompted the study, as the exploratory study found it
    if found.get("in_words"):
        intro.append(f"What the exploratory study found, as its preliminary result recorded it: {found['in_words']}"
                     + (f"; it proposed to estimate {found['it_proposed_to_estimate']}" if found.get("it_proposed_to_estimate") else "")
                     + (f". The plan estimates: {found['the_plan_estimates']}" if found.get("the_plan_estimates") else "")
                     + ". Where these differ in quantity or method, or from a call of yours below, say so and why.")
    for x in found.get("beside_it") or []:
        intro.append(f"Beside it, the preliminary result says of {x['choice']}: {x['how']}")
    for d in facts.get("decisions_and_judgement_calls") or []:
        if d.get("kind") == "a judgement call":
            intro.append(f"Your call before the plan: {d.get('question')}" + (f" You were shown: {d['what_they_were_shown']}" if d.get("what_they_were_shown") else "")
                         + f" You chose {d.get('chose')}: \"{d.get('in_their_words')}\"")
    if q.get("what_it_can_show"):
        intro.append(f"What the study can show: {q['what_it_can_show']}")
    if q.get("what_the_model_may_already_know"):
        intro.append(f"What the AI model may already know of the data: {q['what_the_model_may_already_know']}")
    disc = []
    est = (facts["results"].get("estimate") or {}).get("in_words")
    if est:
        verdict = str(facts["results"].get("verdict") or "")
        disc.append(f"The estimate: {est}" + (as_it_stands("; a preregistered estimate with its interval, and no decision rule", facts) if verdict.startswith("none")
                                              else f"; {verdict}" if verdict else ""))
    words = facts.get("the_result_in_words") or {}  # its caveats and the scientist's sections; its `means` is the agent's prose, not evidence
    for c in words.get("caveats") or []:
        disc.append(f"A caveat that could change the conclusion: {c}")
    for k, v in (words.get("sections") or {}).items():
        disc.append(f"{k}: {v}")
    for x in facts["method"].get("limitations") or []:
        disc.append(f"A limitation the plan stated before the analysis: {x}")
    for s in facts.get("sensitivity_not_preregistered") or []:
        disc.append(f"A sensitivity analysis, not preregistered, {s['label']}" + (f": {interval_words(s['values'])}" if s["values"] else ""))
    if q.get("what_would_overturn_it"):
        disc.append(f"What would overturn it: {q['what_would_overturn_it']}")
    for k, v in (facts.get("next_test") or {}).items():
        disc.append(f"The next test, as planned ({str(k).replace('_', ' ')}): {v}")
    for c in facts.get("citations") or []:
        if c.get("role") == "comparison":
            disc.append(f"Set the result beside {c['in_a_sentence']}, which says {c.get('says') or 'what its passages say'} ({c['must_say']}; "
                        f"cite it as [@{c['key']}])")
        elif c.get("role") == "contradicts":
            disc.append(f"Discuss {c['in_a_sentence']}, which says {c.get('says') or 'what its passages say'}, in a paragraph of your own "
                        f"({c['must_say']}; cite it as [@{c['key']}])")
    return intro, disc


def retraction_lines(facts: dict) -> list:
    """The works whose retraction could not be asked when the draft was written, one line each, the reason said once (factory version 0.57.0)."""
    out, reasons = [], []
    for x in facts.get("retraction_not_checked_now") or []:
        wid, _, rest = str(x).partition(": ")
        m = re.search(r"could not be asked now \((.*?)\)(?:\)|;)", rest + ";")
        why = " ".join((m.group(1) if m else rest).split())[:120]
        why += ")" * max(0, why.count("(") - why.count(")"))
        last = re.search(r"as last checked on (\d{4}-\d{2}-\d{2})", rest)
        out.append(f"{wid}: " + (f"last checked on {last.group(1)}" if last else "never checked"))
        reasons.append(why)
    if out:
        uniq = list(dict.fromkeys(r for r in reasons if r))
        out.insert(0, "Whether these works have been retracted could not be asked when this draft was written"
                   + (f" ({'; '.join(uniq)})" if uniq else "") + "; ask again with `sf.py library check` before you submit:")
    return out


def copied_word_flags(words: dict, facts: dict, entries: list, yours: set = frozenset(), answered: dict | None = None) -> list:
    """Flags in the writer's words: a run of six or seven words of a library passage (a longer one is refused), until the scientist says
    once that such phrases may stand (`library find --answer copied`). A paragraph that is the scientist's own is left to their flag."""
    if "copied" in (answered or {}):
        return []
    cites = {c["key"]: c for c in facts.get("citations") or []}
    texts = [(k, x) for k in PAPER_SLOTS if k not in ("figures", "captions") for x in as_list(words.get(k))]
    texts += [(f"the caption of {k}", str(v)) for k, v in (words.get("captions") or {}).items()] if isinstance(words.get("captions"), dict) else []
    out = []
    for slot, x in texts:
        for para in paragraphs(x):
            as_set = norm(cite_md(para, cites)) if yours else ""
            if not {as_set, "- " + as_set, "# " + as_set} & set(yours):
                out += copied_problems(slot, para, entries, "flag")
    return out


def preregistered_flags(words: dict, facts: dict, answered: dict | None = None) -> list:
    """Flags, for the scientist to answer: the word preregistered in the title, the key points or the abstract while no public,
    time-stamped approval of the plan exists (after the referee's report, finding 7). Their answer (`library find --answer preregistered`,
    in their words: where the plan is deposited) ends it."""
    if plan_is_public(facts) or "preregistered" in (answered or {}):
        return []
    how = ((facts.get("method") or {}).get("preregistration") or {}).get("do_not_say") or ""
    where = [n for n, t in (("the title", words.get("title")), ("the key points", " ".join(as_list(words.get("key_points")))), ("the abstract", words.get("abstract")))
             if re.search(r"(?i)preregist", str(t or ""))]
    return [f"{in_a_list(where)} says preregistered, and no public, time-stamped approval of the plan exists yet: say that the plan was fixed and "
            "checksummed before the later data were read; or, once the plan is deposited where a reader can check its date, record the scientist's "
            f"word on it (`sf.py library find --answer preregistered`). {how[how.find('('):] if '(' in how else ''}".strip()] if where else []


def notes_for_the_authors(facts: dict, flags: list = (), answered: dict | None = None) -> str:
    """The notes for the authors (factory version 0.57.0): the evidence the record holds for the parts that are yours to write, what the
    checks of the literature flag, and the works whose retraction could not be asked. Beside the draft, never in it or its PDF."""
    intro, disc = evidence_lists(facts)
    lit = facts.get("literature") or {}
    cites = {c["key"]: c for c in facts.get("citations") or []}
    div, drafted = lit.get("how_the_results_divide"), (facts.get("from_readings") or {}).get("drafted")
    lines = [f"# Notes for the authors of the paper draft of {facts['study']}", "",
             "Written by `sf.py paper-draft` beside the draft; not part of the paper and not in its PDF. "
             + ("The Introduction and the Discussion were drafted by the writer from its reading notes, each marked as a draft for you to rewrite: here is "
                "what the record holds for each." if drafted else "The Introduction and the Discussion are yours to write: here is what the record holds for each."), ""]
    if div:  # factory version 0.59.0: how the published results divide, and each reading note's line on fair use
        lines += ["## How the published results divide, once each work is read", "",
                  "Written from the reading notes alone, one reader a work (`reading-notes.md` beside the draft holds every note in full); "
                  + (f"confirmed as {div['confirmed']['told_by']} told the agent." if div.get("confirmed") else "you have not yet given your word on it."), "",
                  cite_md(div["divides"], cites), "", f"This design: {cite_md(div['this_design'], cites)}", ""]
        lines += [f"- {r['cited']}: may: {r['may']}; may not: {r['may_not']} (read: {r['read']}; held: {r['held']})" for r in lit.get("readings") or []] + [""]
    lines += ["## For the Introduction", ""]
    lines += [f"- {x}" for x in intro] or ["- The record holds nothing for it beyond the question."]
    lines += ["", "## For the Discussion", ""] + ([f"- {x}" for x in disc] or ["- The record holds nothing for it beyond the estimate."])
    against = [c["in_a_sentence"] for c in facts.get("citations") or [] if c.get("role") == "contradicts"]
    if against:
        lines += ["", f"The Discussion discusses {in_a_list(against)} in a paragraph of its own: the check refuses a work "
                      "that contradicts the result and is only named."]
    if flags or answered:
        lines += ["", "## What the checks of the literature flag", "", "Each is yours to answer: have the writer find the work, or tell it why "
                  "the paper does without it, and it records your answer under the name in brackets (`sf.py library find --answer`).", ""]
        lines += [f"- {f}" for f in flags]
        lines += [f"- answered ({k}), as {v.get('told_by')} told the agent: \"{v.get('said')}\"" for k, v in (answered or {}).items()]
    uncited = (facts.get("literature") or {}).get("not_cited") or []
    if uncited:  # factory version 0.59.0 (the trial's fault F)
        by_key = {c["key"]: c for c in facts.get("citations") or []}
        lines += ["", "## Works of the study's library the text does not cite", "",
                  "They are not in the References or the .bib; cite one where the paper needs it, and the next draft lists it: "
                  + "; ".join(f"{by_key[k]['in_a_sentence']} ({k})" for k in uncited if k in by_key) + "."]
    how_read = read_lines(facts.get("literature"))
    if how_read:
        lines += ["", "## How much of each work was read", "", "As declared when each work was found or read again; nothing checks it. " + how_read[0]
                  + " A passage taken from an excerpt or an abstract was checked against nothing else: read the work before a sentence of yours "
                    "leans on it."]
    rl = retraction_lines(facts)
    if rl:
        lines += ["", "## Retraction not checked", "", rl[0]] + [f"- {x}" for x in rl[1:]]
    c = facts.get("contributions") or {}
    lines += ["", "## Author Contributions and Use of AI", "", "- Confirm and complete the list of Author Contributions; the logs cannot show work "
              "that left no record."]  # factory version 0.57.1: this request was printed in the paper, among the contributions
    if c.get("reviews") and not c.get("review_not_independent"):
        lines.append(f"- The record does not say whether a review of the study was made in a fresh context, by a model that did none of the work: "
                     f"read the first paragraph of {in_a_list(c['reviews'])}, and where it says the review was not independent, say so in the "
                     "Use of AI section.")
    if c.get("models_at_registration"):
        lines.append("- The record holds two declarations of a model for " + in_a_list([f"the {k} agent" for k in c["models_at_registration"]])
                     + ": the one each step declared and the one the record of the plan's approval names. The Use of AI section gives both; "
                       "neither was verified.")
    return "\n".join(lines) + "\n"


def archive_link(facts: dict) -> str | None:
    """Where the study's repository is, for Open Research: the platform's repository on GitHub, else None (factory version 0.57.0)."""
    repo = (facts.get("open_research") or {}).get("repository")
    return f"https://github.com/{repo}" if repo else None


def open_research_lines(facts: dict, notice: str | None) -> list:
    """Open Research, written by the tool from the record (factory version 0.57.0): in prose, the data, the code and the preregistration, with
    one DOI or link each, or a marked placeholder for the link the authors give; the checksums go to the Supporting Information."""
    o = facts["open_research"]
    lines = [" ".join(str(notice).split())] if notice else []
    named = o.get("data_citations")  # one data citation for each product the study used; without the find step, the first the library holds
    data = [c for c in facts.get("citations") or [] if c.get("role") == "data"]
    data = [c for c in data if c["key"] in named] if named else data[:1]
    if data:
        lines.append("The data analysed are " + "; ".join(f"{c['title']} [@{c['key']}], at <{c['link']}>" if c.get("link") else
                                                          f"{c['title']} [@{c['key']}]" for c in data) + ".")
    else:
        lines.append("[For you to give: where the data analysed are archived, with a DOI or a link.]")
    link = archive_link(facts)
    give = "[for you to give: a DOI or link, such as an archived copy of the study's repository]"
    lines.append("The code of the analysis" + ((", with a notebook that reproduces the preregistered result," if plan_is_public(facts) else
                                                ", with a notebook that reproduces the result,") if o.get("notebook") else "")  # the recheck's T3
                 + (f" is available at <{link}>." if link else f" is archived at {give}."))  # a repository is where it is available; an archive has a DOI
    pre = o["preregistration"]
    on = f" on {pre['date']['in_words']}" if pre.get("date") else ""
    if plan_is_public(facts):
        lines.append(f"The analysis plan was preregistered{on}, with its code and data, and is " + (f"available at <{link}>" if link else f"archived at {give}")
                     + "; the Supporting Information lists the checksums that identify the plan, the code, the data and the archived output.")
    else:  # after the referee's report: no public, time-stamped record of the plan exists, and the paper says so; or the authors say where it is
        stated = ((facts.get("method") or {}).get("preregistration") or {}).get("deposited_as_stated")
        lines.append(f"The analysis plan, its code and the data were fixed and checksummed{on}, before the later data were read. "
                     + ("The plan is deposited where a reader can check that date, as the authors state: [for you to give: its DOI or link]. " if stated else
                        "The plan has not been deposited where a reader can check that date: [for you to give: a DOI or link to a deposit of the plan "
                        "with its date]. ")
                     + "The Supporting Information lists the checksums that identify the plan, the code, the data and the archived output.")
    return lines


def checksum_rows(facts: dict) -> list:
    """The one small table of the Supporting Information that holds the record's identifiers and checksums (factory version 0.57.0)."""
    o = facts["open_research"]
    rows = [["What", "Identifier or SHA-256 checksum"], ["the study", str(o["study"])]]
    if (o.get("preregistration") or {}).get("plan_sha256"):
        rows.append([as_it_stands("the preregistered plan", facts), o["preregistration"]["plan_sha256"]])
    for k, v in (o.get("code") or {}).items():
        rows.append([f"code or input, {re.sub(r'^[{][^}]*[}]/', '', str(k))}", str(v)])
    if o["data"].get("later_file"):
        rows.append([f"the later data, {Path(str(o['data']['later_file'])).name}", str(o["data"]["later_sha256"])])
    said = {f["commit"]: f["what"] for f in o["data"].get("fetched") or []}
    for c in o["data"].get("fetched_by_commit") or []:  # what was fetched, and at which commit of its source (factory version 0.57.1)
        rows.append([f"the commit of the source at which {said[c]} were fetched" if said.get(c) else "the commit of the source at which data were fetched", str(c)])
    for k, v in (o.get("output_records") or {}).items():
        rows.append([f"archived output, {TEST_IN_A_PAPER.get(str(k)) or common.in_paper_words(str(k).replace('_', ' '))}", str(v)])
    if o.get("seed") is not None:
        rows.append(["the seed of the simulations", str(o["seed"])])
    if o.get("log_head"):
        seq, _, h = str(o["log_head"]).partition(":")
        rows.append([f"the study log, entry {seq}", h])
    if o.get("definition"):
        rows.append(["the version of the tools", str(o["definition"])])
    return rows


DONE_IN_WORDS = {"framing": "framed", "judging": "judged", "choosing": "chose", "reviewing": "reviewed", "coordinating": "coordinated",
                 "approving": "approved", "running": "ran", "writing": "wrote", "checking": "checked", "deciding": "decided",
                 "answering": "answered", "making": "made"}
DONE_WHOLE = {"the exploratory analysis": "made the exploratory analysis", "the method and its simulation study": "planned the method and its simulation study",
              "notes for the group's knowledge base": "recorded what the study learned for later work"}


def done_in_words(work: str) -> str:
    """A kind of work as a sentence says a role did it (factory version 0.57.1): framing the question as framed the question; a kind the
    table does not hold as worked on it."""
    work = str(work)
    first, _, rest = work.partition(" ")
    return DONE_WHOLE.get(work) or (f"{DONE_IN_WORDS[first]} {rest}" if first in DONE_IN_WORDS and rest else f"worked on {work}")


REVIEW_SAYS_NOT_INDEPENDENT = re.compile(r"(?i)not an? independent|not independent|no fresh context|same (?:model )?(?:context|session)")


def review_independence(study: Study, ev: list) -> tuple:
    """(whether a review of the study says of itself that it was not made in a fresh context, the review files read), from the first
    lines of each review the log names (factory version 0.57.1). The record holds nothing else on it: None when no review says so, in
    which case the notes for the authors ask them to read each review's first paragraph."""
    files = list(dict.fromkeys(str(e["data"]["file"]) for e in ev if e["kind"] == "review.verdict" and (e.get("data") or {}).get("file")))
    said = False
    for f in files:
        with contextlib.suppress(OSError):
            said = said or bool(REVIEW_SAYS_NOT_INDEPENDENT.search((study.d / f).read_text(errors="replace")[:1500]))
    return (True if said else None), files


def models_at_registration(study: Study, agents: dict) -> dict:
    """{role: the model the record of the plan's approval names for it}, for each role whose steps declared another (factory version
    0.57.1, the second referee's finding 1d: the record held two declarations and the paper printed one)."""
    reg = study.last("registration.recorded")
    named = (((reg or {}).get("data") or {}).get("definition") or {}).get("models") or {}
    out = {}
    for who in agents:
        m = re.match(r"the (.+) agent \((.+), as declared\)$", who)
        there = (named.get(m.group(1)) or {}).get("model") if m and isinstance(named.get(m.group(1)), dict) else None
        if there and there != m.group(2):
            out[m.group(1)] = str(there)
    return out


def statement_lines(facts: dict, writer: str | None, from_the_log: str | None = None) -> tuple:
    """(the AI-use statement, the author contributions), from the logs, in a paper's words. The statement is a few plain sentences a journal
    would print (after the referee's report on the walkthrough's paper): what the agents did, with the figures the software drew; what the
    authors did and what was checked, which the manuscript log gives (`from_the_log`, `ai_use_from`); and, once, that the names of the
    models and who wrote each part are as declared."""
    c = facts["contributions"]
    did = []  # a sentence for each role (factory version 0.57.1; one chain of phrases before), no label and colon (after the recheck, T11)
    other, review = c.get("models_at_registration") or {}, c.get("review_not_independent")
    for who, work in c["ai_agents"].items():
        m = re.match(r"the (.+) agent \((.+), as declared\)$", who)
        role, model = (m.group(1), m.group(2)) if m else (None, None)
        line = (f"The {role} agent ({model}) " if m else f"{who[:1].upper() + who[1:]} ") + in_a_list([done_in_words(x) for x in work])
        if role == "review" and review:
            line += "; that review was not made in a fresh context and was not independent, as the review itself says"
        did.append(line + ".")
    if other:  # where the record of the plan's approval names another model for a role than its steps declared, one sentence says both
        by_model = {}
        for role, model in other.items():
            by_model.setdefault(model, []).append(role)
        did.append("The models named here are those each step declared; the record of the plan's approval names "
                   + in_a_list([f"{model} for the {in_a_list(roles)} agent{'s' if len(roles) > 1 else ''}" for model, roles in by_model.items()]) + ".")
    by = facts.get("drafted_by") or {}
    if writer:
        did.append(f"The {writer} agent" + (f" ({', then '.join(by['models'])}, as it declared from one round to the next)" if len(by.get("models") or []) > 1
                                            else f" ({by['model']})" if by.get("model") else "") + " drafted the text the authors did not write.")
    figs = (facts.get("figures") or []) if facts.get("figure_plan") else []
    if any(f.get("drawn_by") != FREE_CODE for f in figs):
        did.append("The figures were drawn by software from the archived results, to a plan the authors approved.")
    ai = ["AI agents did much of this work. " + " ".join(did)] if did else []
    if from_the_log:
        ai.append(from_the_log)
    elif writer:
        ai.append("Every number in the text was checked against the study's results before the draft was assembled.")
    ai.append("The names of the AI models and who wrote each part are as declared when the work was done, and were not verified.")
    people = [f"{n} worked on {', '.join(did[:-1]) + ' and ' + did[-1] if len(did) > 1 else did[0]}." for n, did in c["people"].items()] or ["The logs name no person."]
    return ai, people  # the request to confirm and complete the list is in the notes for the authors, not in the paper (factory version 0.57.1)


# A field of an output record as a reader says it, for a table of the Supporting Information (after the review of 0.57.0, M4, and the
# referee's finding 10d): the names the factory's own vocabulary gives a simulation study, and the common ones of a time-series fit. A
# name the list lacks is given with its underscores as spaces, in a paper's words.
FIELD_WORDS = {"phi": "autoregressive coefficient (phi)", "theta": "moving-average coefficient (theta)", "sd": "standard deviation",
               "sd_innovation": "standard deviation of the innovations", "se": "standard error", "n": "number of values",
               "ci_low": "lower bound of the interval", "ci_high": "upper bound of the interval", "coverage": "coverage of the interval",
               "half_width": "half-width of the interval", "mean_estimate": "mean of the estimates", "runs_per_case": "simulated runs per case", "runs": "simulated runs",
               "supported": "share of runs judged supported", "refuted": "share of runs ruled out", "inconclusive": "share of runs inconclusive",
               **common.RATE_WORDS}


def field_words(key) -> str:
    k = str(key)
    if k in FIELD_WORDS:
        return FIELD_WORDS[k]
    m = re.fullmatch(r"(\w+?)_put_in", k)
    return f"true {m.group(1).replace('_', ' ')} put in" if m else common.in_paper_words(k.replace("_", " "))


def plain_name(path: str) -> str:
    """A field of an output record named in words for a table (factory version 0.57.0): its last key in a reader's words, after the key
    that holds it (noise.phi as noise: autoregressive coefficient (phi), runs_per_case as simulated runs per case)."""
    keys = [k for k in str(path).split(".") if k and not k.isdigit()]
    return (f"{field_words(keys[-2])}: " if len(keys) > 1 else "") + field_words(keys[-1]) if keys else ""


TEST_IN_A_PAPER = {"held-out": "the analysis of the later data", "working-data": "the analysis of the earlier data", "simulation-study": "the simulation study"}


COUNT_WORDS = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve")
RULE_COLUMNS = ("supported", "refuted", "inconclusive")  # what a decision rule judged of each simulated record: no columns of an estimate


def count_word(n: int) -> str:
    return COUNT_WORDS[n] if 0 <= n < len(COUNT_WORDS) else str(n)


def periods_in_words(text) -> str:
    """A sentence of the plan with each month or day as a paper writes it: 1970-01 as January 1970, 2026-12-02 as 2 December 2026."""
    return re.sub(r"(?<![\w.-])\d{4}-(?:0[1-9]|1[0-2])(?:-\d{2})?(?![\w-])", lambda m: date_in_words(m.group(0)) or m.group(0), str(text))


def settings_in_words(settings: dict) -> str:
    """The settings of simulations run outside the plan, as half a sentence: how many records, the seed, the step searched; what else the
    record holds is left to it (factory version 0.57.1: a row of fields was printed)."""
    parts = []
    for k, v in (settings or {}).items():
        if re.search(r"(?i)(?:^|_)runs(?:$|_)", str(k)):
            parts.append(f"{v} simulated records" + (" for each case" if "per_case" in str(k) else ""))
        elif re.search(r"(?i)(?:^|_)seeds?(?:$|_)", str(k)):
            parts.append(f"the random seed {v}")
        elif re.search(r"(?i)(?:^|_)(?:grid|step)(?:$|_)", str(k)):
            parts.append(f"a search step of {v}")
    return " with " + in_a_list(parts) if parts else ""


def criteria_line(sim: dict) -> str:
    """The supplement's sentence on the criteria (factory version 0.57.1, the second referee's finding 1c): which were fixed first, which
    went with a decision rule the plan no longer has, which the plan keeps at its value, and where what each run measured is given. It
    says that none was changed only where the record shows no criterion dropped and no run that measured one otherwise."""
    when = sim["criteria_fixed"]["in_words"]
    again = [x for c in sim.get("criteria") or [] for x in c.get("earlier") or []]
    first = sim.get("criteria_first") or []
    dropped, held = [c for c in first if not c["kept"]], [c for c in first if c["kept"]]
    if sim.get("criteria_changed_after"):
        return f"The criteria were fixed on {when}, before the first simulation ran; one was changed after it, as the log records."
    if not again and not dropped:
        return f"The criteria were fixed on {when}, before the first simulation ran; none was changed after."
    if not first:  # a fact sheet written before 0.57.1 (after the recheck of 0.57.0, T7)
        return (f"The criteria were fixed on {when}, before the first simulation ran. The value each criterion asks for was not changed after it; "
                "the simulations were run more than once, and what an earlier run measured" + (", over which cases," if any(x.get("over") for x in again) else "")
                + " and whether it met the criterion is given above.")
    n = len(first)
    line = (f"{count_word(n).capitalize()} criteri{'on was' if n == 1 else 'a were'} fixed on {when}, before the first simulation ran: "
            + in_a_list([f"{c['rate']} {c['needed']}" for c in first]) + ".")
    if dropped:
        which = f"{count_word(len(dropped)).capitalize()} of them ({in_a_list([c['rate'] for c in dropped])})" if held else None
        if sim.get("became_an_estimate"):
            line += f" {which or 'All of them'} went with the decision rule of the first plan, which the plan as fixed does not have."
        elif not held:
            line += " None of them is a criterion of the plan as fixed."
        else:
            line += f" {which} {'is not a criterion' if len(dropped) == 1 else 'are not criteria'} of the plan as fixed."
    if held:
        line += f" The plan as fixed keeps {in_a_list([c['rate'] + ' ' + c['needed'] for c in held])}, at the value{'' if len(held) == 1 else 's'} first fixed"
        named = any(x.get("over") for x in again) or any(c.get("over") for c in sim.get("criteria") or [])
        if again:
            line += ("; the simulations were run more than once, and what each run measured for " + ("it" if len(held) == 1 else "them")
                     + (", and over which cases," if named else "") + " is given above")
        line += "."
        if again and not named:
            line += " The record does not name the cases over which each run measured it, so a change of the cases between the runs is not shown here."
    return line


def supplement_lines(facts: dict, checksums: str = "the last section of this Supporting Information") -> tuple:
    """(S1, the preregistered plan in words; S2, the simulation study in full as blocks, its tables numbered and captioned), from the
    record. S1 is the plan's own sentences in a paper's words (`common.in_paper_words`), its periods in words, and says that it is a
    paraphrase and where the plan's checksum is (`checksums`: the section of the identifiers, which the draft numbers). A decision rule is
    given in a paper's words, or left to the archived plan when it names more than the estimate and its interval."""
    q, s1 = facts["question"], []
    s1.append(f"The question, as preregistered: {q['as_preregistered']}")
    if q.get("quantity"):
        s1.append(f"The quantity estimated: {q['quantity']}")
    s1 += [f"The estimate: {x}" for x in q.get("estimates") or []]
    if facts["results"].get("decision_rule"):
        rule = facts["results"].get("decision_rule_in_a_paper")
        s1.append(f"The decision rule, fixed with the plan: {rule}." if rule else
                  "The decision rule is part of the preregistered plan, which is archived with the code; the table at the end of this Supporting "
                  "Information gives the plan's checksum.")
    s1 += [f"A limitation stated in advance: {x}" for x in facts["method"].get("limitations") or []]
    worded = [periods_in_words(as_it_stands(common.in_paper_words(x), facts)) for x in s1]
    if worded != s1:
        worded.append(f"The plan is paraphrased here; its checksum is in {checksums}.")
    s1 = worded
    sim, s2 = facts.get("simulation") or {}, []
    cases_of = lambda x: f" over {len(x['over'])} cases ({', '.join(common.in_paper_words(str(k)) for k in x['over'])})" if x.get("over") else ""  # noqa: E731
    for c in sim.get("criteria") or []:
        s2.append(f"Criterion: {c['rate']} {c['needed']}; measured {c['measured']}{cases_of(c)}."
                  + "".join(f" In an earlier run of the same simulations{' (' + x['date']['in_words'] + ')' if x.get('date') else ''}"
                            + (f", measured{cases_of(x)}" if x.get("over") else "")
                            + f", it was {x['measured']}, which {'met' if x.get('met') else 'missed'} the criterion." for x in c.get("earlier") or []))
    # what a figure draws on that was run outside the plan (the first referee's finding 8), in a sentence: simulations only where the record
    # holds runs or a seed (the recheck's T1), with their settings in words; no internal label, no row of fields (factory version 0.57.1);
    # the date is that of the run the figure is drawn from, which need not be the first time the analysis was made
    lines, plain = [], {}
    for d in sim.get("drawn_on_by_figures") or []:
        when = (d.get("date") or {}).get("in_words")
        if ran_simulations(d.get("settings")):
            lines.append((d["figure"], f"Figure {d['figure']} draws on simulations that were not part of the plan, as run in the notebook"
                          + (f" on {when}" if when else "") + settings_in_words(d["settings"]) + "."))
        else:
            plain.setdefault(when, []).append(d["figure"])
    for when, figs in plain.items():
        lines.append((figs[0], (f"Figure {figs[0]} draws on an analysis that was" if len(figs) == 1 else f"Figures {in_a_list(figs)} draw on analyses that were")
                      + " not part of the plan, as run in the notebook" + (f" on {when}" if when else "") + "."))
    s2 += [x for _, x in sorted(lines)]
    if sim.get("criteria_fixed"):
        s2.append(criteria_line(sim))
        for ch in sim.get("criteria_changes") or []:
            s2.append(f"Changed after it ({ch['date']['in_words']}), {ch['what']}: {ch['change']} Because {ch['because'].rstrip('.')}.")
    tables, items = sim.get("tables") or {}, set(sim.get("items") or [])
    rest = [[k, str(v)] for k, v in (sim.get("output") or {}).items() if k.split(".")[0] not in tables
            and re.fullmatch(r"-?\d+(?:\.\d+)?", str(v))]

    def named(path) -> str:  # a quantity in words: the last key, and what holds it unless that is the plan's own name for its estimate
        keys = [k for k in str(path).split(".") if k and not k.isdigit()]
        if not keys:
            return ""
        return field_words(keys[-1]) if len(keys) == 1 or keys[-2] in items else f"{field_words(keys[-1])} of the {field_words(keys[-2])}"
    short = [named(k) for k, _ in rest]  # named in words; by every key where two would share a name
    rest = [[n if short.count(n) == 1 else ": ".join(field_words(x) for x in str(k).split(".") if x and not x.isdigit()), v] for n, (k, v) in zip(short, rest)]
    b = sim.get("became_an_estimate")
    if b:
        s2.append(f"The first plan, with {b['first_plan']}, missed its criteria on {b['date']['in_words']}: "
                  + "; ".join(f"{m['rate']} {m['measured']} (needed {m['needed']})" for m in b["missed"]) + f"; then {b['then']}.")
    blocks, k = ([("evidence", s2)] if s2 else []), 0
    if rest:  # factory version 0.57.0: the other numbers of the simulation's output as a small table, named in words, never by their field
        k += 1
        blocks += [("note", f"Table S{k}. Settings of the simulation study and the rates it measured over its cases."), ("table", [["quantity", "value"]] + rest)]
    estimate = not facts["results"].get("decision_rule")  # an estimate has no rule: what a dropped rule judged of each record is left out
    for name, rows in tables.items():
        cols = [c for c in dict.fromkeys(c for r in rows.values() for c in r) if not (estimate and c in RULE_COLUMNS)]
        k += 1
        blocks.append(("note", f"Table S{k}. " + ("The cases of the simulation study" + (f", {sim['runs_per_case']} simulated records each" if sim.get("runs_per_case") else "")
                                                  + ": what was put into each and what the estimator returned." if name == "cases" else
                                                  f"The simulation study by {field_words(name)}.")))
        blocks.append(("table", [["case" if name == "cases" else field_words(name)] + [field_words(c) for c in cols]]
                       + [[common.in_paper_words(str(r).replace("_", " "))] + [str(rows[r].get(c, "")) for c in cols] for r in rows]))
    return s1, blocks


def sensitivity_title(facts: dict) -> str:
    """The title of the supplement's section on analyses outside the plan: "not preregistered" is a word for a study that was (factory
    version 0.57.1); under a standing that is not public the section says what the analyses are, outside the plan."""
    return "Sensitivity analyses, not preregistered" if plan_is_public(facts) else "Sensitivity analyses outside the plan"


def s1_unexplained(facts: dict, body: str) -> list:
    """Labels in capitals that the plan's own sentences use in S1 and the paper's text never does (GCAG, a column of the data file): the
    reader meets them nowhere else (factory version 0.57.1)."""
    seen = set(re.findall(r"(?<![\w-])[A-Z][A-Z0-9]{2,}(?![\w-])", str(body or "")))
    return list(dict.fromkeys(w for t in supplement_lines(facts)[0] for w in re.findall(r"(?<![\w-])[A-Z][A-Z0-9]{2,}(?![\w-])", t) if w not in seen))


def s1_record_words(facts: dict) -> list:
    """The record's words that the plan's own sentences still hold in the Supporting Information (S1), once each. Only S1 is read (after
    the recheck of 0.57.0, T6): the tool's other lines there are its own, such as a figure's simulations with their seed. A random seed is
    a paper's word in a supplement (L9)."""
    return list(dict.fromkeys(w for t in supplement_lines(facts)[0] for w, _ in common.factory_words_in(re.sub(r"(?i)\brandom seeds?\b", " ", t))))


def s1_words_flag(found: list) -> str:
    """The flag for the record's words in S1, saying whose text it is and what may be done (after the recheck, L9); nothing when none."""
    return (f"the Supporting Information still uses the record's words ({', '.join(found)}), in the plan's own sentences (S1). These are the "
            "tool's text, given as the plan has them, so there is nothing for the writer to change: the scientist may put them in a paper's "
            "words there in a version of their own, or leave them, since the archived plan holds the sentences as written") if found else ""


def s1_labels_flag(found: list) -> str:
    """The flag for a label of the plan's sentences that the paper's text never uses (factory version 0.57.1); nothing when none."""
    return (f"the plan's own sentences in S1 use {'a label' if len(found) == 1 else 'labels'} the paper's text never does ({', '.join(found)}): a "
            "reader meets it nowhere else. These sentences are the tool's text, given as the plan has them: the scientist may say what it is "
            "there in a version of their own, or leave it") if found else ""


def figure_mentioned(n: int, text: str, count: int | None = None) -> bool:
    """Whether a text refers to this paper's Figure n, however it names it (`figure_numbers`)."""
    return n in figure_numbers(text, count)


def draft_blocks(facts: dict, words: dict | None, writer: str | None, carried: dict | None = None, from_the_log: str | None = None) -> list:
    """The draft, as a list of blocks (kind, text): the whole outline, the agent's words where given, else what to write; the
    Introduction and the Discussion marked for you to write by a one-line placeholder, their evidence in the notes for the authors (factory
    version 0.57.0), or what you wrote in them (`carried`, 0.54.0); the tool's own sections from the record. Each figure follows the first
    Results paragraph that refers to it (with an approved figure plan, Results is one paragraph per figure, each followed by its figure);
    with a genre, the process goes to the Supporting Information, and the checksums always do, in one table."""
    w = words or {}
    venue = facts["venue"]
    genre = facts.get("genre")
    planned = bool(facts.get("figure_plan"))
    carried = carried or {}
    figs = {f["id"]: f for f in facts.get("figures") or []}
    chosen = [f["id"] for f in facts["figures"]] if planned else as_list(w.get("figures")) if "figures" in w else [f for f in figs][:venue["figures"] or 3]
    caps = w.get("captions") or {}
    against = [c["in_a_sentence"] for c in facts.get("citations") or [] if c.get("role") == "contradicts"]
    b = [("stamp", facts["stamp"] + (" " + " ".join(str(w["notice"]).split()) if w.get("notice") else "")),
         ("title", w.get("title") or f"{facts['study']}: {to_write('the title')}")]
    if venue["key_points"]:
        b.append(("h", "Key Points"))
        b.append(("list", as_list(w.get("key_points")) or [to_write(f"at most {venue['key_points']} key points, each at most {venue['key_point_chars']} characters")]))
    # AGU's order: Key Points, Abstract, Plain Language Summary (factory version 0.57.1; the summary stood before the abstract)
    b += [("h", "Abstract"), ("p", w.get("abstract") or to_write("the abstract" + (f", at most {venue['abstract']} words" if venue["abstract"] else "")))]
    if venue["plain_summary"] or w.get("plain_summary"):
        b += [("h", "Plain Language Summary"), ("p", w.get("plain_summary") or to_write(f"the plain-language summary, at most {venue['plain_summary_words']} words"))]
    b.append(("h1", "Introduction"))
    b += ([("p", x) for x in carried["Introduction"]] if carried.get("Introduction") else drafted_section(w, "introduction", facts) if w.get("introduction")
          else [("note", your_part_placeholder("Introduction"))])
    b += [("h1", "Data")] + [("p", x) for x in paragraphs(w.get("data"))] if w.get("data") else [("h1", "Data"), ("p", to_write("the data and where they come from"))]
    b.append(("h1", "Methods"))
    if not genre:
        b.append(("h2", "The estimate and its interval"))
    b += [("p", x) for x in paragraphs(w.get("methods"))] if w.get("methods") else [("p", to_write("the methods"))]
    if facts.get("simulation") and not genre:
        b.append(("h2", "Simulation study"))
        b += [("p", x) for x in paragraphs(w.get("simulation"))] if w.get("simulation") else [("p", to_write("the simulation study"))]
        if facts["simulation"].get("became_an_estimate"):
            b.append(("h2", "From a test to an estimate"))
            b += [("p", x) for x in paragraphs(w.get("from_test_to_estimate"))] if w.get("from_test_to_estimate") else [("p", to_write("how the test became an estimate"))]
    b.append(("h1", "Results"))
    shown = [f for f in chosen if f in figs]
    fig_block = lambda n, fid: ("figure", {"n": n, **figs[fid], "caption": with_free_code_note(figs[fid], caps.get(fid) or figs[fid]["caption"])})  # noqa: E731
    if planned:
        paras = paragraphs(w.get("results")) if w.get("results") else []
        for n, fid in enumerate(shown, 1):
            b.append(("p", paras[n - 1] if n <= len(paras) else to_write(f"the paragraph on Figure {n}, which shows that {figs[fid]['message'][0].lower() + figs[fid]['message'][1:]}")))
            b.append(fig_block(n, fid))
    else:  # factory version 0.57.0: each figure right after the first paragraph that refers to it, the rest after Results
        placed = set()
        for x in paragraphs(w.get("results")) if w.get("results") else [to_write("the results")]:
            b.append(("p", x))
            for n, fid in enumerate(shown, 1):
                if n not in placed and figure_mentioned(n, x, len(shown)):
                    placed.add(n)
                    b.append(fig_block(n, fid))
        b += [fig_block(n, fid) for n, fid in enumerate(shown, 1) if n not in placed]
    if (w.get("sensitivity") or facts.get("sensitivity_not_preregistered")) and not genre:
        b.append(("h2", "Sensitivity analyses (not preregistered)"))
        b += [("p", x) for x in paragraphs(w.get("sensitivity"))] if w.get("sensitivity") else [("p", to_write("the sensitivity analyses"))]
    b.append(("h1", "Discussion"))
    b += ([("p", x) for x in carried["Discussion"]] if carried.get("Discussion") else drafted_section(w, "discussion", facts) if w.get("discussion")
          else [("note", your_part_placeholder("Discussion", against))])
    b.append(("h1", "Conclusions"))
    b += [("p", x) for x in paragraphs(w.get("conclusions"))] if w.get("conclusions") else [("p", to_write("the conclusions"))]
    b += [("h", "Open Research")] + [("p", x) for x in open_research_lines(facts, w.get("notice"))]
    ai, people = statement_lines(facts, writer, from_the_log)
    b += [("h", "Use of AI"), ("p", " ".join(ai)), ("h", "Author Contributions"), ("list", people)]
    b.append(("references", None))
    s3 = bool(genre and (w.get("from_test_to_estimate") or (facts.get("simulation") or {}).get("became_an_estimate")))
    s4 = bool(genre and (w.get("sensitivity") or facts.get("sensitivity_not_preregistered")))
    s1, s2 = supplement_lines(facts, f"Section S{3 + s3 + s4}")  # where the identifiers and checksums are, by its number
    n = 1
    b += [("h", "Supporting Information"), ("hs", as_it_stands(f"S{n}. The preregistered plan", facts)), ("evidence", s1)]
    n += 1
    b.append(("hs", f"S{n}. The simulation study in full"))
    if genre and w.get("simulation"):
        b += [("p", x) for x in paragraphs(w["simulation"])]
    b += s2 or [("evidence", ["The record holds no simulation study."])]
    if genre and (w.get("from_test_to_estimate") or (facts.get("simulation") or {}).get("became_an_estimate")):
        n += 1
        b.append(("hs", f"S{n}. From a test to an estimate"))
        b += [("p", x) for x in paragraphs(w.get("from_test_to_estimate"))] if w.get("from_test_to_estimate") else [("p", to_write("how the test became an estimate"))]
    if genre and (w.get("sensitivity") or facts.get("sensitivity_not_preregistered")):
        n += 1
        b.append(("hs", f"S{n}. {sensitivity_title(facts)}"))
        b += [("p", x) for x in paragraphs(w.get("sensitivity"))] if w.get("sensitivity") else [("p", to_write("the sensitivity analyses"))]
    n += 1
    b += [("hs", f"S{n}. Identifiers and checksums"), ("table", checksum_rows(facts))]
    return b


def in_a_list(items) -> str:
    """Several things in a sentence: a, b and c (each may hold an "and" of its own)."""
    items = [str(x) for x in items if str(x)]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1] if items else ""


def names_in_words(authors) -> str:
    """The authors as a reference list names them: a list, or names joined by " and "; a team without its braces; `others` as et al."""
    names = [str(n).strip() for n in (authors if isinstance(authors, list) else str(authors or "").split(" and ")) if str(n).strip()]
    more = any(n.lower() in ET_AL for n in names)
    names = [n[1:-1].strip() if n.startswith("{") and n.endswith("}") else n for n in names if n.lower() not in ET_AL]
    said = names[0] if len(names) == 1 else " and ".join(names) if len(names) == 2 else ", ".join(names[:-1]) + ", and " + names[-1] if names else ""
    return said + (" et al." if more and said else "")


NO_REFERENCES = "No published work is cited: the study's library holds none."
FIGURE_PLACEMENT = "H"  # factory version 0.57.0: a figure stays right after the paragraph that opens with it (the float package's [H])


def listed_citations(facts: dict) -> list:
    """The works the References, the .bib and the LaTeX's \\nocite list (factory version 0.59.0, the trial's fault F): in a draft in full, only
    those its text cites (`cited`, worked out from the draft as merged); in the skeleton, every work of the library, which is what can be cited."""
    cited = facts.get("cited")
    return [c for c in facts.get("citations") or [] if cited is None or c["key"] in cited]


def cited_in_text(md: str, facts: dict, entries: list) -> list:
    """The ids of the works a draft cites, in the order of the library: in a part of the prose (not the tool's own sections, its notes or
    the References) and the data citations Open Research names."""
    tool = tool_texts(facts)
    found = {i for _, _, ids in citing_sentences(md, tool, entries) for i in ids} | set((facts.get("open_research") or {}).get("data_citations") or [])
    return [c["key"] for c in facts.get("citations") or [] if c["key"] in found]


def reference_line(c: dict) -> str:
    """One item of the References, as the tool writes it from the study's library."""
    title = str(c["title"]) + ("" if str(c["title"]).rstrip()[-1:] in "?!." else ".")
    return (f"{names_in_words(c.get('authors_list') or c['authors']) or c['title']} ({c.get('year_label') or c['year'] or 'n.d.'}). {title}" + (f" {c['where']}." if c.get("where") else "")
            + (f" Accessed {c['accessed']['in_words']}." if (c.get("accessed") or {}).get("in_words") else "") + f" <{c['link']}>")


def render_md(blocks: list, facts: dict) -> str:
    cites = {c["key"]: c for c in facts.get("citations") or []}
    out, n = [], [0, 0]
    for kind, x in blocks:
        if kind == "stamp":
            out += [f"> **{x}**", ""]
        elif kind == "title":
            out += [f"# {cite_md(x, cites)}", "", f"*{FOR_YOU}: the authors and their affiliations.*", ""]
        elif kind == "h":
            out += [f"## {x}", ""]
        elif kind == "h1":
            n[0], n[1] = n[0] + 1, 0
            out += [f"## {n[0]} {x}", ""]
        elif kind == "h2":
            n[1] += 1
            out += [f"### {n[0]}.{n[1]} {x}", ""]
        elif kind == "hs":
            out += [f"### {x}", ""]
        elif kind == "evidence":
            out += [f"- {i}" for i in x] + [""]
        elif kind == "table":
            out += ["| " + " | ".join(x[0]) + " |", "|" + "---|" * len(x[0])] + ["| " + " | ".join(r) + " |" for r in x[1:]] + [""]
        elif kind == "p":
            out += [cite_md(x, cites), ""]
        elif kind == "note":
            out += [f"*{x}*", ""]
        elif kind == "list":
            out += [f"- {cite_md(i, cites)}" for i in x] + [""]
        elif kind == "figure":
            out += [f"![Figure {x['n']}]({x['dest']})", "", f"**Figure {x['n']}.** {cite_md(x['caption'], cites)}", ""]
        elif kind == "references":
            out += ["## References", ""]
            out += [f"- {reference_line(c)}" for c in listed_citations(facts)] or [f"- {NO_REFERENCES}"]
            out.append("")
    return "\n".join(out)


SVG_CONVERT = None  # the self-test's stand-in for the converter: a function (the SVG, the PDF to write) -> whether it wrote it
SVG_TOOLS = (("rsvg-convert", lambda s, d: ["rsvg-convert", "-f", "pdf", "-o", str(d), str(s)]),
             ("inkscape", lambda s, d: ["inkscape", str(s), "--export-type=pdf", f"--export-filename={d}"]),
             ("cairosvg", lambda s, d: ["cairosvg", str(s), "-o", str(d)]),
             ("magick", lambda s, d: ["magick", str(s), str(d)]), ("convert", lambda s, d: ["convert", str(s), str(d)]))


def svg_to_pdf(src: Path, dest: Path) -> bool:
    """An SVG figure converted to PDF for the LaTeX, with a tool at hand (rsvg-convert, inkscape, cairosvg, ImageMagick); whether one did."""
    if SVG_CONVERT is not None:
        return bool(SVG_CONVERT(src, dest))
    for name, argv in SVG_TOOLS:
        if not shutil.which(name):
            continue
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            done = subprocess.run(argv(src, dest), capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
            if done.returncode == 0 and dest.is_file() and dest.stat().st_size:
                return True
        dest.unlink(missing_ok=True)
    return False


def png_shape(f: Path) -> float | None:
    """A PNG's height over its width, from its header; None for another kind of file or one that cannot be read."""
    with contextlib.suppress(OSError, ValueError):
        head = f.read_bytes()[:24]
        if head[:8] == b"\x89PNG\r\n\x1a\n" and int.from_bytes(head[16:20], "big"):
            return int.from_bytes(head[20:24], "big") / int.from_bytes(head[16:20], "big")
    return None


# After the review of 0.57.0 (M5, L1, L2): how a figure is set, and how it stays with its paragraph. A figure is no wider than 0.9 of the line
# and no taller than 0.55 of the page's text height, its shape kept, so a tall one never runs off the page. The last three lines of the
# paragraph before it, the figure and its caption are one piece no page break divides (e-TeX's \widowpenalties for the lines, a
# \nopagebreak before the [H] figure): when the piece does not fit on what is left of a page, the page breaks inside the paragraph, which so
# begins on the page before; no room is asked before the paragraph, and no page ends early for a whole paragraph.
FIGURE_SIZE = "width=0.9\\linewidth,height=0.55\\textheight,keepaspectratio"
KEEP_LINES = "\\widowpenalties 3 10000 10000 0"  # the last three lines of a paragraph stay together
TALL_FIGURE = 1.1  # a figure whose height is more than this many times its width is flagged: the height's limit makes it narrow


def tall_figures(figs: list) -> list:
    return [f for f in figs if isinstance(f.get("shape"), (int, float)) and f["shape"] > TALL_FIGURE]


def tall_figure_flag(f: dict) -> str:
    return (f"the figure {f.get('id') or f.get('dest')} is much taller than it is wide (its height is {float(f['shape']):.2f} times its width): it is "
            "set no taller than 0.55 of the page's text height, so it comes out narrow, with white beside it; a figure wider than tall reads "
            "better under its paragraph (the plan's `size`, width then height)")


TABLE_COLUMNS = 6  # the most columns of one table in the LaTeX draft: the first and five more; a wider one is set as several
HEAD_WRAPS = 12  # in a table of four columns or more, a head of more characters than this, and longer than what its column holds, is set
#                 in a narrow box on up to three lines (a table of two columns, such as the identifiers and checksums, keeps its heads whole)


def table_parts(rows: list, most: int = TABLE_COLUMNS) -> list:
    """A table as the LaTeX draft sets it (after the recheck of 0.57.0, T9: the simulation's cases, nine columns with worded heads, were
    scaled to the line until the type was about 3 points). A table of more than `most` columns is given as several, each with the
    first column and an even share of the others, in their order."""
    n = len(rows[0]) - 1
    if n < most:
        return [rows]
    size = -(-n // -(-n // (most - 1)))
    return [[[r[0]] + list(r[1 + i:1 + i + size]) for r in rows] for i in range(0, n, size)]


def tex_table(rows: list) -> list:
    """The LaTeX of a table: each part of it (`table_parts`) centred, a worded head set on up to three lines so that its column stays
    narrow, and the whole scaled down only if it is still wider than the line."""
    out = []
    for part in table_parts(rows):
        wraps = [len(part[0]) >= 4 and len(str(c)) > max([HEAD_WRAPS] + [len(str(r[n])) for r in part[1:] if n < len(r)]) for n, c in enumerate(part[0])]
        heads = [tex(part[0][0])] + ["\\parbox[b]{1.9cm}{\\raggedleft " + tex(c) + "\\strut}" if wraps[n] else tex(c) for n, c in enumerate(part[0]) if n]
        out += ["\\begin{center}", "\\fittable{\\begin{tabular}{l" + "r" * (len(part[0]) - 1) + "}", " & ".join(heads) + " \\\\ \\hline"]
        out += [" & ".join(tex(c) for c in r) + " \\\\" for r in part[1:]] + ["\\end{tabular}}", "\\end{center}", ""]
    return out


# After the trial of 0.58.0 (T16): with T1 encoding and no outline fonts the PDF was set in bitmap fonts with no Unicode map, so its text
# layer lost the quotation marks and the fi and ff ligatures ("separately tted"); a reader who copies, searches or listens gets other words.
# Latin Modern (outline fonts) and a Unicode map for each glyph, each only where it is installed, and the map only under pdfTeX.
TEXT_LAYER = ("\\IfFileExists{cmap.sty}{\\usepackage{cmap}}{}",  # before fontenc, as cmap asks
              "\\IfFileExists{lmodern.sty}{\\usepackage{lmodern}}{}",
              # the primitive form of \\input: TeX's own table of glyph names, which `--check` does not follow as a file of the draft's
              "\\ifdefined\\pdfgentounicode\\IfFileExists{glyphtounicode.tex}{\\input glyphtounicode \\pdfgentounicode=1}{}\\fi")


def render_tex(blocks: list, facts: dict) -> str:
    venue, cites = facts["venue"], {c["key"]: c for c in facts.get("citations") or []}
    cls = venue["class"] if venue["class_installed"] else "article"
    t = [f"% {tex(facts['stamp'])}"]
    if not venue["class_installed"]:
        t.append(f"% The venue's class ({venue['class']}.cls) is not installed here, so this draft uses the plain article class.")
    t += {"agujournal2019": ["\\documentclass[draft]{agujournal2019}", "\\usepackage{url}", "\\journalname{Geophysical Research Letters}"],
          "iopart": ["\\documentclass[12pt]{iopart}", "\\usepackage{graphicx}", "\\usepackage[round,authoryear]{natbib}", "\\usepackage{url}"]}.get(
        cls, ["\\documentclass[11pt]{article}", *TEXT_LAYER[:1], "\\usepackage[T1]{fontenc}", *TEXT_LAYER[1:], "\\usepackage{textcomp}",
              "\\usepackage[margin=1in]{geometry}", "\\usepackage{graphicx}", "\\usepackage[round,authoryear]{natbib}", "\\usepackage{url}",
              "\\setlength{\\emergencystretch}{3em}"])
    t.append("\\usepackage{float}")  # factory version 0.57.0: each figure [H], where its paragraph puts it, never floated into another section
    # a table wider than the line is scaled down to it; a narrower one keeps its size (it was scaled up to the line before 0.57.0)
    t += ["\\newsavebox{\\sftable}", "\\newcommand{\\fittable}[1]{\\sbox{\\sftable}{#1}\\ifdim\\wd\\sftable>\\linewidth"
          "\\resizebox{\\linewidth}{!}{\\usebox{\\sftable}}\\else\\usebox{\\sftable}\\fi}"]
    title = next((x for k, x in blocks if k == "title"), facts["study"])
    stamp = next((x for k, x in blocks if k == "stamp"), facts["stamp"])
    if cls == "agujournal2019":
        t += ["\\begin{document}", f"\\title{{{cite_tex(title, cites)}}}", "\\authors{}", "\\maketitle"]
    else:
        t += ["\\pagestyle{myheadings}", f"\\markright{{{tex(RUNNING_HEAD)}}}", f"\\title{{{cite_tex(title, cites)}}}", "\\date{}",
              "\\author{}", "\\begin{document}", "\\maketitle", "\\thispagestyle{myheadings}"]
    authors = next((x for k, x in blocks if k == "authors" and x), None)  # your authors line, when you wrote one (0.54.0)
    t += [f"\\noindent\\fbox{{\\parbox{{0.97\\linewidth}}{{\\small {tex(stamp)}}}}}", "",
          f"\\noindent {tex(authors)}" if authors else f"\\noindent\\emph{{{FOR_YOU}: the authors and their affiliations.}}", ""]
    abstract_next = False
    for at, (kind, x) in enumerate(blocks):
        if kind in ("stamp", "title", "authors"):
            continue
        if kind == "h" and x == "Abstract":
            abstract_next = True
            continue
        if abstract_next and kind == "p":
            t += ["\\begin{abstract}", cite_tex(x, cites), "\\end{abstract}", ""]
            abstract_next = False
            continue
        if kind == "h" and x == "Key Points" and cls == "agujournal2019":
            t.append("% key points follow, as the AGU class sets them")
        if kind == "h":
            t += [f"\\section*{{{tex(x)}}}"]
        elif kind == "h1":
            t += [f"\\section{{{tex(x)}}}"]
        elif kind == "h2":
            t += [f"\\subsection{{{tex(x)}}}"]
        elif kind == "hs":
            t += [f"\\subsection*{{{tex(x)}}}"]
        elif kind == "evidence":
            t += ["\\begin{itemize}"] + [f"\\item {tex(i)}" for i in x] + ["\\end{itemize}", ""]
        elif kind == "table":
            t += tex_table(x)
        elif kind == "p" and at + 1 < len(blocks) and blocks[at + 1][0] == "figure":  # its last lines stay with the figure that follows
            t += ["{" + KEEP_LINES + "\\relax", cite_tex(x, cites), "\\par}\\nopagebreak", ""]
        elif kind == "p":
            t += [cite_tex(x, cites), ""]
        elif kind == "note":
            t += [f"\\noindent\\emph{{{tex(x)}}}", ""]
        elif kind == "list":
            t += ["\\begin{itemize}"] + [f"\\item {cite_tex(i, cites)}" for i in x] + ["\\end{itemize}", ""]
        elif kind == "figure":
            inc = f"\\includegraphics[{FIGURE_SIZE}]{{{x.get('tex_dest') or x['dest']}}}"  # an SVG as the PDF it was converted to
            t += [f"\\begin{{figure}}[{FIGURE_PLACEMENT}]", "\\centering", inc, f"\\caption{{{cite_tex(x['caption'], cites)}}}", "\\end{figure}", ""]
        elif kind == "references":
            listed = [c["key"] for c in listed_citations(facts)]
            if listed:
                t += [f"\\nocite{{{','.join(listed)}}}", f"\\bibliographystyle{{{venue['bst'] if venue['class_installed'] else 'plainnat'}}}", "\\bibliography{references}", ""]
            else:
                t += ["\\section*{References}", NO_REFERENCES, ""]
    t += ["\\end{document}", ""]
    return "\n".join(t)


def tex_problems(text: str) -> list:
    """A simple test that a .tex file is well formed: braces balance (an escaped brace apart), each \\begin has its \\end in order, and
    the document begins and ends."""
    p, depth = [], 0
    body = re.sub(r"\\[{}%&$#_]", "", re.sub(r"(?m)(?<!\\)%.*$", "", text))
    for ch in body:
        depth += {"{": 1, "}": -1}.get(ch, 0)
        if depth < 0:
            p.append("a closing brace with no opening one")
            break
    if depth > 0:
        p.append(f"{depth} brace(s) not closed")
    stack = []
    for kind, env in re.findall(r"\\(begin|end)\{([^}]*)\}", body):
        if kind == "begin":
            stack.append(env)
        elif not stack or stack.pop() != env:
            p.append(f"\\end{{{env}}} does not close the environment opened before it")
            break
    if stack:
        p.append("environments not closed: " + ", ".join(stack))
    if "\\documentclass" not in body or "\\begin{document}" not in body:
        p.append("no \\documentclass or \\begin{document}")
    return p


def words_template(facts: dict) -> str:
    """The words file's slots, each with what it holds and its limit, for the analyst to fill."""
    v = facts["venue"]
    has_sim = bool(facts.get("simulation"))
    became = bool((facts.get("simulation") or {}).get("became_an_estimate"))
    reading_slots = bool((facts.get("from_readings") or {}).get("on") and (facts.get("from_readings") or {}).get("ready"))  # factory version 0.59.0
    lines = [f"# The words of the paper draft of {facts['study']}, for {v['name']}. Write each slot from {FACTS_FILE}, by the style guide of",
             "# the skill draft-from-facts; then run `sf.py paper-draft --words <this file>`. Cite as [@key] or @key, keys from",
             "# the fact sheet's citations. " + ("The Introduction and the Discussion are drafted from the readings, as a draft for the authors to rewrite."
                                                 if reading_slots else "The Introduction and the Discussion are the scientist's: they are not slots."),
             "title: \"\"", ]
    if v["key_points"]:
        lines += [f"key_points:    # 1 to {v['key_points']}, each at most {v['key_point_chars']} characters, no abbreviations", "  - \"\""]
    lines.append(f"plain_summary: \"\"   # {'needed' if v['plain_summary'] else 'optional'}, at most {v['plain_summary_words']} words, for a reader outside the field")
    lines.append(f"abstract: \"\"   # {('at most ' + str(v['abstract']) + ' words') if v['abstract'] else 'no limit stated by the venue'}")
    relied = [f"@{c['key']} ({c['role']}, in {c['goes_in']}: {c['must_say']})" for c in facts.get("citations") or [] if c.get("role") in RELIED_ON]
    if relied:
        lines += ["# The works the analysis relied on, from the study's library: each is cited, or the draft is refused:"] + [f"#   {x}" for x in relied]
    outside = (facts.get("method") or {}).get("not_part_of_the_plan") or []
    if outside:
        lines += ["# Not part of the plan (the fact sheet's method.not_part_of_the_plan): Methods says so once, naming each figure; a caption need not:"
                  ] + [f"#   {x}" for x in outside]
    if reading_slots:
        lines.append("introduction: \"\"   # a draft for the authors to rewrite: an argument built on how the published results divide "
                     "(literature.how_the_results_divide and literature.readings), ending on what this design can and cannot test")
    lines += ["data: \"\"   # the data and their provenance: products, releases, versions, the change between them, the windows",
              "methods: \"\"   # past tense: the quantity, the estimator, the interval, when it was preregistered and analysed"]
    if has_sim:
        lines.append("simulation: \"\"   # the simulation study: cases, runs, the criteria fixed before it ran, what it measured")
    if became:
        lines.append("from_test_to_estimate: \"\"   # why the test became an estimate before the later data were read")
    if facts.get("figure_plan"):
        lines += ["# Results: one paragraph per figure of the approved plan, in its order, separated by a blank line. Each leads with the finding",
                  "# its figure carries and names the figure in that first sentence, in the text or in parentheses (Figure 1), not \"Figure 1 shows\":"
                  ] + [f"#   Figure {i}: {f['message']}" for i, f in enumerate(facts["figures"], 1)]
    if facts.get("genre"):
        g = facts["genre"]
        lines += [f"# The genre is {g['name']}: Methods in at most {g['methods_paragraphs']} paragraphs with the preregistration in one; the",
                  "# simulation study in full, how a test became an estimate and the sensitivity analyses go to the Supporting Information."]
    lines += ["results: \"\"   # the estimate with its interval at the fact sheet's digits, and the figures by number",
              "sensitivity: \"\"   # optional: analyses not preregistered (sensitivity_not_preregistered), labelled as such",
              *(["discussion: \"\"   # a draft for the authors to rewrite: from the Results, the limits the record holds and the readings; a work that "
                 "contradicts the result is discussed, not only named"] if reading_slots else []),
              "conclusions: \"\"",
              f"figures: [{', '.join(f['id'] for f in facts.get('figures') or [])}]   # the figures to show, in order" + (f"; at most {v['figures']}" if v["figures"] else ""),
              "captions: {}   # a figure's id: its caption, where the fact sheet's caption is not a paper's",
              "notice: \"\"   # optional: one sentence the reader must see with the stamp (in the header and Open Research only)", ""]
    return "\n".join(lines)


def factory_version() -> str | None:
    """The version of the factory beside these tools, as its factory.yaml says (for a task that says which tools wrote it)."""
    try:
        return str((yaml.safe_load((FACTORY / "factory.yaml").read_text()) or {}).get("version"))
    except (OSError, yaml.YAMLError, AttributeError):
        return None


def referee_task(facts: dict, out: Path, study: Study, writer_model: str | None = None) -> str:
    """The task the coordinating agent gives the review agent in a fresh context, for the referee pass: the draft, the record and the works,
    what each work concludes as the scientist confirmed it, and the framing question; never the writer's own account or working files."""
    sample = facts.get("writing_sample")
    concl = confirmed_conclusions(Manuscript(out))
    return "\n".join([
        f"# The referee pass on the paper draft of {facts['study']}",
        "",
        "You are the review agent (factory/agents/review/agent.md), in a fresh context: you did none of this study and wrote none of "
        "this draft. Follow the skill referee-a-paper-draft.",
        "",
        f"Read, as a referee for {facts['venue']['name']} would: {out / 'draft.md'}, then the fact sheet {out / FACTS_FILE}, then the "
        f"study's record in {study.d} (the plan, the output records, the finding, the result page), and the study's library "
        f"({study.d / LIBRARY_FILE}) with the passages it keeps. Do not read the analyst's account of the work (record/analyst/), the "
        f"writer's (record/writer/), or the writer's own working files beside the draft ({CITATIONS_FILE}, {WORDS_COPY}, {PROVENANCE_FILE}, "
        "reading-notes.md, the folder reading-notes/, how-the-results-divide.yaml and a routine's briefs): judge the draft against the record and the "
        "works, not against what its authors say of it.",
        "",
        # after the trial of 0.58.0 (its note 1): a task copied with its study names the old place and an older factory
        f"Written on {now()[:10]} by the tools of factory version {factory_version()} for the study at {study.d} and the draft at {out}. If you "
        "are in another repository, or its factory is at another version, do not run the command below: ask the coordinating agent for the "
        "task to be written again.",
        "",
        # factory version 0.58.0: the referee's two outside checks (the skill referee-a-paper-draft, steps 6 and 7)
        "Check outside the draft: each work that carries a claim in the Introduction, Results or Discussion read at its publisher's or a "
        "repository's page and marked in a table of works with a column headed Mark (confirmed, exists but miscited, could not verify, not found, "
        f"not checked), with the address read; the headline numbers recomputed from the data with code of your own, in {out / 'referee'}/; and "
        "each statement the draft makes about the study's own process checked against the study log and this draft's manuscript log."
        + (f" The draft was written by a writer that declared the model {writer_model}: if you run on it too, say so in your report's first "
           "paragraph (a fresh context, not a different mind)." if writer_model else ""),
        "",
        *([f"The {in_a_list((facts.get('from_readings') or {}).get('drafted') or [])} {'was' if len((facts.get('from_readings') or {}).get('drafted') or []) == 1 else 'were'} "
           "drafted by the writer from its reading notes on the cited works, each under one line that marks it as a draft for the authors to rewrite: "
           "referee its paragraphs as you would any of the writer's, and say whether the Introduction is an argument or a list of works.", ""]
          if (facts.get("from_readings") or {}).get("drafted") else []),
        *(["What each work concludes, as the scientist confirmed it, with the passage it rests on:"]
          + [f"- {c['in_a_sentence']}: " + "; ".join(f"{x['says']} ({x['direction']}; {x['passage']})" for x in concl.get(c["key"]) or [])
             for c in facts.get("citations") or [] if concl.get(c["key"])] + [""] if concl else []),
        "Ask of every sentence that credits a work: does the passage it rests on say this, and does the sentence keep the direction of what the "
        "work concludes? And of the draft as a whole: does it set works against each other, or together, in a way their passages do not "
        "support? Flag each as not-in-the-record.",
        "",
        *[x for n, f in enumerate(facts.get("figures") or [], 1) if f.get("drawn_by") == FREE_CODE
          for x in (f"Figure {n} ({f['id']}) was {FREE_CODE}: the tool did not draw it, and did not check what it shows. Check every value, "
                    "label and sign it shows against the output records its plan names, and flag each one they do not hold as not-in-the-record.", "")],
        ("Follow the voice of the scientist's own writing in " + str(sample) + ": flag a line that does not sound like it.") if sample else
        "No sample of the scientist's own writing is set (outputs.paper_draft.writing_sample); judge the voice by the field's register.",
        "",
        *([f"The study's library marks {', '.join(c['in_a_sentence'] for c in facts.get('citations') or [] if c.get('role') == 'contradicts')} "
           "as contradicting the result: in the Discussion, is each discussed (why the results differ), or only named? Flag a work only named "
           "as not-in-the-record.", ""] if any(c.get("role") == "contradicts" for c in facts.get("citations") or []) else []),
        *([f"This study tests a claim of the scientist's own work, {own_claim_of(study.events())['cited']} "
           f"({own_claim_of(study.events())['candidate']}): \"{own_claim_of(study.events())['claim']}\" Ask whether the draft reads the result "
           "more kindly to that claim than the record allows, and whether it says plainly that the claim was the authors' own. The tool "
           "checked the held-out data against the scientist's seeded datasets; what it cannot check is yours: write a line that begins "
           f"`Confirmation bias:`, in at least {BIAS_LINE_WORDS} words of your own, on the choices that favour the claim and a reading kinder "
           "to it than the record allows.", ""]
          if own_claim_of(study.events()) else
          ["This study does not test a claim of the scientist's own work, as its record stands: no line on confirmation bias is required.", ""]),
        *(["How much of each work was read, as whoever found it said: " + read_lines(facts.get("literature"))[0] + " A passage taken from an "
           "excerpt or an abstract was checked against nothing else: read each such work at the address its entry gives before you judge a "
           "sentence that credits it, and say in your report how much of each you could read.", ""] if read_lines(facts.get("literature")) else []),
        *(["The retraction of these works could not be asked when the draft was written; say in your report whether the paper relies on "
           "any of them:"] + [f"- {x}" for x in retraction_lines(facts)[1:]] + [""] if retraction_lines(facts) else []),
        f"Write your report in {out / 'referee'}/REPORT.md and record it with "
        f"`uv run tools/sf.py referee --study {study.d} --file {out / 'referee'}/REPORT.md --by agent:review --model <your model>`.",
        ""])


def paper_out(study: Study, out) -> Path:
    out = Path(out).resolve() if out else beside_the_studies(study, PAPER_FOLDER)
    if out == study.d or out.is_relative_to(study.d):
        raise Refused("the paper draft never goes into the study: name a folder outside it")
    return out


def last_written(out: Path) -> dict | None:
    """The last draft in full the writer wrote, as its manuscript log records it (factory version 0.54.0: the log is the manuscript log)."""
    e = Manuscript(out).last("written")
    return {**e["data"], "by": e["by"], "model": e["model"], "at": e["at"]} if e else None


def md_to_blocks(md: str, facts: dict) -> list:
    """A draft's Markdown read back as the blocks the LaTeX is written from (factory version 0.54.0, for a draft that holds your text): the
    stamp, the title and the authors line, headings, paragraphs, lists, tables, figures with their captions, the references; a citation
    written by author and year is read back as its key, so the LaTeX cites it."""
    marks = []
    for c in facts.get("citations") or []:
        marks += [(c["in_parentheses"], f"[@{c['key']}]"), (c["in_a_sentence"], f"@{c['key']}")]
    marks.sort(key=lambda x: -len(x[0]))

    def keyed(t):
        for form, mark in marks:
            t = t.replace(form, mark)
        return t
    figs = {f.get("dest") or f.get("file"): f for f in facts.get("figures") or []}
    out, units, i, after_title = [], md_units(md), 0, False
    while i < len(units):
        u, t = units[i], units[i]["text"]
        i += 1
        if t.startswith("> **") and t.endswith("**"):
            out.append(("stamp", t[4:-2]))
        elif t.startswith("# "):
            out.append(("title", keyed(t[2:].strip())))
            after_title = True
            continue
        elif after_title and not t.startswith("#"):
            note = t.strip("*")
            out.append(("authors", None if note.startswith(FOR_YOU) else norm(t)))
        elif t.startswith("## References"):
            out.append(("references", None))
            while i < len(units) and units[i]["kind"] == "item":
                i += 1
        elif re.match(r"## \d+ ", t):
            out.append(("h1", re.sub(r"^## \d+ ", "", t)))
        elif t.startswith("## "):
            out.append(("h", t[3:].strip()))
        elif re.match(r"### \d+\.\d+ ", t):
            out.append(("h2", re.sub(r"^### \d+\.\d+ ", "", t)))
        elif t.startswith("### "):
            out.append(("hs", t[4:].strip()))
        elif u["kind"] == "item":
            items = [keyed(t[2:])]
            while i < len(units) and units[i]["kind"] == "item":
                items.append(keyed(units[i]["text"][2:]))
                i += 1
            out.append(("list", items))
        elif t.startswith("|"):
            rows = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in t.splitlines() if not re.fullmatch(r"\|?(?:-+\|)+", ln.strip())]
            out.append(("table", rows))
        elif t.startswith("!["):
            m = re.match(r"!\[Figure (\d+)\]\(([^)]*)\)", t)
            cap = ""
            if i < len(units) and units[i]["text"].startswith("**Figure"):
                cap = re.sub(r"^\*\*Figure \d+\.\*\*\s*", "", units[i]["text"])
                i += 1
            if m:
                out.append(("figure", {**figs.get(m.group(2), {}), "n": int(m.group(1)), "dest": m.group(2),
                                       "caption": with_free_code_note(figs.get(m.group(2), {}), keyed(norm(cap)))}))
        elif t.startswith("*") and t.endswith("*") and "\n" not in t:
            out.append(("note", t.strip("*")))
        else:
            out.append(("p", keyed(norm(t))))
        after_title = False
    return out


def write_paper_draft(study: Study, factory=None, out: Path | None = None, words_file=None, by: str | None = None, rewrite: list = (),
                      told: tuple = (None, None)) -> Path:
    """Write the paper draft beside the studies (paper-drafts/<STUDY>/): the fact sheet, and the whole outline as draft.md, draft.tex
    and references.bib; with the writer's words file, the draft in full once its prose passes the checks; without it, the skeleton with
    what to write in each part. Each version is kept and recorded in the manuscript log (factory version 0.54.0). Once a version of yours
    is in git, the writer's draft is merged into it unit by unit: what you wrote, changed, moved or deleted stands, the tool's sections
    included, unless you said a unit may change (--rewrite-yours); the skeleton is no longer written. It never edits the finding."""
    plan = study.plan()
    paper_facts(study, plan, study.events(), factory)  # refused before the unblinding, before anything is asked or written
    out = paper_out(study, out)
    unchecked = ask_retractions(Library.of_study(study.d), None, by, study.model) if by and study_library(study) else []  # 0.53.0: asked again before a draft
    held = library_draft_problems(study)
    if held:
        raise Refused("the study's library does not hold up: " + "; ".join(held) + ". Nothing was written")
    m = Manuscript(out)
    earlier_paper_gone(out, m)  # factory version 0.60.1: a paper folder found gone is said, with what to do
    if m.versions():
        sync_your_versions(study, out, m, by, study.model)
    yours_exist = any(e["kind"] == "version.yours" for e in m.versions())
    if yours_exist and not words_file:
        raise Refused("the draft holds versions of yours, so the skeleton is not written again: the writer writes the next draft from its words "
                      "(`--words`), which keeps your text. Nothing was written")
    ev = study.events()
    facts = deposit_as_stated(paper_facts(study, plan, ev, factory), answered_flags(m))
    facts["retraction_not_checked_now"] = unchecked
    live = [e for e in study_library(study) if (e.get("retraction") or {}).get("status") != RETRACTED]
    # factory version 0.59.0: what the last run that read the works left (the accepted notes and how the published results divide), and
    # whether the writer may draft the Introduction and the Discussion from it (the setting, and that there is something to draft from)
    readings = readings_for_the_paper(out)
    facts["from_readings"] = {"on": bool(output_settings_of(factory)["paper_draft"].get("draft_from_readings", True)), "ready": bool(readings),
                              "stands": sorted(stands_said(m))}
    if readings:
        by_id = {e["id"]: e for e in live}
        facts["literature"]["how_the_results_divide"] = {**readings["divides"], "confirmed": readings["confirmed"], "routine": readings["routine"], "run": readings["run"]}
        facts["literature"]["readings"] = [
            {"work": i, "cited": cited_forms(by_id[i], live)[0] if i in by_id else i, "concludes": n["concludes"], "second_half": n["second_half"],
             **({"leaves_open": n["leaves_open"]} if n.get("leaves_open") else {}), "numbers": n["numbers"], "may": n["use"]["may"], "may_not": n["use"]["may_not"],
             "held": n["evidence"]["held"], "read": n["evidence"]["read"]} for i, n in readings["notes"].items()]
    facts["open_research"]["data_citations"] = list(dict.fromkeys(ids[0] for ids in (product_cited(prod, live) for prod in products_used(m, study)) if ids))
    genre = paper_genre(factory)
    if genre:
        facts["genre"] = json.loads(json.dumps(genre))  # tuples as lists, at every depth, for the fact sheet's YAML
    state = products_state(m, study)
    if words_file and (genre or {}).get("literature") and not state["said"]:  # after the review, M6: the find step is not skipped in silence
        raise Refused(f"{genre['name']} cites more than the works an analysis relied on: find the literature first (the skill find-the-literature; "
                      "`sf.py library find --list`, then --file and --confirm), or, when the study's library is complete as it stands, record the "
                      "scientist's word on which data products the study used (`sf.py library find --products <each product> --told-by <their name> "
                      "--in-words \"<what they said>\"`, or --no-products). Nothing was written")
    planned = plan_figures_for_draft(out) if (out / MANUSCRIPT_LOG).is_file() else None
    if planned is not None:
        facts["figures"], facts["figure_plan"] = planned, True
    facts["method"]["not_part_of_the_plan"] = not_in_the_plan(facts)  # for Methods to say once
    drawn_on = figures_drawn_on(study, planned, facts)
    if drawn_on and facts.get("simulation") is not None:
        facts["simulation"]["drawn_on_by_figures"] = drawn_on
    elif drawn_on:
        facts["simulation"] = {"drawn_on_by_figures": drawn_on}
    words = None
    if words_file:
        src = Path(words_file).resolve()
        try:
            words = yaml.safe_load(src.read_text())
        except (OSError, yaml.YAMLError) as e:
            raise Refused(f"the words file {words_file} cannot be read as YAML ({' '.join(str(e).split())[:120]})")
        problems = paper_words_problems(words, facts, [e for e in study_library(study) if (e.get("retraction") or {}).get("status") != RETRACTED],
                                        mine_in(history_of(m)) if yours_exist else frozenset())
        if problems:
            raise Refused("the draft's words are not yet a paper's: " + "; ".join(problems) + ". Nothing was written")
        facts["from_readings"]["drafted"] = [sec for slot, sec in READING_SLOTS.items() if str(words.get(slot) or "").strip()]
    for f in facts["figures"]:
        if f.get("source") != "the figure plan":
            f["dest"] = (Path("figures") / Path(f["file"]).name).as_posix()
    writer = by[6:] if words and str(by or "").startswith("agent:") else None
    if writer:
        model_now = study.model or Study.default_model
        # factory version 0.58.0 (T19): every model the writer declared across the manuscript log, in order, the one drafting now last
        models = list(dict.fromkeys([e.get("model") for e in m.events() if e["kind"] in ("written", "skeleton") and e.get("by") == by and e.get("model")]
                                    + [model_now]))
        facts["drafted_by"] = {"agent": writer, "model": model_now, **({"models": models} if len(models) > 1 else {})}  # for the Use of AI statement
    meta = {"by": by, "model": study.model, "at": now()}
    last = m.versions()[-1] if m.versions() else None
    last_writer = m.last("written", "skeleton")
    latest_md = m.text_of(last) if last else None
    history = history_of(m)
    mine = mine_in(history) if yours_exist else set()
    if yours_exist:  # factory version 0.59.0 (the review's M2): a paragraph drafted from the readings that you said stands is yours in the merge,
        # kept until you release it, as a paragraph you edited is
        stood = stands_said(m)
        mine |= {norm(u["text"]) for u in md_units(latest_md or "") if sha_text(norm(u["text"])) in stood}
    deleted = deleted_in(m, history) if yours_exist else {}
    # factory version 0.58.0 (T22): a deletion a release answered (the writer's unit put back on the scientist's word) no longer counts in
    # later drafts, so a later change of the writer's unit there reaches the paragraph
    cleared = {c for e in m.events() if e["kind"] == "written" for c in ((e["data"].get("rewrote_yours") or {}).get("cleared") or [])}
    deleted = {k: s for k, s in deleted.items() if sha_text(k) not in cleared}
    earlier = {norm(u["text"]) for whose, _, t in history if whose == "writer" for u in md_units(t)}
    released = []
    if yours_exist:
        released, p = released_units([u for u in md_units(latest_md) if norm(u["text"]) in mine]
                                     + [{"section": "", "kind": "block", "text": k, "deleted": True} for k in deleted], list(rewrite or ()))
        if p:
            raise Refused("; ".join(p) + ". Nothing was written")
        if released and not told[0]:
            raise Refused("--rewrite-yours is the scientist's word, asked first: give it with --told-by and --in-words. Nothing was written")
    elif rewrite:
        raise Refused("--rewrite-yours names a unit of yours, and the draft holds no version of yours yet. Nothing was written")
    if released:  # factory version 0.59.0 (the trial's fault A): the origins of this draft already know what you released
        meta["rewrote_yours"] = {"units": [sha_text(norm(r["text"])) for r in released]}

    def compose(statement):
        pure = render_md(draft_blocks(facts, words, writer, None, statement), facts)
        if not yours_exist:
            return pure, pure, [], [], []
        return (pure, *merge_into(latest_md, writer_text(m, last_writer), pure, mine, released, deleted, earlier))
    pure, merged, skipped, elsewhere, restored = compose(None)
    statement = None
    if words:  # factory version 0.59.0 (the trial's fault F): the References, the .bib and the counts of works read hold only the works the text cites
        facts["cited"] = cited_in_text(merged, facts, live)
        # the review's M1: a section is marked as a draft while the merged draft holds a paragraph of it drafted from the readings that is neither
        # edited nor said to stand (as the flag says), not while the writer's words hold one
        facts["from_readings"]["marked"] = sorted({p["section"] for p in provenance_of(out, merged, facts, extra=[("writer", meta, pure)], entries=live)["paragraphs"]
                                                   if p["origin"] == DRAFTED_FROM_READINGS and not p.get("stands")})
        facts["literature"] = {**literature_read([e for e in live if e["id"] in facts["cited"]]),
                               **{k: v for k, v in facts["literature"].items() if k in ("how_the_results_divide", "readings")},
                               "not_cited": [c["key"] for c in facts.get("citations") or [] if c["key"] not in facts["cited"]]}
        pure, merged, skipped, elsewhere, restored = compose(None)
        prov = provenance_of(out, merged, facts, extra=[("writer", meta, pure)], entries=study_library(study))
        statement = ai_use_from(prov, writer, study.model, planned or None, read_in_words(facts.get("literature")))
        pure, merged, skipped, elsewhere, restored = compose(statement)
        # factory version 0.59.0: the sections the draft as merged holds drafted from the readings (where the scientist's own text stands, the
        # writer's draft of that section is not applied, and is not said to be there)
        facts["from_readings"]["drafted"] = [sec for sec in YOUR_SECTIONS if any(p["section"] == sec and p["origin"] == DRAFTED_FROM_READINGS
                                                                                 for p in provenance_of(out, merged, facts, extra=[("writer", meta, pure)],
                                                                                                        entries=study_library(study))["paragraphs"])]
    # factory version 0.57.0: the draft is a paper. Nothing of the tool's or the writer's shows a field, a tool's message or an error; each
    # figure is referred to before it appears; every product the study used has its data citation; the genre's kinds of work are flagged
    lit_refused, lit_flags = literature_problems(study_library(study), facts.get("genre"), state["used"], confirmed_conclusions(m),
                                                 answered_flags(m), state["asked"])
    cite_keys = {c["key"] for c in facts.get("citations") or []}
    names = leak_names(facts, study_records(study))
    leaks = leak_problems(pure, (), names)
    order = figure_order_problems(draft_blocks(facts, words, writer, None, statement)) if words else []
    if leaks or order or (words and lit_refused):
        raise Refused("the draft is not yet a paper: " + "; ".join(leaks + order + (lit_refused if words else [])) + ". Nothing was written")
    moved = kept_in_place(latest_md, merged, mine, released) if yours_exist else []
    freed = {norm(r["text"]) for r in released}
    # factory version 0.59.0 (the trial's fault A): an earlier version of a unit you released (a near copy of it in a version of yours) is
    # released with it, so the writer's paragraph that takes its place is not refused as a copy of what you had before you edited it
    freed |= {x for x in mine if freed and x not in freed and near(x, list(freed))}
    notice = norm((words or {}).get("notice") or "")
    for u in md_units(pure) if yours_exist else []:  # a copy of yours, exact or near, is yours (the recheck's R2)
        k = norm(u["text"])
        # after the recheck of 0.57.0 (N1): the tool's own sections are not the writer's words. Its Use of AI statement, written again when a
        # count moves, is near the paragraph you made of it; your paragraph stays where it is (`merge_into`), and a flag gives you the count
        if u["section"] in TOOL_SECTIONS and k != notice:
            continue
        hit = k if (k in mine and k not in earlier) else (near(k, mine - freed) if k not in earlier and u["kind"] != "heading" else None)
        if hit and hit not in freed:
            moved.append(f"the writer's words repeat a unit of yours, \"{k[:60]}\" ({u['section'] or 'the head'}), "
                         + ("word for word" if hit == k else f"as a near copy of \"{hit[:50]}\", so edited from yours")
                         + ": your text stays where you put it whatever the writer's words hold there, so the writer keeps its own paragraph in "
                           "that slot (the one it wrote before you changed it), and changes yours only with --rewrite-yours")
    if moved:
        raise Refused("the writer never rewrites or moves your text without asking: " + "; ".join(moved) + ". Nothing was written")
    folder_to_write(out, "paper draft")
    (out / "figures").mkdir(exist_ok=True)
    for f in facts["figures"]:
        if f.get("source") == "the figure plan":
            continue  # drawn into the draft's folder already, from its output records alone
        base = beside_the_studies(study, "notebooks").parent.parent if f.get("from") else study.d
        shutil.copyfile(base / f["file"], out / f["dest"])
    for f in facts["figures"]:  # the shape of each figure as drawn, for the room the LaTeX keeps for it beside its paragraph
        shape = png_shape(out / f["dest"])
        if shape:
            f["shape"] = round(shape, 3)
        if str(f["dest"]).lower().endswith(".svg"):  # after the review, M4: LaTeX cannot include an SVG, and prints no message in its place
            pdf = (out / f["dest"]).with_suffix(".pdf")
            if not svg_to_pdf(out / f["dest"], pdf):
                raise Refused(f"the figure {f['dest']} is an SVG, which LaTeX cannot include, and no tool here could convert it to PDF "
                              f"({', '.join(n for n, _ in SVG_TOOLS)}): install one, or have the figure written as PNG or PDF (with a figure plan "
                              "the tool draws each figure as PNG: `sf.py manuscript figures`). No draft was written")
            f["tex_dest"] = Path(f["dest"]).with_suffix(".pdf").as_posix()
    blocks = draft_blocks(facts, words, writer, None, statement)
    tex_text = render_tex(md_to_blocks(merged, facts) if yours_exist else blocks, facts)
    problems = tex_problems(tex_text)
    if problems:
        raise Refused("the LaTeX draft is not well formed: " + "; ".join(problems) + ". No draft was written")
    only_tex = tex_only_leaks(tex_text, merged, cite_keys, names)  # what the LaTeX would print that draft.md does not show
    if only_tex:
        raise Refused(f"draft.tex shows {', '.join(only_tex)}, which draft.md does not, and which a paper never prints (a field's name, a tool's "
                      "message or an error). No draft was written")
    s1_words = s1_record_words(facts)
    rest = merged  # a label S1 uses and the draft uses nowhere else: once the text, or your own version of the S1 sentence, holds it, no flag
    for line in supplement_lines(facts)[0]:
        rest = rest.replace(line, " ")
    s1_labels = s1_unexplained(facts, rest)
    (out / FACTS_FILE).write_text(yaml.safe_dump(facts, sort_keys=False, allow_unicode=True, width=120))
    (out / "draft.md").write_text(merged)
    (out / "draft.tex").write_text(tex_text)
    (out / "references.bib").write_text("\n\n".join([f"% {facts['stamp']}"] + [bib_entry(c) for c in listed_citations(facts)]) + "\n")
    if words:
        if Path(words_file).resolve() != (out / WORDS_COPY).resolve():  # the tool's own copy given back as the words is already there (L9)
            shutil.copyfile(Path(words_file).resolve(), out / WORDS_COPY)
        (out / TEMPLATE_FILE).unlink(missing_ok=True)
    else:
        (out / TEMPLATE_FILE).write_text(words_template(facts))
    (out / TASK_FILE).write_text(referee_task(facts, out, study, (study.model or Study.default_model) if str(by).startswith("agent:") else None))  # the model the writer declares as it writes this draft, as the manuscript log records it
    prov = provenance_of(out, merged, facts, extra=[("writer", meta, pure)], entries=study_library(study)) if words else None
    (out / NOTES_FILE).write_text(notes_for_the_authors(facts, lit_refused + lit_flags, answered_flags(m))
                                  + ("\n" + started_again_words(m, prov or {}).rstrip("\n") + "\n" if m.last(STARTED_AGAIN) else ""))  # 0.60.1, review M4
    keys, tokens = {c["key"] for c in facts.get("citations") or []}, fact_numbers(facts)
    your_flags = [f"your text: {q}" for u in md_units(merged) if norm(u["text"]) in mine
                  for q in prose_problems(u["section"] or "the head", u["text"], keys, tokens)]
    your_flags += [f"your text: {q}" for q in leak_problems(merged, cite_keys, names) if q not in leak_problems(pure, cite_keys, names)]
    if prov and yours_exist and norm(use_of_ai_block(merged)) in mine and norm(use_of_ai_block(merged)) != norm(use_of_ai_block(pure)):
        your_flags.append(yours_statement_flag(prov, writer))  # the flag the citation check prints, at the draft too
    your_flags += [f"your text: {q}" for u in md_units(merged) if norm(u["text"]) in mine and "copied" not in answered_flags(m)
                   for q in copied_problems(u["section"] or "the head", u["text"], study_library(study))]
    n = len(m.versions()) + 1
    saved = m.keep(merged, n, "writer")
    pure_saved = m.keep(pure, n, "writer-pure")
    m.append(by, study.model, "written" if words else "skeleton", {
        "study": study.d.name, "log_head": f"{ev[-1]['seq']}:{ev[-1]['hash']}", "draft_sha": sha_file(out / "draft.md"), "saved": saved,
        "pure": pure_saved, "pure_sha": sha_file(out / pure_saved), "tex_sha": sha_file(out / "draft.tex"),
        "facts_sha": sha_file(out / FACTS_FILE), "words_sha": sha_file(out / WORDS_COPY) if words else None,
        "words": body_words(words, genre) if words else 0, "venue": facts["venue"]["key"], "genre": (genre or {}).get("key"),
        "figure_plan": bool(planned), "yours_kept": sum(1 for u in md_units(merged) if norm(u["text"]) in mine),
        "not_applied": skipped, "flags": (summary_repeats(words) + results_first_flags(words, facts) + same_reading_flags(words, facts)
                                          + both_numbers_flags(words, facts) + preregistered_flags(words, facts, answered_flags(m))
                                          + copied_word_flags(words, facts, study_library(study), mine, answered_flags(m)) if words else [])
        + your_flags + lit_flags + elsewhere  # words you deleted elsewhere, applied here and named (0.58.0, T20)
        + (drafted_flags(prov) + readings_unconfirmed_flag(prov, readings) if prov else [])  # 0.59.0: a draft for the authors, until they edit it or say it stands
        + [tall_figure_flag(f) for f in tall_figures([x for k, x in blocks if k == "figure"])] + (
            [s1_words_flag(s1_words)] if s1_words else []) + (
            [s1_labels_flag(s1_labels)] if s1_labels else []),
        "rewrote_yours": ({"units": [sha_text(norm(r["text"])) for r in released], "cleared": [sha_text(k) for k in restored],
                           "told_by": told[0], "said": told[1], "standing": TOLD} if released else None),
        "origins": [{k: x.get(k) for k in ("sha256", "section", "origin", "author", "by", "at", "facts")} for x in (prov or {}).get("paragraphs") or []]})
    return out


def readings_unconfirmed_flag(prov: dict, readings: dict | None) -> list:
    """A flag while the draft holds paragraphs drafted from the readings and the scientist has not yet given their word on the notes and
    the paragraph they were drafted from (factory version 0.59.0)."""
    if readings and readings.get("waits_for_the_scientist") and any(p["origin"] == DRAFTED_FROM_READINGS for p in prov["paragraphs"]):
        return [f"the scientist has not yet given their word on the reading notes and the paragraph on how the published results divide, from which the "
                f"Introduction and the Discussion were drafted: put {READINGS_DIGEST} to them and record what they say (`sf.py manuscript readings --confirm`)"]
    return []


def compile_draft(out: Path) -> str:
    """Compile draft.tex where tectonic or pdflatex is installed; the words that say how it went."""
    for engine in ("tectonic", "pdflatex"):
        if not shutil.which(engine):
            continue
        argv = [engine, "draft.tex"] if engine == "tectonic" else [engine, "-interaction=nonstopmode", "-halt-on-error", "draft.tex"]
        done = subprocess.run(argv, cwd=out, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300)
        if engine == "pdflatex" and done.returncode == 0 and shutil.which("bibtex") and "@" in (out / "references.bib").read_text().replace("% ", ""):
            subprocess.run(["bibtex", "draft"], cwd=out, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
            for _ in range(2):  # the references, then their citations in the text
                done = subprocess.run(argv, cwd=out, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300)
        return (f" {engine} compiled it: draft.pdf." if done.returncode == 0 else
                f" {engine} could not compile it (exit {done.returncode}); the .tex is well formed by the tool's test.")
    return " No TeX is installed here, so it was not compiled."


# ---- the draft as it stands, checked against the study's library (factory version 0.53.0) ---------------------------------------
NOT_AUTHORS = set(MONTHS) | {"In", "Since", "From", "Until", "Before", "After", "By", "To", "Of", "The", "Figure", "Figures", "Fig", "Table",
                             "Tables", "Section", "Sections", "Version", "Release", "Supplement", "Equation", "Step", "Page", "Summer", "Winter"}
CITE_NAME = r"[A-Z][\w'\u00c0-\u024f-]+"
CITE_WHO = rf"{CITE_NAME}(?: et al\.?| (?:and|&) {CITE_NAME})?"
CITE_YEAR = r"((?:1[5-9]\d\d|20\d\d)[a-z]?)"
CITE_MORE = r"(?:,\s*(?:pp?\.\s*[\d\u2013-]+|(?:1[5-9]\d\d|20\d\d)[a-z]?))*"
CITED_IN_TEXT = re.compile(rf"({CITE_WHO}) [(\[]{CITE_YEAR}{CITE_MORE}[)\]]")
CITED_IN_PARENS = re.compile(rf"({CITE_WHO}),? {CITE_YEAR}{CITE_MORE}(?=\s*[;)\]])")
CITED_BARE = re.compile(rf"({CITE_NAME}(?: et al\.?| (?:and|&) {CITE_NAME})),? {CITE_YEAR}\b")
CITED_AS_REFERENCE = re.compile(rf"({CITE_NAME}), (?:[A-Z]\.\s?-?)+[^()]{{0,200}}?\({CITE_YEAR}\)")
DOI_IN_TEXT = re.compile(r"(?<![\w/.])(?:https?://(?:dx\.)?doi\.org/|doi:\s*|DOI\s+)?(10\.\d{4,9}/[^\s)>\],;}]+)")
ARXIV_IN_TEXT = re.compile(r"arXiv:\s*(\d{4}\.\d{4,5})", re.I)
CITE_COMMAND = re.compile(r"\\(no)?cite[a-zA-Z]*\*?(?:\[[^\]]*\])*\{([^}]*)\}")


def tool_texts(facts: dict) -> set:
    """The notes and the evidence lists the tool writes into a draft, as plain words: a block that is one of them is the tool's, and
    neither counts as the scientist's paragraph nor is read for citations."""
    out = {plain_words(drafted_mark(sec)) for sec in READING_SLOTS.values()}  # the line that marks a section drafted from the readings (0.59.0)
    for kind, x in draft_blocks(facts, None, None):
        for t in ([x] if kind == "note" else x if kind == "evidence" else []):
            out.add(plain_words(t))
    return out


def plain_words(t: str) -> str:
    t = re.sub(r"^\s*(?:[-*+]\s+|\\item\s+)", "", str(t))
    return " ".join(t.strip().strip("*").split()).lower()


def tex_as_blocks(tex_text: str) -> str:
    """A LaTeX draft as Markdown blocks the same check reads: sections as headings, items as a list, citation commands as keys
    ([@a; @b], @a for \\citet), \\nocite as a list of keys, the other commands left out and their words kept."""
    t = re.sub(r"(?m)(?<!\\)%.*$", "", tex_text)

    def cite(m):
        keys = [k.strip() for k in m.group(2).split(",") if k.strip()]
        marks = "; ".join(f"@{k}" for k in keys)
        if m.group(1):
            return "\n\n- [" + marks + "]\n\n"
        return f"@{keys[0]}" if m.group(0).startswith("\\citet") and len(keys) == 1 else f"[{marks}]"
    t = CITE_COMMAND.sub(cite, t)
    t = re.sub(r"\\(?:sub)*section\*?\{([^}]*)\}", lambda m: "\n\n## " + m.group(1) + "\n\n", t)
    t = re.sub(r"\\(?:begin|end)\{[^}]*\}", "\n\n", t)
    t = re.sub(r"\\item\s*", "\n- ", t)
    t = re.sub(r"\\url\{([^}]*)\}", r"\1", t)
    for k, v in TEX_SPECIAL.items():
        t = t.replace(v, k)
    t = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?", "", t)
    return t.replace("{", "").replace("}", "")


def draft_blocks_of(md: str) -> list:
    """(section, kind, text) for each block of a Markdown draft: kind `paragraph`, `list`, `heading` or `other` (a table, a quote, a
    figure). The section is the `##` heading it sits under, its number left off."""
    out, section = [], ""
    for block in re.split(r"\n\s*\n", md):
        b = block.strip()
        if not b:
            continue
        first = b.splitlines()[0]
        if first.startswith("## "):
            section = re.sub(r"^\d+(?:\.\d+)*\s+", "", first[3:].strip())
            kind = "heading"
        elif first.startswith("#"):
            kind = "heading"
        elif re.match(r"\s*(?:[-*+]\s|\d+[.)]\s)", first):
            kind = "list"
        elif first.startswith(("|", ">", "![")):
            kind = "other"
        else:
            kind = "paragraph"
        out.append((section, kind, " ".join(b.split())))
    return out


def cite_forms_of(entries: list) -> dict:
    forms = {}
    for e in entries:
        text_form, paren = cited_forms(e, entries)
        for f in (text_form, paren[1:-1]):
            forms[" ".join(f.replace("&", "and").replace("et al ", "et al. ").split())] = e["id"]
    return forms


def works_cited_in(text: str, entries: list) -> tuple:
    """(the ids of the library's entries the text cites, the citations in it that name no entry): by key (@key, [@key], \\cite{key}),
    by author and year as a paper writes them (Foster and Rahmstorf (2011), (Foster and Rahmstorf, 2011; Ruiz, 2020, p. 4), Nobody et
    al., 2020, Nobody [2020]), as a reference list writes them (Nobody, A. (2020)), by DOI with or without its prefix, and by arXiv id.
    An author and year match an entry only together."""
    found, unknown = set(), []
    forms, keys = cite_forms_of(entries), {e["id"] for e in entries}
    text = CITE_COMMAND.sub(lambda m: "[" + "; ".join("@" + k.strip() for k in m.group(2).split(",") if k.strip()) + "]", str(text))
    for k in [k for m in MARK_PAREN.finditer(text) for k in re.findall(r"@([\w:-]+)", m.group(1))] + MARK_TEXT.findall(MARK_PAREN.sub("", text)):
        (found.add(k) if k in keys else unknown.append(f"@{k}"))
    bare = MARK_TEXT.sub("", MARK_PAREN.sub("", text))
    for form in sorted(forms, key=len, reverse=True):  # factory version 0.57.0: a work cited as the library writes it, a team's name whole
        if " " in form and re.search(r"(?<![\w-])" + re.escape(form).replace("\\ ", r"\s+") + r"(?![\w])", " ".join(bare.replace("&", "and").split())):
            found.add(forms[form])
            bare = re.sub(re.escape(form).replace("\\ ", r"\s+"), " ", " ".join(bare.replace("&", "and").split()))
    seen_at = set()
    for rx, as_text in ((CITED_IN_TEXT, True), (CITED_IN_PARENS, False), (CITED_BARE, False)):
        for m in rx.finditer(bare):
            if any(m.start() < e_ and s_ < m.end() for s_, e_ in seen_at):
                continue
            who = " ".join(m.group(1).replace("&", "and").split())
            who = re.sub(r" et al$", " et al.", who)
            if " " not in who and who in NOT_AUTHORS:
                continue
            seen_at.add((m.start(), m.end()))
            year = m.group(2)
            got = forms.get(f"{who} ({year})") or forms.get(f"{who}, {year}")
            (found.add(got) if got else unknown.append(f"{who} ({year})" if as_text else f"({who}, {year})"))
    for m in CITED_AS_REFERENCE.finditer(bare):
        fam, year = m.group(1), m.group(2)
        got = [e["id"] for e in entries if str((e.get("authors") or [""])[0]).split(",")[0].strip() == fam and str(e.get("year")) == year[:4]]
        (found.update(got) if got else unknown.append(f"{fam} ({year})"))
    dois = {e.get("doi"): e["id"] for e in entries if e.get("doi")}
    for m in DOI_IN_TEXT.finditer(text):
        d = m.group(1).rstrip(".,;").lower()
        (found.add(dois[d]) if d in dois else unknown.append(f"doi:{d}"))
    for m in ARXIV_IN_TEXT.finditer(text):
        got = [e["id"] for e in entries if m.group(1) in str(e.get("stable_id") or "")]
        (found.update(got) if got else unknown.append(f"arXiv:{m.group(1)}"))
    return found, list(dict.fromkeys(unknown))


def strip_citations(sentence: str, entries: list) -> str:
    out = CITE_COMMAND.sub(" ", MARK_TEXT.sub(" ", MARK_PAREN.sub(" ", sentence)))
    for f in sorted(cite_forms_of(entries), key=len, reverse=True):
        out = out.replace(f, " ")
    return re.sub(r"[()\[\];,]", " ", out)


DISCUSSED_WORDS = 8  # a sentence that cites a contradicting work says at least this much about it, besides the citation


def draft_library_problems(md: str, entries: list, tool: set = frozenset(), expected_refs: dict | None = None, where: str = "draft.md") -> list:
    """Why a paper draft, as it stands (the Introduction and the Discussion written in), does not hold to the study's library: a
    citation anywhere (the References and the headings too) that names no entry; a References item the tool did not write from the
    library, or a second References section; a work the analysis relied on (method, data, comparison) in no paragraph; a work marked
    contradicts that no Discussion paragraph engages with (a sentence that cites it and says at least eight words more; a list, a bare key
    or the tool's own line is not a discussion); a retracted work cited; a passage whose checksum or text does not hold."""
    p, refs_seen = [], 0
    in_paragraphs, engaged, cited_anywhere = set(), set(), set()
    for section, kind, text in draft_blocks_of(md):
        if kind == "heading" and section == "References" and text.startswith("## "):
            refs_seen += 1
            if refs_seen > 1:
                p.append(f"{where}: a second References section: the draft has one, which the tool writes from the library")
        if plain_words(text) in tool:
            continue
        if section == "References" and kind != "heading" and expected_refs is not None:
            items = [x.strip() for x in re.split(r"(?:^|\s)- ", text) if x.strip()] if kind == "list" else [text]
            for it in items:
                if " ".join(it.split()) in expected_refs:
                    cited_anywhere.add(expected_refs[" ".join(it.split())])
                else:
                    p.append(f"{where}, References: \"{it[:80]}\" is not a reference the tool wrote from the study's library (add the work with "
                             "`sf.py library add` and write the draft again)")
            continue
        found, unknown = works_cited_in(text, entries)
        cited_anywhere |= found
        p += [f"{where}, {section or 'the head'}: {u} names no entry of the study's library (add the work with `sf.py library add`, or take "
              "the citation out)" for u in unknown]
        if kind == "paragraph":
            in_paragraphs |= found
            if section.startswith("Discussion"):
                for sentence in SENTENCE_END.split(text):
                    got = works_cited_in(sentence, entries)[0]
                    if got and word_count(strip_citations(sentence, entries)) >= DISCUSSED_WORDS:
                        engaged |= got
    for e in entries:
        role = (e.get("role") or {}).get("is")
        text_form = cited_forms(e, entries)[0]
        if role in RELIED_ON and e["id"] not in in_paragraphs:
            p.append(f"{where}: {text_form} ({e['id']}) is a work the analysis relied on (role {role}) and appears in no paragraph: "
                     f"cite it in {LIBRARY_ROLES[role][0]}, saying {LIBRARY_ROLES[role][1]}")
        if role == "contradicts" and e["id"] not in engaged and (e.get("retraction") or {}).get("status") != RETRACTED:
            p.append(f"{where}: {text_form} ({e['id']}) contradicts the result and is not discussed: write about it in a paragraph of the "
                     f"Discussion, a sentence that cites it and says {LIBRARY_ROLES['contradicts'][1]} (a list, a bare citation or a passing mention is not a discussion)")
        if e["id"] in cited_anywhere:
            p += retraction_problems(e) + passage_problems(e)
    return list(dict.fromkeys(p))


def bib_problems(bib: str, entries: list, name: str = "references.bib") -> list:
    """A .bib file: every entry's key is an entry of the study's library, and a DOI it gives is that entry's."""
    by_id, p = {e["id"]: e for e in entries}, []
    for m in re.finditer(r"@\w+\s*\{\s*([^,\s]+)\s*,(.*?)(?=\n@|\Z)", re.sub(r"(?m)^%.*$", "", bib), re.S):
        key, body = m.group(1), m.group(2)
        if key not in by_id:
            p.append(f"{name}: @{key} names no entry of the study's library")
            continue
        for d in DOI_IN_TEXT.findall(body):
            if d.rstrip(".,;}").lower() != by_id[key].get("doi"):
                p.append(f"{name}: @{key} gives the DOI {d}, and the study's library holds {by_id[key].get('doi') or 'none'} for it")
    return p


TEX_INPUT = re.compile(r"\\(input|include)\s*\{([^}]*)\}")
TEX_BIB = re.compile(r"\\(?:bibliography|addbibresource)\s*(?:\[[^\]]*\])?\{([^}]*)\}")


def tex_followed(out: Path, name: str = "draft.tex", seen: tuple = ()) -> tuple:
    """(the LaTeX of a draft with every \\input and \\include file put in its place, comments taken out, problems): the files it names are
    read from the draft's folder, a missing one, one outside the folder or one that names itself again is a problem (factory version 0.54.0)."""
    f = (out / name).resolve()
    if not f.is_relative_to(out.resolve()):
        return "", [f"{seen[-1].name if seen else 'draft.tex'} inputs {name}, which is outside the draft's folder: the check reads the draft's own files"]
    if f in seen:
        return "", [f"{name} inputs itself again (through {', '.join(Path(x).name for x in seen)})"]
    if not f.is_file():
        return "", [f"{seen[-1].name if seen else 'draft.tex'} inputs {name}, which is not in the draft's folder"]
    text, p = re.sub(r"(?m)(?<!\\)%.*$", "", f.read_text(errors="replace")), []

    def put(mm):
        rel = mm.group(2).strip()
        got, q = tex_followed(out, rel if Path(rel).suffix else rel + ".tex", (*seen, f))
        p.extend(q)
        return "\n" + got + "\n"
    return TEX_INPUT.sub(put, text), p


def bib_files_of(out: Path, tex_text: str) -> tuple:
    """([(name, text)] of every .bib the LaTeX names, references.bib always among them, problems): a .bib named and not there is a problem."""
    names, p, got = ["references.bib"], [], []
    for mm in TEX_BIB.finditer(tex_text):
        for n in [x.strip() for x in mm.group(1).split(",") if x.strip()]:
            names.append(n if n.endswith(".bib") else n + ".bib")
    for n in dict.fromkeys(names):
        f = (out / n).resolve()
        if not f.is_relative_to(out.resolve()) or not f.is_file():
            p.append(f"the draft names the bibliography {n}, which is not in the draft's folder")
            continue
        got.append((n, f.read_text(errors="replace")))
    return got, p


def unanswered_reports(m) -> list:
    """A flag for each referee's report the manuscript log records with no response recorded after it (factory version 0.58.0)."""
    ev, out = m.events(), []
    for i, e in enumerate(ev):
        if e["kind"] == "refereed" and not any(x["kind"] == "responded" and x["data"].get("report") == e["data"].get("report") for x in ev[i + 1:]):
            out.append(f"the referee's report {e['data'].get('report')} has no response recorded after it: answer it finding by finding (the skill "
                       "answer-the-referee) and record the response (`sf.py manuscript respond`)")
    return out


def check_paper_draft(study: Study, out: Path, by: str | None = None) -> str:
    """`sf.py paper-draft --check`: the draft as it stands, in every form the tool wrote (draft.md, draft.tex with every file it inputs, and
    every .bib it names), held to the study's library, each cited work's retraction asked again; in the writer's flow, every sentence that
    credits a work checked against its passage; refused when it fails."""
    missing = [n for n in ("draft.md", "draft.tex", "references.bib", FACTS_FILE) if not (out / n).is_file()]
    if missing:
        raise Refused(f"the paper draft in {out} lacks {', '.join(missing)}: write it with `sf.py paper-draft`, and keep each form it wrote")
    facts = yaml.safe_load((out / FACTS_FILE).read_text()) or {}
    lib = Library.of_study(study.d)
    entries = lib.entries()
    tool = tool_texts(facts)
    md = (out / "draft.md").read_text(errors="replace")
    m = Manuscript(out)
    tx, p = tex_followed(out)
    bibs, q = bib_files_of(out, tx)
    p += q
    keys = [k for _, b in bibs for k in re.findall(r"@\w+\s*\{\s*([^,\s]+)", re.sub(r"(?m)^%.*$", "", b))]
    tx = re.sub(r"\\nocite\s*\{\s*\*\s*\}", lambda _: "\\nocite{" + ",".join(dict.fromkeys(keys)) + "}", tx)  # \nocite{*} cites every entry
    cited = works_cited_in(md + "\n" + tex_as_blocks(tx) + "\n" + " ".join("@" + k for k in keys), entries)[0]
    unchecked = ask_retractions(lib, cited, by, study.model) if by and cited else []
    entries = lib.entries()
    expected = {" ".join(reference_line(c).split()): c["key"] for c in paper_citations(study, study.plan())}
    p += draft_library_problems(md, entries, tool, expected, "draft.md")
    p += draft_library_problems(tex_as_blocks(tx), entries, tool, None, "draft.tex")
    for name, b in bibs:
        p += bib_problems(b, entries, name)
    if facts.get("figure_plan") or facts.get("genre") or m.last("literature.proposed", "figures.planned"):  # the writer's flow (0.54.0)
        ok = checked_sentences(m)
        live = [e for e in entries if (e.get("retraction") or {}).get("status") != RETRACTED]
        p += [f"draft.md, {sec}: \"{s[:70]}\" credits a work and is not checked against its passage (`sf.py manuscript check-citations`)"
              for sec, s, _ in citing_sentences(md, tool, live) if sha_text(s) not in ok]
    # factory version 0.57.0: the draft as it stands is a paper. After the review (M3): a leak in the writer's own words is refused; in
    # your text, which the tool never rewrites, it is a flag for you
    names, cite_keys = leak_names(facts, study_records(study)), {c["key"] for c in facts.get("citations") or []}
    writers = {norm(u["text"]) for e in m.versions() if e["kind"] in ("written", "skeleton") for u in md_units(writer_text(m, e) or "")}
    leak_flags = []
    for u in md_units(md):
        found_here = leak_problems(units_md([dict(u, kind="block" if u["kind"] == "item" else u["kind"])]), cite_keys, names) if u["kind"] != "authors" else []
        found_here = [q.replace("the head: ", f"{u['section'] or 'the head'}: ", 1) for q in found_here] if u["section"] else found_here
        (p if norm(u["text"]) in writers else leak_flags).extend(found_here)
    p += figure_order_problems(md_to_blocks(md, facts))
    only_tex = tex_only_leaks(tx, md, cite_keys, names)
    if only_tex:
        p.append(f"draft.tex shows {', '.join(only_tex)}, which draft.md does not, and which a paper never prints (the tool writes the .tex from "
                 "draft.md: write the draft again)")
    state = products_state(m, study)
    lit_refused, lit_flags = literature_problems(entries, facts.get("genre"), state["used"], confirmed_conclusions(m), answered_flags(m), state["asked"])
    p += lit_refused
    p = list(dict.fromkeys(p))
    # flags, never refusals, in the draft as it stands: the writer's own words were held to these when it wrote them
    flags = lit_flags + [f"your text: {q}" for q in dict.fromkeys(leak_flags)]
    flags += unanswered_reports(m)  # factory version 0.58.0
    prov = provenance_of(out, md, facts, entries=entries)  # factory version 0.59.0: what was drafted from the readings and still stands unedited
    if facts.get("cited") is not None:  # the trial's fault F: a reference the text no longer cites
        live_now = [e for e in entries if (e.get("retraction") or {}).get("status") != RETRACTED]
        now_cited = set(cited_in_text(md, facts, live_now))
        listed = [expected[" ".join(it.split())] for sec, kind, text in draft_blocks_of(md) if sec == "References" and kind == "list"
                  for it in re.split(r"(?:^|\s)- ", text) if " ".join(it.split()) in expected]
        flags += [f"the References list {k}, which the text no longer cites: write the draft again (the References and the .bib hold only the works "
                  "the text cites), or cite it where the paper needs it" for k in listed if k not in now_cited]
    flags += drafted_flags(prov) + readings_unconfirmed_flag(prov, readings_for_the_paper(out))
    writer_by = str((m.last("written") or {}).get("by") or "")
    if readings_sentence(prov, writer_by[6:] or None) and norm(use_of_ai_block(md) or "") in mine_in(history_of(m)):  # the review's H1
        flags.append(yours_statement_flag(prov, writer_by[6:] or None))
    flags += [q for u in md_units(md) if counted(u, tool) and "copied" not in answered_flags(m)
              for q in copied_problems(u["section"] or "the head", u["text"], entries)]
    if p:
        raise Refused(f"the paper draft in {out} does not hold to the study's library: " + "; ".join(p) + "".join(f"\nflag: {f}" for f in flags))
    relied = sum(1 for e in entries if (e.get("role") or {}).get("is") in RELIED_ON)
    return (f"the paper draft in {out} (draft.md, draft.tex with what it inputs, and {len(bibs)} bibliography file(s)) holds to the study's "
            f"library: every citation names an entry, the {relied} work{'' if relied == 1 else 's'} with role method, data or comparison appear in its "
            "paragraphs, every work that "
            "contradicts it is discussed in the Discussion, and nothing cited is retracted as last checked"
            + (f". The retraction status of {len(unchecked)} could not be checked now: " + " ".join(retraction_lines({"retraction_not_checked_now": unchecked})[:1])
               + " " + ", ".join(str(x).partition(": ")[0] for x in unchecked) if unchecked else
               ", each asked of Crossref now" if cited else "") + ". The finding is unchanged."
            + "".join(f"\nflag: {f}" for f in flags))


def two_sections_words(facts: dict, yours_kept: bool) -> str:
    """What the draft command says of the Introduction and the Discussion (factory version 0.59.0): drafted from the readings and marked as
    a draft, or left to the scientist, and then why the writer drafted neither."""
    fr = facts.get("from_readings") or {}
    if fr.get("drafted"):
        return (f"{in_a_list(['the ' + s for s in fr['drafted']])[0].upper() + in_a_list(['the ' + s for s in fr['drafted']])[1:]} "
                f"{'is' if len(fr['drafted']) == 1 else 'are'} drafted from the readings, marked as a draft for the authors to rewrite and flagged until they "
                f"edit it or say it stands; the evidence the record holds for each is in {NOTES_FILE}. ")
    why = ("the setting outputs.paper_draft.draft_from_readings is off" if not fr.get("on", True) else
           "no reading notes and no paragraph on how the published results divide are recorded for this draft (the routine read-the-works)" if not fr.get("ready") else
           "the words hold no `introduction` or `discussion`")
    return ("" if yours_kept else f"The Introduction and the Discussion are marked for you to write; their evidence is in {NOTES_FILE}. ") + (
        f"The writer drafted neither: {why}. ")


def cmd_paper_draft(study: Study, a) -> None:
    """Write the paper draft on demand, the writer's only: the fact sheet and the skeleton of the whole outline; with `--words`, the writer's
    prose checked and the draft in full, as Markdown and LaTeX (.tex and .bib). It never edits the finding."""
    study.check_actor(a.by)
    study.check_writer(a.by)
    if getattr(a, "check", False):
        if not (str(a.by).startswith("human:") or WRITER_ACTOR.fullmatch(str(a.by))):
            raise Refused("`sf.py paper-draft --check` is the writer's, or yours (`--by human:<you>`)")
        print(check_paper_draft(study, paper_out(study, getattr(a, "out", None)), a.by))
        return
    writer_only(a.by, "`sf.py paper-draft`")
    factory = getattr(a, "factory", None)
    words = getattr(a, "words", None)
    told = told_words(a) if (getattr(a, "told_by", None) or getattr(a, "in_words", None)) else (None, None)
    if getattr(a, "rewrite_yours", None) and not told[0]:
        raise Refused("--rewrite-yours is the scientist's word, asked first: give it with --told-by and --in-words")
    out = write_paper_draft(study, factory, getattr(a, "out", None), words, a.by, list(getattr(a, "rewrite_yours", None) or []), told)
    built = "" if getattr(a, "no_compile", False) else compile_draft(out)
    facts = yaml.safe_load((out / FACTS_FILE).read_text())
    v = facts["venue"]
    cls = "" if v["class_installed"] else f" The venue's class ({v['class']}) is not installed here, so the .tex uses the plain article class."
    nc = facts.get("retraction_not_checked_now") or []
    cls += (f" The retraction status of {len(nc)} work(s) could not be checked now: {NOTES_FILE} and the referee's task say which, with "
            "the date of each one's last check." if nc else "")
    if words:
        lw = last_written(out)
        n = lw["words"]
        drafted = bool((facts.get("from_readings") or {}).get("drafted"))  # factory version 0.59.0: the two sections may be the writer's draft
        left = f"; {v['words'] - n} words are left" + ("" if drafted else " for the Introduction and the Discussion") if v["words"] else ""
        against = [c["in_a_sentence"] for c in facts.get("citations") or [] if c.get("role") == "contradicts"]
        print(f"paper draft written for {v['name']}: {out}/draft.md, draft.tex and references.bib, the fact sheet {FACTS_FILE} beside "
              f"them ({n} words written{left}).{built}{cls} "
              + (f"{lw.get('yours_kept')} unit(s) of yours stand as you left them. " if lw.get("yours_kept") else "")
              + two_sections_words(facts, bool(lw.get("yours_kept")))
              + (f"{len(lw.get('not_applied') or [])} change(s) of the writer's were not applied, each named below. " if lw.get("not_applied") else "")
              + (f"The Discussion must discuss, not only cite, {', '.join(against)}. " if against else "")
              + ("" if drafted else "Once the Introduction and the Discussion are written, ") + f"`sf.py paper-draft --check` holds the draft to the study's library. The referee pass: give "
              f"{out / TASK_FILE} to the review agent in a fresh context. The finding is unchanged.")
        for x in lw.get("not_applied") or []:  # factory version 0.58.0 (T20): each change not applied is named, never only counted
            print(f"not applied: {x}")
        for f in last_written(out).get("flags") or []:
            print(f"flag: {f}")
    else:
        print(f"paper draft started for {v['name']}: the fact sheet {out / FACTS_FILE} and the skeleton of the whole outline (draft.md, "
              f"draft.tex, references.bib).{built}{cls} Next, the writer writes the prose from the fact sheet into a copy of "
              f"{out / TEMPLATE_FILE} by the skill draft-from-facts, and runs `sf.py paper-draft --words <file>`. The finding is unchanged.")


# ---- the referee pass -----------------------------------------------------------------------------------------------------------
REFEREE_REPORT = "referee-report.md"
FLAG_KINDS = ("machine-sounding", "not-in-the-record", "voice")


def referee_flags(text: str) -> tuple:
    """(flags, problems) from a referee's report: the block that opens with ```flags and closes with ```, one flag a line as
    `- <kind>: "<the line as the draft has it>" <what to do>`, or `none`."""
    m = re.search(r"^```flags\s*\n(.*?)^```", text, re.M | re.S)
    if not m:
        return [], ["the report has no ```flags block: list each flagged line in it, or write none"]
    lines = [ln.strip() for ln in m.group(1).splitlines() if ln.strip()]
    if lines == ["none"]:
        return [], []
    flags, p = [], []
    for ln in lines:
        f = re.match(r"-\s*(" + "|".join(FLAG_KINDS) + r")\s*:\s*\"([^\"]+)\"\s*(.*)$", ln)
        if not f:
            p.append(f"a flag is `- <{'|'.join(FLAG_KINDS)}>: \"<the line as the draft has it>\" <what to do>`: {ln[:80]}")
            continue
        flags.append({"kind": f.group(1), "line": f.group(2), "says": f.group(3).strip()})
    return flags, p


# factory version 0.58.0: the referee's table of works, one row a work that carries a claim, each marked (the skill referee-a-paper-draft)
WORK_MARKS = ("confirmed", "exists but miscited", "could not verify", "not found", "not checked")


def works_table(text: str, entries: list | None = None) -> tuple:
    """(counts, problems) from the first Markdown table of a referee's report with a column headed Mark, outside code blocks: how many works
    each mark has, the cell holding the mark alone (bold or a full stop aside). (None, []) with no such table. A row whose first cell names
    several works counts each of them (factory version 0.59.0, the trial's fault H: two rows held seven works between them): the works of
    the study's library it cites, else the parts its semicolons divide it into."""
    rows, in_code, cells_of = [], False, lambda ln: [c.strip() for c in ln.strip().strip("|").split("|")]
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        in_code = not in_code if ln.lstrip().startswith("```") else in_code
        if in_code or not ln.lstrip().startswith("|") or i + 1 >= len(lines) or not re.fullmatch(r"\s*\|?[\s:|-]+\|?\s*", lines[i + 1]):
            continue
        head = [re.sub(r"[*_`]", "", c).lower() for c in cells_of(ln)]
        if "mark" not in head:
            continue
        col = head.index("mark")
        for row in lines[i + 2:]:
            if not row.lstrip().startswith("|"):
                break
            cells = cells_of(row)
            work = cells[0 if col else 1] if len(cells) > (0 if col else 1) else ""
            named = len(works_cited_in(work, entries)[0]) if entries else 0
            rows.append((re.sub(r"[*_`]", "", cells[col]).strip().lower() if col < len(cells) else "",
                         named or max(1, len([x for x in work.split(";") if x.strip()]))))
        break
    else:
        return None, []
    counts, problems = {k: 0 for k in WORK_MARKS}, []
    for cell, n in rows:  # after the trial of 0.58.0 (its note 5): `confirmed in part` was counted as confirmed; a mark is one of the five, alone
        mark = " ".join(cell.rstrip(".").split())
        if mark in counts:
            counts[mark] += n
        else:
            problems.append(f"a row of the table of works is marked \"{cell[:40]}\": the Mark column holds one of the five marks and nothing else "
                            f"({', '.join(WORK_MARKS)}); a caveat goes in another column, and a work whose claim could be read only in a preprint or "
                            "another version is marked could not verify, the claim named in its note")
    return counts, problems


def cmd_referee(study: Study, a) -> None:
    """Record a referee's report on the paper draft beside it (referee-report.md), with the checksum of the draft it read: refused from
    the name that wrote the draft's words, and refused unless each flag quotes a line the draft has. It changes nothing in the draft
    or the finding."""
    study.check_actor(a.by)
    out = paper_out(study, getattr(a, "out", None))
    w = last_written(out)
    if not w:
        raise Refused("there is no paper draft in full to referee: the writer writes its words first (`sf.py paper-draft --words`)")
    if w.get("by") == a.by:
        raise Refused(f"{a.by} wrote this draft's words, and a referee reads work it did not write: the review agent, in a fresh context, referees it")
    m = Manuscript(out)
    if sha_file(out / "draft.md") not in {e["data"].get("draft_sha") for e in m.versions()}:
        raise Refused("draft.md is no version the manuscript log knows (the writer's, or yours from git): commit your edits and run "
                      "`sf.py manuscript revise`, or write it again with `sf.py paper-draft --words`, then referee that")
    text = Path(a.file).read_text(errors="replace")
    flags, problems = referee_flags(text)
    works, wp = works_table(text, Library.of_study(study.d).entries())
    problems += wp
    bias = bias_review_problem(study.events(), text)  # factory version 0.55.0: the referee of the scientist's own claim speaks to confirmation bias
    if bias:
        problems.append(bias)
    draft = " ".join((out / "draft.md").read_text(errors="replace").split())
    problems += [f"the flag quotes a line the draft does not have: \"{f['line'][:60]}\"" for f in flags if " ".join(f["line"].split()) not in draft]
    if problems:
        raise Refused("the referee's report cannot be recorded: " + "; ".join(problems) + ". Nothing was recorded")
    study.check_writer(a.by)
    n = sum(1 for e in m.events() if e["kind"] == "refereed") + 1
    dest = out / (REFEREE_REPORT if n == 1 else f"referee-report-{n}.md")
    shutil.copyfile(Path(a.file), dest)
    m.append(a.by, study.model, "refereed", {"draft_sha": sha_file(out / "draft.md"), "report": dest.name, "report_sha": sha_file(dest),
                                             "flags": {k: sum(1 for f in flags if f["kind"] == k) for k in FLAG_KINDS},
                                             **({"works": works} if works is not None else {})})
    said = ", ".join(f"{sum(1 for f in flags if f['kind'] == k)} {k}" for k in FLAG_KINDS) if flags else "no line flagged"
    if works is not None:
        said += f"; its table of works marks {sum(works.values())}: " + ", ".join(f"{v} {k}" for k, v in works.items() if v)
    print(f"referee's report recorded beside the draft: {dest} ({said})."
          + (f" It is report {n} on this paper, beside {', '.join(e['data']['report'] for e in m.events() if e['kind'] == 'refereed' and e['data']['report'] != dest.name)}; "
             f"the response to it is {response_file(dest.name)} (`sf.py manuscript respond` takes the newest report unless told another)." if n > 1 else "")
          + " The draft and the finding are unchanged; the writer takes the flags into a new words file, and the scientist decides on the rest.")
