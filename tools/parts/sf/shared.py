# Part of tools/sf.py: what explore.py uses too: the fit note, the overclaiming check, the contribution statement, notes. Not a tool and not a module of its own: sf.py runs this file from its source
# text in its own globals at the place it stood (`_part("shared")`), so every name here is the tool's and the tool's are its.

# ---- the fit note: how well a question suits agents, written at intake ----------
FIT_KEYS = {"answer_is": ("exact", "checkable", "a judgement"), "data_at_hand": ("yes", "partly", "no"),
            "mostly": ("computation", "reading", "judgement"), "person_must_supply": None,
            "verdict": ("good-fit", "fit-with-a-person-steering", "poor-fit"), "why": None, "taste_needed": None,
            "model_may_already_know": None}  # one plain sentence: what the model may know of the data and the question from training
FIT_WORK_STARTED = ("analysis.run", "test.run", "dry-run.run")  # a fit note is written before any of these


def fit_words(fit):
    """A fit note as words: YAML reads an unquoted yes or no as true or false, and the note means the word."""
    if not isinstance(fit, dict):
        return fit
    return {k: ({True: "yes", False: "no"}[v] if isinstance(v, bool) and k == "data_at_hand" else v) for k, v in fit.items()}


def fit_problems(fit) -> list:
    """Why a fit note is not complete, in words. It is advice to a person: these are the parts it must have, and nothing more."""
    fit = fit_words(fit)
    if not isinstance(fit, dict):
        return ["a fit note is a mapping with the keys " + ", ".join(FIT_KEYS)]
    p = [f"`{k}` is missing" for k in FIT_KEYS if k not in fit] + [f"`{k}` is not a key of a fit note" for k in fit if k not in FIT_KEYS]
    for k, allowed in FIT_KEYS.items():
        if k not in fit:
            continue
        if allowed and fit[k] not in allowed:
            p.append(f"`{k}` is one of {', '.join(allowed)}")
        elif not allowed and (not isinstance(fit[k], str) or len(fit[k].split()) < 3):
            p.append(f"`{k}` is a sentence, in words")
    if isinstance(fit.get("model_may_already_know"), str) and not one_plain_sentence(fit["model_may_already_know"]):
        p.append("`model_may_already_know` is one plain sentence (five words or more, one full stop at its end): what the model may "
                 "already know about this data and this question from its training")
    return p


def one_plain_sentence(text) -> bool:
    """Five words or more, and no sentence ends before the last: one plain sentence."""
    t = " ".join(str(text or "").split())
    return len(t.split()) >= 5 and not re.search(r"[.!?]\s+[A-Z]", t)


def record_fit(log_owner, ev: list, by: str, file: str) -> dict:
    """Read a fit note, check it, and return what the event records. The note blocks nothing; it is refused only when it is
    incomplete or late (once work has started it is no longer a note at intake)."""
    started = [e for e in ev if e["kind"] in FIT_WORK_STARTED]
    if started:
        raise Refused(f"work has started ({started[0]['kind']} at event {started[0]['seq']}): a fit note is written at intake, before the first "
                      "analysis or test. It is advice to the person and never blocks the work, so the work goes on without it")
    try:
        fit = fit_words(yaml.safe_load(Path(file).read_text()))
    except (OSError, yaml.YAMLError) as e:
        raise Refused(f"the fit note cannot be read as YAML ({e})")
    problems = fit_problems(fit)
    if problems:
        raise Refused("the fit note is not complete: " + "; ".join(problems))
    seeded = seeded_papers()  # factory version 0.55.0: your own works in your library, named whether or not the note names them
    return {**{k: " ".join(str(fit[k]).split()) for k in FIT_KEYS}, **({"seeded_papers": seeded} if seeded else {}),
            "file_sha256": sha_file(Path(file)), "is": "advice to the person from intake; it blocks nothing"}


def fit_in_words(e: dict | None) -> list:
    if not e:
        return ["No fit note was written at intake: nothing records how well the question suits agents or what it needs from a person."]
    d = e["data"]
    why = " ".join(str(d["why"]).split())
    why = why if not why or why[-1] in ".!?" else why + "."  # ended, so the next sentence does not run on from it (0.48.1)
    return [f"**{common.fit_label(d['verdict'])}**, noted by {e['actor']}" + (f" (model {e['model']} as declared)" if e.get("model") else "") + f": {why}",
            f"The answer is {d['answer_is']}; the data is at hand: {d['data_at_hand']}; the work is mostly {d['mostly']}.",
            f"What a person has to supply: {d['person_must_supply']}", f"The taste or expertise the work will need from a person: {d['taste_needed']}",
            *([f"What the model may already know from training: {d['model_may_already_know']}" + seeded_in_words(d)] if d.get("model_may_already_know") else
              ["What the model may already know from training: the note does not say (written before factory version 0.46.0)." + seeded_in_words(d)]),
            "This is advice from intake; it blocked nothing."]


def seeded_in_words(d: dict) -> str:
    """The fit note's line on what the model may already know names your own works seeded in your library (factory version 0.55.0)."""
    if not d.get("seeded_papers"):
        return ""
    return (" Your own works, seeded in your library, which a model may have read if they are published: " + "; ".join(d["seeded_papers"]) + ".")


def cmd_fit(study: Study, a) -> None:
    """The coordinating agent's fit note at intake: how well the question suits agents, a verdict, and what it needs from a person."""
    study.check_actor(a.by)
    ev = study.events()
    if not ev:
        raise Refused("the study is not started; start it with the request, then write the fit note before the first test")
    data = record_fit(study, ev, a.by, a.file)
    study.append(a.by, "fit.noted", data)
    print("fit note recorded (advice, it blocks nothing): " + " ".join(fit_in_words(study.last("fit.noted"))[:1]))


# ---- the overclaiming check: words that claim more than the work can show ----------
UNCERTAINTY_KEYS = ("se", "stderr", "standard_error", "sd", "sigma", "uncertainty", "half_width")
DECIMAL = re.compile(r"(?<![\d.])\d+\.\d+(?!\d|\.\d)")  # a full stop after a number ends the sentence, not the number
PLUS_MINUS = re.compile(r"(?<![\d.])(\d+\.\d+)\s*(?:±|\+/-|\+-)\s*(\d+(?:\.\d+)?)(?!\d|\.\d)")
TOOL_SECTION = "## Who did what, from the logs"  # what the tool adds to a finding: its own words, not the author's


def overclaiming_listing(factory: Path, applies_to: str) -> tuple:
    """(the scorer's name, its list of phrases) for the overclaiming check that applies to a study or an exploratory study; (None, None)
    when the factory has none. The list is the factory's own file, which people may edit."""
    for f in sorted((Path(factory) / "scorers").glob("*/scorer.md")):
        try:
            fm = definition_tool().front_matter(f.read_text())[0]
        except (OSError, ValueError, yaml.YAMLError):
            continue
        if fm.get("check") == "overclaiming" and fm.get("applies_to", "study") == applies_to and fm.get("phrases"):
            try:
                return f.parent.name, yaml.safe_load((Path(factory) / "scorers" / str(fm["phrases"])).read_text()) or {}
            except (OSError, yaml.YAMLError):
                raise Refused(f"the overclaiming check {f.parent.name} names a list of phrases that cannot be read: run check_factory.py")
    return None, None


def decimals(number: str) -> int:
    return len(number.partition(".")[2])


def allowed_decimals(u: float, beyond: int) -> int:
    return max(0, -math.floor(math.log10(abs(u)))) + beyond if u else 99


def with_uncertainty(obj, out=None) -> list:
    """(value, uncertainty) for every number an output record gives beside an interval or an uncertainty, all the way down."""
    out = [] if out is None else out
    if isinstance(obj, dict):
        u = next((float(obj[k]) for k in UNCERTAINTY_KEYS if is_num(obj.get(k)) and float(obj[k]) > 0), None)
        if u is None and is_num(obj.get("ci_low")) and is_num(obj.get("ci_high")) and obj["ci_high"] > obj["ci_low"]:
            u = (float(obj["ci_high"]) - float(obj["ci_low"])) / 2
        if u is not None:
            out += [(float(v), u) for k, v in obj.items() if is_num(v) and k not in UNCERTAINTY_KEYS]
        for v in obj.values():
            with_uncertainty(v, out)
    elif isinstance(obj, list):
        for v in obj:
            with_uncertainty(v, out)
    return out


STANDINGS_SAID = (CONFIRMED_NO_KERNEL, CONFIRMED_HERE, MERGE_FOUND, TOLD, APPROVED_CHECKED, PRACTICE)  # the tool's own words for an act's standing


def without_factory_terms(line: str, listing: dict) -> str:
    """The line with the factory's own terms blanked out, longest first, so that the check never suggests against a word inside
    one: the standings of an act, and the words the factory lists as its own (verdict words as a plan defines them)."""
    terms = sorted({*STANDINGS_SAID, *[str(t) for t in (listing or {}).get("factory_terms") or []]}, key=len, reverse=True)
    for t in terms:
        line = re.sub(re.escape(t), lambda m: " " * len(m.group(0)), line, flags=re.I)
    return line


def overclaiming_flags(text: str, listing: dict, supported: bool, what: str, output_records: tuple = ()) -> list:
    """Every phrase of the list in the text, and every number stated more finely than its uncertainty supports, each with the
    line it stands on and plainer words to put in its place: [{what, line, phrase, why, suggest, blocks}]. Words inside the
    factory's own terms are never taken. Only a claim of confirmation where the registered rules did not give `supported` blocks
    (and only where a caller says so: the attach of a finding); everything else is a suggestion."""
    out, beyond = [], int(((listing or {}).get("precision") or {}).get("digits_beyond_uncertainty") or 1)
    pairs = [pv for r in output_records for pv in with_uncertainty(r)]
    for n, line in enumerate(text.splitlines(), 1):
        if line.strip() == TOOL_SECTION:
            break
        read = without_factory_terms(line, listing)
        for ph in (listing or {}).get("phrases") or []:
            m = re.search(r"\b(?:" + str(ph["pattern"]) + r")\b", read, re.I)
            if not m or (ph.get("when") == "not-supported" and supported) or (ph.get("unless") and re.search(str(ph["unless"]), read, re.I)):
                continue
            out.append({"what": what, "line": n, "phrase": m.group(0), "why": ph["why"], "suggest": ph.get("suggest"),
                        "blocks": ph.get("when") == "not-supported"})
        for m in PLUS_MINUS.finditer(line):
            keep = allowed_decimals(float(m.group(2)), beyond)
            if decimals(m.group(1)) > keep:
                out.append({"what": what, "line": n, "phrase": m.group(0), "blocks": False,
                            "why": f"stated to {decimals(m.group(1))} decimals beside an uncertainty of {m.group(2)}, which supports {keep}",
                            "suggest": f"{float(m.group(1)):.{keep}f} ± {m.group(2)}"})
        for m in DECIMAL.finditer(line):
            t = m.group(0)
            for v, u in pairs:
                if abs(float(t) - v) <= 0.5 * 10 ** -decimals(t) + 1e-12 and decimals(t) > allowed_decimals(u, beyond):
                    out.append({"what": what, "line": n, "phrase": t, "blocks": False,
                                "why": f"stated to {decimals(t)} decimals; the output record's uncertainty beside it ({u:.3g}) supports {allowed_decimals(u, beyond)}",
                                "suggest": f"{float(t):.{allowed_decimals(u, beyond)}f}"})
                    break
    return out


def flags_in_words(flags: list) -> list:
    return [f"{f['what']}, line {f['line']}: `{f['phrase']}`: {f['why']}" + (f"; plainer: {f['suggest']}" if f.get("suggest") else "")
            for f in flags]


def study_overclaiming(study: Study, factory: Path, ev: list | None = None) -> dict | None:
    """The overclaiming check of a study: the finding in force and the reviews after the unblinding. None when the factory has no
    such check; `pending` when there is no finding yet."""
    name, listing = overclaiming_listing(factory, "study")
    if not name:
        return None
    ev = study.events() if ev is None else ev
    att = attached_finding(ev)
    if not att:
        return {"scorer": name, "result": "pending", "flags": []}
    finished = [e for e in ev if e["kind"] == "unblinding.finished"]
    try:
        primary = [r["id"] for r in items_of(study.plan()) if r.get("role", "secondary") == "primary"]
    except (Refused, KeyError, TypeError):
        primary = []
    outcomes = finished[-1]["data"].get("outcomes") or {} if finished else {}
    supported = bool(primary) and all(outcomes.get(r) == "supported" for r in primary)
    output_records = []
    with contextlib.suppress(OSError, ValueError, KeyError):
        output_records.append(json.loads((study.d / finished[-1]["data"]["output_record"]).read_text()))
    flags = overclaiming_flags((study.d / att["data"]["file"]).read_text(errors="replace"), listing, supported, att["data"]["file"], tuple(output_records))
    for e in ev:
        if e["kind"] == "review.verdict" and e["seq"] > att["seq"] and (study.d / e["data"]["file"]).is_file():
            flags += overclaiming_flags((study.d / e["data"]["file"]).read_text(errors="replace"), listing, supported, e["data"]["file"], tuple(output_records))
    return {"scorer": name, "result": "warn" if flags else "pass", "flags": flags, "supported": supported}


# ---- who did each step: a contribution statement drawn from the logs ----------
WORK = (  # (the kind of work, in words; the kinds of event that are that work)
    ("asking the question", ("study.started", "exploration.started")),
    ("the fit note at intake", ("fit.noted",)),
    ("choosing the held-out data", ("held-out-data.proposed",)),
    ("exploring", ("knowledge.listed", "knowledge.read", "analysis.run", "analysis.refused", "choice.recorded", "preliminary-result.recorded", "preliminary-result.corrected")),
    ("planning the method and its simulation study", ("test.run", "dry-run.run", "held-out.changed")),
    ("reviewing", ("review.verdict",)),
    ("deciding whether it is worth testing", ("decision.asked", "decision.recorded")),
    ("coordinating", ("reviewer.named", "handed.over", "registration.requested", "sign-off.requested", "exploration.ended", "study.closed")),
    ("registering the plan", ("registration.recorded",)),
    ("unblinding the held-out data", ("unblinding.started", "unblinding.finished", "retry.recorded")),
    ("writing the finding", ("finding.attached",)),
    ("signing off", ("sign-off.recorded",)),
    ("raising notes and drafting knowledge", ("note.raised", "note.resolved")),
    ("asking the platform", ("act.verification", "decision.verification")),
)
LOG_CANNOT_SHOW = ("What the logs cannot show. They record who wrote each event and nothing else: the thinking that left no event (choosing "
                   "the problem, the conversations, what was read outside the tools, a person steering an agent in its chat) is not in them. "
                   "An agent's model is the name its caller declared, and nothing checks it. A person's name typed at a command line (practice) "
                   "shows nothing about who acted; an act on the platform names the accounts the platform confirmed when asked now, and names a "
                   "tool was handed are shown as handed, with their standing.")


def who_in_words(e: dict, roles: tuple, live: dict | None = None) -> str:
    """An event's actor as a reader of a paper would want it: a person by the account the platform confirmed when asked now,
    names a tool was handed as handed (with the standing they have), or an agent by its role and the model it declared."""
    actor, d = str(e["actor"]), e.get("data") or {}
    answer = (live or {}).get(e.get("hash")) if e.get("hash") else None
    if e.get("kind") in ("act.verification", "decision.verification"):
        base = (f"{actor} (an AI agent, model {e.get('model') or 'not recorded'} as declared)" if actor.startswith("agent:") else
                f"{actor} (a person, by the name typed)" if actor.startswith("human:") else f"{actor} (the name the job runs under)")
        return base + ", asking the platform: a note of what was asked and when, which proves nothing by itself"
    if actor.startswith("platform:"):
        if d.get("comment"):  # a decision a factory before 0.41.0 took as a comment; nothing asks about it now
            return f"{d['comment']['author']} (an account on {actor[9:]}, by a comment as the job was handed it; standing: comment recorded, person not verified)"
        if counts(answer):
            people = [p.get("login") for p in (answer.get("told") or {}).get("approved_by") or []]
            return (", ".join(people) or "nobody named") + f" (accounts on {actor[9:]}, by approving a pull request, confirmed by the platform asked now)"
        people = ((d.get("merge") or {}).get("people") or {}).get("approved") or []
        return ("names handed to the tool with the merge: " + (", ".join(people) or "none") + f" (said to be accounts on {actor[9:]} that approved "
                f"a pull request; not confirmed by the platform; standing: {MERGE_FOUND})")
    if d.get("route") == TOLD_ROUTE and d.get("told_by"):
        return (f"{d['told_by']} (a person, by the name given to the agent, which recorded their words; standing: {TOLD}, checked by "
                f"nothing), told to {actor}")
    if actor.startswith("agent:"):
        name = actor[6:]
        role = next((r for r in roles if name == r or name.startswith((r + "-", r + "_"))), None)
        return f"{actor} (an AI agent{', the ' + role + ' role' if role else ''}, model {e.get('model') or 'not recorded'} as declared)"
    if d.get("route") == "local":  # an act made on this machine, outside the agent's sandbox: not a typed name (0.48.1)
        return f"{actor} (a person, by an act recorded as made on this machine outside the agent's sandbox, which nobody else has verified)"
    return f"{actor} (a person, by the name typed)"


def contribution(logs: list, roles: tuple, extra: list | None = None, live: dict | None = None) -> dict:
    """{"rows": [{work, who, events}], "paragraph": words, "cannot_show": words} from one or more logs, each (what, events).
    `extra` are events that are not in a log but name who did a step (the proposal of the held-out data). `live` maps an
    event's hash to the platform's answer about it asked now: only such an answer names a person as confirmed."""
    events = [e for _what, ev in logs for e in ev] + list(extra or [])
    rows = []
    for work, kinds in WORK:
        count_by = {}
        for e in events:
            if e["kind"] in kinds and not (e["kind"] == "note.resolved" and work != "raising notes and drafting knowledge"):
                who = who_in_words(e, roles, live)
                count_by[who] = count_by.get(who, 0) + 1
        rows.append({"work": work, "who": [{"actor": w, "events": n} for w, n in count_by.items()]})
    started = next((e for e in events if e["kind"] in ("study.started", "exploration.started")), None)
    asked = (started or {}).get("data", {}).get("asked_by") if started else None
    said = []
    for r in rows:
        if r["who"]:
            said.append(f"{r['work']}: " + "; ".join(f"{w['actor']}, {w['events']} event{'s' if w['events'] != 1 else ''}" for w in r["who"]))
    para = ("Contributions, from the logs. " + (f"The question was asked by {asked}. " if asked else
                                               "The request names nobody as having asked; the logs show who started the work. ")
            + ". ".join(x[0].upper() + x[1:] for x in said) + ". "
            + "Steps with no event yet: " + (", ".join(r["work"] for r in rows if not r["who"]) or "none") + ".")
    return {"rows": rows, "paragraph": para, "cannot_show": LOG_CANNOT_SHOW, "logs": [w for w, _ in logs]}


def contribution_lines(c: dict, title: str) -> list:
    out = [f"# Who did what: {title}", "", c["paragraph"], "", "| Kind of work | Who, as the log records them | Events |", "|---|---|---|"]
    for r in c["rows"]:
        for w in r["who"] or [{"actor": "no event yet", "events": 0}]:
            out.append(f"| {r['work']} | {w['actor']} | {w['events']} |")
    return out + ["", c["cannot_show"], "", "Drawn from: " + ", ".join(c["logs"]) + ".", ""]


def roles_of(factory: Path) -> tuple:
    return tuple(sorted((p.name for p in (Path(factory) / "agents").iterdir() if (p / "agent.md").is_file()), key=len, reverse=True)) \
        if (Path(factory) / "agents").is_dir() else ()


def exploration_log_of(study: Study, ev: list):
    """The log of the exploratory study a study was handed over from, as its start recorded it, or None."""
    start = next((e for e in ev if e["kind"] == "study.started"), None)
    came = (start or {}).get("data", {}).get("from_exploration") if start else None
    if not came:
        return None
    log = Path(os.path.normpath(study.d / came["path_from_study"])) / "exploration-log.jsonl"
    return (f"the exploratory study {came['id']}", Study._parse(log.read_text())) if log.is_file() else None


def held_out_data_event(proposal: dict | None) -> list:
    who = ((proposal or {}).get("proposed") or {})
    return [{"kind": "held-out-data.proposed", "actor": who["by"], "model": who.get("model"), "data": {}}] if who.get("by") else []


def study_contribution(study: Study, factory: Path) -> dict:
    ev = study.events()
    logs = [(f"the study {study.d.name}", ev)]
    live = {e["hash"]: v for e, v in ((e, ask_now(study, ev, e, "registration" if e["kind"] == "registration.recorded" else "sign-off", factory))
                                      for e in ev if e["kind"] in ACTS_BY_PEOPLE) if v}
    x = exploration_log_of(study, ev)
    if x:
        logs.insert(0, x)
    extra = []
    try:
        fresh = held_out_data_of(study, study.plan())
        extra = held_out_data_event(fresh["proposal"]) if fresh else []
    except Refused:
        pass
    return contribution(logs, roles_of(factory), extra, live)


def cmd_contribution(study: Study, a) -> None:
    """Write who did each step of this study (and of the exploratory study it came from), drawn from the logs, as contribution.md
    and contribution.json in the study: a paragraph a scientist can paste into a paper, and what the logs cannot show."""
    c = study_contribution(study, Path(getattr(a, "factory", None) or FACTORY))
    lines = contribution_lines(c, study.d.name)
    if not getattr(a, "print_only", False):  # --print-only: the same statement, and no file written (the factory server's read tool)
        (study.d / "contribution.md").write_text("\n".join(lines))
        (study.d / "contribution.json").write_text(json.dumps(c, indent=1) + "\n")
    print("\n".join(lines))


# ---- notes: what the work saw that the knowledge should hear, for a study and an exploratory study alike ----------
# A note is raised by the work, listed for the curating agent and resolved: drafted (a page at status draft in the queue,
# or a pull request a person merges), linked (to the page or change that already says it) or declined, with the reason. A
# note is never deleted: the log keeps its words, and its resolution is one more event, made once.
NOTE_KINDS = ("missing", "wrong", "stale", "contradiction", "method", "dead-end")
NOTE_DISPOSITIONS = ("drafted", "linked", "declined")
NOTE_ROUTES = {"missing": "draft the page at status draft in the queue of drafts; a person decides whether it joins the wiki",
               "wrong": "amend the named page by pull request; a signed page keeps its sign-off only once the responsible scientist signs it again",
               "stale": "check the named page against its source again and move its stale_after",
               "contradiction": "open a responsible scientist review; never resolve by editing either side",
               "method": "amend the recipe or the computation by pull request with the simulation study evidence attached; a signed "
                         "recipe stays stable and owes a sign-off",
               "dead-end": "draft a dead-end page: the attempt, the failure, and what would reopen it"}
NOTE_OPTIONS = ((["--kind"], {"required": True, "help": ", ".join(NOTE_KINDS)}), (["--about"], {"required": True, "help": "what the note is about: a page, a field, a step"}),
                (["--text"], {"required": True, "help": "what was seen, in words"}),
                (["--evidence"], {"default": None, "help": "a file that shows it, by a path inside the study's or exploratory study's own folder (no `..`, not absolute, no link); it must exist"}))
RESOLVE_OPTIONS = ((["--note"], {"required": True, "help": "the note's id, such as NOTE-001"}),
                   (["--disposition"], {"required": True, "help": ", ".join(NOTE_DISPOSITIONS)}),
                   (["--ref"], {"default": None, "help": "for drafted: the draft's path in the queue or the pull request; for linked: the page's "
                                                         "path below the wiki or the change that already says it"}),
                   (["--comment"], {"default": None, "help": "for declined: why; for a linked note about a stale or wrong signed page: what "
                                                             "the responsible scientist should do"}))


def open_notes(ev: list) -> list:
    """The `note.raised` events of a log that no `note.resolved` answers, in order."""
    done = {e["data"]["id"] for e in ev if e["kind"] == "note.resolved"}
    return [e for e in ev if e["kind"] == "note.raised" and e["data"]["id"] not in done]


def json_file(p: Path, obj: dict) -> str:
    """Write a JSON file of a study's and return its checksum."""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1) + "\n")
    return sha_file(p)


def evidence_file(work: Study, given: str) -> Path:
    """A note's evidence: a plain file inside the work's own folder, by a path from that folder. A path that leaves it (`..`, an
    absolute path) or passes through a link, to a file or a folder, is refused (A7-06), as is one that is not a file."""
    rel = Path(str(given))
    if not str(given).strip() or rel.is_absolute() or ".." in rel.parts:
        raise Refused(f"the evidence {given} is not a path inside the work's own folder: a note's evidence is a file of the study or "
                      "exploratory study, named by a path from its folder, with no `..` and not absolute")
    q = work.d
    for part in rel.parts:
        q = q / part
        if q.is_symlink():
            raise Refused(f"the evidence {given} passes through a link ({q.relative_to(work.d).as_posix()}): a note's evidence is a plain "
                          "file of the work's own folder, never a link out of it")
    if not q.is_file() or not q.resolve().is_relative_to(work.d.resolve()):
        raise Refused(f"the evidence file {given} does not exist in the work's own folder (paths are read from the folder of the study "
                      "or exploratory study)")
    return work.d / rel


def raise_note(work: Study, ev: list, a, append, write=json_file, extra: dict | None = None) -> dict:
    """Raise a note in a study or an exploratory study: one of the kinds, numbered by the log, its evidence a file by checksum, read
    from the work's own folder. The note's file is written first and the log's event keeps its words and the file's checksum,
    so a file that is lost or changed loses nothing; when the log refuses the event, the file goes too. `append(actor, kind,
    data)` writes the work's log and `write(path, obj)` its files."""
    if a.kind not in NOTE_KINDS:
        raise Refused(f"kind is one of {NOTE_KINDS}")
    nid = f"NOTE-{sum(1 for e in ev if e['kind'] == 'note.raised') + 1:03d}"
    evidence = None
    if a.evidence:
        f = evidence_file(work, a.evidence)
        evidence = {"path": f.relative_to(work.d).as_posix(), "sha256": sha_file(f)}
    fp = work.d / "notes" / f"{nid}.json"
    if fp.exists():
        raise Refused(f"{fp.name} already exists and is not in the log")
    note = {"id": nid, "at": now(), "by": a.by, "kind": a.kind, "about": a.about, "text": a.text, "evidence": evidence, "status": "open",
            **(extra or {})}
    sha = write(fp, note)
    try:
        append(a.by, "note.raised", {"id": nid, "kind": a.kind, "about": a.about, "text": a.text, "evidence": evidence, "sha": sha})
    except Refused:
        fp.unlink(missing_ok=True)
        raise
    return note


def curation_notes(work: Study, ev: list) -> dict:
    """The open notes of a study or an exploratory study for the curating agent, in the log's words, grouped by what each is about,
    each with where a note of its kind goes. A note whose file is missing, or is not the file the log names, is listed as it
    was raised, and says so."""
    by_subject = {}
    for e in open_notes(ev):
        d = e["data"]
        note = {"id": d["id"], "at": e["at"], "by": e["actor"], "kind": d["kind"], "about": d["about"], "text": d.get("text"),
                "evidence": d.get("evidence"), "route": NOTE_ROUTES.get(d["kind"], "responsible scientist review")}
        if sha_file(work.d / "notes" / f"{d['id']}.json") != d.get("sha"):
            note["restored"] = "the note file is missing or is not the file the log names; these words are the log's copy"
        by_subject.setdefault(str(d["about"]), []).append(note)
    return {"open_notes": sum(len(v) for v in by_subject.values()), "by_subject": by_subject}


def resolve_note(work: Study, ev: list, a, append, where: str, guard=None) -> dict:
    """Resolve an open note of a study or an exploratory study: drafted or linked, naming where it went, or declined, saying why. A
    note is never deleted, and is resolved once. `guard()` is the work's own condition (an exploratory study's notes wait for its
    end), checked once the note is known to be open."""
    if a.disposition not in NOTE_DISPOSITIONS:
        raise Refused(f"the disposition is one of {', '.join(NOTE_DISPOSITIONS)}")
    if a.note not in {e["data"]["id"] for e in open_notes(ev)}:
        raised = any(e["kind"] == "note.raised" and e["data"]["id"] == a.note for e in ev)
        raise Refused(f"{a.note} is not an open note of this {where}: " + ("it is resolved already, and a note is resolved once" if raised
                                                                             else "it was never raised here"))
    if guard:
        guard()
    if a.disposition != "declined" and not str(a.ref or "").strip():
        raise Refused("a drafted or linked note names the draft, the pull request or the page it went to (`--ref`)")
    if a.disposition == "declined" and not str(a.comment or "").strip():
        raise Refused("a declined note says why (`--comment`)")
    return append(a.by, "note.resolved", {"id": a.note, "disposition": a.disposition, "ref": a.ref, "comment": a.comment})


def working_data_problem(holder: Path, given: Path) -> str | None:
    """Why working data named at a start may not be used, or None (factory version 0.47.0): a data file inside the repository that holds the
    work (`holder`), where the factory forbids it (tools/check_factory.py, rule D1), outside the places data may be there (the
    shipped examples, a test's fixtures folder) and not ignored by git. Said at the start, so it is not found at the close."""
    cf = definition_tool()
    top = git("-C", str(holder), "rev-parse", "--show-toplevel") if Path(holder).is_dir() else None
    if top is None or top.returncode != 0 or not top.stdout.strip():
        return None
    top = Path(top.stdout.strip()).resolve()
    given = Path(given).resolve()
    if not given.is_relative_to(top):
        return None
    for f in ([given] if given.is_file() else sorted(p for p in given.rglob("*") if p.is_file())):
        rel = f.relative_to(top).as_posix()
        parts = rel.split("/")
        if parts[0] in cf.DATA_PLACES or any(x.casefold() in cf.FIXTURE_FOLDERS for x in parts[:-1]) or ".git" in parts:
            continue
        ignored = git("-C", str(top), "check-ignore", "-q", rel)
        if ignored is not None and ignored.returncode == 0:
            continue
        if cf.is_data_name(rel) or f.stat().st_size > cf.DATA_BYTES:
            return (f"`{rel}` is a data file inside the repository ({top}), where the factory allows none, and the validator would "
                    f"say INVALID at the close: {cf.WHERE_DATA_BELONGS}. Move the working data to a folder outside the repository (such as "
                    "one beside it) and name that. Nothing was started")
    return None


def committable_data(study: Study) -> dict:
    """{path from the repository's top: sha256} of each data file in the study that git would commit, by the validator's rule D1 (its
    ending, or over 25 MB), outside the study's held-out data path (factory version 0.49.1). Empty outside a git work tree."""
    cf = definition_tool()
    top = git("-C", str(study.d), "rev-parse", "--show-toplevel") if study.d.is_dir() else None
    if top is None or top.returncode != 0 or not top.stdout.strip():
        return {}
    top = Path(top.stdout.strip()).resolve()
    try:
        held = ((study.plan().get("data") or {}).get("held_out") or {}).get("path")
    except (OSError, ValueError, Refused, yaml.YAMLError, AttributeError):
        held = None
    held = (study.d / held).resolve() if isinstance(held, str) and held.strip() else None
    out = {}
    for f in sorted(q for q in study.d.rglob("*") if q.is_file() and ".git" not in q.parts):
        if held is not None and f.resolve() == held:
            continue
        rel = f.resolve().relative_to(top).as_posix() if f.resolve().is_relative_to(top) else None
        if rel is None or not (cf.is_data_name(rel) or f.stat().st_size > cf.DATA_BYTES):
            continue
        ignored = git("-C", str(top), "check-ignore", "-q", rel)
        if ignored is not None and ignored.returncode == 0:
            continue
        out[rel] = sha_file(f)
    return out


def data_written_problem(study: Study, before: dict) -> str | None:
    """Why a dry run's output may not stand (factory version 0.49.1): it wrote a data file inside the study that git would commit, which
    the validator would find only at the close (INVALID, rule D1). Said when it happens, with the way out."""
    cf = definition_tool()
    now_ = committable_data(study)
    new = [rel for rel, sha in now_.items() if before.get(rel) != sha]
    if not new:
        return None
    top = Path(git("-C", str(study.d), "rev-parse", "--show-toplevel").stdout.strip()).resolve()
    inside = (top / new[0]).relative_to(study.d.resolve())
    line = f"{inside.parent.as_posix()}/*{inside.suffix}" if inside.parent != Path(".") else f"*{inside.suffix}"
    return (f"it wrote {', '.join(f'`{r}`' for r in new[:4])}, a data file inside the repository that git would commit, and the validator "
            f"would say INVALID at the close: {cf.WHERE_DATA_BELONGS}. Ignore it in the study's own .gitignore (for example the line "
            f"`{line}` in {study.d.name}/.gitignore), or write it outside the repository, and run the dry run again")
