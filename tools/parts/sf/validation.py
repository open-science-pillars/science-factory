# Part of tools/sf.py: the validation design (factory version 0.61.0, factory/designs/validation.yaml). Not a tool and not a module of its
# own: sf.py runs this file from its source text in its own globals (`_part("validation")`), after the part that reads designs.
#
# The design's file says what a validation's plan states, the cases its simulation study holds and its words. What no form can say is
# held here, in the plan check: a validation that decides (`study_kind: confirmatory`) names the requirement that counts as success and
# where it comes from; one with no requirement is an estimate with no verdict, and an estimate names none (a requirement nobody judges
# against would read as a verdict); and the primary metric is one, fixed first, and not among the others reported beside it, so the
# best of several cannot be picked after the match-up.


def validation_problems(plan: dict, design: dict) -> list:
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
    primary = " ".join(str(parts.get("primary_metric") or "").casefold().split())
    others = parts.get("other_metrics") if isinstance(parts.get("other_metrics"), list) else []
    if primary and any(" ".join(str(o).casefold().split()) == primary for o in others):
        p.append("`design_parts.other_metrics`: holds the primary metric again; the primary metric is one, and the others are reported beside "
                 "it, never in its place")
    return p


def validation_request_lines(plan: dict, design: dict) -> list:
    """The request says plainly which way the validation reads: against its requirement, or as an estimate with no verdict."""
    parts = stated_parts(plan)
    if plan.get("study_kind", "confirmatory") == "estimate":
        return ["**No requirement.** The plan names none, so this validation is an estimate with no verdict: the result page gives the primary "
                "metric with its interval, and nothing is met or missed."]
    return [f"**The requirement.** {' '.join(str(parts.get('requirement')).split())} (from: {' '.join(str(parts.get('requirement_from')).split())}). "
            "The result page reads meets the requirement, does not meet it, or cannot tell, as the plan's primary rule decides."]


DESIGN_CHECKS["validation"] = validation_problems
DESIGN_REQUEST_LINES["validation"] = validation_request_lines
# an estimate names no requirement by rule, so the request does not ask why it states none
DESIGN_NOT_ASKED["validation"] = lambda plan, design: {"requirement", "requirement_from"} if plan.get("study_kind") == "estimate" else set()
