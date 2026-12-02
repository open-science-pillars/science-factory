# Part of tools/explore.py: the preliminary result: its numbers checked against the analyses, its words, and a correction. Not a tool and not a module of its own: explore.py runs this file from its source
# text in its own globals at the place it stood (`_part("preliminary_result")`), so every name here is the tool's and the tool's are its.

def a_sentence(text) -> str:
    """Text the agent gave, ended with a full stop when it has none, so a sentence of the tool's after it does not run on (0.48.1)."""
    s = " ".join(str(text or "").split())
    return s if not s or s[-1] in ".!?" else s + "."


def preliminary_result_problems(preliminary_result, ev: list, x=None) -> list:
    if not isinstance(preliminary_result, dict):
        return ["the preliminary result file is not a mapping"]
    p = [f"`{k}` is missing" for k in PRELIMINARY_RESULT_KEYS if k not in preliminary_result]
    p += [f"`{k}` is not a key of a preliminary result" for k in preliminary_result if k not in PRELIMINARY_RESULT_KEYS + PRELIMINARY_RESULT_OPTIONAL]
    if p:
        return p
    if "published" in preliminary_result:
        p += common.published_problems(preliminary_result["published"])
    for k in ("what_does_not_hold", "open_explanations"):
        if k in preliminary_result and (not isinstance(preliminary_result[k], str) or not preliminary_result[k].strip()):
            p.append(f"`{k}`, when given, is words: leave the key out when there is nothing to say")
    for rx, instead in MISLEADING:
        hit = rx.search(json.dumps(preliminary_result, ensure_ascii=False))
        if hit:
            p.append(f"the preliminary result says `{hit.group(0)}`: {instead}")
    for k in ("what_seems_true", "how_it_was_found"):
        if not isinstance(preliminary_result[k], str) or len(preliminary_result[k].split()) < 5:
            p.append(f"`{k}` is a sentence or more, in words")
    summ = preliminary_result["summary"]
    if not isinstance(summ, dict) or set(map(str, summ)) != set(SUMMARY_KEYS):
        p.append("`summary` is the preliminary result in a minute, with exactly these keys: " + ", ".join(SUMMARY_KEYS)
                 + " (what seems true, how strong the evidence is, what it cannot settle)")
    else:
        short = [k for k in SUMMARY_KEYS if not isinstance(summ[k], str) or len(summ[k].split()) < 5]
        if short:
            p.append("each part of `summary` is a sentence, in words: " + ", ".join(short))
        elif sum(len(summ[k].split()) for k in SUMMARY_KEYS) > SUMMARY_WORDS:
            p.append(f"`summary` is under {SUMMARY_WORDS} words in all, so that a person can read it in a minute; it has "
                     f"{sum(len(summ[k].split()) for k in SUMMARY_KEYS)}")
    analyses = {e["data"]["id"]: e for e in ev if e["kind"] == "analysis.run"}
    cited = preliminary_result["evidence"] if isinstance(preliminary_result["evidence"], list) else []
    p += estimate_problems(preliminary_result["estimate"], cited, analyses, x)
    if not cited:
        p.append("`evidence` lists the analyses the preliminary result rests on (A-001, ...): a preliminary result with no analysis behind it is a guess")
    for lid in cited:
        if lid not in analyses:
            p.append(f"`evidence` names {lid}, which is not in the log")
        elif analyses[lid]["data"]["exit_code"] != 0:
            p.append(f"`evidence` names {lid}, which failed (exit {analyses[lid]['data']['exit_code']})")
    choices = {e["data"]["id"] for e in ev if e["kind"] == "choice.recorded"}
    placed = []
    for key, word in (("choices_that_would_change_it", "how"), ("choices_that_would_not", "why")):
        entries = preliminary_result[key] if isinstance(preliminary_result[key], list) else None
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
        p.append(f"{cid} is recorded in the log and the preliminary result does not say whether it would change the answer")
    for cid in sorted({c for c in placed if placed.count(c) > 1}):
        p.append(f"{cid} is listed twice")
    if not isinstance(preliminary_result["pitfalls"], list):
        p.append("`pitfalls` is a list (empty when none was met)")
    drawn = {f["file"]: e["data"]["id"] for e in ev if e["kind"] == "analysis.run" for f in e["data"].get("figures") or []}
    for fig in preliminary_result.get("figures") or [] if isinstance(preliminary_result.get("figures", []), list) else [None]:
        if not isinstance(fig, dict) or not fig.get("file") or not str(fig.get("shows") or "").strip():
            p.append("each entry of `figures` is {file: figures/name.svg, shows: what the picture shows, in words}")
        elif fig["file"] not in drawn:
            p.append(f"`figures` names {fig['file']}, which no logged analysis drew (a figure is a file an analysis wrote into figures/)")
        elif drawn[fig["file"]] not in cited:
            p.append(f"`figures` names {fig['file']}, drawn by {drawn[fig['file']]}, which `evidence` does not cite")
    stub = preliminary_result["proposed_plan"]
    if not isinstance(stub, dict):
        p.append("`proposed_plan` is a mapping")
    else:
        p += [f"`proposed_plan.{k}` is missing" for k in PLAN_STUB_KEYS if not str(stub.get(k) or "").strip()]
        if str(stub.get("question") or "").strip() and not str(stub["question"]).strip().endswith("?"):
            p.append("`proposed_plan.question` is one sentence ending in a question mark")
    return p


# A number as a preliminary result may quote it, in the forms this tool reads (the description at the top lists them): 7.7777, .8888, 8,8888, 8.888e0, 88888e-4, and
# with a gap before the point (8 .8888). What stands before or after it (a letter, a unit, a sign) does not hide it.
QUOTED = re.compile(r"(?<![\d.,])(?:\d+\s+\.\d+|(?:\d+,\d+|\d*\.\d+)(?:[eE][+-]?\d+)?|(?<![A-Za-z])\d+[eE][+-]?\d+)")
PERCENT = re.compile(r"(?<![\d.,])(\d+)\s*(?:%|per ?cent\b|per-cent\b)", re.I)  # a whole number given as a share
PRINTED = re.compile(r"(?<![\d.])(?:\d+,\d+|\d*\.\d+|\d+)(?:[eE][+-]?\d+)?(?!\d)")  # a number as an analysis printed it, whole
# a page under one of these is somebody's working file, whatever wiki it was put in
NOT_KNOWLEDGE = ("explorations", "analyses", "record", "knowledge-queue", "knowledge-queue-reviews", "studies", "finding-draft", "review",
                 "hand-over", "methods", "output-records", "verdicts", "notes")
DECIMAL_MARKS = dict.fromkeys(map(ord, "\u00b7\u066b\u2027\u2219\u22c5\u30fb\uff0e\u2024\u02d9\u0387"), ".")  # what else stands for a decimal point
SPLIT = re.compile(r"(\d)\.\s+(\d{3,})")              # 7. 7777
RATIO = re.compile(r"(?<![\d.,/])(\d+)\s*/\s*(10{2,})(?![\d/])")  # 77777/10000: a decimal written as a division by a power of ten


def number_forms(text: str) -> str:
    """A preliminary result's words with the other ways of writing a number with a fraction turned into the plain one, so that the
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
# pass without an output record in the preliminary result's method text (how it was found, the choices, the pitfalls, a quoted plan sentence),
# never where it says what seems true. A count written with a thousands comma there (5,000 draws) is a whole number.
CONSTANTS = ("1.645", "1.96", "2.576", "0.05", "0.01", "0.95", "0.99")
CONSTANT_SHARES = ("90", "95", "99")
COUNT = re.compile(r"(?<![\d.,])\d{1,3}(?:,\d{3})+(?![\d.,])(?=\s+[A-Za-z])")
ANALYSIS_NAMED = re.compile(r"\bA-\d{3,}\b")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def own_words(preliminary_result: dict) -> list:
    """The preliminary result's own words: everything but the proposed plan, whose numbers are proposals and not things that were seen
    (a plan sentence that names an analysis quotes it, and is read by `plan_quotes`)."""
    return result_words(preliminary_result) + method_words(preliminary_result)


def result_words(preliminary_result: dict) -> list:
    """Where the preliminary result says what it saw: every number there is a result."""
    texts = [str(preliminary_result.get(k)) for k in ("what_seems_true", "what_does_not_hold", "open_explanations") if preliminary_result.get(k)]
    texts += [str(v) for v in (preliminary_result.get("summary") or {}).values()] if isinstance(preliminary_result.get("summary"), dict) else []
    texts += [str(f.get("shows")) for f in preliminary_result.get("figures") or [] if isinstance(f, dict)]
    return texts


def method_words(preliminary_result: dict) -> list:
    """Where the preliminary result says how: a number there may also be a listed constant or a count."""
    texts = [str(preliminary_result.get("how_it_was_found"))] if preliminary_result.get("how_it_was_found") else []
    texts += [str(t) for t in preliminary_result.get("pitfalls") or []]
    texts += [str(c.get("how") or c.get("why")) for key in ("choices_that_would_change_it", "choices_that_would_not")
              for c in preliminary_result.get(key) or [] if isinstance(c, dict)]
    return texts


def plan_quotes(preliminary_result: dict) -> list:
    """(sentence, the analyses it names) for each sentence of the proposed plan that names an analysis: it quotes that analysis, so its
    numbers are checked against what the analysis printed. A sentence that names no analysis proposes, and is not checked."""
    out = []
    for v in (preliminary_result.get("proposed_plan") or {}).values() if isinstance(preliminary_result.get("proposed_plan"), dict) else []:
        for sentence in SENTENCE_END.split(" ".join(str(v).split())):
            named = sorted(set(ANALYSIS_NAMED.findall(sentence)))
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
    and is not a file of this exploratory study, of a queue of drafts or of any role's own place. A page the explorer could
    have written (a note in `analyses/`, an account in `record/`, a draft) backs nothing."""
    wikis = {Path(os.path.normpath(x.d / b)).resolve() for e in ev if e["kind"] == "knowledge.listed" for b in e["data"].get("bundles") or []}
    out = []
    for e in ev:
        if e["kind"] == "knowledge.read":
            f = Path(os.path.normpath(x.d / e["data"]["path"])).resolve()
            if (f.is_file() and sf.sha_file(f) == e["data"]["sha256"] and any(f.is_relative_to(w) for w in wikis)
                    and not f.is_relative_to(x.d) and not set(f.parts) & set(NOT_KNOWLEDGE)):
                out.append(f)
    return out


def unbacked_numbers(x: Exploration, preliminary_result: dict, ev: list | None = None) -> list:
    """Numbers in the preliminary result's own words that no analysis it cites printed and no knowledge page recorded as read holds.
    A number counts only when it was printed whole and in the form the preliminary result gives it: 1.4 is not backed by an analysis that
    printed 1.4826, and .8888 is not backed by 0.8888. A whole number given as a share (105 percent) is checked too."""
    def printed(texts: list) -> set:
        return {as_written(n) for t in texts for n in PRINTED.findall(t)}

    def out_of(lid: str) -> list:
        f = x.d / f"output-records/{lid}.out.txt"
        return [f.read_text(errors="replace")] if re.fullmatch(r"A-\d{3,}", lid) and f.is_file() else []
    pages = printed([f.read_text(errors="replace") for f in backing_pages(x, ev or [])])
    backed = printed([t for lid in preliminary_result.get("evidence") or [] for t in out_of(str(lid))]) | pages
    loose = {n for t in result_words(preliminary_result) for n in loose_in(t, backed, False)}
    loose |= {n for t in method_words(preliminary_result) for n in loose_in(t, backed, True)}
    logged = {e["data"]["id"] for e in ev or [] if e["kind"] == "analysis.run"}
    for sentence, named in plan_quotes(preliminary_result):
        quoted = printed([t for lid in named if lid in logged for t in out_of(lid)]) | pages
        loose |= {f"{n} (in the proposed plan, in a sentence that quotes {', '.join(named)})" for n in loose_in(sentence, quoted, True)}
    return sorted(loose)


def estimate_problems(est, cited: list, analyses: dict, x=None) -> list:
    """The preliminary result's `estimate`: its value and the two ends of its interval, each a number the named analysis printed, the interval's level,
    and the units in words; or `{none: why}`, when what the preliminary result found has no estimate with an interval (a count, a description)."""
    shape = ("`estimate` is the preliminary result's headline: {value: N, low: N, high: N, level: 0.95, units: words, analysis: A-00N}, each number "
             "as the analysis printed it; or {none: why the preliminary result has no estimate with an interval, in words}")
    if isinstance(est, dict) and set(est) == {"none"}:
        return [] if len(str(est["none"] or "").split()) >= 5 else ["`estimate.none` says in words (five or more) why there is no estimate"]
    if not isinstance(est, dict) or set(est) != set(ESTIMATE_KEYS):
        return [shape]
    p = []
    if est["analysis"] not in cited or est["analysis"] not in analyses:
        return [f"`estimate.analysis` names an analysis the preliminary result cites under `evidence` ({est['analysis']} is not one)"]
    if not all(isinstance(est[k], (int, float)) and not isinstance(est[k], bool) for k in ("value", "low", "high", "level")):
        return ["`estimate`: `value`, `low`, `high` and `level` are numbers"]
    if not est["low"] <= est["value"] <= est["high"]:
        p.append("`estimate`: the value lies inside its interval (low, value, high)")
    if not 0 < est["level"] < 1:
        p.append("`estimate.level` is the interval's level, between 0 and 1, such as 0.95")
    if len(str(est["units"] or "").split()) < 1:
        p.append("`estimate.units` gives the units in words")
    if x is not None:
        shown = printed_by(x, est["analysis"])
        p += [f"`estimate.{k}` is {est[k]}, which {est['analysis']} did not print" for k in ("value", "low", "high") if float(est[k]) not in shown]
    return p


def printed_by(x, lid: str) -> set:
    """Every number an analysis printed, with its sign, as a float."""
    f = x.d / f"output-records/{lid}.out.txt"
    text = f.read_text(errors="replace") if re.fullmatch(r"A-\d{3,}", str(lid)) and f.is_file() else ""
    return {float(m) for m in re.findall(r"-?\d*\.?\d+(?:[eE][+-]?\d+)?", text.replace("\u2212", "-"))}


def estimate_line(preliminary_result: dict) -> str:
    """The preliminary result's headline in words: the estimate and its interval first."""
    est = preliminary_result.get("estimate")
    if not isinstance(est, dict):
        return ""
    if "none" in est:
        return f"**The estimate.** None with an interval: {' '.join(str(est['none']).split())}"
    return (f"**The estimate.** {est['value']:g} {est['units']} ({est['level'] * 100:g} percent interval {est['low']:g} to {est['high']:g}), "
            f"from {est['analysis']}.")


PRELIMINARY_RESULT_STANDS = ("**How it stands.** A preliminary result from exploring, tested on nothing: it waits for a review, then for your answer to "
               "the question: is it worth testing?")


def one_screen(preliminary_result: dict, settings: dict | None = None) -> list:
    """The top of preliminary-result.md, the same one screen a study's RESULT.md is (factory version 0.49.0): the estimate with its interval, how it stands,
    what seems true and how strong the evidence is, the figures the settings allow, the caveats that would change the conclusion (what it
    cannot settle, then the choices that would change it), and the sections the settings add. Every number is one the preliminary result's checks
    already hold to an analysis."""
    page = (settings or sf.output_settings_of())["result_page"]
    summ = preliminary_result.get("summary") or {}
    out = ["## In short", "", *([estimate_line(preliminary_result), ""] if preliminary_result.get("estimate") else []), PRELIMINARY_RESULT_STANDS, "",
           f"**What seems true.** {' '.join(str(summ.get('seems_true')).split())}", "",
           f"**How strong the evidence is.** {' '.join(str(summ.get('how_strong')).split())}", ""]
    for fig in (preliminary_result.get("figures") or [])[:page["figures"]]:
        if not str(fig.get("file")).endswith(PAGE):
            out += [f"![{fig['shows']}]({fig['file']})", ""]
    caveats = [summ.get("cannot_settle")] + [c.get("how") for c in preliminary_result.get("choices_that_would_change_it") or [] if isinstance(c, dict)]
    cap = lambda c: (lambda t: t[:1].upper() + t[1:])(" ".join(str(c).split()))  # noqa: E731  (0.49.1: a caveat starts with a capital)
    out += [sf.CAVEATS_HEAD, ""] + [f"- {a_sentence(cap(c))}" for c in caveats[:page["caveats"]] if str(c or "").strip()] + [""]
    for head in page["sections"]:
        out += [f"### {head}", "", " ".join(str((preliminary_result.get("sections") or {}).get(head) or "").split()), ""]
    return out + ["The rest of this page is the preliminary result in full, with every choice and number behind it.", ""]


def one_screen_problems(preliminary_result: dict) -> list:
    """Why the top of preliminary-result.md would not be the one screen the scientist's settings allow."""
    page = sf.output_settings_of()["result_page"]
    p = []
    sec = preliminary_result.get("sections") or {}
    if page["sections"] or sec:
        if not isinstance(sec, dict) or set(map(str, sec)) != set(page["sections"]) or not all(str(v or "").strip() for v in sec.values()):
            p.append("`sections` gives words for exactly the sections the scientist's settings add to the one screen ("
                     + (", ".join(page["sections"]) or "none") + ")")
            return p
    n = sf.page_words("\n".join(one_screen(preliminary_result)[2:-2]))
    if n > page["words"]:
        p.append(f"the one screen at the top of preliminary-result.md (the estimate, what seems true, how strong, what cannot be settled and the "
                 f"choices that would change it) takes {n} words, and the settings allow {page['words']}: say them in fewer")
    return p


def render_preliminary_result(preliminary_result: dict) -> str:
    sa, tried = preliminary_result["held_out"], preliminary_result["tried"]
    w = sa.get("window")
    aside = (f"{sa['how']}: {w['start']} to {'onward (the window stays open)' if w.get('open_ended') else w['end']}" if w
             else f"{sa['how']}: {', '.join(sa.get('sites') or sa.get('releases') or []) or 'nothing'}")
    if sa.get("cut_off"):
        aside += (f", after the cut-off {sa['cut_off']} (the working data was bound by checksum at the start, {len(sa.get('bound') or [])} "
                  "file(s), and an analysis at a file that changed or holds a later date is refused)")
    order = preliminary_result.get("order") or {"sequence": [], "choices": {}, "choices_recorded_after_analyses": 0, "choices_in_all": 0}
    summ = preliminary_result.get("summary") or {}
    lines = [f"# Preliminary result from {preliminary_result['exploration']} (exploring; version {preliminary_result['version']})", "", BANNER, ""]
    if summ:
        lines += one_screen(preliminary_result)
    lines += [f"**The question.** {preliminary_result['question']}", "",
             f"**What seems true.** {preliminary_result['what_seems_true'].strip()}", ""]
    if preliminary_result.get("what_does_not_hold"):
        lines += [f"**What does not hold.** {preliminary_result['what_does_not_hold'].strip()}", ""]
    if preliminary_result.get("open_explanations"):
        lines += [f"**Open explanations, not things seen.** {preliminary_result['open_explanations'].strip()}", ""]
    lines += [f"**How it was found.** {preliminary_result['how_it_was_found'].strip()}", "",
              f"**How many things were tried.** {tried['analyses']} analyses were run and logged, {tried['failed']} of them failed, and "
              f"{tried['refused']} more {'was' if tried['refused'] == 1 else 'were'} refused at the hold-out guard. The preliminary result rests on {', '.join(preliminary_result['evidence'])}. The count is "
              "taken from the exploratory study log, not from memory."
              + (f" The analyses themselves declare {tried['comparisons_declared']} comparisons inside them (fits, cuts, groups)."
                 if tried.get("comparisons_declared") else "")
              + (f" {preliminary_result['sandboxed']['in_a_scratch_folder_only']} of the analyses ran in a scratch folder only, with no kernel sandbox: on that "
                 "machine a script could open any file its user can, and the tool would not have seen it."
                 if (preliminary_result.get("sandboxed") or {}).get("in_a_scratch_folder_only") else ""), "",
              f"**What was held out, and never looked at.** {aside}. Why: {a_sentence(sa.get('why') or 'not said')}"
              + (f" Neither explored nor held out, and so protected by nothing: {sa['in_neither']['start']} to {sa['in_neither']['end']}."
                 if sa.get("in_neither") else ""), "",
              f"**What was explored.** {a_sentence(sa['working'].get('description') or 'see the log')}"
              + (" Working data outside the exploratory study, as declared at its start: " + ", ".join(f"`{q}`" for q in sa["working"]["places"]) + "."
                 if sa["working"].get("places") else ""), ""]
    for fig in preliminary_result.get("figures") or []:
        lines += [f"[Open the notebook page: {fig['shows']}]({fig['file']})" if str(fig["file"]).endswith(PAGE) else f"![{fig['shows']}]({fig['file']})", "",
                  f"*Figure, drawn by {fig.get('analysis')}: {fig['shows']}*", ""]
    if preliminary_result.get("corrections"):
        lines += ["## Corrections of wording since this version was recorded", "",
                  "No number was changed by any of these, except where a correction says it took a minor point a review named: such a "
                  "correction may add a count's wording or put right a copying error the review named, and its numbers are checked "
                  "against the analyses.", ""]
        lines += [f"- Correction {c['n']}: \"{c['old']}\" now reads \"{c['new']}\". Why: {c['why']}"
                  + (f" (taking minor point {c['minor']['point']} of REVIEW-{c['minor']['review']:03d})" if c.get("minor") else "") for c in preliminary_result["corrections"]] + [""]
    if "told_the_agent" in preliminary_result:
        lines += ["## What you told the agent", ""]
        lines += [f"- *{t['question']}* {t['answer']}" for t in preliminary_result["told_the_agent"]] or [
            "Nothing: no judgement call was put to the scientist before this version, because the preliminary result names no choice that would change the answer."]
        lines += [""]
    lines += ["## The order of analyses and choices, from the log", "",
              (", then ".join(order["sequence"]) or "nothing yet") + ".", "",
              f"{order['choices_recorded_after_analyses']} of {order['choices_in_all']} choices were written into the log after one or "
              "more analyses had run. The log knows when a choice was written down, not when it was made: a choice written down "
              "after an analysis was either made knowing what the analysis showed or made earlier and logged late, and it is read as the first.", "",
              "## Choices that would change it", ""]
    by_id = {c["id"]: c for c in preliminary_result["choices"]}

    def when(cid: str) -> str:
        o = order["choices"].get(cid)
        if not o:
            return ""
        return (f" Written down after {o['after']}, when {o['after_analyses']} {'analysis' if o['after_analyses'] == 1 else 'analyses'} had run." if o["after_analyses"]
                else " Written down before any analysis.")

    for c in preliminary_result["choices_that_would_change_it"]:
        full = by_id[c["choice"]]
        lines += [f"- **{c['choice']}: {full['choice']}** Alternatives: {'; '.join(full['alternatives'])}. Rests on: "
                  f"{full['rests_on']}. How it would change the answer: {c['how']}{when(c['choice'])}"]
    lines += ["", "## Choices that would not", ""]
    for c in preliminary_result["choices_that_would_not"]:
        full = by_id[c["choice"]]
        lines += [f"- **{c['choice']}: {full['choice']}** Alternatives: {'; '.join(full['alternatives'])}. Why not: {c['why']}{when(c['choice'])}"]
    lines += ["", "## Pitfalls met", ""] + ([f"- {x}" for x in preliminary_result["pitfalls"]] or ["- none recorded"])
    lines += ["", "## What is published", ""] + common.published_lines(preliminary_result.get("published"))
    lines += ["", "## Knowledge read before looking", ""]
    lines += [f"- `{k['path']}`: {'signed by ' + ', '.join(k['signed_by']) if k['signed'] else 'NOT SIGNED (status ' + str(k['status']) + ')'}"
              + (" (skimmed, not read whole)" if k.get("depth") == "skimmed" else "")
              + (" (read, though the search did not list it)" if k.get("listed") is False else "")
              + (f". Takes from it: {k['takes']}" if k.get("takes") else "") for k in preliminary_result["knowledge_read"]] or ["- none recorded as read"]
    if preliminary_result.get("listed_not_read"):
        lines += ["", "Listed by the search and not recorded as read: " + ", ".join(f"`{q}`" for q in preliminary_result["listed_not_read"]) + "."]
    stub = preliminary_result["proposed_plan"]
    lines += ["", "## Proposed plan for a confirmatory study (a stub, to be written properly at the plan stage)", "",
              f"- **Question:** {stub['question']}", f"- **Quantity estimated:** {stub['quantity_estimated']}",
              f"- **The difference that matters:** {stub['difference_that_matters']}", f"- **Rule, sketched:** {stub['rule_sketch']}"]
    lines += [f"- **{k.replace('_', ' ').capitalize()}:** {v}" for k, v in stub.items() if k not in PLAN_STUB_KEYS]
    lines += ["", f"Held-out data for that study: only what this exploratory study held out ({aside}). The explored data is working data there.",
              "", f"*Status: {PRELIMINARY_RESULT_STATUS_WORDS}. The exploratory study log's fingerprint when it was recorded is in preliminary-result.json.*", ""]
    return "\n".join(lines)


def cmd_preliminary_result(x: Exploration, a) -> None:
    ev = x.events()
    start = x.started()
    if breached(ev):
        raise Refused("this exploratory study is spoiled (held-out data reached it); no preliminary result comes from it")
    if not reviewers(ev, len(ev)):
        raise Refused("no reviewer is named for this exploratory study. Whoever coordinates the work names the reviewer before a preliminary result "
                      "exists (`explore.py reviewer --by <the coordinating agent> --reviewer agent:review-...`), so that the "
                      "name a review comes under was not chosen by the author once the preliminary result was written. Hand the exploratory study "
                      "back for that, then record the preliminary result")
    src = Path(a.file).resolve()
    if not src.is_file():
        raise Refused(f"the preliminary result file {a.file} does not exist")
    try:
        given = yaml.safe_load(src.read_text())
    except yaml.YAMLError as err:
        raise Refused(f"the preliminary result file does not parse as YAML: {err}")
    problems = preliminary_result_problems(given, ev, x)
    problems += one_screen_problems(given) if not problems else []
    if problems:
        raise Refused("the preliminary result is not complete: " + "; ".join(problems))
    loose = unbacked_numbers(x, given, ev)
    if loose:
        raise Refused("the preliminary result quotes numbers that none of the analyses it cites under `evidence` printed (whole, digit for digit), "
                      "that no page of a listed wiki recorded as read holds, and, in a sentence of the proposed plan that names an analysis, "
                      "that the analysis named did not print: " + "; ".join(loose[:12])
                      + ". Every number in a preliminary result comes from an analysis or a page of the knowledge base that was read; cite the analysis, "
                      "run it, or quote the number as it was printed: not rounded, not in another form (a decimal comma, an "
                      "exponent, a missing zero), and a share (`5 percent`) only when an analysis printed that number")
    drawn = {f["file"]: (e["data"]["id"], f["sha256"]) for e in ev if e["kind"] == "analysis.run" for f in e["data"].get("figures") or []}
    for fig in given.get("figures") or []:
        if sf.sha_file(x.d / fig["file"]) != drawn[fig["file"]][1]:
            raise Refused(f"{fig['file']} is not the picture {drawn[fig['file']][0]} drew; a figure in a preliminary result is the file the analysis left")
    if given.get("figures"):
        given = {**given, "figures": [{**fig, "analysis": drawn[fig["file"]][0], "sha256": drawn[fig["file"]][1]} for fig in given["figures"]]}
    unjudged = [c["choice"] for c in given["choices_that_would_change_it"] if c["choice"] not in choices_judged(ev)]
    if unjudged:
        raise Refused(f"the preliminary result says {', '.join(unjudged)} would change the answer, and no judgement call on "
                      + ("it" if len(unjudged) == 1 else "them") + " has been put to the scientist and answered. A method choice that "
                      "decides the answer is the scientist's call: the coordinating agent puts it to them in plain words, with the options "
                      "and the effect of each on the answer (`explore.py ask-the-scientist`), and records their answer in their words "
                      "(`told-the-agent --about judgement-call`); then the preliminary result is recorded, before its first review")
    version = count(ev, "preliminary-result.recorded") + 1
    reads = [e["data"] for e in ev if e["kind"] == "knowledge.read"]
    preliminary_result = {"kind": "preliminary-result", "status": PRELIMINARY_RESULT_STATUS, "version": version, "exploration": start["data"]["id"],
            "question": start["data"]["question"], "request_sha": start["data"]["request"]["sha"], **given,
            "tried": {"analyses": count(ev, "analysis.run"), "failed": sum(1 for e in ev if e["kind"] == "analysis.run" and e["data"]["exit_code"] != 0),
                      "refused": count(ev, "analysis.refused"), "ids": [e["data"]["id"] for e in ev if e["kind"] == "analysis.run"],
                      "comparisons_declared": sum(int(e["data"].get("comparisons_declared") or 0) for e in ev if e["kind"] == "analysis.run")},
            "sandboxed": sandbox_counts(ev),
            "choices": [{k: e["data"][k] for k in ("id", "choice", "alternatives", "rests_on", "analysis")} for e in ev if e["kind"] == "choice.recorded"],
            "order": order_of(ev),
            "knowledge_read": [{k: r.get(k) for k in ("path", "sha256", "status", "signed", "signed_by", "takes", "depth", "listed", "base", "base_commit")} for r in reads],
            "listed_not_read": listed_not_read(ev),
            "held_out": start["data"]["held_out"], "log_fingerprint": f"{ev[-1]['seq']}:{ev[-1]['hash']}",
            "told_the_agent": [{"question": q, "answer": t} for q, t in told_in_words(ev)]}
    sha = write_json(x.d / "preliminary-result.json", preliminary_result)
    md = render_preliminary_result(preliminary_result)
    (x.d / "preliminary-result.md").write_text(md)
    (x.d / "preliminary-results").mkdir(exist_ok=True)
    shutil.copyfile(x.d / "preliminary-result.json", x.d / "preliminary-results" / f"preliminary-result-v{version}.json")
    shutil.copyfile(x.d / "preliminary-result.md", x.d / "preliminary-results" / f"preliminary-result-v{version}.md")
    x.add(a.by, "preliminary-result.recorded", {"version": version, "json_sha": sha, "md_sha": sf.sha_file(x.d / "preliminary-result.md"),
                                  "source_sha": sf.sha_file(src), "tried": preliminary_result["tried"]})
    for line in sf.flags_in_words([f for f in preliminary_result_overclaiming(x, x.events()) if f["what"] == "preliminary-result.md"]):
        print(f"overclaiming check (a warning, not a refusal): {line}")
    if "published" not in given:
        print(f"preliminary result check (a warning, not a refusal): {NO_PUBLISHED}")
    print(f"preliminary result version {version} recorded ({WAY}): preliminary-result.md, preliminary-result.json. {preliminary_result['tried']['analyses']} analyses behind it. "
          "Next: a review agent that did none of this picks holes in it. Do not `end` yet: an exploratory study ends as a preliminary result "
          "only after its latest preliminary result has been reviewed.")


NO_PUBLISHED = ("the preliminary result has no `published` section: a scientist starts from what is published. Search published work (web search where "
                "the session has it), cite what bears on the question with links, and never make a citation up; with nothing found, say "
                "what was searched (`none_found`), and with no search to hand, say so (`no_search`)")


def preliminary_result_overclaiming(x: Exploration, ev: list) -> list:
    """The overclaiming check of an exploratory study: the preliminary result as it stands and every review of it. A preliminary result is tested on nothing, so
    `confirms` is always flagged. A warning: nothing is refused on it."""
    name, listing = sf.overclaiming_listing(sf.FACTORY, "exploration")
    if not name or not preliminary_result_on_file(ev):
        return []
    flags = sf.overclaiming_flags((x.d / "preliminary-result.md").read_text(errors="replace"), listing, False, "preliminary-result.md")
    for e in ev:
        if e["kind"] == "review.verdict" and (x.d / e["data"]["file"]).is_file():
            flags += sf.overclaiming_flags((x.d / e["data"]["file"]).read_text(errors="replace"), listing, False, e["data"]["file"])
    return flags


def cmd_correct(x: Exploration, a) -> None:
    """One phrase of the recorded preliminary result replaced, without a new version: for a slip of wording seen after recording.
    No number may change, the old words must be there exactly once, and the preliminary result shows the old and the new."""
    ev = x.events()
    x.started()
    preliminary_result_ev, on_file = last(ev, "preliminary-result.recorded"), preliminary_result_on_file(ev)
    if not preliminary_result_ev:
        raise Refused("no preliminary result is recorded; there is nothing to correct")
    old, new, why = str(a.old or ""), str(a.new or ""), str(a.why or "").strip()
    if not old.strip() or not new.strip() or old == new or not why:
        raise Refused("a correction names the words as they stand (`--old`), the words to put in their place (`--new`) and why (`--why`)")
    if max(len(old), len(new)) > 300:
        raise Refused("a correction is one phrase (300 characters at most); a larger change is a new version of the preliminary result")
    digits = lambda t: re.findall(r"\d+|[.,](?=\d)|(?<=\d)[eE](?=[+-]?\d)|(?<=[eE])[+-](?=\d)|%|\bper ?cent\b", t)  # noqa: E731
    minor_point = minor_named(ev, getattr(a, "minor", None))
    if digits(old) != digits(new):
        ce = (minor_point or {}).get("point", {}).get("copying_error")
        if ce and ce["preliminary_result_says"] in old and digits(new) == digits(old.replace(ce["preliminary_result_says"], ce["printed"])):
            pass  # the copying error the review named, put right; the corrected preliminary result's numbers are checked against the analyses below
        elif minor_point and added_counts_only(digits(old), digits(new)):
            pass  # a count's wording, as the minor point asked ("in 6" to "in 6 of the 42"): every number that stood still stands
        else:
            raise Refused("a correction changes words, never numbers: the numbers in `--old` and `--new` differ. A changed number "
                          "is a new version of the preliminary result, which is reviewed again"
                          + ("; under `--minor` a correction may add a count's wording, or put right the copying error the point names "
                             "(`copying-error` in the review's points)" if minor_point else
                             ". A minor point the review that stands named may change a count's wording (`--minor REVIEW-NNN:POINT`)"))
    for rx, instead in MISLEADING:
        if rx.search(new):
            raise Refused(f"the new words say `{rx.search(new).group(0)}`: {instead}")
    for name, key in (("preliminary-result.json", "json_sha"), ("preliminary-result.md", "md_sha")):
        if sf.sha_file(x.d / name) != on_file["data"][key]:
            raise Refused(f"{name} is not the preliminary result that was recorded; nothing is corrected")
    preliminary_result = json.loads((x.d / "preliminary-result.json").read_text())
    preliminary_result.pop("way", None)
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

    words = ("summary", "what_seems_true", "how_it_was_found", "what_does_not_hold", "open_explanations", "pitfalls",
             "choices_that_would_change_it", "choices_that_would_not", "proposed_plan")
    for k in words:
        if k in preliminary_result:
            preliminary_result[k] = swap(preliminary_result[k])
    if spots != 1:
        raise Refused(f"the words in `--old` stand {spots} time(s) in the preliminary result's own words; a correction names words that stand there exactly once")
    if minor_point:
        loose = unbacked_numbers(x, preliminary_result, ev)
        if loose:
            raise Refused("the corrected preliminary result would quote numbers that none of the analyses it cites printed: " + "; ".join(loose[:6])
                          + ". Nothing was corrected")
    n = len(preliminary_result.get("corrections") or []) + 1
    took = {"review": minor_point["review"], "point": minor_point["point"]["n"]} if minor_point else None
    preliminary_result["corrections"] = list(preliminary_result.get("corrections") or []) + [{"n": n, "old": old, "new": new, "why": why, "by": a.by, "at": sf.now(),
                                                                   **({"minor": took} if took else {})}]
    sha = write_json(x.d / "preliminary-result.json", preliminary_result)
    (x.d / "preliminary-result.md").write_text(render_preliminary_result(preliminary_result))
    version = preliminary_result_ev["data"]["version"]
    shutil.copyfile(x.d / "preliminary-result.json", x.d / "preliminary-results" / f"preliminary-result-v{version}-correction-{n}.json")
    shutil.copyfile(x.d / "preliminary-result.md", x.d / "preliminary-results" / f"preliminary-result-v{version}-correction-{n}.md")
    x.add(a.by, "preliminary-result.corrected", {"version": version, "n": n, "old": old, "new": new, "why": why, "json_sha": sha,
                                   "md_sha": sf.sha_file(x.d / "preliminary-result.md"), **({"minor": took} if took else {})})
    print(f"preliminary result version {version} corrected ({WAY}; correction {n}): one phrase, "
          + (f"taking minor point {took['point']} of REVIEW-{took['review']:03d}, which still stands. " if took else "no number changed. ")
          + "The preliminary result file you wrote (preliminary-result.yaml) is yours to bring in line, so a later version starts from the corrected words."
          + (" A review recorded before this correction no longer covers the preliminary result: it is reviewed again before the exploratory study "
             "ends as a preliminary result." if not took and any(e["kind"] == "review.verdict" and e["seq"] > preliminary_result_ev["seq"] for e in ev) else ""))


def minor_named(ev: list, named) -> dict | None:
    """{review, point} for `--minor REVIEW-NNN:POINT`: a minor point of the review that stands on the preliminary result as it stands, or a refusal."""
    if not named:
        return None
    m = re.fullmatch(r"(?:REVIEW-)?0*(\d+):(\d+)", str(named).strip(), re.I)
    if not m:
        raise Refused("`--minor` names the review and its point as REVIEW-NNN:POINT, such as REVIEW-003:2")
    n, k = int(m.group(1)), int(m.group(2))
    r = standing_review(ev)
    if not r or r["data"]["n"] != n or r["seq"] < last(ev, "preliminary-result.recorded")["seq"]:
        raise Refused(f"REVIEW-{n:03d} is not the review that covers the preliminary result as it stands: a minor point is taken from the review that stands")
    point = next((p for p in points_of(r) if p["n"] == k), None)
    if not point:
        raise Refused(f"REVIEW-{n:03d} has no point {k}")
    if point["weight"] != common.MINOR:
        raise Refused(f"point {k} of REVIEW-{n:03d} changes the conclusion: it is answered by a new version of the preliminary result, not a correction")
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
