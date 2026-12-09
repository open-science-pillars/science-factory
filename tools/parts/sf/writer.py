# Part of tools/sf.py: the writer (factory version 0.54.0, round 3 of the owner's decision 29). Not a tool and not a module of its own:
# sf.py runs this file from its source text in its own globals at the place it stood (`_part("writer")`), so every name here is the tool's.
#
# The writer is the fifth agent. It works after the finding and outside the record, and never edits the finding. Its steps leave a
# trail in the manuscript log (paper-drafts/STUDY-n/manuscript-log.jsonl), chained by hash like the study log: the roles it proposed
# for the study's library and the scientist's confirmation of them in one pass; the figure plan, each figure with a one-sentence
# message and the output records it is drawn from, and the scientist's approval; each figure drawn from those records alone; each
# version of the draft, the writer's (kept in versions/) and the scientist's (found in git, with its author and time); the check of
# every sentence that credits a work against the passage it relies on; and the origin of each paragraph, worked out from the
# differences between versions, never tagged by hand. The AI-use statement is computed from those origins.

import difflib  # noqa: E402
import io  # noqa: E402

MANUSCRIPT_LOG = "manuscript-log.jsonl"
VERSIONS = "versions"
FIGURE_PLAN, FIGURE_DATA, FIGURE_SCRIPTS = "figure-plan.yaml", "figure-data", "figure-scripts"
CITATIONS_FILE = "citations-to-check.yaml"
PROVENANCE_FILE = "provenance.md"
FIGURES_IN_A_PLAN = (3, 4)  # the writer proposes three or four figures
REPEATED_WORDS, REPEATED_TIMES = 6, 3  # a phrase of six words or more, used three times, is refused
REPEATS_RESULTS = 0.8  # a summary sentence whose words are this much a Results sentence's is flagged
DRAFTED, EDITED, YOURS, FROM_A_WORK = "drafted from facts", "edited by you from a draft", "written by you", "from a work"
# factory version 0.59.0: a paragraph of the Introduction or the Discussion the writer drafted from its reading notes and from how the published
# results divide: a draft for the authors to rewrite, flagged until they edit it (it is then edited by you from a draft) or say it stands
DRAFTED_FROM_READINGS = "drafted from readings"
DRAFTED_STANDS = "drafted.stands"  # the scientist's word that a section's drafted paragraphs stand, in the manuscript log
ORIGINS_OF_A_PARAGRAPH = (DRAFTED, DRAFTED_FROM_READINGS, EDITED, YOURS)
TOOL_ACTOR = "tool:sf.py"  # the tool, when it writes as the scientist's setting asks (outputs.paper_draft.after_sign_off)
TOOL_SECTIONS = ("Open Research", "Use of AI", "Author Contributions", "References")  # written by the tool from the record
YOUR_SECTIONS = ("Introduction", "Discussion")  # the scientist's argument; the writer leaves them, and carries what you write in them
FIGURE_ID = re.compile(r"^[a-z][a-z0-9-]{0,39}$")
PLAIN_WORD = re.compile(r"\w+(?:[.'’-]\w+)*")
STOP_WORDS = {"about", "after", "again", "against", "among", "being", "between", "could", "every", "first", "from", "their", "there", "these",
              "those", "through", "under", "until", "where", "which", "while", "would", "other", "since", "shows", "found", "using", "based"}


# ---- the manuscript log ----------------------------------------------------------------------------------------------------------
class Manuscript:
    """The manuscript log of one paper draft: every step of the writer and every version of the draft, each line chained to the one
    before it by hash, as the study log is. It lives beside the draft, outside the study and its record."""

    called = "manuscript log"  # what this log is called in a refusal (a routine's journal is chained the same way, factory version 0.59.0)

    def __init__(self, out: Path):
        self.out = Path(out)
        self.log = self.out / MANUSCRIPT_LOG

    @staticmethod
    def digest(prev: str, body: dict) -> str:
        return sha_text(prev + json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False))

    def events(self) -> list:
        """Every line, the chain checked: refused when a line was changed, taken out or put in."""
        if not self.log.is_file():
            return []
        out, prev = [], "genesis"
        for n, line in enumerate(self.log.read_text(errors="replace").splitlines()):
            if not line.strip():
                continue
            try:
                e = json.loads(line)
                body = {k: e[k] for k in ("seq", "at", "by", "model", "kind", "data")}
            except (ValueError, KeyError, TypeError):
                raise Refused(f"the {self.called} {self.log} is not one the tool wrote: line {n + 1} is not an event of it")
            if e.get("prev") != prev or e["seq"] != len(out) or e.get("hash") != self.digest(prev, body):
                raise Refused(f"the {self.called} {self.log} does not check out at line {n + 1}: a line was changed, taken out or put in. "
                              "It is written by the tool only; put it back as the tool wrote it (git checkout)")
            out.append(e)
            prev = e["hash"]
        return out

    def append(self, by: str | None, model, kind: str, data: dict) -> dict:
        """One event, chained to the last. `by` None is the tool itself, writing as a setting of the scientist's asks (the skeleton at
        the sign-off)."""
        if by is not None:
            Study.check_actor(by)
        if kind != STARTED_AGAIN and type(self) is Manuscript and not self.events():  # after the review, H2: before a new log's first line
            earlier_paper_gone(self.out, self)
        by = by or TOOL_ACTOR
        model = model or Study.default_model
        if str(by).startswith("agent:") and not model:
            raise Refused(NO_MODEL)
        ev = self.events()
        prev = ev[-1]["hash"] if ev else "genesis"
        body = {"seq": len(ev), "at": now(), "by": by, "model": model if str(by).startswith("agent:") else None, "kind": kind, "data": data}
        e = {**body, "prev": prev, "hash": self.digest(prev, body)}
        self.out.mkdir(parents=True, exist_ok=True)
        with self.log.open("a") as f:
            f.write(json.dumps(e, sort_keys=True, ensure_ascii=False) + "\n")
        return e

    def last(self, *kinds) -> dict | None:
        return next((e for e in reversed(self.events()) if e["kind"] in kinds), None)

    def versions(self) -> list:
        """Every version of the draft the log knows, in order: the writer's (`written`, `skeleton`) and yours (`version.yours`)."""
        return [e for e in self.events() if e["kind"] in ("written", "skeleton", "version.yours")]

    def text_of(self, e: dict) -> str | None:
        f = self.out / str(e["data"].get("saved") or "")
        if e["data"].get("saved") and f.is_file() and sha_file(f) == e["data"].get("draft_sha"):
            return f.read_text(errors="replace")
        return None

    def keep(self, text: str, n: int, whose: str) -> str:
        """A version's text kept in versions/, so that the next version can be compared with it."""
        rel = f"{VERSIONS}/{n:03d}-{whose}.md"
        (self.out / VERSIONS).mkdir(parents=True, exist_ok=True)
        (self.out / rel).write_text(text)
        return rel


WRITER_ACTOR = re.compile(r"agent:writer(?:[-.][\w-]+)?")  # only the writer drafts the paper; the scientist edits through git (0.54.0)


def writer_only(by: str, what: str) -> None:
    if not WRITER_ACTOR.fullmatch(str(by or "")):
        raise Refused(f"{what} is the writer's (`--by agent:writer`): the paper is drafted by the writer agent, and you edit the draft in git, "
                      "where `sf.py manuscript revise` reads it. Nothing was written")


def manuscript_of(study: Study, a) -> tuple:
    """(the draft's folder, its manuscript log, the model the actor declares); refused for anyone but the writer."""
    study.check_actor(a.by)
    writer_only(a.by, f"`sf.py manuscript {getattr(a, 'what', '')}`".replace(" `", "`"))
    model = study.check_writer(a.by)
    out = paper_out(study, getattr(a, "out", None))
    return out, Manuscript(out), model


# ---- place the literature ---------------------------------------------------------------------------------------------------------
def manuscript_place(study: Study, a) -> None:
    """A role proposed for every work of the study's library, in one file; then, on the scientist's word told to the agent, every role
    confirmed in one pass. Each role is written into the study's library (and its log) as `sf.py library role` writes it."""
    out, m, model = manuscript_of(study, a)
    entries = Library.of_study(study.d).entries()
    if not entries:
        raise Refused("the study's library holds no work: there is nothing to place (a work enters through `sf.py library add`)")
    told_by, in_words = told_words(a)
    if getattr(a, "confirm", False):
        if not told_by:
            raise Refused("the scientist confirms the roles in one pass, as their word told to the agent: --confirm with --told-by and --in-words")
        proposed = m.last("literature.proposed")
        if not proposed:
            raise Refused("no roles are proposed yet: propose one for every work first (`sf.py manuscript place --file <roles>`)")
        roles = proposed["data"]["roles"]
        now_is = {e["id"]: (e.get("role") or {}).get("is") for e in entries}
        missing = [e["id"] for e in entries if e["id"] not in roles]
        moved = [k for k, v in roles.items() if now_is.get(k) != v]
        if proposed["data"].get("library_sha") != library_sha(study):
            moved = moved or ["a passage or a work added since the proposal"]
        if missing or moved:
            raise Refused("the roles proposed are not the library's as it stands (" + "; ".join(
                [f"no role proposed for {', '.join(missing)}"] * bool(missing) + [f"changed since: {', '.join(moved)}"] * bool(moved))
                + "): propose them again, then ask the scientist")
        for wid, role in roles.items():
            with contextlib.redirect_stdout(io.StringIO()):
                library_role(argparse.Namespace(study=str(study.d), by=a.by, model=model, id=wid, role=role, told_by=told_by, in_words=in_words))
        concludes = proposed["data"].get("concludes") or {}
        passages = {e["id"]: [x.get("sha256") for x in e.get("passages") or []] for e in Library.of_study(study.d).entries()}
        m.append(a.by, model, "literature.confirmed", {"roles": roles, "concludes": concludes, "passages_confirmed": passages, "told_by": told_by,
                                                       "said": in_words, "standing": TOLD, "library_sha": library_sha(study)})
        print(f"{len(roles)} role(s), what each work concludes and its passages confirmed in one pass, as {told_by} told the agent (standing: "
              f"{TOLD}): " + "; ".join(f"{k} {v}" for k, v in roles.items()) + ". The finding is unchanged.")
        return
    if told_by:
        raise Refused("--told-by and --in-words go with --confirm: the proposal is the agent's, the confirmation the scientist's")
    if not getattr(a, "file", None):
        raise Refused("name the roles proposed with --file (YAML: works: {<id>: {role: ..., why: ...}}), or confirm them with --confirm")
    try:
        given = yaml.safe_load(Path(a.file).read_text()) or {}
    except (OSError, yaml.YAMLError) as e:
        raise Refused(f"the roles file {a.file} cannot be read as YAML ({' '.join(str(e).split())[:100]})")
    works = given.get("works") if isinstance(given, dict) else None
    if not isinstance(works, dict):
        raise Refused("the roles file is a mapping `works:` of each library id to {role, why}")
    p, roles, why, concludes = [], {}, {}, {}
    ids = [e["id"] for e in entries]
    for wid in ids:
        w = works.get(wid)
        if not isinstance(w, dict):
            p.append(f"{wid} has no role proposed: every work of the study's library is placed")
            continue
        if w.get("role") not in LIBRARY_ROLES:
            p.append(f"{wid}: the role is one of {', '.join(LIBRARY_ROLES)}")
        if len(str(w.get("why") or "").split()) < 4:
            p.append(f"{wid}: say why, in a sentence the scientist can judge (`why`)")
        roles[wid], why[wid] = w.get("role"), " ".join(str(w.get("why") or "").split())
        e = next(x for x in entries if x["id"] == wid)
        claims, q = conclusion_problems(e, w.get("concludes"), w.get("role"))
        p += q
        concludes[wid] = claims
    p += [f"{k} is not a work of the study's library (add it with `sf.py library add` first)" for k in works if k not in ids]
    if p:
        raise Refused("the roles cannot be proposed: " + "; ".join(p) + ". Nothing was written")
    for e in entries:
        r = e.get("role") or {}
        if (r.get("confirmed") or {}).get("role") and r["confirmed"]["role"] != roles[e["id"]]:
            raise Refused(f"{e['id']} is confirmed as {r['confirmed']['role']}: a change is the scientist's word, told to the agent. Nothing was written")
    for e in entries:
        if (e.get("role") or {}).get("is") != roles[e["id"]]:
            with contextlib.redirect_stdout(io.StringIO()):
                library_role(argparse.Namespace(study=str(study.d), by=a.by, model=model, id=e["id"], role=roles[e["id"]], told_by=None, in_words=None))
    m.append(a.by, model, "literature.proposed", {"roles": roles, "why": why, "concludes": concludes, "library_sha": library_sha(study)})
    lines = [f"- {cited_forms(e, entries)[0]}, {e['title']}: {roles[e['id']]} ({LIBRARY_ROLES[roles[e['id']]][0]}; {why[e['id']]})"
             + "".join(f" It concludes: {c['says']} ({c['passage']})." for c in concludes[e["id"]]) for e in entries]
    print("Roles, and what each work concludes, proposed for every work of the study's library, for the scientist to confirm in one pass:\n" + "\n".join(lines)
          + "\nWhen they agree, record it with `sf.py manuscript place --confirm --told-by <their name> --in-words \"<what they said>\"`.")


DIRECTIONS = ("increase", "decrease", "no-change", "none")
NEEDS_A_CONCLUSION = ("comparison", "context", "contradicts")


def conclusion_problems(e: dict, given, role) -> tuple:
    """(the claims, problems): what a work concludes, one line each (at most three), each resting on a passage of the work, with its
    direction (increase, decrease, no-change, or none) and, where it gives one, its quantity and value, which the passage holds as given.
    A work set beside the result (comparison, context, contradicts) says what it concludes, one claim at least resting on its abstract."""
    claims = given if isinstance(given, list) else ([given] if isinstance(given, dict) else [])
    p, out = [], []
    if role in NEEDS_A_CONCLUSION and not claims:
        p.append(f"{e['id']}: say what it concludes (`concludes`: one line from a passage, its direction, and its value where it gives one)")
    for c in claims[:4]:
        if not isinstance(c, dict):
            p.append(f"{e['id']}: each conclusion is a mapping (says, passage, direction, quantity, value)")
            continue
        says, place, d = norm(c.get("says")), norm(c.get("passage")), c.get("direction")
        here = [x for x in e.get("passages") or [] if x.get("at") == place]
        if not says or len(says.split()) > 30:
            p.append(f"{e['id']}: a conclusion is one line of at most 30 words (`says`)")
        if not here:
            p.append(f"{e['id']}: its conclusion rests on no passage of it at \"{place}\" (add the passage with `sf.py library passage` first)")
        if d not in DIRECTIONS:
            p.append(f"{e['id']}: a conclusion's direction is one of {', '.join(DIRECTIONS)}")
        v = c.get("value")
        if v is not None and here and not any(number_in_passage(v, x.get("text")) for x in here):
            p.append(f"{e['id']}: its conclusion's value {v} is not in the passage at \"{place}\" as the work gives it")
        out.append({"says": says, "passage": place, "direction": d, "quantity": norm(c.get("quantity")) or None, "value": v})
    if len(claims) > 4:
        p.append(f"{e['id']}: at most four conclusions, one line each")
    if role in NEEDS_A_CONCLUSION and claims and not any("abstract" in norm(c.get("passage")).lower() for c in claims if isinstance(c, dict)):
        p.append(f"{e['id']}: the work's main conclusion comes from its abstract: one conclusion rests on a passage of the abstract")
    return out, p


def confirmed_conclusions(m) -> dict:
    c = m.last("literature.confirmed") if m is not None else None
    return (c or {}).get("data", {}).get("concludes") or {}


INCREASE_WORDS = re.compile(r"\b(?:accelerat\w*|speed-?ups?|sped up|surg\w*|faster|increas\w*|rises?|rising|grow\w*|warmed more)\b", re.I)
DECREASE_WORDS = re.compile(r"\b(?:slow\w*|decelerat\w*|decreas\w*|declin\w*|hiatus|pause)\b", re.I)
NEGATION_WORDS = re.compile(r"\b(?:no|not|never|neither|nor|fail\w*|without|cannot|undetect\w*|insignificant|lack\w*)\b|n't\b", re.I)
NO_CHANGE_WORDS = re.compile(r"\b(?:no change|unchanged|no detectable|not detect\w*|undetect\w*|no significant|not significant|fail\w* to reach)\b", re.I)
CONTRAST_WORDS = re.compile(r"\b(?:whereas|in contrast|by contrast|disagree\w*|debate\w*|two sides|on the other hand|contradict\w*)\b", re.I)
AGREEMENT_WORDS = re.compile(r"\b(?:agree\w*|similar\w*|consistent|likewise|in line with|as do|as does|confirm\w*|the same)\b", re.I)


def sentence_direction(s: str) -> str | None:
    """What a sentence says happened, read from its words: no-change, increase, decrease, or None when it says none of them plainly."""
    if NO_CHANGE_WORDS.search(s):
        return "no-change"
    inc, dec, neg = bool(INCREASE_WORDS.search(s)), bool(DECREASE_WORDS.search(s)), bool(NEGATION_WORDS.search(s))
    if inc != dec:
        return "no-change" if neg else ("increase" if inc else "decrease")
    return None


def direction_problem(sentence: str, wid: str, claims: list, numbers: list) -> str | None:
    """A sentence that reverses what a work concludes: its direction is none of the conclusions it can mean (those whose value it gives,
    else every conclusion with a direction)."""
    d = sentence_direction(sentence)
    if not d or not claims:
        return None
    by_value = [c for c in claims if c.get("value") is not None and any(number_in_passage(c["value"], n) for n in numbers)]
    relevant = by_value or [c for c in claims if c.get("direction") != "none"]
    if not relevant or any(c.get("direction") in (d, "none") for c in relevant):
        return None
    return (f"it says {wid} found {d.replace('-', ' ')}, and what {wid} concludes, as the scientist confirmed it, is "
            + "; ".join(f"{c['says']} ({c['direction']})" for c in relevant))


def framing_flags(sentence: str, ids: list, concl: dict) -> list:
    """Flags, not refusals: a sentence that sets two works against each other when what they conclude agrees, or together when it does not."""
    if len(ids) < 2:
        return []
    dirs = [{c.get("direction") for c in concl.get(i) or [] if c.get("direction") not in (None, "none")} for i in ids]
    if any(not d for d in dirs):
        return []
    share = set.intersection(*dirs)
    if CONTRAST_WORDS.search(sentence) and share:
        return [f"\"{sentence[:70]}\" sets {' and '.join(ids)} against each other, and what they conclude agrees ({', '.join(sorted(share))})"]
    if AGREEMENT_WORDS.search(sentence) and not share:
        return [f"\"{sentence[:70]}\" sets {' and '.join(ids)} together, and what they conclude differs"]
    return []


# ---- plan the figures -------------------------------------------------------------------------------------------------------------
def study_output_records(study: Study, plan: dict, ev: list) -> dict:
    """{path in the study: the checksum the study log holds}: each output record a test, a dry run or an unblinding wrote, as last logged."""
    out = {}
    tests = plan.get("tests") or {}
    for e in ev:
        d = e["data"]
        if e["kind"] == "test.run" and isinstance(tests.get(d.get("test")), dict) and tests[d["test"]].get("output_record") and d.get("output_record_sha"):
            out[str(tests[d["test"]]["output_record"])] = d["output_record_sha"]
        elif e["kind"] == "dry-run.run" and d.get("output_record_sha"):
            spec = next((r for r in plan.get("dry_runs") or [] if isinstance(r, dict) and r.get("id") == d.get("id")), {})
            if spec.get("output_record"):
                out[str(spec["output_record"])] = d["output_record_sha"]
        elif e["kind"] == "unblinding.finished" and d.get("output_record") and d.get("output_record_sha"):
            out[str(d["output_record"])] = d["output_record_sha"]
    return out


def field_of(obj, path):
    """The value at a dotted path (a list's items by number), or at a list of keys when a key holds a dot ("the edge, 0.05"); KeyError
    when there is none."""
    for part in (path if isinstance(path, list) else str(path).split(".")):
        part = str(part)
        if isinstance(obj, list) and part.isdigit() and int(part) < len(obj):
            obj = obj[int(part)]
        elif isinstance(obj, dict) and part in obj:
            obj = obj[part]
        else:
            raise KeyError(path)
    return obj


def field_name(f) -> str:
    """A field as the figure's data names it: its dotted path, or its keys joined by ` / ` when given as a list."""
    return " / ".join(str(x) for x in f) if isinstance(f, list) else str(f)


def fields_of(src: dict) -> list:
    f = src.get("fields")
    return list(f) if isinstance(f, list) else ([] if f in (None, "") else [f])


def numbers_only(v) -> bool:
    """A value a figure may draw: a number, or a list or mapping of numbers (and short labels), all the way down."""
    if isinstance(v, bool) or v is None:
        return False
    if isinstance(v, (int, float)):
        return math.isfinite(v)
    if isinstance(v, str):
        return len(v) <= 40
    if isinstance(v, list):
        return all(numbers_only(x) for x in v)
    if isinstance(v, dict):
        return all(numbers_only(x) for x in v.values())
    return False


def notebook_variation(study: Study, label: str) -> dict:
    """The last variation the notebook beside the studies logged under this label, held to its log (factory version 0.54.0, after the
    review): from the first line that carries `prev`, every line names the line before it by checksum, so a line put in by hand breaks the
    chain; the variation names its own output record and the code that logged it, each a file beside the notebook with the checksum logged.
    Refused otherwise, in words."""
    log = beside_the_studies(study, "notebooks") / "runs.jsonl"
    lines = log.read_text(errors="replace").splitlines() if log.is_file() else []
    found, chained = None, False
    for i, line in enumerate(lines):
        try:
            e = json.loads(line)
        except ValueError:
            raise Refused(f"{log}, line {i + 1}, is not a line the notebook's helper wrote")
        if "prev" in e:
            chained = True
            if e["prev"] != (sha_text(lines[i - 1]) if i else "genesis"):
                raise Refused(f"{log}, line {i + 1}, does not name the line before it: the notebook's log was changed by hand")
        elif chained:
            raise Refused(f"{log}, line {i + 1}, carries no `prev`: a line after the chain began was written by hand")
        if e.get("kind") == "variation" and norm(e.get("label")) == norm(label):
            found = e if "prev" in e else None
    if found is None:
        raise Refused(f"the notebook logged no variation \"{label}\" with its output record and its code (`registered.log_variation(..., record=...)`, "
                      "factory version 0.54.0): a figure is drawn only from output records")
    for what in ("record", "code"):
        r = found.get(what) if isinstance(found.get(what), dict) else {}
        f = log.parent / str(r.get("file") or "")
        if not r.get("file") or not f.is_file() or sha_file(f) != r.get("sha256"):
            raise Refused(f"the variation \"{label}\" names no {'output record' if what == 'record' else 'code'} beside the notebook that "
                          "matches its logged checksum: a figure is drawn only from an output record a logged analysis wrote")
    inputs = found.get("inputs") if isinstance(found.get("inputs"), list) else None
    if inputs is None:
        raise Refused(f"the variation \"{label}\" names no inputs (`registered.log_variation(..., inputs=[...])`, factory version 0.54.0): the tool "
                      "runs its code again on them before its record may feed a figure")
    for x in inputs:
        f = notebook_input(study, log.parent, x.get("path"), x.get("sha256"))  # factory version 0.60.1: by its path from the notebook, or found in a copy
        if not f.is_file() or sha_file(f) != x.get("sha256"):
            raise Refused(f"the variation \"{label}\" read {f}, which is not the file it logged (its checksum differs)")
    found["record_data"] = rerun_variation(study, log.parent, found)
    return found


RERUNS = {}  # (code checksum, inputs' checksums, record): what the tool's own run of that code wrote, once per command


def rerun_variation(study: Study, folder: Path, found: dict) -> dict:
    """The tool runs a variation's code itself, in the sandbox, in a scratch copy of the notebook's folder, reading only its logged inputs
    and the study, and takes the values from the output record its own run writes. Refused when that differs from the record the line
    names: a record written by hand, or a line chained by hand to another record, never feeds a figure (factory version 0.54.0, R4)."""
    key = (found["code"]["sha256"], tuple(sorted(x.get("sha256") or "" for x in found["inputs"])), found["record"]["file"])
    if key not in RERUNS:
        scratch = sandbox.make_scratch("sf-variation-")
        try:
            work = scratch / "work" / "notebook"
            shutil.copytree(folder, work, ignore=lambda d, names: [n for n in names if n in ("rerun", "__pycache__", "__marimo__")])
            rec = work / found["record"]["file"]
            rec.unlink(missing_ok=True)
            helper = work / REGISTERED_FILE  # factory version 0.60.1: the helper names the study by its path from the notebook, which the
            if helper.is_file():  # scratch copy does not keep; there it names the study where it is
                text = re.sub(r"(?m)^STUDY = .*$", lambda _m: f"STUDY = Path({str(study.d.resolve())!r})", helper.read_text())
                helper.write_text(re.sub(r"(?m)^TOP = (?!None).*$", lambda _m: f"TOP = Path({str(studies_top(study).resolve())!r})", text))  # review L1
            code = work / found["code"]["file"]
            try:
                ready = sandbox.Prepared(["uv", "run"], code, scratch, pin=scripts_pin(), untrusted=[folder, study.d], mark=("SF_INSIDE_A_STEP", "notebook"))
                ran = ready.run([str(code)], work, also_read=[str(notebook_input(study, folder, x.get("path"), x.get("sha256"))) for x in found["inputs"]] + [str(study.d)],
                                never_write=[str(folder), str(study.d)])
            except sandbox.Cannot as why:
                raise Refused(f"the variation's code was not run again: {why}")
            if ran["code"] != 0 or not rec.is_file():
                raise Refused(f"the variation's code, run again by the tool, wrote no {found['record']['file']} (exit {ran['code']}): "
                              + norm(str(ran.get("err") or ""))[-300:])
            RERUNS[key] = json.loads(rec.read_text())
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
    logged = json.loads((folder / found["record"]["file"]).read_text())
    if json.dumps(RERUNS[key], sort_keys=True) != json.dumps(logged, sort_keys=True):
        raise Refused(f"the output record {found['record']['file']} is not what its code writes when the tool runs it again on its inputs: a "
                      "figure is drawn only from a record the tool can reproduce")
    return RERUNS[key]


# a number as it stands; not the 3 of 0.27(3), not 2013/APR; a number in brackets of its own, (2022), is one (factory version 0.59.0, the trial's fault C)
NUMBER_IN_TEXT = re.compile(r"(?<![\w./])(?<!\d\()[-\u2212]?\d+(?:\.\d+)?(?![\w/])")


def number_in_passage(value, text: str) -> bool:
    """A published number as the passage gives it, its sign kept: 0.36 matches 0.36, never -0.36; an uncertainty in brackets after a
    number, or a date written 2013/APR, is no number of its own."""
    want = str(value).strip().lstrip("+").replace("\u2212", "-")
    try:
        float(want)
    except ValueError:
        return False
    return any(t.replace("\u2212", "-") == want for t in NUMBER_IN_TEXT.findall(str(text or "")))


def bracketed_uncertainties(text) -> list:
    """[(a number as a text prints it, the uncertainty its brackets stand for)] for each number printed with its uncertainty in brackets as
    the final digits (after the recheck of 0.57.0, T2): 0.27(3) is 0.27 plus or minus 0.03, 1.52(13) is 1.52 plus or minus 0.13, 12(3) is 12
    plus or minus 3. The digits are scaled to the number's last decimal as printed."""
    import decimal
    return [(m.group(1).replace("\u2212", "-"), decimal.Decimal(m.group(3)).scaleb(-len(m.group(2) or "")))
            for m in re.finditer(r"(?<![\w.(/])([-\u2212]?\d+(?:\.(\d+))?)\((\d{1,3})\)", str(text or ""))]


def bracketed_in_passage(value, plus_minus, text: str) -> bool:
    """Whether a passage prints this uncertainty in brackets after this number (`bracketed_uncertainties`), or, with no number named, after
    any number. The brackets of another number, or the same digits at another scale, are not this one's."""
    import decimal
    want = None if value is None else str(value).strip().lstrip("+").replace("\u2212", "-")
    try:
        pm = decimal.Decimal(str(plus_minus).strip().replace("\u2212", "-"))
    except decimal.InvalidOperation:
        return False
    return any(d == pm and want in (None, n) for n, d in bracketed_uncertainties(text))


def confirmed_passages(m) -> dict:
    """{work: {passage checksum}} the scientist confirmed with the roles and the conclusions (the last confirmation), and the quotations
    of the reading notes they gave their word on (factory version 0.59.0, `readings.confirmed`)."""
    c = m.last("literature.confirmed") if m is not None else None
    out = {k: set(v) for k, v in ((c or {}).get("data", {}).get("passages_confirmed") or {}).items()}
    for e in (m.events() if m is not None else []):
        if e["kind"] == "readings.confirmed":
            for k, v in (e["data"].get("passages_confirmed") or {}).items():
                out.setdefault(k, set()).update(v)
    return out


def passage_standing(e: dict, passage: dict, confirmed: dict) -> str | None:
    """None when a passage may be relied on: your library holds the work's text (and the passage is in it, which `passage_problems`
    checks), a person added it, or the scientist confirmed it; else why not, in words."""
    if full_text_of(e) is not None or str(passage.get("by") or (e.get("origin") or {}).get("by") or "").startswith("human:"):
        return None
    if passage.get("sha256") in confirmed.get(e["id"], set()):
        return None
    return (f"the passage of {e['id']} at \"{passage.get('at')}\" is unverified: an agent added it, your library holds no text of the work to "
            "check it against, and the scientist has not confirmed it (`sf.py manuscript place --confirm`)")


def source_values(study: Study, plan: dict, ev: list, src: dict, entries: list, confirmed: dict | None = None) -> tuple:
    """(what it is in words, its checksum, the values it gives {field: value}, the fields it does not hold, not preregistered?) for one
    source of a figure: a study's output record, a variation the notebook logged, or a passage of a work in the study's library."""
    if not isinstance(src, dict) or len([k for k in ("record", "notebook", "work") if src.get(k)]) != 1:
        raise Refused("each source of a figure is one of `record: <an output record of the study>`, `notebook: <a variation's label>` or "
                      "`work: <a library id>` with its `passage`")
    if src.get("record"):
        rel = str(src["record"])
        logged = study_output_records(study, plan, ev)
        if rel not in logged:
            raise Refused(f"{rel} is not an output record the study log holds (it holds: {', '.join(logged) or 'none'}): a figure is drawn only from output records")
        f = study.d / rel
        if sha_file(f) != logged[rel]:
            raise Refused(f"{rel} is not the output record the study log holds (its checksum differs)")
        data = json.loads(f.read_text())
        vals, missing = {}, []
        for k in fields_of(src):
            try:
                v = field_of(data, k)
                (vals.__setitem__(field_name(k), v) if numbers_only(v) else missing.append(field_name(k)))
            except KeyError:
                missing.append(field_name(k))
        return f"the output record {rel}", logged[rel], vals, missing, False
    if src.get("notebook"):
        v = notebook_variation(study, src["notebook"])
        data = {"record": v["record_data"]}
        vals, missing = {}, []
        for k in fields_of(src):
            try:
                x = field_of(data, k)
                (vals.__setitem__(field_name(k), x) if numbers_only(x) else missing.append(field_name(k)))
            except KeyError:
                missing.append(field_name(k))
        sha = v["record"]["sha256"]
        return f"the notebook's variation \"{v['label']}\", not preregistered", sha, vals, missing, True
    e = next((x for x in entries if x["id"] == src["work"]), None)
    if e is None:
        raise Refused(f"{src['work']} is not a work of the study's library: a published number comes from a passage of a work it holds")
    at_place = [x for x in e.get("passages") or [] if x.get("at") == src.get("passage")]  # a place may hold more than one passage
    numbers = src.get("numbers") if isinstance(src.get("numbers"), dict) else {}
    passage = next((x for x in at_place if all(number_in_passage(v, x.get("text")) for v in numbers.values())), at_place[0] if at_place else None)
    if passage is None:
        raise Refused(f"{src['work']} has no passage at \"{src.get('passage')}\" (its passages: {', '.join(x['at'] for x in e.get('passages') or []) or 'none'}; "
                      "add one with `sf.py library passage`)")
    if not numbers:
        raise Refused(f"the source {src['work']} names the numbers it takes from the passage: `numbers: {{name: value}}`")
    why = passage_standing(e, passage, confirmed or {})
    if why:
        raise Refused(why)
    vals = {k: v for k, v in numbers.items() if number_in_passage(v, passage.get("text"))}
    missing = [k for k in numbers if k not in vals]
    times = src.get("plus_minus_times", 1)  # the multiple of the plus or minus at which the interval is drawn (factory version 0.57.1)
    if isinstance(times, bool) or not isinstance(times, (int, float)) or not 1 <= times <= 3:
        raise Refused(f"the source {src['work']}: `plus_minus_times` is the multiple of the passage's plus or minus at which the interval is "
                      "drawn, a number from 1 to 3 (2 for two standard errors)")
    for k, pm in (src.get("plus_minus") if isinstance(src.get("plus_minus"), dict) else {}).items():  # the uncertainty the passage gives beside a number
        if k not in vals or not (number_in_passage(pm, passage.get("text")) or bracketed_in_passage(vals[k], pm, passage.get("text"))):
            missing.append(f"{k}, plus or minus {pm}")
            continue
        import decimal
        v, d = decimal.Decimal(str(vals[k])), decimal.Decimal(str(pm)) * decimal.Decimal(str(times))
        vals.update({f"{k}_plus_minus": pm, f"{k}_low": float(v - d), f"{k}_high": float(v + d)})
    return (f"{cited_forms(e, entries)[0]}, {passage['at']}", passage.get("sha256"), vals, missing, False)


# ---- a figure that sets the study's own value beside a work's (after the referee's report on the walkthrough's paper, finding 1) --------
# Four bare points, two of them another paper's rates for another series, were read as a result. In a panel that draws a value of the study
# (from an output record or a notebook's variation) and a value from a work's passage, each value is drawn with its interval where the
# record or the passage holds one, each carries a label, and the work's source says what its numbers measure. Where no output record holds
# an interval for the study's value, the plan step says so, with what would record it, and the caption says none is shown.
INTERVAL_END = re.compile(r"(?:^|[._])(?:ci_)?(?:low|high|lower|upper)$|_plus_minus$")
UNCERTAINTY_SHOWN = re.compile(r"\u00b1|\+/-|\+-|\(\d{1,2}\)|(?i:standard error|uncertaint|confidence|interval)")
NO_INTERVAL_SAID = re.compile(r"(?i)\bno (?:interval|uncertaint|error bar)|\bwithout (?:(?:an?|its|their|any) )?(?:interval|uncertaint|error bar)|"
                              r"(?:intervals?|uncertaint(?:y|ies)|error bars?) (?:is|are) (?:not shown|omitted)")


def record_interval(whole, path: str) -> list | None:
    """The fields of an output record that hold the interval of the value at a dotted path: <leaf>_ci_low and <leaf>_ci_high (or _low and
    _high) beside it, or ci_low and ci_high (low and high) beside an estimate; None when the record holds none."""
    keys = str(path).split(".")
    leaf, up = keys[-1], keys[:-1]
    try:
        parent = field_of(whole, up) if up else whole
    except KeyError:
        return None
    if not isinstance(parent, dict):
        return None
    pairs = [(f"{leaf}_ci_low", f"{leaf}_ci_high"), (f"{leaf}_low", f"{leaf}_high")] + ([("ci_low", "ci_high"), ("low", "high")] if leaf in ("estimate", "value", "mean") else [])
    return next(([".".join(up + [lo]), ".".join(up + [hi])] for lo, hi in pairs if is_num(parent.get(lo)) and is_num(parent.get(hi))), None)


NUMBER_WORDS = {2: "two", 3: "three"}


def multiple_said(times, label) -> bool:
    """Whether a label names the multiple its interval is drawn at: the number as given (2, 1.96) or, for two and three, the word."""
    t = format(times, "g")
    return bool(re.search(r"(?<![\d.])" + re.escape(t) + r"(?![\d.]*\d)|\b" + NUMBER_WORDS.get(times, "\x00") + r"\b", str(label or ""), re.I))


def comparison_problems(draw, srcs: list) -> tuple:
    """(problems, notes for the plan step, the study's own values drawn with no interval because no output record holds one) for the
    panels of a drawing that set a value of the study beside a value from a work."""
    if not isinstance(draw, dict) or not isinstance(draw.get("panels"), list):
        return [], [], []
    source_of = {f: src for src in srcs for f in src["values"]}
    p, notes, bare = [], [], []
    for n, panel in enumerate(draw["panels"], 1):
        drawn, bounds = [], {}  # (field, has an interval drawn, label, may carry one); the fields drawn as a bound
        for m in [x for x in panel.get("marks") or [] if isinstance(x, dict)]:
            if m.get("kind") == "interval":
                drawn.append((m.get("estimate"), True, m.get("label"), True))
            elif m.get("kind") == "reference":
                drawn.append((m.get("x", m.get("y")), False, m.get("label"), False))
            elif m.get("kind") == "categories":
                drawn += [(it.get("x"), "low" in it and "high" in it, it.get("label"), True) for it in m.get("items") or [] if isinstance(it, dict)]
                bounds.update({it.get("x"): it.get("bound") for it in m.get("items") or [] if isinstance(it, dict) and it.get("bound") in ("lower", "upper")})
        drawn = [d for d in drawn if isinstance(d[0], str) and d[0] in source_of and not INTERVAL_END.search(d[0])]
        if not (any(source_of[f]["spec"].get("work") for f, *_ in drawn) and any(not source_of[f]["spec"].get("work") for f, *_ in drawn)):
            continue
        own_interval = any(w for f, w, *_ in drawn if not source_of[f]["spec"].get("work"))
        unstated = sorted({source_of[f]["spec"]["work"] for f, w, *_ in drawn if w and source_of[f]["spec"].get("work")
                           and "plus_minus_times" not in source_of[f]["spec"]})
        if own_interval and unstated:  # factory version 0.57.1 (the second referee's finding 5): a 95 percent interval beside one standard error
            notes.append(f"panel {n} draws the study's interval beside the plus or minus of {in_a_list(unstated)} as the passage gives it. If "
                         "that is one standard error and the study's is a 95 percent interval, these are two kinds of interval on one axis, and "
                         "the eye compares their lengths: draw the work's at a stated multiple (`plus_minus_times: 2` on its source, its label "
                         "saying so; `plus_minus_times: 1` where the passage's is already of the study's kind), or say in each label what its bar is")
        for f, with_interval, label, can in drawn:
            src, where = source_of[f], f"panel {n}"
            if f in bounds:
                notes.append(f"\"{norm(label)}\" is drawn as {'a lower' if bounds[f] == 'lower' else 'an upper'} bound, an arrow from the value "
                             f"toward {'larger' if bounds[f] == 'lower' else 'smaller'} values, with \"{'at least' if bounds[f] == 'lower' else 'at most'}\" before its number")
            if not str(label or "").strip():
                p.append(f"{where}: {f} is set beside another value with no label: each value compared says what it is")
            if src["spec"].get("work"):
                spec = src["spec"]
                if len(str(spec.get("measures") or "").split()) < 4:
                    p.append(f"{where}: the source {spec['work']} says what its numbers measure (`measures`: which series, adjusted or as measured, "
                             "which years), in words the scientist confirms with the plan: unlike quantities are not set side by side unsaid")
                held = f in (spec.get("plus_minus") if isinstance(spec.get("plus_minus"), dict) else {})
                if not held and UNCERTAINTY_SHOWN.search(str(src.get("passage_text") or "")) and len(str(spec.get("no_interval") or "").split()) < 4:
                    p.append(f"{where}: the passage gives an uncertainty beside {f}: name it as the passage has it (`plus_minus: {{{f}: <value>}}`; for digits in brackets "
                             "the value they stand for, 0.03 for 0.27(3)) so that the figure draws it, or say in `no_interval` why the passage holds none for this number")
                elif held and not with_interval:
                    p.append(f"{where}: {f} is drawn without its interval, which the passage gives: draw it as a category with `low: {f}_low` and "
                             f"`high: {f}_high`")
                elif held and spec.get("plus_minus_times", 1) != 1 and not multiple_said(spec["plus_minus_times"], label):
                    p.append(f"{where}: {f} is drawn at {spec['plus_minus_times']} times the plus or minus its passage gives: its label says so "
                             "(for example, \"plus or minus two standard errors\")")
                elif not held:
                    notes.append(f"the passage of {spec['work']} gives no interval for {f}: the figure shows none for it")
            else:
                ends = record_interval(src.get("whole"), f) if src.get("whole") is not None else None
                if ends and not with_interval:
                    p.append(f"{where}: {f} is set beside a work's value without its interval, which the output record holds ({', '.join(ends)}): "
                             "draw it (an `interval` mark, or `low` and `high` on the item, with those fields among the source's `fields`)")
                elif not ends and not with_interval:
                    bare.append(str(label or f))
                    notes.append(f"no output record holds an interval for {f}, which the figure sets beside a published value: the figure shows none, "
                                 f"and its caption must say so. An analysis that records it (the interval's two ends beside the value, such as "
                                 f"{f.rsplit('.', 1)[-1]}_ci_low and {f.rsplit('.', 1)[-1]}_ci_high, in a notebook variation with its own output record) "
                                 "would let the figure draw it: a comparison without intervals is not a result")
    return p, notes, bare


def figure_plan_problems(study: Study, plan_file: Path, genre: dict | None, m=None) -> tuple:
    """(the figures as checked, problems that refuse the plan). A figure needing a value no source holds is refused and waits on an
    analysis: the plan says, for it, what analysis would produce it."""
    try:
        given = yaml.safe_load(plan_file.read_text()) or {}
    except (OSError, yaml.YAMLError) as e:
        raise Refused(f"the figure plan {plan_file} cannot be read as YAML ({' '.join(str(e).split())[:100]})")
    figs = given.get("figures") if isinstance(given, dict) else None
    if not isinstance(figs, list) or not figs:
        raise Refused("the figure plan is a list `figures:`, each with an id, a one-sentence message and its sources")
    lo, hi = (genre or {}).get("figures_in_a_plan") or FIGURES_IN_A_PLAN
    p = [] if lo <= len(figs) <= hi else [f"the plan proposes {len(figs)} figures, and a plan has {lo} or {hi}"]
    plan, ev = study.plan(), study.events()
    entries = study_library(study)
    out, seen = [], set()
    for n, f in enumerate(figs, 1):
        if not isinstance(f, dict):
            p.append(f"figure {n} is not a mapping")
            continue
        fid, msg = str(f.get("id") or ""), " ".join(str(f.get("message") or "").split())
        if not FIGURE_ID.match(fid) or fid in seen:
            p.append(f"figure {n}: its id is a short lower-case name, once in the plan (`{fid}`)")
        seen.add(fid)
        if not msg or len(SENTENCE_END.split(msg)) != 1 or not msg.endswith(".") or len(msg.split()) > 40:
            p.append(f"figure {n} ({fid}): its message is one sentence of at most 40 words, what a reader takes from it")
        srcs, missing, not_prereg = [], [], False
        for s in f.get("sources") or []:
            what, sha, vals, miss, np_ = source_values(study, plan, ev, s, entries, confirmed_passages(m))
            whole, text = None, None
            with contextlib.suppress(OSError, ValueError, KeyError, TypeError):
                if s.get("record"):
                    whole = json.loads((study.d / str(s["record"])).read_text())
                elif s.get("notebook"):
                    whole = {"record": notebook_variation(study, s["notebook"])["record_data"]}
                else:
                    text = " ".join(str(x.get("text") or "") for x in next(e for e in entries if e["id"] == s["work"]).get("passages") or [] if x.get("at") == s.get("passage"))
            srcs.append({"from": what + (f", which measures {norm(s['measures'])}" if s.get("work") and s.get("measures") else ""), "sha256": sha, "values": vals,
                         "spec": s, "whole": whole, "passage_text": text})
            missing += [f"{k} ({what})" for k in miss]
            not_prereg |= np_
        if not srcs:
            p.append(f"figure {n} ({fid}): it names no source; a figure is drawn only from output records")
        loose = figure_text_problems([msg], [x["values"] for x in srcs])
        if loose:
            p.append(f"figure {n} ({fid}): its message gives {', '.join(loose)}, which its sources do not hold")
        draw, script = f.get("draw"), str(f.get("script") or "") or None
        if bool(draw) == bool(script):
            p.append(f"figure {n} ({fid}): it is drawn either by the tool, from `draw` (its panels and marks, each from a field of its data), or "
                     "by free code, from `script` (marked drawn by free code, values not checked); give one")
        notes, bare = [], []
        if draw and not missing:
            merged = {k: v for x in srcs for k, v in x["values"].items()}
            p += [f"figure {n} ({fid}): {q}" for q in spec_problems(draw, merged)]
            q, notes, bare = comparison_problems(draw, srcs)
            p += [f"figure {n} ({fid}): {x}" for x in q]
        needs = " ".join(str(f.get("needs_analysis") or "").split())
        if missing and len(needs.split()) < 6:
            p.append(f"figure {n} ({fid}) needs {', '.join(missing)}, which no output record holds: say in `needs_analysis` what analysis would produce it")
        out.append({"id": fid, "n": n, "message": msg, "held": not missing, "missing": missing, "needs_analysis": needs or None,
                    "not_preregistered": not_prereg, "script": script, "draw": draw, "drawn_by": FREE_CODE if script else BY_THE_TOOL,
                    "comparison_notes": notes, "no_interval_for": bare,
                    "sources": [{"from": s["from"], "sha256": s["sha256"], "fields": sorted(s["values"]), **({"values": s["values"]})} for s in srcs]})
    return out, p


PLOT_CALLS = {"plot", "errorbar", "scatter", "bar", "barh", "axhline", "axvline", "hlines", "vlines", "fill_between", "fill_betweenx", "step",
              "stem", "axhspan", "axvspan", "hist", "semilogy", "semilogx", "loglog"}
PLOT_DATA_KEYWORDS = {"x", "y", "xerr", "yerr", "xmin", "xmax", "ymin", "ymax", "y1", "y2", "height", "width", "left", "bottom"}
MONTH_AFTER = re.compile(r"\s+(?:" + "|".join(MONTHS) + r")\b")
FIGURE_TEXTS = "figure-texts.json"
TEXT_FOOTER = """

# ---- added by sf.py manuscript draw: every text the figure shows, its axes' tick labels apart, for the tool to check ----
import json as _sf_json
import matplotlib.pyplot as _sf_plt
import matplotlib.text as _sf_text
_sf_out = []
for _sf_n in _sf_plt.get_fignums():
    _sf_f = _sf_plt.figure(_sf_n)
    _sf_ticks = {id(_lab) for _ax in _sf_f.axes for _axis in (_ax.xaxis, _ax.yaxis)
                 for _tick in _axis.get_major_ticks() + _axis.get_minor_ticks() for _lab in (_tick.label1, _tick.label2)}
    _sf_ticks |= {id(_t) for _ax in _sf_f.axes for _axis in (_ax.xaxis, _ax.yaxis) for _t in _axis.get_ticklabels(which="both")}
    _sf_out += [_t.get_text() for _t in _sf_f.findobj(_sf_text.Text) if id(_t) not in _sf_ticks and _t.get_visible() and _t.get_text().strip()]
_sf_json.dump(_sf_out if _sf_plt.get_fignums() else None, open("figure-texts.json", "w"))
"""


def flat_numbers(v) -> list:
    if isinstance(v, bool) or v is None:
        return []
    if isinstance(v, (int, float)):
        return [str(v)]
    if isinstance(v, dict):
        return [x for y in v.values() for x in flat_numbers(y)]
    if isinstance(v, list):
        return [x for y in v for x in flat_numbers(y)]
    return []


def signed_backed(tok: str, have: list) -> bool:
    """A number held by the data at its digits or fewer, its sign kept (number_backed drops it, as prose may say a fall of 0.13)."""
    neg = tok.startswith("-")
    return number_backed(tok, [h for h in have if str(h).startswith("-") == neg])


def shown_whole(tok: str, have: list) -> bool:
    """A number shown with a trailing zero that is one of the data's values itself: 0.30 for a recorded 0.3 (factory version 0.57.1: a
    label writes its numbers at the same digits, and the zero is no digit the data would have to hold). The value is the same number,
    sign and all; 0.40 is not a recorded 0.36."""
    if "." not in tok or not tok.endswith("0"):
        return False
    for h in have:
        with contextlib.suppress(TypeError, ValueError):
            if float(str(h).replace("\u2212", "-")) == float(tok):
                return True
    return False


def figure_text_problems(texts: list, values: list) -> list:
    """The numbers a figure's texts (or its message) give that its data does not hold: each number is one of the data's values at its
    digits or fewer, or one of them as a percentage; a year, a day before a month's name, 0 and the 95 of a 95 percent interval stand."""
    have = [x for v in values for x in flat_numbers(v)]
    pct = [str(round(float(x) * 100, 6)).rstrip("0").rstrip(".") for x in have]
    out = []
    for t in texts:
        t = str(t or "")
        for m in NUMBER_IN_TEXT.finditer(t):
            tok = m.group(0).replace("\u2212", "-")
            whole = re.fullmatch(r"\d+", tok)
            if tok in ("0", "95") or (whole and 1850 <= int(tok) <= 2100) or (whole and int(tok) <= 31 and MONTH_AFTER.match(t, m.end())):
                continue
            if signed_backed(tok, have) or shown_whole(tok, have) or (re.match(r"\s*(?:%|percent)", t[m.end():]) and signed_backed(tok, pct)):
                continue
            out.append(tok)
    return list(dict.fromkeys(out))


def script_problems(script: Path) -> list:
    """A number written into the drawing code where data go: a numeric literal in a plotting call's data (plot, errorbar, axhline...),
    other than 0 and 1, which index and offset. Layout (sizes, limits, positions of text) is free."""
    try:
        tree = ast.parse(script.read_text())
    except SyntaxError as e:
        return [f"{script.name} is not Python ({e.msg}, line {e.lineno})"]
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute) or node.func.attr not in PLOT_CALLS:
            continue
        parts = list(node.args) + [k.value for k in node.keywords if k.arg in PLOT_DATA_KEYWORDS]
        for part in parts:
            for c in ast.walk(part):
                if isinstance(c, ast.Constant) and isinstance(c.value, (int, float)) and not isinstance(c.value, bool) and c.value not in (0, 1):
                    out.append(f"{script.name}, line {c.lineno}: the number {c.value} is written into `{node.func.attr}`: a figure's values come from its data")
    return out


# How a figure writes a number (after the referee's report: one rounding rule, and one more digit where two values that differ would read
# the same), as source text the tool's drawing carries and the tool itself runs.
FIGURE_NUMBERS_SOURCE = '''

def figure_num(v, d=2):
    """A value as the figure writes it: at most d decimals, rounded half up, and never more digits than the data hold."""
    if not isinstance(v, float):
        return str(v)
    t = half_up(v, d)
    return t.rstrip("0").rstrip(".") if "." in t else t


def apart(values, d=2):
    """Each value as the figure writes it; where two values that differ would read the same, each is written with one more digit."""
    out = [figure_num(v, d) for v in values]
    clash = [i for i, v in enumerate(values) if any(j != i and out[j] == out[i] and values[j] != v for j in range(len(values)))]
    return [figure_num(v, d + 1) if i in clash else out[i] for i, v in enumerate(values)]


def minus(t):
    """A number as a label prints it: a negative one with the minus sign, as the paper's text sets it, not a hyphen (factory version 0.57.1)."""
    t = str(t)
    return "\\u2212" + t[1:] if t.startswith("-") else t


def together(values, d=2, first=None):
    """The numbers one label writes side by side (a value, then the two ends of its interval), each at the same decimals: the most any
    of them needs at the figure's digits, so that 0.27, from 0.24 to 0.30 keeps its zero (factory version 0.57.1). `first` is the first as
    already written, where another value of the mark made it take one more digit. A negative number carries the minus sign."""
    out = [figure_num(v, d) for v in values]
    most = max([len(t.partition(".")[2]) for t, v in zip(out, values) if isinstance(v, float)] or [0])
    out = [half_up(v, most) if isinstance(v, float) and most else t for t, v in zip(out, values)]
    if first is not None and len(str(first)) > len(out[0]):
        out[0] = str(first)
    return [minus(t) for t in out]
'''
exec(FIGURE_NUMBERS_SOURCE)  # defines figure_num, apart, minus and together here too
FREE_CODE = "drawn by free code, values not checked"
BY_THE_TOOL = "drawn by the tool from the figure plan's data"
MARKS = ("points", "line", "interval", "reference", "categories")
COLOR_NAMES = ("dark", "red", "grey", "green")
RENDERER = '''# /// script
# requires-python = ">=3.11"
# dependencies = ["matplotlib"]
# ///
"""The tool's own drawing of a figure (sf.py manuscript draw, factory version 0.54.0): the figure plan's marks, each from the figure's
data by field, and nothing else; no number of its own but 0 for a reference line."""
import json, re, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter
''' + HALF_UP_SOURCE + FIGURE_NUMBERS_SOURCE + '''

d = json.load(open(sys.argv[1]))
spec = d["draw"]
vals = {}
for s in d["sources"]:
    vals.update(s["values"])


def get(f):
    if isinstance(f, list):
        return [get(x) for x in f]
    if f == 0:
        return 0
    if f in vals:
        return vals[f]
    for k in sorted(vals, key=len, reverse=True):
        if f.startswith(k + "."):
            v = vals[k]
            for part in f[len(k) + 1:].split("."):
                v = v[int(part)] if isinstance(v, list) else v[part]
            return v
    raise SystemExit("no field " + str(f))


num = figure_num


def text(t):
    """A text of the plan with each {field} written as the figure writes a number, and {field:.3f} at the decimals asked, by the same rule."""
    return re.sub(r"\\{([^{}:]+)(?::([^{}]*))?\\}", lambda m: minus(half_up(get(m.group(1)), int(m.group(2)[1]))) if m.group(2) else minus(num(get(m.group(1)))),
                  str(t or ""))


COLORS = {"dark": "#1f3b57", "red": "#b4453a", "grey": "#7a7f85", "green": "#2a7f62"}
panels = spec["panels"]
fig, axes = plt.subplots(1, len(panels), figsize=tuple(spec.get("size") or (7.2, 3.8)), dpi=200, squeeze=False,
                         gridspec_kw={"width_ratios": spec.get("widths") or [1] * len(panels)})
for ax, p in zip(axes[0], panels):
    for m in p.get("marks") or []:
        c, lab, k = COLORS.get(m.get("color"), COLORS["dark"]), text(m.get("label")) or None, m["kind"]
        ls = "--" if m.get("style") == "dashed" else "-"
        if k == "points":
            ax.plot(get(m["x"]), get(m["y"]), {"diamond": "D", "small": "."}.get(m.get("style"), "o"), color=c,
                    ms={"small": 2.5}.get(m.get("style"), 6), label=lab, linestyle="none")
        elif k == "line":
            ax.plot(get(m["x"]), get(m["y"]), color=c, lw=1.6, ls=ls, marker="o" if m.get("points") else None, ms=4, label=lab)
        elif k == "interval":
            e, lo, hi = get(m["estimate"]), get(m["low"]), get(m["high"])
            ax.errorbar([e], [0], xerr=[[e - lo], [hi - e]], fmt="o", color=c, ms=6, capsize=4, lw=1.6, label=lab)
            said = together([e, lo, hi])  # at the same digits, a negative number with the minus sign (factory version 0.57.1)
            ax.text(e, -0.25, said[0] + ", from " + said[1] + " to " + said[2], ha="center", fontsize=7, color=c)
            ax.set_yticks([])
            ax.set_ylim(-0.5, 0.5)
        elif k == "reference":
            (ax.axvline if "x" in m else ax.axhline)(get(m["x"] if "x" in m else m["y"]), color=c, lw=1.1, ls=ls, label=lab)
        elif k == "categories":
            items = m["items"]
            shown = apart([get(it["x"]) for it in items])
            for i, it in enumerate(items):
                x, y = get(it["x"]), len(items) - 1 - i
                if "low" in it and "high" in it:  # a value with its interval, as an error bar with its numbers beside it
                    lo, hi = get(it["low"]), get(it["high"])
                    ax.errorbar([x], [y], xerr=[[x - lo], [hi - x]], fmt="o", color=COLORS.get(it.get("color"), c), ms=6, capsize=4, lw=1.6)
                    said = together([x, lo, hi], first=shown[i])
                    ax.annotate(said[0] + ", from " + said[1] + " to " + said[2], (x, y), textcoords="offset points", xytext=(5, 6), fontsize=7)
                    continue
                ax.plot([x], [y], "o", color=COLORS.get(it.get("color"), c), ms=6)
                if it.get("bound") in ("lower", "upper"):  # a bound, not a value: an arrow toward where the value may lie (factory version 0.57.1)
                    way = 1 if it["bound"] == "lower" else -1
                    ax.annotate("", xy=(x, y), xytext=(34 * way, 0), textcoords="offset points",
                                arrowprops={"arrowstyle": "<-", "color": COLORS.get(it.get("color"), c), "lw": 1.6})
                    ax.annotate(("at least " if way == 1 else "at most ") + minus(shown[i]), (x, y), textcoords="offset points", xytext=(5, 6), fontsize=7)
                    continue
                ax.annotate(minus(shown[i]), (x, y), textcoords="offset points", xytext=(5, 5), fontsize=7)
            ax.set_yticks(range(len(items)))
            ax.set_yticklabels([text(it["label"]) for it in items][::-1], fontsize=7.5)
            ax.set_ylim(-0.6, len(items) - 0.4)
    ax.set_title(text(p.get("title")), fontsize=9, loc="left")
    ax.set_xlabel(text(p.get("x_label")), fontsize=8)
    ax.set_ylabel(text(p.get("y_label")), fontsize=8)
    if p.get("y_scale") == "log":
        ax.set_yscale("log")
        ax.yaxis.set_major_locator(LogLocator(subs=(1.0, 2.0, 5.0)))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: format(v, "g")))
        ax.yaxis.set_minor_formatter(NullFormatter())
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(labelsize=7.5)
    if any(m.get("label") for m in p.get("marks") or []):
        ax.legend(frameon=False, fontsize=7, loc=p.get("legend") or "best")
fig.tight_layout()
fig.savefig(sys.argv[2], format="png")
'''


def field_value(values: dict, f):
    """A field of a figure's data, as the tool's drawing reads it: a key of its values, or a dotted path inside one; 0 alone as a number."""
    if f == 0:
        return 0
    if isinstance(f, list):
        return [field_value(values, x) for x in f]
    f = str(f)
    if f in values:
        return values[f]
    for k in sorted(values, key=len, reverse=True):
        if f.startswith(k + "."):
            return field_of(values[k], f[len(k) + 1:])
    raise KeyError(f)


def spec_texts(spec: dict) -> list:
    """Every text a drawing spec writes itself, its fields' placeholders left out."""
    out = []
    for p in spec.get("panels") or []:
        out += [p.get(k) for k in ("title", "x_label", "y_label")]
        for m in p.get("marks") or []:
            out.append(m.get("label"))
            out += [it.get("label") for it in m.get("items") or []]
    return [re.sub(r"\{[^{}]*\}", " ", str(t)) for t in out if t]


def spec_problems(spec, values: dict) -> list:
    """Why a drawing spec cannot be drawn by the tool: a panel or a mark it does not know, a field the figure's data does not hold, a
    number written into a mark (0 for a reference line apart) or into a text."""
    if not isinstance(spec, dict) or not isinstance(spec.get("panels"), list) or not 1 <= len(spec["panels"]) <= 3:
        return ["`draw` holds one to three `panels`, each with its `marks`"]
    p = []

    def field(f, where):
        if isinstance(f, bool) or (isinstance(f, (int, float)) and f != 0):
            p.append(f"{where}: the number {f} is written into the drawing; a figure's values come from its data, by field")
            return
        try:
            field_value(values, f)
        except (KeyError, IndexError, TypeError, ValueError):
            p.append(f"{where}: the figure's data holds no field {f}")
    for n, panel in enumerate(spec["panels"], 1):
        for i, m in enumerate(panel.get("marks") or [], 1):
            where = f"panel {n}, mark {i}"
            if not isinstance(m, dict) or m.get("kind") not in MARKS:
                p.append(f"{where}: a mark is one of {', '.join(MARKS)}")
                continue
            if m.get("color") not in (None, *COLOR_NAMES):
                p.append(f"{where}: a colour is one of {', '.join(COLOR_NAMES)}")
            need = {"points": ("x", "y"), "line": ("x", "y"), "interval": ("estimate", "low", "high"), "categories": ("items",),
                    "reference": ()}[m["kind"]]
            for k in need:
                if k not in m:
                    p.append(f"{where}: a {m['kind']} mark gives `{k}`")
            for k in ("x", "y", "estimate", "low", "high"):
                if k in m and m["kind"] != "reference":
                    for f in (m[k] if isinstance(m[k], list) else [m[k]]):
                        if f == 0 and m["kind"] != "reference":
                            p.append(f"{where}: the number 0 is written into a {m['kind']} mark; only a reference line may stand at 0")
                        else:
                            field(f, where)
            if m["kind"] == "reference":
                if ("x" in m) == ("y" in m):
                    p.append(f"{where}: a reference line gives `x` or `y`")
                else:
                    field(m.get("x", m.get("y")), where)
            for it in m.get("items") or []:
                field(it.get("x"), where)
                if ("low" in it) != ("high" in it):
                    p.append(f"{where}: an item's interval gives both `low` and `high`")
                if it.get("bound") not in (None, "lower", "upper"):  # factory version 0.57.1: a value that is a bound is drawn as one
                    p.append(f"{where}: an item's `bound` is `lower` or `upper` (a value the source gives as at least, or at most, that)")
                elif it.get("bound") and ("low" in it or "high" in it):
                    p.append(f"{where}: an item is a bound or an interval, not both")
                for k in ("low", "high"):
                    if k in it:
                        field(it[k], where)
        for t in re.findall(r"\{([^{}:]+)", " ".join(str(x) for x in [panel.get("title"), panel.get("x_label"), panel.get("y_label")]
                                                    + [mm.get("label") for mm in panel.get("marks") or []]
                                                    + [it.get("label") for mm in panel.get("marks") or [] for it in mm.get("items") or []] if x)):
            field(t, f"panel {n}, a text")
        for t in re.findall(r"\{[^{}:]+:([^{}]*)\}", " ".join(str(x) for x in [panel.get("title"), panel.get("x_label"), panel.get("y_label")]
                                                           + [mm.get("label") for mm in panel.get("marks") or []]
                                                           + [it.get("label") for mm in panel.get("marks") or [] for it in mm.get("items") or []] if x)):
            if not re.fullmatch(r"\.\df", t):
                p.append(f"panel {n}, a text: a field is written as {{field}} or {{field:.2f}}, not with the format {t}")
    loose = figure_text_problems(spec_texts(spec), [values])
    if loose:
        p.append(f"the drawing's texts give {', '.join(loose)}, which the figure's data does not hold: write a value as a field, {{field:.2f}}")
    for w, instead in common.factory_words_in(" | ".join(spec_texts(spec))):  # factory version 0.57.0: a figure's words are a paper's too
        p.append(f"the drawing's texts say \"{w}\", the record's word, not a paper's ({instead})")
    return p


def figure_data(fig: dict) -> dict:
    return {"figure": fig["id"], "message": fig["message"], "not_preregistered": fig["not_preregistered"], "draw": fig.get("draw"),
            "sources": [{"from": s["from"], "sha256": s["sha256"], "values": s["values"]} for s in fig["sources"]]}


def approved_plan(m: Manuscript) -> dict | None:
    """The figure plan in force: the last plan recorded, when the scientist's approval names it; else None."""
    planned, approved = m.last("figures.planned"), m.last("figures.approved")
    if planned and approved and approved["data"].get("plan_sha") == planned["data"].get("plan_sha") and approved["seq"] > planned["seq"]:
        return planned
    return None


def manuscript_figures(study: Study, a) -> None:
    """The figure plan: proposed (checked, its figures' data written, each figure refused that needs a value no output record holds),
    or approved as the scientist told the agent."""
    out, m, model = manuscript_of(study, a)
    if not study.events() or not any(e["kind"] == "unblinding.finished" for e in study.events()):
        raise Refused("the figures are planned after the unblinding: there is no result to draw yet")
    told_by, in_words = told_words(a)
    if getattr(a, "approve", False):
        if not told_by:
            raise Refused("the scientist approves the plan as their word told to the agent: --approve with --told-by and --in-words")
        planned = m.last("figures.planned")
        if not planned:
            raise Refused("there is no figure plan to approve: propose one first (`sf.py manuscript figures --file <plan>`)")
        if sha_file(out / FIGURE_PLAN) != planned["data"]["plan_sha"]:
            raise Refused(f"{FIGURE_PLAN} is not the plan recorded (its checksum differs): propose it again")
        waiting = [f for f in planned["data"]["figures"] if not f["held"]]
        if waiting:
            raise Refused("a figure the plan proposes needs values no output record holds, so the plan cannot be approved yet: "
                          + "; ".join(f"{f['id']} waits on an analysis ({f['needs_analysis']})" for f in waiting)
                          + ". The analyst runs it first, or the plan takes the figure out")
        m.append(a.by, model, "figures.approved", {"plan_sha": planned["data"]["plan_sha"], "told_by": told_by, "said": in_words, "standing": TOLD})
        print(f"figure plan approved, as {told_by} told the agent (standing: {TOLD}): " + "; ".join(
            f"Figure {f['n']}, {f['message'].rstrip('.')}" for f in planned["data"]["figures"]) + ". Next, `sf.py manuscript draw`.")
        return
    if told_by:
        raise Refused("--told-by and --in-words go with --approve: the plan is the agent's, the approval the scientist's")
    if not getattr(a, "file", None):
        raise Refused("name the plan with --file (YAML: figures: [{id, message, sources, script}]), or approve it with --approve")
    genre = paper_genre(getattr(a, "factory", None))
    figs, p = figure_plan_problems(study, Path(a.file), genre, m)
    if p:
        raise Refused("the figure plan cannot be recorded: " + "; ".join(p) + ". Nothing was written")
    folder_to_write(out, "paper draft")
    shutil.copyfile(Path(a.file), out / FIGURE_PLAN)
    (out / FIGURE_DATA).mkdir(exist_ok=True)
    for f in figs:
        dest = out / FIGURE_DATA / f"{f['id']}.json"
        if f["held"]:
            dest.write_text(json.dumps(figure_data(f), indent=1, sort_keys=True, ensure_ascii=False) + "\n")
            f["data_sha"] = sha_file(dest)
        else:
            dest.unlink(missing_ok=True)
            f["data_sha"] = None
    m.append(a.by, model, "figures.planned", {"plan_sha": sha_file(out / FIGURE_PLAN), "figures": figs})
    lines = [f"Figure {f['n']} ({f['id']}): {f['message']} From " + "; ".join(s["from"] for s in f["sources"])
             + ("" if f["held"] else f". Refused for now: it needs {', '.join(f['missing'])}, which no output record holds; the analysis that "
                                     f"would produce it: {f['needs_analysis']}")
             + "".join(f"\n  To tell the scientist: {x}." for x in f.get("comparison_notes") or []) for f in figs]
    print("figure plan recorded, for the scientist to approve or change:\n" + "\n".join(lines)
          + ("\nOnce every figure is held, record their approval with `sf.py manuscript figures --approve --told-by <their name> --in-words \"<what they said>\"`."))


def manuscript_draw(study: Study, a) -> None:
    """Each figure of the approved plan drawn by its script, in the sandbox, from its figure's data alone (figure-data/<id>.json, the
    values the plan named from output records); the figure, the script and the data recorded by checksum."""
    out, m, model = manuscript_of(study, a)
    planned = approved_plan(m)
    if not planned:
        raise Refused("the figures are drawn from an approved plan: propose it (`manuscript figures --file`) and record the scientist's approval")
    drawn = []
    for f in planned["data"]["figures"]:
        data = out / FIGURE_DATA / f"{f['id']}.json"
        if sha_file(data) != f.get("data_sha"):
            raise Refused(f"the data of figure {f['id']} is not what the plan recorded (its checksum differs): record the plan again")
        dest = out / "figures" / f"{f['id']}.png"
        if f.get("draw"):  # the tool's own drawing: its marks, from the data by field (factory version 0.54.0, the recheck's R5)
            texts = draw_one(study, out, None, data, dest)
            loose = figure_text_problems(texts, [s["values"] for s in json.loads(data.read_text())["sources"]])
            if loose:
                dest.unlink(missing_ok=True)
                raise Refused(f"figure {f['id']} shows {', '.join(loose)}, which its data does not hold. Nothing more was drawn")
            drawn.append({"id": f["id"], "file": f"figures/{dest.name}", "sha256": sha_file(dest), "drawn_by": BY_THE_TOOL,
                          "renderer_sha": sha_text(RENDERER), "data_sha": f["data_sha"]})
            continue
        script = out / str(f.get("script") or "")
        if not f.get("script") or not script.is_file() or not script.resolve().is_relative_to(out.resolve()):
            raise Refused(f"figure {f['id']} names no script in the draft's folder (`script:` in the plan, such as {FIGURE_SCRIPTS}/{f['id']}.py)")
        draw_one(study, out, script, data, dest)  # free code: run in the sandbox with its data alone, its values not checked
        stamp_free_code(study, out, dest)
        drawn.append({"id": f["id"], "file": f"figures/{dest.name}", "sha256": sha_file(dest), "drawn_by": FREE_CODE, "image_mark": FREE_CODE,
                      "script": script.relative_to(out).as_posix(), "script_sha": sha_file(script), "data_sha": f["data_sha"]})
    for d in drawn:
        m.append(a.by, model, "figure.drawn", d)
    print(f"{len(drawn)} figure(s) drawn in the sandbox from their data alone: " + ", ".join(f"{d['file']} ({d['drawn_by']})" for d in drawn)
          + ". Next, the words of the draft (`sf.py paper-draft --words`).")


STAMP = '''# /// script
# requires-python = ">=3.11"
# dependencies = ["matplotlib"]
# ///
"""The tool's mark on a figure drawn by free code (sf.py manuscript draw, factory version 0.54.0): the figure as drawn, with the mark
in its lower right corner, where no caption can take it away."""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mi
import matplotlib.pyplot as plt

img = mi.imread(sys.argv[1])
h, w = img.shape[:2]
fig = plt.figure(figsize=(w / 200, h / 200), dpi=200)
ax = fig.add_axes([0, 0, 1, 1])
ax.imshow(img)
ax.axis("off")
fig.text(0.995, 0.005, sys.argv[3], ha="right", va="bottom", fontsize=6, color="#b4453a",
         bbox={"facecolor": "white", "edgecolor": "#b4453a", "linewidth": 0.5, "pad": 1.5})
fig.savefig(sys.argv[2], format="png", dpi=200)
'''


def stamp_free_code(study: Study, out: Path, dest: Path) -> None:
    """Mark a figure drawn by free code in the image itself: the tool's own script, run in the sandbox on the drawn PNG alone, writes
    "drawn by free code, values not checked" into its corner; refused when the mark is not among the texts the new image shows."""
    scratch = sandbox.make_scratch("sf-stamp-")
    try:
        work = scratch / "work"
        (work / "stamp.py").write_text(STAMP + TEXT_FOOTER)
        shutil.copyfile(dest, work / "drawn.png")
        try:
            ready = sandbox.Prepared(["uv", "run"], work / "stamp.py", scratch, pin=scripts_pin(), untrusted=[out, study.d],
                                     mark=("SF_INSIDE_A_STEP", "figure"))
            ran = ready.run([str(work / "stamp.py"), "drawn.png", "figure.png", FREE_CODE], work, never_read=[str(study.d), str(out)],
                            never_write=[str(study.d), str(out)])
        except sandbox.Cannot as why:
            raise Refused(f"the figure drawn by free code could not be marked: {why}")
        texts = None
        with contextlib.suppress(OSError, ValueError):
            texts = json.loads((work / FIGURE_TEXTS).read_text())
        if ran["code"] != 0 or not (work / "figure.png").is_file() or FREE_CODE not in (texts or []):
            dest.unlink(missing_ok=True)
            raise Refused(f"the figure {dest.name}, drawn by free code, could not be marked \"{FREE_CODE}\" in its image, so it was not kept: "
                          + norm(str(ran.get("err") or ""))[-300:])
        shutil.copyfile(work / "figure.png", dest)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def draw_one(study: Study, out: Path, script: Path | None, data: Path, dest: Path) -> list:
    """Run a figure's script in the sandbox with its data alone; the texts the figure shows (its tick labels apart), read by a footer the
    tool adds to the script's copy."""
    scratch = sandbox.make_scratch("sf-figure-")
    try:
        work = scratch / "work"
        script = Path(script) if script else None
        name = script.name if script else "the-tools-drawing.py"
        (work / name).write_text((script.read_text() if script else RENDERER) + TEXT_FOOTER)
        script = work / name
        shutil.copyfile(data, work / "figure-data.json")
        try:
            ready = sandbox.Prepared(["uv", "run"], work / script.name, scratch, pin=scripts_pin(), untrusted=[out, study.d],
                                     mark=("SF_INSIDE_A_STEP", "figure"))
            ran = ready.run([str(work / script.name), "figure-data.json", "figure.png"], work, never_read=[str(study.d), str(out)],
                            never_write=[str(study.d), str(out)])
        except sandbox.Cannot as why:
            raise Refused(f"the figure's script was not run: {why}")
        wrong = sandbox.judged(ran, "the figure's script")
        if wrong["not_run"] is not None:
            raise Refused("the figure's script was not run: this machine has a kernel sandbox, and it could not be put up (" + wrong["not_run"] + ")")
        if ran["code"] != 0 or not (work / "figure.png").is_file():
            raise Refused(f"the figure's script {script.name} drew nothing (exit {ran['code']}): " + " ".join(str(ran.get("err") or "").split())[-300:])
        texts = None
        with contextlib.suppress(OSError, ValueError):
            texts = json.loads((work / FIGURE_TEXTS).read_text())
        if not isinstance(texts, list):
            raise Refused(f"the texts of the figure {script.name} drew could not be read: leave its figure open at the end (no plt.close, no exit), "
                          "so the tool can check every number it shows")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(work / "figure.png", dest)
        return texts
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def plan_figures_for_draft(out: Path) -> list | None:
    """The approved plan's figures as the draft shows them, each drawn as last recorded; None when no plan is approved. Refused when a
    figure of the plan is not drawn, or its file is not the one drawn."""
    m = Manuscript(out)
    planned = approved_plan(m)
    if not planned:
        return None
    drawn = {e["data"]["id"]: e["data"] for e in m.events() if e["kind"] == "figure.drawn" and e["seq"] > planned["seq"]}
    figs = []
    for f in planned["data"]["figures"]:
        d = drawn.get(f["id"])
        if not d or sha_file(out / d["file"]) != d["sha256"]:
            raise Refused(f"figure {f['id']} of the approved plan is not drawn as recorded: run `sf.py manuscript draw`")
        figs.append({"id": f["id"], "file": d["file"], "dest": d["file"], "caption": f["message"], "message": f["message"],
                     "source": "the figure plan", "not_preregistered": f["not_preregistered"],
                     "values": [s["values"] for s in f["sources"]], "drawn_from": [s["from"] for s in f["sources"]],
                     "source_shas": [s.get("sha256") for s in f["sources"]], "no_interval_for": list(f.get("no_interval_for") or []),
                     "drawn_by": d.get("drawn_by") or FREE_CODE})
    return figs


def with_free_code_note(fig: dict, caption: str) -> str:
    """A caption with the note a figure drawn by free code carries, in the tool's words, whoever wrote the rest (factory version 0.54.0)."""
    caption = " ".join(str(caption or "").split())
    if fig.get("drawn_by") != FREE_CODE:
        return caption
    note = FREE_CODE[0].upper() + FREE_CODE[1:] + "."
    while caption.endswith(note):  # the tool's own sentence, always last: words elsewhere in the caption never stand for it
        caption = caption[: -len(note)].rstrip()
    return (caption.rstrip(".") + ". " if caption else "") + note


# ---- the genre --------------------------------------------------------------------------------------------------------------------
def paper_genre(factory=None) -> dict | None:
    key = output_settings_of(factory)["paper_draft"].get("genre")
    return dict(common.GENRES[key], key=key) if key else None


# ---- repetition -------------------------------------------------------------------------------------------------------------------
def plain_tokens(sentence: str) -> list:
    return [w.lower() for w in PLAIN_WORD.findall(without_marks(sentence))]


LIGHT_WORDS = {"the", "a", "an", "of", "to", "in", "and", "with", "from", "for", "on", "by", "at", "as", "is", "was", "were", "be", "that",
               "this", "or", "per", "c", "decade", "percent", "its", "it", "than", "into", "over"}
NEAR_REPEAT = 0.75  # a body sentence whose content words are this much another's says it again


def light(tokens) -> bool:
    """A phrase made mostly of numbers, units and small words: the standard form of a result, which a paper repeats on purpose."""
    return sum(1 for t in tokens if t in LIGHT_WORDS or re.fullmatch(r"[\d.]+", t)) * 2 >= len(tokens)


def phrase_repeats(texts: list, n: int = REPEATED_WORDS, times: int = REPEATED_TIMES) -> list:
    """Each phrase of n words or more that the texts [(where, text)] use `times` times or more (in different sentences), in words; a
    phrase mostly of numbers, units and small words (the standard form of an estimate) is left out."""
    counts = {}
    for where, t in texts:
        for s in SENTENCE_END.split(" ".join(str(t or "").split())):
            words, here = plain_tokens(s), set()
            for i in range(len(words) - n + 1):
                g = tuple(words[i:i + n])
                if g not in here and not light(g):
                    here.add(g)
                    counts.setdefault(g, []).append(where)
    found = []
    for g, at in counts.items():
        if len(at) >= times and not any(g[:-k] == h[k:] or g[k:] == h[:-k] for h, _ in found for k in range(1, n)):
            found.append((g, at))
    return [f"\"{' '.join(g)}\" is used {len(at)} times ({', '.join(dict.fromkeys(at))}): say it once, and refer to it after" for g, at in found]


def content_of(sentence: str) -> set:
    return {t for t in plain_tokens(sentence) if (len(t) >= 4 and t not in STOP_WORDS and t not in LIGHT_WORDS) or re.fullmatch(r"\d[\d.]*", t)}


def near_repeats(texts: list, times: int = REPEATED_TIMES) -> list:
    """A sentence said again in other words: body sentences whose content words (words of four letters or more and numbers) are at least
    three quarters the same, found `times` times or more. A synonym swapped (interval for range) does not make a new sentence."""
    sents = [(where, s, content_of(s)) for where, t in texts for s in SENTENCE_END.split(norm(t)) if len(content_of(s)) >= 5]
    out, seen = [], set()
    for i, (w, s, c) in enumerate(sents):
        if i in seen:
            continue
        like = [j for j, (_, _, d) in enumerate(sents) if j != i and len(c & d) / min(len(c), len(d)) >= NEAR_REPEAT]
        if len(like) + 1 >= times:
            seen.update(like)
            out.append(f"\"{s[:70]}\" is said {len(like) + 1} times in other words ({', '.join(dict.fromkeys([w] + [sents[j][0] for j in like]))}): "
                       "say it once, and refer to it after")
    return out


COPIED_WORDS = 6  # a run of this many words of a library passage, outside quotation marks, is the work's sentence, not the paper's
COPIED_CONTENT = 3  # of which at least this many are ordinary words: written in lower case, and neither numbers, units nor small words
COPIED_REFUSED = 8  # in the writer's words a run of this many words, four of them ordinary, is refused; a shorter one is a flag
QUOTED = re.compile(r'"[^"]*"|``.*?\'\'|\u2018(?:[^\u2019]|\u2019(?=\w))*\u2019(?!\w)', re.S)  # straight marks, LaTeX's, single curly marks


def without_quotations(text: str) -> str:
    """A text with its quotations taken out, each leaving a mark that ends a run (after the recheck of 0.57.0, L1): double curly marks,
    a passage inside them that holds marks of its own included; straight double marks; LaTeX's two backticks and two apostrophes; single
    curly marks (an apostrophe inside a word is no closing mark); a block quote whole. Taken out of the whole text, before it is read
    sentence by sentence, so that a quotation of two sentences is one quotation."""
    t = str(text or "")
    if t.lstrip().startswith(">"):
        return " "
    out, depth, start = [], 0, 0
    for i, ch in enumerate(t):
        if ch == "\u201c":
            if depth == 0:
                out.append(t[start:i])
                start = i
            depth += 1
        elif ch == "\u201d" and depth:
            depth -= 1
            if depth == 0:
                out.append(" \x00 ")
                start = i + 1
    out.append(t[start:])  # a first mark that is never closed is no quotation: the text after it is read
    return QUOTED.sub(" \x00 ", "".join(out))


def copy_tokens(text) -> list:
    """Words for comparing a sentence with a passage, as written: a decimal whole, a hyphenated word as its parts."""
    return re.findall(r"[^\W_]+(?:[.'\u2019][^\W_]+)*", str(text or ""))


def copied_from(sentence: str, entries: list) -> tuple | None:
    """(the words, the work's id, the passage's place, `refuse` or `flag`) when a text repeats COPIED_WORDS or more words in a row of a
    passage of the study's library outside quotation marks (after the referee's report on the walkthrough's paper: citing sentences that
    follow an abstract word for word); None otherwise. A run counts by its ordinary words, those the text writes in lower case that are
    neither numbers, units nor small words: a name or an acronym is no content (after the recheck, N3: a dataset named in full is no copy
    of the passage that names it), so a run needs three ordinary words, a third of it at least. The longest such run is given, and is to
    be refused in the writer's words when it holds COPIED_REFUSED words, four of them ordinary; a shorter one is a flag."""
    best = None
    parts = [copy_tokens(x) for x in without_quotations(without_marks(str(sentence or ""))).split("\x00")]
    for e in entries or []:
        for x in e.get("passages") or []:
            words = [w.lower() for w in copy_tokens(x.get("text"))]
            for part in parts:
                if len(part) < COPIED_WORDS or len(words) < COPIED_WORDS:
                    continue
                for b in difflib.SequenceMatcher(None, [w.lower() for w in part], words, autojunk=False).get_matching_blocks():
                    run = part[b.a:b.a + b.size]
                    content = sum(1 for t in run if t == t.lower() and t.isalpha() and t not in LIGHT_WORDS)
                    if b.size >= COPIED_WORDS and content >= COPIED_CONTENT and content * 3 >= b.size and (best is None or b.size > len(best[0].split())):
                        best = (" ".join(t.lower() for t in run), e["id"], x.get("at"), "refuse" if b.size >= COPIED_REFUSED and content > COPIED_CONTENT else "flag")
    return best


def copied_runs(text: str, entries: list) -> list:
    """[(the sentence, the run found in it)] for each sentence of a text that repeats a run of a library passage; quotations are taken out
    of the whole text first."""
    out = []
    for sent in SENTENCE_END.split(without_quotations(norm(text))):
        hit = copied_from(sent, entries)
        if hit:
            out.append((" ".join(sent.replace("\x00", "\"...\"").split()), hit))
    return out


MAY_STAND = ("a name or a standard phrase of the field may stand, and the scientist can say so once for the paper (`sf.py library find --answer "
             "copied`, with their reason)")


def copied_problems(where: str, text: str, entries: list, level: str | None = None) -> list:
    """Each sentence of a text that repeats a run of a library passage outside quotation marks, in words; `level` keeps the runs to refuse
    (`refuse`) or those to flag (`flag`) in the writer's words, None every run (your own text, where each is a flag)."""
    return [f"{where}: \"{sent[:60]}\" repeats {len(run.split())} words in a row of a passage of {wid} ({at}), \"{run}\", outside quotation marks: "
            + ("say what the work found in your own words, with its number and what the number is for, or quote it; where the run is a name or a "
               "standard phrase of the field, word the sentence around it so that fewer than eight words run together" if lv == "refuse" and level == "refuse" else
               f"if these are the work's own words, say what it found in your own words or quote it; {MAY_STAND}")
            for sent, (run, wid, at, lv) in copied_runs(text, entries) if level in (None, lv)]


def same_reading_flags(words: dict, facts: dict) -> list:
    """Flags: a number in the writer's words that two values of one series of a figure's data would both give at its digits (0.07 for a
    recorded 0.07 and a recorded 0.065). Where two recorded values would print the same and differ, a paper gives one more digit. Not
    flagged (after the recheck of 0.57.0, T5): a number the results hold at these digits, which a reader takes for the result (the estimate
    is one of its figure's values); and a number one of whose two values the words also give with one more digit, which tells them apart."""
    # factory version 0.58.0 (T18): numbers are matched with their sign; -0.07, the low end of an interval, is not 0.07 or 0.065
    own = {t.replace("\u2212", "-") for t in fact_numbers(facts.get("results") or {})}
    series = [(f.get("id"), [x for x in v if isinstance(x, (int, float)) and not isinstance(x, bool)])
              for f in facts.get("figures") or [] for src in f.get("values") or [] if isinstance(src, dict) for v in src.values() if isinstance(v, list)]
    out = []
    texts = [x for k in ("key_points", "plain_summary", "abstract", "results", "conclusions") for x in as_list(words.get(k))]
    texts += [str(v) for v in (words.get("captions") or {}).values()] if isinstance(words.get("captions"), dict) else []
    tokens = list(dict.fromkeys(m.group(0).replace("\u2212", "-") for t in texts for m in PAGE_NUMBER.finditer(FIGURE_REF.sub(" ", without_marks(t))) if "." in m.group(0)))
    given = set(tokens)
    for tok in tokens:
        dec = len(tok.partition(".")[2])
        if tok in own:
            continue
        for fid, vals in series:
            same = sorted({v for v in vals if rounded(v, dec).replace("\u2212", "-") == tok and len(repr(float(v)).partition(".")[2]) >= dec}, reverse=True)
            if len(same) > 1 and not any(rounded(v, dec + 1).replace("\u2212", "-") in given for v in same):
                out.append(f"{tok} is what {' and '.join(repr(v) for v in same)} of the data of figure {fid} both read at these digits: give the one you "
                           "mean with one more digit, so that a reader can tell them apart")
                break
    return out


def summary_repeats(words: dict) -> list:
    """Flags: a sentence of the abstract, the plain-language summary, a key point or the conclusions whose words are mostly a
    Results sentence's. A summary says the result again in fewer words; it does not copy the Results."""
    results = [plain_tokens(s) for p in paragraphs(words.get("results")) for s in SENTENCE_END.split(p)]
    out = []
    for slot in ("abstract", "plain_summary", "key_points", "conclusions"):
        for x in as_list(words.get(slot)):
            for s in SENTENCE_END.split(" ".join(x.split())):
                t = plain_tokens(s)
                if len(t) < 6:
                    continue
                best = max((difflib.SequenceMatcher(None, t, r).ratio() for r in results), default=0)
                if best >= REPEATS_RESULTS:
                    out.append(f"{slot.replace('_', ' ')}: \"{s[:70]}\" repeats a Results sentence; summarize it in other words")
    return out


# ---- the paragraphs of a draft, and their origins ----------------------------------------------------------------------------------
# ---- the draft as units, and their origins (factory version 0.54.0, after the review) ------------------------------------------------
# A unit is one block of draft.md as a person edits it: the title, the authors line, a heading, a paragraph, a caption, one item of a
# list. Every unit is tracked; the writer's draft is merged into the latest version unit by unit, so that what you wrote, changed, moved
# or deleted stands, wherever it is, the tool's own sections included.
def norm(t) -> str:
    return " ".join(str(t or "").split())


def md_units(md: str) -> list:
    """[{section, kind, text}] for each unit of a Markdown draft, in order: `item` for each line of a list, `heading` for a line that
    begins with #, `block` for anything else (a paragraph, a caption, a quote, a figure line, a table). The section is the `##` heading
    it sits under, its number left off ('' before the first)."""
    out, section = [], ""
    for block in re.split(r"\n[ \t]*\n", str(md or "")):
        lines = [ln for ln in block.strip("\n").splitlines()]
        if not any(ln.strip() for ln in lines):
            continue
        if all(ln.startswith("- ") for ln in lines):
            out += [{"section": section, "kind": "item", "text": ln.rstrip()} for ln in lines]
            continue
        text = block.strip("\n").rstrip()
        if out and out[-1]["kind"] == "heading" and out[-1]["text"].startswith("# ") and not text.startswith("#"):
            out.append({"section": section, "kind": "authors", "text": text})  # the line under the title: who wrote it, not prose
            continue
        if len(lines) == 1 and text.startswith("#"):
            if text.startswith("## "):
                section = re.sub(r"^\d+(?:\.\d+)*\s+", "", text[3:].strip())
            out.append({"section": section if text.startswith("## ") else section, "kind": "heading", "text": text})
            continue
        out.append({"section": section, "kind": "block", "text": text})
    return out


def units_md(units: list) -> str:
    """The Markdown of units: items next to each other on consecutive lines, every other unit a block of its own."""
    parts, prev = [], None
    for u in units:
        if u["kind"] == "item" and prev == "item":
            parts[-1] += "\n" + u["text"]
        else:
            parts.append(u["text"])
        prev = u["kind"]
    return "\n\n".join(parts) + "\n"


def counted(u: dict, tool: set) -> bool:
    """Whether a unit is prose whose origin the Use of AI statement counts: the title, a paragraph, a caption, a key point or an item
    you wrote; not the tool's sections, its notes, evidence lists and stamp, a heading, a figure line, a table or what is still to write."""
    t = norm(u["text"])
    if u["kind"] == "authors" or u["section"] in TOOL_SECTIONS or plain_words(t) in tool or plain_words(re.sub(r"^- ", "", t)) in tool:
        return False
    if u["kind"] == "heading":
        return t.startswith("# ")
    if t.startswith(("![", "|", ">", "*For you to write", "*[For you to write", "[To be written", "- [To be written", "[For you to give")):
        return False
    return True


SENTENCE_START = re.compile(r"(?<=[.!?])\s+(?=(?:[\"\u201c\u2018]|``)?[A-Z@])")  # a sentence may begin with a citation mark or a quotation mark


def sentences_of(text: str) -> list:
    """The sentences of a unit of the draft, for its origin and for the citation check. A sentence begins with a capital letter, with a
    citation mark (@key found ...) or with a quotation mark before either (after the recheck of 0.57.0, T8: such a sentence was read as
    the end of the one before, which then cited every work of both)."""
    t = re.sub(r"^(?:- |# )", "", norm(text))
    return [s for s in SENTENCE_START.split(t) if s.strip()]


DATE_IN_TEXT = re.compile(r"\b(?:\d{1,2} )?(?:" + "|".join(MONTHS) + r")(?: \d{1,2},)? \d{4}\b|\b\d{4}-\d{2}(?:-\d{2})?\b")
FACT_PLACES = ("results", "sensitivity_not_preregistered", "simulation", "data", "method", "next_test")  # where a number is looked for first


def fact_ids_of(text: str, facts: dict) -> list:
    """The places in the fact sheet that hold the numbers a paragraph gives, whole tokens only, at most twelve (factory version 0.57.0, after
    the walkthrough): a date's day and year, a count of one digit (said in words), and a number in a sentence that credits a work (it is the
    work's, from its passage) are not looked up; a series' single values are not facts a sentence quotes; and a Results paragraph that opens
    with its figure is read against that figure's values first, then the results, the sensitivity analyses and the simulation study."""
    index = []

    def walk(v, at=""):
        if at.split(".")[0] in ("open_research", "stamp", "venue", "says", "style_guide", "writing_sample", "genre", "citations", "literature",
                                "dates_in_words", "question", "decisions_and_judgement_calls", "the_result_in_words", "contributions"):
            return
        if isinstance(v, dict):
            for k, x in v.items():
                walk(x, f"{at}.{k}" if at else str(k))
        elif isinstance(v, list):
            for i, x in enumerate(v):
                walk(x, f"{at}.{i}")
        elif at.rsplit(".", 1)[-1] in ("decimals", "n", "seq", "shape") or re.search(r"\.\d+\.\d+$|\.\d+$", at) and ".record." in at:
            return  # a setting of the page, or one value of a series
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            index.append((at, str(v)))
        elif isinstance(v, str) and PAGE_NUMBER.fullmatch(v.strip()):
            index.append((at, v.strip()))
    walk(facts)
    named = sorted(figure_numbers(sentence_one(str(text)), len(facts.get("figures") or []) or None))  # the figure its first sentence names
    first = f"figures.{named[0] - 1}." if named else None
    rank = lambda at: (0 if first and at.startswith(first) else 1 + next((i for i, k in enumerate(FACT_PLACES) if at.startswith(k + ".")), len(FACT_PLACES)))  # noqa: E731
    index.sort(key=lambda x: rank(x[0]))
    forms = [f for c in facts.get("citations") or [] for f in (c.get("in_a_sentence"), str(c.get("in_parentheses") or "")[1:-1]) if f]
    own = " ".join(x for x in SENTENCE_END.split(norm(text)) if not MARK_PAREN.search(x) and not MARK_TEXT.search(x) and not any(f in x for f in forms))
    found = []
    for mt in PAGE_NUMBER.finditer(FIGURE_REF.sub(" ", DATE_IN_TEXT.sub(" ", without_marks(own)))):
        tok = mt.group(0)
        if re.fullmatch(r"(?:18|19|20)\d\d", tok) or re.fullmatch(r"\d", tok):
            continue
        for at, val in index:
            if number_backed(tok, [val]) and at not in found:
                found.append(at)
                break
    return found[:12]


def utc_minute(at) -> str:
    """A time as provenance shows it (factory version 0.57.0): in UTC to the minute, whatever offset it was written with (git gives the
    author's own), so that every row of the When column is read on one clock."""
    t = str(at or "")
    with contextlib.suppress(ValueError):
        d = dt.datetime.fromisoformat(t.replace("Z", "+00:00"))
        if d.tzinfo is not None:
            return d.astimezone(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return t[:16]


def unit_origins(versions: list, md: str, facts: dict, tool: set) -> list:
    """The origin of each counted unit of the last version, from the whole history [(whose, meta, text)], where a writer's text is its
    own rendering (before your text was merged in). A unit the writer rendered as it stands, before any version of yours held it, was
    drafted from facts. Any other is judged by its sentences against the writer's text rendered before the first version of yours that
    holds the unit (never against what the writer wrote after you): one most of whose words come from the writer's sentences (an edit
    within a sentence, a split, a merge, a move) was edited by you from a draft; one most of whose words are new was written by you. Who
    and when come from the first version that holds the unit."""
    first_writer, first_yours, corpus, yours, exact = {}, {}, [], {}, {}
    # factory version 0.59.0 (the trial's fault A): a unit of yours released on your word (`--rewrite-yours`), and what the release answered,
    # is no longer yours to find in the writer's units: its sentences do not make the writer's paragraph that took its place yours
    released = {k for whose, meta, _ in versions if whose == "writer" for k in ((meta.get("rewrote_yours") or {}).get("units") or [])
                + ((meta.get("rewrote_yours") or {}).get("cleared") or [])}
    # and every earlier version of a released unit (a near copy of it in a version of yours), since you edited it before you released it
    freed_texts = {norm(u["text"]) for whose, _, t in versions if whose == "yours" for u in md_units(t) if sha_text(norm(u["text"])) in released}
    freed = {}

    def is_freed(k: str) -> bool:
        if k not in freed:
            freed[k] = sha_text(k) in released or bool(freed_texts and near(k, freed_texts))
        return freed[k]
    for n, (whose, meta, text) in enumerate(versions):
        for u in md_units(text):
            k = norm(u["text"])
            if whose == "writer":
                first_writer.setdefault(k, (n, meta))
                corpus += [(n, norm(x)) for x in sentences_of(u["text"])]
            else:
                first_yours.setdefault(k, (n, meta))
                if counted(u, tool):  # your own sentences: in a version of yours, and no sentence the writer had written before it
                    before_n = {x for m, x in corpus if m < n}
                    into = exact if is_freed(k) else yours  # a released unit's sentences stay yours word for word, never by likeness (the review's L5)
                    for x in sentences_of(u["text"]):
                        if len(low_words(x)) >= 5 and norm(x) not in yours and norm(x) not in exact and not from_the_writer(x, before_n):
                            into[norm(x)] = meta

    def your_sentence(x):  # a sentence of yours, or one at least 60 percent like it, wherever it stands (the second recheck's 3)
        if norm(x) in yours or norm(x) in exact:
            return yours.get(norm(x)) or exact[norm(x)]
        w = low_words(x)
        return next((m for y, m in yours.items() if len(w) >= 5 and difflib.SequenceMatcher(None, low_words(y), w, autojunk=False).ratio() >= 0.6), None)
    out = []
    for u in md_units(md):
        if not counted(u, tool):
            continue
        k = norm(u["text"])
        fw, fy = first_writer.get(k), first_yours.get(k)
        pasted = [(x, your_sentence(x)) for x in sentences_of(u["text"])] if fw and (not fy or fw[0] < fy[0]) and (yours or exact) else []
        pasted = [(x, m) for x, m in pasted if m is not None]
        if pasted:  # the writer's unit holds sentences of yours: those are yours, and the unit is judged by its words
            sents = sentences_of(u["text"])
            total = sum(len(x.split()) for x in sents) or 1
            new = sum(len(x.split()) for x, _ in pasted)
            m = pasted[0][1]
            origin = YOURS if new / total > 0.5 else EDITED
            out.append({"text": k, "sha256": sha_text(k), "section": u["section"], "origin": origin, "author": m.get("author"), "at": m.get("at"),
                        "new_words_share": round(new / total, 2), "your_sentences": [norm(x) for x, _ in pasted],
                        **({"facts": fact_ids_of(k, facts)} if origin == EDITED else {})})
            continue
        if fw and (not fy or fw[0] < fy[0]):
            m = fw[1]
            out.append({"text": k, "sha256": sha_text(k), "section": u["section"],
                        "origin": DRAFTED_FROM_READINGS if u["section"] in YOUR_SECTIONS else DRAFTED, "by": m.get("by"),
                        "model": m.get("model"), "at": m.get("at"), "facts": fact_ids_of(k, facts)})
            continue
        before = {x for n, x in corpus if n < (fy[0] if fy else len(versions))}
        sents = sentences_of(u["text"])
        total = sum(len(x.split()) for x in sents) or 1
        new = sum(len(x.split()) for x in sents if not from_the_writer(x, before))
        m = (fy or (None, {}))[1]
        origin = YOURS if new / total > 0.5 else EDITED
        out.append({"text": k, "sha256": sha_text(k), "section": u["section"], "origin": origin, "author": m.get("author"), "at": m.get("at"),
                    "new_words_share": round(new / total, 2), **({"facts": fact_ids_of(k, facts)} if origin == EDITED else {})})
    return out


def in_order_share(piece: list, whole: list) -> float:
    """The share of a piece's words found, in order, in a longer text (difflib's matching blocks)."""
    return sum(b.size for b in difflib.SequenceMatcher(None, whole, piece, autojunk=False).get_matching_blocks()) / max(len(piece), 1)


def from_the_writer(sentence: str, corpus: set) -> bool:
    """Whether a sentence is the writer's: one it wrote; one whose words, in order, are at least 60 percent like a sentence it wrote
    (difflib's ratio: an edit within the sentence); or a piece at least 80 percent of whose words stand, in order, in one sentence it wrote
    (a clause split off). Any other sentence is yours."""
    s = norm(sentence)
    if s in corpus:
        return True
    words = low_words(s)
    for w in corpus:
        ww = low_words(w)
        if difflib.SequenceMatcher(None, ww, words, autojunk=False).ratio() >= 0.6 or (len(words) < len(ww) and in_order_share(words, ww) >= 0.8):
            return True
    return False


def low_words(t: str) -> list:
    return [x.lower().strip(".,;:()[]\"'") for x in norm(t).split() if x.strip(".,;:()[]\"'")]


def near(text: str, others) -> str | None:
    """The unit among `others` that a text is a near copy of (difflib's ratio of their words at least 0.6, or the text standing, at least
    80 percent of it in order, inside the other), or None."""
    a = low_words(re.sub(r"^(?:- |# )", "", norm(text)))
    for o in others:
        b = low_words(re.sub(r"^(?:- |# )", "", o))
        if a and b and (difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() >= 0.6 or in_order_share(a, b) >= 0.8):
            return o
    return None


def citing_sentences(md: str, tool: set, entries: list) -> list:
    """[(section, sentence, ids)]: each sentence of a counted unit that credits a work of the study's library."""
    out = []
    for u in md_units(md):
        if not counted(u, tool):
            continue
        for s in sentences_of(u["text"]):
            found = works_cited_in(s, entries)[0]
            if found:
                out.append((u["section"], s, sorted(found)))
    return out


def checked_sentences(m: Manuscript) -> dict:
    """{sentence checksum: its check}: every sentence the writer's citation checks passed, the last check of each standing."""
    out = {}
    for e in m.events():
        if e["kind"] == "citations.checked":
            for s in e["data"].get("sentences") or []:
                out[s["sha256"]] = s
    return out


def writer_text(m: Manuscript, e: dict) -> str | None:
    """A writer's version as it rendered it, before your text was merged in (its `pure` copy), else as saved."""
    f = m.out / str(e["data"].get("pure") or "")
    if e["data"].get("pure") and f.is_file() and sha_file(f) == e["data"].get("pure_sha"):
        return f.read_text(errors="replace")
    return m.text_of(e)


def history_of(m: Manuscript, extra: list = ()) -> list:
    """[(whose, meta, text)] for every version the log knows, the writer's as rendered and yours as committed, then `extra`."""
    out = []
    for e in m.versions():
        whose = "writer" if e["kind"] in ("written", "skeleton") else "yours"
        text = writer_text(m, e) if whose == "writer" else m.text_of(e)
        if text is not None:
            out.append((whose, {**e["data"], "by": e["by"], "model": e["model"], "at": e["data"].get("at") or e["at"]}, text))
    return out + list(extra)


def provenance_of(out: Path, md: str, facts: dict, extra: list = (), entries: list | None = None) -> dict:
    """The origins of a draft: of each counted unit, from the whole history, and of each sentence that credits a work."""
    m = Manuscript(out)
    tool = tool_texts(facts)
    units = unit_origins(history_of(m, extra), md, facts, tool)
    if entries is None:
        try:
            entries = study_library_at(out)
        except Refused:
            entries = []
    entries = [e for e in entries if (e.get("retraction") or {}).get("status") != RETRACTED]
    checked = checked_sentences(m)
    cites = [{"section": sec, "sentence": s, "sha256": sha_text(s), "origin": FROM_A_WORK, "works": ids,
              "passages": (checked.get(sha_text(s)) or {}).get("relies_on")} for sec, s, ids in citing_sentences(md, tool, entries)]
    over = carried_over(out, m)
    for p in units:  # after the review, M4: a unit of yours carried over from the earlier paper keeps the origin it had there
        if p["origin"] in (YOURS, EDITED) and p["sha256"] in over:
            p["carried_over"] = True
            p["origin"] = over[p["sha256"]] or p["origin"]
    counts = {o: sum(1 for p in units if p["origin"] == o) for o in ORIGINS_OF_A_PARAGRAPH}
    stood = stands_said(m)
    for p in units:  # factory version 0.59.0: a drafted paragraph the scientist said stands, by its checksum
        if p["origin"] == DRAFTED_FROM_READINGS and p["sha256"] in stood:
            p["stands"] = stood[p["sha256"]]
    return {"paragraphs": units, "sentences": cites, "counts": counts, "checked": sum(1 for c in cites if c["passages"])}


def stands_said(m: Manuscript) -> dict:
    """{a paragraph's checksum: who said it stands}: the paragraphs drafted from the readings that the scientist said stand as drafted."""
    return {u: e["data"].get("told_by") for e in m.events() if e["kind"] == DRAFTED_STANDS for u in e["data"].get("units") or []}


def drafted_flags(prov: dict) -> list:
    """A flag for each of the two sections that holds paragraphs drafted from the readings which the authors have neither edited nor said
    stand: a draft for them to rewrite, flagged at every draft and every check until then (factory version 0.59.0)."""
    out = []
    for sec in YOUR_SECTIONS:
        left = [p for p in prov["paragraphs"] if p["section"] == sec and p["origin"] == DRAFTED_FROM_READINGS and not p.get("stands")]
        if left:
            out.append(f"the {sec} holds {len(left)} paragraph(s) drafted from the readings that the authors have not edited ("
                       + ", ".join("\"" + " ".join(p["text"].split()[:6]) + " ...\"" for p in left) + "): it is a draft for them to rewrite. The flag ends "
                       "once they have edited each in draft.md and committed it, or told the writer that the section stands (`sf.py manuscript stands "
                       f"--section {sec} --told-by \"<their name>\" --in-words \"<what they said>\"`)")
    return out


def manuscript_stands(study: Study, a) -> None:
    """The scientist's word that a section the writer drafted from the readings stands as drafted, recorded by the writer as they said it
    (standing: told the agent), with the paragraphs it covers by checksum. Each is then the scientist's in the merge (the review's M2): the writer changes it only on their word."""
    out, m, model = manuscript_of(study, a)
    sec = str(getattr(a, "section", "") or "")
    if sec not in YOUR_SECTIONS:
        raise Refused("--section is Introduction or Discussion: the two sections the writer drafts from the readings")
    told_by, in_words = told_words(a)
    if not told_by:
        raise Refused("that a drafted section stands is the scientist's word, told to the agent: give it with --told-by and --in-words")
    if not (out / "draft.md").is_file() or not (out / FACTS_FILE).is_file():
        raise Refused("there is no draft: write it first (`sf.py paper-draft --words`)")
    prov = provenance_of(out, (out / "draft.md").read_text(errors="replace"), yaml.safe_load((out / FACTS_FILE).read_text()) or {}, entries=study_library(study))
    left = [p for p in prov["paragraphs"] if p["section"] == sec and p["origin"] == DRAFTED_FROM_READINGS and not p.get("stands")]
    if not left:
        raise Refused(f"the {sec} of the draft as it stands holds no paragraph drafted from the readings that is neither edited nor said to stand. Nothing was recorded")
    m.append(a.by, model, DRAFTED_STANDS, {"section": sec, "units": [p["sha256"] for p in left], "draft_sha": sha_file(out / "draft.md"),
                                           "told_by": told_by, "said": in_words, "standing": TOLD})
    print(f"{len(left)} paragraph(s) of the {sec}, drafted from the readings, stand as drafted, as {told_by} told the agent (standing: {TOLD}). The next "
          "draft leaves the line that marks the section as a draft off it, and each paragraph is yours: the writer changes it only on your word.")


def study_library_at(out: Path) -> list:
    """The study's library for a draft's folder, read through the fact sheet's study and the folder beside the studies."""
    facts = yaml.safe_load((out / FACTS_FILE).read_text()) if (out / FACTS_FILE).is_file() else {}
    for sd in (out.parent.parent / "studies" / str(facts.get("study") or out.name), Path(str(facts.get("study_folder") or "/nonexistent"))):
        if (sd / LIBRARY_FILE).is_file():
            return Library.of_study(sd).entries()
    return []


def ai_use_from(prov: dict, writer: str | None, model: str | None, drew_figures: list | None = None, read: str = "") -> str:
    """The sentences of the Use of AI statement the manuscript log gives, from the whole history, as a journal would print them (after the
    referee's report): which parts the authors wrote or edited, as the versions they committed show (the counts by origin are in
    provenance.md); who checked the sentences that credit published work; how much of each cited work was read (`read`, in words); and a
    figure drawn by code the writer wrote."""
    c, n = prov["counts"], len(prov["paragraphs"])
    if not n:
        return ""
    named = lambda sec: "the title" if not sec else sec if sec.lower().startswith("the ") else f"the {sec}"  # noqa: E731
    wrote = list(dict.fromkeys(named(p["section"]) for p in prov["paragraphs"] if p["origin"] == YOURS))
    edited = [x for x in dict.fromkeys(named(p["section"]) for p in prov["paragraphs"] if p["origin"] == EDITED) if x not in wrote]
    if not wrote and not edited:
        s = "The authors have not yet written or edited any part of this draft."
    else:
        s = ("The authors " + " and ".join(x for x in (f"wrote {in_a_list(wrote)}" if wrote else "", f"edited parts of {in_a_list(edited)}" if edited else "") if x)
             + ", as the versions of the draft they committed show.")
    s += (" " + readings_sentence(prov, writer)) if readings_sentence(prov, writer) else ""
    k = len(prov["sentences"])
    if k and prov["checked"]:
        s += (f" Of the {k} sentences that credit published work, the writer agent checked {prov['checked']} against a passage of the work each "
              "relies on, and no person has checked them")
    elif k:  # factory version 0.57.0: written with the draft, before the check that follows it; the check writes this sentence again
        s += f" The {k} sentences that credit published work had not yet been checked against the passages they rely on when this version was written"
    if read:  # after the review, M2: a passage from an excerpt is not a work that was read
        s += ("; of" if k else " Of") + f" the works cited, the agents read {read}"  # `read` ends with how it was declared (read_in_words)
    s += "." if k or read else ""
    figs = list(drew_figures) if isinstance(drew_figures, list) else []
    free = [n for n, f in enumerate(figs, 1) if f.get("drawn_by") == FREE_CODE]
    if free:
        s += (f" {'Figure' if len(free) == 1 else 'Figures'} {', '.join(map(str, free))} {'was' if len(free) == 1 else 'were'} drawn by code the "
              "writer agent wrote, and the values shown were not checked.")
    return s


# ---- a paper started again (factory version 0.60.1) ------------------------------------------------------------------------------------
STARTED_AGAIN = "started.again"  # the scientist's word that the paper starts again: git's versions of draft.md before it are the earlier paper's


def draft_in_git(out: Path, rev: str = "HEAD") -> tuple:
    """(the repository's top, draft.md's path in it, the commits up to `rev` that hold a draft.md there, oldest first), found from the
    nearest folder that is there (the paper's folder may be gone); (None, None, []) outside git."""
    root = git_working_tree(out)
    if root is None:
        return None, None, []
    rel = (Path(out).resolve() / "draft.md").relative_to(root.resolve()).as_posix()
    got = git("-C", str(root), "log", "--reverse", "--format=%H", rev, "--", rel)
    commits = [c for c in (got.stdout.split() if got is not None and got.returncode == 0 else [])
               if (git("-C", str(root), "cat-file", "-e", f"{c}:{rel}") or subprocess.CompletedProcess([], 1)).returncode == 0]
    return root, rel, commits


def folder_last_state(root: Path, folder: str, rev: str = "HEAD") -> str | None:
    """The commit that holds the paper folder's last state up to `rev` (after the review, M1): the last commit that touched its manuscript
    log, or the one before it when that commit deleted it; None when git never held the log."""
    log = f"{folder}/{MANUSCRIPT_LOG}"
    got = git("-C", str(root), "rev-list", "-1", rev, "--", log)
    c = got.stdout.strip() if got is not None and got.returncode == 0 else ""
    if not c:
        return None
    if (git("-C", str(root), "cat-file", "-e", f"{c}:{log}") or subprocess.CompletedProcess([], 1)).returncode != 0:
        parent = git("-C", str(root), "rev-parse", f"{c}^")
        return parent.stdout.strip() if parent is not None and parent.returncode == 0 else None
    return c


def earlier_paper_gone(out: Path, m: Manuscript) -> None:
    """Refused, with what to do, when a paper is begun in a folder whose manuscript log knows no version and git holds versions of its
    draft.md from before, and the scientist has not said to start again: those versions would otherwise be read as theirs. Asked by
    `Manuscript.append` before the first line of a manuscript log (after the review, H2), and by `paper-draft` before it writes anything."""
    if m.versions() or m.last(STARTED_AGAIN):
        return
    root, rel, commits = draft_in_git(out)
    if commits:
        folder = Path(rel).parent.as_posix()
        state = folder_last_state(root, folder) or commits[-1]
        raise Refused(f"{out.name}'s paper was here before: git holds {len(commits)} version(s) of {rel}, and no manuscript log here records a "
                      "version of this paper or the scientist's word that it starts again. To go on with that paper, put the folder back as it "
                      f"last stood (`git checkout {state[:12]} -- {folder}`). To start a new paper, tell the agent; the writer records the "
                      "scientist's word first (`sf.py manuscript start-again --told-by <their name> --in-words \"<what they said>\"`), and the "
                      "versions before it are no longer read as theirs. Nothing is deleted from git's history either way. Nothing was written")


def manuscript_start_again(study: Study, a) -> None:
    """The scientist's word that the paper starts again, told to the agent and recorded in their words as the first event of the new
    manuscript log, with the commit the repository stood at: git's versions of draft.md up to that commit are the earlier paper's, kept in
    git's history, and are not read as the scientist's for the new paper. The earlier paper's folder is deleted in git first, by a person."""
    out, m, model = manuscript_of(study, a)
    told_by, in_words = told_words(a)
    if not told_by:
        raise Refused("starting the paper again is the scientist's word, told to the agent: give it with --told-by and --in-words")
    if m.events():
        raise Refused(f"the paper's folder {out} still holds its manuscript log, so the paper has not been taken away: the scientist deletes the "
                      "folder in git and commits that (theirs to do; git's history keeps every version); then their word is recorded. Nothing was written")
    if (out / "draft.md").is_file():  # after the review, H3: the next draft would be written over it
        raise Refused(f"{out / 'draft.md'} is there, and the new paper's first draft would be written over it: ask the scientist to move it out "
                      "of the folder. Once the new draft is written they paste what they want to keep into it and commit it, where git records it as "
                      "theirs. Nothing was written")
    root, rel, commits = draft_in_git(out)
    if not commits:
        raise Refused("git holds no earlier version of this paper's draft, so there is nothing to start again from: draft it (`sf.py paper-draft`). "
                      "Nothing was written")
    head = git("-C", str(root), "rev-parse", "HEAD")
    m.append(a.by, model, STARTED_AGAIN, {"told_by": told_by, "said": in_words, "standing": TOLD, "after_commit": head.stdout.strip(),
                                          "earlier_versions": len(commits)})
    print(f"the paper starts again, as {told_by} told the agent (standing: {TOLD}). The {len(commits)} earlier version(s) of {rel} stay in git's "
          "history and are not read as the scientist's for this paper; a paragraph of the earlier paper carried into this one keeps the origin "
          f"it had there. Next: `sf.py paper-draft --study {study.d} --by agent:writer --model <your model>`.")


def started_again_words(m: Manuscript, prov: dict) -> str:
    """For provenance.md and the notes for the authors: that the paper was started again, on whose word, and each unit carried over from
    the earlier paper with the origin it keeps (after the review, M4); "" for a paper not started again."""
    again = m.last(STARTED_AGAIN)
    if not again:
        return ""
    over = [p for p in prov.get("paragraphs") or [] if p.get("carried_over")]
    return ("## Started again\n\n" + f"This paper was started again on {utc_minute(again['at'])}, as {again['data'].get('told_by')} told the agent "
            f"(\"{again['data'].get('said')}\"). " + (f"{len(over)} part(s) of it stood in the earlier paper and keep the origin they had there, "
            "so the Use of AI statement counts them as such:\n\n" + "\n".join(f"- {' '.join(p['text'].split()[:10])}... ({p['section'] or 'the head'}: "
            f"{p['origin']})" for p in over) if over else "No part of it stood in the earlier paper.") + "\n\n")


def carried_over(out: Path, m: Manuscript) -> dict:
    """{a unit's checksum: its origin in the earlier paper, or None}: each unit that stood in a version of draft.md before the scientist's
    word that the paper starts again (after the review, M4). Its origin is the earlier paper's last provenance where git holds its
    manuscript log; {} for a paper not started again."""
    again = m.last(STARTED_AGAIN)
    if not again or not again["data"].get("after_commit"):
        return {}
    boundary = again["data"]["after_commit"]
    root, rel, commits = draft_in_git(out, boundary)
    if root is None:
        return {}
    got = {}
    for c in commits:
        shown = git("-C", str(root), "show", f"{c}:{rel}")
        for u in md_units(shown.stdout if shown is not None and shown.returncode == 0 else ""):
            got.setdefault(sha_text(norm(u["text"])), None)
    folder = Path(rel).parent.as_posix()
    state = folder_last_state(root, folder, boundary)

    def at_state(path: str) -> str:
        shown = git("-C", str(root), "show", f"{state}:{folder}/{path}") if state else None
        return shown.stdout if shown is not None and shown.returncode == 0 else ""
    first, last = {}, {}
    for line in at_state(MANUSCRIPT_LOG).splitlines():
        with contextlib.suppress(ValueError, KeyError, TypeError, AttributeError):
            e = json.loads(line)
            if e.get("kind") in ("written", "skeleton", "version.yours"):  # the version a unit first stood in: the writer's or theirs
                for u in md_units(at_state(e["data"]["saved"])):
                    origin = YOURS if e["kind"] == "version.yours" else DRAFTED_FROM_READINGS if u["section"] in YOUR_SECTIONS else DRAFTED
                    first.setdefault(sha_text(norm(u["text"])), origin)
            elif e.get("kind") == "provenance":  # the earlier paper's last word on each unit's origin
                last.update({p["sha256"]: p.get("origin") for p in e["data"]["paragraphs"]})
    return {k: last.get(k) or first.get(k) for k in got}


def sync_your_versions(study: Study, out: Path, m: Manuscript, by: str, model) -> list:
    """Your versions of draft.md, found in git: each commit whose draft is no version the log knows is recorded as yours, with git's
    author, committer, time and whether the commit is signed, and kept in versions/. Refused while draft.md holds an edit git does not,
    outside git once it was edited, and while draft.tex differs from what the tool last wrote there."""
    draft = out / "draft.md"
    if not draft.is_file():
        return []
    last = m.last("written", "skeleton")
    tex = out / "draft.tex"
    if last and last["data"].get("tex_sha") and tex.is_file() and sha_file(tex) != last["data"]["tex_sha"]:
        raise Refused(f"{tex} differs from the LaTeX the tool last wrote: the tool writes the .tex from draft.md, so an edit made there would "
                      "be lost. Make the change in draft.md and commit it, and put draft.tex back as the tool wrote it (git checkout)")
    known = {e["data"].get("draft_sha") for e in m.versions()}
    top = git("-C", str(out), "rev-parse", "--show-toplevel")
    if top is None or top.returncode != 0:
        if sha_file(draft) not in known and known:
            raise Refused(f"{draft} was changed outside the tool, and it is in no git repository: your edits are taken from git, with their "
                          "author and time. Keep the draft in a repository and commit them")
        return []
    root = Path(top.stdout.strip())
    rel = draft.resolve().relative_to(root.resolve()).as_posix()
    again = m.last(STARTED_AGAIN)  # factory version 0.60.1: a paper started again reads only the commits after the scientist's word
    since = [f"{again['data']['after_commit']}..HEAD"] if again and again["data"].get("after_commit") else []
    got = git("-C", str(root), "log", "--reverse", "--format=%H%x09%an%x09%aI%x09%cn%x09%G?", *since, "--", rel)
    if since and (got is None or got.returncode != 0):  # after the review, L2: a shallow clone, or a history rewritten
        shallow = git("-C", str(root), "rev-parse", "--is-shallow-repository")
        raise Refused(f"the paper was started again after commit {since[0][:12]}, which this repository does not hold, so the tool cannot tell your "
                      "versions from the earlier paper's. " + ("This is a shallow clone: fetch the whole history (`git fetch --unshallow`) and run this "
                      "again." if shallow is not None and shallow.stdout.strip() == "true" else "The history was rewritten (a squash or a rebase): "
                      "fetch the history that holds it from where it was pushed, or start the paper again here (move the folder aside, delete it "
                      "in git, and record your word again).") + " Nothing was recorded")
    found = []
    for line in (got.stdout.splitlines() if got is not None and got.returncode == 0 else []):
        commit, author, at, committer, signed = (line.split("\t") + ["", "", "", ""])[:5]
        shown = git("-C", str(root), "show", f"{commit}:{rel}")
        if shown is None or shown.returncode != 0:
            continue
        sha = sha_text(shown.stdout)
        if sha in known:
            continue
        known.add(sha)
        n = len(m.versions()) + 1
        saved = m.keep(shown.stdout, n, "yours")
        found.append(m.append(by, model, "version.yours", {"draft_sha": sha, "commit": commit, "author": author, "committer": committer,
                                                           "signed": signed not in ("N", ""), "at": at, "saved": saved}))
    if sha_file(draft) not in known:
        raise Refused(f"{draft} holds edits git does not hold yet: commit them (git gives each its author and time), then run this again")
    return found


RELEASE_WORDS = 8  # --rewrite-yours names a unit of yours by at least this many of its first words, and must name exactly one


def released_units(yours: list, rewrite: list) -> tuple:
    """(the units of yours that --rewrite-yours names, problems): each given by at least eight of its first words, matching one unit only."""
    got, p = [], []
    for r in rewrite or ():
        r = norm(r)
        if len(r.split()) < RELEASE_WORDS:
            p.append(f"--rewrite-yours \"{r}\" names a unit of yours by fewer than {RELEASE_WORDS} words: give at least {RELEASE_WORDS} of its first words")
            continue
        hit = [u for u in yours if re.sub(r"^(?:- |# )", "", norm(u["text"])).startswith(re.sub(r"^(?:- |# )", "", r))]
        # after the recheck of 0.57.0 (N1): a paragraph you made of a writer's one begins as the writer's did, which counts among the units
        # you deleted; the words name the paragraph that stands in your version, not also the one it replaced
        hit = [u for u in hit if not u.get("deleted")] if len(hit) > 1 and sum(1 for u in hit if not u.get("deleted")) == 1 else hit
        if len(hit) != 1:
            p.append(f"--rewrite-yours \"{r[:60]}\" matches {len(hit)} units of yours, and must match exactly one")
            continue
        got.append(hit[0])
    return got, p


def merge_into(latest: str, before: str, new: str, mine: set, release: list, deleted: set = frozenset(), earlier: set = frozenset()) -> tuple:
    """The writer's new draft merged into the latest version, unit by unit: what changed between its last rendering (`before`) and this one
    (`new`) is applied where those units of the writer's still stand in the latest version; every unit of yours (`mine`) stays where it is,
    word for word, and a unit of the writer's you deleted is not put back. A unit of yours that `release` names gives way: the writer's
    unit it was made from takes its place again, and the merge goes on from there. (the merged Markdown, the writer's changes not applied
    because the unit they would change is yours or gone)."""
    lat, bef, nw = md_units(latest), md_units(before), md_units(new)
    bef_keys = [norm(u["text"]) for u in bef]
    # where each unit you deleted stood, from the version it was deleted from (0.58.0, the review's M1), else where the writer sets it
    sec_of = dict(deleted) if isinstance(deleted, dict) else {}
    for u in bef + nw:
        sec_of.setdefault(norm(u["text"]), u["section"])
    restored, gave_way = set(), []  # the writer's units a release puts back in place of yours, no longer weighed as deleted (0.58.0, T20)
    # factory version 0.59.0 (the trial's fault A): where each released unit stood, between which of the latest version's units it is not
    # releasing, so that the flag names what of the writer's landed there once the merge is done, not the unit first put back
    orig = [norm(u["text"]) for u in lat]
    freed_keys = {norm(r["text"]) for r in release}
    stood = {}
    for i, k in enumerate(orig):
        if k in freed_keys:
            stood[k] = (next((orig[j] for j in range(i - 1, -1, -1) if orig[j] not in freed_keys), None),
                        next((orig[j] for j in range(i + 1, len(orig)) if orig[j] not in freed_keys), None))
    for r in release:
        at = next((i for i, u in enumerate(lat) if norm(u["text"]) == norm(r["text"])), None)
        if at is None:
            continue
        present = {norm(u["text"]) for u in lat}
        rk, sec, kind = norm(r["text"]), lat[at]["section"], lat[at]["kind"]
        # the review's H1: only a writer's unit of the same section that stood in the same place, or that your unit is a near copy of, is
        # put back; otherwise your unit simply gives way, and nothing you deleted elsewhere comes back
        here = [u for u in bef if norm(u["text"]) not in present and u["kind"] == kind and u["section"] == sec]
        above = next((bef_keys.index(norm(lat[j]["text"])) for j in range(at - 1, -1, -1) if norm(lat[j]["text"]) in bef_keys), -1)
        same = bef[above + 1] if above + 1 < len(bef) and bef[above + 1] in here else None
        likes = [u for u in here if near(rk, [norm(u["text"])])]
        best = same or max(likes, key=lambda u: difflib.SequenceMatcher(None, norm(u["text"]).split(), rk.split()).ratio(), default=None)
        if best is not None:
            lat[at] = dict(best)
            restored.add(norm(best["text"]))
            # factory version 0.59.0: the writer's units that follow it in its draft, in the same section, and that stand nowhere in yours and were
            # not deleted by you, come back with it (a section of yours of two paragraphs, released on your word, gives way to the writer's three)
            run = []
            for u in bef[bef.index(best) + 1:]:
                k = norm(u["text"])
                if u["section"] != sec or k in present or k in deleted or k in mine or u["kind"] == "heading":
                    break
                run.append(dict(u))
                restored.add(k)
            lat[at + 1:at + 1] = run
            gave_way.append((sec, rk, norm(best["text"]) if best is not same else None))
        else:
            del lat[at]
            gave_way.append((sec, rk, None))
        # the review's H2: every earlier version of it you deleted in that section is answered too, not the last alone
        restored |= {k for k in deleted if sec_of.get(k) == sec and (near(k, [rk]) or (best is not None and near(k, [norm(best["text"])])))}
    used = set()

    def where(key):
        for i, u in enumerate(lat):
            if i not in used and norm(u["text"]) == key and key not in mine:
                return i
        return None
    pos = {}
    for i, k in enumerate(bef_keys):
        j = where(k)
        if j is not None:
            used.add(j)
            pos[i] = j
    put, drop, skipped, groups, moved = {}, set(), [], {}, []
    sm = difflib.SequenceMatcher(None, bef_keys, [norm(u["text"]) for u in nw], autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        here = [pos[i] for i in range(i1, i2) if i in pos]
        if tag in ("replace", "delete"):
            if not here and tag == "replace":
                skipped += [f"{bef[i]['section'] or 'the head'}: the writer's change to \"{norm(bef[i]['text'])[:60]}\" was not applied: that unit "
                            "is yours or gone" for i in range(i1, i2)]
                continue
            drop.update(here)
            if tag == "replace":
                put.setdefault(("at", here[0]), []).extend(nw[j1:j2])
                groups.setdefault(here[0], set()).update(here)
            continue
        anchor = pos.get(i1 - 1)
        if anchor is not None:
            put.setdefault(("after", anchor), []).extend(nw[j1:j2])
        elif i1 in pos:
            put.setdefault(("before", pos[i1]), []).extend(nw[j1:j2])
        else:
            put.setdefault(("after", len(lat) - 1), []).extend(nw[j1:j2])
    gone = set(deleted) - {norm(r["text"]) for r in release} - restored

    def kept(units):  # a unit you deleted is not put back, moved or reworded, nor merged into another in its section (0.54.0, R1 and 2)
        out = []
        for u in units:
            k, sec = norm(u["text"]), u["section"]
            prose = k not in earlier and u["kind"] != "heading"
            # factory version 0.58.0 (T20): the unit itself, or a near copy, is refused anywhere; a sentence of it inside another paragraph only
            # in its own section. Elsewhere the writer's paragraph is applied and named (a revision's Methods paragraph was withheld for a
            # sentence of a paragraph deleted from Open Research, and every change of its group with it)
            here = {g for g in gone if sec_of.get(g, sec) == sec}
            hit = k if k in gone else ((near(k, gone) or deleted_inside(k, here)) if prose else None)
            if hit:
                skipped.append(f"{sec or 'the head'}: the writer's \"{k[:50]}\" was not applied: it would put back what you deleted"
                               + ("" if sec_of.get(hit, sec) == sec else f" from {sec_of.get(hit) or 'the head'}") + f", \"{hit[:60]}\"")
                continue
            hit = deleted_inside(k, gone - here) if prose else None
            if hit:
                moved.append(f"{sec or 'the head'}: the writer's \"{k[:50]}\" holds words you deleted from {sec_of.get(hit) or 'the head'}, \"{hit[:60]}\"; "
                             "it is applied here: delete it again if it should not stand")
            out.append(u)
        return out
    undo = set()  # a replacement refused in part is refused whole: the units it would have replaced stay (the second recheck's 1)
    for i, g in groups.items():
        whole = list(put[("at", i)])
        ok = kept(whole)
        if len(ok) < len(whole):
            undo |= g
            skipped += [f"{u['section'] or 'the head'}: the writer's \"{norm(u['text'])[:50]}\" was not applied: it came with a unit that would put "
                        "back what you deleted, and a replacement is applied whole or not at all" for u in ok]
            put[("at", i)] = []
    drop -= undo
    skipped = list(dict.fromkeys(skipped))
    merged = []
    for i, u in enumerate(lat):
        merged += kept(put.get(("before", i), []))
        merged += kept(put.get(("at", i), []))
        if i not in drop:
            merged.append(u)
        merged += kept(put.get(("after", i), []))
    skipped = list(dict.fromkeys(skipped))
    if not lat:
        merged = nw
    said, by_section = [], {}
    keys = [norm(u["text"]) for u in merged]
    for sec, rk, made_from in gave_way:  # what of the writer's stands, in the merged draft, where your released unit stood
        before_it, after_it = stood.get(rk, (None, None))
        lo = keys.index(before_it) + 1 if before_it in keys else next((i for i, u in enumerate(merged) if u["section"] == sec), len(merged))
        hi = keys.index(after_it, lo) if after_it in keys[lo:] else len(merged)
        landed = [u for u in merged[lo:hi] if u["section"] == sec and norm(u["text"]) not in orig and norm(u["text"]) not in mine and u["kind"] != "heading"]
        prose = [u for u in landed if not norm(u["text"]).startswith(("*[", "*For you", "[To be written"))] or landed
        mine_now, theirs, made = by_section.setdefault(sec, ([], [], set()))
        mine_now.append(rk)
        theirs.extend(norm(u["text"]) for u in prose if norm(u["text"]) not in theirs)
        made |= {made_from} if made_from else set()
    for sec, (rks, theirs, made) in by_section.items():  # one line for each section (the review's L4)
        yours_said = f"your \"{rks[0][:50]}\"" if len(rks) == 1 else f"your {len(rks)} paragraphs (" + ", ".join(f"\"{k[:30]}\"" for k in rks) + ")"
        said.append(f"{sec or 'the head'}: on your word, {yours_said} gave way to the writer's \"{theirs[0][:50]}\""
                    + (", which it was made from" if len(rks) == 1 and theirs[0] in made else "")
                    + (f", and {len(theirs) - 1} more of the writer's paragraphs with it" if len(theirs) > 1 else "")
                    if theirs else f"{sec or 'the head'}: on your word, {yours_said} gave way; no paragraph of the writer's was put in its place")
    return units_md(merged), skipped, list(dict.fromkeys(said + moved)), sorted(restored)


def deleted_inside(text: str, gone) -> str | None:
    """The unit you deleted that a writer's unit would put back: one it is a near copy of, one that stands inside it, or one with a
    sentence of five words or more standing, at least 80 percent of its words in order, inside it (merged into another paragraph)."""
    hit = near(text, gone)
    if hit:
        return hit
    words = low_words(text)
    for g in gone:
        for x in sentences_of(g):
            xw = low_words(x)
            if len(xw) >= 5 and in_order_share(xw, words) >= 0.8:
                return g
    return None


def deleted_in(m, history: list) -> dict:
    """The writer's units you deleted, each with the section it stood in: in the version before one of yours, rendered by the writer, and
    gone from yours (and not put back by you later)."""
    docs = [(e["kind"], m.text_of(e)) for e in m.versions()]
    writer = {norm(u["text"]) for whose, _, t in history if whose == "writer" for u in md_units(t)}
    out = {}  # each with the section it stood in when it was deleted (0.58.0, the review's M1)
    for i, (kind, text) in enumerate(docs):
        if kind != "version.yours" or text is None or i == 0 or docs[i - 1][1] is None:
            continue
        here = {norm(u["text"]) for u in md_units(text)}
        for k in here:
            out.pop(k, None)
        for u in md_units(docs[i - 1][1]):
            k = norm(u["text"])
            if u["kind"] != "heading" and k not in here and k in writer:
                out[k] = u["section"]
    return {k: s for k, s in out.items() if k in writer}


def mine_in(versions: list) -> set:
    """The units of yours: in a version of yours and in no rendering of the writer's."""
    writer = {norm(u["text"]) for whose, _, t in versions if whose == "writer" for u in md_units(t)}
    return {norm(u["text"]) for whose, _, t in versions if whose == "yours" for u in md_units(t)} - writer


def kept_in_place(latest: str, merged: str, mine: set, released: list) -> list:
    """Each unit of yours in the latest version stands in the merged one, in the same section and the same order among yours."""
    gone = {norm(r["text"]) for r in released}
    want = [(u["section"], norm(u["text"])) for u in md_units(latest) if norm(u["text"]) in mine and norm(u["text"]) not in gone]
    have = [(u["section"], norm(u["text"])) for u in md_units(merged) if norm(u["text"]) in mine]
    return [] if want == [h for h in have if h in want] else [f"a unit of yours would move or change: \"{t[:60]}\" ({s})" for s, t in want if (s, t) not in have]


# ---- check the citations ----------------------------------------------------------------------------------------------------------
def manuscript_check_citations(study: Study, a) -> None:
    """Every sentence of the draft that credits a work, checked against the passages it relies on and against what the work concludes, as
    the scientist confirmed it: with --list, the sentences to check are written; with --file, the writer's answers are held to the library.
    Refused: a passage that is not the work's, does not hold or is unverified; a number in the sentence that none of the named passages
    gives (so this study's own result is never credited to a work); a sentence that shares neither a word nor a number with its passages;
    one whose direction reverses what the work concludes; and every `supports: no`. Flagged: a sentence that sets two works against each
    other, or together, in a way what they conclude does not support."""
    out, m, model = manuscript_of(study, a)
    draft = out / "draft.md"
    if not draft.is_file() or not (out / FACTS_FILE).is_file():
        raise Refused("there is no draft to check: write it first (`sf.py paper-draft --words`)")
    facts = yaml.safe_load((out / FACTS_FILE).read_text()) or {}
    entries = [e for e in study_library(study) if (e.get("retraction") or {}).get("status") != RETRACTED]
    md = draft.read_text(errors="replace")
    found = citing_sentences(md, tool_texts(facts), entries)
    by_id = {e["id"]: e for e in entries}
    concl, confirmed = confirmed_conclusions(m), confirmed_passages(m)
    if getattr(a, "list", False) or not getattr(a, "file", None):
        rows = [{"sentence": s, "sha256": sha_text(s), "section": sec, "works": ids,
                 "what_each_concludes": {i: [c["says"] for c in concl.get(i) or []] for i in ids},
                 "passages_available": {i: [x.get("at") for x in by_id[i].get("passages") or []] for i in ids},
                 "relies_on": {i: [] for i in ids}, "supports": "", "why": ""} for sec, s, ids in found]
        (out / CITATIONS_FILE).write_text("# Each sentence of the draft that credits a work. For each work it cites, name the places of the passages it\n"
                                          "# relies on (relies_on: <id>: [<place>, ...]), say whether they support it (supports: yes or no) and why, in a\n"
                                          "# few words. Then run `sf.py manuscript check-citations --file` with this file.\n"
                                          + yaml.safe_dump({"sentences": rows}, sort_keys=False, allow_unicode=True, width=120))
        print(f"{len(rows)} sentence(s) credit a work: {out / CITATIONS_FILE} lists them, with the passages each work holds and what it concludes. "
              "Read each passage, fill in what each sentence relies on, and check them with --file.")
        return
    try:
        given = yaml.safe_load(Path(a.file).read_text()) or {}
    except (OSError, yaml.YAMLError) as e:
        raise Refused(f"the citation checks {a.file} cannot be read as YAML ({' '.join(str(e).split())[:100]})")
    answers = {str(r.get("sha256")): r for r in given.get("sentences") or [] if isinstance(r, dict)}
    p, done, flags = [], [], []
    for sec, s, ids in found:
        r = answers.get(sha_text(s))
        if not r:
            p.append(f"\"{s[:70]}\" ({sec}) is not checked: every sentence that credits a work is checked against its passages")
            continue
        relies = r.get("relies_on") if isinstance(r.get("relies_on"), dict) else {}
        texts = []
        for i in ids:
            places = relies.get(i) if isinstance(relies.get(i), list) else [relies.get(i)] if relies.get(i) else []
            here = [x for x in by_id[i].get("passages") or [] if x.get("at") in places]  # every passage at each place named
            if not here:
                p.append(f"\"{s[:60]}\" cites {i} and names no passage of it (" + (", ".join(x["at"] for x in by_id[i].get("passages") or [])
                                                                                 or "it holds none: add one with `sf.py library passage`") + ")")
                continue
            p += [f"\"{s[:60]}\": {q}" for q in passage_problems({**by_id[i], "passages": here})]
            p += [f"\"{s[:60]}\": {why}" for why in (passage_standing(by_id[i], x, confirmed) for x in here) if why]
            texts += [x.get("text") or "" for x in here]
        if not texts:
            continue
        if str(r.get("supports")).lower() not in ("yes", "no") or len(str(r.get("why") or "").split()) < 3:
            p.append(f"\"{s[:60]}\": say whether the passages support it (supports: yes or no) and why, in a few words")
            continue
        if str(r["supports"]).lower() == "no":
            p.append(f"\"{s[:60]}\" credits its work with what the passages do not say ({norm(r['why'])}): rewrite the sentence")
            continue
        body = strip_citations(s, entries)
        numbers = [t.group(0) for t in NUMBER_IN_TEXT.finditer(FIGURE_REF.sub(" ", body))]  # "Figure 2" is no number of the work's
        loose = [t for t in numbers if not any(number_in_passage(t, x) or bracketed_in_passage(None, t, x) for x in texts)]  # 0.03 is in 0.27(3)
        if loose:
            p.append(f"\"{s[:60]}\" gives {', '.join(loose)} beside a work whose passages do not give it: a number a sentence credits to a work "
                     "is in a passage of that work (say this study's own numbers in a sentence of their own)")
        shared = {w for w in plain_tokens(body) if len(w) >= 5 and w not in STOP_WORDS} & {w for x in texts for w in plain_tokens(x)}
        if not shared and not numbers:
            p.append(f"\"{s[:60]}\" and the passages it names share no word or number: are they the passages the sentence relies on?")
        for i in ids:  # factory version 0.59.0 (the trial's fault D): a flag the writer answers, never a refusal; a word test cannot read a
            # conditional, a conjecture or a sentence about a dispute, and refused three right sentences of one draft
            why = direction_problem(body, i, concl.get(i) or [], numbers)
            if why:
                flags.append(f"\"{s[:60]}\" may read as turning around what the work concludes ({why}): where the sentence keeps the work's direction "
                             f"(a conditional, a conjecture, a sentence about a dispute), your words for it stand as the answer (\"{norm(r['why'])[:80]}\"); "
                             "where it does not, rewrite it")
        flags += framing_flags(body, ids, concl)
        done.append({"sha256": sha_text(s), "works": ids, "relies_on": {i: relies.get(i) for i in ids}, "supports": "yes", "why": norm(r["why"])})
    if p:
        raise Refused("the citations do not all hold to their passages: " + "; ".join(p) + ". Nothing was recorded")
    if "copied" not in answered_flags(m):  # a copied run, unit by unit so that a quotation of two sentences is read as one (the recheck's L1)
        flags += [q for u in md_units(md) if counted(u, tool_texts(facts)) for q in copied_problems(u["section"] or "the head", u["text"], entries)]
    m.append(a.by, model, "citations.checked", {"draft_sha": sha_file(draft), "sentences": done, "flags": flags})
    renewed, yours_flag = renew_ai_statement(study, out, m, a.by, model)
    if renewed and (out / "draft.pdf").is_file():  # a PDF that was compiled says what its .tex says
        compile_draft(out)
    print(f"{len(done)} sentence(s) that credit a work checked against the passages each relies on and what each work concludes, by the writer, "
          "and recorded in the manuscript log." + (" The Use of AI statement now says how many were checked." if renewed else "")
          + "".join(f"\nflag: {f}" for f in flags + ([yours_flag] if yours_flag else [])))


def readings_sentence(prov: dict, writer: str | None) -> str:
    """The sentence of the Use of AI statement on the sections drafted from the readings (factory version 0.59.0): which, and how many of their
    paragraphs stand as drafted; '' where the draft holds none."""
    named = lambda sec: "the title" if not sec else sec if sec.lower().startswith("the ") else f"the {sec}"  # noqa: E731
    from_readings = [p for p in prov["paragraphs"] if p["origin"] == DRAFTED_FROM_READINGS]
    if not from_readings:
        return ""
    secs = list(dict.fromkeys(named(p["section"]) for p in from_readings))
    k, j = len(from_readings), sum(1 for p in from_readings if p.get("stands"))
    return (f"The {writer or 'writer'} agent drafted {in_a_list(secs)} from its reading notes on the cited works; {k} paragraph{'s' if k != 1 else ''} of "
            f"{'them' if len(secs) > 1 else 'it'} stand{'s' if k == 1 else ''} as drafted, "
            + (f"{'all' if j == k else j} on the authors' word that {'they stand' if k != 1 else 'it stands'}." if j else "which the authors have neither edited nor "
               "said to stand."))


def yours_statement_flag(prov: dict, writer: str | None = None) -> str:
    """The flag for a Use of AI paragraph that is yours: it stands, and the tool says what its own statement would now count, at the
    citation check and at each draft (after the recheck of 0.57.0, N1); and, where the draft holds paragraphs the writer drafted from its
    reading notes, the sentence the tool's statement would add (factory version 0.59.0, the review's H1)."""
    said = readings_sentence(prov, writer)
    return (f"the Use of AI paragraph is yours, so it stands as you wrote it; the tool's own statement would now count {prov['checked']} of the "
            f"{len(prov['sentences'])} sentences that credit published work as checked by the writer agent against their passages, with no person "
            "having checked them: say so there if you want the paragraph to carry the count"
            + (f". The draft also holds paragraphs the writer drafted from its reading notes, which a paragraph of yours written before them does "
               f"not say: the tool's own statement would add \"{said}\"" if said else ""))


def use_of_ai_block(md: str) -> str | None:
    """The paragraph under Use of AI in a draft's Markdown (the first, where there are several); None when there is none."""
    return next((u["text"] for u in md_units(md) if u["section"] == "Use of AI" and u["kind"] == "block"), None)


def renew_ai_statement(study: Study, out: Path, m: Manuscript, by: str, model) -> tuple:
    """(renewed?, a flag or None). Factory version 0.57.0: after the citation check, the Use of AI statement of the draft the writer last
    wrote is written again with the check counted (it was written with the draft, before the check, and said none was checked). Only the
    tool's own section changes, in the draft and its pure copy alike, and only while the paragraph there is the tool's own text, that is,
    the paragraph of the writer's own rendering (after the review, H2): a paragraph you wrote or changed stands word for word, and the tool
    says, as a flag, what its own statement would now count, for you to take or not. The new version is recorded as the writer's, with the
    reason. Nothing is done when the draft is not the writer's last version (an edit of yours since: the next draft counts the check)."""
    last = m.last("written")
    draft = out / "draft.md"
    if not last or m.versions()[-1]["seq"] != last["seq"] or sha_file(draft) != last["data"].get("draft_sha"):
        return False, None
    facts = yaml.safe_load((out / FACTS_FILE).read_text()) or {}
    md = draft.read_text(errors="replace")
    prov = provenance_of(out, md, facts, entries=study_library(study))
    writer = str(last["by"])[6:] if str(last["by"]).startswith("agent:") else None
    old_line = use_of_ai_block(md)
    new_line = " ".join(statement_lines(facts, writer, ai_use_from(prov, writer, last.get("model"), facts.get("figures") if facts.get("figure_plan") else None,
                                                                  read_in_words(facts.get("literature"))))[0])
    if not old_line or norm(old_line) == norm(new_line):
        return False, None
    pure = writer_text(m, last) or md
    tools_own = use_of_ai_block(pure)
    if tools_own is None or norm(old_line) != norm(tools_own):  # the paragraph is yours: it stands, and the count is yours to take
        return False, yours_statement_flag(prov, writer)
    md, pure = md.replace(old_line, new_line, 1), pure.replace(old_line, new_line, 1)
    draft.write_text(md)
    (out / "draft.tex").write_text(render_tex(md_to_blocks(md, facts), facts))
    n = len(m.versions()) + 1
    saved, pure_saved = m.keep(md, n, "writer"), m.keep(pure, n, "writer-pure")
    m.append(by, model, "written", {**last["data"], "draft_sha": sha_file(draft), "saved": saved, "pure": pure_saved, "pure_sha": sha_file(out / pure_saved),
                                    "tex_sha": sha_file(out / "draft.tex"), "renewed": "the Use of AI statement, after the citation check"})
    return True, None


# ---- revise with you ----------------------------------------------------------------------------------------------------------------
def manuscript_revise(study: Study, a) -> None:
    """Your edits, and the rounds with co-authors: each committed version of draft.md found in git and recorded with its author and time,
    then the origin of every paragraph worked out from the differences, written to provenance.md and recorded, with the AI-use statement
    the log gives. It changes nothing in the draft."""
    out, m, model = manuscript_of(study, a)
    if not (out / FACTS_FILE).is_file() or not m.versions():
        raise Refused("there is no draft to revise: write it first (`sf.py paper-draft`)")
    found = sync_your_versions(study, out, m, a.by, model)
    facts = yaml.safe_load((out / FACTS_FILE).read_text()) or {}
    md = (out / "draft.md").read_text(errors="replace")
    prov = provenance_of(out, md, facts, entries=study_library(study))
    writer = next((e for e in reversed(m.versions()) if e["kind"] == "written"), None)
    statement = ai_use_from(prov, (writer or {}).get("by", "")[6:] or None, (writer or {}).get("model"), None, read_in_words(facts.get("literature")))
    rows = [f"| {' '.join(p['text'].split()[:10])}... | {p['section']} | {p['origin']}{' (carried over from the earlier paper)' if p.get('carried_over') else ''} | "
            + (p.get("author") or p.get("by") or "") + f" | {utc_minute(p.get('at'))} | " + ", ".join(p.get("facts") or []) + " |" for p in prov["paragraphs"]]
    rows += [f"| {' '.join(c['sentence'].split()[:10])}... | {c['section']} | {FROM_A_WORK} | {', '.join(c['works'])} | | "
             + (", ".join(f"{k} {v}" for k, v in (c["passages"] or {}).items()) or "passage not yet checked") + " |" for c in prov["sentences"]]
    (out / PROVENANCE_FILE).write_text("# Where each paragraph of the draft came from\n\nWorked out by `sf.py manuscript revise` from the differences "
                                       "between versions of draft.md (the writer's, kept by the tool; yours, from git). Nobody tags anything by hand.\n\n"
                                       "| Opens with | Section | Origin | Who | When | Facts or passages |\n|---|---|---|---|---|---|\n"
                                       + "\n".join(rows) + "\n\n## Counts by origin\n\n" + f"Of {len(prov['paragraphs'])} parts of the prose (the title, "
                                       "paragraphs, key points, list items and captions, outside the sections the tool writes from the record): "
                                       + ", ".join(f"{v} {k}" for k, v in prov["counts"].items()) + f". {len(prov['sentences'])} sentence(s) credit a "
                                       f"work, {prov['checked']} checked against their passages by the writer.\n\n" + started_again_words(m, prov)
                                       + f"## The AI-use statement these give\n\n{statement}\n")
    m.append(a.by, model, "provenance", {"draft_sha": sha_file(out / "draft.md"), "counts": prov["counts"], "cites": len(prov["sentences"]),
                                         "checked": prov["checked"], "paragraphs": [{k: p.get(k) for k in ("sha256", "section", "origin", "author", "by", "at", "facts")}
                                                                                     for p in prov["paragraphs"]]})
    yours = [p for p in prov["paragraphs"] if p["origin"] in (YOURS, EDITED)]
    print(f"{len(found)} version(s) of yours found in git and recorded. Of {len(prov['paragraphs'])} paragraphs: "
          + ", ".join(f"{v} {k}" for k, v in prov["counts"].items()) + f"; {len(prov['sentences'])} sentence(s) credit a work, {prov['checked']} "
          f"checked against their passages. {len(yours)} paragraph(s) are yours, and the writer changes none of them without asking you. "
          f"The origins are in {out / PROVENANCE_FILE}; the AI-use statement is written from them at the next draft.")


# ---- answer the referee (factory version 0.58.0) -------------------------------------------------------------------------------------
def response_file(report: str) -> str:
    """The response beside the draft to a referee's report: response-to-referee.md for referee-report.md, response-to-referee-N.md for the
    Nth report."""
    n = re.fullmatch(r"referee-report-(\d+)\.md", report)
    return f"response-to-referee-{n.group(1)}.md" if n else "response-to-referee.md"


def manuscript_respond(study: Study, a) -> None:
    """The writer's response to a referee's report, written beside the draft (the skill answer-the-referee), recorded in the manuscript log
    with the report it answers and the checksums of the response and of the draft as it stands. The tool judges nothing in it."""
    out, m, model = manuscript_of(study, a)
    reports = [e for e in m.events() if e["kind"] == "refereed"]
    if not reports:
        raise Refused("the manuscript log records no referee's report to respond to (`sf.py referee` records one)")
    named = getattr(a, "report", None)
    report = next((e for e in reversed(reports) if e["data"].get("report") == named), None) if named else reports[-1]
    if report is None:
        raise Refused(f"the manuscript log records no referee's report {named}: it records " + ", ".join(e["data"].get("report") for e in reports))
    name = response_file(report["data"]["report"])
    if not (out / name).is_file():
        raise Refused(f"there is no response at {out / name}: write it there (the skill answer-the-referee), then record it")
    m.append(a.by, model, "responded", {"report": report["data"]["report"], "report_sha": report["data"].get("report_sha"), "response": name,
                                        "response_sha": sha_file(out / name), "draft_sha": sha_file(out / "draft.md") if (out / "draft.md").is_file() else None})
    print(f"the response to {report['data']['report']} is recorded: {out / name}, by its checksum, beside the draft as it stands. The tool "
          "judges none of it: the scientist reads it, and the revised draft, before sending either.")


def manuscript_check_log(study: Study, a) -> None:
    out = paper_out(study, getattr(a, "out", None))
    ev = Manuscript(out).events()
    if not ev:
        raise Refused(f"there is no manuscript log in {out}")
    kinds = {}
    for e in ev:
        kinds[e["kind"]] = kinds.get(e["kind"], 0) + 1
    print(f"the manuscript log {out / MANUSCRIPT_LOG} checks out: {len(ev)} event(s), chained by hash (" + ", ".join(f"{v} {k}" for k, v in kinds.items()) + ").")


def cmd_manuscript(study: Study, a) -> None:
    {"place": manuscript_place, "figures": manuscript_figures, "draw": manuscript_draw, "check-citations": manuscript_check_citations,
     "revise": manuscript_revise, "respond": manuscript_respond, "check-log": manuscript_check_log, "stands": manuscript_stands,
     "readings": lambda s, x: manuscript_readings(s, x), "start-again": manuscript_start_again}[a.what](study, a)  # readings: tools/parts/sf/routine.py, which is read after this file


def build_manuscript_parser(p, by_help: str, settings_set: tuple) -> None:
    """`sf.py manuscript place|figures|draw|check-citations|revise|respond|readings|stands|start-again|check-log`, under the parser sf.py made for `manuscript`."""
    msub = p.add_subparsers(dest="what", required=True, metavar="<place|figures|draw|check-citations|revise|respond|readings|stands|start-again|check-log>")

    def common_args(q, acts=True):
        q.add_argument("--study", required=True, help="the study directory")
        q.add_argument("--out", default=None, help="the paper draft's folder (default: paper-drafts/<STUDY>/ beside the studies)")
        q.add_argument("--factory", default=str(FACTORY), help="the factory (default: factory/, this factory's own)")
        if acts:
            q.add_argument("--by", required=True, help=by_help)
            q.add_argument("--model", default=None, help="the model that acts, when an agent does")
        q.add_argument(*settings_set[0], **settings_set[1])
        q.set_defaults(fn=cmd_manuscript)

    def told(q, what):
        q.add_argument("--told-by", dest="told_by", default=None, help=f"the scientist's name in words, as they gave it: their {what}")
        q.add_argument("--in-words", dest="in_words", default=None, help="what the scientist said, in their own words")
    q = msub.add_parser("place", allow_abbrev=False, description="place the literature: a role proposed for every work of the study's library, "
                                                                 "then confirmed in one pass as the scientist told the agent")
    common_args(q)
    q.add_argument("--file", default=None, help="the roles proposed (YAML: works: {<id>: {role, why}})")
    q.add_argument("--confirm", action="store_true", help="every role proposed, confirmed in one pass: the scientist's word, with --told-by and --in-words")
    told(q, "confirmation")
    q = msub.add_parser("figures", allow_abbrev=False, description="plan the figures: three or four, each a one-sentence message drawn only from "
                                                                   "output records; approved as the scientist told the agent")
    common_args(q)
    q.add_argument("--file", default=None, help="the figure plan (YAML: figures: [{id, message, sources, script, needs_analysis}])")
    q.add_argument("--approve", action="store_true", help="the plan approved: the scientist's word, with --told-by and --in-words")
    told(q, "approval")
    q = msub.add_parser("draw", allow_abbrev=False, description="each figure of the approved plan drawn by its script in the sandbox, from its data alone")
    common_args(q)
    q = msub.add_parser("check-citations", allow_abbrev=False, description="every sentence that credits a work checked against the passage it relies on")
    common_args(q)
    q.add_argument("--list", action="store_true", help="write the sentences to check (citations-to-check.yaml)")
    q.add_argument("--file", default=None, help="the sentences with the passage each relies on, whether it supports it and why")
    q = msub.add_parser("revise", allow_abbrev=False, description="your edits and the co-authors' rounds, from git: each paragraph's origin worked out from the differences")
    common_args(q)
    q = msub.add_parser("respond", allow_abbrev=False, description="the response to a referee's report, written beside the draft, recorded by its checksum")
    common_args(q)
    q.add_argument("--report", default=None, help="the report it answers, as recorded beside the draft (default: the last, referee-report.md for the first)")
    # factory version 0.59.0: the scientist's word on what a routine's readers returned; the routine itself records no word of a person
    q = msub.add_parser("readings", allow_abbrev=False, description="the scientist's word on the reading notes and on how the published results divide, "
                                                                    "recorded as they told the agent; or on an item that failed twice")
    common_args(q)
    q.add_argument("--routine", default=None, help="the routine whose run it is about (default: read-the-works)")
    q.add_argument("--confirm", action="store_true", help="the notes and the paragraph confirmed: the scientist's word, with --told-by and --in-words; it ends the run")
    q.add_argument("--item", default=None, help="an item that failed twice (a work's id, or the step's id), with --again or --without")
    q.add_argument("--again", action="store_true", help="with --item: the scientist said to read it again")
    q.add_argument("--without", action="store_true", help="with --item: the scientist said to go on without it")
    told(q, "word on the readings")
    q = msub.add_parser("stands", allow_abbrev=False, description="the scientist's word that a section the writer drafted from the readings stands as "
                                                                  "drafted, recorded as they told the agent")
    common_args(q)
    q.add_argument("--section", required=True, help="Introduction or Discussion")
    told(q, "word that the section stands")
    q = msub.add_parser("start-again", allow_abbrev=False, description="the scientist's word that the paper starts again (factory version 0.60.1), "
                                                                       "recorded as they told the agent, after the earlier paper's folder was deleted in git")
    common_args(q)
    told(q, "word that the paper starts again")
    q = msub.add_parser("check-log", allow_abbrev=False, description="the manuscript log checked: every line chained by hash")
    common_args(q, acts=False)


# ---- the analyst's hand-off ---------------------------------------------------------------------------------------------------------
def exploration_found(study: Study, ev: list, plan: dict) -> dict | None:
    """What the exploratory study the study was started from found, as its preliminary result recorded it (factory version 0.58.0, after the
    trial referee's top finding: the draft gave a number of the plan's own as what prompted the study): its estimate with its interval,
    units and analysis, the quantity it proposed to estimate, and beside them what the plan estimates. The tool cannot tell whether two
    methods differ: it sets them side by side, and the writer and the scientist say how and why. None for a study not started from one."""
    start = next((e for e in ev if e["kind"] == "study.started"), None)
    rel = (((start or {}).get("data") or {}).get("from_exploration") or {}).get("path_from_study")
    pr = (study.d / rel / "preliminary-result.json") if rel else None
    try:
        got = json.loads(pr.read_text()) if pr and pr.is_file() else None
    except (OSError, ValueError):
        got = None
    if not isinstance(got, dict):
        return None
    est = got.get("estimate") if isinstance(got.get("estimate"), dict) else {}
    primary = next((x for x in plan.get("estimates") or [] if isinstance(x, dict) and x.get("role") == "primary"), None) or {}
    said = (f"{est.get('value')}" + (f" ({int(round(float(est.get('level') or 0.95) * 100))} percent interval {est.get('low')} to {est.get('high')})"
                                    if est.get("low") is not None and est.get("high") is not None else "")
            + (f" {est['units']}" if est.get("units") else "") + (f", analysis {est['analysis']}" if est.get("analysis") else "")) if est.get("value") is not None else None
    beside = [{"choice": str(c.get("choice")), "how": " ".join(str(c.get("how") or "").split())}
              for c in got.get("choices_that_would_change_it") or [] if isinstance(c, dict) and c.get("how")]
    plan_says = " ".join(str(primary.get("statement") or "").split()) or None
    return {"exploration": (((start or {}).get("data") or {}).get("from_exploration") or {}).get("id"),
            "estimate": {k: est.get(k) for k in ("value", "low", "high", "level", "units", "analysis") if est.get(k) is not None} or None,
            "in_words": said,
            "beside_it": beside or None,  # each choice the preliminary result says would change it, as it says (the calls give what the scientist was shown)
            "it_proposed_to_estimate": " ".join(str((got.get("proposed_plan") or {}).get("quantity_estimated") or "").split()) or None,
            "the_plan_estimates": plan_says,
            "say": ("Say what the exploratory study found as it found it: this estimate, by its own method, with what it set beside it. The plan "
                    "departs from the preliminary result where the plan estimates another quantity, or by another method, than the preliminary "
                    "result or a call of the scientist's on the method (decisions_and_judgement_calls): say so and why. A number the plan's own "
                    "runs gave on the working data is not what the exploratory study found.")}


def handoff_decisions(study: Study, ev: list) -> list:
    """The decisions and judgement calls the writer is handed, from the logs: the scientist's early answers, each judgement call with the
    option chosen, and the decision that the exploratory result was worth testing, each in the scientist's words, from the exploratory
    study the study was started from."""
    start = next((e for e in ev if e["kind"] == "study.started"), None)
    rel = (((start or {}).get("data") or {}).get("from_exploration") or {}).get("path_from_study")
    log = (study.d / rel / "exploration-log.jsonl") if rel else None
    out = []
    asked = {}
    for line in (log.read_text(errors="replace").splitlines() if log and log.is_file() else []):
        with contextlib.suppress(ValueError, KeyError, TypeError):
            e = json.loads(line)
            d = e["data"]
            if e["kind"] == "judgement.asked":
                asked[d.get("id")] = {"question": " ".join(str(d.get("question") or "").split()), "shown": " ".join(str(d.get("why_it_decides") or "").split()),
                                      "choices": [str(c) for c in d.get("choices") or []]}
            elif e["kind"] == "judgement.answered":
                a = asked.get(d.get("call")) or {}
                out.append({"kind": "a judgement call", "call": d.get("call"), "question": a.get("question"),
                            # factory version 0.58.0: what the scientist was shown when they chose, with its numbers and analyses, as the call recorded it
                            **({"what_they_were_shown": a["shown"]} if a.get("shown") else {}), **({"choices": a["choices"]} if a.get("choices") else {}),
                            "chose": d.get("chose"), "in_their_words": " ".join(str(d.get("in_words") or "").split()), "told_by": d.get("told_by")})
            elif e["kind"] == "early.answered":
                out.append({"kind": "an early answer", "question": " ".join(str(d.get("question") or "").split()),
                            "in_their_words": " ".join(str(d.get("in_words") or "").split()), "told_by": d.get("told_by")})
            elif e["kind"] == "decision.recorded":
                out.append({"kind": "the decision to test it", "chose": d.get("answer"), "in_their_words": " ".join(str(d.get("in_words") or "").split()),
                            "told_by": d.get("told_by")})
    return out


# ---- find the literature (factory version 0.57.0) -----------------------------------------------------------------------------------
# A paper of a genre cites kinds of work a referee expects: a data citation for every product used, the main prior results on the question
# for and against, the sources of the method, a review, and preregistration and out-of-sample testing. The analyst or the writer searches
# for them (the skill find-the-literature), proposes each with its kind, role, the address it was read at and a passage quoted from what was
# read, and the scientist confirms them, as their word told to the agent; each then enters through `sf.py library add`, as given when the
# network refuses its DOI. The proposals and the confirmation are kept in the manuscript log, beside the draft.
FIND_LIST, FOUND_FILE, FOUND_PAGE = "literature-to-find.yaml", "literature-found.yaml", "literature-found.md"
KIND_IN_WORDS = {"data": "a data citation", "prior": "a prior result", "method": "a source of the method", "review": "a review or assessment",
                 "out-of-sample": "on preregistration or testing out of sample", "other": "another work the argument needs"}
FINDERS = re.compile(r"agent:(?:writer|analyst)(?:[-.][\w-]+)?")
KNOWN_PRODUCTS = ("GISTEMP", "HadCRUT", "Berkeley Earth", "NOAAGlobalTemp", "ERA5", "JRA-55", "MERRA-2", "GPCP", "CRU TS", "HadSST", "ERSST",
                  "MODIS", "Landsat", "Sentinel", "CMIP6", "GRACE", "SMAP", "CERES", "GHCN")


def products_named(study: Study, plan: dict) -> list:
    """The data products the plan's data names, from a short list of well-known names: a hint for the finder, never a decision."""
    d = plan.get("data") or {}
    text = " ".join(str(x) for x in [d.get("working"), (d.get("held_out") or {}).get("values"), plan.get("independence")] if x)
    # a name is read as a whole word (HadCRUT5 and Sentinel-2 are HadCRUT and Sentinel; Landsats is not Landsat), and a name written all
    # in capitals only in capitals: "a grace period" names no product (after the review of 0.57.0, L4)
    return [n for n in KNOWN_PRODUCTS if re.search(("" if n.isupper() and n.isalpha() else "(?i)") + r"(?<![\w-])" + re.escape(n) + r"(?![A-Za-z])", text)]


def finder_of(study: Study, a) -> tuple:
    """(the paper's folder, its manuscript log, the model): the analyst or the writer finds the literature; the scientist confirms it."""
    study.check_actor(a.by)
    if not FINDERS.fullmatch(str(a.by or "")):
        raise Refused("`sf.py library find` is the analyst's or the writer's (`--by agent:analyst` or `--by agent:writer`); the scientist's "
                      "word on what they found is recorded with --confirm, --told-by and --in-words")
    model = actor_for_library(a, study)
    return paper_out(study, None), Manuscript(paper_out(study, None)), model


def found_problems(given, entries: list, genre: dict | None) -> tuple:
    """(the works proposed, products used, problems): each work with its kind, its role, its title, authors and year, the address it was
    read at, a passage quoted from what was read, and why, in a sentence; a data citation for each product used; nothing the library holds."""
    if not isinstance(given, dict) or not isinstance(given.get("works"), list) or not given["works"]:
        return [], [], ["the file holds `works:`, a list of the works proposed, and `products_used:`, the data products the study used (with no "
                        "work to propose, the products used are stated or corrected in the scientist's words: `sf.py library find --products`)"]
    products = [" ".join(str(x).split()) for x in given.get("products_used") or [] if str(x).strip()]
    p, works, names = [], [], set()
    for n, w in enumerate(given["works"], 1):
        if not isinstance(w, dict):
            p.append(f"work {n} is a mapping")
            continue
        name = " ".join(str(w.get("name") or "").split()) or f"work {n}"
        where = f"{name}"
        if name in names:
            p.append(f"{where}: two works have this name")
        names.add(name)
        for k in ("title", "authors", "year", "url", "why"):
            if not str(w.get(k) or "").strip():
                p.append(f"{where}: give its {k}")
        if str(w.get("year") or "").strip() and not re.fullmatch(r"\d{4}", str(w["year"]).strip()):  # "n.d." on a dataset's page is no year
            p.append(f"{where}: its year is four digits, the year the work or this version of the dataset appeared (it gives \"{w['year']}\")")
        if w.get("kind") not in LITERATURE_KINDS:
            p.append(f"{where}: its kind is one of {', '.join(LITERATURE_KINDS)}")
        if w.get("role") not in LIBRARY_ROLES:
            p.append(f"{where}: its role is one of {', '.join(LIBRARY_ROLES)}")
        if w.get("kind") == "data" and (w.get("role") != "data" or not str(w.get("product") or "").strip()):
            p.append(f"{where}: a data citation has role data and names its product")
        if w.get("url") and not re.match(r"https?://\S+$", str(w["url"]).strip()):
            p.append(f"{where}: url is the address the work was found and read at (https://...)")
        if w.get("doi") and not norm_doi(w["doi"]):
            p.append(f"{where}: {w['doi']} is not a DOI")
        if len(str(w.get("why") or "").split()) < 6:
            p.append(f"{where}: say why a paper of this kind cites it, in a sentence the scientist can judge (`why`)")
        if w.get("read") not in READ_KINDS:  # after the review, M2: an excerpt of an abstract is not the abstract, and neither is the paper
            p.append(f"{where}: say how much of it you read (`read`), one of: {', '.join(READ_KINDS)}")
        given_ps = (w["passages"] if isinstance(w.get("passages"), list) else []) + ([w["passage"]] if isinstance(w.get("passage"), dict) else [])
        passages = [{"at": " ".join(str(x.get("at") or "").split()), "text": " ".join(str(x.get("text") or "").split())} for x in given_ps if isinstance(x, dict)]
        if not passages or any(not x["text"] or not x["at"] for x in passages):
            p.append(f"{where}: quote a passage from what you read (`passage: {{at, text}}`, or several under `passages`), as the work has it")
        elif any(word_count(x["text"]) > PASSAGE_WORDS or len(x["text"]) > PASSAGE_CHARS for x in passages):
            p.append(f"{where}: a passage is at most {PASSAGE_WORDS} words and {PASSAGE_CHARS} characters")
        elif work_words_problem(passages):
            p.append(f"{where}: {work_words_problem(passages)}")
        doi = norm_doi(w.get("doi")) if w.get("doi") else None
        for e in entries:
            if (doi and e.get("doi") == doi) or (e.get("stable_id") and e.get("stable_id") == str(w.get("url") or "").strip()) or (
                    str(e.get("title") or "").lower() == str(w.get("title") or "").lower() and str(e.get("year")) == str(w.get("year"))):
                p.append(f"{where}: the study's library already holds it as {e['id']}")
        as_given = DOI_FORM.match(str(w.get("doi") or "").strip())  # the form given, printed so (after the recheck of 0.57.0, T4)
        works.append({**{k: v for k, v in w.items() if k != "passage"}, "name": name, "doi": doi, "passages": passages,
                      **({"doi_as_given": as_given.group(1).rstrip(".")} if doi and as_given and as_given.group(1).rstrip(".") != doi else {})})
    proposed_data = [{"role": {"is": "data"}, "id": w["name"], "title": w.get("title"), "found": {"product": w.get("product")}}
                     for w in works if w.get("kind") == "data"]
    for prod in products:
        if not product_cited(prod, entries + proposed_data):
            p.append(f"{prod} is a product the study used, and nothing proposed or held is its data citation: find the provider's citation "
                     "for it (a DOI, or the page that says how to cite it)")
    if not products:
        p.append("say which data products the study used (`products_used`): each has its data citation")
    return works, products, p


THIN_PASSAGE_WORDS = 25  # fewer words than this, for a work set beside the result, is half a sentence: a flag at the proposal


def passages_of_found(w: dict) -> list:
    """The passages of a work proposed, as recorded: several (`passages`), or the one an earlier proposal recorded (`passage`)."""
    return list(w.get("passages") or ([w["passage"]] if isinstance(w.get("passage"), dict) else []))


def found_flags(works: list) -> list:
    """Flags at the proposal, never refusals: a work set beside the result whose passages are a few words (what it concludes is then read
    from half a sentence), and how many of the works were read as an excerpt only."""
    out = []
    for w in works:
        n = sum(word_count(x["text"]) for x in passages_of_found(w))
        if w.get("role") in NEEDS_A_CONCLUSION and n < THIN_PASSAGE_WORDS:
            out.append(f"{w['name']}: its passages hold {n} words, and the work is set beside the result (role {w['role']}): where the page gives the "
                       f"abstract, keep the sentences that state what the work concludes, both halves of it, in up to {PASSAGE_WORDS} words a passage "
                       "(`passages` takes several); what a work concludes is not written from half a sentence")
    return out


def excerpt_line(n_excerpt: int, n: int, what: str = "works proposed") -> str:
    return f"{n_excerpt} of the {n} {what} {'was' if n_excerpt == 1 else 'were'} read as an excerpt only"


def library_find(a) -> int:
    """Find the literature (factory version 0.57.0): --list writes what the genre expects beside what the library holds; --file records the
    works proposed, each with its kind, role, address and passage, for the scientist; --confirm adds each through `library add`, as the
    scientist told the agent, and records the products the study used, whose data citations the draft must give."""
    study = Study(a.study)
    if not study.log.is_file():
        raise Refused(f"{study.d} is not a started study (no study log)")
    out, m, model = finder_of(study, a)
    genre = paper_genre(getattr(a, "factory", None))
    lit = (genre or {}).get("literature")
    entries = Library.of_study(study.d).entries()
    told_by, in_words = told_words(a)
    if getattr(a, "confirm", False):
        if not told_by:
            raise Refused("the scientist confirms the works found, as their word told to the agent: --confirm with --told-by and --in-words")
        e = m.last("literature.found")
        if not e:
            raise Refused("no works are proposed yet: propose them first (`sf.py library find --file <works>`)")
        if (out / FOUND_FILE).is_file() and sha_file(out / FOUND_FILE) != e["data"]["file_sha"]:
            raise Refused(f"{FOUND_FILE} is not the proposal recorded: propose it again")
        seen = getattr(a, "works", None)  # after the review, L8: the scientist's yes is to the list they saw, not to one proposed since
        if seen is None:
            raise Refused("the confirmation names how many works the list the scientist saw held (--works <count>): their yes is to that list, "
                          f"and the proposal on record holds {len(e['data']['works'])}")
        if not str(seen).strip().isdigit():
            raise Refused(f"--works is a number, how many works the list the scientist saw held (the proposal on record holds {len(e['data']['works'])})")
        if int(seen) != len(e["data"]["works"]):
            raise Refused(f"the proposal on record holds {len(e['data']['works'])} work(s), and the list the scientist saw held {seen}: put the "
                          "proposal on record to them, then record their answer. Nothing was added")
        leave = {" ".join(str(x).split()) for x in getattr(a, "leave_out", None) or []}
        unknown = leave - {w["name"] for w in e["data"]["works"]}
        if unknown:
            raise Refused(f"--leave-out names no work proposed: {', '.join(sorted(unknown))}")
        added, refused = [], []
        for w in e["data"]["works"]:
            if w["name"] in leave:
                continue
            ps = passages_of_found(w)
            # the agent found it and the scientist confirmed the list: found by the agent, with their confirmation beside it (the review's M2)
            ns = argparse.Namespace(what_to_add=w.get("doi_as_given") or w["doi"] or str(w["url"]).strip(), study=str(study.d), by=a.by, model=model, role=w["role"],
                                    kind=w["kind"], product=w.get("product"), found_at=str(w["url"]).strip(), read=w.get("read"), title=w["title"],
                                    authors="; ".join(w["authors"]) if isinstance(w["authors"], list) else w["authors"],
                                    year=int(w["year"]) if re.fullmatch(r"\d{4}", str(w["year"]).strip()) else None,
                                    where=w.get("where"), doi=None, unpublished=False, stable_id=None, origin=None, told_by=None, in_words=None,
                                    found_confirmed=(told_by, in_words), no_lookup=False, passage_at=[x["at"] for x in ps], passage=[x["text"] for x in ps])
            try:  # one work's failure, whatever it is, goes to the refused list: the others are added and the confirmation is recorded
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    library_add(ns)
                added.append(ns.added_id)  # the id the add gave; the library may hold Crossref's title, not the one proposed
            except Refused as r:
                refused.append(f"{w['name']}: {r}")
            except Exception as ex:  # noqa: BLE001
                refused.append(f"{w['name']}: it could not be added ({type(ex).__name__}: {' '.join(str(ex).split())[:160]})")
        now_held = Library.of_study(study.d).entries()
        # after the review, M6: a product whose data citation was left out (or refused) is asked about, not kept among the products used
        kept = [x for x in e["data"]["products_used"] if product_cited(x, now_held)]
        asked = [x for x in e["data"]["products_used"] if x not in kept]
        m.append(a.by, model, "literature.found.confirmed", {"added": added, "left_out": sorted(leave), "refused": refused,
                                                             "products_used": kept, "products_asked": asked, "told_by": told_by, "said": in_words,
                                                             "standing": TOLD})
        _, flags = literature_problems(now_held, genre, kept, None, answered_flags(m))
        print(f"{len(added)} work(s) added to the study's library, found by the agent and confirmed as {told_by} told the agent (standing: {TOLD}): "
              f"{', '.join(added) or 'none'}"
              + (f"; left out: {', '.join(sorted(leave))}" if leave else "") + (f"; refused: {'; '.join(refused)}" if refused else "")
              + ". Next, place the literature (the skill place-the-literature)."
              + (" A refused work is not in the library: propose it again with what its record has (`sf.py library find --file`, that work "
                 "alone), and ask the scientist once more." if refused else "")
              + "".join(f"\nTo ask the scientist: did the study use {x}? Its data citation was not added. If it did, find its data citation; if not, "
                        "record their word on which products the study used with `sf.py library find --products <each product used> --told-by "
                        "<their name> --in-words \"<what they said>\"`. The draft waits for one or the other." for x in asked)
              + "".join(f"\nflag: {f}" for f in flags))
        return 1 if refused else 0
    if getattr(a, "products", None) or getattr(a, "no_products", False):  # the products used, corrected or stated in the scientist's words (M6)
        if getattr(a, "products", None) and getattr(a, "no_products", False):
            raise Refused("give --products <each product the study used>, or --no-products for a study that used no data product with a citation of its own")
        if not told_by:
            raise Refused("which data products the study used is the scientist's word, told to the agent: --products (or --no-products) with "
                          "--told-by and --in-words")
        names = list(dict.fromkeys(" ".join(str(x).split()) for x in (getattr(a, "products", None) or []) if str(x).strip()))
        m.append(a.by, model, "literature.products", {"products_used": names, "told_by": told_by, "said": in_words, "standing": TOLD})
        missing = [x for x in names if not product_cited(x, entries)]
        print(f"the data products the study used, as {told_by} told the agent (standing: {TOLD}): {', '.join(names) or 'none with a citation of its own'}. "
              "The draft holds each to a data citation in the study's library, and no longer counts the products the plan names or an earlier list."
              + (f" Still without a data citation: {', '.join(missing)} (the skill find-the-literature)." if missing else ""))
        return 0
    if getattr(a, "answer", None):  # a flag the scientist answers: why the paper does without a kind of work, in their words
        if a.answer not in FLAG_NAMES:
            raise Refused("--answer names the flag answered, one of " + ", ".join(FLAG_NAMES))
        if not told_by:
            raise Refused("a flag is answered by the scientist, as their word told to the agent: --answer with --told-by and --in-words")
        m.append(a.by, model, "literature.flag.answered", {"flag": a.answer, "told_by": told_by, "said": in_words, "standing": TOLD})
        state = products_state(m, study)
        still = literature_problems(entries, genre, state["used"], None, answered_flags(m), state["asked"])[0]
        print(f"the flag on {a.answer} is answered, as {told_by} told the agent (standing: {TOLD}); the notes for the authors keep the answer, "
              "and the checks no longer raise it."
              + (" The next draft says, in the fact sheet's sentence for Methods and in Open Research, that the plan is deposited where a reader can "
                 "check its date, as the authors state; the tool has not checked the deposit, and the link is still theirs to give, at the marked "
                 "place in Open Research." if a.answer == "preregistered" else "")
              + ("".join(f"\nAn answered flag does not lift a refusal: {x}" for x in still) if still else ""))
        return 0
    if told_by:
        raise Refused("--told-by and --in-words go with --confirm, --answer or --products: the works are the agent's proposal, the confirmation the scientist's")
    if getattr(a, "file", None):
        try:
            given = yaml.safe_load(Path(a.file).read_text()) or {}
        except (OSError, yaml.YAMLError) as ex:
            raise Refused(f"the works file {a.file} cannot be read as YAML ({' '.join(str(ex).split())[:100]})")
        works, products, p = found_problems(given, entries, genre)
        if p:
            raise Refused("the works found cannot be proposed: " + "; ".join(p) + ". Nothing was written")
        folder_to_write(out, "paper draft")
        shutil.copyfile(Path(a.file), out / FOUND_FILE)
        m.append(a.by, model, "literature.found", {"file_sha": sha_file(out / FOUND_FILE), "works": works, "products_used": products})
        cite = lambda w: who_of({"authors": authors_of(w["authors"]) if isinstance(w["authors"], str) else list(w["authors"]), "id": w["name"]})  # noqa: E731
        # after the review, L12: the scientist is shown one sorting at each step: the kind of work when finding, its role when placing
        lines = [f"- {w['name']}: {cite(w)} ({w['year']}), {w['title']}, {KIND_IN_WORDS[w['kind']]}; {' '.join(str(w['why']).split())} "
                 f"Read {READ_AS[w['read']]}, at {w['url']}; it says " + "; ".join(f"(\"{x['at']}\"): \"{x['text']}\"" for x in w["passages"]) for w in works]
        how_read = excerpt_line(sum(1 for w in works if w["read"] == "excerpt"), len(works)) + ": a passage from an excerpt was checked against nothing else."
        (out / FOUND_PAGE).write_text(f"# The works found for the paper on {study.d.name}, for you to confirm\n\nThe data products the study "
                                      f"used: {', '.join(products)}.\n\n{how_read}\n\n" + "\n".join(lines) + "\n")
        flags = literature_problems(entries + [{"id": w["name"], "role": {"is": w["role"]}, "found": {"kind": w["kind"], "product": w.get("product")}}
                                               for w in works], genre, products, None, answered_flags(m))[1] + found_flags(works)
        print(f"{len(works)} work(s) proposed for the scientist to confirm, listed in {out / FOUND_PAGE} ({how_read[:-1].split(':')[0]}):\n" + "\n".join(lines)
              + f"\nWhen they agree, record it with `sf.py library find --confirm --works {len(works)} --told-by <their name> --in-words \"<what they "
                "said>\"` (and --leave-out <name> for each they do not want). The role each takes in the paper is put to them when the literature is "
                "placed." + "".join(f"\nflag: {f}" for f in flags))
        return 0
    kinds, named = {}, []
    for e in entries:
        kinds.setdefault(entry_kind(e), []).append(e["id"])
    with contextlib.suppress(Refused, OSError, ValueError, TypeError):
        named = products_named(study, study.plan())
    sheet = {"says": "What a paper of this genre cites, beside what the study's library holds. Search for the works missing (the skill "
                     "find-the-literature), read each, and propose them with `sf.py library find --file`.",
             "genre": (genre or {}).get("name"), "works_usually": list(lit["works"]) if lit else None,
             "kinds": {k: {"at_least": least, "what": what, "held": kinds.get(k, [])} for k, (least, what) in (lit or {}).get("kinds", {}).items()},
             "products_named_in_the_plan": named,
             "held": {e["id"]: {"kind": entry_kind(e), "role": (e.get("role") or {}).get("is"), "title": e.get("title")} for e in entries},
             "a_work_proposed": {"name": "a short name", "kind": "|".join(LITERATURE_KINDS), "role": "|".join(LIBRARY_ROLES),
                                 "product": "a data citation: the product", "title": "", "authors": "Family, Given; Family, Given (a team whole)",
                                 "year": 2020, "where": "the journal, volume and pages", "doi": "10.xxxx/... where it has one",
                                 "url": "the address you read it at", "read": "|".join(READ_KINDS), "why": "why a paper of this kind cites it",
                                 "passages": [{"at": "abstract, or a section or page", "text": "the words as the work has them; several where one "
                                                                                              "sentence does not hold what the work concludes"}]}}
    folder_to_write(out, "paper draft")
    (out / FIND_LIST).write_text(yaml.safe_dump(sheet, sort_keys=False, allow_unicode=True, width=120))
    flags = literature_problems(entries, genre, [], None, answered_flags(m))[1]
    print(f"what {(genre or {}).get('name') or 'the paper'} cites, beside the study's library: {out / FIND_LIST}"
          + (f". Such a paper usually cites {lit['works'][0]} to {lit['works'][1]} works, and the library holds {len(entries)}; the range is what is "
             "usual, never a number to reach: propose a work only if the paper needs it" if lit else "")
          + "".join(f"\nflag: {f}" for f in flags))
    return 0
