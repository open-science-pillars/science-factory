# Part of tools/sf.py: the validation design (factory version 0.61.0, factory/designs/validation.yaml). Not a tool and not a module of its
# own: sf.py runs this file from its source text in its own globals (`_part("validation")`), after the part that reads designs. The plan
# check, `check-plan`, the request and the result page call its functions by name; each does nothing for a plan of another design.
#
# The design's file says what a validation's plan states, the cases its simulation study holds and its words. What no form can say is
# held here. A validation that decides (`study_kind: confirmatory`) names the requirement that counts as success and where it comes
# from; one with no requirement is an estimate with no verdict, and an estimate names none (a requirement nobody judges against would
# read as a verdict): the two parts are `missing: either` in the file, stated or not by this rule. One primary metric: one item of role
# primary, its words not among the others. The requirement is words and the rule is numbers: the request says the rule beside the words,
# check-plan notes a requirement that names no threshold of the rule and a rival whose range ends where the rule does not decide, and the
# result page of a validation that decides says the requirement, so "meets the requirement" never stands without it (the review, H1, M4).

REQUIREMENT_LINE = "**The requirement.**"  # the tool's line on the result page of a validation that decides


def is_validation(plan) -> bool:
    return isinstance(plan, dict) and plan.get("design") == "validation"


def factory_validation(plan, study=None) -> dict | None:
    """The plan's design when it is the factory's validation, else None (a group's design of another name has no code)."""
    if not is_validation(plan):
        return None
    try:
        d = design_of_plan(plan, study)
    except Refused:
        return None
    return d if d and d.get("from") == "factory" else None


def one_line(v) -> str:
    return " ".join(str(v).split())


def validation_plan_problems(plan: dict, study=None) -> list:
    """The validation's own plan check: the requirement with its source, or an estimate with none; one primary item and one primary metric."""
    if not factory_validation(plan, study):
        return []
    parts, p = stated_parts(plan), []
    kind = plan.get("study_kind", "confirmatory")
    if kind == "confirmatory":
        for pid, what in (("requirement", "the requirement that counts as success"), ("requirement_from", "where the requirement comes from")):
            if parts.get(pid) is None:
                p.append(f"`design_parts.{pid}`: a validation that decides names {what}; with no requirement it is an estimate with no verdict "
                         "(`study_kind: estimate`), which is what much validation honestly is")
    elif kind == "estimate":
        for pid in ("requirement", "requirement_from"):
            if parts.get(pid) is not None:
                p.append(f"`design_parts.{pid}`: a validation registered as an estimate gives no verdict, so it names no requirement; leave it "
                         "out, or register a decision rule against it (`study_kind: confirmatory`)")
    primaries = [r.get("id") for r in items_of(plan) if isinstance(r, dict) and r.get("role") == "primary"]
    if len(primaries) > 1:
        p.append(f"`{'estimates' if is_estimate(plan) else 'rules'}`: a validation has one primary metric, and {len(primaries)} items are of role "
                 f"primary ({', '.join(map(str, primaries))}): give the others `role: secondary`")
    primary = one_line(parts.get("primary_metric") or "").casefold()
    others = parts.get("other_metrics") if isinstance(parts.get("other_metrics"), list) else []
    if primary and any(one_line(o).casefold() == primary for o in others):
        p.append("`design_parts.other_metrics`: holds the primary metric again; the primary metric is one, and the others are reported beside "
                 "it, never in its place")
    return p


def primary_rule(plan: dict) -> dict | None:
    return next((r for r in plan.get("rules") or [] if isinstance(r, dict) and r.get("role") == "primary"), None)


def rule_thresholds(conds) -> list:
    out = []
    for c in conds if isinstance(conds, list) else []:
        if isinstance(c, list):
            out += rule_thresholds(c)
        elif isinstance(c, dict) and is_num(c.get("value")):
            out.append(float(c["value"]))
    return out


def same_number(a: float, b: float) -> bool:
    return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))


def validation_notes(plan: dict, study=None) -> list:
    """What check-plan notes of a validation that decides, and the request repeats: a requirement whose words name no number the primary
    rule decides at, and a ranged rival whose range ends where the rule does not decide. Notes, not refusals: units and one-sided
    requirements make a number test too blunt to refuse on."""
    if not factory_validation(plan, study) or is_estimate(plan):
        return []
    rule = primary_rule(plan)
    if not rule:
        return []
    out = []
    supported = rule_thresholds(rule.get("supported_if"))
    said = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", one_line(stated_parts(plan).get("requirement") or ""))]
    if supported and not any(same_number(abs(x), abs(t)) for x in said for t in supported):
        out.append(f"the requirement's words name no number the primary rule `{rule.get('id')}` decides at (it reads meets the requirement when "
                   f"{conds_text(rule.get('supported_if') or [])}): check that the rule says what the requirement says")
    edges = rule_thresholds(rule.get("supported_if")) + rule_thresholds(rule.get("refuted_if"))
    for r, t, lo, hi in ranged_rivals(plan):
        if t.get("name") != "the estimate":
            continue
        off = [shown_number(e) for e in (lo, hi) if not any(same_number(e, x) for x in edges)]
        if off and edges:
            out.append(f"the rival `{r.get('id')}` predicts a range that ends at {' and '.join(off)}, where the primary rule `{rule.get('id')}` does not "
                       "decide: its line on the result page and the verdict may read differently")
    return out


def validation_in_words(plan: dict, design: dict, study=None) -> list:
    """The request's lines of a validation, after the design's paragraph: which way it reads, with the rule beside the requirement's words."""
    if not is_validation(plan) or design.get("from") != "factory":
        return []
    parts = stated_parts(plan)
    if is_estimate(plan):
        return ["**No requirement.** The plan names none, so this validation is an estimate with no verdict: the result page gives the primary "
                "metric with its interval, and no requirement is judged.", ""]
    rule = primary_rule(plan) or {}
    out = [f"{REQUIREMENT_LINE} {one_line(parts.get('requirement')).rstrip('.')} (from: {one_line(parts.get('requirement_from')).rstrip('.')}). The result page reads "
           f"meets the requirement when {conds_text(rule.get('supported_if') or [])}; does not meet it when "
           + " or ".join(conds_text(g) for g in rule.get("refuted_if") or [] if isinstance(g, list)) + "; and cannot tell otherwise, as the primary "
           f"rule `{rule.get('id')}` decides."]
    out += [f"**Note.** {cap(n)}." for n in validation_notes(plan, study)]
    return out + [""]


def validation_page_lines(study, plan: dict, ev: list) -> list:
    """The tool's line on the result page of a validation that decides: the requirement as registered and where it comes from (the review
    of 0.61.0, M4). Outside the analyst's words and the check of numbers, as the rivals' lines are: its numbers are the plan's."""
    d = registered_design(study)
    if not is_validation(plan) or not d or d.get("from") != "factory" or is_estimate(plan):
        return []
    parts = stated_parts(plan)
    if parts.get("requirement") is None:
        return []
    return [f"{REQUIREMENT_LINE} {one_line(parts['requirement']).rstrip('.')} (from: {one_line(parts.get('requirement_from')).rstrip('.')}).", ""]
