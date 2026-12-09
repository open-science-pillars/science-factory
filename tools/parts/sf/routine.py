# Part of tools/sf.py: routines (factory version 0.59.0, the owner's decision 30: recursion tried on the literature first). Not a tool and
# not a module of its own: sf.py runs this file from its source text in its own globals at the place it stood (`_part("routine")`), so
# every name here is the tool's.
#
# A routine is a small file of the factory (factory/routines/<name>.yaml; tools/common.py holds its form): the steps agents take between
# two acts of people. One ships, read-the-works: one reader for each work that will carry a claim, each in a context of its own; then the
# join, which reads every accepted note (never the works again) and writes how the published results divide; then the scientist's word.
# The tool holds a run and the harness supplies the hands:
#   sf.py routine start   says how many readers the run may start and writes the run's journal beside the draft; a second start of a
#                         live run is refused
#   sf.py routine next    hands out the items that may start now, never more than the bound at once, each with the brief its reader needs
#   sf.py routine done    takes one output, checks it against the step's contract, and accepts it or refuses it with the reason; a refused
#                         output may be sent again once, and after a second refusal the item is marked failed and the run waits for the person
#   sf.py routine status  where the run stands, as a table and as JSON, and what comes next
# The journal (paper-drafts/STUDY-n/routine-<name>.jsonl) is chained by hash as the manuscript log is and only added to, so a restart
# loses nothing. It holds no word of a person: the scientist's word on a failed item or on the notes is recorded by the writer in the
# manuscript log (`sf.py manuscript readings`), and the routine only reads it. A routine never decides a study's stage.

ROUTINE_REFUSALS = 2  # an output refused this many times marks its item failed, and the run waits for the person
READ_THE_WORKS = "read-the-works"
NOTES_FOLDER = "reading-notes"  # the accepted notes, one file a work, beside the draft
DIVIDES_FILE = "how-the-results-divide.yaml"  # the join's accepted output, beside the draft
READINGS_DIGEST = "reading-notes.md"  # the notes and the paragraph in one page, for the scientist to read
CLAIM_ROLES = ("method", "comparison", "context", "contradicts")  # the roles of a work that carries a claim in the paper
HELD = {"your library": "a text saved in your library", "a fetch tool": "a page read through a fetch tool, which hands the page to another model"}
ADJUSTED = ("adjusted", "as measured", "not applicable")
NOTE_KEYS = ("work", "reference", "concludes", "second_half", "leaves_open", "numbers", "quotations", "use", "evidence")
NUMBER_KEYS = ("value", "of", "series", "adjusted", "years", "plus_minus", "at")
HEADER_KEYS = ("held", "address", "version", "read", "searched", "seen")
DIVIDES_KEYS = ("divides", "this_design", "rests_on", "on_no_side", "credits_to_change")
# (the fewest words, the most its form asks): fewer is refused, more is said in a line of the acceptance (the review's M5)
CONCLUDES_WORDS, USE_WORDS, DIVIDES_WORDS, DESIGN_WORDS = (15, 150), (4, 60), (60, 350), (15, 150)
READINGS_CONFIRMED, READINGS_TOLD = "readings.confirmed", "readings.told"  # the scientist's word, in the manuscript log


def working_path(out: Path, name: str, step: dict, item: str | None = None) -> Path:
    """Where a step's output is written before the tool takes it (the review's M3): in the routine's folder beside its briefs, never the
    file the tool keeps once it is accepted, so that an output sent again and refused leaves the accepted one as it was."""
    return Path(out) / f"routine-{name}" / (f"{item}.note.yaml" if item else f"{step['id']}.yaml")


def kept_path(out: Path, step: dict, item: str | None = None) -> Path:
    """The file the tool keeps an accepted output as, beside the draft: only the tool writes it."""
    return Path(out) / (NOTES_FOLDER / Path(f"{item}.yaml") if step["returns"] == "reading-note" else
                        Path(DIVIDES_FILE if step["returns"] == "how-the-results-divide" else f"{step['id']}.yaml"))


def addresses_of(v) -> list:
    """The address or addresses a note's header gives (one https address, or a list of them where two copies were read)."""
    return [" ".join(str(x).split()) for x in (v if isinstance(v, list) else [v]) if x is not None and str(x).strip()]


def longer_than_asked(parts: list) -> list:
    """A line for each part longer than its form asks, (what, its words, the most asked): said on acceptance, never a refusal."""
    return [f"`{k}` has {n} words, more than the {most} its form asks" for k, n, most in parts if n > most]


class Journal(Manuscript):
    """The journal of a routine's runs beside the draft: every start, every item handed out and every output accepted or refused, each
    line chained to the one before it by hash as the manuscript log is. It is only added to, and it holds no word of a person."""
    called = "routine's journal"

    def __init__(self, out: Path, name: str):
        self.out, self.name = Path(out), name
        self.log = self.out / f"routine-{name}.jsonl"

    @contextlib.contextmanager
    def held(self):
        """The journal, held for one writer: what is decided from it and then written to it (how many are out, then one more) is decided
        while it is held, so two readers that end at the same moment cannot both pass, and neither write of the library is lost."""
        self.out.mkdir(parents=True, exist_ok=True)
        with self.log.open("a+") as f:
            if fcntl:
                fcntl.flock(f, fcntl.LOCK_EX)
            yield


# ---- reading a routine -------------------------------------------------------------------------------------------------------------
def load_routine(factory, name: str) -> dict:
    """A routine of the factory, read and held to its form (common.routine_problems) and to this factory's roles and skills; refused
    with every problem in words. What is returned goes whole into the run's journal, so a run reads its bounds from where it started."""
    folder = Path(factory or FACTORY) / common.ROUTINES_FOLDER
    there = sorted(f.name.removesuffix(".yaml") for f in folder.glob("*.yaml")) if folder.is_dir() else []
    f = folder / f"{name}.yaml"
    if not common.ROUTINE_NAME.match(str(name or "")) or not f.is_file():
        raise Refused(f"the factory has no routine `{name}` ({folder}/): " + (f"its routines are {', '.join(there)}" if there else "it has none"))
    try:
        spec = common.load_yaml(f.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as e:
        raise Refused(f"the routine {f} cannot be read as YAML ({' '.join(str(e).split())[:160]})")
    p = common.routine_problems(spec, f"the routine {name}")
    if not p:
        agents = definition_tool().agents_of(Path(factory or FACTORY))
        for s in spec["steps"]:
            if "person" in s:
                continue
            if s["role"] not in agents:
                p.append(f"the routine {name}: the step `{s['id']}` names the role `{s['role']}`, which is not an agent of this factory")
            elif f"skill:{s['skill']}" not in [str(x) for x in (agents[s["role"]] or {}).get("may_call") or []]:
                p.append(f"the routine {name}: the step `{s['id']}` names the skill `{s['skill']}`, which the role `{s['role']}` may not call")
    if p:
        raise Refused("this routine cannot be run: " + "; ".join(p) + ". Nothing was started")
    return {"name": name, "sha256": sha_file(f), "description": " ".join(spec["description"].split()), "bounds": dict(spec["bounds"]),
            "steps": [{k: s[k] for k in common.ROUTINE_STEP_KEYS if k in s} for s in spec["steps"]]}


def each_step(routine: dict) -> dict | None:
    return next((s for s in routine["steps"] if "for_each" in s), None)


def step_of(routine: dict, sid) -> dict | None:
    return next((s for s in routine["steps"] if s["id"] == sid), None)


def claim_works(entries: list, named) -> tuple:
    """(the ids a run of the reading reads, the ids it leaves, problems): the works named with --works, each a work of the study's library;
    else those whose role carries a claim in the paper (method, comparison, context, contradicts). A retracted work is never read for a paper."""
    live = [e for e in entries if (e.get("retraction") or {}).get("status") != RETRACTED]
    ids = [e["id"] for e in live]
    if named:
        want = list(dict.fromkeys(x.strip() for w in named for x in str(w).split(",") if x.strip()))
        p = [f"{w} is not a work of the study's library that can be cited (`sf.py library list --study <study>` lists them)" for w in want if w not in ids]
        return [w for w in want if w in ids], [i for i in ids if i not in want], p
    got = [e["id"] for e in live if (e.get("role") or {}).get("is") in CLAIM_ROLES]
    return got, [i for i in ids if i not in got], []


# ---- where a run stands ------------------------------------------------------------------------------------------------------------
def run_state(j: Journal, m: Manuscript, run: int | None = None) -> dict | None:
    """Where the last run of a routine stands (or the run numbered `run`), worked out from its journal and, for the words of a person,
    from the manuscript log: each item of the step that runs once for each (waiting, out, accepted, failed, left out), each step after
    it, and the person's step. None when the journal holds no such run."""
    ev = j.events()
    starts = [i for i, e in enumerate(ev) if e["kind"] == "run.started" and run in (None, e["data"].get("run"))]
    if not starts:
        return None
    at = starts[-1]
    ev = ev[:next((i for i in range(at + 1, len(ev)) if ev[i]["kind"] == "run.started"), len(ev))]
    start, routine = ev[at], ev[at]["data"]["routine"]
    blank = lambda: {"status": "waiting", "refusals": 0, "handed": 0}  # noqa: E731
    each = each_step(routine)
    items = {i: blank() for i in start["data"]["items"]} if each else {}
    singles = {s["id"]: blank() for s in routine["steps"] if "person" not in s and s is not each}

    def slot(d: dict) -> dict | None:
        return items.get(d.get("item")) if each and d.get("step") == each["id"] else singles.get(d.get("step"))
    for e in ev[at + 1:]:
        d, x = e["data"], slot(e["data"])
        if e["kind"] == "run.resumed":
            for i in d.get("items") or []:
                if items.get(i, {}).get("status") == "out":
                    items[i]["status"] = "waiting"
            for s in d.get("steps") or []:
                if singles.get(s, {}).get("status") == "out":
                    singles[s]["status"] = "waiting"
        if x is None:
            continue
        if e["kind"] == "item.handed-out":
            if x["status"] == "failed":
                x["refusals"] = 0  # handed out again on the scientist's word: it may be refused twice once more
            x.update(status="out", handed=x["handed"] + 1, out_at=e["at"], brief=d.get("brief"))
        elif e["kind"] == "output.refused":
            x.update(status="failed" if d.get("failed") else "out", refusals=x["refusals"] + 1, why=d.get("problems"), failure=e["hash"] if d.get("failed") else None)
        elif e["kind"] == "output.accepted":
            x.update(status="accepted", sha256=d.get("sha256"), file=d.get("file"), record=d.get("record"), at=e["at"], by=e["by"], notes=d.get("notes"))
    said = [e for e in m.events() if e["kind"] in (READINGS_TOLD, READINGS_CONFIRMED) and e["data"].get("routine") == j.name
            and e["data"].get("run") == start["data"]["run"]]
    for x in list(items.values()) + list(singles.values()):  # the scientist's word on a failed item, read from the manuscript log
        if x["status"] == "failed":
            told = next((e for e in reversed(said) if e["kind"] == READINGS_TOLD and e["data"].get("failure") == x.get("failure")), None)
            if told:
                x.update(told={k: told["data"].get(k) for k in ("answer", "told_by", "said", "standing")}, told_hash=told["hash"])
                if told["data"].get("answer") == "without":
                    x["status"] = "left out"
    for i, x in items.items():  # the review's L3: an item never handed out, left out on the scientist's word (a run read on fewer works)
        if x["status"] == "waiting":
            told = next((e for e in reversed(said) if e["kind"] == READINGS_TOLD and e["data"].get("item") == i and e["data"].get("failure") is None
                         and e["data"].get("answer") == "without"), None)
            if told:
                x.update(status="left out", told={k: told["data"].get(k) for k in ("answer", "told_by", "said", "standing")}, told_hash=told["hash"])
    for i, x in items.items():  # an accepted note that is no longer the file the tool accepted
        if x["status"] == "accepted" and sha_file(j.out / str(x.get("file") or "")) != x.get("sha256"):
            x["changed"] = True
    accepted = {i: x["sha256"] for i, x in items.items() if x["status"] == "accepted"}
    settled = all(x["status"] in ("accepted", "left out") for x in items.values())
    for sid, x in singles.items():
        if x["status"] == "accepted":
            if sha_file(j.out / str(x.get("file") or "")) != x.get("sha256"):
                x["changed"] = True
            if each and x.get("notes") != accepted:
                x["status"], x["stale"] = "waiting", True  # a note was accepted again after the join: the join runs again
    person = next((s for s in routine["steps"] if "person" in s), None)
    agents_done = settled and all(x["status"] == "accepted" for x in singles.values())
    given = None
    if person and agents_done:
        now_is = {"notes": accepted, "outputs": {sid: x["sha256"] for sid, x in singles.items()}}
        given = next((e for e in reversed(said) if e["kind"] == READINGS_CONFIRMED and {k: e["data"].get(k) for k in now_is} == now_is), None)
    return {"routine": routine, "name": j.name, "run": start["data"]["run"], "started": {"at": start["at"], "by": start["by"], "study": start["data"].get("study")},
            "each": each["id"] if each else None, "items": items, "singles": singles, "settled": settled, "accepted": accepted,
            "person": ({"step": person["id"], "who": person["person"], "status": "given" if given else "waiting",
                        "told": ({k: given["data"].get(k) for k in ("told_by", "said", "standing")} if given else None)} if person else None),
            "finished": agents_done and (given is not None or person is None)}


def out_now(st: dict) -> list:
    return [i for i, x in st["items"].items() if x["status"] == "out"]


def waiting_for_the_person(st: dict) -> list:
    """The items and steps that failed twice and on which the scientist has not said anything (or said `again`, and `next` has not yet handed them out)."""
    return [k for k, x in list(st["items"].items()) + list(st["singles"].items()) if x["status"] == "failed" and not x.get("told")]


def to_hand_out(st: dict) -> tuple:
    """(the items of the one-for-each step that may start now, the single step that may start now): never more than the bound at once."""
    again = lambda x: x["status"] == "failed" and (x.get("told") or {}).get("answer") == "again"  # noqa: E731
    if st["each"] and not st["settled"]:
        room = max(0, int(st["routine"]["bounds"]["at_once"]) - len(out_now(st)))
        ready = [i for i, x in st["items"].items() if x["status"] == "waiting" or again(x)]
        return ready[:room], None
    for sid, x in st["singles"].items():
        if x["status"] == "accepted":
            continue
        return [], (sid if x["status"] == "waiting" or again(x) else None)
    return [], None


def what_next(st: dict, study, out: Path) -> str:
    """What comes next in a run, in a sentence or two, for `next`, `done` and `status` alike."""
    name, cmd = st["name"], f"uv run tools/sf.py routine next {st['name']} --study {study.d} --by <agent:coordinating or agent:writer> --model <your model>"
    if st["finished"]:
        return (f"The run is finished" + (f": {st['person']['told']['told_by']} gave their word on the notes and the paragraph (standing: "
                                          f"{st['person']['told']['standing']})" if st["person"] else "") + ". A new run may be started.")
    items, single = to_hand_out(st)
    failed = waiting_for_the_person(st)
    wait = (f" {in_a_list(failed)} failed twice and {'waits' if len(failed) == 1 else 'wait'} for the scientist: tell them why (`sf.py routine status`), and "
            f"the writer records their word, to read it again or to go on without it (`uv run tools/sf.py manuscript readings --study {study.d} --by agent:writer "
            "--model <your model> --item <it> --again|--without --told-by \"<their name>\" --in-words \"<what they said>\"`). The routine records no word of a person."
            if failed else "")
    if items:
        return f"{len(items)} item(s) may start now ({', '.join(items)}): `{cmd}` hands them out, each with its brief." + wait
    if single:
        if st["each"] and len(st["accepted"]) < 2:
            return ("Fewer than two notes are accepted, so nothing divides: the run waits for the scientist." + wait).strip()
        return (f"Every note is settled: the step `{single}` may start (`{cmd}` hands out its brief)"
                + (", again, because a note was accepted after it" if st["singles"][single].get("stale") else "") + "." + wait)
    busy = out_now(st) + [s for s, x in st["singles"].items() if x["status"] == "out"]
    if busy:
        return (f"{len(busy)} out ({', '.join(busy)}), each to end with `sf.py routine done`; nothing more may start until one returns"
                + (f" ({st['routine']['bounds']['at_once']} at once is the bound)" if st["each"] and not st["settled"] else "")
                + f". After a restart that ended some of them, `{cmd} --resume <id,id>` hands out again those it names: name only those whose agent ended." + wait)
    if failed:
        return "The run waits for the scientist." + wait
    if st["person"]:
        return (f"The run waits for the scientist's word on the notes and the paragraph: put {out / READINGS_DIGEST} to them, and when they have answered, the "
                f"writer records their word as they gave it (`uv run tools/sf.py manuscript readings --study {study.d} --by agent:writer --model <your model> "
                "--confirm --told-by \"<their name>\" --in-words \"<what they said>\"`). The routine records no word of a person.")
    return "Nothing is left to do in this run."


def state_rows(st: dict) -> list:
    """The table of a run: a row for each item and each step, with where it stands."""
    def stands(x):
        s = x["status"]
        if s == "out":
            s = f"out since {utc_minute(x.get('out_at'))}" + (", refused once: it may be sent again" if x["refusals"] else "")
        elif s == "failed":
            s = "failed (refused twice): " + ("to be read again, as the scientist said" if (x.get("told") or {}).get("answer") == "again" else "waits for the scientist")
        elif s == "left out":
            s = f"left out, as {(x.get('told') or {}).get('told_by')} told the agent"
        elif s == "accepted" and x.get("changed"):
            s = "accepted, and its file was changed since: send it again"
        elif s == "waiting" and x.get("stale"):
            s = "to do again: a note was accepted after it"
        return s
    rows = [["Step", "Item", "Stands", "Read", "Held", "Refused"]]
    for i, x in st["items"].items():
        rec = x.get("record") or {}
        rows.append([st["each"], i, stands(x), rec.get("read") or "", rec.get("held") or "", str(x["refusals"]) if x["refusals"] else ""])
    for sid, x in st["singles"].items():
        s = stands(x)
        if st["each"] and x["status"] == "waiting" and not st["settled"]:
            s = f"waits for every note ({len(st['accepted'])} of {len(st['items'])} accepted)"
        rows.append([sid, "", s, "", "", str(x["refusals"]) if x["refusals"] else ""])
    if st["person"]:
        p = st["person"]
        rows.append([p["step"], "", (f"given by {p['told']['told_by']} ({p['told']['standing']})" if p["status"] == "given" else
                                     f"the {p['who']}'s word, which the routine waits for and never records"), "", "", ""])
    return rows


# ---- the briefs --------------------------------------------------------------------------------------------------------------------
def rests_on_it(study: Study, out: Path, m: Manuscript, e: dict, entries: list) -> list:
    """What the paper may rest on a work, as the record holds it now: what the plan says it says, what it concludes as proposed or
    confirmed, and the sentences of the draft as it stands that cite it."""
    lines = []
    with contextlib.suppress(Refused, OSError, ValueError, KeyError, TypeError, AttributeError):
        for c in study.plan().get("published") or []:
            if isinstance(c, dict) and str(c.get("library")) == e["id"] and c.get("says"):
                lines.append(f"The analysis plan says of it: \"{' '.join(str(c['says']).split())}\"")
    concl = (m.last("literature.confirmed", "literature.proposed") or {}).get("data", {}).get("concludes") or {}
    whose = "as the scientist confirmed it" if (m.last("literature.confirmed", "literature.proposed") or {}).get("kind") == "literature.confirmed" else "as proposed, not yet confirmed"
    for c in concl.get(e["id"]) or []:
        lines.append(f"It concludes, {whose}: \"{c.get('says')}\" ({c.get('direction')}; from the passage at {c.get('passage')})")
    draft, facts = out / "draft.md", out / FACTS_FILE
    if draft.is_file() and facts.is_file():
        with contextlib.suppress(OSError, ValueError, KeyError, TypeError, AttributeError, yaml.YAMLError):
            tool = tool_texts(yaml.safe_load(facts.read_text()) or {})
            cites = [(sec, s) for sec, s, ids in citing_sentences(draft.read_text(errors="replace"), tool, entries) if e["id"] in ids]
            lines += [f"The draft as it stands says, in {sec or 'its head'}: \"{s}\"" for sec, s in cites[:6]]
            if len(cites) > 6:
                lines.append(f"and {len(cites) - 6} more sentence(s) of the draft cite it.")
    return lines


def note_template(e: dict) -> str:
    return "\n".join([
        f"work: {e['id']}",
        "reference: \"\"        # as the work's own page gives it: authors, year, title, journal, volume, issue or article number, pages, DOI",
        "concludes: >          # two to five sentences, in your own words",
        "  ",
        "second_half: >        # the other half of its conclusion (a change on one series and none on another, the caution beside the result); or the one word none, when you asked and it has none",
        "  ",
        "leaves_open: \"\"       # optional: what the work leaves open (a cause, a test it did not run)",
        "numbers:              # each number worth citing, with what it is a number of; an empty list when it gives none",
        "  - value: 0.0",
        "    of: \"\"            # what it is a number of, in a few words",
        "    series: \"\"        # which record, which version",
        f"    adjusted: \"\"      # one of: {', '.join(ADJUSTED)}",
        "    years: \"\"         # the years it covers",
        "    plus_minus: \"\"    # what the plus or minus is (one standard error, a 95 percent interval, ...), or: none given",
        "    at: \"\"            # where it stands (a table, a section)",
        "quotations:           # at most two, short and exact, each with where it stands: the words a citing sentence will rest on",
        "  - text: \"\"",
        "    at: \"\"",
        "use:",
        "  may: \"\"             # one line: what the paper may say of it",
        "  may_not: \"\"         # one line: what it may not",
        "evidence:             # what was held, what was searched across all of it and how, and which passages you saw",
        "  held: \"\"            # your library (the full text saved there) or: a fetch tool (a page read through it; it hands the page to another model)",
        "  address: \"\"         # the address of the page read through a fetch tool; for a text in your library, where it came from (optional)",
        "  version: \"\"         # optional: the published article, an accepted manuscript, a preprint",
        f"  read: \"\"            # how much: one of {', '.join(READ_KINDS)}",
        "  searched:           # across all of the held text: for a text in your library the searches run by code; through a fetch tool the questions asked",
        "    - for: \"\"",
        "      how: \"\"",
        "  seen:               # the passages you saw, each by where it stands",
        "    - \"\"",
        ""])


def reader_brief(study: Study, out: Path, st: dict, step: dict, e: dict, entries: list, m: Manuscript) -> str:
    """The brief one reader needs: the work's library entry, what the paper may rest on it, the pointed questions, where the note goes,
    and the exact command to end with."""
    text, _ = cited_forms(e, entries)
    role = (e.get("role") or {}).get("is")
    mine = full_text_file(e)
    note = working_path(out, st["name"], step, e["id"])
    x = st["items"].get(e["id"]) or {}
    rests = rests_on_it(study, out, m, e, entries)
    numbers = list(dict.fromkeys(t for x in e.get("passages") or [] for t in NUMBER_IN_TEXT.findall(str(x.get("text") or "")) if "." in t))
    found = e.get("found") or {}
    lines = [
        f"# One work to read: {text}, {e.get('title')}",
        "",
        f"You are the {step['role']} agent (factory/agents/{step['role']}/agent.md), started for this one work of {study.d.name} and for nothing else. Follow the "
        f"skill {step['skill']}, its part for one work. Read no other work, edit no file but the note, and end with the command below.",
        "",
        "## The work, as the study's library holds it",
        "",
        f"- Its id: {e['id']}",
        f"- {text}. {e.get('title')}." + (f" {e['where']}." if e.get("where") else "") + (f" {link_of(e) or e.get('stable_id')}" if (link_of(e) or e.get("stable_id")) else ""),
        f"- How it came in: {origin_words(e)}" + (f"; first read at {found['at']}" if found.get("at") else "")
        + (f", {READ_AS.get(found.get('read'), found.get('read'))}, as declared then" if found.get("read") else "") + ".",
        *[f"- A later reading, as declared: {r.get('read')}, at {r.get('at')}" + (f" ({r['held']})" if r.get("held") else "") + "." for r in e.get("readings") or []],
        (f"- Your library keeps its text ({your_library() / mine}): read that file, search it with code, and say `held: your library`." if mine else
         "- Your library keeps no text of it. Where an open copy can be saved as a file (the publisher's PDF of an open-access work, a repository's copy), save "
         "it and keep it there (`uv run tools/sf.py library add <the file> --doi <its DOI> --by agent:" + step["role"] + " --model <your model>`, with no --study: "
         "it stays on this machine), then search the file with code and say `held: your library`; the tool then checks your quotations and numbers against "
         "it. Where none can be saved, or that folder cannot be written, read a page through your fetch tool and say `held: a fetch tool`."),
        f"- Its role in the paper: {role or 'none proposed yet'}" + (f" ({LIBRARY_ROLES[role][0]}; what must be said of it: {LIBRARY_ROLES[role][1]})." if role in LIBRARY_ROLES else "."),
        *[f"- A passage the library holds, at {x.get('at')}: \"{x.get('text')}\"" for x in e.get("passages") or []],
        "",
        "## What the paper may rest on it",
        "",
        *([f"- {x}" for x in rests] or ["- Nothing is written of it yet: its role above says what the paper will have to say of it."]),
        "",
        "## The questions to put to the text, one at a time",
        "",
        *[f"- {q}" for q in step.get("asks") or []],
        *([f"- The passages above give {in_a_list(numbers[:12])}: say of each what it is a number of."] if numbers else []),
        "",
        "## The note",
        "",
        f"Write it to {note}, in this form (YAML). Choose the two quotations so that they carry the numbers and the halves a citing sentence will rest on: "
        "when the tool accepts the note it records the reading on the work's entry, keeps the quotations as passages of the study's library and keeps "
        f"the note itself in {out / NOTES_FOLDER}/, where only the tool writes. Do not write to the library yourself (`sf.py library read`, `sf.py library passage`).",
        *([f"This work was handed out before, and its note was refused once ({'; '.join(x.get('why') or [])}): one more refusal marks it failed, and the "
           "run then waits for the scientist."] if x.get("refusals") and x.get("status") != "failed" else []),
        "",
        "```yaml",
        note_template(e).rstrip(),
        "```",
        "",
        "## End with",
        "",
        f"`uv run tools/sf.py routine done {st['name']} --study {study.d} --step {step['id']} --item {e['id']} --file {note} --by agent:{step['role']} --model <your model>`",
        "",
        "It checks the note and accepts it, or refuses it and says why. A refused note may be sent again once; after a second refusal the work is "
        "marked failed and waits for the scientist. Your reply to whoever started you is one line: accepted or refused, and why.",
        ""]
    return "\n".join(lines)


def join_brief(study: Study, out: Path, st: dict, step: dict) -> str:
    """The brief of the step after the readers: the accepted notes (never the works), what this study's design is read from, where the
    paragraph goes and the command to end with."""
    dest, x = working_path(out, st["name"], step), st["singles"].get(step["id"]) or {}
    notes = [str(out / st["items"][i]["file"]) for i in st["accepted"]]
    left = [i for i, x in st["items"].items() if x["status"] == "left out"]
    return "\n".join([
        f"# How the published results divide, once each work is read ({study.d.name})",
        "",
        f"You are the {step['role']} agent (factory/agents/{step['role']}/agent.md), started for this one step. Follow the skill {step['skill']}, its part on how "
        "the results divide. Read every note below and the passages the study's library holds of each work (`uv run tools/sf.py library show <id> --study "
        f"{study.d}`), and nothing else of the works: open no work again, search for none and fetch none. A claim neither a note nor a passage holds is not "
        "yours to add, and the tool holds a number or a quotation of yours, in the paragraph and in a credit to change, to them.",
        "",
        f"## The {len(notes)} accepted reading notes",
        "",
        *[f"- {n}" for n in notes],
        *(["", f"Left out of this run on the scientist's word: {', '.join(left)}."] if left else []),
        "",
        "## This study's design",
        "",
        f"Read it from the analysis plan ({study.plan_path}) and the result page ({study.d / 'RESULT.md'}), so that you can say where this design sits "
        "among the published results and what it can and cannot test.",
        "",
        "## What to write",
        "",
        f"Write {dest}, in this form (YAML); the tool keeps it as {kept_path(out, step)}, where only the tool writes, when it accepts it:",
        "",
        "```yaml",
        "divides: >            # one paragraph: how the published results divide once each is read, and what explains the division; name each work by its id, as @id",
        "  ",
        "this_design: >        # where this study's design sits among them, and what it can and cannot test",
        "  ",
        f"rests_on: [{', '.join(list(st['accepted'])[:3])}, ...]   # the ids of the notes the paragraph rests on: two or more",
        "on_no_side: {}         # every other accepted note, by id, with why it bears on no side of the division",
        "credits_to_change: [] # optional: where a draft exists, what should change in its credits, a line each",
        "```",
        "",
        "## End with",
        "",
        f"`uv run tools/sf.py routine done {st['name']} --study {study.d} --step {step['id']} --file {dest} --by agent:{step['role']} --model <your model>`",
        "",
        "It checks the paragraph against the accepted notes and accepts it, or refuses it and says why. A refused paragraph may be sent again once.",
        *(["", f"It was handed out before, and the paragraph was refused once ({'; '.join(x.get('why') or [])}): one more refusal marks it failed, and the "
               "run then waits for the scientist."] if x.get("refusals") and x.get("status") != "failed" else []),
        ""])


# ---- the contracts -----------------------------------------------------------------------------------------------------------------
def full_text_file(e: dict) -> str | None:
    """The file your library keeps of a work (its path from your library's folder), or None when it keeps none."""
    try:
        mine = next((x for x in Library.yours().entries() if (e.get("doi") and x.get("doi") == e.get("doi"))
                     or (e.get("stable_id") and x.get("stable_id") == e.get("stable_id"))), None)
    except Refused:
        return None
    rel = str(((mine or {}).get("full_text") or {}).get("file") or "")
    return rel if rel and (your_library() / rel).is_file() else None


def words_between(text, low: int, high: int) -> bool:
    return low <= word_count(text) <= high


def reading_note_problems(e: dict, given, entries: list) -> tuple:
    """(problems, the note as read, its record): a reading note held to its contract. The reference; what the work concludes in the
    reader's words, and its second half or the word none; each number with what it is a number of; at most two short exact quotations,
    each located; how the paper may and may not use it; and the evidence header: what text was held (the full text saved in your library,
    or a page read through a fetch tool), what was searched across all of it and how, and which passages were seen. `read: full text` may be
    claimed only where the note names what was held. Where your library holds the work's text the tool checks each quotation and each
    number against it; where it cannot, the record says so."""
    if not isinstance(given, dict):
        return ["the note is a mapping (YAML) with " + ", ".join(NOTE_KEYS)], None, None
    p = [f"`{k}` is not a part of a reading note (its parts: {', '.join(NOTE_KEYS)})" for k in given if k not in NOTE_KEYS]
    said = lambda v: " ".join(str(v if v is not None else "").split())  # noqa: E731
    if said(given.get("work")) != e["id"]:
        p.append(f"`work` is {e['id']}, the work this note was handed out for (it says `{said(given.get('work'))}`)")
    if word_count(given.get("reference")) < 5:
        p.append("`reference` gives the work as its own page does: authors, year, title, where it was published")
    if word_count(given.get("concludes")) < CONCLUDES_WORDS[0]:
        p.append(f"`concludes` says what the work concludes in your own words, in two to five sentences of {CONCLUDES_WORDS[0]} words at least (it has "
                 f"{word_count(given.get('concludes'))})")
    half = said(given.get("second_half"))
    if not half or (half.lower().rstrip(".") != "none" and word_count(half) < 5):
        p.append("`second_half` gives the other half of the conclusion where it has two (a change on one series and none on another, the caution "
                 "beside the result), or the one word none when you asked the text and it has none")
    ev = given.get("evidence") if isinstance(given.get("evidence"), dict) else {}
    if not isinstance(given.get("evidence"), dict):
        p.append("`evidence` is the note's header: held, read, searched, seen (and address)")
    p += [f"evidence: `{k}` is not a part of the header (its parts: {', '.join(HEADER_KEYS)})" for k in ev if k not in HEADER_KEYS]
    held, read, addresses = said(ev.get("held")), said(ev.get("read")), addresses_of(ev.get("address"))
    address = "; ".join(addresses)
    mine, text = None, None
    if held not in HELD:
        p.append("evidence: `held` says what text was held: `your library` (the full text saved there) or `a fetch tool` (a page read through it, which "
                 "hands the page to another model)" + (". `read: full text` may be claimed only where the note names what was held" if read == "full text" else ""))
    elif held == "your library":
        mine = full_text_file(e)
        if not mine:
            p.append(f"evidence: the note says the text was held in your library, and your library keeps no text of {e['id']}: keep one there (`sf.py "
                     "library add <the file> --doi <its DOI>`, with no --study), or say `held: a fetch tool` with the address read")
        else:
            text = full_text_of(e)
    elif not addresses or not all(re.match(r"https?://\S+$", x) for x in addresses):
        p.append("evidence: `address` is the address of the page read through the fetch tool (https://...), or a list of them where more than one "
                 "copy was read: a work is never read from memory")
    if read not in READ_KINDS:
        p.append("evidence: `read` says how much of the work was read, one of: " + ", ".join(READ_KINDS))
    searched = ev.get("searched") if isinstance(ev.get("searched"), list) else []
    if not searched or not all(isinstance(s, dict) and said(s.get("for")) and said(s.get("how")) and set(s) <= {"for", "how"} for s in searched):
        p.append("evidence: `searched` lists what was searched across all of the held text and how, each `{for, how}`: for a text in your library the "
                 "searches run by code, through a fetch tool the questions asked")
    seen = ev.get("seen") if isinstance(ev.get("seen"), list) else []
    if not seen or not all(isinstance(s, str) and said(s) for s in seen):
        p.append("evidence: `seen` lists the passages you saw, each by where it stands (a section, a table, a page): one at least")
    numbers = given.get("numbers") if isinstance(given.get("numbers"), list) else None
    if numbers is None:
        p.append("`numbers` is a list of the numbers worth citing (empty when the work gives none), each with what it is a number of")
    for n, x in enumerate(numbers or [], 1):
        if not isinstance(x, dict):
            p.append(f"number {n} is a mapping: " + ", ".join(NUMBER_KEYS))
            continue
        lack = [k for k in NUMBER_KEYS if not said(x.get(k))] + [k for k in x if k not in NUMBER_KEYS]
        if lack:
            p.append(f"number {n} ({said(x.get('value')) or '?'}) lacks or misnames {', '.join(lack)}: a number is given with what it is a number of, its "
                     "series, whether that is adjusted or as measured, its years, what its plus or minus is (or: none given) and where it stands")
        elif said(x.get("adjusted")) not in ADJUSTED:
            p.append(f"number {n} ({said(x['value'])}): `adjusted` is one of {', '.join(ADJUSTED)}")
        elif text and not (number_in_passage(x["value"], text) or any(str(v) == said(x["value"]) for v, _ in bracketed_uncertainties(text))):
            p.append(f"number {n} ({said(x['value'])}) is not in the text of the work your library holds, as the note writes it: give it as the work prints it")
    quotes = given.get("quotations") if isinstance(given.get("quotations"), list) else None
    if quotes is None:
        p.append("`quotations` is a list of at most two short exact quotations, each `{text, at}` (empty when none is needed)")
    if quotes and len(quotes) > 2:
        p.append(f"`quotations` holds {len(quotes)}, and a note holds two at most")
    checked = []
    for n, q in enumerate((quotes or [])[:2], 1):
        if not isinstance(q, dict) or not said(q.get("text")) or not said(q.get("at")) or set(q) - {"text", "at"}:
            p.append(f"quotation {n} is `{{text, at}}`: its words as the work has them, and where they stand")
            continue
        t = said(q["text"])
        if word_count(t) > PASSAGE_WORDS or len(t) > PASSAGE_CHARS:
            p.append(f"quotation {n} is short: at most {PASSAGE_WORDS} words and {PASSAGE_CHARS} characters (it has {word_count(t)} words, {len(t)} characters)")
        elif text and not in_text(t, text):
            p.append(f"quotation {n} ({said(q['at'])}) is not in the text of the work your library holds: quote it as the work has it")
        checked.append({"at": said(q["at"]), "text": t, "sha256": passage_sha(t),
                        "checked": ("found in the text your library holds" if text else "not checked: the tool cannot read the text your library holds here"
                                    if mine else "not checked against a text: the work was read through a fetch tool")})
    use = given.get("use") if isinstance(given.get("use"), dict) else {}
    for k, what in (("may", "what the paper may say of it"), ("may_not", "what it may not")):
        if word_count(use.get(k)) < USE_WORDS[0]:
            p.append(f"use: `{k}` says in one line {what} ({USE_WORDS[0]} words at least)")
    p += [f"use: `{k}` is not a part of it (may, may_not)" for k in use if k not in ("may", "may_not")]
    if p:
        return p, None, None
    note = {"work": e["id"], "reference": said(given["reference"]), "concludes": said(given["concludes"]), "second_half": half,
            **({"leaves_open": said(given["leaves_open"])} if said(given.get("leaves_open")) else {}),
            "numbers": [{k: (x[k] if k == "value" else said(x[k])) for k in NUMBER_KEYS} for x in numbers],
            "quotations": [{"text": q["text"], "at": q["at"]} for q in checked], "use": {"may": said(use["may"]), "may_not": said(use["may_not"])},
            "evidence": {"held": held, **({"address": addresses[0] if len(addresses) == 1 else addresses} if addresses else {}),
                         **({"version": said(ev["version"])} if said(ev.get("version")) else {}),
                         "read": read, "searched": [{"for": said(s["for"]), "how": said(s["how"])} for s in searched], "seen": [said(s) for s in seen]}}
    over = longer_than_asked([("concludes", word_count(note["concludes"]), CONCLUDES_WORDS[1]),
                              *[(f"use: {k}", word_count(note["use"][k]), USE_WORDS[1]) for k in ("may", "may_not")]])
    record = {"read": read, "held": held, **({"address": address} if address else {}), **({"text": mine} if mine else {}),
              "numbers": len(numbers), "searched": len(searched), "seen": len(seen),
              "quotations": [{k: q[k] for k in ("at", "sha256", "checked")} for q in checked], **({"longer_than_asked": over} if over else {})}
    return [], note, record


def keep_reading(lib: Library, entries: list, e: dict, note: dict, record: dict, kept_as: str, sha: str, by: str, model) -> None:
    """An accepted note written into the study's library: the reading on the work's entry beside how it was first found (`readings`, as
    `sf.py library read` writes one, with what was held and the note by its checksum), and each quotation kept as a passage where the
    work's passages stay a fair quotation; the record says of each quotation whether it was kept."""
    held = record["held"]
    # the review's L2: a note whose reading is on the entry already (the library was written, and the journal was not, when a restart
    # came between them) adds no second reading when it is sent again
    again = any((r.get("note") or {}).get("sha256") == sha for r in e.get("readings") or [])
    if not again:
        e["readings"] = list(e.get("readings") or []) + [{
            "read": record["read"], "at": record.get("address") or f"your library ({record.get('text')})", "held": held,
            "note": {"file": kept_as, "sha256": sha}, "by": by, **({"model": model} if model else {}), "at_time": now()}]
    have = {x.get("sha256") for x in e.get("passages") or []}
    for q, full in zip(record["quotations"], note["quotations"]):
        if q["sha256"] in have:
            q["passage"] = "already a passage of the library"
            continue
        new = {"at": q["at"], "text": " ".join(full["text"].split()), "sha256": q["sha256"], "by": by, **({"model": model} if model else {}),
               "at_time": now(), "from": "a reading note"}
        if work_words_problem(list(e.get("passages") or []) + [new]):
            q["passage"] = f"not kept: the work's passages would pass {WORK_WORDS} words"
            continue
        e["passages"] = list(e.get("passages") or []) + [new]
        have.add(q["sha256"])
        q["passage"] = "kept as a passage of the library"
        again = False
    if not again:
        lib.save(entries, by, model, f"a reading note of {e['id']} accepted ({record['read']}, {held})")


def notes_text(note) -> str:
    """Every word of a note, for the check that a number of the join's paragraph stands in a note."""
    if isinstance(note, dict):
        return " ".join(notes_text(v) for v in note.values())
    if isinstance(note, list):
        return " ".join(notes_text(v) for v in note)
    return str(note)


def accepted_notes(out: Path, st: dict) -> tuple:
    """({id: the note}, problems): the accepted notes of a run, each read from the file the tool accepted and refused when it is no longer that file."""
    notes, p = {}, []
    for i, sha in st["accepted"].items():
        f = out / st["items"][i]["file"]
        if sha_file(f) != sha:
            p.append(f"the note of {i} ({f}) is not the file the tool accepted: send it again with `sf.py routine done`")
            continue
        notes[i] = yaml.safe_load(f.read_text())
    return notes, p


def divides_problems(given, notes: dict, entries: list) -> tuple:
    """(problems, the paragraph as read, a line for each part longer than its form asks): how the published results divide, held to its
    contract. One paragraph; where this design sits
    and what it can and cannot test; the notes it rests on, two or more, each an accepted note; every other accepted note named as on no side of
    the division, with a reason, so that every note was read; no work named that has no accepted note; and no number with a decimal point that no note holds."""
    if not isinstance(given, dict):
        return ["the output is a mapping (YAML) with " + ", ".join(DIVIDES_KEYS)], None, []
    p = [f"`{k}` is not a part of it (its parts: {', '.join(DIVIDES_KEYS)})" for k in given if k not in DIVIDES_KEYS]
    text, design = str(given.get("divides") or "").strip(), " ".join(str(given.get("this_design") or "").split())
    if word_count(text) < DIVIDES_WORDS[0] or re.search(r"\n\s*\n", text):
        p.append(f"`divides` is one paragraph of {DIVIDES_WORDS[0]} words at least on how the published results divide and what explains the "
                 f"division (it has {word_count(text)} words" + (", in more than one paragraph" if re.search(r"\n\s*\n", text) else "") + ")")
    text = " ".join(text.split())
    if word_count(design) < DESIGN_WORDS[0]:
        p.append(f"`this_design` says where this study's design sits among them and what it can and cannot test, in {DESIGN_WORDS[0]} words at least")
    rests = given.get("rests_on") if isinstance(given.get("rests_on"), list) else []
    aside = given.get("on_no_side") if isinstance(given.get("on_no_side"), dict) else {}
    if len(set(rests)) < 2:
        p.append("`rests_on` lists the ids of the notes the paragraph rests on: two or more, since one work does not divide")
    p += [f"`rests_on` names {i}, which has no accepted note in this run" for i in rests if i not in notes]
    p += [f"`on_no_side` names {i}, which has no accepted note in this run" for i in aside if i not in notes]
    p += [f"`on_no_side` says why {i} bears on no side of the division, in a few words" for i, why in aside.items() if word_count(why) < 3]
    unread = [i for i in notes if i not in rests and i not in aside]
    if unread:
        p.append(f"every accepted note is read: {', '.join(unread)} {'is' if len(unread) == 1 else 'are'} neither in `rests_on` nor in `on_no_side` (with why)")
    named = works_cited_in(text + " " + design, entries)
    p += [f"the paragraph names {i}, which is not among the notes it rests on (`rests_on`)" for i in sorted(named[0]) if i not in rests]
    p += [f"the paragraph names {u}, which is no work of the study's library" for u in named[1]]
    # factory version 0.59.0 (the trial's fault G): the join reads the accepted notes and the passages the study's library holds of each work,
    # which the tool holds too, never the works themselves; what it says of a work is held to both
    by_id = {e["id"]: e for e in entries}
    held_of_work = lambda i: notes_text(notes.get(i)) + " " + " ".join(str(x.get("text") or "") for x in (by_id.get(i) or {}).get("passages") or [])  # noqa: E731
    held = " ".join(held_of_work(i) for i in rests if i in notes)
    loose = [t for t in dict.fromkeys(NUMBER_IN_TEXT.findall(text)) if "." in t and not number_in_passage(t, held)
             and not any(str(v) == t for v, _ in bracketed_uncertainties(held))]
    if loose:
        p.append(f"`divides` gives {', '.join(loose)}, which neither a note it rests on nor a passage of those works holds: a number of the paragraph is a "
                 "number of a note or of a passage of the study's library")
    credits = given.get("credits_to_change") if given.get("credits_to_change") is not None else []
    if not isinstance(credits, list) or not all(isinstance(c, str) and c.strip() for c in credits):
        p.append("`credits_to_change` is a list of lines, each what should change in a draft's credits (or leave it out)")
        credits = []
    for line in credits:  # a credit to change is held to the notes and the passages of the works it names, as a citing sentence is to its passages
        names = sorted(works_cited_in(line, entries)[0] | {i for i in notes if re.search(rf"(?<![\w-]){re.escape(i)}(?![\w-])", line)})
        there = " ".join(held_of_work(i) for i in names)
        if not names:
            continue
        for q in re.findall(r"[\"\u201c]([^\"\u201d]{3,})[\"\u201d]", line):
            if not in_text(q, there):
                p.append(f"`credits_to_change`: \"{line[:60]}\" quotes \"{q[:60]}\", which neither the note nor a passage of {', '.join(names)} holds as written")
        for t in dict.fromkeys(NUMBER_IN_TEXT.findall(re.sub(r"[\"\u201c][^\"\u201d]*[\"\u201d]", " ", line))):
            if "." in t and not number_in_passage(t, there) and not any(str(v) == t for v, _ in bracketed_uncertainties(there)):
                p.append(f"`credits_to_change`: \"{line[:60]}\" gives {t}, which neither the note nor a passage of {', '.join(names)} holds")
    if p:
        return p, None, []
    return [], {"divides": text, "this_design": design, "rests_on": list(dict.fromkeys(rests)),
                "on_no_side": {i: " ".join(str(w).split()) for i, w in aside.items()}, "credits_to_change": [" ".join(c.split()) for c in credits]}, \
        longer_than_asked([("divides", word_count(text), DIVIDES_WORDS[1]), ("this_design", word_count(design), DESIGN_WORDS[1])])


def readings_digest(study: Study, out: Path, st: dict, entries: list) -> str:
    """The accepted notes and the paragraph in one page, for the scientist to read before they give their word (never in the paper)."""
    notes, _ = accepted_notes(out, st)
    by_id = {e["id"]: e for e in entries}
    lines = [f"# Reading notes for the paper draft of {study.d.name}", "",
             f"Written by `sf.py routine` from the notes its readers returned (the routine {st['name']}, run {st['run']}); not part of the paper. One reader "
             "read each work in a context of its own. Each note says what was held: a text saved in your library, which the reader searched with code, or "
             "a page read through a fetch tool, which hands the page to another model, so that the note is that model's reading of the page. A preview "
             "supports a claim about the preview only, and a search supports only what it searched for.", ""]
    div = next((x for x in st["singles"].values() if x["status"] == "accepted" and (x.get("record") or {}).get("returns") == "how-the-results-divide"), None)
    if div:
        d = yaml.safe_load((out / div["file"]).read_text())
        named = {i: {"in_a_sentence": cited_forms(e, entries)[0], "in_parentheses": cited_forms(e, entries)[1]} for i, e in by_id.items()}
        lines += ["## How the published results divide, once each is read", "", cite_md(d["divides"], named), "", f"This design: {cite_md(d['this_design'], named)}", "",
                  "It rests on the notes of " + in_a_list([cited_forms(by_id[i], entries)[0] for i in d["rests_on"] if i in by_id]) + "."
                  + (" On no side of the division: " + "; ".join(f"{cited_forms(by_id[i], entries)[0]} ({w})" for i, w in d["on_no_side"].items() if i in by_id) + "." if d["on_no_side"] else ""), ""]
        if d.get("credits_to_change"):
            lines += ["What should change in the draft's credits:", ""] + [f"- {c}" for c in d["credits_to_change"]] + [""]
    for i, n in notes.items():
        e, rec = by_id.get(i) or {"id": i}, st["items"][i].get("record") or {}
        ev = n["evidence"]
        lines += [f"## {cited_forms(e, entries)[0] if e.get('authors') else i}", "", f"**Reference.** {n['reference']}", "",
                  f"**Read.** {ev['read']}; held: {HELD[ev['held']]}" + (f", at {', '.join(addresses_of(ev['address']))}" if ev.get("address") else "") + (f" ({ev['version']})" if ev.get("version") else "")
                  + f". Searched across it: " + "; ".join(f"{s['for']} ({s['how']})" for s in ev["searched"]) + ". Passages seen: " + "; ".join(ev["seen"]) + ".", "",
                  f"**What it concludes.** {n['concludes']}", "",
                  "**Its second half.** " + ("None, the reader says." if n["second_half"].lower().rstrip(".") == "none" else n["second_half"]), ""]
        if n.get("leaves_open"):
            lines += [f"**What it leaves open.** {n['leaves_open']}", ""]
        if n["numbers"]:
            lines += ["**Numbers worth citing.**", ""] + [f"- {x['value']}: {x['of']}; {x['series']}, {x['adjusted']}; {x['years']}; plus or minus: {x['plus_minus']} ({x['at']})"
                                                         for x in n["numbers"]] + [""]
        if n["quotations"]:
            lines += ["**Quotations.**", ""] + [f"- \"{q['text']}\" ({q['at']}; {r.get('checked')}; {r.get('passage')})"
                                                for q, r in zip(n["quotations"], rec.get("quotations") or [{}] * 2)] + [""]
        lines += [f"**Fair use.** May: {n['use']['may']} May not: {n['use']['may_not']}", ""]
    return "\n".join(lines)


# ---- the commands ------------------------------------------------------------------------------------------------------------------
def routine_actor(study: Study, a, role: str | None = None) -> str | None:
    """The actor checked as an event's would be, and its model for an agent; with `role`, only an agent of that role (agent:writer, or
    agent:writer-<a suffix>) may act: an output is its role's to return."""
    study.check_actor(a.by)
    if role is not None and not re.fullmatch(rf"agent:{re.escape(role)}(?:[-.][\w-]+)?", str(a.by)):
        raise Refused(f"this step is the {role} agent's (`--by agent:{role}`): an output is returned by the role its step names. Nothing was recorded")
    return study.check_writer(a.by)


def no_run(j: Journal, study: Study) -> None:
    """Refused, before the journal is held (which would make an empty one), when the routine has no journal on this study."""
    if not j.log.is_file():
        raise Refused(f"no run of {j.name} has been started on {study.d.name}: start one (`uv run tools/sf.py routine start {j.name} --study {study.d} --by <you> "
                      "--model <your model>`)")


def routine_start(study: Study, a) -> None:
    """Start a run: read the routine, draw the list, say how many readers the run may start, and write the first line of its journal."""
    routine = load_routine(getattr(a, "factory", None), a.name)
    model = routine_actor(study, a)
    out = paper_out(study, getattr(a, "out", None))
    j, m = Journal(out, a.name), Manuscript(out)
    each = each_step(routine)
    items, left = [], []
    if each:
        entries = Library.of_study(study.d).entries()
        items, left, p = claim_works(entries, getattr(a, "works", None))
        if p:
            raise Refused("; ".join(p) + ". Nothing was started")
        if len(items) < 2:
            raise Refused(f"a run of {a.name} reads two works or more, since one work does not divide, and "
                          + (f"--works names {len(items)}" if getattr(a, "works", None) else
                             f"{len(items)} work(s) of the study's library have a role that carries a claim ({', '.join(CLAIM_ROLES)})")
                          + ": name the works to read with --works <id,id,...>. Nothing was started")
        if len(items) > int(routine["bounds"]["items"]):
            raise Refused(f"this run would start {len(items)} readers, and the routine {a.name} allows {routine['bounds']['items']} (its `bounds.items`): "
                          "name fewer works with --works <id,id,...>. Nothing was started")
    folder_to_write(out, "routine's journal")
    with j.held():
        st = run_state(j, m)
        if st and not st["finished"]:
            raise Refused(f"a run of {a.name} is live on {study.d.name} (run {st['run']}, started {utc_minute(st['started']['at'])}): "
                          f"`uv run tools/sf.py routine status {a.name} --study {study.d}` says where it stands. " + what_next(st, study, out))
        run = (st["run"] if st else 0) + 1
        j.append(a.by, model, "run.started", {"routine": routine, "run": run, "study": study.d.name, "items": items})
    b = routine["bounds"]
    print(f"run {run} of the routine {a.name} started on {study.d.name}: {routine['description']}\n"
          + (f"It may start {len(items)} reader(s), one for each of {', '.join(items)}; at most {b['at_once']} at once; then "
             + in_a_list([f"the step `{s['id']}`" + (f", which waits for the {s['person']}'s word" if "person" in s else "") for s in routine["steps"] if s is not each]) + ". "
             if each else "")
          + (f"Not read by this run: {', '.join(left)} (name works with --works to choose otherwise). " if left else "")
          + f"After a second refusal an item is marked failed and the run waits for the person. Its journal: {j.log}.\n"
          f"Next: `uv run tools/sf.py routine next {a.name} --study {study.d} --by {a.by} --model <your model>` hands out the first items, each with its brief; "
          "start one agent of the step's role for each, give it its brief whole and nothing else, and ask again when one returns.")


def routine_next(study: Study, a) -> None:
    """Hand out what may start now: the items of the one-for-each step up to the bound at once, or the step after them once every item is
    settled, each with its brief written beside the journal; with --resume <id,id>, first take back the items (or the step) it names, which
    were out when a restart ended their agent, and nothing else that is out (the review's L1)."""
    model = routine_actor(study, a)
    out = paper_out(study, getattr(a, "out", None))
    j, m = Journal(out, a.name), Manuscript(out)
    handed = []
    no_run(j, study)
    with j.held():
        st = run_state(j, m)
        if not st or st["finished"]:
            raise Refused(f"no run of {a.name} is live on {study.d.name}: start one (`uv run tools/sf.py routine start {a.name} --study {study.d} --by "
                          f"{a.by} --model <your model>`)")
        named = list(dict.fromkeys(i.strip() for v in (getattr(a, "resume", None) or []) for i in str(v).split(",") if i.strip()))
        if named:
            stands = {**{i: x["status"] for i, x in st["items"].items()}, **{sid: x["status"] for sid, x in st["singles"].items()}}
            wrong = [f"{i} is " + (f"not out (it stands as: {stands[i]})" if i in stands else "no item or step of this run") for i in named if stands.get(i) != "out"]
            if wrong:
                raise Refused("; ".join(wrong) + ": --resume takes back by its id only what is out and whose agent a restart ended (out now: "
                              + (", ".join(out_now(st) + [sid for sid, x in st["singles"].items() if x["status"] == "out"]) or "nothing") + "). Nothing was handed out")
            j.append(a.by, model, "run.resumed", {"run": st["run"], "items": [i for i in named if i in st["items"]],
                                                  "steps": [i for i in named if i in st["singles"]]})
            st = run_state(j, m)
        items, single = to_hand_out(st)
        if single and st["each"] and len(st["accepted"]) < 2:
            single = None
        routine = st["routine"]
        entries = Library.of_study(study.d).entries() if (items or single) else []
        briefs = out / f"routine-{a.name}"
        for i in items:
            step = each_step(routine)
            e = next((x for x in entries if x["id"] == i), None)
            if e is None:
                raise Refused(f"{i} is no longer a work of the study's library: the run was started on a library that held it. Nothing was handed out")
            text = reader_brief(study, out, st, step, e, entries, m)
            handed.append((step, i, briefs / f"{step['id']}-{i}.md", text))
        if single:
            step = step_of(routine, single)
            if step.get("returns") != "how-the-results-divide":
                raise Refused(f"the step `{single}` returns `{step.get('returns')}`, for which this tool writes no brief")
            _, p = accepted_notes(out, st)
            if p:
                raise Refused("; ".join(p) + ". Nothing was handed out")
            handed.append((step, None, briefs / f"{step['id']}.md", join_brief(study, out, st, step)))
        for step, i, f, text in handed:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(text)
            told = (st["items"][i] if i else st["singles"][step["id"]]).get("told_hash")
            j.append(a.by, model, "item.handed-out", {"run": st["run"], "step": step["id"], **({"item": i} if i else {}), "brief": f.relative_to(out).as_posix(),
                                                      "brief_sha256": sha_file(f), **({"on_the_word_recorded_as": told} if told else {})})
        st = run_state(j, m)
    listed = [{"step": step["id"], "item": i, "role": step["role"], "skill": step["skill"], "brief": str(f)} for step, i, f, _ in handed]
    if getattr(a, "json", False):
        print(json.dumps({"routine": a.name, "run": st["run"], "hand_out": listed, "out": out_now(st) + [s for s, x in st["singles"].items() if x["status"] == "out"],
                          "next": what_next(st, study, out), "finished": st["finished"]}, indent=1, ensure_ascii=False))
        return
    if not handed:
        print(f"Nothing may start now. {what_next(st, study, out)}")
        return
    print(f"{len(handed)} to start now, each an agent of its step's role in a context of its own, given its brief whole and nothing else:\n"
          + "\n".join(f"- {x['step']}" + (f" {x['item']}" if x["item"] else "") + f": start a {x['role']} agent with the brief {x['brief']}" for x in listed)
          + "\nEach ends with `sf.py routine done`, which accepts or refuses what it wrote. Ask again when one returns: "
          f"`uv run tools/sf.py routine next {a.name} --study {study.d} --by {a.by} --model <your model>`.")


def routine_done(study: Study, a) -> None:
    """One output, checked against its step's contract: accepted, with what follows from it written (the reading into the study's library,
    the note beside the draft), or refused with the reason. A refused output may be sent again once; a second refusal marks the item failed."""
    out = paper_out(study, getattr(a, "out", None))
    j, m = Journal(out, a.name), Manuscript(out)
    src = Path(a.file).resolve()
    no_run(j, study)
    with j.held():
        st = run_state(j, m)
        if not st or st["finished"]:
            raise Refused(f"no run of {a.name} is live on {study.d.name}: there is nothing an output can be returned to")
        step = step_of(st["routine"], a.step)
        if step is None:
            raise Refused(f"the routine {a.name} has no step `{a.step}` (its steps: {', '.join(s['id'] for s in st['routine']['steps'])})")
        if "person" in step:
            raise Refused(f"the step `{step['id']}` is the {step['person']}'s word, and a routine records no word of a person: the writer records it as they "
                          f"gave it (`uv run tools/sf.py manuscript readings --study {study.d} --by agent:writer --model <your model> --confirm --told-by "
                          "\"<their name>\" --in-words \"<what they said>\"`). Nothing was recorded")
        model = routine_actor(study, a, step["role"])
        item = getattr(a, "item", None)
        if step["id"] == st["each"]:
            if item not in st["items"]:
                raise Refused(f"--item names the item this output is for, one of this run's ({', '.join(st['items'])})")
            x = st["items"][item]
        else:
            if item:
                raise Refused(f"the step `{step['id']}` runs once, not once for each item: give no --item")
            x = st["singles"][step["id"]]
            if st["each"] and not st["settled"]:
                raise Refused(f"the step `{step['id']}` waits for every note: {len(st['accepted'])} of {len(st['items'])} accepted"
                              + (f", {len(out_now(st))} out" if out_now(st) else "") + ". " + what_next(st, study, out))
        what = f"{step['id']}" + (f" {item}" if item else "")
        if x["status"] == "waiting" and not x.get("stale"):
            raise Refused(f"{what} was not handed out: `uv run tools/sf.py routine next {a.name} --study {study.d} --by <you> --model <your model>` hands out "
                          "what may start now, never more than the bound at once. Nothing was recorded")
        if x["status"] in ("failed", "left out"):
            raise Refused(f"{what} " + ("failed (it was refused twice) and waits for the scientist's word" if x["status"] == "failed" else "was left out on the scientist's word")
                          + f": {what_next(st, study, out)} Nothing was recorded")
        if not src.is_file():
            raise Refused(f"there is no file {src}: write the output where the brief says, then run this again. Nothing was recorded")
        if src == kept_path(out, step, item).resolve():  # the review's M3: the kept file is the tool's, so a refused output never overwrites an accepted one
            raise Refused(f"{src} is the file the tool keeps once it accepts an output, and only the tool writes there: write the output to "
                          f"{working_path(out, st['name'], step, item if step['id'] == st['each'] else None)}, as the brief says, and send that. Nothing was recorded")
        entries = Library.of_study(study.d).entries()
        try:
            given = yaml.safe_load(src.read_text(errors="replace"))
            problems = []
        except yaml.YAMLError as err:
            given, problems = None, [f"the file cannot be read as YAML ({' '.join(str(err).split())[:160]})"]
        e = next((w for w in entries if w["id"] == item), None)
        note = record = None
        if not problems and step["returns"] == "reading-note":
            if e is None:
                raise Refused(f"{item} is no longer a work of the study's library. Nothing was recorded")
            problems, note, record = reading_note_problems(e, given, entries)
        elif not problems and step["returns"] == "how-the-results-divide":
            notes, changed = accepted_notes(out, st)
            if changed:
                raise Refused("; ".join(changed) + ". Nothing was recorded")
            problems, note, over = divides_problems(given, notes, entries)
            record = {"returns": step["returns"], "rests_on": len(note["rests_on"]), "on_no_side": len(note["on_no_side"]),
                      **({"longer_than_asked": over} if over else {})} if note else None
        elif not problems:
            raise Refused(f"the step `{step['id']}` returns `{step['returns']}`, which this tool has no check for")
        if problems and x["status"] == "accepted":  # a note sent again after it was accepted: the accepted one stands until a better one passes
            raise Refused(f"the output of {what} sent again does not meet its contract ({step['returns']}), so the one already accepted stands: "
                          + "; ".join(problems) + ". Put it right and send it again")
        if problems:
            n = x["refusals"] + 1
            failed = n >= ROUTINE_REFUSALS
            j.append(a.by, model, "output.refused", {"run": st["run"], "step": step["id"], **({"item": item} if item else {}), "file_sha256": sha_file(src),
                                                     "problems": problems, "refusals": n, "failed": failed})
            raise Refused(f"the output of {what} does not meet its contract ({step['returns']}): " + "; ".join(problems) + ". "
                          + (f"It was refused {n} times: {what} is marked failed, and the run waits for the scientist, who says whether it is read again "
                             "or the run goes on without it. Tell whoever started you; do not send it again" if failed else
                             "Put it right and send it again with the same command: it may be sent again once"))
        if step["returns"] == "reading-note":
            kept = kept_path(out, step, item)
            kept.parent.mkdir(parents=True, exist_ok=True)
            if src != kept.resolve():
                shutil.copyfile(src, kept)
            sha = sha_file(kept)
            if x["status"] == "accepted" and x.get("sha256") == sha:
                print(f"the note of {item} is the one already accepted: nothing changed. {what_next(st, study, out)}")
                return
            keep_reading(Library.of_study(study.d), entries, e, note, record, kept.relative_to(out).as_posix(), sha, a.by, model)
            j.append(a.by, model, "output.accepted", {"run": st["run"], "step": step["id"], "item": item, "file": kept.relative_to(out).as_posix(),
                                                      "sha256": sha, "record": record})
            said = (f"the reading note of {item} is accepted and kept as {kept}: {record['read']}, held as {HELD[record['held']]}; {record['numbers']} number(s), "
                    f"{record['searched']} search(es), {record['seen']} passage(s) seen. The reading is on the work's entry in the study's library."
                    + "".join(f" Quotation {n} ({q['at']}): {q['checked']}; {q['passage']}." for n, q in enumerate(record["quotations"], 1))
                    + longer_line(record))
        else:
            kept = kept_path(out, step)
            if src != kept.resolve():
                shutil.copyfile(src, kept)
            sha = sha_file(kept)
            j.append(a.by, model, "output.accepted", {"run": st["run"], "step": step["id"], "file": kept.relative_to(out).as_posix(), "sha256": sha,
                                                      "record": record, "notes": st["accepted"]})
            said = (f"how the published results divide is accepted and kept as {kept}: it rests on {record['rests_on']} note(s) and puts {record['on_no_side']} on no side of the division. "
                    "The fact sheet and the notes for the authors carry it from the next draft on." + longer_line(record))
        st = run_state(j, m)
        if step["returns"] == "how-the-results-divide":
            (out / READINGS_DIGEST).write_text(readings_digest(study, out, st, Library.of_study(study.d).entries()))
            said += f" The notes and the paragraph are in one page for the scientist: {out / READINGS_DIGEST}."
    print(f"{said} {what_next(st, study, out)}")


def longer_line(record: dict) -> str:
    """The line of an acceptance for an output longer than its form asks (the review's M5): accepted as it is, and said."""
    over = (record or {}).get("longer_than_asked") or []
    return (" Longer than its form asks, and accepted as it is: " + "; ".join(over) + ". A shorter one is quicker for the scientist to read; "
            "sending one again is never needed for this.") if over else ""


def routine_status(study: Study, a) -> None:
    """Where the run stands: a table of every item and step, and what comes next; as JSON with --json."""
    out = paper_out(study, getattr(a, "out", None))
    j, m = Journal(out, a.name), Manuscript(out)
    st = run_state(j, m)
    if st is None:
        if getattr(a, "json", False):
            print(json.dumps({"routine": a.name, "study": study.d.name, "run": None, "next": f"no run of {a.name} has been started on this study"}, indent=1))
            return
        print(f"No run of the routine {a.name} has been started on {study.d.name} (`uv run tools/sf.py routine start {a.name} --study {study.d} --by <you> --model "
              "<your model>` starts one).")
        return
    nxt = what_next(st, study, out)
    if getattr(a, "json", False):
        print(json.dumps({"routine": a.name, "study": study.d.name, "run": st["run"], "started": st["started"], "bounds": st["routine"]["bounds"],
                          "items": {i: {k: x.get(k) for k in ("status", "refusals", "handed", "out_at", "file", "sha256", "record", "why", "told", "changed") if x.get(k) not in (None, 0)}
                                    for i, x in st["items"].items()},
                          "steps": {s: {k: x.get(k) for k in ("status", "refusals", "handed", "out_at", "file", "sha256", "why", "told", "stale", "changed") if x.get(k) not in (None, 0)}
                                    for s, x in st["singles"].items()},
                          "person": st["person"], "accepted": len(st["accepted"]), "out": out_now(st), "waits_for_the_person": waiting_for_the_person(st),
                          "finished": st["finished"], "next": nxt}, indent=1, ensure_ascii=False))
        return
    rows = state_rows(st)
    b = st["routine"]["bounds"]
    print(f"The routine {a.name} on {study.d.name}, run {st['run']}, started {utc_minute(st['started']['at'])} by {st['started']['by']}: "
          f"{len(st['items'])} item(s), at most {b['at_once']} at once; {len(st['accepted'])} accepted, {len(out_now(st))} out.\n\n"
          + "\n".join(["| " + " | ".join(rows[0]) + " |", "|" + "---|" * len(rows[0])] + ["| " + " | ".join(r) + " |" for r in rows[1:]])
          + "".join(f"\n\nWhy {k} was last refused: " + "; ".join(x.get("why") or []) for k, x in list(st["items"].items()) + list(st["singles"].items())
                    if x.get("why") and x["status"] in ("out", "failed"))
          + f"\n\nNext: {nxt}\nA routine drives agents between your acts: it records no word of yours and does not say what stage the study is in (`sf.py status` does).")


def cmd_routine(study: Study, a) -> None:
    {"start": routine_start, "next": routine_next, "done": routine_done, "status": routine_status}[a.what](study, a)


def build_routine_parser(p, settings_set: tuple) -> None:
    """`sf.py routine start|next|done|status <name>`, under the parser sf.py made for `routine`."""
    rsub = p.add_subparsers(dest="what", required=True, metavar="<start|next|done|status>")

    def common_args(q, acts=True):
        q.add_argument("name", help="the routine, a file of the factory's routines/ (read-the-works)")
        q.add_argument("--study", required=True, help="the study directory")
        q.add_argument("--out", default=None, help="the paper draft's folder (default: paper-drafts/<STUDY>/ beside the studies)")
        q.add_argument("--factory", default=str(FACTORY), help="the factory (default: factory/, this factory's own)")
        if acts:
            q.add_argument("--by", required=True, help="who acts: agent:<id> (an agent also gives --model), or human:<id>")
            q.add_argument("--model", default=None, help="the model that acts, when an agent does")
        q.add_argument(*settings_set[0], **settings_set[1])
        q.set_defaults(fn=cmd_routine)
    q = rsub.add_parser("start", allow_abbrev=False, description="start a run: it says how many readers it may start and writes the run's journal beside the "
                                                                 "draft; refused while a run is live")
    common_args(q)
    q.add_argument("--works", action="append", default=None, metavar="ID,ID",
                   help="the works to read, by their ids in the study's library (default: those whose role carries a claim: " + ", ".join(CLAIM_ROLES) + ")")
    q = rsub.add_parser("next", allow_abbrev=False, description="hand out what may start now, never more than the bound at once, each with its brief")
    common_args(q)
    q.add_argument("--resume", action="append", default=None, metavar="ID,ID",
                   help="after a restart that ended some agents: the items (or the step) handed out to them, by id, are handed out again; nothing else that is out")
    q.add_argument("--json", action="store_true", help="print what to start as JSON")
    q = rsub.add_parser("done", allow_abbrev=False, description="one output, checked against its step's contract: accepted, or refused with the reason")
    common_args(q)
    q.add_argument("--step", required=True, help="the step the output is for")
    q.add_argument("--item", default=None, help="the item the output is for, when the step runs once for each (a work's id)")
    q.add_argument("--file", required=True, help="the output: the file the brief said to write")
    q = rsub.add_parser("status", allow_abbrev=False, description="where the run stands, as a table, and what comes next")
    common_args(q, acts=False)
    q.add_argument("--json", action="store_true", help="print it as JSON")


# ---- the scientist's word, recorded by the writer (never by the routine) -----------------------------------------------------------------
def manuscript_readings(study: Study, a) -> None:
    """`sf.py manuscript readings`: the scientist's word on what a routine's readers returned, recorded by the writer in the manuscript log as
    they gave it (standing: told the agent). --confirm: their word on the notes and the paragraph, which ends the run. --item with --again
    or --without: their word on an item that failed twice, to have it read again or to go on without it; --without takes too an item that
    is waiting, never handed out, so that a run goes on with fewer works (the review's L3). With neither, the notes and the paragraph are
    written again as one page for them to read."""
    out, m, model = manuscript_of(study, a)
    name = getattr(a, "routine", None) or READ_THE_WORKS
    j = Journal(out, name)
    st = run_state(j, m)
    if st is None:
        raise Refused(f"no run of the routine {name} has been started on {study.d.name}: there are no readings to speak of")
    told_by, in_words = told_words(a)
    item, again, without = getattr(a, "item", None), getattr(a, "again", False), getattr(a, "without", False)
    if getattr(a, "confirm", False):
        if item or again or without:
            raise Refused("--confirm is the scientist's word on all the notes and the paragraph; --item with --again or --without is their word on one that failed")
        if not told_by:
            raise Refused("the scientist's word on the notes and the paragraph is theirs, told to the agent: --confirm with --told-by and --in-words")
        if st["finished"]:
            raise Refused(f"run {st['run']} of {name} already has {st['person']['told']['told_by']}'s word on these notes and this paragraph" if st["person"] else
                          f"run {st['run']} of {name} is finished")
        if not st["person"] or not (st["settled"] and all(x["status"] == "accepted" for x in st["singles"].values())):
            raise Refused("the run is not yet at the scientist's word: " + what_next(st, study, out))
        _, changed = accepted_notes(out, st)
        changed += [f"{out / x['file']} is not the file the tool accepted: send it again with `sf.py routine done`" for x in st["singles"].values() if x.get("changed")]
        if changed:
            raise Refused("; ".join(changed) + ". Nothing was recorded")
        m.append(a.by, model, READINGS_CONFIRMED, {"routine": name, "run": st["run"], "notes": st["accepted"],
                                                   "outputs": {s: x["sha256"] for s, x in st["singles"].items()},
                                                   "left_out": [i for i, x in st["items"].items() if x["status"] == "left out"],
                                                   # their word covers the notes' quotations, as their word on the roles covers the passages held then
                                                   "passages_confirmed": {i: [q["sha256"] for q in (st["items"][i].get("record") or {}).get("quotations") or []]
                                                                          for i in st["accepted"]},
                                                   "told_by": told_by, "said": in_words, "standing": TOLD})
        print(f"{len(st['accepted'])} reading note(s) and the paragraph on how the published results divide confirmed, as {told_by} told the agent (standing: "
              f"{TOLD}). Run {st['run']} of {name} is finished. The finding is unchanged.")
        return
    if item:
        if again == without:
            raise Refused("say which: --again (it is read again) or --without (the run goes on without it), as the scientist said")
        if not told_by:
            raise Refused("what happens to a failed item is the scientist's word, told to the agent: give it with --told-by and --in-words")
        x = st["items"].get(item) or st["singles"].get(item)
        if without and item in st["singles"]:
            raise Refused(f"the step `{item}` cannot be left out: the run ends on it. It can be done again (--again)")
        waiting = bool(without and x and item in st["items"] and x["status"] == "waiting" and not st["finished"])
        if not waiting and (x is None or x["status"] != "failed" or x.get("told")):
            raise Refused(f"{item} is not an item of run {st['run']} of {name} that failed and waits for the scientist"
                          + (" or, for --without, one that waits to be handed out" if without else "")
                          + (f" (it stands as: {x['status']}" + ("; an item out with its agent is left out, if the scientist still wants it so, once it returns"
                                                                 if without and x["status"] == "out" else "") + ")" if x else "") + ". Nothing was recorded")
        m.append(a.by, model, READINGS_TOLD, {"routine": name, "run": st["run"], "item": item, "failure": None if waiting else x["failure"],
                                              "answer": "again" if again else "without", "told_by": told_by, "said": in_words, "standing": TOLD})
        print(f"{item}: " + ("to be read again" if again else "the run goes on without it" + (", and it will not be handed out" if waiting else ""))
              + f", as {told_by} told the agent (standing: {TOLD}). " + what_next(run_state(j, m), study, out))
        return
    if told_by:
        raise Refused("--told-by and --in-words go with --confirm, or with --item and --again or --without")
    (out / READINGS_DIGEST).write_text(readings_digest(study, out, st, Library.of_study(study.d).entries()))
    print(f"the accepted notes" + (" and the paragraph on how the published results divide" if (out / DIVIDES_FILE).is_file() else "")
          + f" are in one page for the scientist to read: {out / READINGS_DIGEST}. " + what_next(st, study, out))


# ---- what the paper reads of a run ---------------------------------------------------------------------------------------------------
def readings_for_the_paper(out: Path) -> dict | None:
    """What the last run of read-the-works left for the paper (the review: one routine ships, and the last run is what a paper uses): the
    accepted notes, the paragraph on how the published results divide, and the scientist's word on them where it is recorded; None where
    that run has no accepted paragraph on notes that still stand (a new run started and not yet at its join, too)."""
    out = Path(out)
    j = Journal(out, READ_THE_WORKS)
    if not j.log.is_file():
        return None
    try:
        st = run_state(j, Manuscript(out))
    except Refused:
        return None
    div = next((x for x in st["singles"].values() if x["status"] == "accepted" and not x.get("changed")
                and (x.get("record") or {}).get("returns") == "how-the-results-divide"), None) if st else None
    notes, p = accepted_notes(out, st) if div else ({}, [])
    if not div or len(st["accepted"]) < 2 or p:
        return None
    return {"routine": st["name"], "run": st["run"], "at": div["at"], "notes": notes, "divides": yaml.safe_load((out / div["file"]).read_text()),
            "confirmed": st["person"]["told"] if st["person"] and st["person"]["status"] == "given" else None,
            "waits_for_the_scientist": bool(st["person"]) and st["person"]["status"] != "given"}
