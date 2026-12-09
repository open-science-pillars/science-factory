# Part of tools/sf.py: the final outputs of a study (factory version 0.49.0): the result page (RESULT.md, one phone screen) and the notebook
# built on demand after the unblinding; the paper draft is the part paper.py (factory version 0.50.0). Not a tool and not a module of its own: sf.py runs this file from its
# source text in its own globals at the place it stood (`_part("outputs")`), so every name here is the tool's and the tool's are its.

RESULT_FILE = "RESULT.md"
RESULT_KEYS = ("means", "caveats", "sections")  # the plain-words slots the agent writes; everything else on the page is the tool's
STANDS, ESTIMATE_LINE, CAVEATS_HEAD = "**How it stands.**", "**The estimate.**", "**What could change the conclusion.**"
FOOTER = "*Every number on this page is filled from the output record"
PAGE_NUMBER = re.compile(r"(?<![A-Za-z0-9_./-])[-\u2212]?\d+(?:[.,]\d+)?(?![A-Za-z0-9_])")
NOT_INTO_A_COPY = ("study-log.jsonl", "notes", "verdicts", "__pycache__", "registration-request", "sign-off-request", "retry-request")


# ---- the settings in layers (factory version 0.52.0, tools/settings.py) -----------------------------------------------------
SETTINGS_CLI = []  # the command line layer: the `--set KEY=VALUE` words of the command running (main sets them)
SETTINGS_SAID = {}  # the studies told, in this command, that a --set of a frozen setting changes nothing for them
SETTINGS_FROM_REQUEST = {}  # {a study's folder: the science settings of the merged request being recorded}; see record_merged_act


def settings_tool():
    """tools/settings.py, loaded when first asked for (a command that reads no setting never loads it)."""
    return neighbour("settings")


def frozen_settings(study) -> dict | None:
    """The science settings a registered study reads: those its registration froze into the record (`settings` in
    `registration.recorded`), or, while a merged registration is being recorded, those of the request people approved."""
    if study is None:
        return None
    if str(study.d) in SETTINGS_FROM_REQUEST:
        return SETTINGS_FROM_REQUEST[str(study.d)]
    reg = study.last("registration.recorded")
    return ((reg or {}).get("data") or {}).get("settings") or None


def settings_resolved(factory=None, study=None, live: bool = False) -> dict:
    """The settings in force, every layer read for the study repository of `factory` (default: the study's, else this factory's own),
    with a registered study's science settings as frozen at its registration (unless `live`)."""
    st = settings_tool()
    got = st.resolve(Path(factory or getattr(study, "factory", None) or FACTORY), SETTINGS_CLI)
    if live:
        return got
    frozen = frozen_settings(study)
    ignored = sorted(k for k in (frozen or {}).get("values", {}) if any(str(w).split("=", 1)[0].strip() == k for w in SETTINGS_CLI))
    if ignored and not SETTINGS_SAID.get(str(study.d)):
        SETTINGS_SAID[str(study.d)] = True
        print(f"note: --set {', '.join(ignored)} changes nothing for {study.d.name}: its registration froze it", file=sys.stderr)
    return st.in_force(got, frozen)


def settings_values(factory=None, study=None, live: bool = False) -> dict:
    """{key: value} in force; refused, with what is wrong in words, when a layer's file breaks the schema, a key the group fixed, or a floor."""
    try:
        return settings_tool().values_of(settings_resolved(factory, study, live))
    except ValueError as e:
        raise Refused(f"{e}. `uv run tools/sf.py settings` lists every setting and its layer, and `uv run tools/check_factory.py` says the same")


def science_settings(study, factory=None) -> dict:
    """What the registration freezes into the record: every setting that touches the science, as it stands in the layers now (or, while
    a merged registration is recorded, as the approved request froze it), with the layer that set it and the values' checksum."""
    if str(study.d) in SETTINGS_FROM_REQUEST:
        return SETTINGS_FROM_REQUEST[str(study.d)]
    try:
        return settings_tool().freeze(settings_resolved(factory, study, live=True), method_names_of(study))
    except ValueError as e:
        raise Refused(f"{e}. Nothing that touches the science is frozen into a registration from settings that break a rule")


def method_names_of(study) -> list | None:
    """The method's settings the study's plan reads, or None when there is no plan to read."""
    try:
        return study.method_names(study.plan())
    except (Refused, OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def carried_settings_problems(study, manifest: dict, text: str, factory, layers: bool = True) -> list:
    """Why the science settings a registration request carries cannot be frozen, in words (factory version 0.52.0): they must be the
    ones its EVIDENCE.md shows, word for word; within the floors and the group's bounds; each from a layer that gives it here, or from
    one only the writing machine has and that no committed layer above overrides; and, in local mode, where this machine has every
    layer the agent's did, the ones the layers give here. Without `layers` (the settings are the ones the registration froze, 0.62.2)
    only the first, the words EVIDENCE.md shows."""
    if not isinstance(manifest, dict) or manifest.get("act") != "registration" or "settings" not in manifest:
        return []
    carried = manifest.get("settings")
    out = ["the request's science settings: " + q for q in settings_tool().carried_problems(
        carried, settings_resolved(factory, study, live=True), method_names_of(study), full=local_declared(factory))] if layers else []
    if isinstance(carried, dict) and "\n".join(frozen_in_words(carried)) not in str(text):
        out.append("the request's science settings are not the ones its evidence summary shows (EVIDENCE.md): the summary is drawn "
                   "from them, and one of the two was changed")
    return out


def cmd_settings(a) -> int:
    """`sf.py settings`: every setting in force with the layer that set it, or one (`--why KEY`), or all as JSON; with `--study`, a
    registered study's science settings as its registration froze them. Refused, with every problem, when a layer breaks a rule."""
    st = settings_tool()
    study = Study(a.study) if a.study else None
    if study is not None:
        study.factory = a.factory
    got = settings_resolved(a.factory, study)
    if a.json:
        print(json.dumps(st.as_json(got), indent=1, default=str))
        return 2 if got["problems"] else 0
    if got["problems"]:
        raise Refused("the settings break a rule, so none is in force: " + "; ".join(got["problems"][:8]))
    if a.why:
        try:
            lines = st.why(got, a.why)
        except ValueError as e:
            raise Refused(str(e))
    else:
        lines = (["The settings in force, highest layer first: floors, group, command line, study (personal), study, you, then the "
                  "factory's default. A key marked frozen touches the science and is frozen into a study's record at its registration."
                  + (" This study is registered: its science settings are as its registration froze them." if got.get("frozen") else ""), ""]
                 + st.listing(got) + ["", "The files read: " + "; ".join(f"{L['layer']}: {L['file']}" + ("" if L["present"] else " (none)")
                                                                       for L in got["layers"])])
    print("\n".join(lines))
    return 0


def output_settings_of(factory=None) -> dict:
    """The scientist's settings of the final outputs, {result_page: {...}, paper_draft: {...}}, read through the layers."""
    return settings_tool().outputs(settings_values(factory))


def page_needed(plan: dict) -> bool:
    """Whether a study has a result page: a plan with a headline (the estimate and its interval in its units). A system trial has
    none (it checks the factory, and is never signed as a finding), nor has a plan registered before factory version 0.46.0."""
    return headline_of(plan) is not None


def studies_top(study: Study) -> Path:
    """The folder that holds the studies' folder: the repository's top when the studies are in `studies/`."""
    return study.d.parent.parent if study.d.parent.name == "studies" else study.d.parent


def beside_the_studies(study: Study, what: str) -> Path:
    """Where an output that is not part of the study's record goes: `<what>/<STUDY>/` beside the folder that holds the studies
    (the repository's top when the studies are in `studies/`), never inside the study."""
    return studies_top(study) / what / study.d.name


def numbers_of(obj) -> list:
    """Every number in a JSON value, read all the way down (a flag is no number)."""
    if isinstance(obj, bool):
        return []
    if isinstance(obj, (int, float)):
        return [float(obj)] if math.isfinite(float(obj)) else []
    if isinstance(obj, dict):
        return [n for v in obj.values() for n in numbers_of(v)]
    if isinstance(obj, list):
        return [n for v in obj for n in numbers_of(v)]
    return []


def output_record_numbers(study: Study, ev: list, plan: dict) -> set:
    """The numbers the study's output records hold: every output record in output-records/ whose checksum the log records for a run (a test, a dry
    run, an unblinding), and each interval's level as a percentage (95 for 0.95), as the tool writes it."""
    logged = {e["data"].get("output_record_sha") for e in ev if e["kind"] in ("test.run", "dry-run.run", "unblinding.finished")}
    out = set()
    for f in sorted((study.d / "output-records").glob("*.json")) if (study.d / "output-records").is_dir() else []:
        if sha_file(f) in logged:
            with contextlib.suppress(OSError, ValueError):
                out |= set(numbers_of(json.loads(f.read_text())))
    h = headline_of(plan) or {}
    levels = [h.get("level")] + [(x.get("interval") or {}).get("level") for x in items_of(plan)]
    out |= {float(v) * 100 for v in levels if is_num(v)}
    return out


def backed_by(token: str, numbers: set) -> bool:
    """A number as a page gives it is in an output record: a whole number exactly, a decimal as a recorded value rounded to the
    decimals it shows."""
    t = token.replace("\u2212", "-").replace(",", ".")
    dec = len(t.partition(".")[2])
    v = float(t)
    if not dec:
        return any(v == n for n in numbers)
    return any(abs(v - n) <= 0.5 * 10 ** -dec + 1e-12 for n in numbers)


YEAR = re.compile(r"[12]\d{3}")  # a four-digit whole number from 1000 to 2999, unsigned, read as a year
AFTER_VERSION = re.compile(r"\b(?:versions?|releases?|v)\s+(?:\d+(?:\.\d+)*\s*(?:,|and|or|to)\s*)*$", re.I)


def not_a_result(body: str, m) -> bool:
    """A number in the words that does not look like a result (factory version 0.49.1): a year (1000 to 2999, whole and unsigned, with no
    percent sign after it), or a version number (after "version", "versions" or "release", alone or in a list such as 3 and 4)."""
    t = m.group(0)
    if YEAR.fullmatch(t) and not body[m.end():m.end() + 2].lstrip().startswith("%"):
        return True
    return bool(AFTER_VERSION.search(body[max(0, m.start() - 60):m.start()]))


def loose_numbers(text: str, numbers: set) -> list:
    """The numbers of a page that look like results and that no output record holds, in the order they stand: the footer, the tool's
    estimate line (its numbers are the output record's, checked apart) and the links to figures apart; years and version numbers
    are words, not results."""
    body = "\n".join(ln for ln in text.splitlines() if not ln.startswith((FOOTER, ESTIMATE_LINE, OWN_CLAIM_LINE, CRITERIA_LINE)))
    body = re.sub(r"\]\([^)]*\)", "]", body)
    return [m.group(0) for m in PAGE_NUMBER.finditer(body) if not backed_by(m.group(0), numbers) and not not_a_result(body, m)]


def page_words(text: str) -> int:
    """The words of a page as its budget counts them: every line, the tool's included; a link's target is not read."""
    return common.counted_words(re.sub(r"\]\([^)]*\)", "]", str(text or "")))


def words_file_problems(given, settings: dict) -> list:
    """Why the agent's words for the page are not the slots the page has, in words."""
    page = settings["result_page"]
    if not isinstance(given, dict):
        return ["the words file is a mapping: means (what the result means, in plain words), caveats (a list, each a caveat that would "
                "change the conclusion)" + (", sections (one entry for each section the settings add)" if page["sections"] else "")]
    p = [f"`{k}` is not a slot of the page (its slots: {', '.join(RESULT_KEYS)}); the numbers, the figures and the standing are the tool's"
         for k in given if k not in RESULT_KEYS]
    if len(str(given.get("means") or "").split()) < 5:
        p.append("`means` says in plain words, five or more, what the result means for the question")
    cav = given.get("caveats")
    if not isinstance(cav, list) or not cav or not all(isinstance(c, str) and len(c.split()) >= 3 for c in cav):
        p.append("`caveats` is a list of one or more caveats, each a sentence on what would change the conclusion: the one that changes "
                 "it is never left off")
    elif len(cav) > page["caveats"]:
        p.append(f"`caveats` holds {len(cav)}, and the settings show at most {page['caveats']}: keep those that would change the conclusion")
    sec = given.get("sections") or {}
    if not isinstance(sec, dict) or set(map(str, sec)) != set(page["sections"]) or not all(str(v or "").strip() for v in sec.values()):
        if page["sections"] or sec:
            p.append("`sections` gives words for exactly the sections the settings add (" + (", ".join(page["sections"]) or "none") + ")")
    return p


def page_standing(study: Study, ev: list, factory=None) -> str:
    """How the study stands, in the scientist's words: the sign-off once it is made, else the registration of the plan."""
    one = one_scientist(study, factory)
    sig = study.last("sign-off.recorded")
    if sig:
        s = standing_of(ev, sig, ask_now(study, ev, sig, "sign-off", factory))
        said = "Signed off" if sig["data"].get("decision") == "signed" else "The scientist who signs off declined to sign it off"
        return f"{said}. {common.plain_standing('The sign-off', s, one)}."
    registration = study.last("registration.recorded")
    s = standing_of(ev, registration, ask_now(study, ev, registration, "registration", factory)) if registration else None
    return f"Not signed off yet. {common.plain_standing('The registration of the plan', s, one)}."


def estimate_sentence(study: Study, plan: dict, ev: list) -> str:
    """The number with its interval, from the output record, then the verdict (none for an estimate registered in advance)."""
    finished = [e for e in ev if e["kind"] == "unblinding.finished"]
    hv = unblinding_headline(study, plan, finished)
    if not hv:
        raise Refused("the output record of the unblinding does not carry the plan's headline (the estimate and its interval), so the page "
                      "has no number to show; the finding says what the method gave")
    of = estimate_of(plan)
    said = f"{of[0].upper() + of[1:]}: {headline_words(hv)}" if of else headline_words(hv)
    if is_estimate(plan):
        return f"{ESTIMATE_LINE} {said}; {design_estimate_words(study)}."  # the design's words where it gives them (0.61.0)
    outcomes = finished[-1]["data"].get("outcomes") or {}
    primary = next((r["id"] for r in items_of(plan) if r.get("role") == "primary"), None)
    return f"{ESTIMATE_LINE} {said}; under the registered rule {primary}: {design_verdict_words(study, outcomes.get(primary, 'no result'))}."


NO_FIGURE = "*No figure: the unblinding drew none, and the finding shows none.*"


def page_figures(study: Study, ev: list) -> list:
    """The figures the page may show (factory version 0.49.1): those the unblinding drew; else those the attached finding shows (an image it
    links that is a file in the study); else none, and the page says so."""
    figs = unblinding_figures(study, ev)
    if figs:
        return figs
    att = attached_finding(ev)
    if not att:
        return []
    f = study.d / att["data"]["file"]
    try:
        text = f.read_text(errors="replace")
    except OSError:
        return []
    out = []
    for alt, target in re.findall(r"!\[([^\]]*)\]\(([^)\s]+)\)", text):
        q = (f.parent / target).resolve()
        if q.is_file() and q.is_relative_to(study.d.resolve()) and alt.strip():
            out.append({"file": q.relative_to(study.d.resolve()).as_posix(), "caption": alt.strip()})
    return out


def own_claim_page_line(ev: list) -> list:
    """The result page's line for a study that tests the scientist's own claim (factory version 0.55.0); none for any other."""
    c = own_claim_of(ev)
    return [f"{OWN_CLAIM_LINE} This study tests a claim of your own work, {c['cited']} ({c['candidate']}): \"{c['claim'].rstrip('.')}.\" A test of "
            "one's own claim invites confirmation bias; the reviewer was told it is yours and asked to look for it.", ""] if c else []


CRITERIA_LINE = "**Changed after the simulation study first ran.**"  # the tool's line on the result page when a criterion was changed (0.56.0)


def criteria_page_line(ev: list) -> list:
    """The result page's line when a criterion, or the cases it is computed over, was changed after the simulation study first ran: the
    paragraph atop the request to register, so the page cannot read as though nothing moved; none when nothing did."""
    alert = criteria_alert(ev)
    return [alert, ""] if alert else []


def render_result(study: Study, plan: dict, ev: list, words: dict, settings: dict, factory=None) -> str:
    """RESULT.md: the tool's lines (the number with its interval, the standing, the figures, the footer) around the agent's words."""
    page = settings["result_page"]
    att = attached_finding(ev)
    finished = [e for e in ev if e["kind"] == "unblinding.finished"]
    lines = [f"# The result of {plan['study']}", "", estimate_sentence(study, plan, ev), "", f"{STANDS} {page_standing(study, ev, factory)}", "",
             *own_claim_page_line(ev), *criteria_page_line(ev), " ".join(str(words["means"]).split()), ""]
    figs = page_figures(study, ev)[:page["figures"]]
    for f in figs:
        lines += [f"![{f['caption']}]({f['file']})", "", f"*{' '.join(str(f['caption']).split())}*", ""]
    if not figs and page["figures"]:
        lines += [NO_FIGURE, ""]
    lines += rival_page_lines(study, plan, ev)  # the tool's line for each rival, or that the plan names none (0.60.0)
    lines += validation_page_lines(study, plan, ev)  # a validation that decides: its requirement and where it comes from (0.61.0)
    lines += forecast_page_lines(study, plan, ev)  # a forecast's reading, and that one forecast cannot show skill (0.62.0)
    lines += [CAVEATS_HEAD, ""] + [f"- {' '.join(str(c).split())}" for c in words["caveats"]] + [""]
    for head in page["sections"]:
        lines += [f"## {head}", "", " ".join(str(words["sections"][head]).split()), ""]
    lines += [f"{FOOTER} (`{finished[-1]['data'].get('output_record')}`); the words are the analyst's, checked by the review of the "
              f"finding. The finding in full: `{att['data']['file'] if att else 'none attached'}`.*", ""]
    return "\n".join(lines)


def budget_words(study: Study, plan: dict, ev: list, text: str) -> int:
    """The words of a page the settings' length counts: the tool's lines on the scientist's own claim, a changed criterion and the rivals
    are not the agent's budget."""
    rival_lines = {ln for ln in rival_page_lines(study, plan, ev) + validation_page_lines(study, plan, ev) + forecast_page_lines(study, plan, ev) if ln}
    return page_words("\n".join(ln for ln in text.splitlines() if ln not in rival_lines and not ln.startswith((OWN_CLAIM_LINE, CRITERIA_LINE))))


def result_page_problems(study: Study, plan: dict, ev: list, text: str, settings: dict) -> list:
    """Why a result page is not one the settings allow, in words: over its words or figures, without the number with its interval, the
    standing or the caveat that changes the conclusion, without a section the settings add, or with a number no output record holds."""
    page, p = settings["result_page"], []
    rival_lines = [ln for ln in rival_page_lines(study, plan, ev) if ln]  # the tool's lines on the rivals (0.60.0)
    if rivals_of(plan) and not all(ln in text.splitlines() for ln in rival_lines):
        p.append("it does not carry the tool's line for each rival the plan names (the lines that begin " + RIVALS_LINE + ")")
    forecast_lines = [ln for ln in forecast_page_lines(study, plan, ev) if ln]  # the tool's line on a forecast (0.62.0)
    if not all(ln in text.splitlines() for ln in forecast_lines):
        p.append("it does not carry the tool's line on the forecast (the line that begins " + FORECAST_LINE + ")")
    rival_lines += forecast_lines
    required = [ln for ln in validation_page_lines(study, plan, ev) if ln]  # a validation that decides (0.61.0, the review's M4)
    if not all(ln in text.splitlines() for ln in required):
        p.append("it does not carry the tool's line on the requirement (the line that begins " + REQUIREMENT_LINE + ")")
    rival_lines += required
    if is_estimate(plan):  # an estimate gives no verdict, in the design's words either (0.61.0, the review's M3)
        used = design_verdict_found(study, "\n".join(ln for ln in text.splitlines() if ln not in rival_lines and not ln.startswith(ESTIMATE_LINE)))
        if used:
            p.append("it is an estimate with no verdict, and its words give one in the design's words: " + ", ".join(f"\"{w}\"" for w in used))
    n = budget_words(study, plan, ev, text)
    text = "\n".join(ln for ln in text.splitlines() if ln not in rival_lines)  # nor is a number of the rivals' lines one the words give
    if own_claim_of(ev) and not any(ln.startswith(OWN_CLAIM_LINE) for ln in text.splitlines()):
        p.append("it does not say that the study tests the scientist's own claim (the tool's line that begins " + OWN_CLAIM_LINE + ")")
    if criteria_alert(ev) and criteria_alert(ev) not in text.splitlines():
        p.append("it does not say that a criterion was changed after the simulation study first ran (the tool's line that begins " + CRITERIA_LINE + ")")
    if n > page["words"]:
        p.append(f"it takes {n} words, and the settings allow {page['words']}: say the meaning and the caveats in fewer")
    est = next((ln for ln in text.splitlines() if ln.startswith(ESTIMATE_LINE)), "")
    hv = unblinding_headline(study, plan, [e for e in ev if e["kind"] == "unblinding.finished"])
    if not est or (hv and leads_with_estimate(est[len(ESTIMATE_LINE):], hv)):
        p.append("it does not carry the number with its interval, from the output record")
    if not any(ln.startswith(STANDS) and len(ln.split()) > 3 for ln in text.splitlines()):
        p.append("it does not say how the study stands")
    lines = text.splitlines()
    at = lines.index(CAVEATS_HEAD) if CAVEATS_HEAD in lines else None
    caveats = []
    if at is not None:
        for ln in lines[at + 1:]:
            if ln.startswith("- "):
                caveats.append(ln)
            elif ln.strip():
                break
    if not caveats:
        p.append("it does not carry the caveat that changes the conclusion")
    elif len(caveats) > page["caveats"]:
        p.append(f"it shows {len(caveats)} caveats, and the settings allow {page['caveats']}")
    figs = sum(1 for ln in lines if ln.startswith("!["))
    if figs > page["figures"]:
        p.append(f"it shows {figs} figures, and the settings allow {page['figures']}")
    for head in page["sections"]:
        if f"## {head}" not in lines:
            p.append(f"it lacks the section the settings add, `{head}`")
    loose = loose_numbers(text, output_record_numbers(study, ev, plan))
    if loose:
        p.append("it gives numbers that no output record of this study holds: " + ", ".join(dict.fromkeys(loose)) + " (every number on the "
                 "page is one a run recorded; say the others in words, or leave them to the finding)")
    return p


def plan_not_registered(study: Study, ev: list, what: str) -> None:
    """Refuse an output read from the plan when the plan on disk is not the registered one, as the unblinding refuses it (the review of 0.60.0,
    M1): the result page and the fact sheet hold the registered plan's headline and rivals, never one added after the unblinding."""
    reg = study.last("registration.recorded")
    if reg and reg["data"].get("plan_sha") != study.plan_sha():
        raise Refused(f"the analysis plan changed after the registration, and {what} holds the registered plan's headline and rivals, not the plan "
                      "as it is now: put the registered plan back (`git checkout` of analysis-plan.yaml); a rival thought of after the unblinding "
                      "belongs in the finding's words, or in a new study. Nothing was written")


def result_written(ev: list):
    """The last result page written for the finding in force, or None."""
    att = attached_finding(ev)
    got = [e for e in ev if e["kind"] == "result.written" and att and e["seq"] > att["seq"]]
    return got[-1] if got else None


def result_in_force_problem(study: Study, plan: dict, ev: list, factory=None) -> str | None:
    """Why the result page on disk is not the page written for the finding in force and still allowed by the settings; None when it is."""
    w = result_written(ev)
    if not w:
        return ("no result page is written for the finding in force: the analyst writes it at the finding step "
                f"(`sf.py result --file <words.yaml>`), after the finding is attached")
    if sha_file(study.d / RESULT_FILE) != w["data"]["sha"]:
        return f"{RESULT_FILE} is not the page that was written (its checksum differs): write it again with `sf.py result`"
    problems = result_page_problems(study, plan, ev, (study.d / RESULT_FILE).read_text(errors="replace"), output_settings_of(factory))
    return ("the result page is not one the settings allow: " + "; ".join(problems)) if problems else None


def result_page_status(study: Study) -> dict:
    """For `status`, once a finding is in force on a plan with a headline: whether its result page is written, and what comes next."""
    ev = study.events()
    try:
        plan = study.plan()
    except (OSError, ValueError, Refused, yaml.YAMLError):
        return {}
    if not attached_finding(ev) or not page_needed(plan):
        return {}
    if result_written(ev):
        return {"result_page": f"written: {RESULT_FILE}, which the review reads with the finding and the request to sign off shows first"}
    return {"result_page": "not written yet: the analyst writes it now (`sf.py result`, the skill write-the-result-page), before the review"}


def cmd_result(study: Study, a) -> None:
    """Write RESULT.md at the finding step: one phone screen, every number and figure filled from the output record, the agent's words
    in the slots, refused over the settings' lengths or without the number, the standing or the caveat that changes the conclusion."""
    factory = getattr(a, "factory", None)
    study.check_actor(a.by)
    ev = study.events()
    plan = study.plan()
    if not page_needed(plan):
        raise Refused("this study's plan has no headline (a system trial, or a plan registered before factory version 0.46.0), so it has no "
                      "result page: its finding is its result")
    if not attached_finding(ev):
        raise Refused("the result page is written at the finding step, after the finding is attached (`sf.py attach`); there is none in force")
    if study.last("sign-off.recorded"):
        raise Refused("the sign-off is made; the page was refreshed with its standing then, and nothing is written after it")
    plan_not_registered(study, ev, "the result page")
    settings = output_settings_of(factory)
    src = Path(a.file).resolve()
    try:
        given = yaml.safe_load(src.read_text())
    except (OSError, yaml.YAMLError) as e:
        raise Refused(f"the words file {a.file} cannot be read as YAML ({' '.join(str(e).split())[:120]})")
    problems = words_file_problems(given, settings)
    if problems:
        raise Refused("the words for the result page are not complete: " + "; ".join(problems) + ". Nothing was written")
    study.check_writer(a.by)
    text = render_result(study, plan, ev, given, settings, factory)
    problems = result_page_problems(study, plan, ev, text, settings)
    if problems:
        raise Refused("the result page would not be one screen as the settings say: " + "; ".join(problems) + ". Nothing was written")
    (study.d / RESULT_FILE).write_text(text)
    study.append(a.by, "result.written", {"file": RESULT_FILE, "sha": sha_file(study.d / RESULT_FILE), "words_sha": sha_file(src),
                                          "finding_sha": attached_finding(ev)["data"]["sha"], "words": page_words(text)})
    print(f"result page written: {RESULT_FILE} ({budget_words(study, plan, ev, text)} of {settings['result_page']['words']} words; the tool's lines on "
          "the scientist's own claim, a changed criterion and the rivals are not counted; nor is a forecast's). Next: the review agent reads it with the finding; the "
          "request to sign off shows it first.")


def result_for_the_request(study: Study) -> list:
    """The result page as the request to sign off shows it, first: under a heading of its own, its links read from the request's folder."""
    text = (study.d / RESULT_FILE).read_text(errors="replace")
    lines = []
    for ln in text.splitlines():
        if ln.startswith("# "):
            continue
        ln = re.sub(r"\]\((?![a-z]+:|/|#)", "](../", ln)
        lines.append("###" + ln[2:] if ln.startswith("## ") else ln)
    return ["## The result, on one screen", "", *lines, ""]


def refresh_result(study: Study, factory=None) -> None:
    """At the sign-off: the page's standing line says how the sign-off stands. Nothing else on the page changes."""
    f = study.d / RESULT_FILE
    if not f.is_file() or not study.last("result.written"):
        return
    ev = study.events()
    line = f"{STANDS} {page_standing(study, ev, factory)}"
    text = f.read_text(errors="replace")
    f.write_text("\n".join(line if ln.startswith(STANDS) else ln for ln in text.splitlines()) + "\n")
    print(f"result page refreshed with the standing of the sign-off: {RESULT_FILE}")


def after_the_sign_off(study: Study, factory=None) -> None:
    """What follows a recorded sign-off: the result page refreshed, and the paper draft when the scientist's setting turns it on.
    Neither can undo the sign-off, so a fault in either is said and nothing more."""
    try:
        refresh_result(study, factory)
        sig = study.last("sign-off.recorded")
        if sig and sig["data"].get("decision") == "signed" and output_settings_of(factory)["paper_draft"]["after_sign_off"]:
            where = write_paper_draft(study, factory)
            print(f"paper draft written, as your setting asks (outputs.paper_draft.after_sign_off): {where}")
    except (Refused, OSError, ValueError, KeyError) as e:
        print(f"after the sign-off (a warning; the sign-off stands): {e}")


# ---- the notebook, built on demand after the unblinding -------------------------------------------------------------------------
NOTEBOOK_MARIMO = "marimo==0.26.0"
REGISTERED_FILE = "registered.py"  # the notebook's helper beside it: the rerun, out of the scientist's way (factory version 0.49.1)


def notebook_input(study: Study, folder: Path, logged, sha: str | None = None) -> Path:
    """A file a notebook variation logged as its input (factory version 0.60.1): by its path from the notebook's folder, as the helper
    writes it now; or by an absolute path, as an older helper wrote it. For an absolute one this repository comes first (after the review,
    M5 and L8): the longest end of the logged path that names a file under this repository's top with the logged checksum, wherever in
    the repository it was; else the path as logged. Its checksum is still held to the logged one by whoever reads it."""
    p = Path(str(logged or ""))
    if not p.is_absolute():
        return Path(os.path.normpath(folder / p))
    top = studies_top(study).resolve()
    for i in range(1, len(p.parts)):
        here = top.joinpath(*p.parts[i:])
        if here.is_file() and (sha is None or sha_file(here) == sha):
            return here
    return p


def from_top(word: str, top: Path) -> str:
    """A word of a command with the repository's top written as @TOP@, at the word's start or after `=` only (after the review, L7)."""
    return re.sub(r"(^|=)" + re.escape(str(top)) + r"(?=/|$)", r"\1@TOP@", str(word))


def not_there(argv: list) -> list:
    """The absolute paths a command names (a word, or what follows `=` in it) that are not there, @STUDY@ and @TOP@ apart."""
    paths = [str(w).split("=", 1)[1] if "=" in str(w) and not str(w).startswith("/") else str(w) for w in argv]
    return [w for w in paths if w.startswith("/") and not Path(w).exists()]


def registered_command(study: Study, plan: dict, ev: list, top: Path | None = None) -> tuple:
    """(the command of the last unblinding as the notebook runs it, with @STUDY@ and @PYTHON@ for the copy and the interpreter; that
    unblinding's event). With `top` (factory version 0.60.1), a path inside the repository is written from @TOP@, the repository's top
    as the helper finds it, so that the notebook works wherever the repository is copied."""
    fin = [e for e in ev if e["kind"] == "unblinding.finished" and e["data"].get("exit") == 0]
    if not fin:
        raise Refused("the notebook exists only after the held-out data is unblinded and the registered analysis has run on it; it has not")
    spec = plan["tests"][fin[-1]["data"]["test"]]
    seed = study_seed(ev)
    argv = []
    for i, w in enumerate(spec["command"]):
        if i == 0 and str(w) == "{python}":
            argv.append("@PYTHON@")
            continue
        word = study.expand(w, plan, study_dir=Path("@STUDY@"), seed=seed)
        if top is not None:
            word = from_top(word, top)
        argv.append(word)
    return argv, fin[-1]


NOTEBOOK = '''# /// script
# requires-python = ">=3.11"
# dependencies = @DEPENDENCIES@
# ///
\"\"\"The notebook of @ID@, built by `sf.py notebook` after the unblinding. Its first cell, "Reproduce the registered result", runs the
registered analysis on the output record's inputs and stops if the number differs; the section headed "not registered" follows, for variations. It reads the study and
never writes into it. Open it with `uv run marimo edit @NAME@`; for Jupyter, `uv run marimo export ipynb @NAME@ -o @STEM@.ipynb`.
The reproduction itself is in registered.py beside it (factory version 0.49.1), which logs every run in runs.jsonl and makes its copy of
the study afresh in rerun/ on each run, so one copy is kept. A variation is logged there too, with registered.log_variation(label,
values), and the paper draft lists it as a sensitivity analysis, not preregistered. The header lists the method's own packages, so a variation can use its code.\"\"\"
import marimo

__generated_with = "0.26.0"
app = marimo.App()


@app.cell(hide_code=True)
def _():
    import sys
    import marimo as mo
    sys.dont_write_bytecode = True  # no bytecode left beside the notebook
    import registered  # beside this notebook: the registered result, reproduced in a copy of the study, each run logged

    run = registered.rerun(in_notebook=mo.running_in_notebook())
    copy = run["copy"]
    mo.stop(not run["same"], mo.md(f"## Reproduce the registered result\\n\\n**Stopped.** {run['said']} Nothing below runs."))
    mo.md(f"## Reproduce the registered result\\n\\n**{run['said']}**")
    return copy, mo, registered, run


@app.cell(hide_code=True)
def _(mo):
    mo.md(\"\"\"
    ## Not registered

    Everything below is exploring on data that is now used up. It is not the registered analysis, it changes nothing in the finding,
    and a number found here is a preliminary result at most: a new question for a new study with held-out data of its own.
    \"\"\")
    return


@app.cell
def _(mo, registered, run):
    output_record = run["output_record"]  # the reproduced output record, to vary from here; log a variation with registered.log_variation(label, values)
    mo.md(registered.table(output_record))
    return (output_record,)


if __name__ == "__main__":
    app.run()
'''


REGISTERED_HELPER = '''\"\"\"The rerun of @ID@'s registered analysis, for the notebook beside this file (written by `sf.py notebook`, factory version 0.49.1).
It copies the study into rerun/ beside this file (afresh on each run, in place of the last run's copy), checks that the inputs are
the output record's by checksum, runs the registered command there, and compares the number with the registered one. Every run is
logged in runs.jsonl beside it, with where its copy is. It reads the study and never writes into it.\"\"\"
import datetime
import hashlib
import inspect
import json
import os
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = @STUDY_DIR@  # read, never written; by its path from this folder, so a copy of the repository works (factory version 0.60.1)
TOP = @TOP_DIR@  # the repository's top, or None when this folder is outside it
COMMAND = @COMMAND@
DATA, DATA_SHA = @DATA@, @DATA_SHA@
OUTPUT_RECORD = @OUTPUT_RECORD@
FIELDS = @FIELDS@
REGISTERED = @REGISTERED@
NOT_COPIED = @NOT_COPIED@
UNITS, LEVEL, DECIMALS = @UNITS@, @LEVEL@, @DECIMALS@  # the page's rounding: the same digits as the result page


def dig(obj, path):
    for part in path.split("."):
        obj = obj[int(part)] if isinstance(obj, list) else obj[part]
    return obj


def words(v: dict) -> str:
    \"\"\"An estimate and its interval, at the result page's digits.\"\"\"
    def r(x):
        t = f"{x:.{DECIMALS}f}"
        return t[1:] if t.startswith("-") and float(t) == 0 else t
    return f"{r(v['estimate'])} {UNITS} ({LEVEL:g} percent interval {r(v['low'])} to {r(v['high'])})"


def rerun(in_notebook: bool = True) -> dict:
    \"\"\"Run the registered analysis again in a fresh copy: {same, said, got, copy, output_record}. Outside a notebook a difference stops.\"\"\"
    work = HERE / "rerun"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir()
    copy = work / "study"
    shutil.copytree(STUDY, copy, ignore=lambda folder, names: [n for n in names if n in NOT_COPIED])
    seen = hashlib.sha256((copy / DATA).read_bytes()).hexdigest() if (copy / DATA).is_file() else None
    (copy / OUTPUT_RECORD).unlink(missing_ok=True)
    argv = [w.replace("@STUDY@", str(copy)).replace("@TOP@", str(TOP)) for w in COMMAND]
    if argv[0] == "@PYTHON@":
        argv = ["uv", "run", "--no-config", "--script"] + argv[1:]
    env = {k: v for k, v in os.environ.items() if not (k.startswith("UV_") and not v.strip())}
    done = subprocess.run(argv, cwd=copy, capture_output=True, text=True, env=env) if seen == DATA_SHA else None
    try:
        output_record = json.loads((copy / OUTPUT_RECORD).read_text())
        got = {k: float(dig(output_record, f)) for k, f in FIELDS.items()}
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        output_record, got = None, None
    same = got is not None and all(round(got[k], 10) == round(REGISTERED[k], 10) for k in REGISTERED)
    said = ("The inputs are not the output record's (the data's checksum differs), so the registered result was not reproduced." if seen != DATA_SHA else
            f"The registered analysis wrote no number (exit {done.returncode}): {done.stderr[-300:]}" if got is None else
            f"Not reproduced: the registered analysis gives {words(got)}, and the registered number is {words(REGISTERED)}." if not same else
            f"Reproduced: the registered analysis gives {words(got)}, the registered number.")
    before = (HERE / "runs.jsonl").read_text().splitlines() if (HERE / "runs.jsonl").is_file() else []
    with (HERE / "runs.jsonl").open("a") as log:
        log.write(json.dumps({"at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "kind": "rerun",
                              "same": same, "got": got, "registered": REGISTERED, "copy": str(copy),
                              "prev": hashlib.sha256(before[-1].encode()).hexdigest() if before else "genesis"}, sort_keys=True) + "\\n")
    if not in_notebook:
        print(said if same else f"STOPPED: {said}")
        if not same:
            raise SystemExit(f"STOPPED: {said}")
    return {"same": same, "said": said, "got": got, "copy": copy, "output_record": output_record}


def log_variation(label: str, values: dict, note: str = "", figure: str | None = None, record: str | None = None, inputs: list = ()) -> dict:
    \"\"\"Log a variation the notebook computed (factory version 0.50.0): what it is, in words, its numbers by name, and a figure it drew
    (a file beside this one, by its path from here). It is not registered, and the paper draft lists it under its sensitivity
    analyses as not preregistered, its figure among the draft's. `record` (factory version 0.54.0) is the variation's own output record, a
    JSON file beside this one, logged by checksum: a figure of the paper may be drawn from it, said to be not preregistered. Each line names
    the code that logged it (the file beside this one that called, else the notebook) and the line before it, by checksum, so a line put in
    by hand is seen. `inputs` are the files the code read (the study apart); before its record feeds a figure, the tool runs the code
    again on them and compares. Returns the logged line.\"\"\"
    flat = {str(k): v if isinstance(v, int) else float(v) for k, v in dict(values).items()
            if isinstance(v, (int, float)) and not isinstance(v, bool)}  # a count stays whole
    line = {"at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "kind": "variation",
            "label": " ".join(str(label).split()), "values": flat, "note": " ".join(str(note or "").split()), "registered": False}
    if figure:
        f = (HERE / figure).resolve()
        if not f.is_file() or not f.is_relative_to(HERE):
            raise SystemExit(f"the figure {figure} is not a file beside the notebook")
        line["figure"] = {"file": f.relative_to(HERE).as_posix(), "sha256": hashlib.sha256(f.read_bytes()).hexdigest()}
    if record:
        r = (HERE / record).resolve()
        if not r.is_file() or not r.is_relative_to(HERE):
            raise SystemExit(f"the output record {record} is not a file beside the notebook")
        json.loads(r.read_text())  # an output record is JSON
        line["record"] = {"file": r.relative_to(HERE).as_posix(), "sha256": hashlib.sha256(r.read_bytes()).hexdigest()}
    if record:
        line["inputs"] = []
        for x in inputs:  # the files its code read, beside the study's own: the tool runs the code again on them before a figure uses it
            f = (HERE / str(x)).resolve() if not Path(str(x)).is_absolute() else Path(str(x)).resolve()
            if not f.is_file():
                raise SystemExit(f"the input {x} is not a file")
            # inside the repository, by its path from this folder, so the log holds in a copy too (factory version 0.60.1)
            at = os.path.relpath(f, HERE) if TOP is not None and f.is_relative_to(TOP) else str(f)
            line["inputs"].append({"path": at, "sha256": hashlib.sha256(f.read_bytes()).hexdigest()})
    caller = Path(inspect.stack()[1].filename).resolve()
    code = caller if caller.is_file() and caller.is_relative_to(HERE) else next(iter(sorted(HERE.glob("*-notebook.py"))), None)
    if code is not None:
        line["code"] = {"file": code.relative_to(HERE).as_posix(), "sha256": hashlib.sha256(code.read_bytes()).hexdigest()}
    log_file = HERE / "runs.jsonl"
    before = log_file.read_text().splitlines() if log_file.is_file() else []
    line["prev"] = hashlib.sha256(before[-1].encode()).hexdigest() if before else "genesis"
    with log_file.open("a") as log:
        log.write(json.dumps(line, sort_keys=True) + "\\n")
    return line


def table(output_record) -> str:
    \"\"\"The output_record as a small table of its named fields (Markdown): the plan's estimate and interval first, then each other
    number or short word it holds; long checksums are left out.\"\"\"
    flat = {}

    def walk(obj, at=""):
        if isinstance(obj, dict):
            for k, v in obj.items():
                walk(v, f"{at}.{k}" if at else str(k))
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                walk(v, f"{at}.{i}")
        elif isinstance(obj, (int, float, str)) and not isinstance(obj, bool) and not (isinstance(obj, str) and (len(obj) > 60 or len(obj) == 64)):
            flat[at] = obj
    walk(output_record or {})
    named = {f: k for k, f in FIELDS.items()}
    order = [f for f in FIELDS.values() if f in flat] + [f for f in flat if f not in named]
    rows = [f"| {f} | {named.get(f, '')} | {flat[f]} |" for f in order]
    return "\\n".join(["**The output record, reproduced.**", "", "| field | in the plan | value |", "|:---|:---|---:|", *rows])
'''


def folder_to_write(out: Path, what: str) -> None:
    """Make the folder an output goes to, or refuse in words that say why (factory version 0.49.1: inside the agent's sandbox a folder at
    the repository's top cannot be made, which was said as a malformed file)."""
    try:
        out.mkdir(parents=True, exist_ok=True)
        probe = out / ".can-write"
        probe.write_text("")
        probe.unlink()
    except OSError as e:
        raise Refused(f"the {what} cannot be written in {out} ({e.strerror or type(e).__name__}): this folder cannot be made or written "
                      f"here. Inside the agent's sandbox in local mode the launcher makes notebooks/ and paper-drafts/ before the session "
                      f"(harness.yaml, folders_made_at_start), so start the session again with it, or name a folder you can write with "
                      f"`--out`, outside the study. Nothing was written")


def notebook_dependencies(study: Study, plan: dict, fin: dict) -> list:
    """The notebook's packages: marimo and pyyaml, and every package a script of the registered command lists in its own PEP 723
    header (factory version 0.49.1: a variation that uses the method's own code needs them)."""
    deps = [NOTEBOOK_MARIMO, "pyyaml"]
    for w in plan["tests"][fin["data"]["test"]]["command"]:
        word = study.expand(w, plan, study_dir=study.d, seed=study_seed(study.events()))
        f = Path(word)
        if word.endswith(".py") and f.is_file():
            with contextlib.suppress(OSError, ValueError):
                meta = sandbox.inline_metadata(f.read_text(errors="replace")) or {}
                deps += [str(d) for d in meta.get("dependencies") or [] if isinstance(d, str)]
    return list(dict.fromkeys(deps))


# factory version 0.60.1: the rebuild keeps the scientist's cells. A notebook is read as its header (up to `app = marimo.App(...)`), its
# cells (each from a line that begins `@app.`, `with app.setup` or `app._unparsable_cell(` to the next) and its tail (`if __name__ ==
# "__main__":`); the tool's three cells are known by what they do, every other cell is the scientist's and stays where it stood.
TOOL_CELLS = (("reproduce", "run = registered.rerun(in_notebook="), ("not registered", "## Not registered\n"),
              ("the output record", 'output_record = run["output_record"]  # the reproduced output record'))
CELL_START = re.compile(r"^(?:@app\.|with app\.setup\b|app\._unparsable_cell\()")
TAIL_START = re.compile(r"^if __name__ == ")
BEFORE_REBUILD = ".before-rebuild.py"  # the notebook as it stood, kept beside it when a tool's cell in it had been changed


def notebook_parts(text: str) -> tuple | None:
    """(the header, the cells as texts, the tail) of a marimo notebook, or None when it is not one the tool can read."""
    lines = text.splitlines()
    at = next((i for i, ln in enumerate(lines) if re.match(r"^app = marimo\.App\(", ln)), None)
    if at is None:
        return None
    cells, cur, tail = [], [], None
    for i, ln in enumerate(lines[at + 1:], at + 1):
        if TAIL_START.match(ln):
            tail = "\n".join(lines[i:])
            break
        if CELL_START.match(ln) and (cur and not all(x.startswith("@") for x in cur if x.strip())):
            cells.append("\n".join(cur))
            cur = []
        cur.append(ln)
    if "\n".join(cur).strip():
        cells.append("\n".join(cur))
    return "\n".join(lines[:at + 1]), [c.strip("\n") for c in cells if c.strip()], tail


def tool_cell(cell: str) -> str | None:
    return next((k for k, sign in TOOL_CELLS if sign in cell), None)


def cell_body(cell: str) -> str:
    """A cell without what marimo writes afresh at each save (its decorator, its `def` line, its closing `return`), so that marimo's own
    save of the notebook is no change of the scientist's (after the review, H1)."""
    body = [ln for ln in cell.splitlines() if ln.strip() and not ln.startswith("@") and not re.match(r"(?:async )?def ", ln)]
    if body and re.match(r"\s+return\b", body[-1]):
        body = body[:-1]
    return norm("\n".join(body))


def header_dependencies(text: str) -> list:
    with contextlib.suppress(Exception):
        return [str(d) for d in (sandbox.inline_metadata(text) or {}).get("dependencies") or [] if isinstance(d, str)]
    return []


def with_packages(head: str, missing: list) -> str:
    """The old header as it stands, with the packages it lacks added to its dependencies (one line or marimo's list of lines)."""
    if not missing:
        return head
    lines = head.splitlines()
    i = next((n for n, ln in enumerate(lines) if re.match(r"#\s*dependencies\s*=", ln)), None)
    if i is None:
        j = next((n for n, ln in enumerate(lines) if ln.strip() == "# /// script"), None)
        return "\n".join(lines[:j + 1] + [f"# dependencies = {json.dumps(missing)}"] + lines[j + 1:]) if j is not None else head
    if lines[i].rstrip().endswith("]"):
        lines[i] = re.sub(r"\]\s*$", "", lines[i].rstrip()).rstrip().rstrip(",")
        lines[i] += ("" if lines[i].endswith("[") else ", ") + ", ".join(json.dumps(d) for d in missing) + "]"
        return "\n".join(lines)
    close = next(n for n in range(i + 1, len(lines)) if re.match(r"#\s*\]", lines[n]))
    return "\n".join(lines[:close] + [f"#     {json.dumps(d)}," for d in missing] + lines[close:])


def package_name(dep: str) -> str:
    m = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)", str(dep))
    return re.sub(r"[-_.]+", "-", m.group(1)).lower() if m else str(dep).strip().lower()


def cell_in_words(cell: str) -> str:
    """A cell of the scientist's, named by its first comment or its first line of code."""
    body = [ln.strip() for ln in cell.splitlines() if ln.strip() and not ln.startswith(("@", "def ", "with app.setup"))]
    first = next((ln.lstrip("# ").strip() for ln in body if ln.startswith("#")), None) or (body[0] if body else "an empty cell")
    return first if len(first) <= 80 else first[:77] + "..."


def merged_notebook(old: str, new: str) -> tuple:
    """(the notebook to write, the scientist's cells kept, in words, the tool's cells whose body the old notebook changed): the old header
    and its `app = marimo.App(...)` line as they stand, with the packages the new header lists and the old one lacks; the new tool cells;
    every cell of the old one that is not the tool's, in its place; the new tail."""
    was, now = notebook_parts(old), notebook_parts(new)
    if was is None:
        raise Refused("the notebook beside the study is not one the tool can read (no line `app = marimo.App()`), so it is not rebuilt over: "
                      "move it aside, then build again. Nothing was written")
    fresh = {tool_cell(c): c for c in now[1]}
    changed = [k for k, c in ((tool_cell(c), c) for c in was[1]) if k and cell_body(c) != cell_body(fresh.get(k, ""))]
    out, kept, placed = [], [], set()
    for c in was[1]:
        k = tool_cell(c)
        if k and k in fresh and k not in placed:
            out.append(fresh[k])
            placed.add(k)
        else:  # the scientist's, or a second copy of a tool's cell, which is theirs too
            out.append(c)
            kept.append(cell_in_words(c))
    for i, (k, _sign) in enumerate(TOOL_CELLS):  # a cell of the tool's the old notebook lacks goes after the one before it
        if k not in placed and k in fresh:
            before = [n for n, c in enumerate(out) if tool_cell(c) in [x for x, _ in TOOL_CELLS[:i]]]
            out.insert(before[-1] + 1 if before else 0, fresh[k])
            placed.add(k)
    have = {package_name(x) for x in header_dependencies(old)}
    head = with_packages(was[0], [d for d in header_dependencies(new) if package_name(d) not in have])
    return head + "\n\n\n" + "\n\n\n".join(out) + "\n\n\n" + (now[2] or "").rstrip("\n") + "\n", kept, changed


def keep_beside(out: Path, name: str, text: str) -> str:
    """The notebook as it stood, kept beside the new one under a name of its own (the first free one), and ignored by git there."""
    stem, n = name[:-3], 1
    while (out / f"{stem}{BEFORE_REBUILD[:-3]}{'' if n == 1 else f'-{n}'}.py").exists():
        n += 1
    kept = f"{stem}{BEFORE_REBUILD[:-3]}{'' if n == 1 else f'-{n}'}.py"
    (out / kept).write_text(text)
    ignore = out / ".gitignore"
    rule = f"{stem}{BEFORE_REBUILD[:-3]}*.py"
    if rule not in (ignore.read_text().splitlines() if ignore.is_file() else []):
        with ignore.open("a") as f:
            f.write(rule + "\n")
    return kept

def cmd_notebook(study: Study, a) -> None:
    """Build a marimo notebook outside the study, after the unblinding: its first cell reruns the registered analysis on the output
    record's inputs and stops if the number differs; then a section headed "not registered". It writes nothing into the study."""
    study.check_actor(a.by)
    ev = study.events()
    plan = study.plan()
    if not page_needed(plan):
        raise Refused("this study's plan has no headline, so the notebook has no registered number to rerun and check")
    out = Path(a.out).resolve() if getattr(a, "out", None) else beside_the_studies(study, "notebooks")
    top = studies_top(study).resolve()
    inside = out.is_relative_to(top) and study.d.resolve().is_relative_to(top)
    argv, fin = registered_command(study, plan, ev, top if inside else None)
    h = headline_of(plan)
    hv = unblinding_headline(study, plan, [fin])
    if not hv:
        raise Refused("the output record of the unblinding does not carry the plan's headline, so there is no registered number to check")
    if out == study.d or out.is_relative_to(study.d):
        raise Refused("the notebook never goes into the study: name a folder outside it")
    study.check_writer(a.by)
    folder_to_write(out, "notebook")
    name = f"{study.d.name.lower()}-notebook.py"
    fill = {"@DEPENDENCIES@": json.dumps(notebook_dependencies(study, plan, fin)), "@ID@": plan["study"], "@NAME@": name, "@STEM@": name[:-3],
            "@STUDY_DIR@": (f"(HERE / {os.path.relpath(study.d.resolve(), out)!r}).resolve()" if inside else f"Path({str(study.d)!r})"),
            "@TOP_DIR@": f"(HERE / {os.path.relpath(top, out)!r}).resolve()" if inside else "None", "@COMMAND@": repr(argv), "@DATA@": repr(fin["data"]["data"]),
            "@DATA_SHA@": repr(fin["data"]["data_sha"]), "@OUTPUT_RECORD@": repr(fin["data"]["output_record"]),
            "@FIELDS@": repr({"estimate": h["estimate"], "low": h["low"], "high": h["high"]}),
            "@REGISTERED@": repr({"estimate": hv["value"], "low": hv["low"], "high": hv["high"]}),
            "@NOT_COPIED@": repr(list(NOT_INTO_A_COPY)), "@UNITS@": repr(hv["units"]), "@LEVEL@": repr(hv["level"] * 100),
            "@DECIMALS@": repr(headline_decimals(hv))}
    texts = {}
    for target, template in ((name, NOTEBOOK), (REGISTERED_FILE, REGISTERED_HELPER)):
        text = template
        for k, v in fill.items():
            text = text.replace(k, v)
        texts[target] = text
    kept, changed, beside = [], [], None
    if (out / name).is_file():  # factory version 0.60.1: built again, the scientist's cells kept in place
        old = (out / name).read_text(errors="replace")
        texts[name], kept, changed = merged_notebook(old, texts[name])
        if changed:  # a tool's cell whose body differs: the notebook as it stood is kept beside, so that no edit is lost (after the review)
            beside = keep_beside(out, name, old)
    for target, text in texts.items():
        (out / target).write_text(text)
    before = (out / "runs.jsonl").read_text().splitlines() if (out / "runs.jsonl").is_file() else []
    with (out / "runs.jsonl").open("a") as log:
        log.write(json.dumps({"at": now(), "kind": "built", "prev": sha_text(before[-1]) if before else "genesis", "by": a.by, "model": study.model, "study": study.d.name,
                              "log_head": f"{ev[-1]['seq']}:{ev[-1]['hash']}", "notebook_sha": sha_file(out / name),
                              "helper_sha": sha_file(out / REGISTERED_FILE)}, sort_keys=True) + "\n")
    for w in not_there(argv):  # after the review, L6: a file outside the repository the plan names from the study, not there from here
        print(f"note: the registered command names {w}, which is not there: the notebook's first cell stops until it is. A path outside the "
              "repository is named as the plan's roots give it from the study, so in a copy it is where the copy's study points")
    if kept or changed:
        print(f"built again: kept {len(kept)} cell(s) of yours, each where it stood" + (": " + "; ".join(f"\"{k}\"" for k in kept) if kept else "")
              + (f". The tool's cell(s) {', '.join(changed)} differed from what this version writes, so they are written afresh, and the notebook "
                 f"as it stood is kept beside it as {beside} (git ignores it): copy from it what you want to keep into a cell of your own" if changed else "") + ".")
    print(f"notebook written: {out / name}, outside the study. Its first cell reproduces the registered result and stops if the number "
          f"differs; below it, a section headed \"not registered\". Open it with `uv run marimo edit {out / name}`; for Jupyter, "
          f"`uv run marimo export ipynb {out / name} -o {out / name[:-3]}.ipynb`. Its runs are logged in {out / 'runs.jsonl'}.")
