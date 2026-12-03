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
ORIGINS_OF_A_PARAGRAPH = (DRAFTED, EDITED, YOURS)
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
                raise Refused(f"the manuscript log {self.log} is not one the tool wrote: line {n + 1} is not an event of it")
            if e.get("prev") != prev or e["seq"] != len(out) or e.get("hash") != self.digest(prev, body):
                raise Refused(f"the manuscript log {self.log} does not check out at line {n + 1}: a line was changed, taken out or put in. "
                              "It is written by the tool only; put it back as the tool wrote it (git checkout)")
            out.append(e)
            prev = e["hash"]
        return out

    def append(self, by: str | None, model, kind: str, data: dict) -> dict:
        """One event, chained to the last. `by` None is the tool itself, writing as a setting of the scientist's asks (the skeleton at
        the sign-off)."""
        if by is not None:
            Study.check_actor(by)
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


def manuscript_of(study: Study, a) -> tuple:
    """(the draft's folder, its manuscript log, the model the actor declares)."""
    study.check_actor(a.by)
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
        if missing or moved:
            raise Refused("the roles proposed are not the library's as it stands (" + "; ".join(
                [f"no role proposed for {', '.join(missing)}"] * bool(missing) + [f"changed since: {', '.join(moved)}"] * bool(moved))
                + "): propose them again, then ask the scientist")
        for wid, role in roles.items():
            with contextlib.redirect_stdout(io.StringIO()):
                library_role(argparse.Namespace(study=str(study.d), by=a.by, model=model, id=wid, role=role, told_by=told_by, in_words=in_words))
        m.append(a.by, model, "literature.confirmed", {"roles": roles, "told_by": told_by, "said": in_words, "standing": TOLD,
                                                       "library_sha": library_sha(study)})
        print(f"{len(roles)} role(s) confirmed in one pass, as {told_by} told the agent (standing: {TOLD}): "
              + "; ".join(f"{k} {v}" for k, v in roles.items()) + ". The finding is unchanged.")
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
    p, roles, why = [], {}, {}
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
    m.append(a.by, model, "literature.proposed", {"roles": roles, "why": why, "library_sha": library_sha(study)})
    lines = [f"- {cited_forms(e, entries)[0]}, {e['title']}: {roles[e['id']]} ({LIBRARY_ROLES[roles[e['id']]][0]}; {why[e['id']]})" for e in entries]
    print("Roles proposed for every work of the study's library, for the scientist to confirm in one pass:\n" + "\n".join(lines)
          + "\nWhen they agree, record it with `sf.py manuscript place --confirm --told-by <their name> --in-words \"<what they said>\"`.")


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


def notebook_variation(study: Study, label: str) -> dict | None:
    """The last variation the notebook beside the studies logged under this label, with its output record when it wrote one."""
    log = beside_the_studies(study, "notebooks") / "runs.jsonl"
    found = None
    for line in (log.read_text(errors="replace").splitlines() if log.is_file() else []):
        with contextlib.suppress(ValueError):
            e = json.loads(line)
            if e.get("kind") == "variation" and " ".join(str(e.get("label") or "").split()) == " ".join(str(label).split()):
                found = e
    if found and isinstance(found.get("record"), dict):
        f = log.parent / str(found["record"].get("file") or "")
        found["record_data"] = None
        if f.is_file() and sha_file(f) == found["record"].get("sha256"):
            with contextlib.suppress(OSError, ValueError):
                found["record_data"] = json.loads(f.read_text())
    return found


def number_in_passage(value, text: str) -> bool:
    """A published number as the passage gives it: the same digits in its words (0.35 as 0.35; 55 percent as 55)."""
    want = str(value).strip().lstrip("+")
    return any(t.replace("−", "-").lstrip("-") == want.lstrip("-") for t in re.findall(r"[-−]?\d+(?:\.\d+)?", str(text or "")))


def source_values(study: Study, plan: dict, ev: list, src: dict, entries: list) -> tuple:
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
        if v is None:
            raise Refused(f"the notebook logged no variation \"{src['notebook']}\" (`registered.log_variation`): a figure is drawn only from output records")
        data = {"values": v.get("values") or {}, **({"record": v["record_data"]} if v.get("record_data") is not None else {})}
        vals, missing = {}, []
        for k in fields_of(src):
            try:
                x = field_of(data, k)
                (vals.__setitem__(field_name(k), x) if numbers_only(x) else missing.append(field_name(k)))
            except KeyError:
                missing.append(field_name(k))
        sha = (v.get("record") or {}).get("sha256") or sha_text(json.dumps(v.get("values") or {}, sort_keys=True))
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
    vals = {k: v for k, v in numbers.items() if number_in_passage(v, passage.get("text"))}
    return (f"{cited_forms(e, entries)[0]}, {passage['at']}", passage.get("sha256"), vals, [k for k in numbers if k not in vals], False)


def figure_plan_problems(study: Study, plan_file: Path, genre: dict | None) -> tuple:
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
            what, sha, vals, miss, np_ = source_values(study, plan, ev, s, entries)
            srcs.append({"from": what, "sha256": sha, "values": vals, "spec": s})
            missing += [f"{k} ({what})" for k in miss]
            not_prereg |= np_
        if not srcs:
            p.append(f"figure {n} ({fid}): it names no source; a figure is drawn only from output records")
        needs = " ".join(str(f.get("needs_analysis") or "").split())
        if missing and len(needs.split()) < 6:
            p.append(f"figure {n} ({fid}) needs {', '.join(missing)}, which no output record holds: say in `needs_analysis` what analysis would produce it")
        out.append({"id": fid, "n": n, "message": msg, "held": not missing, "missing": missing, "needs_analysis": needs or None,
                    "not_preregistered": not_prereg, "script": str(f.get("script") or "") or None,
                    "sources": [{"from": s["from"], "sha256": s["sha256"], "fields": sorted(s["values"]), **({"values": s["values"]})} for s in srcs]})
    return out, p


def figure_data(fig: dict) -> dict:
    return {"figure": fig["id"], "message": fig["message"], "not_preregistered": fig["not_preregistered"],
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
            f"Figure {f['n']}, {f['message']}" for f in planned["data"]["figures"]) + " Next, `sf.py manuscript draw`.")
        return
    if told_by:
        raise Refused("--told-by and --in-words go with --approve: the plan is the agent's, the approval the scientist's")
    if not getattr(a, "file", None):
        raise Refused("name the plan with --file (YAML: figures: [{id, message, sources, script}]), or approve it with --approve")
    genre = paper_genre(getattr(a, "factory", None))
    figs, p = figure_plan_problems(study, Path(a.file), genre)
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
                                     f"would produce it: {f['needs_analysis']}") for f in figs]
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
        script = out / str(f.get("script") or "")
        if not f.get("script") or not script.is_file() or not script.resolve().is_relative_to(out.resolve()):
            raise Refused(f"figure {f['id']} names no script in the draft's folder (`script:` in the plan, such as {FIGURE_SCRIPTS}/{f['id']}.py)")
        data = out / FIGURE_DATA / f"{f['id']}.json"
        if sha_file(data) != f.get("data_sha"):
            raise Refused(f"the data of figure {f['id']} is not what the plan recorded (its checksum differs): record the plan again")
        dest = out / "figures" / f"{f['id']}.png"
        draw_one(study, out, script, data, dest)
        drawn.append({"id": f["id"], "file": f"figures/{dest.name}", "sha256": sha_file(dest), "script": script.relative_to(out).as_posix(),
                      "script_sha": sha_file(script), "data_sha": f["data_sha"]})
    for d in drawn:
        m.append(a.by, model, "figure.drawn", d)
    print(f"{len(drawn)} figure(s) drawn from their output records alone, each in the sandbox: " + ", ".join(d["file"] for d in drawn)
          + ". Next, the words of the draft (`sf.py paper-draft --words`).")


def draw_one(study: Study, out: Path, script: Path, data: Path, dest: Path) -> None:
    scratch = sandbox.make_scratch("sf-figure-")
    try:
        work = scratch / "work"
        shutil.copyfile(script, work / script.name)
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
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(work / "figure.png", dest)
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
                     "values": [s["values"] for s in f["sources"]], "drawn_from": [s["from"] for s in f["sources"]]})
    return figs


# ---- the genre --------------------------------------------------------------------------------------------------------------------
def paper_genre(factory=None) -> dict | None:
    key = output_settings_of(factory)["paper_draft"].get("genre")
    return dict(common.GENRES[key], key=key) if key else None


# ---- repetition -------------------------------------------------------------------------------------------------------------------
def plain_tokens(sentence: str) -> list:
    return [w.lower() for w in PLAIN_WORD.findall(without_marks(sentence))]


def phrase_repeats(texts: list, n: int = REPEATED_WORDS, times: int = REPEATED_TIMES) -> list:
    """Each phrase of n words or more that the texts [(where, text)] use `times` times or more (in different sentences), in words."""
    counts = {}
    for where, t in texts:
        for s in SENTENCE_END.split(" ".join(str(t or "").split())):
            words, here = plain_tokens(s), set()
            for i in range(len(words) - n + 1):
                g = tuple(words[i:i + n])
                if g not in here:
                    here.add(g)
                    counts.setdefault(g, []).append(where)
    found = []
    for g, at in counts.items():
        if len(at) >= times and not any(g[:-k] == h[k:] or g[k:] == h[:-k] for h, _ in found for k in range(1, n)):
            found.append((g, at))
    return [f"\"{' '.join(g)}\" is used {len(at)} times ({', '.join(dict.fromkeys(at))}): say it once, and refer to it after" for g, at in found]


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
    if t.startswith(("![", "|", ">", "*For you to write", "[To be written", "- [To be written")):
        return False
    return True


def sentences_of(text: str) -> list:
    t = re.sub(r"^(?:- |# )", "", norm(text))
    return [s for s in SENTENCE_END.split(t) if s.strip()]


def fact_ids_of(text: str, facts: dict) -> list:
    """The places in the fact sheet that hold the numbers a paragraph gives, whole tokens only, years and the citations' fields left out;
    at most twelve."""
    index = []

    def walk(v, at=""):
        if at.split(".")[0] in ("open_research", "stamp", "venue", "says", "style_guide", "writing_sample", "genre", "citations",
                                "dates_in_words", "question", "decisions_and_judgement_calls", "the_result_in_words"):
            return
        if isinstance(v, dict):
            for k, x in v.items():
                walk(x, f"{at}.{k}" if at else str(k))
        elif isinstance(v, list):
            for i, x in enumerate(v):
                walk(x, f"{at}.{i}")
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            index.append((at, str(v)))
        elif isinstance(v, str) and PAGE_NUMBER.fullmatch(v.strip()):
            index.append((at, v.strip()))
    walk(facts)
    found = []
    for m in PAGE_NUMBER.finditer(without_marks(text)):
        tok = m.group(0)
        if re.fullmatch(r"(?:18|19|20)\d\d", tok):
            continue
        for at, val in index:
            if number_backed(tok, [val]) and at not in found:
                found.append(at)
                break
    return found[:12]


def unit_origins(versions: list, md: str, facts: dict, tool: set) -> list:
    """The origin of each counted unit of the last version, from the whole history [(whose, meta, text)], where a writer's text is its
    own rendering (before your text was merged in). A unit the writer wrote as it stands was drafted from facts; any other is judged by
    its sentences: one each of whose sentences the writer wrote somewhere (a split, a merge, a move) or most of whose words come from the
    writer's sentences was edited by you from a draft; one most of whose words are new was written by you. Who and when come from the
    first version that holds the unit: the writer's, or yours as git gave it."""
    writer_units, first_writer, first_yours, corpus = set(), {}, {}, set()
    for whose, meta, text in versions:
        for u in md_units(text):
            k = norm(u["text"])
            if whose == "writer":
                writer_units.add(k)
                first_writer.setdefault(k, meta)
                corpus.update(norm(s) for s in sentences_of(u["text"]))
            else:
                first_yours.setdefault(k, meta)
    out = []
    for u in md_units(md):
        if not counted(u, tool):
            continue
        k = norm(u["text"])
        if k in writer_units:
            m = first_writer[k]
            out.append({"text": k, "sha256": sha_text(k), "section": u["section"], "origin": DRAFTED, "by": m.get("by"),
                        "model": m.get("model"), "at": m.get("at"), "facts": fact_ids_of(k, facts)})
            continue
        sents = sentences_of(u["text"])
        total = sum(len(s.split()) for s in sents) or 1
        new = sum(len(s.split()) for s in sents if not from_the_writer(s, corpus))
        m = first_yours.get(k) or {}
        origin = YOURS if new / total > 0.5 else EDITED
        out.append({"text": k, "sha256": sha_text(k), "section": u["section"], "origin": origin, "author": m.get("author"), "at": m.get("at"),
                    "new_words_share": round(new / total, 2), **({"facts": fact_ids_of(k, facts)} if origin == EDITED else {})})
    return out


def from_the_writer(sentence: str, corpus: set) -> bool:
    """Whether a sentence is the writer's: one it wrote, or one whose words, in order, are at least 60 percent like a sentence it wrote
    (difflib's ratio: an edit within the sentence); any other sentence is yours."""
    s = norm(sentence)
    if s in corpus:
        return True
    words = s.split()
    return any(difflib.SequenceMatcher(None, w.split(), words, autojunk=False).ratio() >= 0.6 for w in corpus)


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
    counts = {o: sum(1 for p in units if p["origin"] == o) for o in ORIGINS_OF_A_PARAGRAPH}
    return {"paragraphs": units, "sentences": cites, "counts": counts, "checked": sum(1 for c in cites if c["passages"])}


def study_library_at(out: Path) -> list:
    """The study's library for a draft's folder, read through the fact sheet's study and the folder beside the studies."""
    facts = yaml.safe_load((out / FACTS_FILE).read_text()) if (out / FACTS_FILE).is_file() else {}
    for sd in (out.parent.parent / "studies" / str(facts.get("study") or out.name), Path(str(facts.get("study_folder") or "/nonexistent"))):
        if (sd / LIBRARY_FILE).is_file():
            return Library.of_study(sd).entries()
    return []


def ai_use_from(prov: dict, writer: str | None, model: str | None, drew_figures: bool = False) -> str:
    """The sentences of the Use of AI statement the manuscript log gives, from the whole history: where each part of the prose came from,
    who checked the citations, and who wrote the figures' code."""
    c, n = prov["counts"], len(prov["paragraphs"])
    if not n:
        return ""
    who = f"an AI agent, the {writer or 'writer'} ({model}, as declared)," if model else f"an AI agent, the {writer or 'writer'},"
    were = lambda k: f"{k} {'was' if k == 1 else 'were'}"
    what = "parts of the prose of this draft (its title, paragraphs, key points, list items and captions) outside the sections written from the record"
    if not c[EDITED] and not c[YOURS]:
        s = f"All {n} {what} were drafted by {who} from a fact sheet drawn from the study's record; the authors have not yet edited or added any."
    else:
        s = (f"Of the {n} {what}, {were(c[DRAFTED])} drafted by {who} from a fact sheet drawn from the study's record, {were(c[EDITED])} "
             f"drafted that way and then edited by the authors, and {were(c[YOURS])} written by the authors.")
    s += " Each origin is worked out from the differences between all versions of the draft, which its manuscript log records."
    k = len(prov["sentences"])
    if k:
        s += (f" Of the {k} sentences that credit published work, the writer agent checked {prov['checked']} against the passage of the work "
              "each relies on and the conclusion the authors confirmed for that work; no person checked them.")
    if drew_figures:
        s += " The code that drew the figures was written by the writer agent, and reads only values held in the study's output records and the library's passages."
    return s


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
    got = git("-C", str(root), "log", "--reverse", "--format=%H%x09%an%x09%aI%x09%cn%x09%G?", "--", rel)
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
        if len(hit) != 1:
            p.append(f"--rewrite-yours \"{r[:60]}\" matches {len(hit)} units of yours, and must match exactly one")
            continue
        got.append(hit[0])
    return got, p


def merge_into(latest: str, before: str, new: str, mine: set, release: list) -> tuple:
    """The writer's new draft merged into the latest version, unit by unit: what changed between its last rendering (`before`) and this one
    (`new`) is applied where those units of the writer's still stand in the latest version; every unit of yours (`mine`) stays where it is,
    word for word, and a unit of the writer's you deleted is not put back. A unit of yours that `release` names gives way: the writer's
    unit it was made from takes its place again, and the merge goes on from there. (the merged Markdown, the writer's changes not applied
    because the unit they would change is yours or gone)."""
    lat, bef, nw = md_units(latest), md_units(before), md_units(new)
    bef_keys = [norm(u["text"]) for u in bef]
    for r in release:
        at = next((i for i, u in enumerate(lat) if norm(u["text"]) == norm(r["text"])), None)
        if at is None:
            continue
        present = {norm(u["text"]) for u in lat}
        gone = [u for u in bef if norm(u["text"]) not in present and u["kind"] == lat[at]["kind"]]
        best = max(gone, key=lambda u: difflib.SequenceMatcher(None, norm(u["text"]).split(), norm(r["text"]).split()).ratio(), default=None)
        if best is not None:
            lat[at] = dict(best)
        else:
            del lat[at]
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
    put, drop, skipped = {}, set(), []
    sm = difflib.SequenceMatcher(None, bef_keys, [norm(u["text"]) for u in nw], autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        here = [pos[i] for i in range(i1, i2) if i in pos]
        if tag in ("replace", "delete"):
            if not here and tag == "replace":
                skipped += [norm(bef[i]["text"])[:60] for i in range(i1, i2)]
                continue
            drop.update(here)
            if tag == "replace":
                put.setdefault(("at", here[0]), []).extend(nw[j1:j2])
            continue
        anchor = pos.get(i1 - 1)
        if anchor is not None:
            put.setdefault(("after", anchor), []).extend(nw[j1:j2])
        elif i1 in pos:
            put.setdefault(("before", pos[i1]), []).extend(nw[j1:j2])
        else:
            put.setdefault(("after", len(lat) - 1), []).extend(nw[j1:j2])
    merged = []
    for i, u in enumerate(lat):
        merged += put.get(("before", i), [])
        merged += put.get(("at", i), [])
        if i not in drop:
            merged.append(u)
        merged += put.get(("after", i), [])
    if not lat:
        merged = nw
    return units_md(merged), skipped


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
    """Every sentence of the draft that credits a work, checked against the passage it relies on: with --list, the sentences to check are
    written; with --file, the writer's answers are held to the library (the passage is the work's and holds, a number credited to it
    is in it, the sentence and the passage share words, and the writer judged that it supports the sentence)."""
    out, m, model = manuscript_of(study, a)
    draft = out / "draft.md"
    if not draft.is_file() or not (out / FACTS_FILE).is_file():
        raise Refused("there is no draft to check: write it first (`sf.py paper-draft --words`)")
    facts = yaml.safe_load((out / FACTS_FILE).read_text()) or {}
    entries = [e for e in study_library(study) if (e.get("retraction") or {}).get("status") != RETRACTED]
    md = draft.read_text(errors="replace")
    found = citing_sentences(md, tool_texts(facts), entries)
    by_id = {e["id"]: e for e in entries}
    if getattr(a, "list", False) or not getattr(a, "file", None):
        rows = [{"sentence": s, "sha256": sha_text(s), "section": sec, "works": ids,
                 "passages_available": {i: [x.get("at") for x in by_id[i].get("passages") or []] for i in ids},
                 "relies_on": {i: "" for i in ids}, "supports": "", "why": ""} for sec, s, ids in found]
        (out / CITATIONS_FILE).write_text("# Each sentence of the draft that credits a work. For each work it cites, name the passage it relies on\n"
                                          "# (relies_on: <id>: <the passage's place>), say whether the passage supports it (supports: yes or no) and why,\n"
                                          "# in a few words. Then run `sf.py manuscript check-citations --file` with this file.\n"
                                          + yaml.safe_dump({"sentences": rows}, sort_keys=False, allow_unicode=True, width=120))
        print(f"{len(rows)} sentence(s) credit a work: {out / CITATIONS_FILE} lists them, with the passages each work holds. Read each passage, "
              "fill in what each sentence relies on, and check them with --file.")
        return
    try:
        given = yaml.safe_load(Path(a.file).read_text()) or {}
    except (OSError, yaml.YAMLError) as e:
        raise Refused(f"the citation checks {a.file} cannot be read as YAML ({' '.join(str(e).split())[:100]})")
    answers = {str(r.get("sha256")): r for r in given.get("sentences") or [] if isinstance(r, dict)}
    tokens = fact_numbers(facts)
    p, done = [], []
    for sec, s, ids in found:
        r = answers.get(sha_text(s))
        if not r:
            p.append(f"\"{s[:70]}\" ({sec}) is not checked: every sentence that credits a work is checked against its passage")
            continue
        relies = r.get("relies_on") if isinstance(r.get("relies_on"), dict) else {}
        texts = []
        for i in ids:
            at = relies.get(i)
            here = [x for x in by_id[i].get("passages") or [] if x.get("at") == at]  # every passage at the place named
            psg = here[0] if here else None
            if psg is None:
                p.append(f"\"{s[:60]}\" cites {i} and names no passage of it (" + (", ".join(x["at"] for x in by_id[i].get("passages") or [])
                                                                                 or "it holds none: add one with `sf.py library passage`") + ")")
                continue
            p += [f"\"{s[:60]}\": {q}" for q in passage_problems({**by_id[i], "passages": here})]
            texts += [x.get("text") or "" for x in here]
        if not texts:
            continue
        if str(r.get("supports")).lower() not in ("yes", "no") or len(str(r.get("why") or "").split()) < 3:
            p.append(f"\"{s[:60]}\": say whether the passage supports it (supports: yes or no) and why, in a few words")
            continue
        if str(r["supports"]).lower() == "no":
            p.append(f"\"{s[:60]}\" credits its work with what the passage does not say ({' '.join(str(r['why']).split())}): rewrite the sentence")
            continue
        body = strip_citations(s, entries)
        own = [t.group(0) for t in PAGE_NUMBER.finditer(body) if not number_backed(t.group(0), tokens)]
        loose = [t for t in own if not any(number_in_passage(t.lstrip("-−"), x) for x in texts)]
        if loose:
            p.append(f"\"{s[:60]}\" credits the work with {', '.join(loose)}, which neither its passage nor the fact sheet holds")
        shared = {w for w in plain_tokens(body) if len(w) >= 5 and w not in STOP_WORDS} & {w for x in texts for w in plain_tokens(x)}
        if not shared and not own:
            p.append(f"\"{s[:60]}\" and the passage it names share no word: is it the passage the sentence relies on?")
        done.append({"sha256": sha_text(s), "works": ids, "relies_on": {i: relies.get(i) for i in ids}, "supports": "yes",
                     "why": " ".join(str(r["why"]).split())})
    if p:
        raise Refused("the citations do not all hold to their passages: " + "; ".join(p) + ". Nothing was recorded")
    m.append(a.by, model, "citations.checked", {"draft_sha": sha_file(draft), "sentences": done})
    print(f"{len(done)} sentence(s) that credit a work checked against the passage each relies on, and recorded in the manuscript log.")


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
    statement = ai_use_from(prov, (writer or {}).get("by", "")[6:] or None, (writer or {}).get("model"))
    rows = [f"| {' '.join(p['text'].split()[:10])}... | {p['section']} | {p['origin']} | "
            + (p.get("author") or p.get("by") or "") + f" | {str(p.get('at') or '')[:16]} | " + ", ".join(p.get("facts") or []) + " |" for p in prov["paragraphs"]]
    rows += [f"| {' '.join(c['sentence'].split()[:10])}... | {c['section']} | {FROM_A_WORK} | {', '.join(c['works'])} | | "
             + (", ".join(f"{k} {v}" for k, v in (c["passages"] or {}).items()) or "passage not yet checked") + " |" for c in prov["sentences"]]
    (out / PROVENANCE_FILE).write_text("# Where each paragraph of the draft came from\n\nWorked out by `sf.py manuscript revise` from the differences "
                                       "between versions of draft.md (the writer's, kept by the tool; yours, from git). Nobody tags anything by hand.\n\n"
                                       "| Opens with | Section | Origin | Who | When | Facts or passages |\n|---|---|---|---|---|---|\n"
                                       + "\n".join(rows) + f"\n\n## The AI-use statement these give\n\n{statement}\n")
    m.append(a.by, model, "provenance", {"draft_sha": sha_file(out / "draft.md"), "counts": prov["counts"], "cites": len(prov["sentences"]),
                                         "checked": prov["checked"], "paragraphs": [{k: p.get(k) for k in ("sha256", "section", "origin", "author", "by", "at", "facts")}
                                                                                     for p in prov["paragraphs"]]})
    yours = [p for p in prov["paragraphs"] if p["origin"] in (YOURS, EDITED)]
    print(f"{len(found)} version(s) of yours found in git and recorded. Of {len(prov['paragraphs'])} paragraphs: "
          + ", ".join(f"{v} {k}" for k, v in prov["counts"].items()) + f"; {len(prov['sentences'])} sentence(s) credit a work, {prov['checked']} "
          f"checked against their passages. {len(yours)} paragraph(s) are yours, and the writer changes none of them without asking you. "
          f"The origins are in {out / PROVENANCE_FILE}; the AI-use statement is written from them at the next draft.")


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
     "revise": manuscript_revise, "check-log": manuscript_check_log}[a.what](study, a)


def build_manuscript_parser(p, by_help: str, settings_set: tuple) -> None:
    """`sf.py manuscript place|figures|draw|check-citations|revise|check-log`, under the parser sf.py made for `manuscript`."""
    msub = p.add_subparsers(dest="what", required=True, metavar="<place|figures|draw|check-citations|revise|check-log>")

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
    q = msub.add_parser("check-log", allow_abbrev=False, description="the manuscript log checked: every line chained by hash")
    common_args(q, acts=False)


# ---- the analyst's hand-off ---------------------------------------------------------------------------------------------------------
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
                asked[d.get("id")] = " ".join(str(d.get("question") or "").split())
            elif e["kind"] == "judgement.answered":
                out.append({"kind": "a judgement call", "question": asked.get(d.get("call")), "chose": d.get("chose"),
                            "in_their_words": " ".join(str(d.get("in_words") or "").split())})
            elif e["kind"] == "early.answered":
                out.append({"kind": "an early answer", "question": " ".join(str(d.get("question") or "").split()),
                            "in_their_words": " ".join(str(d.get("in_words") or "").split())})
            elif e["kind"] == "decision.recorded":
                out.append({"kind": "the decision to test it", "chose": d.get("answer"), "in_their_words": " ".join(str(d.get("in_words") or "").split())})
    return out
