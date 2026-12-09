# Part of tools/sf.py: rivals in the plan (factory version 0.60.0). Not a tool and not a module of its own: sf.py runs this file from its
# source text in its own globals at the place it stood (`_part("rivals")`), so every name here is the tool's.
#
# A plan may name the explanations still in play before the held-out data is read (`rivals`), each in one sentence (`says`), and either
# the range it predicts for one of the plan's registered estimates (`predicts: {of, between}`) or no range, when it is about a pattern
# rather than a number: then it is kept as words. `from` names the work of the study's library a rival is taken from. Before the
# registration the tool warns of two ranges that overlap as written, and shows, from the plan's own simulation study, how often this
# design would rule each rival out if another were true: the simulation study's output record carries the table (`rivals`), since only
# the study's own code can simulate its data, and the tool holds it to the plan's rivals as it holds `tested_rule`. After the unblinding
# the result page gives each rival one line: ruled out by this record at the interval's level (the interval lies wholly outside the
# rival's range), or still standing. A plan with none says so, at the registration and on the result page.

RIVAL_KEYS = ("id", "says", "predicts", "from")
PREDICTS_KEYS = ("of", "between")
RIVAL_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,59}$")
RIVAL_SAYS_WORDS = (3, 40)  # one sentence
RIVALS_MAX = 5  # the result page gives each a line outside the analyst's words: five keep it one phone screen (the review of 0.60.0, L6)
RIVALS_LINE = "**The rivals.**"  # the tool's line on the result page; one line for each rival follows it
STILL_STANDING = "still standing"
AS_WORDS = "kept as words: it predicts no range of a registered estimate, so no record rules it out"
RIVALS_SHAPE = ("`rivals`: a list of the explanations still in play, each {id, says: one sentence, predicts: {of: `headline` or the id of one of "
                "the plan's estimates, between: [low, high]}, from: the id of the work of the study's library the range is taken from}; "
                "`predicts` and `from` may be left out. Leave `rivals` out to name none")


def ruled_out_words(level) -> str:
    """The one wording of a rival ruled out: by this record, at this level, and no more."""
    return f"ruled out by this record at the {float(level) * 100:g} percent level"


def rivals_of(plan) -> list:
    """The plan's rivals that are mappings, in order; empty when it names none."""
    v = plan.get("rivals") if isinstance(plan, dict) else None
    return [r for r in v if isinstance(r, dict)] if isinstance(v, list) else []


def rival_target(plan: dict, of) -> dict | None:
    """What a rival's `of` names: {name, estimate, low, high, level, units}, the output record fields of a registered estimate and its
    interval; `headline` is the plan's headline, any other word the id of one of the plan's estimates. None when it names neither."""
    if of == "headline":
        h = headline_of(plan)
        if h and all(is_text(h.get(k)) for k in ("estimate", "low", "high")) and is_num(h.get("level")):
            return {"name": "the estimate", "estimate": h["estimate"], "low": h["low"], "high": h["high"], "level": float(h["level"]),
                    "units": h["units"]}
        return None
    if not is_estimate(plan) or not is_text(of):
        return None
    e = next((x for x in items_of(plan) if x.get("id") == of), None)
    iv = (e or {}).get("interval")
    if not (e and is_text(e.get("estimate")) and isinstance(iv, dict) and is_text(iv.get("low")) and is_text(iv.get("high"))
            and is_num(iv.get("level"))):
        return None
    units = " ".join(str(e.get("units") or (headline_of(plan) or {}).get("units") or "").split())
    return {"name": str(of), "estimate": e["estimate"], "low": iv["low"], "high": iv["high"], "level": float(iv["level"]), "units": units}


def range_of(r: dict) -> tuple | None:
    """(low, high) of a rival's predicted range, as floats, or None when it gives none that holds."""
    b = (r.get("predicts") or {}).get("between") if isinstance(r.get("predicts"), dict) else None
    if isinstance(b, list) and len(b) == 2 and all(is_num(x) for x in b) and float(b[0]) < float(b[1]):
        return float(b[0]), float(b[1])
    return None


def ranged_rivals(plan: dict) -> list:
    """[(rival, target, low, high)] for each rival whose range and estimate hold, in the plan's order."""
    out = []
    for r in rivals_of(plan):
        t, rg = rival_target(plan, (r.get("predicts") or {}).get("of") if isinstance(r.get("predicts"), dict) else None), range_of(r)
        if t and rg:
            out.append((r, t, rg[0], rg[1]))
    return out


def shown_number(x) -> str:
    return f"{float(x):g}"


def rival_problems(v, plan: dict, study=None) -> list:
    """The plan check of `rivals`: its shape, each `of` a registered estimate of the plan, each range a range, each `from` an entry of the
    study's library that is not retracted."""
    if not isinstance(v, list) or not v or not all(isinstance(r, dict) for r in v):
        return [RIVALS_SHAPE]
    p, seen = [], set()
    if len(v) > RIVALS_MAX:
        p.append(f"`rivals`: at most {RIVALS_MAX}, so that the result page stays one screen; this plan names {len(v)}, and "
                 + ", ".join(f"`{r.get('id')}`" for r in v[RIVALS_MAX:]) + " are past the bound: keep the rivals a critic would raise first")
    for n, r in enumerate(v, 1):
        rid = r.get("id")
        where = f"rivals[{rid}]" if is_text(rid) else f"rivals[{n}]"
        p += unknown_keys(f"{where}.", r, RIVAL_KEYS)
        if not (isinstance(rid, str) and RIVAL_ID.match(rid)):
            p.append(f"`{where}.id`: each rival needs its own id, a short name of letters, digits, `-`, `_` and `.` (such as no-change)")
        elif rid in seen:
            p.append(f"`{where}.id`: two rivals share this id")
        seen.add(rid)
        lo_w, hi_w = RIVAL_SAYS_WORDS
        if not is_text(r.get("says")) or not lo_w <= len(str(r["says"]).split()) <= hi_w or "\n" in str(r["says"]).strip():
            p.append(f"`{where}.says`: what the rival says, in one sentence of {lo_w} to {hi_w} words")
        if "predicts" in r:
            pr = r["predicts"]
            if not isinstance(pr, dict):
                p.append(f"`{where}.predicts`: a mapping of `of` (`headline`, or the id of one of the plan's estimates) and `between` ([low, high])")
            else:
                p += unknown_keys(f"{where}.predicts.", pr, PREDICTS_KEYS)
                names = ["headline"] if headline_of(plan) else []
                names += [str(x.get("id")) for x in items_of(plan)] if is_estimate(plan) else []
                if rival_target(plan, pr.get("of")) is None:
                    p.append(f"`{where}.predicts.of`: `{pr.get('of')}` is not a registered estimate of this plan with its interval; it names one of: "
                             + (", ".join(names) or "none (this plan has no headline and no estimates)"))
                b = pr.get("between")
                if not (isinstance(b, list) and len(b) == 2 and all(is_num(x) for x in b)):
                    p.append(f"`{where}.predicts.between`: the range the rival predicts, two numbers [low, high] in the estimate's units")
                elif not float(b[0]) < float(b[1]):
                    p.append(f"`{where}.predicts.between`: [{shown_number(b[0])}, {shown_number(b[1])}] is not a range with its low end below its high "
                             "end; a rival that predicts one value gives the range it allows around it")
        if "from" in r:
            p += rival_from_problems(where, r["from"], study)
    return p


def rival_from_problems(where: str, given, study) -> list:
    """A rival's `from`: an entry of the study's library, not retracted."""
    if not is_text(given):
        return [f"`{where}.from`: the id of the work in the study's library the rival is taken from"]
    if study is None:
        return []
    try:
        have = {e["id"]: e for e in Library.of_study(study.d).entries()}
    except Refused as r:
        return [f"`{where}.from`: {r}"]
    e = have.get(str(given))
    if e is None:
        return [f"`{where}.from`: `{given}` names no entry of the study's library: add the work with `sf.py library add`, then name its id"]
    return [f"`{where}.from`: " + x for x in retraction_problems(e)]


def rival_overlaps(plan: dict) -> list:
    """Each pair of rivals whose ranges of the same estimate overlap as written (a common part of some length; ranges that only touch do
    not), in words: as written they predict the same thing there."""
    out, rs = [], ranged_rivals(plan)
    for i, (a, ta, alo, ahi) in enumerate(rs):
        for b, tb, blo, bhi in rs[i + 1:]:
            if ta["estimate"] != tb["estimate"]:
                continue
            lo, hi = max(alo, blo), min(ahi, bhi)
            if lo < hi:
                out.append(f"`{a['id']}` and `{b['id']}` predict overlapping ranges of {ta['name']} ({shown_number(alo)} to {shown_number(ahi)}, and "
                           f"{shown_number(blo)} to {shown_number(bhi)}): from {shown_number(lo)} to {shown_number(hi)} they predict the same thing, so an "
                           "interval that falls there rules out neither")
    return out


def words_only_rivals(plan: dict) -> list:
    return [r for r in rivals_of(plan) if "predicts" not in r]


def plan_check_notes(plan: dict) -> list:
    """What `check-plan` says of the rivals beside its verdict: each overlap as a warning, each rival kept as words."""
    return ([f"warning: {w}" for w in rival_overlaps(plan)]
            + [f"note: the rival `{r.get('id')}` is {AS_WORDS}" for r in words_only_rivals(plan)])


# ---- the table from the simulation study ---------------------------------------------------------------------------------------------
def rivals_table(plan: dict, known) -> dict:
    """What the simulation study's output record says of the rivals: {reported, problems, groups}. Each group is one estimate's rivals:
    {target, ids, put_in: {id: value}, cells: {true id: {ruled out id: rate}}}. `reported` is False when the record carries no `rivals`
    block; `problems` say why one it carries is not for the plan's rivals as they stand (the echo, a value put in outside its rival's
    range, a missing cell, a rate outside 0 to 1)."""
    rs = ranged_rivals(plan)
    out = {"reported": False, "problems": [], "groups": []}
    if not rs:
        return out
    block = known.get("rivals") if isinstance(known, dict) else None
    if block is None:
        return out
    out["reported"] = True
    if not isinstance(block, dict):
        out["problems"].append("`rivals` in the output record is a mapping of `tested_rivals`, `put_in` and `ruled_out`")
        return out
    planned = {r["id"]: {"of": str(r["predicts"]["of"]), "between": [lo, hi]} for r, _t, lo, hi in rs}
    echoed = block.get("tested_rivals")
    try:
        echoed = {str(k): {"of": str(v["of"]), "between": [float(v["between"][0]), float(v["between"][1])]} for k, v in echoed.items()}
    except (AttributeError, KeyError, TypeError, ValueError, IndexError):
        echoed = None
    if echoed != planned:
        out["problems"].append("its `tested_rivals` are not the plan's rivals with their ranges as they stand (the simulation study must echo, as "
                               "`tested_rivals`, each rival's id with the `of` and `between` it put in): run it again on the plan as it is")
        return out
    put_in, cells = block.get("put_in") if isinstance(block.get("put_in"), dict) else {}, block.get("ruled_out")
    cells = cells if isinstance(cells, dict) else {}
    groups = {}
    for r, t, lo, hi in rs:
        groups.setdefault(t["estimate"], {"target": t, "ids": [], "put_in": {}, "cells": {}})["ids"].append(r["id"])
        v = put_in.get(r["id"])
        if not is_num(v):
            out["problems"].append(f"`put_in` gives no value for `{r['id']}`: the value put in as true when that rival was true")
        elif not lo <= float(v) <= hi:
            out["problems"].append(f"the value put in for `{r['id']}`, {shown_number(v)}, lies outside its range ({shown_number(lo)} to {shown_number(hi)}), "
                                   "so those records are not of that rival being true")
        else:
            groups[t["estimate"]]["put_in"][r["id"]] = float(v)
    for g in groups.values():
        for a in g["ids"]:
            for b in g["ids"]:
                rate = (cells.get(a) or {}).get(b) if isinstance(cells.get(a), dict) else None
                if not is_num(rate):
                    out["problems"].append(f"`ruled_out.{a}.{b}`: how often `{b}` is ruled out when `{a}` is true, a rate between 0 and 1, is missing")
                elif not 0 <= float(rate) <= 1:
                    out["problems"].append(f"`ruled_out.{a}.{b}`: {shown_number(rate)} is not a rate between 0 and 1")
                else:
                    g["cells"].setdefault(a, {})[b] = float(rate)
    out["groups"] = list(groups.values())
    return out


def usual_power(study=None) -> tuple:
    """(the usual power, whose value it is in words), as the study's settings give it: the bar a pair of rivals is told apart at."""
    with contextlib.suppress(Refused, KeyError, ValueError, TypeError):
        got = settings_tool().usual_criteria(settings_values(study=study))["power_to_refute_when_false"]
        return float(got[1]), usual_label_of(study, "power_to_refute_when_false")
    return float(USUAL_CRITERIA["power_to_refute_when_false"][1]), "the factory's usual value"


def cannot_tell(table: dict, study=None) -> list:
    """Each pair of rivals this design cannot tell apart in one direction or both: with one taken as true, the other is ruled out in fewer of
    the simulated records than the usual power (the review of 0.60.0, M3). [(a, b, [(the one true, the one short, rate)], power, whose)]."""
    power, whose = usual_power(study)
    out = []
    for g in table.get("groups") or []:
        ids = g["ids"]
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                short = [(t, o, g["cells"][t][o]) for t, o in ((a, b), (b, a)) if is_num(g["cells"].get(t, {}).get(o)) and g["cells"][t][o] < power]
                if short:
                    out.append((a, b, short, power, whose))
    return out


def cannot_tell_words(plan: dict, table: dict, study=None) -> list:
    """Each pair `cannot_tell` gives, in a sentence: the direction that falls short, or both."""
    out = []
    for a, b, short, power, whose in cannot_tell(table, study):
        bar = f"short of {whose} for power, {power:.2f}."
        if len(short) == 2:
            (t1, o1, r1), (t2, o2, r2) = short
            out.append(f"This design cannot tell `{a}` from `{b}`: with `{t1}` true, the simulation study rules `{o1}` out in only {r1:.2f} of its "
                       f"records, and with `{t2}` true, `{o2}` in only {r2:.2f}, {bar}")
        else:
            t, o, r = short[0]
            out.append(f"This design cannot tell `{a}` from `{b}` when `{t}` is true: with `{t}` true, the simulation study rules `{o}` out in only "
                       f"{r:.2f} of its records, {bar}")
    return out


def table_rows(g: dict) -> list:
    """One estimate's table as Markdown: each row a rival taken as true (the value put in), each column a rival ruled out."""
    ids = g["ids"]
    out = ["| If this were true (value put in) | " + " | ".join(f"`{b}` ruled out" for b in ids) + " |",
           "|---|" + "---|" * len(ids)]
    for a in ids:
        cells = [f"{g['cells'][a][b]:.2f}" if b in g["cells"].get(a, {}) else "not reported" for b in ids]
        put = g["put_in"].get(a)
        out.append(f"| `{a}` ({shown_number(put) if put is not None else 'not reported'}) | " + " | ".join(cells) + " |")
    return out


def work_in_words(given, study) -> str:
    """The work a rival is taken from, as a person reads it: Foster and Rahmstorf (2026), from the study's library; else its id."""
    with contextlib.suppress(Refused, OSError, KeyError, TypeError):
        entries = Library.of_study(study.d).entries()
        e = next((x for x in entries if x["id"] == str(given)), None)
        if e:
            return f"{cited_forms(e, entries)[0]} (`{given}` in the study's library)"
    return f"`{given}` in the study's library"


def sentence(text) -> str:
    """One line of words, ending in a stop (a rival's `says` written without one runs into the tool's next sentence otherwise)."""
    t = " ".join(str(text or "").split())
    return t if t.endswith((".", "?", "!")) else t + "."


NO_TABLE = ("the simulation study's output record has no `rivals` table, so nothing shows that this design can tell the rivals apart, and a rival "
            "left standing could not be read. Two ways on: give the block (`rivals: {tested_rivals, put_in, ruled_out}`, the template says how), "
            "or drop a rival's `predicts` and keep it as words")


def rival_line_for_a_person(r: dict, plan: dict, study=None) -> str:
    """A rival as the registration request lists it: its id, what it says, and its range or that it is kept as words."""
    says = sentence(r.get("says"))
    t, rg = rival_target(plan, (r.get("predicts") or {}).get("of") if isinstance(r.get("predicts"), dict) else None), range_of(r)
    frm = f", taken from {work_in_words(r['from'], study)}" if r.get("from") else ""
    if t and rg:
        return f"- `{r['id']}`: {says} It predicts {t['name']} between {shown_number(rg[0])} and {shown_number(rg[1])} {t['units']}{frm}.".replace("  ", " ")
    return f"- `{r['id']}`: {says} It is {AS_WORDS}{frm}."


def rivals_in_words(plan: dict, table: dict | None, study=None) -> list:
    """The registration request's section on the rivals, as Markdown lines: each rival, each overlap as written, the table from the simulation
    study and each pair this design cannot tell apart; or that the plan names none. A ranged rival with no table never gets here: the
    request is refused (registration_evidence)."""
    rs = rivals_of(plan)
    if not rs:
        return ["The plan names no rival (`rivals`): no other explanation still in play is set beside the question with what it would predict. "
                "Ask which explanations are still in play before you approve."]
    out = ["Each is an explanation still in play, named before the held-out data is read. After the unblinding the result page says of each "
           "with a range whether this record rules it out at the interval's level or leaves it standing.", ""]
    out += [rival_line_for_a_person(r, plan, study) for r in rs]
    for w in rival_overlaps(plan):
        out += ["", f"**Warning, as written.** {w[0].upper() + w[1:]}."]
    if not ranged_rivals(plan):
        return out + ["", "No rival predicts a range, so nothing here says whether this design can tell them apart."]
    for g in (table or {}).get("groups") or []:
        t = g["target"]
        out += ["", f"How often this design would rule each rival out, from the simulation study: each row a rival taken as true, at the value put "
                    f"in; each cell the share of its simulated records whose {t['level'] * 100:g} percent interval of {t['name']} lies wholly outside "
                    "the column's range.", ""] + table_rows(g)
    for s in cannot_tell_words(plan, table or {}, study):
        out += ["", f"**{s.split(':', 1)[0]}:**{s.split(':', 1)[1]}"]
    return out


def rivals_after_the_test(plan: dict, known, study=None) -> list:
    """What `test simulation-study` prints of the rivals after a run: the pairs this design cannot tell apart (the request shows the table),
    or why the request will be refused: no table, or one not for these rivals."""
    if not ranged_rivals(plan):
        return []
    table = rivals_table(plan, known)
    if not table["reported"]:
        return ["rivals: the registration request will be refused: " + NO_TABLE]
    if table["problems"]:
        return ["rivals: the simulation study's table is not for the plan's rivals as they stand, and the registration request will be refused "
                "until it is: " + "; ".join(table["problems"][:4])]
    said = cannot_tell_words(plan, table, study)
    return [f"rivals: {s[0].lower() + s[1:]}" for s in said] or [
        "rivals: with each rival true, the simulation study rules every other out in as many of its records as the usual power (the request shows the table)"]


# ---- after the unblinding -----------------------------------------------------------------------------------------------------------
def rival_judgements(study, plan: dict, ev: list) -> list:
    """Each rival held to the last unblinding's output record: {id, says, from, range, units, of, line}, the line in the result page's
    words: ruled out by this record at the interval's level when the interval lies wholly outside the rival's range, else still standing;
    a rival with no range kept as words."""
    finished = [e for e in ev if e["kind"] == "unblinding.finished"]
    try:
        rec = json.loads((study.d / finished[-1]["data"]["output_record"]).read_text()) if finished else None
    except (OSError, ValueError, KeyError):
        rec = None
    out = []
    for r in rivals_of(plan):
        t, rg = rival_target(plan, (r.get("predicts") or {}).get("of") if isinstance(r.get("predicts"), dict) else None), range_of(r)
        item = {"id": r.get("id"), "says": " ".join(str(r.get("says")).split()), "from": r.get("from"),
                "range": None, "units": None, "of": None, "headline": False, "line": AS_WORDS}
        if t and rg:
            item.update(range=[rg[0], rg[1]], units=t["units"], of=t["name"], headline=t["estimate"] == (headline_of(plan) or {}).get("estimate"))
            try:
                lo, hi = float(dig(rec, t["low"])), float(dig(rec, t["high"]))
                ok = math.isfinite(lo) and math.isfinite(hi)
            except (KeyError, TypeError, ValueError):
                ok = False
            item["line"] = (f"not judged: the output record gives no interval of {t['name']}" if not ok else
                            f"not judged: the output record's interval of {t['name']} has its low end above its high end" if lo > hi else
                            ruled_out_words(t["level"]) if hi < rg[0] or lo > rg[1] else STILL_STANDING)
        out.append(item)
    return out


def rival_page_lines(study, plan: dict, ev: list) -> list:
    """The result page's lines on the rivals, the tool's own: one for each rival the plan names, the estimate named where it is not the
    headline (the review of 0.60.0, M2); none for a plan that names none (its request said so, where the person could act on it)."""
    judged = rival_judgements(study, plan, ev)
    if not judged:
        return []
    out = [f"{RIVALS_LINE} The explanations the plan named before the unblinding, each with the range the plan gave it, held to the interval of "
           "the estimate it predicts:", ""]
    for j in judged:
        frm = f" (from {j['from']})" if j.get("from") else ""
        if j["range"]:
            of = "" if j["headline"] else f"{j['of']} between "
            out.append(f"- *{j['id']}*{frm}: {sentence(j['says'])} It predicts {of}{shown_number(j['range'][0])} {'and' if of else 'to'} "
                       f"{shown_number(j['range'][1])} {j['units']}: {j['line']}.".replace("  ", " "))
        else:
            out.append(f"- *{j['id']}*{frm}: {sentence(j['says'])} It is {j['line']}.")
    return out + [""]


def rival_facts(study, plan: dict, ev: list) -> list | str:
    """The fact sheet's rivals: each with its range in words and the result page's line, which the paper may repeat and never strengthen."""
    judged = rival_judgements(study, plan, ev)
    if not judged:
        return "none named in the plan"
    return [{"id": j["id"], "says": j["says"], **({"from": j["from"]} if j.get("from") else {}),
             "predicts": (f"{j['of']} between {shown_number(j['range'][0])} and {shown_number(j['range'][1])} {j['units']}".replace("  ", " ")
                          if j["range"] else None),
             "on_the_result_page": j["line"]} for j in judged]
