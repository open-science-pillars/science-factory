# Part of tools/explore.py: the lead: its numbers checked against the looks, its words, and a correction. Not a tool and not a module of its own: explore.py runs this file from its source
# text in its own globals at the place it stood (`_part("lead")`), so every name here is the tool's and the tool's are its.

def a_sentence(text) -> str:
    """Text the agent gave, ended with a full stop when it has none, so a sentence of the tool's after it does not run on (0.48.1)."""
    s = " ".join(str(text or "").split())
    return s if not s or s[-1] in ".!?" else s + "."


def lead_problems(lead, ev: list, x=None) -> list:
    if not isinstance(lead, dict):
        return ["the lead file is not a mapping"]
    p = [f"`{k}` is missing" for k in LEAD_KEYS if k not in lead]
    p += [f"`{k}` is not a key of a lead" for k in lead if k not in LEAD_KEYS + LEAD_OPTIONAL]
    if p:
        return p
    if "published" in lead:
        p += common.published_problems(lead["published"])
    for k in ("what_does_not_hold", "open_explanations"):
        if k in lead and (not isinstance(lead[k], str) or not lead[k].strip()):
            p.append(f"`{k}`, when given, is words: leave the key out when there is nothing to say")
    for rx, instead in MISLEADING:
        hit = rx.search(json.dumps(lead, ensure_ascii=False))
        if hit:
            p.append(f"the lead says `{hit.group(0)}`: {instead}")
    for k in ("what_looks_true", "how_it_was_found"):
        if not isinstance(lead[k], str) or len(lead[k].split()) < 5:
            p.append(f"`{k}` is a sentence or more, in words")
    summ = lead["summary"]
    if not isinstance(summ, dict) or set(map(str, summ)) != set(SUMMARY_KEYS):
        p.append("`summary` is the lead in a minute, with exactly these keys: " + ", ".join(SUMMARY_KEYS)
                 + " (what looks true, how strong the evidence is, what it cannot settle)")
    else:
        short = [k for k in SUMMARY_KEYS if not isinstance(summ[k], str) or len(summ[k].split()) < 5]
        if short:
            p.append("each part of `summary` is a sentence, in words: " + ", ".join(short))
        elif sum(len(summ[k].split()) for k in SUMMARY_KEYS) > SUMMARY_WORDS:
            p.append(f"`summary` is under {SUMMARY_WORDS} words in all, so that a person can read it in a minute; it has "
                     f"{sum(len(summ[k].split()) for k in SUMMARY_KEYS)}")
    looks = {e["data"]["id"]: e for e in ev if e["kind"] == "look.run"}
    cited = lead["evidence"] if isinstance(lead["evidence"], list) else []
    p += estimate_problems(lead["estimate"], cited, looks, x)
    if not cited:
        p.append("`evidence` lists the looks the lead rests on (LOOK-001, ...): a lead with no look behind it is a guess")
    for lid in cited:
        if lid not in looks:
            p.append(f"`evidence` names {lid}, which is not in the log")
        elif looks[lid]["data"]["exit_code"] != 0:
            p.append(f"`evidence` names {lid}, which failed (exit {looks[lid]['data']['exit_code']})")
    choices = {e["data"]["id"] for e in ev if e["kind"] == "choice.recorded"}
    placed = []
    for key, word in (("choices_that_would_change_it", "how"), ("choices_that_would_not", "why")):
        entries = lead[key] if isinstance(lead[key], list) else None
        if entries is None:
            p.append(f"`{key}` is a list")
            continue
        for c in entries:
            if not isinstance(c, dict) or not c.get("choice") or not str(c.get(word) or "").strip():
                p.append(f"each entry of `{key}` is {{choice: CHOICE-001, {word}: words}}")
            elif c["choice"] not in choices:
                p.append(f"`{key}` names {c['choice']}, which is not in the log")
            else:
                placed.append(c["choice"])
    for cid in sorted(choices - set(placed)):
        p.append(f"{cid} is recorded in the log and the lead does not say whether it would change the answer")
    for cid in sorted({c for c in placed if placed.count(c) > 1}):
        p.append(f"{cid} is listed twice")
    if not isinstance(lead["pitfalls"], list):
        p.append("`pitfalls` is a list (empty when none was met)")
    drawn = {f["file"]: e["data"]["id"] for e in ev if e["kind"] == "look.run" for f in e["data"].get("figures") or []}
    for fig in lead.get("figures") or [] if isinstance(lead.get("figures", []), list) else [None]:
        if not isinstance(fig, dict) or not fig.get("file") or not str(fig.get("shows") or "").strip():
            p.append("each entry of `figures` is {file: figures/name.svg, shows: what the picture shows, in words}")
        elif fig["file"] not in drawn:
            p.append(f"`figures` names {fig['file']}, which no logged look drew (a figure is a file a look wrote into figures/)")
        elif drawn[fig["file"]] not in cited:
            p.append(f"`figures` names {fig['file']}, drawn by {drawn[fig['file']]}, which `evidence` does not cite")
    stub = lead["proposed_plan"]
    if not isinstance(stub, dict):
        p.append("`proposed_plan` is a mapping")
    else:
        p += [f"`proposed_plan.{k}` is missing" for k in PLAN_STUB_KEYS if not str(stub.get(k) or "").strip()]
        if str(stub.get("question") or "").strip() and not str(stub["question"]).strip().endswith("?"):
            p.append("`proposed_plan.question` is one sentence ending in a question mark")
    return p


# A number as a lead may quote it, in the forms this tool reads (the description at the top lists them): 7.7777, .8888, 8,8888, 8.888e0, 88888e-4, and
# with a gap before the point (8 .8888). What stands before or after it (a letter, a unit, a sign) does not hide it.
QUOTED = re.compile(r"(?<![\d.,])(?:\d+\s+\.\d+|(?:\d+,\d+|\d*\.\d+)(?:[eE][+-]?\d+)?|(?<![A-Za-z])\d+[eE][+-]?\d+)")
PERCENT = re.compile(r"(?<![\d.,])(\d+)\s*(?:%|per ?cent\b|per-cent\b)", re.I)  # a whole number given as a share
PRINTED = re.compile(r"(?<![\d.])(?:\d+,\d+|\d*\.\d+|\d+)(?:[eE][+-]?\d+)?(?!\d)")  # a number as a look printed it, whole
# a page under one of these is somebody's working file, whatever wiki it was put in
NOT_KNOWLEDGE = ("explorations", "looks", "record", "knowledge-queue", "knowledge-queue-reviews", "studies", "finding-draft", "review",
                 "hand-over", "methods", "receipts", "verdicts", "notes")
DECIMAL_MARKS = dict.fromkeys(map(ord, "\u00b7\u066b\u2027\u2219\u22c5\u30fb\uff0e\u2024\u02d9\u0387"), ".")  # what else stands for a decimal point
SPLIT = re.compile(r"(\d)\.\s+(\d{3,})")              # 7. 7777
RATIO = re.compile(r"(?<![\d.,/])(\d+)\s*/\s*(10{2,})(?![\d/])")  # 77777/10000: a decimal written as a division by a power of ten


def number_forms(text: str) -> str:
    """A lead's words with the other ways of writing a number with a fraction turned into the plain one, so that the
    check below reads them: a look-alike of the decimal point, a gap after the point, a division by a power of ten.
    The check reads these forms and the ones QUOTED names; a number written out in words it does not read."""
    import unicodedata
    text = unicodedata.normalize("NFKC", text).translate(DECIMAL_MARKS)
    text = SPLIT.sub(r"\1.\2", text)

    def as_decimal(m) -> str:
        digits, zeros = m.group(1), len(m.group(2)) - 1
        digits = digits.rjust(zeros + 1, "0")
        return f"{digits[:-zeros]}.{digits[-zeros:]}"
    return RATIO.sub(as_decimal, text)


def as_written(number: str) -> str:
    """One spelling for comparing: no gap, a point for a decimal comma, a small e."""
    return re.sub(r"\s+", "", number).replace(",", ".").lower()


# Numbers a method names that are not results: the normal quantiles and the usual levels, and those levels as shares. They
# pass without a receipt in the lead's method text (how it was found, the choices, the pitfalls, a quoted plan sentence),
# never where it says what looks true. A count written with a thousands comma there (5,000 draws) is a whole number.
CONSTANTS = ("1.645", "1.96", "2.576", "0.05", "0.01", "0.95", "0.99")
CONSTANT_SHARES = ("90", "95", "99")
COUNT = re.compile(r"(?<![\d.,])\d{1,3}(?:,\d{3})+(?![\d.,])(?=\s+[A-Za-z])")
LOOK_NAMED = re.compile(r"\bLOOK-\d{3,}\b")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def own_words(lead: dict) -> list:
    """The lead's own words: everything but the proposed plan, whose numbers are proposals and not things that were seen
    (a plan sentence that names a look quotes it, and is read by `plan_quotes`)."""
    return result_words(lead) + method_words(lead)


def result_words(lead: dict) -> list:
    """Where the lead says what it saw: every number there is a result."""
    texts = [str(lead.get(k)) for k in ("what_looks_true", "what_does_not_hold", "open_explanations") if lead.get(k)]
    texts += [str(v) for v in (lead.get("summary") or {}).values()] if isinstance(lead.get("summary"), dict) else []
    texts += [str(f.get("shows")) for f in lead.get("figures") or [] if isinstance(f, dict)]
    return texts


def method_words(lead: dict) -> list:
    """Where the lead says how: a number there may also be a listed constant or a count."""
    texts = [str(lead.get("how_it_was_found"))] if lead.get("how_it_was_found") else []
    texts += [str(t) for t in lead.get("pitfalls") or []]
    texts += [str(c.get("how") or c.get("why")) for key in ("choices_that_would_change_it", "choices_that_would_not")
              for c in lead.get(key) or [] if isinstance(c, dict)]
    return texts


def plan_quotes(lead: dict) -> list:
    """(sentence, the looks it names) for each sentence of the proposed plan that names a look: it quotes that look, so its
    numbers are checked against what the look printed. A sentence that names no look proposes, and is not checked."""
    out = []
    for v in (lead.get("proposed_plan") or {}).values() if isinstance(lead.get("proposed_plan"), dict) else []:
        for sentence in SENTENCE_END.split(" ".join(str(v).split())):
            named = sorted(set(LOOK_NAMED.findall(sentence)))
            if named:
                out.append((sentence, named))
    return out


def loose_in(text: str, backed: set, method: bool) -> set:
    t = number_forms(COUNT.sub(" ", text) if method else text)
    out = {n.strip() for n in QUOTED.findall(t) if as_written(n) not in backed and not (method and as_written(n) in CONSTANTS)}
    out |= {m.group(0).strip() for m in PERCENT.finditer(t) if m.group(1) not in backed and not (method and m.group(1) in CONSTANT_SHARES)}
    return out


def backing_pages(x: Exploration, ev: list) -> list:
    """The pages recorded as read that can back a number: each stands, unchanged, inside a wiki that `known` listed,
    and is not a file of this exploration, of a queue of drafts or of any role's own place. A page the explorer could
    have written (a note in `looks/`, an account in `record/`, a draft) backs nothing."""
    wikis = {Path(os.path.normpath(x.d / b)).resolve() for e in ev if e["kind"] == "knowledge.listed" for b in e["data"].get("bundles") or []}
    out = []
    for e in ev:
        if e["kind"] == "knowledge.read":
            f = Path(os.path.normpath(x.d / e["data"]["path"])).resolve()
            if (f.is_file() and sf.sha_file(f) == e["data"]["sha256"] and any(f.is_relative_to(w) for w in wikis)
                    and not f.is_relative_to(x.d) and not set(f.parts) & set(NOT_KNOWLEDGE)):
                out.append(f)
    return out


def unbacked_numbers(x: Exploration, lead: dict, ev: list | None = None) -> list:
    """Numbers in the lead's own words that no look it cites printed and no knowledge page recorded as read holds.
    A number counts only when it was printed whole and in the form the lead gives it: 1.4 is not backed by a look that
    printed 1.4826, and .8888 is not backed by 0.8888. A whole number given as a share (105 percent) is checked too."""
    def printed(texts: list) -> set:
        return {as_written(n) for t in texts for n in PRINTED.findall(t)}

    def out_of(lid: str) -> list:
        f = x.d / f"receipts/{lid}.out.txt"
        return [f.read_text(errors="replace")] if re.fullmatch(r"LOOK-\d{3,}", lid) and f.is_file() else []
    pages = printed([f.read_text(errors="replace") for f in backing_pages(x, ev or [])])
    backed = printed([t for lid in lead.get("evidence") or [] for t in out_of(str(lid))]) | pages
    loose = {n for t in result_words(lead) for n in loose_in(t, backed, False)}
    loose |= {n for t in method_words(lead) for n in loose_in(t, backed, True)}
    logged = {e["data"]["id"] for e in ev or [] if e["kind"] == "look.run"}
    for sentence, named in plan_quotes(lead):
        quoted = printed([t for lid in named if lid in logged for t in out_of(lid)]) | pages
        loose |= {f"{n} (in the proposed plan, in a sentence that quotes {', '.join(named)})" for n in loose_in(sentence, quoted, True)}
    return sorted(loose)


def estimate_problems(est, cited: list, looks: dict, x=None) -> list:
    """The lead's `estimate`: its value and the two ends of its interval, each a number the named look printed, the interval's level,
    and the units in words; or `{none: why}`, when what the lead found has no estimate with an interval (a count, a description)."""
    shape = ("`estimate` is the lead's headline: {value: N, low: N, high: N, level: 0.95, units: words, look: LOOK-00N}, each number "
             "as the look printed it; or {none: why the lead has no estimate with an interval, in words}")
    if isinstance(est, dict) and set(est) == {"none"}:
        return [] if len(str(est["none"] or "").split()) >= 5 else ["`estimate.none` says in words (five or more) why there is no estimate"]
    if not isinstance(est, dict) or set(est) != set(ESTIMATE_KEYS):
        return [shape]
    p = []
    if est["look"] not in cited or est["look"] not in looks:
        return [f"`estimate.look` names a look the lead cites under `evidence` ({est['look']} is not one)"]
    if not all(isinstance(est[k], (int, float)) and not isinstance(est[k], bool) for k in ("value", "low", "high", "level")):
        return ["`estimate`: `value`, `low`, `high` and `level` are numbers"]
    if not est["low"] <= est["value"] <= est["high"]:
        p.append("`estimate`: the value lies inside its interval (low, value, high)")
    if not 0 < est["level"] < 1:
        p.append("`estimate.level` is the interval's level, between 0 and 1, such as 0.95")
    if len(str(est["units"] or "").split()) < 1:
        p.append("`estimate.units` gives the units in words")
    if x is not None:
        shown = printed_by(x, est["look"])
        p += [f"`estimate.{k}` is {est[k]}, which {est['look']} did not print" for k in ("value", "low", "high") if float(est[k]) not in shown]
    return p


def printed_by(x, lid: str) -> set:
    """Every number a look printed, with its sign, as a float."""
    f = x.d / f"receipts/{lid}.out.txt"
    text = f.read_text(errors="replace") if re.fullmatch(r"LOOK-\d{3,}", str(lid)) and f.is_file() else ""
    return {float(m) for m in re.findall(r"-?\d*\.?\d+(?:[eE][+-]?\d+)?", text.replace("\u2212", "-"))}


def estimate_line(lead: dict) -> str:
    """The lead's headline in words: the estimate and its interval first."""
    est = lead.get("estimate")
    if not isinstance(est, dict):
        return ""
    if "none" in est:
        return f"**The estimate.** None with an interval: {' '.join(str(est['none']).split())}"
    return (f"**The estimate.** {est['value']:g} {est['units']} ({est['level'] * 100:g} percent interval {est['low']:g} to {est['high']:g}), "
            f"from {est['look']}.")


LEAD_STANDS = ("**How it stands.** A preliminary result from exploring, tested on nothing: it waits for a review, then for your answer to "
               "the question: is it worth testing?")


def one_screen(lead: dict, settings: dict | None = None) -> list:
    """The top of lead.md, the same one screen a study's RESULT.md is (definition 0.49.0): the estimate with its interval, how it stands,
    what looks true and how strong the evidence is, the figures the settings allow, the caveats that would change the conclusion (what it
    cannot settle, then the choices that would change it), and the sections the settings add. Every number is one the lead's checks
    already hold to a look."""
    page = (settings or sf.output_settings_of())["result_page"]
    summ = lead.get("summary") or {}
    out = ["## In short", "", *([estimate_line(lead), ""] if lead.get("estimate") else []), LEAD_STANDS, "",
           f"**What looks true.** {' '.join(str(summ.get('looks_true')).split())}", "",
           f"**How strong the evidence is.** {' '.join(str(summ.get('how_strong')).split())}", ""]
    for fig in (lead.get("figures") or [])[:page["figures"]]:
        if not str(fig.get("file")).endswith(PAGE):
            out += [f"![{fig['shows']}]({fig['file']})", ""]
    caveats = [summ.get("cannot_settle")] + [c.get("how") for c in lead.get("choices_that_would_change_it") or [] if isinstance(c, dict)]
    cap = lambda c: (lambda t: t[:1].upper() + t[1:])(" ".join(str(c).split()))  # noqa: E731  (0.49.1: a caveat starts with a capital)
    out += [sf.CAVEATS_HEAD, ""] + [f"- {a_sentence(cap(c))}" for c in caveats[:page["caveats"]] if str(c or "").strip()] + [""]
    for head in page["sections"]:
        out += [f"### {head}", "", " ".join(str((lead.get("sections") or {}).get(head) or "").split()), ""]
    return out + ["The rest of this page is the preliminary result in full, with every choice and number behind it.", ""]


def one_screen_problems(lead: dict) -> list:
    """Why the top of lead.md would not be the one screen the scientist's settings allow."""
    page = sf.output_settings_of()["result_page"]
    p = []
    sec = lead.get("sections") or {}
    if page["sections"] or sec:
        if not isinstance(sec, dict) or set(map(str, sec)) != set(page["sections"]) or not all(str(v or "").strip() for v in sec.values()):
            p.append("`sections` gives words for exactly the sections the scientist's settings add to the one screen ("
                     + (", ".join(page["sections"]) or "none") + ")")
            return p
    n = sf.page_words("\n".join(one_screen(lead)[2:-2]))
    if n > page["words"]:
        p.append(f"the one screen at the top of lead.md (the estimate, what looks true, how strong, what cannot be settled and the "
                 f"choices that would change it) takes {n} words, and the settings allow {page['words']}: say them in fewer")
    return p


def render_lead(lead: dict) -> str:
    sa, tried = lead["set_aside"], lead["tried"]
    w = sa.get("window")
    aside = (f"{sa['how']}: {w['start']} to {'onward (the window stays open)' if w.get('open_ended') else w['end']}" if w
             else f"{sa['how']}: {', '.join(sa.get('sites') or sa.get('releases') or []) or 'nothing'}")
    if sa.get("cut_off"):
        aside += (f", after the cut-off {sa['cut_off']} (the working data was bound by checksum at the start, {len(sa.get('bound') or [])} "
                  "file(s), and a look at a file that changed or holds a later date is refused)")
    order = lead.get("order") or {"sequence": [], "choices": {}, "choices_recorded_after_looks": 0, "choices_in_all": 0}
    summ = lead.get("summary") or {}
    lines = [f"# Preliminary result from {lead['exploration']} (exploring; version {lead['version']})", "", BANNER, ""]
    if summ:
        lines += one_screen(lead)
    lines += [f"**The question.** {lead['question']}", "",
             f"**What looks true.** {lead['what_looks_true'].strip()}", ""]
    if lead.get("what_does_not_hold"):
        lines += [f"**What does not hold.** {lead['what_does_not_hold'].strip()}", ""]
    if lead.get("open_explanations"):
        lines += [f"**Open explanations, not things seen.** {lead['open_explanations'].strip()}", ""]
    lines += [f"**How it was found.** {lead['how_it_was_found'].strip()}", "",
              f"**How many things were tried.** {tried['looks']} looks were run and logged, {tried['failed']} of them failed, and "
              f"{tried['refused']} more {'was' if tried['refused'] == 1 else 'were'} refused at the fence. The preliminary result rests on {', '.join(lead['evidence'])}. The count is "
              "taken from the exploration log, not from memory."
              + (f" The looks themselves declare {tried['comparisons_declared']} comparisons inside them (fits, cuts, groups)."
                 if tried.get("comparisons_declared") else "")
              + (f" {lead['fenced']['in_a_scratch_folder_only']} of the looks ran in a scratch folder only, with no kernel fence: on that "
                 "machine a script could open any file its user can, and the tool would not have seen it."
                 if (lead.get("fenced") or {}).get("in_a_scratch_folder_only") else ""), "",
              f"**What was held out, and never looked at.** {aside}. Why: {a_sentence(sa.get('why') or 'not said')}"
              + (f" Neither explored nor held out, and so protected by nothing: {sa['in_neither']['start']} to {sa['in_neither']['end']}."
                 if sa.get("in_neither") else ""), "",
              f"**What was explored.** {a_sentence(sa['working'].get('description') or 'see the log')}"
              + (" Working data outside the exploration, as declared at its start: " + ", ".join(f"`{q}`" for q in sa["working"]["places"]) + "."
                 if sa["working"].get("places") else ""), ""]
    for fig in lead.get("figures") or []:
        lines += [f"[Open the notebook page: {fig['shows']}]({fig['file']})" if str(fig["file"]).endswith(PAGE) else f"![{fig['shows']}]({fig['file']})", "",
                  f"*Figure, drawn by {fig.get('look')}: {fig['shows']}*", ""]
    if lead.get("corrections"):
        lines += ["## Corrections of wording since this version was recorded", "",
                  "No number was changed by any of these, except where a correction says it took a tidy a review named: such a "
                  "correction may add a count's wording or put right a copying error the review named, and its numbers are checked "
                  "against the looks.", ""]
        lines += [f"- Correction {c['n']}: \"{c['old']}\" now reads \"{c['new']}\". Why: {c['why']}"
                  + (f" (taking tidy {c['tidy']['point']} of REVIEW-{c['tidy']['review']:03d})" if c.get("tidy") else "") for c in lead["corrections"]] + [""]
    if "told_the_agent" in lead:
        lines += ["## What you told the agent", ""]
        lines += [f"- *{t['question']}* {t['answer']}" for t in lead["told_the_agent"]] or [
            "Nothing: no judgement call was put to the scientist before this version, because the preliminary result names no choice that would change the answer."]
        lines += [""]
    lines += ["## The order of looks and choices, from the log", "",
              (", then ".join(order["sequence"]) or "nothing yet") + ".", "",
              f"{order['choices_recorded_after_looks']} of {order['choices_in_all']} choices were written into the log after one or "
              "more looks had run. The log knows when a choice was written down, not when it was made: a choice written down "
              "after a look was either made knowing what the look showed or made earlier and logged late, and it is read as the first.", "",
              "## Choices that would change it", ""]
    by_id = {c["id"]: c for c in lead["choices"]}

    def when(cid: str) -> str:
        o = order["choices"].get(cid)
        if not o:
            return ""
        return (f" Written down after {o['after']}, when {o['after_looks']} look(s) had run." if o["after_looks"]
                else " Written down before any look.")

    for c in lead["choices_that_would_change_it"]:
        full = by_id[c["choice"]]
        lines += [f"- **{c['choice']}: {full['choice']}** Alternatives: {'; '.join(full['alternatives'])}. Rests on: "
                  f"{full['rests_on']}. How it would change the answer: {c['how']}{when(c['choice'])}"]
    lines += ["", "## Choices that would not", ""]
    for c in lead["choices_that_would_not"]:
        full = by_id[c["choice"]]
        lines += [f"- **{c['choice']}: {full['choice']}** Alternatives: {'; '.join(full['alternatives'])}. Why not: {c['why']}{when(c['choice'])}"]
    lines += ["", "## Pitfalls met", ""] + ([f"- {x}" for x in lead["pitfalls"]] or ["- none recorded"])
    lines += ["", "## What is published", ""] + common.published_lines(lead.get("published"))
    lines += ["", "## Knowledge read before looking", ""]
    lines += [f"- `{k['path']}`: {'signed by ' + ', '.join(k['signed_by']) if k['signed'] else 'NOT SIGNED (status ' + str(k['status']) + ')'}"
              + (" (skimmed, not read whole)" if k.get("depth") == "skimmed" else "")
              + (" (read, though the search did not list it)" if k.get("listed") is False else "")
              + (f". Takes from it: {k['takes']}" if k.get("takes") else "") for k in lead["knowledge_read"]] or ["- none recorded as read"]
    if lead.get("listed_not_read"):
        lines += ["", "Listed by the search and not recorded as read: " + ", ".join(f"`{q}`" for q in lead["listed_not_read"]) + "."]
    stub = lead["proposed_plan"]
    lines += ["", "## Proposed plan for a confirming study (a stub, to be written properly at the plan stage)", "",
              f"- **Question:** {stub['question']}", f"- **Quantity estimated:** {stub['quantity_estimated']}",
              f"- **The difference that matters:** {stub['difference_that_matters']}", f"- **Rule, sketched:** {stub['rule_sketch']}"]
    lines += [f"- **{k.replace('_', ' ').capitalize()}:** {v}" for k, v in stub.items() if k not in PLAN_STUB_KEYS]
    lines += ["", f"Hold-out data for that study: only what this exploration held out ({aside}). The explored data is working data there.",
              "", f"*Status: {LEAD_STATUS_WORDS}. The exploration log's fingerprint when it was recorded is in lead.json.*", ""]
    return "\n".join(lines)


def cmd_lead(x: Exploration, a) -> None:
    ev = x.events()
    start = x.started()
    if breached(ev):
        raise Refused("this exploration is spoiled (set-aside data reached it); no lead comes from it")
    if not reviewers(ev, len(ev)):
        raise Refused("no reviewer is named for this exploration. Whoever coordinates the work names the reviewer before a lead "
                      "exists (`explore.py reviewer --by <the coordinating agent> --reviewer agent:review-...`), so that the "
                      "name a review comes under was not chosen by the author once the lead was written. Hand the exploration "
                      "back for that, then record the lead")
    src = Path(a.file).resolve()
    if not src.is_file():
        raise Refused(f"the lead file {a.file} does not exist")
    try:
        given = yaml.safe_load(src.read_text())
    except yaml.YAMLError as err:
        raise Refused(f"the lead file does not parse as YAML: {err}")
    problems = lead_problems(given, ev, x)
    problems += one_screen_problems(given) if not problems else []
    if problems:
        raise Refused("the lead is not complete: " + "; ".join(problems))
    loose = unbacked_numbers(x, given, ev)
    if loose:
        raise Refused("the lead quotes numbers that none of the looks it cites under `evidence` printed (whole, digit for digit), "
                      "that no page of a listed wiki recorded as read holds, and, in a sentence of the proposed plan that names a look, "
                      "that the look named did not print: " + "; ".join(loose[:12])
                      + ". Every number in a lead comes from a look or a page of the knowledge base that was read; cite the look, "
                      "run it, or quote the number as it was printed: not rounded, not in another form (a decimal comma, an "
                      "exponent, a missing zero), and a share (`5 percent`) only when a look printed that number")
    drawn = {f["file"]: (e["data"]["id"], f["sha256"]) for e in ev if e["kind"] == "look.run" for f in e["data"].get("figures") or []}
    for fig in given.get("figures") or []:
        if sf.sha_file(x.d / fig["file"]) != drawn[fig["file"]][1]:
            raise Refused(f"{fig['file']} is not the picture {drawn[fig['file']][0]} drew; a figure in a lead is the file the look left")
    if given.get("figures"):
        given = {**given, "figures": [{**fig, "look": drawn[fig["file"]][0], "sha256": drawn[fig["file"]][1]} for fig in given["figures"]]}
    unjudged = [c["choice"] for c in given["choices_that_would_change_it"] if c["choice"] not in choices_judged(ev)]
    if unjudged:
        raise Refused(f"the lead says {', '.join(unjudged)} would change the answer, and no judgement call on "
                      + ("it" if len(unjudged) == 1 else "them") + " has been put to the scientist and answered. A method choice that "
                      "decides the answer is the scientist's call: the coordinating agent puts it to them in plain words, with the options "
                      "and the effect of each on the answer (`explore.py ask-the-scientist`), and records their answer in their words "
                      "(`told-the-agent --about judgement-call`); then the lead is recorded, before its first review")
    version = count(ev, "lead.recorded") + 1
    reads = [e["data"] for e in ev if e["kind"] == "knowledge.read"]
    lead = {"kind": "lead", "status": LEAD_STATUS, "version": version, "exploration": start["data"]["id"],
            "question": start["data"]["question"], "request_sha": start["data"]["request"]["sha"], **given,
            "tried": {"looks": count(ev, "look.run"), "failed": sum(1 for e in ev if e["kind"] == "look.run" and e["data"]["exit_code"] != 0),
                      "refused": count(ev, "look.refused"), "ids": [e["data"]["id"] for e in ev if e["kind"] == "look.run"],
                      "comparisons_declared": sum(int(e["data"].get("comparisons_declared") or 0) for e in ev if e["kind"] == "look.run")},
            "fenced": fence_counts(ev),
            "choices": [{k: e["data"][k] for k in ("id", "choice", "alternatives", "rests_on", "look")} for e in ev if e["kind"] == "choice.recorded"],
            "order": order_of(ev),
            "knowledge_read": [{k: r.get(k) for k in ("path", "sha256", "status", "signed", "signed_by", "takes", "depth", "listed", "base", "base_commit")} for r in reads],
            "listed_not_read": listed_not_read(ev),
            "set_aside": start["data"]["set_aside"], "log_fingerprint": f"{ev[-1]['seq']}:{ev[-1]['hash']}",
            "told_the_agent": [{"question": q, "answer": t} for q, t in told_in_words(ev)]}
    sha = write_json(x.d / "lead.json", lead)
    md = render_lead(lead)
    (x.d / "lead.md").write_text(md)
    (x.d / "leads").mkdir(exist_ok=True)
    shutil.copyfile(x.d / "lead.json", x.d / "leads" / f"lead-v{version}.json")
    shutil.copyfile(x.d / "lead.md", x.d / "leads" / f"lead-v{version}.md")
    x.add(a.by, "lead.recorded", {"version": version, "json_sha": sha, "md_sha": sf.sha_file(x.d / "lead.md"),
                                  "source_sha": sf.sha_file(src), "tried": lead["tried"]})
    for line in sf.flags_in_words([f for f in lead_overclaiming(x, x.events()) if f["what"] == "lead.md"]):
        print(f"overclaiming check (a warning, not a refusal): {line}")
    if "published" not in given:
        print(f"lead check (a warning, not a refusal): {NO_PUBLISHED}")
    print(f"lead version {version} recorded ({WAY}): lead.md, lead.json. {lead['tried']['looks']} looks behind it. "
          "Next: a review agent that did none of this picks holes in it. Do not `end` yet: an exploration ends as a lead "
          "only after its latest lead has been reviewed.")


NO_PUBLISHED = ("the lead has no `published` section: a scientist starts from what is published. Search published work (web search where "
                "the session has it), cite what bears on the question with links, and never make a citation up; with nothing found, say "
                "what was searched (`none_found`), and with no search to hand, say so (`no_search`)")


def lead_overclaiming(x: Exploration, ev: list) -> list:
    """The overclaiming check of an exploration: the lead as it stands and every review of it. A lead is tested on nothing, so
    `confirms` is always flagged. A warning: nothing is refused on it."""
    name, listing = sf.overclaiming_listing(sf.FACTORY, "exploration")
    if not name or not lead_on_file(ev):
        return []
    flags = sf.overclaiming_flags((x.d / "lead.md").read_text(errors="replace"), listing, False, "lead.md")
    for e in ev:
        if e["kind"] == "review.verdict" and (x.d / e["data"]["file"]).is_file():
            flags += sf.overclaiming_flags((x.d / e["data"]["file"]).read_text(errors="replace"), listing, False, e["data"]["file"])
    return flags


def cmd_correct(x: Exploration, a) -> None:
    """One phrase of the recorded lead replaced, without a new version: for a slip of wording seen after recording.
    No number may change, the old words must be there exactly once, and the lead shows the old and the new."""
    ev = x.events()
    x.started()
    lead_ev, on_file = last(ev, "lead.recorded"), lead_on_file(ev)
    if not lead_ev:
        raise Refused("no lead is recorded; there is nothing to correct")
    old, new, why = str(a.old or ""), str(a.new or ""), str(a.why or "").strip()
    if not old.strip() or not new.strip() or old == new or not why:
        raise Refused("a correction names the words as they stand (`--old`), the words to put in their place (`--new`) and why (`--why`)")
    if max(len(old), len(new)) > 300:
        raise Refused("a correction is one phrase (300 characters at most); a larger change is a new version of the lead")
    digits = lambda t: re.findall(r"\d+|[.,](?=\d)|(?<=\d)[eE](?=[+-]?\d)|(?<=[eE])[+-](?=\d)|%|\bper ?cent\b", t)  # noqa: E731
    tidy = tidy_named(ev, getattr(a, "tidy", None))
    if digits(old) != digits(new):
        ce = (tidy or {}).get("point", {}).get("copying_error")
        if ce and ce["lead_says"] in old and digits(new) == digits(old.replace(ce["lead_says"], ce["printed"])):
            pass  # the copying error the review named, put right; the corrected lead's numbers are checked against the looks below
        elif tidy and added_counts_only(digits(old), digits(new)):
            pass  # a count's wording, as the tidy asked ("in 6" to "in 6 of the 42"): every number that stood still stands
        else:
            raise Refused("a correction changes words, never numbers: the numbers in `--old` and `--new` differ. A changed number "
                          "is a new version of the lead, which is reviewed again"
                          + ("; under `--tidy` a correction may add a count's wording, or put right the copying error the point names "
                             "(`copying-error` in the review's points)" if tidy else
                             ". A tidy the review that stands named may change a count's wording (`--tidy REVIEW-NNN:POINT`)"))
    for rx, instead in MISLEADING:
        if rx.search(new):
            raise Refused(f"the new words say `{rx.search(new).group(0)}`: {instead}")
    for name, key in (("lead.json", "json_sha"), ("lead.md", "md_sha")):
        if sf.sha_file(x.d / name) != on_file["data"][key]:
            raise Refused(f"{name} is not the lead that was recorded; nothing is corrected")
    lead = json.loads((x.d / "lead.json").read_text())
    lead.pop("way", None)
    spots = 0

    def swap(v):
        nonlocal spots
        if isinstance(v, str):
            spots += v.count(old)
            return v.replace(old, new)
        if isinstance(v, list):
            return [swap(i) for i in v]
        if isinstance(v, dict):
            return {k: swap(i) for k, i in v.items()}
        return v

    words = ("summary", "what_looks_true", "how_it_was_found", "what_does_not_hold", "open_explanations", "pitfalls",
             "choices_that_would_change_it", "choices_that_would_not", "proposed_plan")
    for k in words:
        if k in lead:
            lead[k] = swap(lead[k])
    if spots != 1:
        raise Refused(f"the words in `--old` stand {spots} time(s) in the lead's own words; a correction names words that stand there exactly once")
    if tidy:
        loose = unbacked_numbers(x, lead, ev)
        if loose:
            raise Refused("the corrected lead would quote numbers that none of the looks it cites printed: " + "; ".join(loose[:6])
                          + ". Nothing was corrected")
    n = len(lead.get("corrections") or []) + 1
    took = {"review": tidy["review"], "point": tidy["point"]["n"]} if tidy else None
    lead["corrections"] = list(lead.get("corrections") or []) + [{"n": n, "old": old, "new": new, "why": why, "by": a.by, "at": sf.now(),
                                                                   **({"tidy": took} if took else {})}]
    sha = write_json(x.d / "lead.json", lead)
    (x.d / "lead.md").write_text(render_lead(lead))
    version = lead_ev["data"]["version"]
    shutil.copyfile(x.d / "lead.json", x.d / "leads" / f"lead-v{version}-correction-{n}.json")
    shutil.copyfile(x.d / "lead.md", x.d / "leads" / f"lead-v{version}-correction-{n}.md")
    x.add(a.by, "lead.corrected", {"version": version, "n": n, "old": old, "new": new, "why": why, "json_sha": sha,
                                   "md_sha": sf.sha_file(x.d / "lead.md"), **({"tidy": took} if took else {})})
    print(f"lead version {version} corrected ({WAY}; correction {n}): one phrase, "
          + (f"taking tidy {took['point']} of REVIEW-{took['review']:03d}, which still stands. " if took else "no number changed. ")
          + "The lead file you wrote (lead.yaml) is yours to bring in line, so a later version starts from the corrected words."
          + (" A review recorded before this correction no longer covers the lead: it is reviewed again before the exploration "
             "ends as a lead." if not took and any(e["kind"] == "review.verdict" and e["seq"] > lead_ev["seq"] for e in ev) else ""))


def tidy_named(ev: list, named) -> dict | None:
    """{review, point} for `--tidy REVIEW-NNN:POINT`: a tidy of the review that stands on the lead as it stands, or a refusal."""
    if not named:
        return None
    m = re.fullmatch(r"(?:REVIEW-)?0*(\d+):(\d+)", str(named).strip(), re.I)
    if not m:
        raise Refused("`--tidy` names the review and its point as REVIEW-NNN:POINT, such as REVIEW-003:2")
    n, k = int(m.group(1)), int(m.group(2))
    r = standing_review(ev)
    if not r or r["data"]["n"] != n or r["seq"] < last(ev, "lead.recorded")["seq"]:
        raise Refused(f"REVIEW-{n:03d} is not the review that covers the lead as it stands: a tidy is taken from the review that stands")
    point = next((p for p in points_of(r) if p["n"] == k), None)
    if not point:
        raise Refused(f"REVIEW-{n:03d} has no point {k}")
    if point["weight"] != common.TIDIES:
        raise Refused(f"point {k} of REVIEW-{n:03d} changes the conclusion: it is answered by a new version of the lead, not a correction")
    return {"review": n, "point": point}


def added_counts_only(old: list, new: list) -> bool:
    """Every number of the old words stands in the new, in order, and what is added is whole numbers only (a count's wording)."""
    it = iter(new)
    if not all(any(t == u for u in it) for t in old):
        return False
    rest = list(new)
    for t in old:
        rest.remove(t)
    return all(t.isdigit() for t in rest)
